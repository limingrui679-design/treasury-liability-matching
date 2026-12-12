"""Cross-check every joint premium with the previous full-schedule experiment."""

import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "comparisons"


class EarlierDeadlineTests(unittest.TestCase):
    def test_joint_cost_matches_full_schedule_and_dominates_single_deadlines(self):
        with (ROOT / "payment-dates.csv").open() as source:
            joint = {
                (row["inception"], row["advance_calendar_days"]): float(
                    row["extra_bp_original_liability_pv"]
                )
                for row in csv.DictReader(source)
            }
        with (ROOT / "separate-dates.csv").open() as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows), 48)
        for row in rows:
            common = float(row["jointly_funded_bp"])
            self.assertAlmostEqual(
                common, joint[row["inception"], row["advance_days"]], delta=0.00006
            )
            standalone = [float(row[f"year_{i}_bp"]) for i in range(1, 6)]
            self.assertTrue(all(0 <= value <= common + 0.00001 for value in standalone))
            self.assertAlmostEqual(
                sum(standalone), float(row["sum_separate_bp"]), delta=0.00003
            )
            self.assertAlmostEqual(
                common - sum(standalone),
                float(row["joint_minus_sum_bp"]),
                delta=0.00004,
            )
