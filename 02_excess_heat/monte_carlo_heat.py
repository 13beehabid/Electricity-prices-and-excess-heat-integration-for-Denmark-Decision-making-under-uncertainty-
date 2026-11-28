"""
Monte Carlo and Sobol analysis of the break-even price a district heating network can pay
for excess heat from onshore electrolysis, for two network types.

Run:  python monte_carlo_heat.py
"""

import os
import sys
import numpy as np
import pandas as pd
from scipy.stats import qmc
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from SALib.sample import sobol as sobol_sample
from SALib.analyze import sobol as sobol_analyze

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from heat_model import FIXED, BASE_UNCERTAIN, load_hourly, annual_values, npv_and_breakeven  # noqa: E402

FIG = os.path.join(HERE, "figures")
RES = os.path.join(HERE, "results")
os.makedirs(FIG, exist_ok=True)
os.makedirs(RES, exist_ok=True)

N = 6000
SEED = 7
CHUNK = 100
H2_MWH_E_PER_KG = (33.33 / 1000) / 0.67   # electricity per kg H2 at 67% efficiency

SCENARIOS = {
    "Conventional network (booster heat pump)": dict(FIXED, low_temp=False),
    "Low-temperature network (direct use)": dict(FIXED, low_temp=True),
}
SHORT = {"Conventional network (booster heat pump)": "conventional",
         "Low-temperature network (direct use)": "low_temp"}

UNCERTAIN = {
    "flh":         (4300, 4750, 5000),
    "heat_ratio":  (0.18, 0.24, 0.28),
    "cop_boost":   (4.5, 5.5, 7.0),
    "cop_alt":     (2.6, 3.2, 3.8),
    "el_tariff":   (8, 15, 25),
    "price_mult":  (0.7, 1.0, 1.3),
    "c_bio":       (30, 40, 55),
    "hp_share":    (0.3, 0.6, 0.9),
    "mustrun":     (0.30, 0.45, 0.60),
    "dist_km":     (0.5, 3.0, 10.0),
    "pipe_cost":   (1.5e6, 2.5e6, 4.0e6),
    "boost_capex": (0.4e6, 0.6e6, 0.9e6),
    "alt_capex":   (0.8e6, 1.1e6, 1.5e6),
    "cap_credit":  (0.0, 0.2, 0.5),
    "elec_life":   (8, 15, 25),
}
LABELS = {
    "flh": "Electrolyser full load hours", "heat_ratio": "Recoverable heat per MWh",
    "cop_boost": "Booster heat pump COP", "cop_alt": "Own heat pump COP",
    "el_tariff": "Electricity tariff for heat pumps", "price_mult": "Electricity price level",
    "c_bio": "Biomass heat cost", "hp_share": "Network electrification share",
    "mustrun": "Must-run base load", "dist_km": "Distance to network",
    "pipe_cost": "Pipe cost per km", "boost_capex": "Booster heat pump capex",
    "alt_capex": "Own heat pump capex", "cap_credit": "Capacity credit",
    "elec_life": "Electrolyser operating life",
}


def tri(u, a, c, b):
    fc = (c - a) / (b - a)
    return np.where(u < fc, a + np.sqrt(u * (b - a) * (c - a)), b - np.sqrt((1 - u) * (b - a) * (b - c)))


def to_params(u, names):
    return {k: tri(u[:, i], *UNCERTAIN[k]) for i, k in enumerate(names)}


def evaluate(p, arr, fx, rng):
    """Chunked evaluation. Returns dict of per-draw outputs."""
    n = len(next(iter(p.values())))
    outs = {k: [] for k in ("breakeven", "used_share", "capture", "src_per_kg")}
    for s in range(0, n, CHUNK):
        sl = slice(s, min(n, s + CHUNK))
        pc = {k: v[sl] for k, v in p.items()}
        ann = annual_values(pc, arr, fx)
        res = npv_and_breakeven(pc, ann, rng, fx)
        outs["breakeven"].append(res["breakeven_price"])
        share = ann["src_used_mwh"].sum(1) / ann["src_avail_mwh"].sum(1)
        outs["used_share"].append(share)
        outs["capture"].append(ann["capture_ratio"].mean(1))
        outs["src_per_kg"].append(pc["heat_ratio"] * share * H2_MWH_E_PER_KG)
    return {k: np.concatenate(v) for k, v in outs.items()}


