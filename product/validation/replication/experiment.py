"""Separate search loss from the true lot premium by solving all 32 funding problems."""
import argparse
import csv
import gzip
import hashlib
import json
import sys
from datetime import timedelta
from pathlib import Path
from statistics import median

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

HERE = Path(__file__).resolve().parent
LOT = 1000
ASK = 1.00025
TICK = 0.625
PIN = {
    "issues.csv": "3b7273eb7ee879e07398f59d026821efdf6056850776102348916c66d5af59ee",
    "curves.csv.gz": "ca25b34b55c3ba4d14bdb981fc38a401407acaffdbcba10b57f27ac78d409631",
    "overnight.csv.gz": "ea47060b1afdf6954b7b7dd66dde5eac8ef24e5efc18618d7c3ad3084bd8d328",
}


def integer_fit(prices, flows, due, floor, local):
    """Fund the entire schedule with nonnegative integer lots and cent-rounded cash."""
    ticks = flows * LOT / TICK
    rhs = due / TICK
    assert np.max(abs(ticks - np.rint(ticks))) < 1e-7 and np.all(rhs == np.rint(rhs))
    # One $1.25 cash pair covers two ticks, a final $0.63 covers one.
    # All other dollar deficits lie between ticks and never bind.
    n = len(rhs)
    matrix = np.column_stack((np.rint(ticks), np.full(n, 2), np.ones(n), -np.eye(n)))
    cost = np.r_[prices * LOT * ASK, 1.25, 0.63, np.zeros(n)]
    lp = linprog(cost, A_eq=matrix, b_eq=rhs)
    assert lp.success and abs(lp.fun - floor) < 1e-5
    # No solution beating the local portfolio can spend more than its LP gap
    # on a single column's reduced cost. Retain all near-zero reduced costs.
    red = cost - lp.eqlin.marginals @ matrix
    assert min(red) > -1e-7
    ub = np.full(len(cost), np.inf)
    positive = red > 1e-9
    ub[positive] = np.floor((local - floor + 1e-5) / red[positive])
    ub[len(prices) + 1] = 1
    active = ub > 0
    # Expose the total number of matured lots as integer variables. The two
    # block rows sum back to the original payment constraints after scaling.
    matured = np.column_stack(((ticks > 1000).astype(int), np.zeros((n, n + 2))))
    assert np.all(matured[:, :len(prices)] == (ticks >= 1600))
    matrix = np.block([[matrix - 1600 * matured, 1600 * np.eye(n)],
                       [matured, -np.eye(n)]])
    rhs = np.r_[rhs, np.zeros(n)]
    active = np.r_[active, np.ones(n, dtype=bool)]
    upper = np.r_[ub, np.full(n, np.inf)]
    cost = np.r_[cost, np.zeros(n)]
    solve = milp(cost[active], integrality=1, bounds=Bounds(0, upper[active]),
                 constraints=LinearConstraint(matrix[:, active], rhs, rhs),
                 options={"mip_rel_gap": 1e-11, "node_limit": 50000})
    if not solve.success:
        raise RuntimeError(solve.message)
    witness = np.zeros(len(cost), dtype=int)
    witness[active] = np.rint(solve.x).astype(int)
    assert min(witness) >= 0 and np.array_equal(matrix @ witness, rhs)
    best = cost @ witness
    assert floor - 1e-5 <= best <= local + 1e-5
    assert abs(best - solve.fun) < 1e-5 and abs(best - solve.mip_dual_bound) < 0.001
    cash = 125 * witness[len(prices)] + 63 * witness[len(prices) + 1]
    return witness[:len(prices)], int(cash), best


def verify_witness(cohort, days, due, lots, cents, best):
    """Independently walk dated coupon/principal payments without the MILP matrix."""
    assert len(lots) == len(cohort.keys) and min(lots) >= 0 and cents >= 0
    assert np.array_equal(lots, np.rint(lots)) and int(cents) == cents
    received = np.zeros(len(due))
    ends = [(date - timedelta(days=days)).toordinal() for date in cohort.dates]
    value = cents / 100
    for j in np.flatnonzero(lots):
        face = lots[j] * LOT
        value += cohort.price[j] * face * ASK
        bond = cohort.bonds[j]
        for day, rate in zip(bond["dates"], bond["amounts"]):
            if day > cohort.day.toordinal():
                for i, deadline in enumerate(ends):
                    if day <= deadline:
                        received[i] += rate * face
    assert min(received + cents / 100 - due) >= -1e-6
    assert cents == max(0, int(np.ceil(max(due - received) * 100 - 1e-5)))
    assert abs(value - best) < 0.001


