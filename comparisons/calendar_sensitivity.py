"""Hold liabilities and market marks fixed while moving bond receipts to the Federal Reserve calendar."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
import QuantLib as ql

from alm.market import contractual
from tools.run import run

FED = ql.UnitedStates(ql.UnitedStates.FederalReserve)


def settlement_flows(first, maturity, rate):
    from alm.market import offset_month

    native = contractual(first, maturity, rate)
    output = []
    for i, (_, amount) in enumerate(native):
        nominal = offset_month(maturity, -6 * (len(native) - i - 1))
        qday = ql.Date(nominal.day, nominal.month, nominal.year)
        output.append((FED.adjust(qday, ql.Following).to_date(), amount))
    return tuple(output)


def main():
    keys = ["inception", "sample", "policy", "scenario", "funding"]
    original = pd.read_csv("results/portfolios.csv")
    with TemporaryDirectory() as tmp, patch("alm.market.contractual", settlement_flows):
        run(Path(tmp))
        revised = pd.read_csv(Path(tmp) / "portfolios.csv")
    joined = original.merge(
        revised, on=keys, suffixes=("_model", "_fed"), validate="one_to_one"
    )
    assert len(joined) == len(original) == len(revised)
    for metric in ("missed_total", "net_sales_total", "ending_surplus"):
        joined["change_" + metric] = joined[metric + "_fed"] - joined[metric + "_model"]
    out = Path("comparisons/calendar-sensitivity.csv")
    joined[keys + [k for k in joined if k.startswith("change_")]].to_csv(
        out, index=False, float_format="%.6f"
    )
    print(f"{len(joined)} matched portfolios with fixed liability dates")


if __name__ == "__main__":
    main()
