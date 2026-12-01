"""Independently build nominal coupon schedules with QuantLib and locate calendar differences."""

import csv
from collections import Counter, defaultdict
from datetime import date

import QuantLib as ql

from alm.market import contractual


def to_ql(d):
    return ql.Date(d.day, d.month, d.year)


def measure():
    calendar = ql.UnitedStates(ql.UnitedStates.FederalReserve)
    counts = defaultdict(Counter)
    with open("data/issues.csv") as f:
        for r in csv.DictReader(f):
            first, maturity = (
                date.fromisoformat(r[k])
                for k in ("first_int_payment_date", "maturity_date")
            )
            rate = float(r["int_rate"])
            native = contractual(first, maturity, rate)
            # Define identical nominal, on-cycle coupons. QuantLib handles tenor and following-day adjustment.
            dates = (
                ql.Schedule(
                    to_ql(first),
                    to_ql(maturity),
                    ql.Period(6, ql.Months),
                    ql.NullCalendar(),
                    ql.Unadjusted,
                    ql.Unadjusted,
                    ql.DateGeneration.Backward,
                    ql.Date.isEndOfMonth(to_ql(maturity)),
                )
                if first != maturity
                else [to_ql(first)]
            )
            raw = [
                (
                    calendar.adjust(d, ql.Following).to_date(),
                    rate / 200 + (d == to_ql(maturity)),
                )
                for d in dates
            ]
            if len(raw) != len(native):
                raise ValueError((r["cusip"], len(raw), len(native)))
            group = counts[r["security_term"]]
            group["issues"] += 1
            for (day, value), (ref, ref_value) in zip(native, raw, strict=True):
                group["coupons"] += 1
                group["dates_equal"] += int(day == ref)
                group["amounts_equal"] += int(abs(value - ref_value) < 1e-12)
                group["max_shift"] = max(group["max_shift"], abs((day - ref).days))
    return [
        "original_term",
        "securities",
        "coupon_payments",
        "same_pay_date",
        "same_cash_per_face",
        "largest_day_difference",
    ], [
        [
            term,
            c["issues"],
            c["coupons"],
            c["dates_equal"],
            c["amounts_equal"],
            c["max_shift"],
        ]
        for term, c in sorted(counts.items())
    ]


if __name__ == "__main__":
    import csv
    import sys

    columns, records = measure()
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(columns)
    output.writerows(records)
