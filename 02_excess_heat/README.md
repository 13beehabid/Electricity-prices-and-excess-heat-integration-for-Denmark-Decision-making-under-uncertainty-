# 2. What is electrolyser excess heat worth to a district heating network?

This part extends the excess-heat analysis in my North Sea paper (Abid et al., *Smart Energy* 21 (2026) 100224, Pathway P1: HVDC with onshore electrolysis). It uses the hourly price, wind and temperature data described in part 1.

Excess heat from electrolysis is usually valued from the hydrogen producer's side: sell the heat at a given price and the levelised cost of hydrogen (LCOH) falls. This part looks at the same heat from the **district heating network's side**: hour by hour, what is the heat worth, and what is the highest price the network can pay and still break even?

### Benchmarks used in the charts

- **Cost of heat from heat pumps and electric boilers, about 30 to 70 €/MWh.** This is roughly what a network pays to produce heat itself with these technologies, depending on COP and electricity prices (Danish Energy Agency technology data for generation of electricity and district heating; IEA levelised cost of heating for heat pumps and boilers).
- **Danish price cap on surplus heat.** Forsyningstilsynet set the cap at 110 kr/GJ for 2024 (about 53 €/MWh) and 95 kr/GJ for 2025 (about 46 €/MWh). A bill tabled in April 2025 (L 189) removes the cap.

## Set-up

- **Electrolyser.** One 100 MW onshore electrolyser that follows North Sea offshore wind (real DK1 offshore wind profiles, scaled to 4,750 full load hours for far-offshore wind from the Danish Energy Agency technology catalogue). It releases 0.24 MWh of 50 to 60 °C heat per MWh of electricity (Danish Energy Agency technology data for renewable fuels, alkaline electrolysis).
- **Network.** A large urban network with 3,000 GWh annual demand. The hourly demand is built from Copenhagen temperatures. Must-run base load (waste incineration and similar) is served first, so in summer the network often cannot take the heat.
- **Two network types.**
  - *Conventional* (supply around 80 to 100 °C): a booster heat pump lifts the heat to supply temperature.
  - *Low-temperature* (4th generation district heating): the heat goes in directly through a heat exchanger.
- **What the heat replaces.** A mix of the network's own large heat pumps and biomass production. The heat pump share rises as the network electrifies.
- **Economic dispatch.** Each hour the network takes the heat only when it is cheaper than its alternative.
- **Real hourly data, 2019 to 2025.** DK2 spot prices, offshore wind and temperature come from the same hours, so the link between windy hours and cheap power is kept. Each Monte Carlo draw builds a 25-year life by resampling these seven historical years.
- **Output.** The break-even price per MWh of source heat that gives the network a net present value of zero (4% discount rate). This includes the pipe, the booster or heat exchanger, O&M, and a credit for heat pump capacity the network no longer needs to build.

### Uncertain inputs (triangular: low, mode, high)

| Input | Low | Mode | High |
|---|---|---|---|
| Electrolyser full load hours | 4,300 | 4,750 | 5,000 |
| Recoverable heat (MWh per MWh electricity) | 0.18 | 0.24 | 0.28 |
| Booster heat pump COP | 4.5 | 5.5 | 7.0 |
| Network's own heat pump COP | 2.6 | 3.2 | 3.8 |
| Grid tariff and tax on heat pump electricity (€/MWh) | 8 | 15 | 25 |
| Electricity price level (multiplier on historical prices) | 0.7 | 1.0 | 1.3 |
| Biomass heat cost (€/MWh) | 30 | 40 | 55 |
| Network electrification share | 30% | 60% | 90% |
| Must-run base load (share of mean demand) | 30% | 45% | 60% |
| Distance to network (km) | 0.5 | 3 | 10 |
| Pipe cost (M€/km) | 1.5 | 2.5 | 4.0 |
| Booster heat pump capex (M€/MW) | 0.4 | 0.6 | 0.9 |
| Own heat pump capex (M€/MW) | 0.8 | 1.1 | 1.5 |
| Capacity credit (share of booster capacity that replaces own heat pumps) | 0% | 20% | 50% |
| Electrolyser operating life (years) | 8 | 15 | 25 |

