"""Offline in-memory reproduction. All customers, rows and amounts are invented."""
from contextlib import closing, contextmanager
import csv
import importlib.util
import io
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SQL_ROOT = Path(__file__).resolve().parents[1] / "cases" / "sme-credit-risk-data-mart" / "sql"
B = 1_000_000_000
SNAPSHOT = "2026-11-30"
ORIGINAL = "2026-11-30T17:00:00Z"
RESTATED = "2026-12-03T10:00:00Z"
FACILITY = "SYNTH-FACILITY"
RATIONALE = "SUPERSEDING_VERSION_POSTED_AFTER_SNAPSHOT"


def fixture(sql_root, *, v2_seen="2026-12-02T00:00:00Z", extra_versions=(), v1_posted="2026-11-28", include_december=False, v2_draw="SYNTH-D"):
    db = sqlite3.connect(":memory:")
    db.executescript((sql_root / "01_schema.sql").read_text(encoding="utf-8"))
    db.execute("INSERT INTO obligor VALUES (?,?,?,?)", ("SYNTH-O", "Invented", "SYNTH-G", "Invented"))
    db.execute("INSERT INTO facility VALUES (?,?,?,?)", (FACILITY, "SYNTH-O", "Invented", "2026-10-01"))
    db.execute("INSERT INTO draw VALUES (?,?,?,?)", ("SYNTH-D", FACILITY, "2026-10-05", "2027-01-01"))
    if v2_draw != "SYNTH-D":
        db.execute("INSERT INTO obligor VALUES (?,?,?,?)", ("OTHER-O", "Invented", "OTHER-G", "Invented"))
        db.execute("INSERT INTO facility VALUES (?,?,?,?)", ("OTHER-F", "OTHER-O", "Invented", "2026-10-01"))
        db.execute("INSERT INTO draw VALUES (?,?,?,?)", (v2_draw, "OTHER-F", "2026-10-05", "2027-01-01"))
    db.execute("INSERT INTO limit_history VALUES (?,?,?,?,?)",
               (FACILITY, "2026-10-01", "2026-10-01T00:00:00Z", 56*B, "SYNTH-LIMIT"))
    db.executemany("INSERT INTO calendar VALUES (?,?,?,?)", (
        ("2026-11-27", "ORIGINAL", "2026-11-27T17:00:00Z", 0),
        (SNAPSHOT, "ORIGINAL", ORIGINAL, 1),
        (SNAPSHOT, "RESTATED", RESTATED, 1),
    ))
    db.execute("INSERT INTO finance_control VALUES (?,?,?,?)",
               (SNAPSHOT, FACILITY, "2026-11-30T16:00:00Z", 56*B))
    db.executemany("INSERT INTO event_feed VALUES (?,?,?,?,?,?,?,?)", (
        ("DRAW", "SYNTH-DRAW", 1, "SYNTH-D", "2026-10-05", "2026-10-05T00:00:00Z", "DRAW", 56*B),
        ("REPAY-V1", "SYNTH-REPAY", 1, "SYNTH-D", v1_posted, "2026-11-29T00:00:00Z", "REPAY", -12*B),
        ("REPAY-V1-REPLAY", "SYNTH-REPAY", 1, "SYNTH-D", v1_posted, "2026-11-29T01:00:00Z", "REPAY", -12*B),
        ("REPAY-V2", "SYNTH-REPAY", 2, v2_draw, "2026-12-01", v2_seen, "REPAY", -12*B),
        ("REPAY-V2-REPLAY", "SYNTH-REPAY", 2, v2_draw, "2026-12-01", "2026-12-03T10:01:00Z", "REPAY", -12*B),
        ("UNRELATED-FUTURE", "SYNTH-UNRELATED", 1, "SYNTH-D", "2026-12-01", "2026-11-30T00:00:00Z", "REPAY", -2*B),
        ("AFTER-RESTATED", "SYNTH-LATE", 1, "SYNTH-D", "2026-11-29", "2026-12-04T00:00:00Z", "REPAY", -3*B),
    ) + tuple(extra_versions))
    if include_december:
        db.execute("INSERT INTO calendar VALUES (?,?,?,?)",
                   ("2026-12-31", "RESTATED", "2027-01-03T10:00:00Z", 1))
        db.execute("INSERT INTO finance_control VALUES (?,?,?,?)",
                   ("2026-12-31", FACILITY, "2027-01-01T00:00:00Z", 39*B))
    db.executescript((sql_root / "02_mart.sql").read_text(encoding="utf-8"))
    return db


