from datetime import date
import unittest
from unittest.mock import patch

import numpy as np

from alm.market import Market
from alm.study import InceptionPortfolio, LIABILITIES
from comparisons.payment_dates import cumulative_payments, minimum


class InceptionTest(unittest.TestCase):
    def test_hedge_uses_only_inception_curve_and_contractual_cash_schedules(self):
        start = date(2017, 3, 31)
        market = Market()
        original_curve = market.curve

        def as_of(day):
            self.assertEqual(day, start)
            return original_curve(day)

        with (
            patch.object(market, "curve", side_effect=as_of),
            patch.object(
                market,
                "growth",
                side_effect=AssertionError("future realized rates requested"),
            ),
        ):
            cohort = InceptionPortfolio(market, start)
            flows = cumulative_payments(cohort, 30)
            cost, face, reserve = minimum(cohort, flows)
        self.assertAlmostEqual(
            cost, (cohort.price * 1.00025) @ face + reserve, places=5
        )
        self.assertTrue(np.all(flows @ face + reserve >= np.cumsum(LIABILITIES) - 1e-5))
