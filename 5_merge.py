# Step 5: Merge the four datasets into ONE csv (f1_merged.csv)
#   1. Jolpica race results + qualifying  (main table, one row per driver per race)
#   2. Open-Meteo weather                 (one row per race, same for every driver)
#   3. Polymarket win probabilities       (one row per driver per race, optional)
#   4. OpenF1 track weather and tyres     (one row per race, optional)
# Everything is added with a left join, so no result rows are ever lost.
#
# Needs: results.csv, qualifying.csv, races.csv, weather_summary.csv  (steps 1 and 2)
# Optional: polymarket.csv (step 3) and openf1_races.csv (step 4). Missing files are skipped.
import pandas as pd

# Folder where the csv files are read from AND saved to. Must end with a slash.
# Examples: path = "/Users/you/Documents/f1/"   or   path = "C:/Users/you/Documents/f1/"
# "data/" works when the script is run from the main project folder. The folder must already exist.
path = "data/"

results = pd.read_csv(path + "results.csv")
quali = pd.read_csv(path + "qualifying.csv")
races = pd.read_csv(path + "races.csv")
weather = pd.read_csv(path + "weather_summary.csv")

# ---------- name key: makes "Carlos Sainz Jr." and "Carlos Sainz" the same ----------
results["name_key"] = (results["driver_name"].str.lower()
                       .str.replace(".", "", regex=False)
                       .str.replace(" jr", "", regex=False)
                       .str.strip())

# lookup table for names that still do not match (add rows as you find them)
# left side = name on Polymarket (lower-case), right side = Jolpica name key
name_fixes = {
    "alex albon": "alexander albon",
    "kimi antonelli": "andrea kimi antonelli",
    "nico hulkenberg": "nico hülkenberg",
    "sergio perez": "sergio pérez",
    "andrea antonelli": "andrea kimi antonelli",
    # the 2025 Singapore market lists drivers by last name only
    "albon": "alexander albon",
    "alonso": "fernando alonso",
    "antonelli": "andrea kimi antonelli",
    "bearman": "oliver bearman",
    "bortoleto": "gabriel bortoleto",
    "colapinto": "franco colapinto",
    "gasly": "pierre gasly",
    "hadjar": "isack hadjar",
    "hamilton": "lewis hamilton",
    "hulkenberg": "nico hülkenberg",
    "lawson": "liam lawson",
    "leclerc": "charles leclerc",
    "norris": "lando norris",
    "ocon": "esteban ocon",
    "piastri": "oscar piastri",
    "russell": "george russell",
    "sainz": "carlos sainz",
    "stroll": "lance stroll",
    "tsunoda": "yuki tsunoda",
    "verstappen": "max verstappen",
}

# ---------- 1. add qualifying (match on season, round, driver_id) ----------
quali_small = quali[["season", "round", "driver_id", "quali_position"]]
merged = results.merge(quali_small, on=["season", "round", "driver_id"], how="left")

# ---------- 2. add race name and circuit info ----------
race_small = races[["season", "round", "race_name", "circuit_id", "country"]]
merged = merged.merge(race_small, on=["season", "round"], how="left")

# ---------- 3. add weather (same for every driver in a race) ----------
weather_small = weather[["season", "round", "temp_mean", "humidity_mean",
                         "rain_total_mm", "wind_mean", "cloud_mean", "wet_openmeteo"]]
merged = merged.merge(weather_small, on=["season", "round"], how="left")

# ---------- 3b. add OpenF1 track weather and tyre data (optional) ----------
try:
    of1 = pd.read_csv(path + "openf1_races.csv")
    of1_small = of1[["season", "round", "rain_share_track", "track_temp_mean",
                     "wet_tyres_any", "wet_tyre_share"]]
    merged = merged.merge(of1_small, on=["season", "round"], how="left")
except FileNotFoundError:
    print("openf1_races.csv not found, OpenF1 columns left out")

# ---------- 4. add Polymarket (optional) ----------
# match each market row to a Jolpica race by date, allowing +/- 1 day
races["date_dt"] = pd.to_datetime(races["date"])

try:
    market = pd.read_csv(path + "polymarket.csv")
    market["date_dt"] = pd.to_datetime(market["date"])

    seasons_found = []
    rounds_found = []
    for i in range(len(market)):
        season = None
        rnd = None
        for j in range(len(races)):
            diff = abs((market["date_dt"].iloc[i] - races["date_dt"].iloc[j]).days)
            if diff <= 1:
                season = races["season"].iloc[j]
                rnd = races["round"].iloc[j]
        seasons_found.append(season)
        rounds_found.append(rnd)
    market["season"] = seasons_found
    market["round"] = rounds_found

    market["name_key"] = (market["driver_name"].str.lower()
                          .str.replace(".", "", regex=False)
                          .str.replace(" jr", "", regex=False)
                          .str.strip())
    market["name_key"] = market["name_key"].replace(name_fixes)

    market_small = market[["season", "round", "name_key", "prob_24h",
                           "prob_before", "prob_final"]]
    market_small = market_small.drop_duplicates(["season", "round", "name_key"])
    merged = merged.merge(market_small, on=["season", "round", "name_key"], how="left")

    # market rows that did not match a driver (name problems, placeholders)
    check = market.merge(results[["season", "round", "name_key"]],
                         on=["season", "round", "name_key"], how="left", indicator=True)
    unmatched = check[check["_merge"] == "left_only"]
    unmatched.to_csv(path + "polymarket_unmatched.csv", index=False)
    print("polymarket rows with no match:", len(unmatched), "(saved to polymarket_unmatched.csv)")
    print("result rows with market data:", int(merged["prob_before"].notna().sum()))
except FileNotFoundError:
    print("polymarket.csv not found, market columns left out")

# ---------- save the one final file ----------
merged = merged.drop(columns=["name_key"])
merged.to_csv(path + "f1_merged.csv", index=False)

print("final rows:", len(merged), "(expect about 1398)")
print("final columns:", list(merged.columns))
