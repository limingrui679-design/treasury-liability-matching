"""Check coupons, settlements and dated corrections before building the issue panel."""

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
M = HERE.parents[1] / "comparisons/auction_history"


def rows(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def near(x, y, tol=0.0000006):
    if abs(float(x) - float(y)) > tol:
        raise ValueError(f"Does not match: {x}, {y}")


def build():
    terms = rows(M / "terms.csv")
    if len(terms) != 55 or len({r["cusip"] for r in terms}) != 55:
        raise ValueError("Incomplete terms")
    for r in terms:
        first, issue, start = map(
            date.fromisoformat,
            [r["first_int_payment_date"], r["issue_date"], r["dated_date"]],
        )
        fraction = Decimal((issue - start).days) / (first - start).days
        n = 2 * int(r["security_term"].split("-")[0])
        coupon = Decimal(r["int_rate"]) / 2
        y = Decimal(r["award_yield"]) / 200
        # Roll a coupon bond back from par by recursion, independent of the summation code.
        pv = Decimal(100)
        for _ in range(n - 1):
            pv = (pv + coupon) / (1 + y)
        accrued = round(coupon * fraction * 10, 5)
        clean = round((pv + coupon) / (1 + y * (1 - fraction)) - accrued / 10, 6)
        if accrued != Decimal(r["accrued_int_per1000"]) or clean != Decimal(
            r["price_per100"]
        ):
            raise ValueError("Price check " + r["cusip"])
    earlier = rows(M.parent / "auction_transfer/errors.csv")
    marks = rows(M / "marks.csv")
    if [r["id"] for r in marks] != [r["cusip"] for r in terms] or len(earlier) != 238:
        raise ValueError("Issue match")
    for i, r in enumerate(marks):
        for label, stop in (("rolling", r["auction"]), ("frozen", "2026-01-01")):
            chosen = [
                q
                for q in earlier + marks[:i]
                if q["term"] == r["term"] and q["auction"] < stop
            ][-4:]
            if len(chosen) != 4 or chosen[-1]["auction"] != r[label + "_through"]:
                raise ValueError("Historical window")
            adj = median(float(q["prior_error"]) for q in chosen)
            near(adj, r[label + "_shift"], 1.1e-7)
            near(float(r["prior_error"]) - adj, r[label + "_error"], 1.6e-7)
    for r in rows(M / "comparison.csv"):
        target = r["group"]

        def keep(v, target=target):
            if target == "all":
                return True
            if target == "January-September":
                return v["auction"] < "2026-10"
            if target == "October-November":
                return v["auction"] >= "2026-10"
            if target in ("2-7 years", "10-30 years"):
                return (int(v["term"].split("-")[0]) <= 7) == (target == "2-7 years")
            return v["term"] == target

        err = [abs(float(v[r["method"] + "_error"])) for v in marks if keep(v)]
        near(len(err), r["issues"], 0)
        near(mean(err), r["mean_abs"], 1.1e-7)
        near(median(err), r["median_abs"], 1.1e-7)
    return [
        [
            r["auction"],
            r["id"],
            int(r["term"].split("-")[0]),
            *(
                int(Decimal(r[x + "_error"]) * 10_000_000)
                for x in ("prior", "frozen", "rolling", "same")
            ),
        ]
        for r in marks
    ]


def main():
    import json
    import sys

    out = HERE.parent / "public" / "decision-data.js"
    args = sys.argv[1:]
    if args not in ([], ["--write"]):
        raise SystemExit("Expected no arguments or --write for a rebuild")
    payload = build()
    content = (
        "export const measurements = "
        + json.dumps(payload, separators=(",", ":"), allow_nan=False)
        + ";\n"
    )
    if args == ["--write"]:
        out.write_text(content, encoding="utf-8")
    if content != out.read_text(encoding="utf-8"):
        raise ValueError("Replay differs from the delivered data")
    print("Verified decision study · 55 issues and 110 historical corrections")


if __name__ == "__main__":
    main()
