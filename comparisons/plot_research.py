"""Render the public figure from the committed results with matplotlib."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

bg, ink, acc, aux = ("#f9f5e9", "#172f31", "#9f442b", "#2a6b65")
with Path(__file__).with_name("separate-dates.csv").open() as fp:
    rows = list(csv.DictReader(fp))
plt.rcParams.update(
    {
        "font.size": 12,
        "font.family": "DejaVu Sans",
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
    }
)
fig, ax = plt.subplots(figsize=(10.5, 4.05), facecolor=bg)
fig.subplots_adjust(left=0.09, right=0.95, top=0.77, bottom=0.2)
ax.set_facecolor(bg)
fig.text(
    0.055,
    0.92,
    "2018-09-28 · 30 days earlier".upper(),
    fontsize=10,
    fontweight="bold",
    color=acc,
)
fig.text(0.055, 0.83, "Price of bringing cash forward", fontsize=20, fontweight="bold")
ax.spines[:].set_visible(False)
r = next(
    (r for r in rows if r["inception"] == "2018-09-28" and r["advance_days"] == "30")
)
xx = ["Year " + str(j) for j in range(1, 6)] + ["Joint", "Sum separate"]
yy = [float(r[f"year_{j}_bp"]) for j in range(1, 6)] + [
    float(r["jointly_funded_bp"]),
    float(r["sum_separate_bp"]),
]
bars = ax.bar(xx, yy, color=[aux] * 5 + [acc, "#786f54"], width=0.55)
ax.bar_label(bars, labels=[f"{v:.2f}" for v in yy], padding=3, fontsize=10)
ax.set_ylim(0, max(yy) * 1.16)
ax.set_ylabel("Basis points")
fig.savefig(
    Path(__file__).resolve().parents[1] / "showcase/comparison.png",
    dpi=125,
    facecolor=bg,
)
plt.close(fig)
