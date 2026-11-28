"""
Excess heat from onshore electrolysis into district heating: hourly value model.

Extension of Abid et al., Smart Energy 21 (2026) 100224, Pathway P1 (HVDC + onshore
electrolysis). The paper valued electrolyser excess heat from the hydrogen producer's side
with a fixed heat price. This model looks at the same heat from the district heating
network's side: what is the heat worth hour by hour, and what can the network afford to pay?

Per hour t, for a given set of parameters:
  electrolyser load   P_el(t) = size * wind capacity factor(t), scaled to the target full load hours
  source heat         q_src(t) = P_el(t) * heat_ratio              (50-60 C)
  booster heat pump   lifts it to supply temperature; delivered heat = q_src * COP/(COP-1)
  absorbable heat     network demand(t) minus must-run base load (waste incineration etc.)
  heat used           min(delivered, absorbable)
  avoided cost        blend of the network's own large heat pumps and biomass production,
                      weighted by how electrified the network is (hp_share)
  booster cost        electricity for the booster at spot price + tariff

The network pays the electrolyser owner a price per MWh of source heat. The break-even
price is the highest price at which the heat connection still has a net present value of zero.
"""

import numpy as np
import pandas as pd
import os

HERE = os.path.dirname(os.path.abspath(__file__))

FIXED = {
    "elec_mw": 100.0,          # electrolyser size, MW_e (one onshore module of P1)
    "network_gwh": 3000.0,     # annual heat demand of the receiving network, GWh
    "hot_water_share": 0.25,   # share of annual demand that is not weather dependent
    "t_base": 17.0,            # heating degree base temperature, C
    "rate": 0.04,              # discount rate (Danish socio-economic rate)
    "asset_life": 25,          # pipe and booster heat pump, years
    "boost_vom": 2.0,          # EUR/MWh heat, booster variable O&M
    "alt_vom": 2.0,            # EUR/MWh heat, alternative heat pump variable O&M
    "boost_fom_pct": 0.02,     # booster fixed O&M, share of capex per year
    "pipe_fom_pct": 0.01,      # pipe fixed O&M, share of capex per year
    "low_temp": False,         # True: low-temperature network, heat used directly via heat exchanger
    "hex_capex": 0.1e6,        # EUR/MW heat exchanger and pumps (low-temperature case)
}

# Central values, used for the deterministic base case
BASE_UNCERTAIN = {
    "flh": 4750,          # electrolyser full load hours (paper)
    "heat_ratio": 0.24,   # MWh heat per MWh electricity (paper)
    "cop_boost": 5.5,     # booster heat pump COP, 55 C to supply temperature (small lift)
    "cop_alt": 3.2,       # network's own large heat pump COP
    "el_tariff": 15.0,    # EUR/MWh_e, grid tariff and tax on heat pump electricity
    "price_mult": 1.0,    # scales the historical price level
    "c_bio": 40.0,        # EUR/MWh heat, biomass boiler marginal cost
    "hp_share": 0.6,      # share of displaced heat that would otherwise come from heat pumps
    "mustrun": 0.45,      # must-run base load as share of mean demand
    "dist_km": 3.0,       # electrolyser site to network, km
    "pipe_cost": 2.5e6,   # EUR/km transmission pipe
    "boost_capex": 0.6e6, # EUR/MW heat, booster heat pump (small temperature lift)
    "alt_capex": 1.1e6,   # EUR/MW heat, network's own large heat pump
    "cap_credit": 0.2,    # share of booster capacity that replaces own heat pump capacity
    "elec_life": 15,      # years the electrolyser actually operates
}


def load_hourly():
    df = pd.read_csv(os.path.join(HERE, "..", "data", "hourly_inputs_2019_2025.csv.gz"))
    years = sorted(df.year.unique())
    # Use the first 8760 hours of each year so all years stack into one array
    arr = {k: np.vstack([df[df.year == y][k].to_numpy()[:8760] for y in years])
           for k in ("price_dk2", "wind_cf", "temp_c")}
    return years, arr


def demand_profile(temp, fx):
    """Hourly network demand in MW from temperature (degree-hour method)."""
    hdh = np.maximum(0.0, fx["t_base"] - temp)
    mean_mw = fx["network_gwh"] * 1000 / 8760
    space = hdh / hdh.mean(axis=-1, keepdims=True) * mean_mw * (1 - fx["hot_water_share"])
    return space + mean_mw * fx["hot_water_share"], mean_mw


