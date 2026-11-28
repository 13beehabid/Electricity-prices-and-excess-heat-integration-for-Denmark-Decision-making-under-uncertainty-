# 3. Levelised cost of hydrogen from North Sea energy hubs under uncertainty

This part extends the standalone techno-economic analysis in my paper with a probabilistic risk analysis:

> Abid H, Mathiesen BV, Skov IR, Østergaard PA. *The future of Danish offshore wind: Integration and export strategies for energy hubs in the North Sea.* Smart Energy 21 (2026) 100224. https://doi.org/10.1016/j.segy.2025.100224

The paper compared three ways of bringing 35 GW of North Sea offshore wind to the German border as hydrogen, using a base case and one-at-a-time sensitivities. This part asks the next question: **when all the key inputs are uncertain at the same time, how confident can we be in the ranking and in the cost level?**

| Pathway | Description |
|---|---|
| P1 | HVDC to Denmark, onshore electrolysis, Danish hydrogen backbone to Germany |
| P2 | Offshore electrolysis, hydrogen pipeline to Denmark, Danish backbone to Germany |
| P3 | Offshore electrolysis, direct hydrogen pipeline to Germany |

## Method

1. **Deterministic model.** The levelised cost of hydrogen (LCOH) model is rebuilt in Python from Table 1 of the paper (`lcoh_model.py`).
2. **Monte Carlo.** 20,000 Latin Hypercube draws over nine uncertain inputs (`monte_carlo.py`). All pathways share the same draws, so differences between them are measured fairly.
3. **Global sensitivity analysis.** Variance-based Sobol indices (SALib) on two outputs: the P1 cost level, and the cost gap between P2 and P1.
4. **Decision parameters kept separate.** The social discount rate is a policy choice, not an uncertainty, so it is run as two scenarios (3% and 4%). The distance from shore is treated the same way, with a separate break-even distance analysis.

### Uncertain inputs

| Input | Low | Mode | High | Source |
|---|---|---|---|---|
| Offshore wind capex (M€/MW) | 1.9 | 2.87 | 3.9 | Paper, DEA technology catalogue |
| Full load hours | 4,650 | 4,750 | 4,900 | Paper, DEA technology catalogue |
| Electrolyser capex (M€/MW) | 0.25 | 0.45 | 0.85 | Paper, DEA technology catalogue |
| Wind fixed O&M (€/MW/yr) | 26,400 | 33,000 | 39,600 | Assumed ±20% |
| Electrolyser efficiency | 62% | 67% | 71% | Assumed |
| Offshore platform capex (M€/MW) | 0.2 | 0.3 | 0.5 | Assumed |
| HVDC cost (€/MW/km) | 1,500 | 1,960 | 2,600 | Assumed |
| H2 pipeline cost (€/MW/km) | 450 | 626 | 900 | Assumed |
| HVDC losses | 0% | uniform | 3% | Paper |
| Heat utilisation, P1 variant | 10% | uniform | 30% | Paper: benefit saturates near 30% |
| Heat sale price, P1 variant (€/MWh) | 20 | 40 | 60 | Paper |

Triangular distributions unless stated. The assumed ranges are a starting point and are easy to change at the top of `monte_carlo.py`.

## Results (3% discount rate, hub 100 km from shore)

![LCOH distributions](figures/lcoh_cdf.png)

| Pathway | P10 | P50 | P90 | Chance LCOH ≤ 2.7 €/kg |
|---|---|---|---|---|
| P1 HVDC + onshore electrolysis | 2.38 | 2.71 | 3.07 | 48% |
| P1 with excess heat sold | 2.28 | 2.62 | 2.97 | 62% |
| P2 Offshore electrolysis, pipe to DK | 2.45 | 2.78 | 3.13 | 39% |
| P3 Offshore electrolysis, pipe to DE | 2.51 | 2.84 | 3.20 | 30% |

2.7 €/kg is the system-level break-even export price found in the paper.

**1. The ranking holds up.** P1 is the cheapest pathway in 94% of draws, P2 in 6%, and P3 in none. At a 4% discount rate the figures are almost the same (P1 cheapest in 94%).

**2. The cost level does not.** P1 spans 2.4 to 3.1 €/kg between P10 and P90, and the median sits slightly above the deterministic base case (2.6 €/kg) because some cost ranges are skewed upwards. There is roughly an even chance that standalone P1 hydrogen clears the 2.7 €/kg export price. At a 4% discount rate that chance drops to 18%.

**3. Excess heat is a real hedge.** Selling 10 to 30% of the electrolyser heat to district heating raises the chance of clearing 2.7 €/kg from 48% to 62%.

![Sobol indices](figures/sobol_lcoh.png)

**4. Different questions have different drivers.** Offshore wind capex explains about 70% of the variance in the cost level, followed by electrolyser capex (19%). It explains almost none of the gap between pathways, because it hits all three equally. The choice between onshore and offshore electrolysis depends on the offshore platform cost (55%), HVDC losses (28%) and HVDC cable cost (11%). If the decision is where to place the electrolysers, these three numbers are worth refining first.

![Break-even distance](figures/crossover_distance.png)

**5. Distance.** The distance at which HVDC and a hydrogen pipeline cost the same has a median of 195 km (P10 112 km, P90 324 km). For a hub 100 km from shore, HVDC with onshore electrolysis stays the preferred option in most draws.

## Reproduction check against the paper

| Case | Paper P1 / P2 / P3 (€/kg) | This model |
|---|---|---|
| Base case | 2.6 / 2.8 / 2.7 | 2.59 / 2.69 / 2.75 |
| Wind capex 1.9 M€/MW | 2.1 / 2.2 / 2.2 | 2.08 / 2.17 / 2.23 |
| Wind capex 3.9 M€/MW | 3.2 / 3.3 / 3.3 | 3.14 / 3.24 / 3.30 |
| Electrolyser capex 0.25 M€/MW | 2.4 / 2.6 / 2.5 | 2.41 / 2.50 / 2.57 |
| Electrolyser capex 0.85 M€/MW | 2.9 / 3.1 / 3.1 | 2.96 / 3.05 / 3.11 |

The rebuild matches the published values to within about 0.1 €/kg. Assumptions not listed in Table 1 (electrolyser and HVDC lifetimes of 30 and 40 years, and no HVDC losses in the base case) were set to reproduce the base case. The break-even distance in this rebuild (about 240 km in the base case) is shorter than the roughly 350 km reported in the paper, which points to assumptions in the original model that are not in Table 1.

## Run it

```bash
pip install -r requirements.txt
python monte_carlo.py
```

Or open `analysis.ipynb`. Results are written to `results/` and charts to `figures/`.

## Limitations

- Inputs are treated as independent. In practice wind and electrolyser capex may move together with steel prices and interest rates.
- The ranges marked "assumed" are judgement, not data.
- This is a standalone LCOH model. System effects (sector coupling, biomass limits, curtailment) were covered with EnergyPLAN in the paper and are not part of this analysis.

The same workflow (sample inputs, run the model, rank the drivers) carries over to energy system models such as Balmorel or EnergyPLAN, where each draw is a full model run.

