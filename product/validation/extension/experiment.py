"""Rerun the full integer search under maturity- and issue-rank-sensitive spreads."""
import argparse
import copy
import csv
import gzip
import hashlib
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

HERE = Path(__file__).resolve().parent
BASE_DIGEST = "7b7768be828b2419020c598b5ecf54ef1d223ddde67f42721b0419987e0298cd"
SCENARIOS = ("uniform", "tiered", "wide")


def prepare(root):
    path = root / "product/validation/replication/experiment.py"
    if hashlib.sha256(path.read_bytes()).hexdigest() != BASE_DIGEST:
        raise ValueError("Expected the published integer solver and witness audit")
    spec = importlib.util.spec_from_file_location("lot_model", path)
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    for file, digest in model.PIN.items():
        blob = (root / "data" / file).read_bytes()
        if hashlib.sha256(gzip.decompress(blob) if file.endswith(".gz") else blob).hexdigest() != digest:
            raise ValueError(f"Unexpected input for {file}")
    with (root / "data/issues.csv").open() as f:
        terms = {r["cusip"]: r["security_term"] for r in csv.DictReader(f)}
    original = json.loads((path.parent / "results.json").read_text())["details"]["quarters"]
    return model, terms, {r["start"]: r for r in original}


def spreads(cohort, terms):
    """Symmetric half spreads in bp. Exclude issues unavailable on the trade date."""
    visible = defaultdict(list)
    for key, issue in cohort.market.bonds.items():
        if max(issue["issue_date"], issue["auction_date"]) <= cohort.day < issue["maturity_date"]:
            visible[terms[key]].append((issue["issue_date"], key))
    ranks = {key: i for entries in visible.values()
             for i, (_, key) in enumerate(sorted(entries, reverse=True), start=1)}
    rank = np.array([ranks[k] for k in cohort.keys])
    recency = np.select([rank == 1, rank <= 3], [1.0, 1.3], default=1.9)
    term = np.select([cohort.maturities <= 2, cohort.maturities <= 5], [1.0, 1.5], default=2.0)
    score = recency * term
    tiered = 2.5 * score / score.mean()
    assert abs(tiered.mean() - 2.5) < 1e-10 and np.ptp(tiered) > 0
    return {"uniform": np.full(len(rank), 2.5), "tiered": tiered, "wide": tiered * 4}


def load_baskets(file):
    stored = {}
    with file.open() as stream:
        for r in csv.DictReader(stream):
            key = (r["day"], int(r["advance"]), r["scenario"])
            bucket = stored.setdefault(key, {})
            assert r["issue"] not in bucket
            bucket[r["issue"]] = int(r["amount"])
    return stored


def solve_case(cohort, flows, bp, due, days, model, stored, baskets, name):
    from alm.policies import dedicated_portfolio
    from study import solve

    ask = cohort.price * (1 + bp / 10000)
    # Pass a normalized price to the published search, whose base markup is 2.5 bp.
    # This makes the base ask exactly the requested price on each security.
    adjusted = copy.copy(cohort)
    adjusted.price = cohort.price if name == "uniform" else ask / model.ASK
    assert max(abs(adjusted.price * model.ASK - ask)) < 1e-12
    candidate = solve(adjusted, flows, model.LOT, due, dedicated_portfolio)
    lp, local = candidate["lower"][0], candidate["best"][0]
    lots, cash, optimum = model.integer_fit(adjusted.price, flows, due, lp, local)
    model.verify_witness(adjusted, days, due, lots, cash, optimum)
    prefix = (cohort.day.isoformat(), days, name)
    if stored is not None:
        basket = stored.pop(prefix)
        cash = basket.pop("cash_cents")
        assert set(basket).issubset(cohort.keys) and all(q > 0 for q in basket.values())
        lots = np.array([basket.get(k, 0) for k in cohort.keys])
        model.verify_witness(adjusted, days, due, lots, cash, optimum)
    assert abs(ask @ lots * model.LOT + cash / 100 - optimum) < 0.001
    assert min(flows @ lots * model.LOT + cash / 100 - due) >= -1e-6
    baskets.append((*prefix, "cash_cents", cash))
    baskets.extend((*prefix, cohort.keys[i], int(lots[i])) for i in np.flatnonzero(lots))
    return lp, local, optimum, lots, cash


