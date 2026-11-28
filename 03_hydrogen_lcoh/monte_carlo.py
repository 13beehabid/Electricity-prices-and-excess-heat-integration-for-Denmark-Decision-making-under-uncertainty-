"""
Monte Carlo and global sensitivity analysis on the standalone LCOH model.

Run:  python monte_carlo.py
Writes results/summary.csv, results/sobol_*.csv and figures/*.png
"""

import os
import numpy as np
import pandas as pd
from scipy.stats import qmc
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from SALib.sample import sobol as sobol_sample
from SALib.analyze import sobol as sobol_analyze

from lcoh_model import BASE, lcoh, PATHWAYS

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
RES = os.path.join(HERE, "results")
os.makedirs(FIG, exist_ok=True)
os.makedirs(RES, exist_ok=True)

N = 20_000
SEED = 42
EXPORT_PRICE = 2.7  # EUR/kg, system-integrated break-even export price from the paper

# Uncertain inputs: (low, mode, high) triangular, or ("uniform", low, high).
# "paper" = range used in the published sensitivity analysis (DEA catalogue).
# "assumed" = range set for this exercise; change it if you have better data.
UNCERTAIN = {
    "wind_capex":     ("tri", 1.9e6, 2.87e6, 3.9e6, "paper"),
    "flh":            ("tri", 4650, 4750, 4900, "paper"),
    "aec_capex":      ("tri", 0.25e6, 0.45e6, 0.85e6, "paper"),
    "wind_fom":       ("tri", 26_400, 33_000, 39_600, "assumed +/-20%"),
    "aec_eff":        ("tri", 0.62, 0.67, 0.71, "assumed"),
    "platform_capex": ("tri", 0.2e6, 0.3e6, 0.5e6, "assumed"),
    "hvdc_cost_km":   ("tri", 1500, 1960, 2600, "assumed"),
    "pipe_cost_km":   ("tri", 450, 626, 900, "assumed"),
    "hvdc_loss":      ("uniform", 0.0, 0.03, None, "paper intro: up to 3%"),
}
HEAT = {
    "heat_util":  ("uniform", 0.10, 0.30, None, "paper: benefit saturates near 30%"),
    "heat_price": ("tri", 20, 40, 60, "paper: 30-70 EUR/MWh range for DH heat"),
}

LABELS = {
    "wind_capex": "Offshore wind capex",
    "flh": "Full load hours",
    "aec_capex": "Electrolyser capex",
    "wind_fom": "Wind fixed O&M",
    "aec_eff": "Electrolyser efficiency",
    "platform_capex": "Offshore platform capex",
    "hvdc_cost_km": "HVDC cost per km",
    "pipe_cost_km": "H2 pipeline cost per km",
    "hvdc_loss": "HVDC losses",
    "heat_util": "Heat utilisation",
    "heat_price": "Heat sale price",
}


def transform(u, spec):
    """Map uniform [0,1) samples to a distribution."""
    kind = spec[0]
    if kind == "uniform":
        lo, hi = spec[1], spec[2]
        return lo + u * (hi - lo)
    a, c, b = spec[1], spec[2], spec[3]
    fc = (c - a) / (b - a)
    return np.where(
        u < fc,
        a + np.sqrt(u * (b - a) * (c - a)),
        b - np.sqrt((1 - u) * (b - a) * (b - c)),
    )


def lhs_draws(specs, n, seed):
    names = list(specs)
    u = qmc.LatinHypercube(d=len(names), seed=seed).random(n)
    return {k: transform(u[:, i], specs[k]) for i, k in enumerate(names)}


def params_from(draws, **fixed):
    p = dict(BASE)
    p.update(fixed)
    p.update(draws)
    return p