def run():
    years, arr = load_hourly()
    names = list(UNCERTAIN)
    u = qmc.LatinHypercube(d=len(names), seed=SEED).random(N)
    p = to_params(u, names)

    rows, results = [], {}
    for scen, fx in SCENARIOS.items():
        out = evaluate(p, arr, fx, np.random.default_rng(SEED))
        results[scen] = out
        be = out["breakeven"]
        # Highest LCOH credit the network can fund: break-even price x heat sold per kg H2
        credit = np.maximum(be, 0) * out["src_per_kg"]
        out["lcoh_credit"] = credit
        rows.append({
            "scenario": scen,
            "breakeven_P10": np.percentile(be, 10), "breakeven_P50": np.percentile(be, 50),
            "breakeven_P90": np.percentile(be, 90),
            "P(breakeven > 0)": (be > 0).mean(), "P(breakeven >= 30)": (be >= 30).mean(),
            "heat_used_share_P50": np.percentile(out["used_share"], 50),
            "capture_ratio_mean": out["capture"].mean(),
            "lcoh_credit_P10": np.percentile(credit, 10), "lcoh_credit_P50": np.percentile(credit, 50),
            "lcoh_credit_P90": np.percentile(credit, 90),
        })
    summary = pd.DataFrame(rows)
    summary.to_csv(os.path.join(RES, "summary_heat.csv"), index=False, float_format="%.3f")

    sobol = {}
    for scen, fx in SCENARIOS.items():
        problem = {"num_vars": len(names), "names": names, "bounds": [[0, 1]] * len(names)}
        us = sobol_sample.sample(problem, 512, calc_second_order=False, seed=SEED)
        y = evaluate(to_params(us, names), arr, fx, np.random.default_rng(SEED))["breakeven"]
        si = sobol_analyze.analyze(problem, y, calc_second_order=False, seed=SEED)
        df = pd.DataFrame({"parameter": names, "S1": si["S1"], "ST": si["ST"], "ST_conf": si["ST_conf"]})
        df = df.sort_values("ST", ascending=False)
        df.to_csv(os.path.join(RES, f"sobol_breakeven_{SHORT[scen]}.csv"), index=False, float_format="%.3f")
        sobol[scen] = df
    return years, arr, summary, results, sobol


# ---------- charts ----------
C = {"conv": "#257de0", "lt": "#f47230", "ink": "#191919", "muted": "#666666", "grid": "#e6e6e6",
     "band": "#efefef", "c3": "#00b894"}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": C["muted"],
    "axes.labelcolor": C["ink"], "xtick.color": C["muted"], "ytick.color": C["muted"],
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": C["grid"], "grid.linewidth": 0.8, "figure.dpi": 150, "axes.axisbelow": True,
})


