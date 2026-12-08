from __future__ import annotations

import sqlite3
import unittest
from contextlib import closing
from pathlib import Path

from build import read_sources, run_mart

SOURCE = Path(__file__).parent / "generated/source"
B = 1_000_000_000
DATE = "2026-11-30"


def position(db, facility, edition="RESTATED", snapshot=DATE):
    return db.execute(
        "SELECT * FROM facility_position WHERE facility_id=? AND edition=? AND snapshot_on=?",
        (facility, edition, snapshot),
    ).fetchone()


def load_db():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    read_sources(SOURCE, db)
    return db


class RiskCaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = load_db()
        cls.addClassCleanup(cls.db.close)
        run_mart(cls.db)

    def test_facility_grain_and_nested_group_aggregate(self):
        self.assertEqual(7938, self.db.execute("SELECT COUNT(*) FROM facility_position").fetchone()[0])
        expected = (2, 2, 75_250_000_000)
        found = self.db.execute(
            "SELECT COUNT(DISTINCT obligor_id), COUNT(*), SUM(balance_vnd) FROM facility_position "
            "WHERE group_id='G001' AND snapshot_on=? AND edition='RESTATED'", (DATE,),
        ).fetchone()
        self.assertEqual(expected, tuple(found))

    def test_real_breach_uses_effective_limit_and_all_draws_once(self):
        for edition in ("ORIGINAL", "RESTATED"):
            row = position(self.db, "F001", edition)
            self.assertEqual((65*B, 60*B, 5*B, 0, "LIMIT_BREACH"),
                             tuple(row[k] for k in ("balance_vnd", "limit_vnd", "excess_vnd", "variance_vnd", "alert")))
            self.assertEqual("QD-F001-02", row["decision_ref"])
        prior = position(self.db, "F001", "ORIGINAL", "2026-11-19")
        self.assertEqual((45*B, 70*B, "PROVISIONAL"),
                         tuple(prior[k] for k in ("balance_vnd","limit_vnd","alert")))

    def test_duplicate_repay_delay_and_bitemporal_publication(self):
        first, corrected = [position(self.db, "F002", edition) for edition in ("ORIGINAL","RESTATED")]
        self.assertEqual((56*B,44*B,12*B,6*B,"DATA_HOLD"),
                         tuple(first[k] for k in ("balance_vnd","control_vnd","variance_vnd","excess_vnd","alert")))
        self.assertEqual((44*B,44*B,0,0,"WATCH"),
                         tuple(corrected[k] for k in ("balance_vnd","control_vnd","variance_vnd","excess_vnd","alert")))
        self.assertAlmostEqual(0.88, corrected["utilization"])
        for edition, timing in (("ORIGINAL", "AFTER_CUTOFF"), ("RESTATED", "INCLUDED")):
            evidence = dict(self.db.execute(
                "SELECT source_row,evidence_status FROM case_evidence "
                "WHERE facility_id='F002' AND snapshot_on=? AND edition=?", (DATE,edition)
            ))
            self.assertEqual({"SRC00003":"INCLUDED","SRC00004":"DUPLICATE_REPLAY","SRC00005":timing}, evidence)

    def test_past_due_uses_oldest_open_draw_after_partial_payment(self):
        row = position(self.db, "F003")
        self.assertEqual((36,15*B,"DPD30"), tuple(row[k] for k in ("dpd","dpd30_vnd","alert")))
        day_due = position(self.db, "F003", "ORIGINAL", "2026-10-25")
        self.assertEqual(0, day_due["dpd"])
        threshold = position(self.db, "F003", "ORIGINAL", "2026-11-24")
        self.assertEqual((30,15*B), (threshold["dpd"], threshold["dpd30_vnd"]))

    def test_liability_bridge_uses_signed_adjustment_and_winning_version(self):
        row = self.db.execute(
            "SELECT opening_vnd, drawn_vnd, repaid_vnd, adjusted_vnd, balance_vnd, bridge_diff_vnd "
            "FROM monthly_reconciliation WHERE snapshot_on=? AND facility_id='F004' AND edition='RESTATED'", (DATE,),
        ).fetchone()
        self.assertEqual((12*B,0,2*B,250_000_000,10_250_000_000,0), tuple(row))
        states = dict(self.db.execute(
            "SELECT version,evidence_status FROM case_evidence WHERE facility_id='F004' "
            "AND snapshot_on=? AND edition='RESTATED' AND event_id='EV00008'", (DATE,),
        ))
        self.assertEqual({1:"SUPERSEDED",2:"INCLUDED"}, states)

    def test_hold_blanks_portfolio_kpis_instead_of_misclassifying_or_understating(self):
        rows = self.db.execute(
            "SELECT release_status, held_facilities, confirmed_breaches, reported_balance_vnd, "
            "reported_utilization, reported_par30 FROM close_summary WHERE snapshot_on=? ORDER BY edition", (DATE,),
        ).fetchall()
        self.assertEqual(("HOLD",1,1,None,None,None), tuple(rows[0]))
        ready = tuple(rows[1])
        self.assertEqual(("READY",0,1,434_634_333_342), ready[:4])
        self.assertAlmostEqual(ready[-1],15*B/ready[3])
        self.assertAlmostEqual(ready[-2],ready[3]/(1878*B))

    def test_conflicting_duplicate_is_rejected(self):
        with closing(load_db()) as db, self.assertRaisesRegex(ValueError,"Conflicting payload"):
            db.execute("UPDATE event_feed SET principal_vnd = principal_vnd+1 WHERE source_row='SRC00004'")
            run_mart(db)

    def test_missing_control_at_original_cutoff_is_a_hold_not_zero(self):
        with closing(load_db()) as db:
            db.execute("UPDATE finance_control SET available_at='2026-12-01T00:00:00Z' "
                       "WHERE facility_id='F004' AND snapshot_on=?", (DATE,))
            run_mart(db)
            p = position(db,"F004","ORIGINAL")
            self.assertIsNone(p["control_vnd"])
            self.assertEqual(("DATA_HOLD","THIEU_SO_DOI_SOAT"),(p["alert"],p["quality_status"]))
            self.assertEqual("OK",position(db,"F004")["alert"])

    def test_missing_control_for_reissued_is_rejected(self):
        with closing(load_db()) as db, self.assertRaisesRegex(ValueError, "Restated close did not reconcile"):
            db.execute("DELETE FROM finance_control WHERE snapshot_on=? AND facility_id='F004'", (DATE,))
            run_mart(db)

    def test_move_to_future_posting_does_not_resurrect_older_version(self):
        with closing(load_db()) as db:
            db.execute("UPDATE event_feed SET posted_on='2026-12-01' WHERE source_row='SRC00010'")
            db.execute("UPDATE finance_control SET control_vnd=control_vnd+2000000000 "
                       "WHERE snapshot_on=? AND facility_id='F004'", (DATE,))
            run_mart(db)
            self.assertEqual(12_250_000_000,position(db,"F004")["balance_vnd"])
            self.assertIsNone(db.execute("SELECT * FROM known_events WHERE snapshot_on=? "
                                         "AND edition='RESTATED' AND event_id='EV00008'",(DATE,)).fetchone())

    def test_zero_limit_has_no_utilization_and_still_detects_breach(self):
        with closing(load_db()) as db:
            db.execute("UPDATE limit_history SET limit_vnd=0 WHERE decision_ref='QD-F001-02'")
            run_mart(db)
            row = position(db,"F001")
            self.assertIsNone(row["utilization"])
            self.assertEqual((65*B,"LIMIT_BREACH"),(row["excess_vnd"],row["alert"]))


if __name__ == "__main__":
    unittest.main()
