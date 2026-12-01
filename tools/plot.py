"""Render the client liquidity comparison with consistent units."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from alm.market import ROOT


def main():
    s = json.loads((ROOT / "results/summary.json").read_text())["comparison"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), layout="constrained")
    for k, color, label in [
        ("ladder", "#23726a", "Equal-dollar ladder"),
        ("duration", "#9a4a29", "Duration match"),
        ("dedication", "#46587f", "Cash-flow dedication"),
    ]:
        z = sorted(
            (a for a in s if a["policy"] == k and a["scenario"] == "historical"),
            key=lambda a: a["funding"],
        )
        for pane, metric in zip(ax, ["mean_sales", "mean_missed"], strict=True):
            pane.plot(
                [a["funding"] * 100 for a in z],
                [a[metric] / 1000 for a in z],
                marker="o",
                color=color,
                label=label,
            )
    for pane, title in zip(
        ax, ["Emergency sale proceeds", "Unpaid scheduled cash"], strict=True
    ):
        pane.set(
            title=title,
            xlabel="Initial assets / liability PV (%)",
            ylabel="Mean per cohort ($ thousands)",
            xticks=[98, 100, 102],
        )
        pane.spines[["top", "right"]].set_visible(False)
        pane.grid(axis="y", alpha=0.2)
    fig.legend(
        *ax[0].get_legend_handles_labels(),
        loc="outside lower center",
        ncols=3,
        frameon=False,
    )
    fig.savefig(ROOT / "results/funding.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    main()
