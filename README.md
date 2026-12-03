# District heating and electricity prices: risk analysis under uncertainty

Danish district heating is moving from fuels to electricity. Large heat pumps, electric boilers and surplus heat from new industries such as hydrogen production are replacing biomass and gas. That links the cost of heat to hourly electricity prices, and makes investment decisions depend on things nobody knows for certain: future price levels, weather, technology costs and how long a partner's plant will keep running.

**Short read:** [the PDF report](report/District_heating_risk_analysis_report.pdf) explains every chart and result in plain terms, with links to the data sources and the research it builds on. **Slides:** 12-slide summary as [PDF](presentation/District_heating_risk_analysis.pdf) or [PowerPoint](presentation/District_heating_risk_analysis.pptx).

This repository shows how to put numbers on that uncertainty. It combines open hourly market and weather data with Monte Carlo simulation and global sensitivity analysis, and applies them to three questions. The work extends my PhD research on offshore wind and energy hubs in the North Sea.

| | Question | Methods |
|---|---|---|
| [1. Electricity prices](01_price_data/README.md) | How have DK2 prices changed since 2019, and what does that mean for heat production? | Hourly data analysis, duration curves, capture ratios |
| [2. Excess heat](02_excess_heat/README.md) | What can a district heating network afford to pay for excess heat from an electrolyser? | Hourly simulation, Monte Carlo, Sobol sensitivity analysis |
| [3. Hydrogen cost](03_hydrogen_lcoh/README.md) | How robust is the choice between onshore and offshore electrolysis for North Sea energy hubs? | Monte Carlo, Sobol sensitivity analysis |

## Main findings

**Electricity prices (2019-2025, DK2)**
- Prices have settled at 70 to 83 €/MWh since the 2022 crisis, about twice the 2019-2020 level.
- Volatility has grown more than the level. The average daily gap between the highest and lowest price rose from about 30 to over 100 €/MWh, and prices are negative 230 to 275 hours a year. Flexibility (heat storage, heat pumps that shift their running hours, electric boilers) is worth more than before.

**Excess heat from electrolysis**
- The network type decides the case. A low-temperature network can afford about 21 €/MWh at the median (P10 to P90: 7 to 31 €/MWh). A conventional network that needs a booster heat pump usually cannot afford anything.
- About a quarter of the heat cannot be used, because must-run waste incineration already covers summer demand.
- Distance between the electrolyser and the network is the largest driver of the result. For a conventional network, the second largest is how long the electrolyser keeps running: a counterparty risk for the network.

**Hydrogen cost from North Sea energy hubs**
- HVDC with onshore electrolysis is the cheapest pathway in 94% of 20,000 simulated futures.
- Offshore wind capex drives the cost level (70% of the variance). The choice between pathways depends on other inputs: offshore platform cost, HVDC losses and cable cost.

![Break-even heat price](02_excess_heat/figures/breakeven_cdf.png)

## Methods

- **Monte Carlo simulation with Latin Hypercube sampling.** Uncertain inputs are given ranges (triangular distributions) and sampled together, thousands of times, so combined effects are captured and results come out as probabilities (P10, P50, P90) instead of one number.
- **Real hourly data.** Prices, wind output and temperature come from the same historical hours, so their correlation is kept. Multi-year lifetimes are built by resampling the seven historical years.
- **Sobol global sensitivity analysis.** Splits the spread in a result between the inputs, so effort goes to the numbers that matter for the decision.
- **Decision parameters kept separate from uncertainties.** Choices such as the discount rate, network type or distance are run as scenarios, not sampled.

The same workflow carries over to full energy system models such as Balmorel or EnergyPLAN, where each draw is one model run.

## Repository structure

```
data/                 hourly prices, offshore wind and temperature 2019-2025, with sources
01_price_data/        DK2 price analysis
02_excess_heat/       excess heat model, Monte Carlo and Sobol analysis
03_hydrogen_lcoh/     hydrogen cost model, Monte Carlo and Sobol analysis
report/               PDF report explaining all results, and the script that builds it
presentation/         12-slide summary (PDF and PowerPoint)
```

Each folder has a README with the full write-up, a Python script, a notebook, `results/` and `figures/`.

## Run it

```bash
pip install -r requirements.txt
cd 01_price_data && python price_analysis.py
cd ../02_excess_heat && python monte_carlo_heat.py    # about 2 minutes
cd ../03_hydrogen_lcoh && python monte_carlo.py
```

## Data and licence

Electricity prices and wind production: Energinet, Energi Data Service. Temperature: Open-Meteo. Both CC BY 4.0, see [data/README.md](data/README.md). Code under the MIT licence.

## Author

Hamza Abid, energy analyst, PhD in energy planning (Aalborg University). thehamza.abid@gmail.com

Related publication: Abid H, Mathiesen BV, Skov IR, Østergaard PA. *The future of Danish offshore wind: Integration and export strategies for energy hubs in the North Sea.* Smart Energy 21 (2026) 100224. https://doi.org/10.1016/j.segy.2025.100224
