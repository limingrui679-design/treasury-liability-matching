"""Independent coupon-date price check using only the reported award yield."""

import argparse
from datetime import date
from decimal import Decimal, localcontext

from comparisons.auction_history.sources import HERE, encode, verify


def from_yield(row):
    d0, settle, first = [
        date.fromisoformat(row[f])
        for f in ("dated_date", "issue_date", "first_int_payment_date")
    ]
    n = 2 * int(row["security_term"].split("-")[0])
    if not d0 <= settle < first or n <= 0:
        raise ValueError("invalid first period")
    with localcontext() as ctx:
        ctx.prec = 36
        f = Decimal((settle - d0).days) / (first - d0).days
        c = Decimal(row["int_rate"]) / 2
        y = Decimal(row["award_yield"]) / 200
        # Value on the first coupon date just before that payment.
        first_value = sum(c / (1 + y) ** i for i in range(n)) + 100 / (1 + y) ** (n - 1)
        dirty = first_value / (1 + y * (1 - f))
        accrued = (10 * c * f).quantize(Decimal("0.00001"))
        clean = (dirty - accrued / 10).quantize(Decimal("0.000001"))
        if accrued != Decimal(row["accrued_int_per1000"]) or clean != Decimal(
            row["price_per100"]
        ):
            raise ValueError(f"inconsistent published quote {row['cusip']}")
    return {
        "cusip": row["cusip"],
        "elapsed": (settle - d0).days,
        "period": (first - d0).days,
        "award_yield": row["award_yield"],
        "accrued_per_1000": accrued,
        "clean_per_100": clean,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    results = [from_yield(row) for row in verify()]
    data = encode(results, list(results[0]))
    out = HERE / "quotes.csv"
    if p.parse_args().write:
        out.write_bytes(data)
    if data != out.read_bytes():
        raise ValueError("price check changed")
    print(
        "Reproduced",
        len(results),
        "clean quotes and accruals to publication precision.",
    )