def run(root, check):
    from alm.market import Market, last_business
    from alm.policies import dedicated_portfolio
    from alm.study import LIABILITIES, InceptionPortfolio
    from comparisons.payment_dates import cumulative_payments
    from study import solve

    for file, digest in PIN.items():
        blob = (root / "data" / file).read_bytes()
        if hashlib.sha256(gzip.decompress(blob) if file.endswith(".gz") else blob).hexdigest() != digest:
            raise ValueError(f"Unexpected digest for {file}")
    orders_file = HERE / "orders.csv"
    saved = {}
    if check:
        with orders_file.open() as stream:
            for row in csv.DictReader(stream):
                key = (row["start"], int(row["advance_days"]))
                basket = saved.setdefault(key, {})
                assert row["issue"] not in basket
                basket[row["issue"]] = int(row["amount"])
    market, records, orders = Market(), [], []
    due = LIABILITIES.cumsum()
    for year in range(2017, 2021):
        for month in (3, 6, 9, 12):
            c = InceptionPortfolio(market, last_business(year, month))
            iso = c.day.isoformat()
            entry = {"start": iso, "eligible": len(c.keys)}
            costs = []
            for days, label in ((0, "original"), (30, "early")):
                flows = cumulative_payments(c, days)
                base = solve(c, flows, LOT, due, dedicated_portfolio)
                floor, local = base["lower"][0], base["best"][0]
                lots, cents, best = integer_fit(c.price, flows, due, floor, local)
                verify_witness(c, days, due, lots, cents, best)
                if check:
                    # A new solver can return a different tied witness.
                    basket = saved.pop((iso, days))
                    hand = basket.pop("cash_cents")
                    assert set(basket).issubset(c.keys) and all(v > 0 for v in basket.values())
                    stored = np.array([basket.get(k, 0) for k in c.keys])
                    verify_witness(c, days, due, stored, hand, best)
                orders.append((iso, days, "cash_cents", cents))
                orders.extend((iso, days, c.keys[j], int(lots[j])) for j in np.flatnonzero(lots))
                entry[label] = {k: round(float(v), 4) for k, v in {
                    "local": local, "continuous": floor, "integer": best,
                    "total_gap": local - floor, "search_loss": local - best,
                    "lot_premium": best - floor,
                }.items()}
                costs.append(np.array([local, best]))
            premiums = (costs[1] - costs[0]) / c.liability_pv * 10000
            assert min(premiums) >= -1e-6
            entry.update(local_bp=round(float(premiums[0]), 5), optimal_bp=round(float(premiums[1]), 5))
            records.append(entry)
    assert len(records) == 16 and not saved
    if not check:
        with orders_file.open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["start", "advance_days", "issue", "amount"])
            writer.writerows(orders)
    return records


def report(records):
    ranked = sorted(records, key=lambda r: -r["early"]["total_gap"])
    rows = [[r["start"], r["early"]["search_loss"],
             f"Gap ${r['early']['total_gap']:.2f} · lot constraint ${r['early']['lot_premium']:.2f}"] for r in ranked[:6]]
    first = ranked[0]["early"]
    return {
        "title": "How much of the funding gap comes from the search?",
        "answer": f"At the largest early-payment gap, broader search recovered ${first['search_loss']:.2f} of ${first['total_gap']:.2f}. Lot sizes and cash rounding explain the remaining ${first['lot_premium']:.2f}. Local search cost more on all 16 early schedules.",
        "metric": "Local cost above integer optimum (USD)",
        "unit": "", "digits": 2, "rows": rows,
        "method": "Solve five payment constraints at each of 16 starts, on time and 30 days early, with $1,000 lots and a 2.5 bp markup. Compare the original local search to all eligible Treasury issues. Audit each basket against dated payments and require a solver gap below $0.001. The chart shows the six widest early gaps to the continuous bound.",
        "boundary": "Issue terms and historical curves are observed. Prices use fitted curves with an assumed markup. These hypothetical funding costs assume zero carry and no ticket fees.",
        "source": "US Treasury auction terms and Federal Reserve nominal curves",
        "sourceUrl": "https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/",
        "details": {"schedules_checked": 2 * len(records), "quarters": records,
                    "median_premium_bp": {x: round(median(r[x] for r in records), 6) for x in ("local_bp", "optimal_bp")},
                    "median_early_search_loss_usd": round(median(r["early"]["search_loss"] for r in records), 5)},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sys.path[:0] = [str(args.root.resolve()), str(args.root.resolve() / "product/validation")]
    records = run(args.root, args.check)
    assert all(x["early"]["search_loss"] > 0 for x in records)
    result = report(records)
    target = HERE / "results.json"
    if args.check:
        if json.loads(target.read_text()) != result:
            raise SystemExit("Recomputed results differ")
    else:
        target.write_text(json.dumps(result, indent=2) + "\n")
    print(result["answer"])
