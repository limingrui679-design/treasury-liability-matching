"""Translate checked study outputs into public comparison views."""

import json
import math
import sys
from pathlib import Path


def row(name, val, note, ci=None):
    return [name, val, *(ci or [None, None]), note]


def chart(
    label,
    axis,
    unit,
    note,
    question,
    read,
    rows,
    goal=0,
    step=0.1,
    precision=2,
    lower=False,
):
    assert rows and len({r[0] for r in rows}) == len(rows)
    assert all(math.isfinite(r[1]) and (r[2] is None or r[3] >= r[2]) for r in rows)
    return dict(
        id=label.lower().replace(" ", "-"),
        label=label,
        axis=axis,
        unit=unit,
        note=note,
        question=question,
        read=read,
        rows=rows,
        goal=goal,
        step=step,
        precision=precision,
        direction="le" if lower else "ge",
    )


def story(tag, title, lead, source, method, scope, views):
    return dict(
        tag=tag,
        title=title,
        lead=lead,
        source=source,
        method=method,
        scope=scope,
        views=views,
    )


def build(x):
    labels = {100: "$100", 1000: "$1,000", 10000: "$10,000"}
    by = lambda s: [t for t in x["summary"] if t["quote"] == s]
    assert by("base")[1]["improvements"] == 15

    def costs(k):
        return [
            row(
                labels[t["lot_usd"]],
                t["median_saving_usd"],
                f"Cheaper at {t['improvements']} of {x['starts']} starts",
            )
            for t in by(k)
        ]

    return story(
        "16 starting dates · Five liabilities",
        "What does a tradable portfolio cost?",
        "Advancing five payments by 30 days changes the funding need. With $1,000 lots, the integer allocation beats rounding down and adding cash on 15 of 16 start dates. The median saving is $53.18.",
        "US Treasury · dated securities and curve snapshots · simulated execution",
        "Start from the continuous solution, then search integer lots and fund residual deficits with cash. Reprice candidate portfolios under three assumed quotes. Compare each feasible cost with a continuous lower bound over the full universe.",
        "The candidate search supplies a feasible portfolio and a bound on the cost gap. A better integer portfolio may exist. Dealer markups and ticket charges are scenarios. Actual execution costs would require contemporaneous quotes.",
        [
            chart(
                "Base quote",
                "Median saving over rounding down",
                "USD saved",
                "Buy markup 2.5 basis points. No fixed ticket fee. Rows show trade denominations.",
                "How much is reallocation worth?",
                "Here a larger minimum lot makes simple rounding more expensive. Assess whether the savings justify implementing a second allocation step.",
                costs("base"),
                50,
                5,
                2,
            ),
            chart(
                "Wide quote",
                "Median saving with higher costs",
                "USD saved",
                "Buy markup 25 basis points plus $25 per ticket. Same 16 start dates.",
                "Is the saving robust to fees?",
                "The median improvement remains positive across the three denominations. Each saving compares integer allocation to rounding under the same quote.",
                costs("wide"),
                50,
                5,
                2,
            ),
            chart(
                "Cost bound",
                "Largest gap above the continuous bound",
                "USD gap",
                "Base quote. A smaller gap gives a tighter certificate of solution quality.",
                "How far could this be from optimal?",
                "The worst gap reflects the cost of indivisibility as well as the search. It bounds the possible saving from a better feasible solution.",
                [
                    row(
                        labels[t["lot_usd"]],
                        t["max_gap_usd"],
                        f"Median gap ${t['median_gap_usd']:.2f}",
                    )
                    for t in by("base")
                ],
                100,
                5,
                2,
                True,
            ),
            chart(
                "Robust choice",
                "Worst extra cost on the tested quote grid",
                "USD regret",
                "For each lot size, compare a base-quote purchase with a minimax compromise.",
                "Would you change the initial portfolio?",
                "Regret compares a fixed purchase with the cheapest candidate under each quote. Compare both choices at the same lot size before paying to hedge execution risk.",
                [
                    row(
                        labels[t["lot_usd"]] + " " + n,
                        t[key],
                        f"{t['stable_inceptions']} starts keep the base solution across quotes",
                    )
                    for t in by("base")
                    for n, key in [
                        ("base", "max_base_regret_usd"),
                        ("robust", "max_compromise_regret_usd"),
                    ]
                ],
                300,
                5,
                2,
                True,
            ),
        ],
    )


HERE = Path(__file__).resolve().parent
MODEL = {
    "name": "Treasury Matching",
    "key": "treasury",
    "ink": "#154a4c",
    "pale": "#e3eeec",
    "bg": "#142f31",
    "accent": "#ecd69c",
    "headline": "What does rounding cost?",
    "context": "16 start dates  /  five payments",
    "cap": "Median saving over rounding down",
    "nav": "Trading costs",
    "repo": "https://github.com/limingrui679-design/treasury-liability-matching/tree/main/product/validation",
}


def payload():
    base = json.loads((HERE / "results.json").read_text())
    return dict(**MODEL, **build(base))


if __name__ == "__main__":
    data = payload()
    out = HERE / "evidence.json"
    if "--check" in sys.argv:
        if data != json.loads(out.read_text()):
            raise SystemExit("Public view differs from the study")
    else:
        out.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    print(data["key"], len(data["views"]), "comparisons")
