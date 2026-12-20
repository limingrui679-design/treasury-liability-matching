import csv
import unittest
from statistics import median

import pandas as pd

from comparisons.auction_history.audit import PRIOR, adjustment, compare, panel
from comparisons.auction_history.quotes import from_yield
from comparisons.auction_history.sources import HERE, reconcile, verify


class HistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = verify()
        cls.data = panel()

    def test_contracts_and_archive(self):
        self.assertEqual(len(self.terms), 55)
        self.assertEqual(len(self.data.id.unique()), 55)
        self.assertTrue((self.data.prior_curve < self.data.auction).all())
        self.assertTrue((self.data.frozen_through < "2026-01-01").all())
        self.assertTrue((self.data.rolling_through < self.data.auction).all())
        overlap = list(csv.DictReader((HERE / "overlap.csv").read_text().splitlines()))
        self.assertEqual(len(overlap), 44)
        reconcile(self.terms, overlap)
        for k in ["issue_date", "price_per100", "std_int_payment_per1000"]:
            with self.assertRaises(ValueError):
                reconcile(self.terms, [{**overlap[0], k: "0"}, *overlap[1:]])

    def test_price_recovery_including_elapsed_interest(self):
        bids = [from_yield(r) for r in self.terms]
        self.assertEqual(sum(x["elapsed"] > 0 for x in bids), 25)
        x = self.terms[1]
        for key in ("price_per100", "award_yield", "accrued_int_per1000"):
            with self.assertRaises(ValueError):
                from_yield({**x, key: "0"})

    def test_each_rolling_shift_matches_an_independent_prefix(self):
        earlier = pd.read_csv(PRIOR / "errors.csv")
        history = pd.concat([earlier, self.data], ignore_index=True)
        for r in self.data.itertuples():
            same = history[history.term == r.term].sort_values("auction")
            for through, shift in [
                ("2026-01-01", r.frozen_shift),
                (r.auction, r.rolling_shift),
            ]:
                last = same[same.auction < through].tail(4)
                self.assertEqual(len(last), 4)
                self.assertAlmostEqual(median(last.prior_error), shift, delta=1e-7)

    def test_same_day_outcomes_cannot_update_a_mark(self):
        old = [
            {
                "id": str(m),
                "auction": f"2025-{m:02}-10",
                "term": "2-Year",
                "prior_error": m,
            }
            for m in range(1, 6)
        ]
        new = [
            {"id": k, "auction": "2026-01-19", "term": "2-Year", "prior_error": 1e6}
            for k in "ab"
        ]
        self.assertEqual([r["rolling_shift"] for r in compare(old, new)], [3.5, 3.5])
        with self.assertRaises(ValueError):
            adjustment(old[:3], "2026-01-01")
        with self.assertRaises(ValueError):
            list(compare(old, new + [new[0]]))