def crossover_km(p):
    """Distance from shore at which P1 (HVDC) and P2 (H2 pipeline DK) cost the same."""
    a = lcoh({**p, "dist_dk": 0.0}, "P1")["total"] - lcoh({**p, "dist_dk": 0.0}, "P2")["total"]
    b = lcoh({**p, "dist_dk": 100.0}, "P1")["total"] - lcoh({**p, "dist_dk": 100.0}, "P2")["total"]
    slope = (b - a) / 100.0  # EUR/kg per km, positive: HVDC gets dearer faster
    return -a / slope


def run_mc(rate):
    draws = lhs_draws(UNCERTAIN, N, SEED)
    p = params_from(draws, rate=rate)
    out = {pw: np.asarray(lcoh(p, pw)["total"]) for pw in PATHWAYS}

    heat = lhs_draws(HEAT, N, SEED + 1)
    out["P1 + heat sale"] = np.asarray(lcoh({**p, **heat}, "P1")["total"])
    out["crossover_km"] = np.asarray(crossover_km(p))
    return draws, out


def summarise(out, rate):
    rows = []
    for k in list(PATHWAYS) + ["P1 + heat sale"]:
        x = out[k]
        rows.append({
            "rate": rate, "case": k,
            "mean": x.mean(), "P10": np.percentile(x, 10), "P50": np.percentile(x, 50),
            "P90": np.percentile(x, 90),
            f"P(LCOH <= {EXPORT_PRICE})": (x <= EXPORT_PRICE).mean(),
        })
    stack = np.vstack([out[pw] for pw in PATHWAYS])
    winner = stack.argmin(axis=0)
    for i, pw in enumerate(PATHWAYS):
        rows.append({"rate": rate, "case": f"{pw} cheapest (share of draws)", "mean": (winner == i).mean()})
    c = out["crossover_km"]
    rows.append({"rate": rate, "case": "P1/P2 crossover distance (km)",
                 "mean": c.mean(), "P10": np.percentile(c, 10), "P50": np.percentile(c, 50),
                 "P90": np.percentile(c, 90)})
    rows.append({"rate": rate, "case": "P(crossover > 350 km)", "mean": (c > 350).mean()})
    return pd.DataFrame(rows)


def run_sobol(target, n_base=4096, specs=None):
    specs = specs or UNCERTAIN
    names = list(specs)
    problem = {"num_vars": len(names), "names": names, "bounds": [[0, 1]] * len(names)}
    u = sobol_sample.sample(problem, n_base, calc_second_order=False, seed=SEED)
    draws = {k: transform(u[:, i], specs[k]) for i, k in enumerate(names)}
    y = target(params_from(draws))
    si = sobol_analyze.analyze(problem, y, calc_second_order=False, seed=SEED)
    return pd.DataFrame({"parameter": names, "S1": si["S1"], "ST": si["ST"],
                         "ST_conf": si["ST_conf"]}).sort_values("ST", ascending=False)


# ---------- plotting ----------
C = {"P1": "#257de0", "P2": "#f47230", "P3": "#00b894", "ink": "#191919", "muted": "#666666",
     "grid": "#e6e6e6"}
NAMES = {"P1": "P1  HVDC + onshore electrolysis", "P2": "P2  Offshore electrolysis, pipe to DK",
         "P3": "P3  Offshore electrolysis, pipe to DE"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": C["muted"],
    "axes.labelcolor": C["ink"], "xtick.color": C["muted"], "ytick.color": C["muted"],
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": C["grid"], "grid.linewidth": 0.8, "figure.dpi": 150, "axes.axisbelow": True,
})


