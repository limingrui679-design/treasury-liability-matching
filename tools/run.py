"""Produce holdings, payment-level reconciliations, emergency sales and portfolio comparisons."""

import argparse
import csv
import gzip
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from alm.market import ROOT, Market, last_business, mark, zero
from alm.study import FUNDING, POLICIES, SCENARIOS, Cohort

META = ["inception", "sample", "policy", "scenario", "funding"]
PAY = [
    "pay_date",
    "liability",
    "opening_cash",
    "bond_receipts",
    "earned_interest",
    "net_sales",
    "sale_cost",
    "paid",
    "missed",
    "closing_cash",
    "remaining_bonds",
]


def write(path, cols, rows):
    f = io.StringIO(newline="")
    w = csv.writer(f, lineterminator="\n")
    w.writerow(cols)
    w.writerows(rows)
    body = f.getvalue().encode()
    path.write_bytes(gzip.compress(body, mtime=0) if path.suffix == ".gz" else body)


def run(out):
    m = Market()
    port = []
    pay = []
    baskets = []
    sales = []
    for year in range(2016, 2021):
        for month in (3, 6, 9, 12):
            d = last_business(year, month)
            c = Cohort(m, d)
            for sc in SCENARIOS:
                for policy in POLICIES:
                    for funding in FUNDING:
                        ident = (
                            d.isoformat(),
                            "design" if year == 2016 else "evaluation",
                            policy,
                            sc,
                            funding,
                        )
                        r = c.run(policy, sc, funding)
                        ps = np.array([p[1:] for p in r["payments"]])
                        port.append(
                            (
                                *ident,
                                len(c.keys),
                                c.liability_pv,
                                c.target_duration,
                                r["capital"],
                                r["starting_cash"],
                                r["initial_spread"],
                                r["minimum_dedication"],
                                ps[:, 7].sum(),
                                ps[:, 4].sum(),
                                ps[:, 5].sum(),
                                r["ending_surplus"],
                            )
                        )
                        baskets.extend([(*ident, k, q) for k, q in r["holdings"]])
                        sales.extend([(*ident, *x) for x in r["sales"]])
                        pay.extend([(*ident, *x) for x in r["payments"]])
    out.mkdir(parents=True, exist_ok=True)
    cols = META + [
        "eligible_issues",
        "liability_pv",
        "liability_duration",
        "capital",
        "starting_cash",
        "purchase_cost",
        "minimum_dedication",
        "missed_total",
        "net_sales_total",
        "sale_spread_total",
        "ending_surplus",
    ]
    write(out / "portfolios.csv", cols, port)
    write(out / "payments.csv.gz", META + PAY, pay)
    write(out / "holdings.csv.gz", META + ["cusip", "face_dollars"], baskets)
    write(
        out / "sales.csv.gz",
        META + ["date", "cusip", "face_sold", "mid_per_face", "net_proceeds"],
        sales,
    )
    # Diagnostic only: observed auction prices are published on the auction day.
    checks = []
    for k, b in m.bonds.items():
        d = b["issue_date"]
        if not m.days[0] <= b["auction_date"] <= d <= m.days[-1]:
            continue
        mid = mark(m.curve(b["auction_date"]), d, b["dates"], b["amounts"])[0]
        quoted = b["price_auction"] + b["accrued"]
        checks.append(
            (
                k,
                b["auction_date"],
                d,
                b["maturity_date"],
                quoted,
                mid,
                100 * (mid - quoted),
            )
        )
    write(
        out / "auction-check.csv",
        [
            "cusip",
            "auction",
            "settlement",
            "maturity",
            "observed_dirty_per_face",
            "curve_mark_per_face",
            "difference_per_100",
        ],
        checks,
    )
    df = pd.DataFrame(port, columns=cols)
    ev = df[df["sample"] == "evaluation"]
    comp = []
    for (s, f, p), z in ev.groupby(["scenario", "funding", "policy"]):
        comp.append(
            {
                "scenario": s,
                "funding": f,
                "policy": p,
                "cohorts": len(z),
                "cohorts_missing_cash": int((z.missed_total > 0.01).sum()),
                "mean_missed": float(z.missed_total.mean()),
                "worst_missed": float(z.missed_total.max()),
                "mean_sales": float(z.net_sales_total.mean()),
                "mean_surplus": float(z.ending_surplus.mean()),
                "mean_trade_cost": float(
                    (z.purchase_cost + z.sale_spread_total).mean()
                ),
            }
        )
    diff = np.abs([x[-1] for x in checks])
    curve_err = max(
        float(np.max(np.abs(100 * zero(params, np.array([1.0, 2.0, 5.0, 7.0])) - obs)))
        for params, obs in zip(m.curves, m.reported, strict=True)
    )
    summary = {
        "total_portfolios": len(port),
        "payment_events": len(pay),
        "sale_trades": len(sales),
        "auction_comparisons": len(checks),
        "median_abs_auction_difference_per_100": float(np.median(diff)),
        "p90_abs_auction_difference_per_100": float(np.quantile(diff, 0.9)),
        "published_yield_max_error_percentage_points": curve_err,
        "comparison": comp,
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n"
    )
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / "results")
    a = p.parse_args()
    with threadpool_limits(limits=1):
        s = run(a.out)
    print({k: v for k, v in s.items() if k != "comparison"})
    print(
        [
            x
            for x in s["comparison"]
            if x["funding"] == 1 and x["scenario"] == "historical"
        ]
    )
