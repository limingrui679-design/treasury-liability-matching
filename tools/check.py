"""Independently reconcile cash, security balances, publication eligibility and duration using the public ledgers."""

import argparse
import gzip
import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from alm.market import ROOT, Market, mark
from tools.run import META


def close(a, b, dol=0.0002):
    np.testing.assert_allclose(a, b, rtol=1e-12, atol=dol)


def check(out):
    m = Market()
    man = json.loads((ROOT / "data/coverage.json").read_text())
    for k, name in {
        "terms": "issues.csv",
        "curves": "curves.csv.gz",
        "cash": "overnight.csv.gz",
    }.items():
        data = (ROOT / "data" / name).read_bytes()
        if name.endswith("gz"):
            data = gzip.decompress(data)
        assert hashlib.sha256(data).hexdigest() == man["uncompressed_sha256"][k]
    portfolios = pd.read_csv(out / "portfolios.csv")
    payments = pd.read_csv(out / "payments.csv.gz")
    hold = pd.read_csv(out / "holdings.csv.gz")
    sales = pd.read_csv(out / "sales.csv.gz")
    summary = json.loads((out / "summary.json").read_text())
    assert (
        len(portfolios) == 900
        and len(payments) == 4500
        and summary["payment_events"] == 4500
    )
    assert (
        portfolios.groupby(META).size().eq(1).all()
        and payments.groupby(META).size().eq(5).all()
    )
    assert (
        len(portfolios[portfolios["sample"] == "evaluation"].inception.unique()) == 16
    )
    close(
        payments.opening_cash
        + payments.bond_receipts
        + payments.earned_interest
        + payments.net_sales,
        payments.paid + payments.closing_cash,
    )
    close(payments.paid + payments.missed, payments.liability)
    assert (
        payments[["closing_cash", "net_sales", "paid", "missed"]].min().min() >= -1e-6
    )
    rp = portfolios.set_index(META).sort_index()
    pp = payments.groupby(META)
    close(pp.missed.sum(), rp.missed_total)
    close(pp.net_sales.sum(), rp.net_sales_total)
    close(pp.closing_cash.last() + pp.remaining_bonds.last(), rp.ending_surplus)
    si = sales.groupby(META + ["date"]).net_proceeds.sum()
    tab = payments.set_index(META + ["pay_date"])
    si.index.names = tab.index.names
    close(si.reindex(tab.index, fill_value=0), tab.net_sales)
    holdings = {k: g for k, g in hold.groupby(META)}
    face_sold = sales.groupby(META + ["cusip"]).face_sold.sum()
    issued = hold.set_index(META + ["cusip"]).face_dollars
    assert np.all(face_sold <= issued.reindex(face_sold.index) + 1e-6)
    for k, g in holdings.items():
        row = rp.loc[k]
        d = date.fromisoformat(k[0])
        curve = m.curve(d)
        spread = 0.0025 if k[3] == "wide_spread" else 0.00025
        total = duration = 0.0
        for entry in g.itertuples():
            b = m.bonds[entry.cusip]
            assert (
                b["auction_date"] <= b["issue_date"] <= d
                and 0.25 <= (b["maturity_date"] - d).days / 365.25 <= 7
            )
            price, dur = mark(curve, d, b["dates"], b["amounts"])
            total += entry.face_dollars * price
            duration += entry.face_dollars * price * dur
        close(total * (1 + spread) + row.starting_cash, row.capital)
        if k[2] == "duration":
            close(duration / total, row.liability_duration)
        if (
            k[2] == "dedication"
            and row.capital >= row.minimum_dedication - 0.0001
            and k[3] == "zero_carry"
        ):
            assert row.net_sales_total < 0.001 and row.missed_total < 0.001
    for b in m.bonds.values():
        close(b["amounts"][-1], 1 + b["rate"] / 200)
        close(b["amounts"][:-1], b["rate"] / 200)
    assert summary["published_yield_max_error_percentage_points"] < 0.00006
    assert len(pd.read_csv(out / "auction-check.csv")) == summary["auction_comparisons"]
    reserve = pd.read_csv(out / "reserve.csv")
    assert (
        len(reserve) == 64
        and reserve[reserve.reserve == "minimum"].minimum_cumulative_margin.min()
        > -0.0002
    )
    print(
        f"Verified {len(rp)} capital budgets, {len(payments)} payments and {len(sales)} security sales."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / "results")
    check(p.parse_args().out)
