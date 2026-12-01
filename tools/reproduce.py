"""Reconstruct the study and compare every row and numeric field with the published ledgers."""

import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from alm.market import ROOT
from tools.check import check
from tools.reserve import run as reserve
from tools.run import run


def main():
    with tempfile.TemporaryDirectory() as tmp, threadpool_limits(limits=1):
        out = Path(tmp)
        fresh = run(out)
        reserve(out / "reserve.csv")
        check(out)
        base = ROOT / "results"
        for file in sorted(base.glob("*.csv*")):
            a = pd.read_csv(file)
            b = pd.read_csv(out / file.name)
            assert list(a) == list(b) and len(a) == len(b)
            for k in a:
                if pd.api.types.is_numeric_dtype(a[k]):
                    np.testing.assert_allclose(
                        a[k], b[k], rtol=1e-8, atol=0.0003, equal_nan=True
                    )
                else:
                    assert a[k].equals(b[k]), (file.name, k)
        ref = json.loads((base / "summary.json").read_text())
        assert [
            (x["policy"], x["cohorts_missing_cash"]) for x in fresh["comparison"]
        ] == [(x["policy"], x["cohorts_missing_cash"]) for x in ref["comparison"]]
    print(
        "All independent portfolio, payment, sale, holdings and observed auction ledgers reproduced."
    )


if __name__ == "__main__":
    main()
