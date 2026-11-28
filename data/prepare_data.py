"""
Build the hourly input table (2019-2025) used by the excess-heat study.

Sources (both CC BY 4.0), taken from the public mirror in github.com/ougasta2/CT4DP:
- Energinet, Energi Data Service: DK2 day-ahead prices (Elspotprices / complete-quarter
  hourly bridge from Oct 2025) and DK1 offshore wind production (>=100 MW parks).
- Open-Meteo (JMA GSM, previous-day-2 run): 2 m temperature for Copenhagen (55.68 N, 12.57 E).
"""
import gzip, json, os, sys
import numpy as np
import pandas as pd

src = sys.argv[1]  # path to the CT4DP clone

prices = pd.read_csv(f"{src}/data/decade/prices_hourly_2016_2025.csv.gz", parse_dates=["HourUTC"])
prices = prices[prices.PriceArea == "DK2"][["HourUTC", "SpotPriceEUR"]].rename(columns={"SpotPriceEUR": "price_dk2"})

prod = pd.read_csv(f"{src}/data/decade/production_2016_2025.csv.gz", parse_dates=["HourUTC"])
prod = prod[prod.PriceArea == "DK1"][["HourUTC", "OffshoreWindGe100MW_MWh"]].rename(columns={"OffshoreWindGe100MW_MWh": "offshore_dk1_mwh"})

w = json.load(gzip.open(f"{src}/data/external/weather/DK2_jma_day2.json.gz"))
body = json.loads(w["body"])["hourly"]
temp = pd.DataFrame({"HourUTC": pd.to_datetime(body["time"]).tz_localize("UTC"),
                     "temp_c": body["temperature_2m_previous_day2"]})

df = prices.merge(prod, on="HourUTC").merge(temp, on="HourUTC")
df["year"] = df.HourUTC.dt.tz_convert("Europe/Copenhagen").dt.year
df = df[(df.year >= 2019) & (df.year <= 2025)].copy()
df["temp_c"] = df["temp_c"].interpolate(limit=6)
df["offshore_dk1_mwh"] = df["offshore_dk1_mwh"].interpolate(limit=6)

# Offshore wind capacity factor: normalise each year by its 99.5th percentile output,
# because installed capacity changed over the period.
cap = df.groupby("year")["offshore_dk1_mwh"].transform(lambda s: s.quantile(0.995))
df["wind_cf"] = (df["offshore_dk1_mwh"] / cap).clip(0, 1)

df = df.dropna(subset=["price_dk2", "wind_cf", "temp_c"])
df[["HourUTC", "year", "price_dk2", "wind_cf", "temp_c"]].to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hourly_inputs_2019_2025.csv.gz"), index=False, float_format="%.4f")
print(df.groupby("year").agg(hours=("price_dk2", "size"), price_mean=("price_dk2", "mean"),
                             wind_flh=("wind_cf", "sum"), temp_mean=("temp_c", "mean")).round(1))
print("corr(price, wind_cf) by year:\n", df.groupby("year").apply(lambda g: g.price_dk2.corr(g.wind_cf)).round(2))
