"""Freeze contractual terms and the dated curve and overnight observations for the study."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URLS = {
    "auctions.json": "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?fields=cusip%2Csecurity_type%2Csecurity_term%2Cauction_date%2Cissue_date%2Cmaturity_date%2Cdated_date%2Cfirst_int_payment_date%2Cfirst_int_period%2Cint_rate%2Cint_payment_frequency%2Cinflation_index_security%2Cfloating_rate%2Creopening%2Ccallable%2Cprice_per100%2Caccrued_int_per1000%2Cstd_int_payment_per1000%2Cannouncemt_date&filter=security_type%3Ain%3A(Note%2CBond)%2Cauction_date%3Agte%3A2005-01-01%2Cauction_date%3Alte%3A2021-12-31&sort=auction_date%2Ccusip&page%5Bsize%5D=10000",
    "fed.csv": "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv",
    "dff.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFF&cosd=2016-01-01&coed=2025-12-31",
}
FIELDS = [
    "cusip",
    "auction_date",
    "issue_date",
    "dated_date",
    "first_int_payment_date",
    "maturity_date",
    "int_rate",
    "std_int_payment_per1000",
    "price_per100",
    "accrued_int_per1000",
    "security_term",
]
CURVES = [
    "Date",
    "BETA0",
    "BETA1",
    "BETA2",
    "BETA3",
    "TAU1",
    "TAU2",
    "SVENY01",
    "SVENY02",
    "SVENY05",
    "SVENY07",
]


def table(path, cols, rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(
        out, fieldnames=cols, lineterminator="\n", extrasaction="ignore"
    )
    writer.writeheader()
    writer.writerows(rows)
    data = out.getvalue().encode()
    path.write_bytes(gzip.compress(data, mtime=0) if path.suffix == ".gz" else data)
    return hashlib.sha256(data).hexdigest()


def build(raw, out):
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((raw / "auctions.json").read_text())
    rows = data["data"]
    assert len(rows) == data["meta"]["total-count"]
    terms = []
    filtering = Counter()
    for r in rows:
        if r["reopening"] != "No":
            reason = "reopening"
        elif r["inflation_index_security"] != "No":
            reason = "indexed"
        elif r["floating_rate"] != "No":
            reason = "floating"
        elif (
            r["callable"] != "No"
            or r["int_payment_frequency"] != "Semi-Annual"
            or r["first_int_period"] != "Normal"
        ):
            reason = "nonstandard"
        else:
            reason = "eligible"
            terms.append(r)
            assert (
                abs(float(r["int_rate"]) * 5 - float(r["std_int_payment_per1000"]))
                < 1e-7
            )
        filtering[reason] += 1
    assert len(terms) == len({r["cusip"] for r in terms})
    f = (raw / "fed.csv").read_text().splitlines()
    start = next(i for i, line in enumerate(f) if line.startswith("Date,BETA0"))
    curves = [
        r
        for r in csv.DictReader(f[start:])
        if "2016-01-01" <= r["Date"] <= "2025-12-31"
        and all(r[k] not in ("", "NA") for k in CURVES)
    ]
    overnight = [
        r
        for r in csv.DictReader((raw / "dff.csv").read_text().splitlines())
        if r["DFF"] not in ("", ".")
    ]
    hashes = {
        "terms": table(
            out / "issues.csv", FIELDS, sorted(terms, key=lambda r: r["cusip"])
        ),
        "curves": table(out / "curves.csv.gz", CURVES, curves),
        "cash": table(out / "overnight.csv.gz", ["observation_date", "DFF"], overnight),
    }
    ledger = {
        "auction_rows": len(rows),
        "filters": dict(filtering),
        "yield_dates": len(curves),
        "overnight_observations": len(overnight),
        "uncompressed_sha256": hashes,
    }
    (out / "coverage.json").write_text(
        json.dumps(ledger, sort_keys=True, indent=2) + "\n"
    )
    return ledger


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, default=ROOT / ".cache/raw")
    p.add_argument("--out", type=Path, default=ROOT / "data")
    p.add_argument("--fetch", action="store_true")
    a = p.parse_args()
    if a.fetch:
        a.raw.mkdir(parents=True, exist_ok=True)
        for key, url in URLS.items():
            subprocess.run(
                ["curl", "-fsSL", "--retry", "3", url, "-o", str(a.raw / key)],
                check=True,
            )
    print(build(a.raw, a.out))
