# Step 2: Weather for each race from Open-Meteo Historical Weather API (ERA5)
# Data: Open-Meteo.com, license CC BY 4.0 (credit Open-Meteo)
# Needs races.csv from step 1.
import time
import requests
import pandas as pd

# Folder where the csv files are read from AND saved to. Must end with a slash.
# Examples: path = "/Users/you/Documents/f1/"   or   path = "C:/Users/you/Documents/f1/"
# "data/" works when the script is run from the main project folder. The folder must already exist.
path = "data/"

races = pd.read_csv(path + "races.csv")
collected = str(pd.Timestamp.today().date())

hourly_list = []     # one DataFrame per race (24 rows each)
summary_rows = []    # one row per race

for i in range(len(races)):
    race = races.iloc[i]

    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": race["latitude"],
        "longitude": race["longitude"],
        "start_date": race["date"],
        "end_date": race["date"],
        "hourly": "temperature_2m,relative_humidity_2m,rain,wind_speed_10m,cloud_cover",
        "timezone": "UTC",
    }
    data = requests.get(url, params=params).json()
    time.sleep(1)

    hourly = pd.DataFrame(data["hourly"])
    hourly["time"] = pd.to_datetime(hourly["time"])
    hourly["season"] = race["season"]
    hourly["round"] = race["round"]
    hourly["date"] = race["date"]
    hourly["collected"] = collected
    hourly_list.append(hourly)

    # race start (UTC) to 2 hours later
    start = pd.to_datetime(race["date"] + " " + str(race["time_utc"]).replace("Z", ""))
    end = start + pd.Timedelta(hours=2)
    window = hourly[(hourly["time"] >= start.floor("h")) & (hourly["time"] <= end.floor("h"))]

    summary_rows.append({
        "season": race["season"],
        "round": race["round"],
        "date": race["date"],
        "race_name": race["race_name"],
        "temp_mean": window["temperature_2m"].mean(),
        "humidity_mean": window["relative_humidity_2m"].mean(),
        "rain_total_mm": window["rain"].sum(),
        "wind_mean": window["wind_speed_10m"].mean(),
        "cloud_mean": window["cloud_cover"].mean(),
        "wet_openmeteo": window["rain"].sum() >= 1,   # 1 mm or more = wet
        "collected": collected,
    })

hourly_all = pd.concat(hourly_list)
summary = pd.DataFrame(summary_rows)

hourly_all.to_csv(path + "weather_hourly.csv", index=False)
summary.to_csv(path + "weather_summary.csv", index=False)

print("hourly rows:", len(hourly_all), "(expect 1680)")
print("summary rows:", len(summary), "(expect 70)")
print("wet races (>= 1 mm):", summary["wet_openmeteo"].sum(), "(expect about 5)")