def annual_values(p, years_arr, fx=FIXED):
    """
    Annual operating results for each historical year.
    p: dict of parameters, each a scalar or an array of shape (n,)
    Returns dict of arrays with shape (n, n_years).
    """
    price = years_arr["price_dk2"][None, :, :]          # (1, Y, H)
    cf = years_arr["wind_cf"][None, :, :]
    temp = years_arr["temp_c"][None, :, :]

    def col(x):
        return np.asarray(x, dtype=float).reshape(-1, 1, 1)

    flh, heat_ratio = col(p["flh"]), col(p["heat_ratio"])
    cop_b, cop_a = col(p["cop_boost"]), col(p["cop_alt"])
    tariff, mult = col(p["el_tariff"]), col(p["price_mult"])
    c_bio, mustrun = col(p["c_bio"]), col(p["mustrun"])
    hp_share = col(p["hp_share"])

    # Electrolyser follows offshore wind, scaled to the target full load hours
    cf_sum = cf.sum(axis=-1, keepdims=True)
    load = np.minimum(1.0, cf * flh / cf_sum)
    p_el = fx["elec_mw"] * load                          # MW_e

    q_src = p_el * heat_ratio                            # MW source heat
    if fx["low_temp"]:
        cop_b = np.full_like(cop_b, np.inf)              # no booster: direct use
    q_del = q_src * cop_b / (cop_b - 1) if not fx["low_temp"] else q_src * np.ones_like(cop_b)

    demand, mean_mw = demand_profile(temp, fx)
    absorbable = np.maximum(0.0, demand - mustrun * mean_mw)
    el_price = price * mult + tariff                      # EUR/MWh_e paid by heat pumps
    c_hp = np.maximum(0.0, el_price / cop_a + fx["alt_vom"])
    # Avoided cost: a blend of the network's own heat pumps (when cheaper than biomass)
    # and biomass boilers/CHP. hp_share rises as the network electrifies.
    c_alt = hp_share * np.minimum(c_hp, c_bio) + (1 - hp_share) * c_bio
    c_boost = el_price / cop_b + (0.0 if fx["low_temp"] else fx["boost_vom"])  # per MWh delivered

    # Take the heat only in hours where it is cheaper than the alternative
    run = c_alt > c_boost
    used = np.where(run, np.minimum(q_del, absorbable), 0.0)

    boost_el = used / cop_b
    src_used = used - boost_el

    value = (used * c_alt).sum(-1)
    boost_cost = (boost_el * el_price).sum(-1) + (0.0 if fx["low_temp"] else (used * fx["boost_vom"]).sum(-1))

    # Value of the same heat if it arrived evenly over the demand-weighted year
    c_alt_demand_weighted = (c_alt * demand).sum(-1) / demand.sum(-1)
    capture_ratio = (value / np.maximum(used.sum(-1), 1e-9)) / c_alt_demand_weighted

    return {
        "net_value": value - boost_cost,           # EUR/yr before buying the heat
        "src_used_mwh": src_used.sum(-1),          # MWh/yr source heat bought
        "src_avail_mwh": q_src.sum(-1),
        "used_mwh": used.sum(-1),
        "q_del_mwh": q_del.sum(-1),
        "capture_ratio": capture_ratio,
        "boost_mw": q_del.max(axis=-1).max(axis=-1, keepdims=True).repeat(price.shape[1], axis=1),
    }


def npv_and_breakeven(p, ann, rng, fx=FIXED, heat_price=None):
    """
    Bootstrap a sequence of historical years over the electrolyser's operating life,
    then compute the break-even heat purchase price and, optionally, the NPV at a given price.
    """
    n, n_years = ann["net_value"].shape
    r = fx["rate"]
    life = fx["asset_life"]
    elec_life = np.minimum(np.round(np.asarray(p["elec_life"], dtype=float)).astype(int), life)
    elec_life = np.broadcast_to(elec_life, (n,))

    idx = rng.integers(0, n_years, size=(n, life))
    rows = np.arange(n)[:, None]
    nv = ann["net_value"][rows, idx]
    src = ann["src_used_mwh"][rows, idx]

    t = np.arange(1, life + 1)[None, :]
    disc = (1 + r) ** -t
    active = t <= elec_life[:, None]

    boost_mw = ann["boost_mw"][:, 0]
    unit_capex = fx["hex_capex"] if fx["low_temp"] else np.asarray(p["boost_capex"])
    capex = (np.asarray(p["dist_km"]) * np.asarray(p["pipe_cost"])
             + boost_mw * unit_capex
             - boost_mw * np.asarray(p["cap_credit"]) * np.asarray(p["alt_capex"]))
    fom = (boost_mw * unit_capex * fx["boost_fom_pct"]
           + np.asarray(p["dist_km"]) * np.asarray(p["pipe_cost"]) * fx["pipe_fom_pct"])

    pv_net = (nv * disc * active).sum(1)
    pv_fom = (fom[:, None] * disc).sum(1) if np.ndim(fom) else fom * disc.sum()
    pv_src = (src * disc * active).sum(1)

    breakeven = (pv_net - pv_fom - capex) / pv_src
    out = {"breakeven_price": breakeven, "capex": capex, "pv_src_mwh": pv_src}
    if heat_price is not None:
        out["npv"] = pv_net - pv_fom - capex - heat_price * pv_src
    return out


if __name__ == "__main__":
    years, arr = load_hourly()
    ann = annual_values(BASE_UNCERTAIN, arr)
    print("Years:", years)
    print("Net operating value (M EUR/yr):", (ann["net_value"][0] / 1e6).round(2))
    print("Source heat bought (GWh/yr):", (ann["src_used_mwh"][0] / 1e3).round(1))
    print("Share of source heat used:", (ann["src_used_mwh"][0] / ann["src_avail_mwh"][0]).round(2))
    print("Capture ratio:", ann["capture_ratio"][0].round(2))
    print("Booster MW:", ann["boost_mw"][0, 0].round(1))
    rng = np.random.default_rng(1)
    res = npv_and_breakeven({k: np.array([v]) for k, v in BASE_UNCERTAIN.items()},
                            {k: v for k, v in ann.items()}, rng, heat_price=20.0)
    print({k: np.round(v, 2) for k, v in res.items()})
