import csv
import unittest

import numpy as np
import pandas as pd

from comparisons.auction_transfer.audit import (
    HERE,
    ROOT,
    Market,
    observed,
    price,
    snapshot,
)


class AuctionTransfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.market = Market()
        with (HERE / "terms.csv").open() as f:
            cls.holdout = list(csv.DictReader(f))

    def test_all_prior_prices_agree(self):
        reference = pd.read_csv(ROOT / "results/auction-check.csv").set_index("cusip")
        self.assertEqual(len(reference), 333)
        with (ROOT / "data/issues.csv").open() as fh:
            terms = {r["cusip"]: r for r in csv.DictReader(fh)}
        result = [price(self.market, terms[c])["same_error"] for c in reference.index]
        np.testing.assert_allclose(
            result, reference.difference_per_100, atol=1e-10, rtol=0
        )

    def test_previous_curve_and_units(self):
        self.assertAlmostEqual(observed("99.90", "0.90"), 99.99)
        self.assertEqual(observed("100", "null"), 100)
        self.assertEqual(len(self.holdout), 238)
        for term in self.holdout:
            row = price(self.market, term)
            self.assertLess(row["prior_curve"], row["auction"])
            self.assertLessEqual(row["auction"], row["settlement"])
            self.assertNotIn(row["id"], self.market.bonds)

    def test_unusable_source_is_rejected(self):
        with self.assertRaises(ValueError):
            snapshot(b'{"meta":{"total-count":2},"data":[]}')
        with self.assertRaises(ValueError):
            price(self.market, {**self.holdout[0], "std_int_payment_per1000": "-1"})
        with self.assertRaises(ValueError):
            price(self.market, {**self.holdout[0], "auction_date": "2022-01-01"})
