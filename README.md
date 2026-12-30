# Formula 1 Weather & Prediction Market Analysis

How well do prediction markets call Formula 1 races, and do their favorites do worse when it rains? This project compares Polymarket win odds with actual results, weather and tyre data. It covers all 70 races from 2023 to 2025, with market odds for 25 of them.

![Dashboard overview](images/dashboard_overview.png)

## What we found

- With prediction market data for 25 races, the pre-race favorite won **12 of 22 dry races (55%)** and **0 of 3 wet races**.
- The favorite still finished second in all three wet races.
- **Three wet races are too few to say that rain hurts favorites.** The pattern is interesting, but it could be chance.

*Favorite* means the driver with the highest market probability at race start. *Wet* means at least one driver used intermediate or wet tyres.

## The data

`data/f1_merged.csv` has 1,398 rows, one per driver per race, built from four public APIs.

| Source | What it adds | Coverage |
|---|---|---|
| [Jolpica](https://github.com/jolpica/jolpica-f1) | Race results and qualifying | 70 races |
| [Open-Meteo](https://open-meteo.com/) | Temperature, rain, wind, humidity and cloud cover | 70 races |
| [OpenF1](https://openf1.org/) | Track weather and tyre use | 70 races |
| [Polymarket](https://polymarket.com/) | Win probability for each driver | 25 races, 2024 and 2025 |

## How it works

| Script | What it does |
|---|---|
| `src/1_get_jolpica.py` | Downloads the race list, results and qualifying |
| `src/2_get_weather.py` | Gets hourly weather and summarizes the race window |
| `src/3_get_polymarket.py` | Finds each race market and reads the odds before the race |
| `src/4_get_openf1.py` | Gets track weather and tyre use |
| `src/5_merge.py` | Joins everything into one file |

**Matching driver names** was the main cleaning problem. Prediction markets write names differently from the official results ("Sergio Perez" and "Sergio Pérez"), and one race listed last names only. Fixing this recovered 31 market records, for 376 in total. The only 3 left unmatched are drivers with no result in that race.

## Run it

```bash
pip install -r requirements.txt
python src/5_merge.py
```

This rebuilds `f1_merged.csv` from the files in `data/`. To download everything again, run scripts 1 to 5 in order from the main project folder. New downloads may differ slightly from the saved files.

To see the dashboard, download `docs/index.html` and open it in a browser. It works offline.

## Limits

- Market odds cover only 25 of the 70 races.
- Weather from Open-Meteo is modeled for the area, so it can miss short showers at the track. That is why tyre use defines a wet race here.
- Starting position, incidents and strategy also affect results, and this comparison doesn't control for them.

## Credits

This was a team project for a Business Intelligence course at Texas Tech University, Fall 2026.

May led the project, tested the data sources and delivered the presentation. The pipeline code was written by a teammate, with her support.

Data: Jolpica and OpenF1 (CC BY-NC-SA 4.0), Open-Meteo (CC BY 4.0) and Polymarket. The data here is shared for non-commercial, educational use. This project isn't affiliated with Formula 1.
