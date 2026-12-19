"""Regression tests for the published calendar sensitivity table."""

from decimal import Decimal
import unittest

import pandas as pd

from comparisons.calendar_sensitivity import KEYS, VALUES, verify


class CalendarVerification(unittest.TestCase):
    def setUp(self):
        self.ref = pd.DataFrame(
            [
                ["2016-06-30", "design", "duration", "parallel_up", 1.0, 0, 0, -0.657623],
                ["2016-06-30", "design", "duration", "parallel_up", 0.98, 0, 0, 0.0],
            ],
            columns=KEYS + VALUES,
        )

    def test_rounding_boundary_signed_zero_and_permutation(self):
        actual = self.ref.copy()
        actual.loc[0, VALUES[-1]] = -0.6576235000156885
        actual.loc[1, VALUES[-1]] = -0.0
        self.assertEqual(verify(actual.iloc[::-1], self.ref), Decimal("0.0000005000156885"))

    def test_changed_money_and_invalid_values_fail_for_each_metric(self):
        for field in VALUES:
            for bad in (0.000001, -0.000001, 0.000000502, float("nan"), float("inf")):
                with self.subTest(field=field, bad=bad):
                    actual = self.ref.astype({field: float})
                    actual.loc[1, field] = bad
                    with self.assertRaises(ValueError):
                        verify(actual, self.ref)

    def test_mandates_must_match_exactly(self):
        for bad in (
            self.ref.iloc[:1],
            self.ref.iloc[[0, 0]],
            self.ref.assign(funding=[1.00000001, 0.98]),
            self.ref.drop(columns=VALUES[-1]),
            self.ref.assign(sample=["design", None]),
        ):
            with self.assertRaises(ValueError):
                verify(bad, self.ref)
            with self.assertRaises(ValueError):
                verify(self.ref, bad)
