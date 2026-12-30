# Step 1: F1 race list, results and qualifying from Jolpica (2023-2025)
# Source: https://api.jolpi.ca/ergast/f1/   License: CC BY-NC-SA 4.0 (credit Jolpica)
import time
import requests
import pandas as pd

# Folder where the csv files are read from AND saved to. Must end with a slash.
# Examples: path = "/Users/you/Documents/f1/"   or   path = "C:/Users/you/Documents/f1/"
# "data/" works when the script is run from the main project folder. The folder must already exist.
path = "data/"

seasons = [2023, 2024, 2025]
collected = str(pd.Timestamp.today().date())   # collection date for documentation

races_rows = []
results_rows = []
quali_rows = []

for season in seasons:

    # ---------- race list (one row per race) ----------
    url = "https://api.jolpi.ca/ergast/f1/" + str(season) + "/races.json?limit=100"
    data = requests.get(url).json()
    time.sleep(1)
    for race in data["MRData"]["RaceTable"]["Races"]:
        races_rows.append({
            "season": int(race["season"]),
            "round": int(race["round"]),
            "race_name": race["raceName"],
            "date": race["date"],
            "time_utc": race.get("time", ""),
            "circuit_id": race["Circuit"]["circuitId"],
            "locality": race["Circuit"]["Location"]["locality"],
            "country": race["Circuit"]["Location"]["country"],
            "latitude": race["Circuit"]["Location"]["lat"],
            "longitude": race["Circuit"]["Location"]["long"],
            "collected": collected,
        })

    # ---------- results (one row per driver per race) ----------
    offset = 0
    total = 1
    while offset < total:
        url = ("https://api.jolpi.ca/ergast/f1/" + str(season) +
               "/results.json?limit=100&offset=" + str(offset))
        data = requests.get(url).json()
        time.sleep(1)
        total = int(data["MRData"]["total"])
        for race in data["MRData"]["RaceTable"]["Races"]:
            for r in race["Results"]:
                results_rows.append({
                    "season": int(race["season"]),
                    "round": int(race["round"]),
                    "date": race["date"],
                    "driver_id": r["Driver"]["driverId"],
                    "driver_code": r["Driver"].get("code", ""),
                    "driver_name": r["Driver"]["givenName"] + " " + r["Driver"]["familyName"],
                    "team": r["Constructor"]["name"],
                    "grid": r["grid"],
                    "position": r["position"],
                    "points": r["points"],
                    "laps": r["laps"],
                    "status": r["status"],
                    "collected": collected,
                })
        offset = offset + 100

    # ---------- qualifying (one row per driver per race) ----------
    offset = 0
    total = 1
    while offset < total:
        url = ("https://api.jolpi.ca/ergast/f1/" + str(season) +
               "/qualifying.json?limit=100&offset=" + str(offset))
        data = requests.get(url).json()
        time.sleep(1)
        total = int(data["MRData"]["total"])
        for race in data["MRData"]["RaceTable"]["Races"]:
            for q in race["QualifyingResults"]:
                quali_rows.append({
                    "season": int(race["season"]),
                    "round": int(race["round"]),
                    "date": race["date"],
                    "driver_id": q["Driver"]["driverId"],
                    "quali_position": q["position"],
                    "q1": q.get("Q1", ""),
                    "q2": q.get("Q2", ""),
                    "q3": q.get("Q3", ""),
                    "collected": collected,
                })
        offset = offset + 100

races = pd.DataFrame(races_rows)
results = pd.DataFrame(results_rows)
quali = pd.DataFrame(quali_rows)

# everything comes in as text, so convert the number columns
for col in ["grid", "position", "points", "laps"]:
    results[col] = pd.to_numeric(results[col], errors="coerce")
quali["quali_position"] = pd.to_numeric(quali["quali_position"], errors="coerce")
races["latitude"] = pd.to_numeric(races["latitude"])
races["longitude"] = pd.to_numeric(races["longitude"])

races.to_csv(path + "races.csv", index=False)
results.to_csv(path + "results.csv", index=False)
quali.to_csv(path + "qualifying.csv", index=False)

print("races:", len(races), "(expect 70)")
print("results:", len(results), "(expect about 1398)")
print("qualifying:", len(quali), "(expect about 1398)")