def fig_cdf(out, path):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for pw in PATHWAYS:
        x = np.sort(out[pw])
        ax.plot(x, np.arange(1, len(x) + 1) / len(x), color=C[pw], lw=2, label=NAMES[pw])
    x = np.sort(out["P1 + heat sale"])
    ax.plot(x, np.arange(1, len(x) + 1) / len(x), color=C["P1"], lw=2, ls="--",
            label="P1 with excess heat sold to district heating")
    ax.axvline(EXPORT_PRICE, color=C["muted"], lw=1, ls=":")
    ax.text(EXPORT_PRICE + 0.02, 0.04, "2.7 EUR/kg\nexport break-even", color=C["muted"], fontsize=8.5)
    ax.set_xlabel("Levelised cost of hydrogen (EUR/kg)")
    ax.set_ylabel("Probability LCOH is at or below x")
    ax.set_title("LCOH under uncertainty, 20,000 draws, 3% discount rate, 100 km from shore",
                 loc="left", fontsize=11, color=C["ink"])
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.set_ylim(0, 1)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_sobol(df_total, df_diff, path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), sharey=False)
    for ax, df, title in ((axes[0], df_total, "What drives the cost level\n(P1 LCOH)"),
                          (axes[1], df_diff, "What drives the ranking\n(P2 minus P1 LCOH)")):
        d = df.sort_values("ST")
        y = np.arange(len(d))
        ax.barh(y, d["ST"].clip(lower=0), color=C["P1"], height=0.55)
        ax.set_yticks(y)
        ax.set_yticklabels([LABELS[k] for k in d["parameter"]], fontsize=9)
        ax.set_xlim(0, 1)
        ax.set_xlabel("Total-order Sobol index")
        ax.set_title(title, loc="left", fontsize=10.5, color=C["ink"])
        for yi, v in zip(y, d["ST"]):
            if v >= 0.05:
                ax.text(v + 0.015, yi, f"{v:.2f}", va="center", fontsize=8.5, color=C["ink"])
        ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_crossover(out, path):
    c = out["crossover_km"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bins = np.arange(0, max(800, np.percentile(c, 99.5)) + 25, 25)
    ax.hist(np.clip(c, 0, bins[-1]), bins=bins, color=C["P1"], edgecolor="white", linewidth=1.5)
    ax.set_xlim(0, 650)
    top = ax.get_ylim()[1]
    for (v, lab), h in zip(((np.percentile(c, 10), "P10"), (np.percentile(c, 50), "P50"),
                            (np.percentile(c, 90), "P90")), (0.96, 0.86, 0.96)):
        ax.axvline(v, color=C["ink"], lw=1, ls=":")
        ax.text(v + 6, top * h, f"{lab} {v:.0f} km", fontsize=8.5, color=C["ink"],
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.axvline(100, color=C["muted"], lw=1.5)
    ax.text(94, top * 0.55, "Studied hub\n100 km", fontsize=8.5, color=C["muted"], ha="right")
    ax.set_xlabel("Distance from shore where HVDC (P1) and H2 pipeline (P2) cost the same (km)")
    ax.set_ylabel("Number of draws")
    ax.set_title("Break-even distance between HVDC and hydrogen pipeline", loc="left", fontsize=11,
                 color=C["ink"])
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    summaries, outs = [], {}
    for rate in (0.03, 0.04):
        draws, out = run_mc(rate)
        outs[rate] = out
        summaries.append(summarise(out, rate))
    summary = pd.concat(summaries, ignore_index=True)
    summary.to_csv(os.path.join(RES, "summary.csv"), index=False, float_format="%.3f")

    s_total = run_sobol(lambda p: np.asarray(lcoh(p, "P1")["total"]))
    s_diff = run_sobol(lambda p: np.asarray(lcoh(p, "P2")["total"] - lcoh(p, "P1")["total"]))
    s_total.to_csv(os.path.join(RES, "sobol_P1_lcoh.csv"), index=False, float_format="%.3f")
    s_diff.to_csv(os.path.join(RES, "sobol_P2_minus_P1.csv"), index=False, float_format="%.3f")

    fig_cdf(outs[0.03], os.path.join(FIG, "lcoh_cdf.png"))
    fig_sobol(s_total, s_diff, os.path.join(FIG, "sobol_lcoh.png"))
    fig_crossover(outs[0.03], os.path.join(FIG, "crossover_distance.png"))

    pd.set_option("display.width", 160)
    print(summary.round(3).to_string(index=False))
    print("\nSobol, P1 LCOH\n", s_total.round(3).to_string(index=False))
    print("\nSobol, P2 - P1\n", s_diff.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
