"""
Standalone LCOH model for three North Sea offshore energy hub (OEH) pathways.

Rebuilt from Table 1 of:
Abid H, Mathiesen BV, Skov IR, Østergaard PA. The future of Danish offshore wind:
Integration and export strategies for energy hubs in the North Sea.
Smart Energy 21 (2026) 100224. https://doi.org/10.1016/j.segy.2025.100224

P1: HVDC to Denmark, onshore electrolysis, DK hydrogen backbone to German border
P2: Offshore electrolysis, H2 pipeline landing in Denmark, DK backbone to German border
P3: Offshore electrolysis, direct H2 pipeline to Germany

All costs are expressed per MW of offshore wind (wind and electrolyser capacity are 1:1,
35 GW each in the paper), so the result is independent of total hub size except for
the fixed-cost DK backbone, which is spread over 35 GW.
"""

import numpy as np

H2_LHV_MWH_PER_KG = 33.33 / 1000  # MWh per kg H2 (LHV)

BASE = {
    # Offshore wind
    "wind_capex": 2.87e6,      # EUR/MW, DEA far-offshore DC-connected, 2050
    "wind_fom": 33_000,        # EUR/MW/yr
    "wind_vom": 3.42,          # EUR/MWh
    "wind_life": 30,           # years
    "flh": 4750,               # full load hours
    # Alkaline electrolyser (AEC)
    "aec_capex": 0.45e6,       # EUR/MW_e
    "aec_eff": 0.67,           # MWh H2 (LHV) per MWh electricity
    "aec_om_pct": 0.02,        # share of capex per year
    "aec_stack_pct": 0.016,    # stack replacement, share of capex per year
    "aec_life": 30,            # years (assumed; not stated in Table 1)
    "aec_heat": 0.24,          # MWh heat per MWh electricity input (50-60 C)
    # Offshore platform for electrolysis (P2, P3)
    "platform_capex": 0.3e6,   # EUR/MW
    # HVDC (P1)
    "hvdc_cost_km": 1960,      # EUR/MW/km, 525 kV submarine cable
    "hvdc_om_pct": 0.02,
    "hvdc_life": 40,           # years (assumed; not stated in Table 1)
    "hvdc_loss": 0.0,          # share of energy lost (paper base case reproduced without it)
    # Hydrogen pipelines (P2, P3)
    "pipe_cost_km": 626,       # EUR/MW/km incl. compression
    "pipe_om_pct": 0.05,
    "pipe_life": 40,
    # DK hydrogen backbone (P1, P2)
    "backbone_capex": 188e6,   # EUR for 360 km onshore
    "hub_mw": 35_000,
    # Distances
    "dist_dk": 100,            # km, OEH to Danish shore
    "dist_de": 210,            # km, OEH to Germany (P3)
    # Finance
    "rate": 0.03,              # social discount rate
    # Excess heat sale (P1 only, onshore electrolysis)
    "heat_util": 0.0,          # share of excess heat sold
    "heat_price": 0.0,         # EUR/MWh heat
}


def crf(rate, years):
    """Capital recovery factor. Works on scalars and numpy arrays."""
    rate = np.asarray(rate, dtype=float)
    return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)


def lcoh(p, pathway):
    """
    Levelised cost of hydrogen in EUR/kg for one pathway.
    `p` is a dict of parameters; values may be scalars or equal-length numpy arrays.
    Returns a dict with the total and its components.
    """
    r = p["rate"]

    # Electricity reaching the electrolyser, MWh per MW wind per year
    e_wind = p["flh"]
    loss = p["hvdc_loss"] if pathway == "P1" else 0.0
    e_elec = e_wind * (1 - loss)

    kg_h2 = e_elec * p["aec_eff"] / H2_LHV_MWH_PER_KG  # kg per MW per year

    wind = p["wind_capex"] * crf(r, p["wind_life"]) + p["wind_fom"] + p["wind_vom"] * e_wind

    aec = p["aec_capex"] * (crf(r, p["aec_life"]) + p["aec_om_pct"] + p["aec_stack_pct"])
    if pathway in ("P2", "P3"):
        aec = aec + p["platform_capex"] * crf(r, p["aec_life"])

    backbone = p["backbone_capex"] / p["hub_mw"] * (crf(r, p["pipe_life"]) + p["pipe_om_pct"])

    if pathway == "P1":
        transport = p["hvdc_cost_km"] * p["dist_dk"] * (crf(r, p["hvdc_life"]) + p["hvdc_om_pct"]) + backbone
    elif pathway == "P2":
        transport = p["pipe_cost_km"] * p["dist_dk"] * (crf(r, p["pipe_life"]) + p["pipe_om_pct"]) + backbone
    elif pathway == "P3":
        transport = p["pipe_cost_km"] * p["dist_de"] * (crf(r, p["pipe_life"]) + p["pipe_om_pct"])
    else:
        raise ValueError(pathway)

    heat_credit = 0.0
    if pathway == "P1":
        heat_credit = e_elec * p["aec_heat"] * p["heat_util"] * p["heat_price"]

    out = {
        "wind": wind / kg_h2,
        "electrolyser": aec / kg_h2,
        "transport": transport / kg_h2,
        "heat_credit": -heat_credit / kg_h2 if pathway == "P1" else 0.0 * kg_h2,
    }
    out["total"] = out["wind"] + out["electrolyser"] + out["transport"] + out["heat_credit"]
    return out


PATHWAYS = ("P1", "P2", "P3")

if __name__ == "__main__":
    for pw in PATHWAYS:
        res = lcoh(BASE, pw)
        print(pw, {k: round(float(v), 3) for k, v in res.items()})