def solve_all(root, check):
    from alm.market import Market, last_business
    from alm.study import LIABILITIES, InceptionPortfolio
    from comparisons.payment_dates import cumulative_payments

    model, terms, baseline = prepare(root)
    path = HERE / "orders.csv"
    stored = load_baskets(path) if check else None
    baskets, records = [], []
    market, due = Market(), LIABILITIES.cumsum()
    for y in range(2017, 2021):
        for m in (3, 6, 9, 12):
            c = InceptionPortfolio(market, last_business(y, m))
            day = c.day.isoformat()
            bp = spreads(c, terms)
            results = {}
            for days, tag in ((0, "original"), (30, "early")):
                flows = cumulative_payments(c, days)
                for name in SCENARIOS:
                    lp, local, optimum, lots, cash = solve_case(
                        c, flows, bp[name], due, days, model, stored, baskets, name)
                    if name == "uniform":
                        ref = baseline[day][tag]
                        assert abs(lp - ref["continuous"]) < 0.001
                        assert abs(local - ref["local"]) < 0.001
                        assert abs(optimum - ref["integer"]) < 0.001
                        fixed = (lots, cash)
                    repriced = (c.price * (1 + bp[name] / 10000)) @ fixed[0] * model.LOT + fixed[1] / 100
                    assert repriced >= optimum - 0.001
                    if name == "wide":
                        assert optimum >= results["tiered"][tag]["integer"] - 0.001
                    result = results.setdefault(name, {})
                    result[tag] = {
                        "integer": float(optimum), "continuous": float(lp), "local": float(local),
                        "local_lp_gap": float(local - lp), "lot_cost": float(optimum - lp),
                        "search_loss": float(local - optimum), "rebalance_gain": float(repriced - optimum),
                    }
                    if days:
                        premium = (optimum - result["original"]["integer"]) * 10000 / c.liability_pv
                        assert premium >= -1e-6
                        result["premium_bp"] = round(float(premium), 5)
                        result["ask_markup_bp_range"] = [round(float(v), 5) for v in [bp[name].min(), bp[name].max()]]
            for plan in results.values():
                for tag in ("original", "early"):
                    plan[tag] = {k: round(v, 4) for k, v in plan[tag].items()}
            records.append({"start": day, "scenarios": results})
            print(day, flush=True)
    assert len(records) == 16 and not stored
    if not check:
        with path.open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["day", "advance", "scenario", "issue", "amount"])
            writer.writerows(baskets)
    return records


def analyze(records):
    by_start = {r["start"]: r["scenarios"] for r in records}
    summary = {}
    for name in SCENARIOS:
        plans = [r[name] for r in by_start.values()]
        deltas = [round(r[name]["premium_bp"] - r["uniform"]["premium_bp"], 5) for r in by_start.values()]
        cases = [p[tag] for p in plans for tag in ("original", "early")]
        metrics = {}
        for field in ("local_lp_gap", "lot_cost", "search_loss", "rebalance_gain"):
            day = max(by_start, key=lambda d: by_start[d][name]["early"][field])
            metrics[field] = [day, by_start[day][name]["early"][field]]
        summary[name] = {
            "largest_early": metrics, "median_premium_bp": round(median(p["premium_bp"] for p in plans), 5),
            "positive_premiums": sum(p["premium_bp"] > 0 for p in plans),
            "premiums_higher_than_flat": sum(v > 0 for v in deltas),
            "premiums_lower_than_flat": sum(v < 0 for v in deltas),
            "median_paired_change_bp": round(median(deltas), 5),
            "median_rebalance_gain": round(median(c["rebalance_gain"] for c in cases), 4),
            "rebalance_saves_over_cent": sum(c["rebalance_gain"] > 0.01 for c in cases),
        }
    return summary


def report(records):
    summary = analyze(records)
    rows = []
    for name, label in zip(SCENARIOS, ("Flat 2.5 bp", "Tiered 2.5 bp mean", "Tiered 10 bp mean")):
        s = summary[name]
        day, gap = s["largest_early"]["local_lp_gap"]
        rows.append([label, s["median_premium_bp"], f"Largest early gap ${gap:.2f} on {day}"])
    return {
        "title": "Do tiered spreads change the price of paying early?",
        "answer": "At the same mean markup, tiering raised the premium on eight dates and lowered it on eight. Paying early cost more in all 48 comparisons, with September 2018 retaining the largest local-to-continuous gap.",
        "metric": "Median early-payment premium (basis points)",
        "unit": " bp", "digits": 3, "rows": rows,
        "method": "Re-solve 32 schedules under each of three quote rules. At each start, rank securities by issue recency within tenor and group them by remaining maturity. Compare a flat 2.5 bp ask markup with tiers averaging 2.5 and 10 bp on the same issues.",
        "boundary": "Issue dates, terms and yield curves are historical. Recency proxies liquidity. Spreads are stress assumptions. Turnover, actual dealer quotes and fill quality are unobserved.",
        "source": "US Treasury auction terms and Federal Reserve nominal curves",
        "sourceUrl": "https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/",
        "details": {"summary": summary, "quarter_ends": records},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    sys.path[:0] = [str(args.root.resolve()), str(args.root.resolve() / "product/validation")]
    result = report(solve_all(args.root, args.check))
    output = HERE / "results.json"
    if args.check:
        if json.loads(output.read_text()) != result:
            raise SystemExit("Treasury study differs")
    else:
        output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["answer"])
