# Step 4: Track weather and tyre data from OpenF1 (free, no login) for every race 2023-2025
# Source: https://api.openf1.org/v1/   Docs: https://openf1.org/docs
# Needs races.csv from step 1. Makes openf1_races.csv (one row per race).
#   rain_share_track : share of race-time weather readings with rain at the track (0 to 1)
#   wet_tyres_any    : True if any driver used intermediate or full wet tyres
#   wet_tyre_share   : share of drivers who used intermediate or wet tyres
import time
import requests
import pandas as pd

# Folder where the csv files are read from AND saved to. Must end with a slash.
# Examples: path = "/Users/you/Documents/f1/"   or   path = "C:/Users/you/Documents/f1/"
# "data/" works when the script is run from the main project folder. The folder must already exist.
path = "data/"

races = pd.read_csv(path + "races.csv")
collected = str(pd.Timestamp.today().date())

# ---------- 1. list every race session for the three seasons ----------
sessions = []
for season in [2023, 2024, 2025]:
    data = requests.get("https://api.openf1.org/v1/sessions",
                        params={"year": season, "session_name": "Race"}).json()
    time.sleep(.5)
    if isinstance(data, list):
        sessions = sessions + data
    else:
        print("no sessions returned for", season, ":", data)

print("race sessions found:", len(sessions), "(expect about 70)")

rows = []
not_found = []

for i in range(len(races)):
    race = races.iloc[i]
    race_date = pd.Timestamp(race["date"])

    # ---------- 2. match the Jolpica race to an OpenF1 session by date (+/- 1 day) ----------
    session = None
    best = 99
    for s in sessions:
        session_date = pd.Timestamp(s["date_start"][:10])
        diff = abs((session_date - race_date).days)
        if diff <= 1 and diff < best:
            session = s
            best = diff

    if session is None:
        not_found.append(str(race["season"]) + " " + race["race_name"])
        continue

    key = session["session_key"]

    # ---------- 3. download weather and stints for that session ----------
    results = {}
    for endpoint in ["weather", "stints"]:
        answer = []
        for attempt in range(3):
            r = requests.get("https://api.openf1.org/v1/" + endpoint,
                             params={"session_key": key})
            time.sleep(.5)
            if r.status_code == 200:
                answer = r.json()
                break
            if r.status_code == 404:      # no data for this session
                break
            time.sleep(10)                # rate limit or error, wait and try again
        results[endpoint] = answer

    # ---------- 4. weather at the track ----------
    rain_share = None
    track_temp = None
    air_temp = None
    if len(results["weather"]) > 0:
        w = pd.DataFrame(results["weather"])
        rain = pd.to_numeric(w["rainfall"], errors="coerce")
        rain_share = (rain > 0).mean()
        track_temp = pd.to_numeric(w["track_temperature"], errors="coerce").mean()
        air_temp = pd.to_numeric(w["air_temperature"], errors="coerce").mean()

    # ---------- 5. tyres: did anyone use intermediates or wets? ----------
    wet_any = None
    wet_share = None
    if len(results["stints"]) > 0:
        st = pd.DataFrame(results["stints"])
        compound = st["compound"].astype(str).str.upper()
        wet_drivers = st[compound.isin(["INTERMEDIATE", "WET"])]["driver_number"].nunique()
        all_drivers = st["driver_number"].nunique()
        wet_any = wet_drivers > 0
        wet_share = wet_drivers / all_drivers

    rows.append({
        "season": race["season"],
        "round": race["round"],
        "date": race["date"],
        "race_name": race["race_name"],
        "session_key": key,
        "rain_share_track": rain_share,
        "track_temp_mean": track_temp,
        "air_temp_mean": air_temp,
        "wet_tyres_any": wet_any,
        "wet_tyre_share": wet_share,
        "collected": collected,
    })
    print("done:", race["season"], race["race_name"])

openf1 = pd.DataFrame(rows)
openf1.to_csv(path + "openf1_races.csv", index=False)

print("races saved:", len(openf1), "(expect 70)")
print("races where wet tyres were used:", int(openf1["wet_tyres_any"].fillna(False).astype(bool).sum()))
print("races with no OpenF1 session found:")
for r in not_found:
    print("  ", r)
