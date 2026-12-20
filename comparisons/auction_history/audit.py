"""Evaluate frozen and sequential prior-issue corrections on the 2026 calendar."""

import argparse
import csv
from collections import defaultdict
from datetime import date
from statistics import median
from types import SimpleNamespace

import numpy as np
import pandas as pd

from alm.market import Market
from comparisons.auction_history.sources import HERE, OVERLAP, START, STOP, verify
from comparisons.auction_transfer.audit import HERE as PRIOR
from comparisons.auction_transfer.audit import price


def extend(market):
    extra = pd.read_csv(HERE / "curves.csv")
    days = market.days + [date.fromisoformat(d) for d in extra.Date]
    x = extra[["BETA0", "BETA1", "BETA2", "BETA3", "TAU1", "TAU2"]].to_numpy()
    if (
        days != sorted(set(days))
        or not np.isfinite(x).all()
        or extra.Date.min() < START
        or extra.Date.max() != STOP
    ):
        raise ValueError("invalid curve extension")
    return SimpleNamespace(days=days, curves=np.vstack([market.curves, x]))


def adjustment(samples, when):
    """Median of the four latest errors strictly before the specified date."""
    before = [s for s in samples if s["auction"] < when]
    past = sorted(before, key=lambda s: s["auction"])[-4:]
    if len({s["auction"] for s in past}) != 4:
        raise ValueError("four distinct earlier events required")
    return median(s["prior_error"] for s in past), past[-1]["auction"]


def compare(archive, new):
    """Exclude awards on the same day even if rows arrive out of order."""
    if any(r["auction"] >= START for r in archive):
        raise ValueError("training period enters holdout")
    history = defaultdict(list)
    seen = set()
    for row in archive:
        history[row["term"]].append(row)
        seen.add(row["id"])
    for r in sorted(new, key=lambda x: (x["auction"], x["id"])):
        if not START <= r["auction"] <= STOP or r["id"] in seen:
            raise ValueError("invalid out-of-time issue")
        h = history[r["term"]]
        frozen, fd = adjustment(h, START)
        rolling, rd = adjustment(h, r["auction"])
        yield {
            **r,
            "frozen_through": fd,
            "rolling_through": rd,
            "frozen_shift": frozen,
            "rolling_shift": rolling,
            "frozen_error": r["prior_error"] - frozen,
            "rolling_error": r["prior_error"] - rolling,
        }
        h.append(r)
        seen.add(r["id"])


def panel():
    rows = verify()
    m = Market()
    with (PRIOR / "terms.csv").open() as f:
        history = [price(m, r) for r in csv.DictReader(f)]
    extended = extend(m)
    new = [price(extended, r) for r in rows]
    if any(r["id"] in m.bonds for r in new):
        raise ValueError("original data overlap")
    return pd.DataFrame(compare(history, new))


def cohorts(frame):
    yield "all", frame
    yield "January-September", frame[frame.auction <= OVERLAP]
    yield "October-November", frame[frame.auction > OVERLAP]
    short = frame.term.isin(["2-Year", "3-Year", "5-Year", "7-Year"])
    yield "2-7 years", frame[short]
    yield "10-30 years", frame[~short]
    yield from frame.groupby("term")


def report(frame):
    for name, f in cohorts(frame):
        e = f.prior_error.abs()
        for k in ("prior", "frozen", "rolling", "same"):
            err = f[k + "_error"].abs()
            delta = e - err
            month = f.auction.str[:7]
            # Keep forecasts fixed. A deletion here measures score concentration.
            omit = [delta[month != m].mean() for m in month.unique()]
            yield {
                "group": name,
                "method": k,
                "issues": len(f),
                "mean_abs": err.mean(),
                "median_abs": err.median(),
                "p90_abs": err.quantile(0.9),
                "mean_paired_reduction": delta.mean(),
                "wins": int((delta > 0).sum()),
                "ties": int((delta == 0).sum()),
                "losses": int((delta < 0).sum()),
                "omit_month_min": min(omit),
                "omit_month_max": max(omit),
            }


def output(frame):
    return frame.to_csv(index=False, float_format="%.7f", lineterminator="\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    data = panel()
    for name, table in (
        ("marks.csv", data),
        ("comparison.csv", pd.DataFrame(report(data))),
    ):
        path = HERE / name
        text = output(table)
        if args.write:
            path.write_text(text)
        if path.read_text() != text:
            raise ValueError(f"{name} differs")
    print(
        "Verified", len(data), "issues with fixed, rolling and uncorrected curve marks."
    )
