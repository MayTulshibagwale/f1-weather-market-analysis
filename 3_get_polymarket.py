# Step 3: Driver win probabilities from Polymarket (public read-only APIs, no login)
#   Gamma API (finds the race market): https://gamma-api.polymarket.com
#   CLOB API (price history):          https://clob.polymarket.com
# Needs races.csv from step 1. Makes polymarket.csv for the merge step.
import time
import requests
import pandas as pd

# Folder where the csv files are read from AND saved to. Must end with a slash.
# Examples: path = "/Users/you/Documents/f1/"   or   path = "C:/Users/you/Documents/f1/"
# "data/" works when the script is run from the main project folder. The folder must already exist.
path = "data/"

races = pd.read_csv(path + "races.csv")
collected = str(pd.Timestamp.today().date())

rows = []
not_found = []

for i in range(len(races)):
    race = races.iloc[i]

    # markets only exist from late 2024, so skip 2023
    if race["season"] < 2024:
        continue

    # race start as a unix time in seconds (pandas treats this time as UTC)
    start = pd.Timestamp(race["date"] + " " + str(race["time_utc"]).replace("Z", ""))
    start_ts = int(start.timestamp())

    # ---------- 1. search for the race winner market ----------
    url = "https://gamma-api.polymarket.com/public-search"
    params = {"q": race["race_name"] + " winner"}
    data = requests.get(url, params=params).json()
    time.sleep(.5)

    # titles are inconsistent, so look for "winner" and the first word of the race name
    first_word = race["race_name"].split(" ")[0].lower()
    event = None
    for e in data.get("events", []):
        title = e["title"].lower()
        if "winner" in title and first_word in title:
            end = str(e.get("endDate", ""))[:10]
            # if the event has an end date, it must be within 3 days of the race
            if end == "" or abs((pd.Timestamp(end) - pd.Timestamp(race["date"])).days) <= 3:
                event = e
                break

    if event is None:
        not_found.append(str(race["season"]) + " " + race["race_name"])
        continue

    # ---------- 2. one market per driver ----------
    for m in event["markets"]:
        name = m.get("groupItemTitle", "")

        # remove placeholders like "Driver A" and "Other"
        if name == "" or name.startswith("Driver ") or "other" in name.lower():
            continue

        # clobTokenIds looks like ["123...", "456..."]; the first one is the "Yes" token
        token = m["clobTokenIds"].split('"')[1]

        # ---------- 3. price history for that driver ----------
        history = []
        for fidelity in [60, 720, 1440]:    # minutes between points, try finer first
            hp = {
                "market": token,
                "startTs": start_ts - 7 * 86400,    # 7 days before the race
                "endTs": start_ts + 86400,          # 1 day after the start
                "fidelity": fidelity,
            }
            h = requests.get("https://clob.polymarket.com/prices-history", params=hp).json()
            time.sleep(.5)
            history = h.get("history", [])
            if len(history) > 0:
                break

        if len(history) == 0:
            continue

        # last price at or before each time point (history is in time order)
        prob_24h = None
        prob_before = None
        prob_final = None
        for point in history:
            if point["t"] <= start_ts - 86400:
                prob_24h = point["p"]
            if point["t"] <= start_ts:
                prob_before = point["p"]
            prob_final = point["p"]

        rows.append({
            "season": race["season"],
            "round": race["round"],
            "date": race["date"],
            "event_title": event["title"],
            "driver_name": name,
            "prob_24h": prob_24h,
            "prob_before": prob_before,
            "prob_final": prob_final,
            "collected": collected,
        })

    print("done:", race["season"], race["race_name"])

market = pd.DataFrame(rows)
market.to_csv(path + "polymarket.csv", index=False)

print("rows:", len(market), "(expect about 720)")
print("races found:", market[["season", "round"]].drop_duplicates().shape[0], "(expect about 35)")
print("races with no market found:")
for r in not_found:
    print("  ", r)
