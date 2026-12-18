"""Reconciliation tests for the generated dashboard evidence."""

import csv
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_kri_dashboard_evidence import ROOT, OUT, collect, render


class DashboardEvidence(unittest.TestCase):
    def test_frozen_dashboard_reconciles_and_static_rows_remain_static(self):
        rows = {row["id"]: row for row in collect(ROOT)}
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(row["escalation"] is not None for row in rows.values()), 7)
        self.assertEqual(rows["KRI-001"]["period"], "2017-12")
        self.assertEqual(rows["KRI-002"]["period"], "2020-10")
        self.assertEqual(rows["KRI-003"]["status"], "AMBER")
        self.assertAlmostEqual(rows["KRI-003"]["value"], 0.127022525719931)
        self.assertIsNone(rows["KRI-004"]["escalation"])
        self.assertEqual(rows["KRI-008"]["direction"], "lower_bad")
        self.assertIsNone(rows["KRI-008"]["priorPeriod"])
        self.assertEqual(OUT.read_text(encoding="utf-8"), render(list(rows.values())))

    def assert_bad_export(self, name, key, mutate, message):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "outputs"
            output.mkdir()
            for source in (
                "kri_status_summary",
                "early_warning_alerts",
                "management_action_summary",
            ):
                basename = source + ".csv"
                shutil.copyfile(ROOT / "outputs" / basename, output / basename)
            p = output / (name + ".csv")
            with p.open(encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                rows, headers = list(reader), reader.fieldnames
            target = next(row for row in rows if row["kri_id"] == key)
            mutate(rows, target)
            with p.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, headers)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, message):
                collect(root)

    def test_invalid_link_and_invented_prior_are_rejected(self):
        self.assert_bad_export(
            "management_action_summary",
            "KRI-003",
            lambda rows, target: target.update(alert_id="EWS-999"),
            "Action differs",
        )
        self.assert_bad_export(
            "early_warning_alerts",
            "KRI-002",
            lambda rows, target: target.update(current_period="2017-12"),
            "Alert differs",
        )
        self.assert_bad_export(
            "kri_status_summary",
            "KRI-008",
            lambda rows, target: target.update(prior_period="2018-12"),
            "Partial prior",
        )
        self.assert_bad_export(
            "early_warning_alerts",
            "KRI-001",
            lambda rows, target: rows.append(target),
            "duplicate KRI",
        )


if __name__ == "__main__":
    unittest.main()
