"""
DK2 electricity prices 2019-2025: what they mean for district heating and flexible demand.

Run:  python price_analysis.py
Writes results/price_statistics.csv and figures/*.png
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
RES = os.path.join(HERE, "results")
os.makedirs(FIG, exist_ok=True)
os.makedirs(RES, exist_ok=True)

HP_COP = 3.2       # large district heating heat pump
HP_TARIFF = 15.0   # EUR/MWh_e grid tariff and tax on heat pump electricity
HP_VOM = 2.0       # EUR/MWh heat


def load():
    df = pd.read_csv(os.path.join(HERE, "..", "data", "hourly_inputs_2019_2025.csv.gz"),
                     parse_dates=["HourUTC"])
    df["local"] = df.HourUTC.dt.tz_convert("Europe/Copenhagen")
    df["date"] = df.local.dt.date
    df["month"] = df.local.dt.month
    df["hp_heat_cost"] = (df.price_dk2 + HP_TARIFF) / HP_COP + HP_VOM
    return df


def statistics(df):
    def per_year(g):
        p = g.price_dk2
        daily = g.groupby("date").price_dk2
        return pd.Series({
            "mean": p.mean(),
            "P10": p.quantile(0.10),
            "P50": p.median(),
            "P90": p.quantile(0.90),
            "std": p.std(),
            "negative_hours": int((p < 0).sum()),
            "hours_above_150": int((p > 150).sum()),
            "mean_daily_spread": (daily.max() - daily.min()).mean(),
            "wind_capture_ratio": (p * g.wind_cf).sum() / g.wind_cf.sum() / p.mean(),
            "hp_heat_cost_mean": g.hp_heat_cost.mean(),
            "hp_heat_cost_P90": g.hp_heat_cost.quantile(0.90),
            "winter_to_summer_price": g[g.month.isin([12, 1, 2])].price_dk2.mean()
            / g[g.month.isin([6, 7, 8])].price_dk2.mean(),
        })
    return df.groupby("year").apply(per_year)


# ---------- charts ----------
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": MUTED,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "figure.dpi": 150, "axes.axisbelow": True,
})


def fig_duration(df, path):
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    years = sorted(df.year.unique())
    for i, y in enumerate(years):
        p = np.sort(df[df.year == y].price_dk2.to_numpy())[::-1]
        ax.plot(np.arange(len(p)), p, color=SERIES[i], lw=2 if y in (2022, 2024) else 1.4, label=str(y))
    ax.axhline(0, color=INK, lw=1)
    ax.set_ylim(-80, 500)
    ax.set_xlim(0, 8784)
    ax.set_xlabel("Hours of the year, sorted from highest to lowest price")
    ax.set_ylabel("DK2 day-ahead price (EUR/MWh)")
    ax.set_title("Price duration curves, DK2, 2019-2025 (axis cut at 500 EUR/MWh)", loc="left",
                 fontsize=11, color=INK)
    ax.legend(frameon=False, ncol=4, fontsize=8.5, loc="upper right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_year_metrics(stats, path):
    years = stats.index.astype(str)
    x = np.arange(len(years))
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.9))
    panels = (
        ("negative_hours", "Hours with negative prices", "{:.0f}"),
        ("wind_capture_ratio", "Wind capture ratio\n(price earned by wind / average price)", "{:.2f}"),
        ("mean_daily_spread", "Average daily price spread\n(max minus min, EUR/MWh)", "{:.0f}"),
    )
    for ax, (col, title, fmt) in zip(axes, panels):
        v = stats[col].to_numpy()
        ax.bar(x, v, color=SERIES[0], width=0.6)
        ax.set_xticks(x)
        ax.set_xticklabels(years, fontsize=8.5)
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.grid(axis="x", visible=False)
        for xi, vi in zip(x, v):
            ax.text(xi, vi, fmt.format(vi), ha="center", va="bottom", fontsize=8, color=INK)
        if col == "wind_capture_ratio":
            ax.set_ylim(0, 1.1)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_monthly_heat_cost(df, path):
    m = df.groupby(["year", "month"]).hp_heat_cost.mean().unstack(0)
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    for i, y in enumerate(m.columns):
        ax.plot(m.index, m[y], color=SERIES[i], lw=2 if y in (2022, 2024) else 1.4, marker="o",
                markersize=3, label=str(y))
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(list("JFMAMJJASOND"))
    ax.set_ylabel("EUR per MWh heat")
    ax.set_title(f"Running cost of heat from a large heat pump (COP {HP_COP}, tariff {HP_TARIFF:.0f} EUR/MWh), "
                 "monthly mean", loc="left", fontsize=10.5, color=INK)
    ax.legend(frameon=False, ncol=4, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    df = load()
    stats = statistics(df)
    stats.to_csv(os.path.join(RES, "price_statistics.csv"), float_format="%.2f")
    fig_duration(df, os.path.join(FIG, "price_duration_curves.png"))
    fig_year_metrics(stats, os.path.join(FIG, "price_metrics_by_year.png"))
    fig_monthly_heat_cost(df, os.path.join(FIG, "heat_pump_heat_cost_monthly.png"))
    pd.set_option("display.width", 200)
    print(stats.round(2).to_string())
    return stats


if __name__ == "__main__":
    main()
