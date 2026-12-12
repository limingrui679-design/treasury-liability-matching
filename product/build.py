"""Rebuild the browser inputs and independent, non-served SciPy pricing oracle."""

import gzip
import hashlib
import itertools
import json
import subprocess
import sys
from bisect import bisect_right
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parent
ROOT = BASE / ".inputs" / "treasury-liability-matching"
PIN = "acb46a23abdd2cbb713f244334348dd9f317ad0f"
sys.path.insert(0, str(ROOT))

import numpy as np
from alm.market import Market, last_business
from alm.study import InceptionPortfolio, LIABILITIES
from comparisons.payment_dates import cumulative_payments, minimum

DAYS = (0, 7, 14, 30)
SNAPSHOT = ROOT / "data"


def packed(v):
    return json.dumps(v, separators=(",", ":"), allow_nan=False)


def write_ref(cohort):
    flows = [cumulative_payments(cohort, d) for d in DAYS]
    cost0, face0, cash0 = minimum(cohort, flows[0])
    amounts = np.cumsum(LIABILITIES)
    rows = []
    for indexes in itertools.product(range(len(DAYS)), repeat=5):
        a = np.array([flows[j][i] for i, j in enumerate(indexes)])
        cost, face, cash = minimum(cohort, a)
        assert cost >= cost0 - 1e-4 and min(cash + a @ face - amounts) >= -1e-4
        gap = max(0.0, max(amounts - cash0 - a @ face0))
        rows.append([cost, gap])
    return rows


def build():
    assert (
        subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == PIN
    )
    checksums = json.loads((SNAPSHOT / "coverage.json").read_text())["uncompressed_sha256"]
    for label, name in [("terms", "issues.csv"), ("curves", "curves.csv.gz")]:
        raw = (SNAPSHOT / name).read_bytes()
        if name.endswith(".gz"):
            raw = gzip.decompress(raw)
        assert hashlib.sha256(raw).hexdigest() == checksums[label]
    market = Market()
    terms, cohorts, refs = {}, {}, {}
    for y in range(2017, 2021):
        for m in (3, 6, 9, 12):
            day = last_business(y, m)
            c = InceptionPortfolio(market, day)
            for k, b in zip(c.keys, c.bonds):
                if k in terms:
                    continue
                terms[k] = [
                    b["rate"],
                    str(b["maturity_date"]),
                    str(b["issue_date"]),
                    str(b["auction_date"]),
                    [
                        date.fromordinal(int(v)).isoformat()
                        for v in b["dates"]
                        if v > day.toordinal()
                    ],
                ]
            curve_day = market.days[bisect_right(market.days, day) - 1]
            cohorts[str(day)] = dict(
                dates=list(map(str, c.dates)),
                curveDate=str(curve_day),
                params=market.curve(day).tolist(),
                keys=c.keys,
            )
            refs[str(day)] = dict(
                pv=c.liability_pv, ask=(c.price * 1.00025).tolist(), prices=write_ref(c)
            )
    data = dict(
        pin=PIN,
        hashes={k: checksums[k] for k in ("curves", "terms")},
        amounts=LIABILITIES.tolist(),
        terms=terms,
        cohorts=cohorts,
    )
    (BASE / "public" / "treasury-data.js").write_text(
        "// Generated from Treasury auction terms and historical Fed curves. See build.py.\nexport default "
        + packed(data)
        + ";\n"
    )
    (BASE / "public" / "treasury-license.txt").write_bytes((ROOT / "LICENSE").read_bytes())
    with (BASE / "scipy-reference.json.gz").open("wb") as fp:
        with gzip.GzipFile(filename="", fileobj=fp, mode="wb", mtime=0) as f:
            f.write(packed(refs).encode())
    print(
        f'{len(terms)} eligible CUSIPs, {len(cohorts)} starts, {sum(len(r["prices"]) for r in refs.values())} independently solved prices'
    )


if __name__ == "__main__":
    build()
