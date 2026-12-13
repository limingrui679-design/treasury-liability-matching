"""Generate the public comparison module directly from the verified results."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(data):
    core = {k: v for k, v in data.items() if k not in ("details", "rows")}
    d = data["details"]
    views = []
    labels = [r[0] for r in data["rows"]]

    def add(title, caption, rows=None, metric=None, unit=None, digits=None):
        active = rows if rows is not None else data["rows"]
        if len({r[0] for r in active}) != len(active) or len(active) < 2:
            raise ValueError(title)
        for r in active:
            if len(r) == 4 and not r[3][0] <= r[1] <= r[3][1]:
                raise ValueError(r)
        views.append(
            {
                "name": title,
                "note": caption,
                "rows": active,
                "metric": metric or data["metric"],
                "unit": data["unit"] if unit is None else unit,
                "digits": data["digits"] if digits is None else digits,
            }
        )

    tag, teaser, button = (
        "96 portfolios",
        "Liquidity tiers raised the early-payment premium in eight quarters and lowered it in eight.",
        "Compare spreads",
    )
    add(
        "Median premium",
        "Early and original dates use identical price assumptions within each comparison. Spreads vary with issuance rank and time to maturity.",
    )
    for metric, label in [
        ("local_lp_gap", "Total gap"),
        ("lot_cost", "Integer cost"),
        ("search_loss", "Search loss"),
    ]:
        vals = []
        for name, v in zip(labels, d["summary"].values()):
            day, cost = v["largest_early"][metric]
            vals.append([name, cost, "Largest observed on " + day])
        add(
            label,
            "The gap to the continuous lower bound splits into the cost of whole lots and the cost of the local search. Maxima can occur on different dates.",
            vals,
            "Largest early-payment " + label.lower() + " (USD)",
            " USD",
            2,
        )
    for start in range(0, len(d["quarter_ends"]), 4):
        vals = []
        for item in d["quarter_ends"][start : start + 4]:
            rates = [v["premium_bp"] for v in item["scenarios"].values()]
            vals.append(
                [
                    item["start"],
                    round(rates[1] - rates[0], 7),
                    f"Flat {rates[0]:.3f} bp · tiered {rates[1]:.3f} bp · wide {rates[2]:.3f} bp",
                ]
            )
        add(
            vals[0][0][:4] + " · matched mean",
            "Compare the tiered and flat scenarios at the same average spread. The wide spread is shown separately in each row.",
            vals,
            "Tiered minus flat early premium (bp)",
            " bp",
            4,
        )
    core.update(
        {
            "key": "treasury",
            "tag": tag,
            "teaser": teaser,
            "action": button,
            "filter": "Measure",
            "code": "https://github.com/limingrui679-design/treasury-liability-matching/tree/main/product/validation/extension",
            "views": views,
        }
    )
    return core


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--public", type=Path, default=(HERE / "../../public").resolve()
    )
    a = parser.parse_args()
    src = HERE / "results.json"
    module = build(json.loads(src.read_text(encoding="utf-8")))
    text = (
        "// Generated from product/validation/extension/results.json by views.py.\nexport default "
        + json.dumps(module, ensure_ascii=False, indent=2, allow_nan=False)
        + ";\n"
    )
    js = a.public / "extension.js"
    raw = a.public / "extension.json"
    if a.check:
        if (
            js.read_text(encoding="utf-8") != text
            or raw.read_bytes() != src.read_bytes()
        ):
            raise SystemExit("The public views or the machine-readable results changed")
    else:
        js.write_text(text, encoding="utf-8")
        raw.write_bytes(src.read_bytes())
    print(
        len(module["views"]),
        "public views checked" if a.check else "public views generated",
    )


if __name__ == "__main__":
    main()
