"""Crosswalk new-issue auctions between TreasuryDirect and Fiscal Data and verify curve history."""

import argparse
import csv
import gzip
import hashlib
import io
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

from alm.market import ROOT, offset_month
from comparisons.auction_transfer.audit import SOURCE, snapshot
from tools.sources import CURVES, FIELDS, URLS

HERE = Path(__file__).resolve().parent
START, STOP, OVERLAP = "2026-01-01", "2026-11-30", "2026-09-30"
URL = {
    f"{t}.json": f"https://www.treasurydirect.gov/TA_WS/securities/search?format=json&type={t}&startDate={START}&endDate={STOP}&dateField=auctionDate"
    for t in ("Note", "Bond")
}
URL["2026q3.json"] = SOURCE.replace("2022-01-01", START).replace("2025-12-31", OVERLAP)
URL["fed.csv"] = URLS["fed.csv"]


def encode(rows, cols):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode()


def direct(r):
    """Every retained issue is original with regular semiannual coupons."""
    term = int(r["securityTermYear"])
    maturity = date.fromisoformat(r["maturityDate"][:10])
    # Work from maturity, including Feb 28/29 in a month-end coupon family.
    first = offset_month(maturity, 6 - term * 12)
    dated = r["datedDate"][:10]
    if (
        r["firstInterestPaymentLength"] != "Normal"
        or r["frequencyOfInterestPayments"] != "Semi-Annual"
        or r["securityTerm"] != f"{term}-Year"
        or r["pricePerAmount"] != "100"
        or r["standardInterestPaymentPerAmount"] != "1000"
        or (r["accruedInterest"] and r["accruedInterestPerAmount"] != "1000")
        or offset_month(maturity, -term * 12).isoformat() != dated
    ):
        raise ValueError("coupon convention or quoting unit")
    return dict(
        zip(
            FIELDS,
            [
                r["cusip"],
                r["competitiveAuctionCloseDate"][:10],
                r["issueDate"][:10],
                dated,
                first.isoformat(),
                maturity.isoformat(),
                r["interestRate"],
                r["standardInterestPayment"],
                r["highPrice"],
                r["accruedInterest"] or "0",
                r["securityTerm"],
            ],
            strict=True,
        )
    )


def reconcile(rows, other):
    left = {r["cusip"]: r for r in rows if r["auction_date"] <= OVERLAP}
    if len(left) != len(other) or set(left) != {r["cusip"] for r in other}:
        raise ValueError("issue universe differs")
    for r in other:
        for k in FIELDS:
            a, b = left[r["cusip"]][k], r[k]
            if k in (
                "int_rate",
                "price_per100",
                "std_int_payment_per1000",
                "accrued_int_per1000",
            ):
                a, b = Decimal(a), Decimal("0" if b == "null" else b)
            if a != b:
                raise ValueError(f"{r['cusip']} disagrees on {k}")


def curves(data):
    lines = data.decode().splitlines()
    start = next(i for i, t in enumerate(lines) if t.startswith("Date,BETA0"))
    selected = [
        r
        for r in csv.DictReader(lines[start:])
        if "2016-01-01" <= r["Date"] <= STOP
        and all(r[k] not in ("", "NA") for k in CURVES)
    ]
    if [r["Date"] for r in selected] != sorted({r["Date"] for r in selected}):
        raise ValueError("duplicate or unordered curve")
    with gzip.open(ROOT / "data/curves.csv.gz", "rt") as f:
        base = list(csv.DictReader(f))
    prior = [r for r in selected if r["Date"] < START]
    for a, b in zip(prior, base, strict=True):
        if a["Date"] != b["Date"] or any(
            Decimal(a[k]) != Decimal(b[k]) for k in CURVES[1:]
        ):
            raise ValueError("earlier Federal Reserve history was revised")
    return len(base), selected[len(base) :]


def rebuild(read):
    raw = {name: read(name) for name in URL}
    fiscal, info = snapshot(
        raw["2026q3.json"], start=START, end=OVERLAP, url=URL["2026q3.json"]
    )
    rows = []
    counts = {}
    for t in ("Note", "Bond"):
        source = json.loads(raw[t + ".json"])
        counts[t] = len(source)
        for row in source:
            if (
                row["securityType"] != t
                or not START <= row["competitiveAuctionCloseDate"][:10] <= STOP
                or row["reopening"] not in ("Yes", "No")
                or any(
                    row[k] != "No"
                    for k in ("inflationProtected", "floatingRate", "callable")
                )
            ):
                raise ValueError("unexpected issue in nominal search")
            if row["reopening"] == "No":
                rows.append({**direct(row), "award_yield": row["highYield"]})
    rows.sort(key=lambda r: (r["auction_date"], r["cusip"]))
    if len({r["cusip"] for r in rows}) != len(rows):
        raise ValueError("duplicate original")
    reconcile(rows, list(csv.DictReader(io.StringIO(fiscal))))
    n, extra = curves(raw["fed.csv"])
    files = {
        "terms.csv": encode(rows, [*FIELDS, "award_yield"]),
        "curves.csv": encode(extra, CURVES),
        "overlap.csv": fiscal.encode(),
    }
    manifest = {
        "sources": URL,
        "treasury_direct_rows": counts,
        "retained": len(rows),
        "fiscal_data_reconciliation": json.loads(info),
        "previous_curve_rows_reconciled": n,
        "new_curve_rows": len(extra),
        "sha256": {k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
    }
    files["manifest.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()
    return files


def verify():
    ref = json.loads((HERE / "manifest.json").read_text())
    if ref["sources"] != URL:
        raise ValueError("source query changed")
    for k in ("terms.csv", "overlap.csv", "curves.csv"):
        if hashlib.sha256((HERE / k).read_bytes()).hexdigest() != ref["sha256"][k]:
            raise ValueError(f"snapshot changed: {k}")
    rows = list(csv.DictReader((HERE / "terms.csv").read_text().splitlines()))
    reconcile(
        rows, list(csv.DictReader((HERE / "overlap.csv").read_text().splitlines()))
    )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="folder of original downloads")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    def retrieve(k):
        if args.local:
            return (args.local / k).read_bytes()
        with urlopen(URL[k], timeout=90) as response:
            return response.read()

    for k, data in rebuild(retrieve).items():
        if args.write:
            (HERE / k).write_bytes(data)
        if (HERE / k).read_bytes() != data:
            raise ValueError(f"source drift: {k}")
    print("Reconciled source history and", len(verify()), "2026 issues.")
