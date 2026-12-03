"""Price protection against earlier liability dates using only inception information."""

import csv
import sys
from datetime import timedelta

import numpy as np
from alm.market import Market, last_business
from alm.policies import construct
from alm.study import Cohort, LIABILITIES


def cumulative_payments(cohort, advance):
    dates = [int((d - timedelta(days=advance)).toordinal()) for d in cohort.dates]
    # Each bond's schedule is known at inception. Earlier coupons fund later payments.
    return np.array(
        [
            [
                b["amounts"][
                    (b["dates"] > cohort.day.toordinal()) & (b["dates"] <= end)
                ].sum()
                for b in cohort.bonds
            ]
            for end in dates
        ]
    )


def minimum(cohort, flows):
    args = (
        "dedication",
        cohort.price,
        cohort.duration,
        cohort.maturities,
        cohort.due,
        flows,
        LIABILITIES,
        cohort.target_duration,
    )
    cost = construct(*args, cohort.liability_pv, 0.00025)[2]
    face, cash, _ = construct(*args, cost, 0.00025)
    return cost, face, cash


def measure():
    market = Market()
    for year in range(2017, 2021):
        for month in (3, 6, 9, 12):
            cohort = Cohort(market, last_business(year, month))
            original, face, cash = minimum(cohort, cumulative_payments(cohort, 0))
            last_cost = original
            for advance in (0, 7, 14, 30):
                flows = cumulative_payments(cohort, advance)
                robust, hedge, reserve = minimum(cohort, flows)
                if (
                    robust < last_cost - 1e-4
                    or min(reserve + flows @ hedge - np.cumsum(LIABILITIES)) < -1e-4
                ):
                    raise ValueError("funding constraints violated")
                last_cost = robust
                shortfall = max(0.0, max(np.cumsum(LIABILITIES) - cash - flows @ face))
                yield (
                    cohort.day,
                    advance,
                    f"{original:.2f}",
                    f"{robust:.2f}",
                    f"{10000 * (robust - original) / cohort.liability_pv:.4f}",
                    f"{shortfall:.2f}",
                )


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        (
            "inception",
            "advance_calendar_days",
            "original_minimum_usd",
            "protected_minimum_usd",
            "extra_bp_original_liability_pv",
            "original_max_cumulative_gap_usd",
        )
    )
    w.writerows(measure())
