import csv
from dataclasses import replace
from fractions import Fraction
from io import StringIO
import unittest

import build_report as report
import monitoring as m


class MortgageMonitoringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loans, cls.entries = m.simulate()
        cls.months, cls.history = m.reconcile(cls.loans, cls.entries)

    def test_balance_and_30plus_bridge_include_origination_cure_and_settlement(self):
        loan = m.Loan(1, m.REPORT_START, m.CHANNELS[0], 75, 100, 180)
        rows = [
            m.Entry(loan.origination, loan, m.NEW, "0", 0, 100, 0, 0),
            m.Entry(loan.origination, loan, "1–29", "30–59", 200, 0, 0, 0),
            m.Entry(loan.origination, loan, "30–59", "0", 70, 0, 10, 0),
            m.Entry(loan.origination, loan, "90+", m.PAID, 60, 0, 0, 60),
            m.Entry(loan.origination, loan, "60–89", "90+", 30, 0, 5, 0),
        ]
        totals = m.summarize(rows)
        self.assertEqual(totals["closing_vnd"], 385)
        self.assertEqual(totals["dpd30_opening_vnd"], 160)
        self.assertEqual(totals["dpd30_entered_vnd"], 200)
        self.assertEqual(totals["dpd30_exited_opening_vnd"], 130)
        self.assertEqual(totals["dpd30_continuing_repayment_vnd"], 5)
        self.assertEqual(totals["dpd30_closing_vnd"], 225)
        self.assertEqual(totals["dpd90_closing_vnd"], 25)
        self.assertEqual(totals["opening_under30_accounts"], 1)
        self.assertEqual(totals["new_30plus_accounts"], 1)

    def test_reconciliation_rejects_duplicate_and_invalid_opening(self):
        with self.assertRaisesRegex(ValueError, "Duplicate loan-month"):
            m.reconcile(self.loans, [self.entries[0], *self.entries])
        entries = self.entries.copy()
        at = next(i for i, row in enumerate(entries) if row.opening > 0)
        entries[at] = replace(entries[at], opening=entries[at].opening + 1)
        with self.assertRaisesRegex(ValueError, "Broken loan continuity"):
            m.reconcile(self.loans, entries)

    def test_vintage_denominator_rejects_duplicate_registered_loan(self):
        with self.assertRaisesRegex(ValueError, "Duplicate registered loan"):
            m.reconcile([*self.loans, self.loans[0]], self.entries)

    def test_servicing_entry_must_match_registered_loan(self):
        entry = self.entries[0]
        for loan in (replace(entry.loan, loan_id=-1), replace(entry.loan, ltv=100)):
            with self.subTest(loan=loan), self.assertRaisesRegex(ValueError, "Loan register mismatch"):
                m.reconcile(self.loans, [replace(entry, loan=loan), *self.entries[1:]])

    def test_roll_rates_conserve_opening_population_and_exclude_new(self):
        month = m.LAST_MONTH
        snapshots = self.months[month]
        matrix = list(m.roll_rows(month, snapshots))
        for start in m.ACTIVE:
            source = [e for e in snapshots if e.start_band == start]
            cells = [row for row in matrix if row["start_dpd"] == start]
            self.assertEqual(sum(row["transition_accounts"] for row in cells), len(source))
            self.assertEqual(sum(row["transition_opening_vnd"] for row in cells), sum(e.opening for e in source))
        self.assertEqual(len(matrix), 30)
        self.assertNotIn(m.NEW, {row["start_dpd"] for row in matrix})

    def test_vintage_keeps_paid_accounts_and_blanks_immature_cohorts(self):
        origination = m.LAST_MONTH - 3
        first = m.Loan(1, origination, m.CHANNELS[0], 75, 100, 180)
        paid_earlier = replace(first, loan_id=2)
        rows = list(m.vintage_rows(
            [first, paid_earlier],
            {(1, m.LAST_MONTH): m.Entry(m.LAST_MONTH, first, "1–29", "30–59", 100, 0, 0, 0)},
        ))
        self.assertEqual(rows[0]["assessed_accounts"], 2)
        self.assertEqual(rows[0]["dpd30_accounts_at_mob"], 1)
        self.assertEqual(rows[0]["dpd30_pct_at_mob"], "50.0000")
        self.assertEqual(rows[1]["status"], "NOT_YET_MATURE")
        self.assertEqual(rows[1]["dpd30_pct_at_mob"], "")

    def test_exported_contributions_reconcile_at_exact_balance_grain(self):
        files = report.build()
        rows = list(csv.DictReader(StringIO(files["monthly_kpis.csv"].decode("utf-8-sig"))))
        self.assertEqual(len(rows), 33)
        by_key = {(row["month"], row["channel"]): row for row in rows}
        latest = m.month_label(m.LAST_MONTH)
        prev = m.month_label(m.LAST_MONTH - 1)

        def contribution(month, channel):
            total = by_key[month, report.TOTAL]
            return Fraction(int(by_key[month, channel]["dpd30_closing_vnd"]), int(total["closing_vnd"]))

        change = contribution(latest, report.TOTAL) - contribution(prev, report.TOTAL)
        by_channel = sum(contribution(latest, c) - contribution(prev, c) for c in m.CHANNELS)
        self.assertEqual(change, by_channel)
        self.assertEqual(by_key[latest, report.TOTAL]["dpd30_contribution_change_pp"], "-0.0257")


if __name__ == "__main__":
    unittest.main()
