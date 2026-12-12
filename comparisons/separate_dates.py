"""Separate the funding premium for advancing one payment from advancing all dates."""

import csv
import sys

import numpy as np

from alm.market import Market, last_business
from alm.study import InceptionPortfolio, LIABILITIES
from .payment_dates import cumulative_payments, minimum


def premiums(cohort, days):
    original = cumulative_payments(cohort, 0)
    advanced = cumulative_payments(cohort, days)
    base = minimum(cohort, original)[0]
    all_cost = minimum(cohort, advanced)[0]
    separate = []
    for i in range(len(LIABILITIES)):
        mixed = original.copy()
        mixed[i] = advanced[i]
        cost, face, cash = minimum(cohort, mixed)
        if (
            min(cash + mixed @ face - np.cumsum(LIABILITIES)) < -1e-4
            or not base - 1e-4 <= cost <= all_cost + 1e-4
        ):
            raise ValueError("single deadline hedge failed feasibility or nesting")
        separate.append(max(0.0, cost - base))
    return np.array(separate) * 10000 / cohort.liability_pv, max(
        0.0, all_cost - base
    ) * 10000 / cohort.liability_pv


def measure():
    market = Market()
    for year in range(2017, 2021):
        for month in (3, 6, 9, 12):
            cohort = InceptionPortfolio(market, last_business(year, month))
            for days in (7, 14, 30):
                each, joint = premiums(cohort, days)
                yield dict(
                    inception=cohort.day,
                    advance_days=days,
                    **{f"year_{i + 1}_bp": f"{v:.5f}" for i, v in enumerate(each)},
                    jointly_funded_bp=f"{joint:.5f}",
                    sum_separate_bp=f"{sum(each):.5f}",
                    joint_minus_sum_bp=f"{joint - sum(each):.5f}",
                )


if __name__ == "__main__":
    rows = list(measure())
    w = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
