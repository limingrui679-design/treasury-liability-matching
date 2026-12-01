"""Nominal Treasury cash flows and Svensson zero curve marks, in dollars per dollar of face."""

from bisect import bisect_right
from calendar import monthrange
from datetime import date, timedelta
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

ROOT = Path(__file__).resolve().parents[1]
HOLIDAYS = set(USFederalHolidayCalendar().holidays("2000-01-01", "2065-12-31").date)


def business(d):
    return d.weekday() < 5 and d not in HOLIDAYS


@cache
def following(d):
    while not business(d):
        d += timedelta(days=1)
    return d


def last_business(y, m):
    d = date(y, m, monthrange(y, m)[1])
    while not business(d):
        d -= timedelta(days=1)
    return d


def offset_month(d, months):
    y, m = divmod(d.year * 12 + d.month - 1 + months, 12)
    m += 1
    last = monthrange(y, m)[1]
    return date(
        y, m, last if d.day == monthrange(d.year, d.month)[1] else min(d.day, last)
    )


def contractual(first, maturity, rate):
    # Work backwards from maturity to preserve end-of-month conventions across February.
    sequence = []
    step = 0
    while True:
        d = offset_month(maturity, -6 * step)
        if d < first:
            break
        sequence.append((following(d), rate / 200 + (1.0 if step == 0 else 0.0)))
        step += 1
    if not sequence or offset_month(maturity, -6 * (step - 1)) != first:
        raise ValueError(f"irregular first coupon: {first}, {maturity}")
    return tuple(reversed(sequence))


def zero(params, t):
    a, b, c, d, s, u = params
    t = np.asarray(t, dtype=float)
    if np.any(t <= 0) or s <= 0 or u <= 0:
        raise ValueError("positive maturities and decay required")
    x = t / s
    y = t / u
    first = -np.expm1(-x) / x
    second = -np.expm1(-y) / y
    return (a + b * first + c * (first - np.exp(-x)) + d * (second - np.exp(-y))) / 100


def shift(t, scenario):
    if scenario == "parallel_up":
        return np.full_like(t, 0.01)
    if scenario == "twist":
        return 0.01 * np.clip((3.0 - t) / 3, -1, 1)
    return np.zeros_like(t)


def mark(params, day, dates, amounts, scenario="historical"):
    mask = dates > day.toordinal()
    t = (dates[mask] - day.toordinal()) / 365.25
    if not len(t):
        return 0.0, 0.0
    pv = amounts[mask] * np.exp(-(zero(params, t) + shift(t, scenario)) * t)
    price = float(pv.sum())
    return price, float(t @ pv / price)


class Market:
    def __init__(self, folder=ROOT / "data"):
        df = pd.read_csv(folder / "curves.csv.gz")
        self.days = [date.fromisoformat(d) for d in df.Date]
        self.curves = df[
            ["BETA0", "BETA1", "BETA2", "BETA3", "TAU1", "TAU2"]
        ].to_numpy()
        self.reported = df[["SVENY01", "SVENY02", "SVENY05", "SVENY07"]].to_numpy()
        cash = pd.read_csv(folder / "overnight.csv.gz")
        self.start = date.fromisoformat(cash.observation_date.iloc[0])
        assert all(
            date.fromisoformat(d) == self.start + timedelta(days=n)
            for n, d in enumerate(cash.observation_date)
        )
        self.accumulation = np.r_[1.0, np.cumprod(1 + cash.DFF.to_numpy() / 36000)]
        self.bonds = {}
        for r in pd.read_csv(
            folder / "issues.csv", dtype=str, keep_default_na=False
        ).to_dict("records"):
            fields = {
                k: date.fromisoformat(r[k])
                for k in (
                    "auction_date",
                    "issue_date",
                    "maturity_date",
                    "first_int_payment_date",
                    "dated_date",
                )
            }
            first, mat = fields["first_int_payment_date"], fields["maturity_date"]
            flows = contractual(first, mat, float(r["int_rate"]))
            self.bonds[r["cusip"]] = {
                **fields,
                "rate": float(r["int_rate"]),
                "price_auction": float(r["price_per100"]) / 100,
                "accrued": 0.0
                if r["accrued_int_per1000"] in ("", "null")
                else float(r["accrued_int_per1000"]) / 1000,
                "dates": np.array([d.toordinal() for d, a in flows]),
                "amounts": np.array([a for d, a in flows]),
            }

    def curve(self, day):
        i = bisect_right(self.days, day) - 1
        if i < 0:
            raise ValueError("no prior market curve")
        return self.curves[i]

    def eligible(self, day):
        return [
            k
            for k, r in self.bonds.items()
            if max(r["issue_date"], r["auction_date"]) <= day
            and 0.25 <= (r["maturity_date"] - day).days / 365.25 <= 7
        ]

    def growth(self, start, end, earn=True):
        if end < start:
            raise ValueError("reversed interval")
        if not earn:
            return 1.0
        a = (start - self.start).days
        b = (end - self.start).days
        if not (0 <= a <= b < len(self.accumulation)):
            raise ValueError("overnight observations unavailable")
        return self.accumulation[b] / self.accumulation[a]
