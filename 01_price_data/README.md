# 1. DK2 electricity prices 2019-2025: what they mean for district heating

District heating in Denmark is moving from fuels to electricity (large heat pumps and electric boilers). The cost of heat now follows the hourly electricity price. This part summarises seven years of hourly day-ahead prices in East Denmark (DK2) through a district heating lens: the price level, how volatile prices are, how often they go negative, and what it costs to run a large heat pump.

## Results

| Year | Mean price (€/MWh) | P10 | P90 | Negative hours | Average daily spread (€/MWh) | Wind capture ratio | Heat pump running cost, mean (€/MWh heat) |
|---|---|---|---|---|---|---|---|
| 2019 | 40 | 28 | 54 | 95 | 26 | 0.94 | 19 |
| 2020 | 28 | 7 | 52 | 89 | 36 | 0.85 | 16 |
| 2021 | 88 | 29 | 174 | 24 | 84 | 0.91 | 34 |
| 2022 | 210 | 27 | 427 | 5 | 194 | 0.78 | 72 |
| 2023 | 81 | 12 | 142 | 231 | 96 | 0.83 | 32 |
| 2024 | 71 | 9 | 122 | 275 | 104 | 0.84 | 29 |
| 2025 | 82 | 6 | 137 | 265 | 119 | 0.93 | 32 |

Heat pump running cost assumes COP 3.2, a tariff and tax of 15 €/MWh on electricity, and 2 €/MWh variable O&M.

![Price duration curves](figures/price_duration_curves.png)

**1. Prices have not gone back to before 2021.** The 2022 crisis year averaged 210 €/MWh. Since then the mean has settled at 70 to 83 €/MWh, about twice the 2019-2020 level.

**2. Volatility is the bigger change.** The average gap between the highest and lowest price within a day has grown from 26 to 36 €/MWh in 2019-2020 to 96 to 119 €/MWh in 2023-2025. Negative prices now occur 230 to 275 hours a year. Both raise the value of flexibility: heat storage, heat pumps that can shift their running hours, and electric boilers for the cheapest hours.

![Price metrics by year](figures/price_metrics_by_year.png)

**3. Windy hours are cheap hours.** Offshore wind earns 6 to 22% less than the average price (capture ratio 0.78 to 0.94). Electricity demand that follows wind, such as an electrolyser fed by offshore wind, buys power at below-average prices. Any heat it releases also arrives when the network's own heat pumps are cheap to run (see part 2).

**4. Running a heat pump is cheap in a normal year, but the risk sits in the tail.** Mean running cost was 29 to 32 €/MWh of heat in 2023-2025, rising to 45 to 51 €/MWh in the most expensive 10% of hours. In 2022 the mean was 72 €/MWh. A heat-pump-heavy network carries this price risk directly, which is why the following parts treat electricity price as an uncertain input rather than a fixed number.

![Heat pump running cost by month](figures/heat_pump_heat_cost_monthly.png)

## Run it

```bash
python price_analysis.py
```

Results are written to `results/price_statistics.csv` and charts to `figures/`.
