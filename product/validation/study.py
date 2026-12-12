"""Evaluate integer Treasury orders, cash repair and quote risk on earlier deadlines."""

import argparse
import gzip
import hashlib
import itertools
import json
import sys
from pathlib import Path
from statistics import median

import numpy as np

HERE = Path(__file__).resolve().parent
LOTS = (100, 1000, 10000)
# One-way mark-up in basis points, fixed fee in dollars per purchased security.
QUOTES = ((2.5, 0), (10, 15), (25, 25))
SCENARIOS = ("base", "medium", "wide")
OFFSETS = tuple(np.array(list(itertools.product((-1, 0, 1, 2), repeat=n))) for n in range(6))


def solve(cohort, flows, lot, targets, dedicated):
    mid = cohort.price
    n = len(mid)
    candidates = {tuple(np.zeros(n, dtype=int))}
    lower = []
    floors = []
    for bp, _ in QUOTES:
        x, _, bound = dedicated(mid * (1 + bp / 10000), flows, np.diff(np.r_[0, targets]))
        lower.append(bound)
        idx = np.flatnonzero(x > 1e-6)
        assert len(idx) <= 5  # basic optimum, at most five active positions
        floors.append(tuple(np.floor(x / lot + 1e-10).astype(int)))
        q = np.zeros((len(OFFSETS[len(idx)]), n), dtype=int)
        q[:, idx] = np.maximum(0, np.array(floors[-1])[idx] + OFFSETS[len(idx)])
        candidates.update(map(tuple, q))
    orders = np.array(sorted(candidates))
    faces = orders * lot
    # Recompute the minimum cash needed after each integer change. Round cash UP.
    gaps = targets - np.einsum("ij,kj->ik", faces, flows)
    reserve = np.ceil(np.maximum(0, gaps.max(axis=1)) * 100 - 1e-6) / 100
    assert np.min(reserve[:, None] - gaps) >= -1e-6
    marks = np.einsum("ij,j->i", faces, mid)
    tickets = np.count_nonzero(faces, axis=1)
    costs = np.array([marks * (1 + b / 10000) + tickets * fee + reserve for b, fee in QUOTES])
    best = costs.min(axis=1)
    floor_costs = np.array(
        [costs[s, np.flatnonzero((orders == f).all(axis=1))[0]] for s, f in enumerate(floors)]
    )
    regret = costs - best[:, None]
    robust = int(np.argmin(regret.max(axis=0)))
    nominal = int(np.argmin(costs[0]))
    assert np.all(best <= floor_costs + 1e-6)
    assert np.all(best >= np.array(lower) - 1e-5)
    assert regret[:, robust].max() <= regret[:, nominal].max() + 1e-6
    # A lower bound for every possible portfolio comes from removing fees and lots.
    assert np.all(np.diff(best) >= -1e-6)
    return {
        "orders": len(orders),
        "lower": np.array(lower),
        "best": best,
        "floor": floor_costs,
        "same": bool(np.all(regret[:, nominal] < 0.005)),
        "nominal_regret": regret[:, nominal].max(),
        "robust_regret": regret[:, robust].max(),
        "robust_costs": costs[:, robust],
        "reserve": reserve[robust],
        "positions": {cohort.keys[i]: int(amt) for i, amt in enumerate(faces[robust]) if amt},
    }


def study(root):
    sys.path.insert(0, str(root))
    from alm.market import Market, last_business
    from alm.policies import dedicated_portfolio
    from alm.study import LIABILITIES, InceptionPortfolio
    from comparisons.payment_dates import cumulative_payments

    source = root / "data"
    hashes = json.loads((source / "coverage.json").read_text())["uncompressed_sha256"]
    for name, key in (
        ("issues.csv", "terms"),
        ("curves.csv.gz", "curves"),
        ("overnight.csv.gz", "cash"),
    ):
        value = (source / name).read_bytes()
        assert (
            hashlib.sha256(gzip.decompress(value) if name.endswith(".gz") else value).hexdigest()
            == hashes[key]
        )
    market = Market()
    summaries = []
    details = []
    by_lot = {lot: [] for lot in LOTS}
    for y, m in itertools.product(range(2017, 2021), (3, 6, 9, 12)):
        c = InceptionPortfolio(market, last_business(y, m))
        matrices = [cumulative_payments(c, a) for a in [0, 30]]
        for lot in LOTS:
            original, early = [
                solve(c, flow, lot, LIABILITIES.cumsum(), dedicated_portfolio) for flow in matrices
            ]
            assert np.all(early["lower"] >= original["lower"] - 1e-6)
            delta = (early["best"] - original["best"]) * 10000 / c.liability_pv
            gap = early["best"] - early["lower"]
            saved = early["floor"] - early["best"]
            assert min(delta) > -1e-6
            by_lot[lot].append((early, delta, gap, saved))
            if lot == 1000:
                details.append(
                    {
                        "inception": str(c.day),
                        "advance_bp": [round(float(x), 4) for x in delta],
                        "cost_usd": [round(float(x), 2) for x in early["best"]],
                        "bound_gap_usd": [round(float(x), 2) for x in gap],
                        "cash_repair_saving_usd": [round(float(x), 2) for x in saved],
                        "base_stays_best": early["same"],
                        "base_regret_usd": round(float(early["nominal_regret"]), 2),
                        "compromise_regret_usd": round(float(early["robust_regret"]), 2),
                        "compromise_cash_usd": float(early["reserve"]),
                        "compromise_face_usd": early["positions"],
                        "compromise_cost_usd": [round(float(x), 2) for x in early["robust_costs"]],
                        "candidates": early["orders"],
                    }
                )
    for lot, values in by_lot.items():
        for k, name in enumerate(SCENARIOS):

            def series(i, k=k, values=values):
                return [float(v[i][k]) for v in values]

            prem, gap, saved = map(series, (1, 2, 3))
            summaries.append(
                {
                    "lot_usd": lot,
                    "quote": name,
                    "median_advance_bp": round(median(prem), 4),
                    "median_gap_usd": round(median(gap), 2),
                    "max_gap_usd": round(max(gap), 2),
                    "median_saving_usd": round(median(saved), 2),
                    "improvements": sum(s > 0.005 for s in saved),
                    "stable_inceptions": sum(x["same"] for x, *_ in values),
                    "max_base_regret_usd": round(
                        max(float(x["nominal_regret"]) for x, *_ in values), 2
                    ),
                    "max_compromise_regret_usd": round(
                        max(float(x["robust_regret"]) for x, *_ in values), 2
                    ),
                }
            )
    return {
        "starts": 16,
        "advance_days": 30,
        "quotes": {name: list(QUOTES[i]) for i, name in enumerate(SCENARIOS)},
        "source_sha256": hashes,
        "summary": summaries,
        "lot_1000": details,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = study(args.root.resolve())
    output = HERE / "results.json"
    if args.check:
        if json.loads(output.read_text()) != data:
            raise SystemExit("Results changed")
        print("All historical cash-flow and quote checks passed.")
    else:
        output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