6,000 Latin Hypercube draws per network type. Sobol indices are computed with SALib.

## Results

![Break-even price](figures/breakeven_cdf.png)

| | Conventional network | Low-temperature network |
|---|---|---|
| Break-even heat price, P10 / P50 / P90 (€/MWh) | −32 / −14 / 0 | 7 / 21 / 31 |
| Chance the network can pay anything (break-even > 0) | 10% | 97% |
| Chance it can pay 30 €/MWh or more (low end of heat pump and boiler heat cost) | 0% | 12% |
| Share of available heat actually used (median) | 74% | 78% |
| LCOH reduction the network can fund, P10 / P50 / P90 (€/kg) | 0 / 0 / 0 | 0.06 / 0.19 / 0.28 |

**1. The network type decides the case.** In a low-temperature network the heat is worth about 21 €/MWh at the median, and the network can pay something in 97% of futures. In a conventional network the median break-even is negative: the electrolyser owner would have to pay the network to take the heat. The booster heat pump eats most of the value, because it only runs when the wind blows and it competes with the network's own heat pumps.

**2. The network can pay less than the heat costs to produce with its alternatives.** Even in a low-temperature network the break-even price is mostly below the 30 to 70 €/MWh it costs to make heat with heat pumps or electric boilers, and well below the former surplus-heat price cap. The pipe, the heat exchanger and the summer surplus take their share. At the most a low-temperature network can afford, the heat lowers LCOH by about 0.2 €/kg (P90 0.28 €/kg). Estimates that combine full heat use with a heat price near heat pump cost (up to about 0.9 €/kg) are out of reach.

**3. About a quarter of the heat is lost in summer.** When demand is low, must-run base load fills the network, and the heat has nowhere to go from June to September.

![Monthly use and distance](figures/monthly_use_and_distance.png)

**4. Distance is the main design lever.** In the base case a low-temperature network breaks even out to about 11 km. A conventional network does not break even at any distance. Siting the electrolyser close to the network matters more than any price assumption.

![Sobol indices](figures/sobol_breakeven.png)

**5. Different networks, different risks.** Distance to the network is the largest driver for both network types. For a conventional network, the next largest is **how long the electrolyser actually runs** (Sobol index 0.23): the network invests in a pipe and booster that depend on a hydrogen project that may close early. That is a counterparty risk to deal with in the contract, for example through a minimum supply term or a shared investment.

**6. Electrification lowers the value of excess heat.** The more of the network's heat comes from its own heat pumps, the less the electrolyser heat saves. In the base low-temperature case the break-even price falls from about 28 to 19 €/MWh as the heat pump share rises from 30% to 90%.

**7. Wind timing matters less than expected.** The heat arrives in windy hours, when power is cheap and the network's own heat pumps are cheap to run. Even so, the value the heat captures is about 95% of what an even supply over the year would get, because biomass sets the avoided cost in many hours.

## Limitations

- The network is generic, and the demand profile is built from temperature, not measured. A real case needs the network's own load and production data.
- Thermal storage is not modelled. A heat store could shift summer surplus and raise the used share.
- The electrolyser owner's avoided cooling cost is not included. It can justify paying the network a small amount, so a negative break-even does not rule out a deal.
- The capacity credit is a simple share. A full capacity-adequacy check would need a production model of the whole network.

## Data

- DK2 day-ahead prices and DK1 offshore wind production: Energinet, Energi Data Service, CC BY 4.0.
- Copenhagen 2 m temperature: Open-Meteo (JMA GSM model), CC BY 4.0.

See [`../data/README.md`](../data/README.md) for sources and how the input file is built.

## Run it

```bash
python heat_model.py          # base case
python monte_carlo_heat.py    # Monte Carlo, Sobol and charts (about 2 minutes)
```
