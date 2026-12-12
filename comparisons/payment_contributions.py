"""Exact Shapley cost allocation for advancing five liability dates together."""

import csv
import math
import sys

import numpy as np

from alm.market import Market, last_business
from alm.study import LIABILITIES, InceptionPortfolio

from .payment_dates import cumulative_payments, minimum


def allocate(cohort, days):
    normal = cumulative_payments(cohort, 0)
    earlier = cumulative_payments(cohort, days)
    n = len(LIABILITIES)
    prices = {}
    for mask in range(1 << n):
        changed = [(mask >> i) & 1 for i in range(n)]
        matrix = np.where(np.array(changed, dtype=bool)[:, None], earlier, normal)
        cost, face, cash = minimum(cohort, matrix)
        if min(cash + matrix @ face - np.cumsum(LIABILITIES)) < -1e-4:
            raise ArithmeticError("infeasible coalition")
        prices[mask] = cost
    scale = 10000 / cohort.liability_pv
    total = (prices[(1 << n) - 1] - prices[0]) * scale
    parts = []
    for i in range(n):
        swings = [
            (mask, (prices[mask | 1 << i] - price) * scale)
            for mask, price in prices.items()
            if not mask & (1 << i)
        ]
        if min(v for _, v in swings) < -1e-4:
            raise ArithmeticError("tightening a deadline reduced price")
        fair = sum(v / (n * math.comb(n - 1, mask.bit_count())) for mask, v in swings)
        parts.append(
            (
                i + 1,
                fair,
                swings[0][1],
                min(v for _, v in swings),
                max(v for _, v in swings),
            )
        )
    if not math.isclose(sum(r[1] for r in parts), total, abs_tol=1e-5):
        raise ArithmeticError("allocated costs do not reconcile to joint cost")
    return total, parts


def measure():
    m = Market()
    for year in range(2017, 2021):
        for month in (3, 6, 9, 12):
            c = InceptionPortfolio(m, last_business(year, month))
            for days in (7, 14, 30):
                joint, parts = allocate(c, days)
                for i, fair, single, low, high in parts:
                    yield {
                        "scenario": f"{c.day} / {days} days / year {i}",
                        "joint_bp": f"{joint:.5f}",
                        "attributed_bp": f"{fair:.5f}",
                        "standalone_bp": f"{single:.5f}",
                        "least_marginal_bp": f"{low:.5f}",
                        "greatest_marginal_bp": f"{high:.5f}",
                    }


if __name__ == "__main__":
    rows = list(measure())
    out = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
