"""Value later nominal auctions with the unchanged historical pricing function."""

import argparse
import csv
import hashlib
import io
import json
from bisect import bisect_left
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

from alm.market import ROOT, Market, contractual, mark
from tools.sources import FIELDS, URLS

HERE = Path(__file__).resolve().parent
SOURCE = (
    URLS["auctions.json"]
    .replace("2005-01-01", "2022-01-01")
    .replace("2021-12-31", "2025-12-31")
)


def snapshot(blob, *, start="2022-01-01", end="2025-12-31", url=SOURCE):
    raw = json.loads(blob)
    if len(raw["data"]) != raw["meta"]["total-count"]:
        raise ValueError("incomplete history")
    selected = []
    counts = Counter()
    for row in raw["data"]:
        if not start <= row["auction_date"] <= end:
            raise ValueError("out-of-period award")
        if row["reopening"] != "No":
            counts["reopening"] += 1
        elif row["inflation_index_security"] != "No":
            counts["inflation_linked"] += 1
        elif row["floating_rate"] != "No":
            counts["floating_rate"] += 1
        elif (
            row["callable"] != "No"
            or row["int_payment_frequency"] != "Semi-Annual"
            or row["first_int_period"] != "Normal"
        ):
            counts["nonstandard"] += 1
        else:
            counts["eligible"] += 1
            selected.append(row)
    if len({r["cusip"] for r in selected}) != len(selected):
        raise ValueError("overlapping original issues")
    output = io.StringIO()
    w = csv.DictWriter(
        output, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n"
    )
    w.writeheader()
    w.writerows(sorted(selected, key=lambda x: (x["auction_date"], x["cusip"])))
    terms = output.getvalue()
    manifest = {
        "url": url,
        "downloaded_rows": len(raw["data"]),
        "exclusions_and_kept": counts,
        "normalized_sha256": hashlib.sha256(terms.encode()).hexdigest(),
    }
    return terms, json.dumps(manifest, sort_keys=True, indent=2) + "\n"


def observed(price, accrued):
    # Both terms on $100 face, including amounts accruing before settlement.
    return float(price) + (0 if accrued in ("null", "") else float(accrued) / 10)


def price(market, r):
    issue = date.fromisoformat(r["issue_date"])
    auction = date.fromisoformat(r["auction_date"])
    idx = bisect_left(market.days, auction)
    if not (
        0 < idx < len(market.days) and auction <= issue and market.days[idx] == auction
    ):
        raise ValueError(f"unavailable matching curve: {auction}")
    first = date.fromisoformat(r["first_int_payment_date"])
    maturity = date.fromisoformat(r["maturity_date"])
    coupon = float(r["int_rate"])
    if abs(coupon * 5 - float(r["std_int_payment_per1000"])) > 1e-7:
        raise ValueError("coupon discrepancy")
    flows = contractual(first, maturity, coupon)
    times = np.array([d.toordinal() for d, _ in flows])
    cash = np.array([a for _, a in flows])
    dirty = observed(r["price_per100"], r["accrued_int_per1000"])

    def value(i):
        return mark(market.curves[i], issue, times, cash)[0] * 100

    return {
        "id": r["cusip"],
        "year": auction.year,
        "term": r["security_term"],
        "auction": auction.isoformat(),
        "settlement": issue.isoformat(),
        "prior_curve": market.days[idx - 1].isoformat(),
        "observed": dirty,
        "prior_error": value(idx - 1) - dirty,
        "same_error": value(idx) - dirty,
    }


def summarize(panel):
    eligible = panel.term.isin(["2-Year", "3-Year", "5-Year", "7-Year"])
    segments = [
        ("all", panel),
        ("2-7 years", panel[eligible]),
        ("10-30 years", panel[~eligible]),
    ]
    segments.extend(panel.groupby("year"))
    segments.extend(panel.groupby("term"))
    for key, group in segments:
        a = group.prior_error.abs()
        b = group.same_error.abs()
        yield {
            "group": str(key),
            "issues": len(group),
            "prior_median_abs": a.median(),
            "same_median_abs": b.median(),
            "prior_p90_abs": a.quantile(0.9),
            "same_p90_abs": b.quantile(0.9),
            "prior_median_signed": group.prior_error.median(),
            "same_median_signed": group.same_error.median(),
            "same_closer": int((b < a).sum()),
            "median_paired_reduction": (a - b).median(),
        }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path)
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()

    def check(name, text):
        path = HERE / name
        if args.write:
            path.write_text(text)
        if path.read_text() != text:
            raise ValueError(f"{name} differs from replay")

    if args.fetch or args.source:
        if args.fetch:
            with urlopen(SOURCE, timeout=120) as response:
                blob = response.read()
        else:
            blob = args.source.read_bytes()
        terms, receipt = snapshot(blob)
        check("terms.csv", terms)
        check("manifest.json", receipt)
    data = (HERE / "terms.csv").read_bytes()
    receipt = json.loads((HERE / "manifest.json").read_text())
    if (
        receipt["url"] != SOURCE
        or hashlib.sha256(data).hexdigest() != receipt["normalized_sha256"]
    ):
        raise ValueError("revision mismatch")
    market = Market()
    records = list(csv.DictReader(io.StringIO(data.decode())))
    panel = pd.DataFrame(price(market, r) for r in records)
    if (
        len(panel) != receipt["exclusions_and_kept"]["eligible"]
        or not panel.id.is_unique
        or set(panel.id) & market.bonds.keys()
    ):
        raise ValueError("check issue exclusions")
    check(
        "errors.csv",
        panel.to_csv(index=False, float_format="%.7f", lineterminator="\n"),
    )
    summary = pd.DataFrame(summarize(panel))
    check(
        "cohorts.csv",
        summary.to_csv(index=False, float_format="%.6f", lineterminator="\n"),
    )
    earlier = pd.read_csv(ROOT / "results/auction-check.csv")
    print("Repriced", len(panel), "later auctions. Earlier comparisons:", len(earlier))


if __name__ == "__main__":
    main()
