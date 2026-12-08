from fractions import Fraction
import unittest

import build


class AssetQualityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources, cls.snapshots, cls.flows, cls.scopes, cls.versions = build.load()

    def test_published_vib_denominator_and_rounding(self):
        trend, _ = build.query_tables(self.snapshots, self.flows, self.versions)
        scopes = build.scope_checks(trend, self.scopes)
        june = next(row for row in scopes if row["as_of"] == "2026-06-30")
        self.assertEqual(june["npl"], 11_616_907_000_000)
        self.assertEqual(june["disclosed_base"], 553_320_031_000_000)
        self.assertEqual(round(june["narrow_rate_pct"], 2), 2.93)
        self.assertEqual(round(june["broad_rate_pct"], 2), 2.10)

    def test_customer_loan_boundary_keeps_margin_outside_acb_five_groups(self):
        trend, _ = build.query_tables(self.snapshots, self.flows, self.versions)
        row = next(row for row in trend if row["ticker"] == "ACB" and row["as_of"] == "2026-09-30")
        self.assertEqual(row["gross_loans"], 765_614_415_000_000)
        self.assertEqual(row["loans_outside_groups"], 22_633_524_000_000)
        self.assertEqual(row["five_groups"], 742_980_891_000_000)
        self.assertEqual(row["core_allowance"], 8_153_076_000_000)

    def test_loan_subtotal_control_rejects_bad_source_amount(self):
        snapshots = [dict(row) for row in self.snapshots]
        snapshots[0]["group5"] += 1
        with self.assertRaisesRegex(ValueError, "Balance does not reconcile"):
            build.query_tables(snapshots, self.flows, self.versions)

    def test_revised_vcb_uses_revised_stock_and_signed_reversal(self):
        trend, flows = build.query_tables(self.snapshots, self.flows, self.versions)
        build.check_versions(trend, self.versions)
        row = next(row for row in flows if row["ticker"] == "VCB" and row["period_end"] == "2025-12-31"
                   and row["component"] == "specific")
        self.assertEqual(row["charge_net"], -651_950_000_000)
        self.assertEqual(row["other_signed"], 1_996_000_000)
        self.assertEqual(row["reconstructed"], 12_557_439_000_000)

    def test_ocb_native_vnd_and_quarterly_flow_are_preserved(self):
        trend, flows = build.query_tables(self.snapshots, self.flows, self.versions)
        row = next(row for row in trend if row["ticker"] == "OCB" and row["as_of"] == "2026-09-30")
        flow = next(row for row in flows if row["ticker"] == "OCB" and row["period_end"] == "2026-09-30"
                    and row["component"] == "total")
        self.assertEqual(row["gross_loans"], 219_798_671_678_801)
        self.assertEqual(row["loans_outside_groups"], 304_754_681_039)
        self.assertEqual(flow["period_start"], "2026-07-01")
        self.assertEqual(flow["closing"], 5_096_889_933_083)
        self.assertEqual(flow["residual"], 0)

    def test_vcb_june_opening_matches_original_audited_2025(self):
        _, flows = build.query_tables(self.snapshots, self.flows, self.versions)
        row = next(row for row in flows if row["ticker"] == "VCB" and row["period_end"] == "2026-06-30"
                   and row["component"] == "total")
        self.assertEqual(row["opening_basis"], "ORIGINAL_VERSION")
        self.assertEqual(row["opening"], 24_975_679_000_000)

    def test_vib_june_stock_and_denominator_effects(self):
        trend, _ = build.query_tables(self.snapshots, self.flows, self.versions)
        june = next(row for row in build.indicators(trend) if row["ticker"] == "VIB"
                    and row["as_of"] == "2026-06-30")
        exact_change = Fraction(11_616_907, 397_083_447) - Fraction(11_334_685, 381_972_016)
        self.assertEqual(june["npl_change"], 282_222_000_000)
        self.assertEqual(june["npl_rate_change_pp"], build.rounded(exact_change * 100))
        self.assertGreater(june["npl_stock_effect_pp"], 0)
        self.assertLess(june["npl_base_effect_pp"], 0)

    def test_provision_flow_rejects_wrong_signed_utilisation(self):
        flows = [dict(row) for row in self.flows]
        for row in flows:
            if row["ticker"] == "VIB" and row["period_end"] == "2026-06-30" and row["component"] in ("specific", "total"):
                row["utilisation"] += 1
        with self.assertRaisesRegex(ValueError, "Provision flow does not reconcile"):
            build.query_tables(self.snapshots, flows, self.versions)

    def test_provision_carry_forward_rejects_conflicting_opening(self):
        flows = [dict(row) for row in self.flows]
        for row in flows:
            if row["ticker"] == "VIB" and row["period_end"] == "2026-06-30" and row["component"] in ("specific", "total"):
                row["opening"] += 1
                row["charge_net"] -= 1
        with self.assertRaisesRegex(ValueError, "Provision carry-forward mismatch"):
            build.query_tables(self.snapshots, flows, self.versions)


if __name__ == "__main__":
    unittest.main()
