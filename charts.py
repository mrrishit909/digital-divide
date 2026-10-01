"""Step 3: charts.

    ./venv/bin/python charts.py   -> charts/01_income.png, 02_rural.png, 03_trend.png, 04_florida.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
R = HERE / "results"
INK, DIM, GRID, BG, BLUE, ORANGE, GRAY = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926", "#9a9a96"
plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
    "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
    "axes.spines.top": False, "axes.spines.right": False,
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13,
    "axes.titlelocation": "left", "axes.titlepad": 12,
})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(HERE / "charts" / name, dpi=150)
    plt.close(fig)


def main():
    (HERE / "charts").mkdir(exist_ok=True)
    s = json.loads((R / "summary.json").read_text())

    inc = pd.read_csv(R / "by_income.csv")
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.bar(inc["income"], 100 * inc["no_subscription"], color=BLUE, width=0.6)
    for i, v in enumerate(inc["no_subscription"]):
        ax.text(i, 100 * v + 0.5, f"{100 * v:.0f}%", ha="center", color=INK, fontsize=10)
    nat = 100 * s["national"]["no_subscription"]
    ax.axhline(nat, color=DIM, linewidth=1, linestyle="--")
    ax.text(5.45, nat + 0.6, f"all households {nat:.1f}%", color=DIM, fontsize=9, ha="right")
    ax.set_ylabel("households with no subscription (%)")
    ax.set_xlabel("household income, US, 2020-2024")
    ax.grid(axis="x", visible=False)
    ax.set_title(r"Households earning \$10-20k are 8 times as likely to be offline as those earning \$75k+")
    save(fig, "01_income.png")

    c = pd.read_csv(R / "coefficients.csv")
    rows = [("nonmetro, next to a metro", "C(rural, Treatment('metro'))[T.nonmetro, next to a metro]"),
            ("nonmetro, remote", "C(rural, Treatment('metro'))[T.nonmetro, remote]")]
    models = [("rurality only", GRAY, "raw gap"), ("all", BLUE, "same income, age, education"), ("all + state", ORANGE, "...and same state")]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    for j, (model, color, label) in enumerate(models):
        for i, (_, term) in enumerate(rows):
            r = c[(c["model"] == model) & (c["term"] == term)].iloc[0]
            yy = i + (j - 1) * 0.22
            ax.hlines(yy, r["lo"], r["hi"], color=color, linewidth=2, alpha=0.7)
            ax.scatter(r["points"], yy, color=color, s=45, zorder=3, label=label if i == 0 else None)
            ax.text(r["hi"] + 0.12, yy, f"+{r['points']:.1f}", va="center", color=INK, fontsize=9)
    ax.set_yticks(range(2), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 7.5)
    ax.axvline(0, color=DIM, linewidth=1)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("percentage points more households offline than metro counties (95% CI)")
    ax.legend(frameon=False, labelcolor=INK, loc="center", fontsize=9)
    ax.set_title("Most of the rural gap is income, age and education; under half is rurality itself")
    save(fig, "02_rural.png")

    t = pd.read_csv(R / "national_trend_1yr.csv")
    fig, ax = plt.subplots(figsize=(10, 3.6))
    for col, color, label in [("no_subscription", BLUE, "no internet subscription"), ("cellular_only", ORANGE, "phone data plan only")]:
        ax.plot(t["year"], 100 * t[col], color=color, linewidth=2, marker="o", markersize=5)
        ax.text(t["year"].iloc[-1] + 0.06, 100 * t[col].iloc[-1], f"{label} {100 * t[col].iloc[-1]:.1f}%", color=INK, va="center", fontsize=10)
        ax.text(t["year"].iloc[0] - 0.06, 100 * t[col].iloc[0], f"{100 * t[col].iloc[0]:.1f}%", color=INK, va="center", ha="right", fontsize=10)
    ax.set_xticks(t["year"])
    ax.set_xlim(2020.6, 2025.6)
    ax.set_ylim(0, 15)
    ax.set_ylabel("share of US households (%)")
    ax.grid(axis="x", visible=False)
    ax.set_title("Fewer households offline each year, but more rely on a phone plan alone (ACS 1-year)")
    save(fig, "03_trend.png")

    fl = pd.read_csv(R / "florida.csv").head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    y = np.arange(len(fl))
    colors = [ORANGE if r.startswith("nonmetro") else BLUE for r in fl["rural"]]
    ax.barh(y, 100 * fl["no_subscription"], color=colors, height=0.6, xerr=100 * fl["no_subscription_moe"], ecolor=DIM)
    ax.set_yticks(y, fl["county"].str.replace(" County", ""))
    flavg = 100 * s["florida"]["no_subscription"]
    ax.axvline(flavg, color=DIM, linewidth=1, linestyle="--")
    ax.text(flavg + 0.3, len(fl) - 0.4, f"Florida {flavg:.1f}%", color=DIM, fontsize=9)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("households with no subscription (%), bars = 90% margin of error; orange = nonmetro")
    ax.set_title("Florida's least-connected counties are small and mostly nonmetro, with wide margins of error")
    save(fig, "04_florida.png")
    print("charts written")


if __name__ == "__main__":
    main()
