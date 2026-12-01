"""Compare a rounded fixed liquidity reserve with each cohort's quoted, zero-carry dedication cost."""

import argparse
from pathlib import Path

import numpy as np

from alm.market import ROOT, Market, last_business
from alm.policies import construct
from alm.study import LIABILITIES, Cohort
from tools.run import write


def run(out):
    market = Market()
    rows = []
    for year in range(2017, 2021):
        for month in (3, 6, 9, 12):
            c = Cohort(market, last_business(year, month))
            for spread in (0.00025, 0.0025):
                at_cost = construct(
                    "dedication",
                    c.price,
                    c.duration,
                    c.maturities,
                    c.due,
                    c.cashflow.cumsum(axis=0),
                    LIABILITIES,
                    c.target_duration,
                    c.liability_pv,
                    spread,
                )[2]
                # Independent contractual check at the exact minimum and the rounded 20 bp reserve.
                for name, budget in [
                    ("minimum", at_cost),
                    ("fixed_20bp", c.liability_pv * 1.002),
                ]:
                    face, cash, _ = construct(
                        "dedication",
                        c.price,
                        c.duration,
                        c.maturities,
                        c.due,
                        c.cashflow.cumsum(axis=0),
                        LIABILITIES,
                        c.target_duration,
                        budget,
                        spread,
                    )
                    margin = (
                        cash + c.cashflow.cumsum(axis=0) @ face - np.cumsum(LIABILITIES)
                    )
                    if name == "minimum":
                        assert margin.min() > -0.0002
                    rows.append(
                        [
                            c.day.isoformat(),
                            spread,
                            name,
                            budget,
                            at_cost,
                            10000 * (at_cost / c.liability_pv - 1),
                            float(margin.min()),
                        ]
                    )
    write(
        out,
        [
            "inception",
            "half_spread",
            "reserve",
            "budget",
            "minimum_cost",
            "needed_bp",
            "minimum_cumulative_margin",
        ],
        rows,
    )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / "results/reserve.csv")
    a = p.parse_args()
    rows = run(a.out)
    for s in (0.00025, 0.0025):
        z = [r for r in rows if r[1] == s and r[2] == "fixed_20bp"]
        print(
            s,
            min(r[5] for r in z),
            max(r[5] for r in z),
            sum(r[6] >= -0.0002 for r in z),
        )
