# Data

`hourly_inputs_2019_2025.csv.gz` holds one row per hour from 2019 to 2025:

| Column | Meaning | Source |
|---|---|---|
| `HourUTC` | Hour start, UTC | |
| `year` | Calendar year, Danish local time | |
| `price_dk2` | Day-ahead price, East Denmark (DK2), EUR/MWh | Energinet, Energi Data Service (Elspotprices; complete-quarter hourly averages from October 2025) |
| `wind_cf` | Hourly output of West Danish (DK1) offshore wind parks of 100 MW or more, divided by each year's 99.5th percentile output, used as a North Sea offshore wind profile | Energinet, Energi Data Service (ProductionConsumptionSettlement) |
| `temp_c` | 2 m air temperature, Copenhagen (55.68 N, 12.57 E), °C | Open-Meteo, JMA GSM model, previous-day-2 run |

All sources are licensed CC BY 4.0. The raw series were taken from the public mirror in [github.com/ougasta2/CT4DP](https://github.com/ougasta2/CT4DP), which stores the original API responses with checksums. To rebuild the file:

```bash
git clone --depth 1 https://github.com/ougasta2/CT4DP.git
python prepare_data.py CT4DP
```

The offshore wind profile is normalised per year because installed capacity changed over the period. The temperature is a two-day-ahead forecast, not a measurement, which is close enough for a degree-hour heat demand profile.