def evidence(db, edition):
    return dict(db.execute(
        """SELECT source_row,evidence_status FROM case_evidence
           WHERE snapshot_on=? AND facility_id=? AND edition=?
           ORDER BY source_row""",
        (SNAPSHOT, FACILITY, edition),
    ))


def one_fixture_receipt(db):
    return db.execute(
        """SELECT f.edition,f.cutoff_at,f.balance_vnd,f.control_vnd,f.variance_vnd,
                  f.quality_status,f.alert,r.repaid_vnd,r.bridge_diff_vnd,
                  s.release_status,s.reported_balance_vnd
           FROM facility_position f JOIN monthly_reconciliation r USING(snapshot_key)
           JOIN close_summary s ON s.snapshot_on=f.snapshot_on AND s.edition=f.edition
           WHERE f.snapshot_on=? AND f.facility_id=? ORDER BY f.edition""",
        (SNAPSHOT, FACILITY),
    ).fetchall()


REFERENCE = [
    ("ORIGINAL", ORIGINAL, 44*B, 56*B, -12*B, "LECH_SO_DU", "DATA_HOLD", 12*B, 0, "HOLD", None),
    ("RESTATED", RESTATED, 56*B, 56*B, 0, "KHOP", "WATCH", 0, 0, "READY", 56*B),
]
OLD_ORIGINAL = {"AFTER-RESTATED": "AFTER_CUTOFF", "REPAY-V1": "INCLUDED",
                "REPAY-V1-REPLAY": "DUPLICATE_REPLAY"}
OLD_RESTATED = {"AFTER-RESTATED": "AFTER_CUTOFF", "REPAY-V1": "SUPERSEDED",
                "REPAY-V1-REPLAY": "SUPERSEDED"}



class MemoryExports(dict):
    """Path-like destination for the actual case CSV exporter; no files written."""

    def mkdir(self, *, parents, exist_ok):
        if not (parents and exist_ok):
            raise AssertionError("Unexpected export destination request")

    def __truediv__(self, name):
        @contextmanager
        def open_text(mode, *, encoding, newline):
            if name not in {"snapshots.csv", "close_summary.csv", "evidence.csv", "group_exposure.csv"}:
                raise AssertionError(f"Unexpected export file: {name}")
            if (mode, encoding, newline) != ("w", "utf-8", ""):
                raise AssertionError("Unexpected CSV writer contract")
            with io.StringIO(newline="") as buffer:
                yield buffer
                self[name] = buffer.getvalue()

        return SimpleNamespace(open=open_text)


def load_case_exporter():
    directory = SQL_ROOT.parent
    spec = importlib.util.spec_from_file_location("_sme_case_export_contract", directory / "build.py")
    module = importlib.util.module_from_spec(spec)
    # The case's script uses sibling imports. Resolve only this exact checkout's
    # siblings during module load and leave the enclosing runner's path intact.
    with patch.object(sys, "path", [str(directory), *sys.path]):
        spec.loader.exec_module(module)
    return module.export_data

