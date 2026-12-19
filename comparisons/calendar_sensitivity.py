"""Hold liabilities and market marks fixed while moving bond receipts to the Federal Reserve calendar."""

import argparse
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
import QuantLib as ql

from alm.market import contractual
from tools.run import run

FED = ql.UnitedStates(ql.UnitedStates.FederalReserve)
KEYS = ["inception", "sample", "policy", "scenario", "funding"]
VALUES = ["change_missed_total", "change_net_sales_total", "change_ending_surplus"]
REFERENCE = Path("comparisons/calendar-sensitivity.csv")
# Half the six-decimal reporting unit plus 1e-9 USD for subtracting two ledger balances.
MAX_GAP = Decimal("0.000000501")


def verify(actual, expected):
    """Compare unrounded deltas to the published interval for each mandate."""
    for name, frame in (("replay", actual), ("reference", expected)):
        if list(frame.columns) != KEYS + VALUES or frame.empty:
            raise ValueError(f"Unexpected {name} schema or empty table")
        if frame.isna().any().any() or frame.duplicated(KEYS).any():
            raise ValueError(f"Missing value or duplicate portfolio in {name}")
    actual = actual.set_index(KEYS).sort_index()
    expected = expected.set_index(KEYS).sort_index()
    if not actual.index.equals(expected.index):
        raise ValueError("Portfolio identities differ")
    largest = Decimal(0)
    for column in VALUES:
        for key, raw in actual[column].items():
            a = Decimal(str(raw))
            b = Decimal(str(expected.at[key, column]))
            if not (a.is_finite() and b.is_finite()):
                raise ValueError(f"Nonfinite {column} at {key}")
            gap = abs(a - b)
            if gap > MAX_GAP:
                raise ValueError(f"Mismatch in {column} at {key}: {a} vs {b}")
            largest = max(largest, gap)
    return largest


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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify without replacing the table")
    args = parser.parse_args()
    original = pd.read_csv("results/portfolios.csv")
    with TemporaryDirectory() as tmp, patch("alm.market.contractual", settlement_flows):
        run(Path(tmp))
        revised = pd.read_csv(Path(tmp) / "portfolios.csv")
    joined = original.merge(
        revised, on=KEYS, suffixes=("_model", "_fed"), validate="one_to_one"
    )
    if not len(joined) == len(original) == len(revised) == 900:
        raise ValueError("Expected the same 900 portfolios in both calendars")
    for metric in ("missed_total", "net_sales_total", "ending_surplus"):
        joined["change_" + metric] = joined[metric + "_fed"] - joined[metric + "_model"]
    deltas = joined[KEYS + VALUES]
    if args.check:
        largest = verify(deltas, pd.read_csv(REFERENCE))
        print(f"Verified {deltas[VALUES].size} changes, largest rounding gap USD {largest}")
    else:
        deltas.to_csv(REFERENCE, index=False, float_format="%.6f")
    print(f"{len(joined)} matched portfolios with fixed liability dates")


if __name__ == "__main__":
    main()