def fig_breakeven(results, path):
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    # Benchmarks for what heat costs to produce with the network's alternatives:
    # levelised cost of heat from large heat pumps and electric boilers (Danish Energy Agency
    # technology data; IEA levelised cost of heating), and the Danish price cap on surplus heat.
    ax.axvspan(30, 70, color=C["band"], zorder=0)
    ax.text(41, 0.05, "Cost of heat from\nheat pumps and\nelectric boilers\n(30-70 EUR/MWh)", ha="center",
            fontsize=8.5, color=C["muted"])
    cap = 110 * 3.6 / 7.46  # 110 DKK/GJ (2024) in EUR/MWh
    ax.axvline(cap, color=C["muted"], lw=1, ls="--")
    ax.text(cap + 1, 0.5, "Danish surplus-heat\nprice cap 2024\n(110 kr/GJ,\nabout 53 EUR/MWh)",
            fontsize=8.5, color=C["muted"])
    for (scen, out), col in zip(results.items(), (C["conv"], C["lt"])):
        x = np.sort(out["breakeven"])
        ax.plot(x, np.arange(1, len(x) + 1) / len(x), color=col, lw=2, label=scen)
    ax.axvline(0, color=C["ink"], lw=1)
    ax.set_xlim(-60, 80)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Break-even price the network can pay for excess heat (EUR/MWh)")
    ax.set_ylabel("Probability break-even is at or below x")
    ax.set_title("What excess heat from electrolysis is worth to a district heating network",
                 loc="left", fontsize=11, color=C["ink"])
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_sobol(sobol, path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2))
    for ax, (scen, df), col in zip(axes, sobol.items(), (C["conv"], C["lt"])):
        d = df.head(8).sort_values("ST")
        y = np.arange(len(d))
        ax.barh(y, d["ST"].clip(lower=0), color=col, height=0.55)
        ax.set_yticks(y)
        ax.set_yticklabels([LABELS[k] for k in d["parameter"]], fontsize=9)
        ax.set_xlim(0, max(0.6, d["ST"].max() * 1.15))
        ax.set_xlabel("Total-order Sobol index")
        ax.set_title(scen, loc="left", fontsize=10.5, color=C["ink"])
        for yi, v in zip(y, d["ST"]):
            if v >= 0.04:
                ax.text(v + 0.01, yi, f"{v:.2f}", va="center", fontsize=8.5, color=C["ink"])
        ax.grid(axis="y", visible=False)
    fig.suptitle("What drives the break-even heat price (top 8 inputs)", x=0.01, ha="left",
                 fontsize=11, color=C["ink"])
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_monthly(arr, years, path, year=2024):
    """Base case, conventional network: when heat is available versus when it can be used."""
    from heat_model import demand_profile
    fx = dict(FIXED, low_temp=False)
    yi = list(years).index(year)
    one = {k: v[yi:yi + 1] for k, v in arr.items()}
    p = BASE_UNCERTAIN
    cf = one["wind_cf"]
    load = np.minimum(1.0, cf * p["flh"] / cf.sum())
    q_src = fx["elec_mw"] * load[0] * p["heat_ratio"]
    q_del = q_src * p["cop_boost"] / (p["cop_boost"] - 1)
    demand, mean_mw = demand_profile(one["temp_c"], fx)
    absorbable = np.maximum(0, demand[0] - p["mustrun"] * mean_mw)
    el = one["price_dk2"][0] * p["price_mult"] + p["el_tariff"]
    c_hp = np.maximum(0, el / p["cop_alt"] + fx["alt_vom"])
    c_alt = p["hp_share"] * np.minimum(c_hp, p["c_bio"]) + (1 - p["hp_share"]) * p["c_bio"]
    c_b = el / p["cop_boost"] + fx["boost_vom"]
    used = np.where(c_alt > c_b, np.minimum(q_del, absorbable), 0)
    month = pd.date_range(f"{year}-01-01", periods=8760, freq="h").month
    m = pd.DataFrame({"m": month, "avail": q_del, "used": used,
                      "margin": np.where(used > 0, (c_alt - c_b) * used, 0)}).groupby("m").sum()

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    x = np.arange(1, 13)
    axes[0].bar(x - 0.2, m["avail"] / 1000, width=0.4, color=C["band"], edgecolor=C["muted"], linewidth=0.6,
                label="Heat available")
    axes[0].bar(x + 0.2, m["used"] / 1000, width=0.4, color=C["conv"], label="Heat used")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(list("JFMAMJJASOND"))
    axes[0].set_ylabel("GWh per month")
    axes[0].set_title("Heat available vs heat the network can use", loc="left", fontsize=10.5, color=C["ink"])
    axes[0].legend(frameon=False, fontsize=8.5)
    axes[0].grid(axis="x", visible=False)
    dists = np.linspace(0.5, 15, 30)
    for lt, col, lab in ((False, C["conv"], "Conventional network"), (True, C["lt"], "Low-temperature network")):
        fxd = dict(FIXED, low_temp=lt)
        be = []
        for d in dists:
            pd_ = dict(BASE_UNCERTAIN, dist_km=d)
            ann = annual_values(pd_, arr, fxd)
            r = npv_and_breakeven({k: np.array([v]) for k, v in pd_.items()}, ann, np.random.default_rng(1), fxd)
            be.append(float(r["breakeven_price"][0]))
        axes[1].plot(dists, be, color=col, lw=2, label=lab)
    axes[1].axhline(0, color=C["ink"], lw=1)
    axes[1].set_xlabel("Distance from electrolyser to network (km)")
    axes[1].set_ylabel("Break-even heat price (EUR/MWh)")
    axes[1].set_title("Break-even price falls with distance (base case)", loc="left", fontsize=10.5,
                      color=C["ink"])
    axes[1].legend(frameon=False, fontsize=8.5)
    fig.suptitle(f"Left: conventional network, base case, {year} prices and weather. Right: base case, all years", x=0.01, ha="left",
                 fontsize=11, color=C["ink"])
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    years, arr, summary, results, sobol = run()
    fig_breakeven(results, os.path.join(FIG, "breakeven_cdf.png"))
    fig_sobol(sobol, os.path.join(FIG, "sobol_breakeven.png"))
    fig_monthly(arr, years, os.path.join(FIG, "monthly_use_and_distance.png"))
    pd.set_option("display.width", 200)
    print(summary.round(3).T.to_string())
    for scen, df in sobol.items():
        print("\n", scen, "\n", df.round(3).to_string(index=False))
    return summary, results, sobol


if __name__ == "__main__":
    main()