class EvidenceRegressionTest(unittest.TestCase):
    def test_trace_matches_economic_and_warehouse_cutoffs(self):
        with closing(fixture(SQL_ROOT)) as after:
            self.assertEqual(REFERENCE, one_fixture_receipt(after))
            self.assertEqual(
                ["snapshot_key","snapshot_on","edition","facility_id","source_row","event_id",
                 "version","draw_id","posted_on","ingested_at","kind","principal_vnd","evidence_status"],
                [col[1] for col in after.execute("PRAGMA table_info(case_evidence)")],
            )
            self.assertEqual([("ORIGINAL", "REPAY-V1")], after.execute(
                """SELECT edition,source_row FROM known_events
                   WHERE snapshot_on=? AND event_id='SYNTH-REPAY'""", (SNAPSHOT,),
            ).fetchall())
            self.assertEqual(OLD_ORIGINAL, evidence(after, "ORIGINAL"))
            self.assertEqual(OLD_RESTATED | {"REPAY-V2": RATIONALE}, evidence(after, "RESTATED"))
            self.assertEqual([
                ("REPAY-V2", "SYNTH-REPAY", 2, "2026-12-01", "2026-12-02T00:00:00Z", "REPAY", -12*B),
            ], after.execute(
                """SELECT source_row,event_id,version,posted_on,ingested_at,kind,principal_vnd
                   FROM case_evidence WHERE snapshot_on=? AND edition='RESTATED' AND evidence_status=?""",
                (SNAPSHOT,RATIONALE),
            ).fetchall())
            self.assertEqual([], after.execute(
                "SELECT * FROM case_evidence WHERE snapshot_on='2026-11-27'").fetchall())


    def test_exact_csv_export_preserves_evidence_columns_and_signed_amount(self):
        exporter = load_case_exporter()
        destination = MemoryExports()
        with closing(fixture(SQL_ROOT)) as db:
            exporter(db, destination)
            self.assertEqual(REFERENCE, one_fixture_receipt(db))
        self.assertEqual(set(destination),
                         {"snapshots.csv", "close_summary.csv", "evidence.csv", "group_exposure.csv"})
        reader = csv.DictReader(io.StringIO(destination["evidence.csv"], newline=""))
        self.assertEqual(reader.fieldnames, [
            "snapshot_key", "snapshot_on", "edition", "facility_id", "source_row",
            "event_id", "version", "draw_id", "posted_on", "ingested_at",
            "kind", "principal_vnd", "evidence_status",
        ])
        rows = list(reader)
        self.assertEqual([(r["edition"], r["source_row"], r["evidence_status"]) for r in rows], [
            ("ORIGINAL", "REPAY-V1", "INCLUDED"),
            ("ORIGINAL", "REPAY-V1-REPLAY", "DUPLICATE_REPLAY"),
            ("ORIGINAL", "AFTER-RESTATED", "AFTER_CUTOFF"),
            ("RESTATED", "REPAY-V1", "SUPERSEDED"),
            ("RESTATED", "REPAY-V1-REPLAY", "SUPERSEDED"),
            ("RESTATED", "AFTER-RESTATED", "AFTER_CUTOFF"),
            ("RESTATED", "REPAY-V2", RATIONALE),
        ])
        self.assertEqual({k: rows[-1][k] for k in (
            "snapshot_key", "facility_id", "event_id", "version", "draw_id",
            "posted_on", "ingested_at", "kind", "principal_vnd",
        )}, {
            "snapshot_key": f"{SNAPSHOT}|RESTATED|{FACILITY}", "facility_id": FACILITY,
            "event_id": "SYNTH-REPAY", "version": "2", "draw_id": "SYNTH-D",
            "posted_on": "2026-12-01", "ingested_at": "2026-12-02T00:00:00Z",
            "kind": "REPAY", "principal_vnd": str(-12*B),
        })

    def test_winner_received_exactly_at_cutoff_is_visible(self):
        with closing(fixture(SQL_ROOT, v2_seen=RESTATED)) as db:
            self.assertEqual(OLD_ORIGINAL, evidence(db, "ORIGINAL"))
            self.assertEqual(OLD_RESTATED | {"REPAY-V2": RATIONALE}, evidence(db, "RESTATED"))
            self.assertEqual(REFERENCE, one_fixture_receipt(db))

    def test_not_known_by_cutoff_never_appears_or_supersedes_yet(self):
        with closing(fixture(SQL_ROOT, v2_seen="2026-12-03T10:00:01Z")) as db:
            self.assertEqual(OLD_ORIGINAL, evidence(db, "ORIGINAL"))
            self.assertEqual(OLD_ORIGINAL, evidence(db, "RESTATED"))
            self.assertEqual(("HOLD",None), one_fixture_receipt(db)[1][-2:])

    def test_one_winner_even_with_replays_and_competing_future_versions(self):
        versions = (
            ("REPAY-V2-Z-TIED", "SYNTH-REPAY", 2, "SYNTH-D", "2026-12-01",
             "2026-12-02T00:00:00Z", "REPAY", -12*B),
            ("REPAY-V3-Z-TIED", "SYNTH-REPAY", 3, "SYNTH-D", "2026-12-02",
             "2026-12-03T02:00:00Z", "REPAY", -12*B),
            ("REPAY-V3", "SYNTH-REPAY", 3, "SYNTH-D", "2026-12-02",
             "2026-12-03T02:00:00Z", "REPAY", -12*B),
        )
        with closing(fixture(SQL_ROOT, extra_versions=versions[:1])) as db:
            self.assertEqual(OLD_RESTATED | {"REPAY-V2": RATIONALE}, evidence(db, "RESTATED"))
        with closing(fixture(SQL_ROOT, extra_versions=versions)) as db:
            self.assertEqual(OLD_RESTATED | {"REPAY-V3": RATIONALE}, evidence(db, "RESTATED"))
            self.assertEqual(REFERENCE, one_fixture_receipt(db))

    def test_do_not_reveal_an_older_future_version_when_latest_is_in_period(self):
        known_in_period = (
            ("REPAY-V3-NOV", "SYNTH-REPAY", 3, "SYNTH-D", "2026-11-30",
             "2026-12-03T02:00:00Z", "REPAY", -12*B),
        )
        with closing(fixture(SQL_ROOT, extra_versions=known_in_period)) as db:
            self.assertEqual(OLD_RESTATED | {"REPAY-V3-NOV": "INCLUDED"}, evidence(db, "RESTATED"))
            self.assertEqual((44*B, 56*B, -12*B), one_fixture_receipt(db)[1][2:5])

    def test_older_row_outside_existing_evidence_scope_stays_hidden(self):
        with closing(fixture(SQL_ROOT, v1_posted="2026-10-28")) as db:
            self.assertEqual({"AFTER-RESTATED":"AFTER_CUTOFF"}, evidence(db, "RESTATED"))
            self.assertEqual((44*B,56*B), tuple(row[2] for row in one_fixture_receipt(db)))

    def test_no_cross_draw_explanation_even_if_raw_sql_bypasses_build_guard(self):
        # build.run_mart rejects changed draw identity. Even a bare SQL reader
        # cannot expose the other draw's row as this facility's explanation.
        with closing(fixture(SQL_ROOT, v2_draw="OTHER-DRAW")) as db:
            self.assertEqual(OLD_RESTATED, evidence(db, "RESTATED"))
            self.assertEqual([], db.execute(
                "SELECT * FROM case_evidence WHERE evidence_status=?", (RATIONALE,),
            ).fetchall())

    def test_december_evidence_remains_ordinary_and_included(self):
        december = "2026-12-31"
        with closing(fixture(SQL_ROOT, include_december=True)) as db:
            result = db.execute("""
                SELECT source_row,evidence_status FROM case_evidence
                WHERE snapshot_on=? AND event_id='SYNTH-REPAY' ORDER BY source_row
            """, (december,)).fetchall()
            self.assertEqual([("REPAY-V2", "INCLUDED"), ("REPAY-V2-REPLAY","DUPLICATE_REPLAY")], result)
            self.assertEqual([(39*B,0,"KHOP")],db.execute(
                "SELECT balance_vnd,bridge_diff_vnd,quality_status FROM monthly_reconciliation WHERE snapshot_on=?",
                (december,),
            ).fetchall())


if __name__ == "__main__":
    unittest.main(verbosity=2)
