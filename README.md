# BikeFlow

[![Continuous integration](https://github.com/alman002/BikeFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/alman002/BikeFlow/actions/workflows/ci.yml) · [Руководство на русском](docs/LEARNING_RU.md) · [Model card](docs/MODEL_CARD.md)

**Where do rides begin?** BikeFlow maps expected hourly bike departures across Jersey City and Hoboken. Pick a station and a weekday to see its daily profile and peak. The benchmark asks a practical question: can a shared count model beat a simple historical average after just 24 days of observations?

![Real browser screenshot of the locally rebuilt January research map; HB102 at Tuesday 17:00 has 11.74 expected departures](docs/research-map.png)

*Research layer, generated locally from the official January archive. The default [offline tour](docs/offline-tour.png) uses clearly labeled fictional stations.*

## Run it

From a clone, on Linux or macOS (including Apple Silicon), run **`./run.sh`** with Python 3. Open **http://127.0.0.1:8783/**. Nothing is installed or downloaded. Select a day, drag the hour, and click a circle or choose a station from the keyboard-accessible list. Darker and larger circles mean more predicted departures; orange marks your selection. Set `PORT=8888 ./run.sh` if the port is busy.

| Layer | What you see | Network |
|---|---|---|
| Offline tour (default) | 24 fictional stations from a seeded demand simulator; a fitted model supplies the curves | None |
| Research (`/?layer=research`) | 83 training-observed stations, median training coordinates, model-predicted weekly profiles | One official 1.80 MiB archive during the first experiment; map needs no tiles, tokens or network |

## Experiment

Use **Python 3.12** for the pinned research environment:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m bikeflow.experiment
./run.sh
```

Open **http://127.0.0.1:8783/?layer=research**. The command verifies the source SHA-256, extracts one named CSV into the ignored cache, builds the hourly panel in DuckDB, fits two models, and writes [aggregate metrics](results/metrics.json) and a local-only forecast layer. No trip records are shipped. Use `--cache`, `--out` or `--web` to change locations. To regenerate the independent fictional tour: `python -m bikeflow.fixture` (seed 417).

### What the holdout says

January 1–24, 2024 trains both models. January 25–31 is a single untouched chronological test week. MAE is in **departures per station-hour**, including zeros. Scores below are from a full run, not the synthetic tour.

| Test group | Station-hours | Station × weekday × hour mean | Poisson regression |
|---|---:|---:|---:|
| All 83 known stations | 13,944 | **0.727302** | 0.739580 |
| Busiest 17 training stations | 2,856 | 1.194736 | **1.185940** |

**The simple mean wins overall.** Poisson narrowly improves MAE in the training-defined busy group. Neither small difference establishes a general advantage: this is one winter month, one regional system and one split. The map deliberately exposes the Poisson model's expected count, not a claim that it is the best model.

- 50,661 raw records; 50,651 valid NJ-origin departures after date, identifier, station-code and duplicate checks. Exactly 50,651 departures were recovered from the station-hour panel.
- 83 × 744 = 61,752 station-hours, including 37,894 zeros. There were no test-only departures at new stations. A zero records no observed departure; it cannot distinguish lack of bikes, lack of demand or a closed station.
- The comparison uses training-known NJ station IDs only. “Busy” is the top 20% (rounded up) by **training** trip total; ties break by ID. No full-month popularity or future labels enter features.
- Features: station identity, weekday-hour, and station × day type × daypart. The Poisson model uses a log link and fixed L2 penalty 0.0005. The baseline averages up to four matching station-hours. No weather, events, current occupancy, or rider attributes.
- Time is local civil time. January has no daylight-saving transition. Results are backtesting, not live dispatch guidance.

### Architecture

```mermaid
flowchart LR
  A[Official monthly ZIP + checksum] --> B[DuckDB SQL: parse / filter / deduplicate]
  B --> C[Stations × every local hour / fill zero]
  C --> D[Chronological split]
  D --> E[Station-weekhour mean]
  D --> F[One-hot Poisson GLM]
  E --> G[Held-out grouped MAE]
  F --> G
  F --> H[Private local prediction atlas]
  H --> I[Leaflet map + SVG station profile]
  J[Seeded fictional simulator] --> K[Offline fixture predictions]
  K --> I
```

[SQL transformation](sql/station_hours.sql) · [Forecast and score](bikeflow/experiment.py) · [Offline simulator](bikeflow/fixture.py) · [Map interactions](web/app.js)

## Verify

```bash
python -m unittest discover -s tests -v
python -m pip install playwright==1.62.0
python -m playwright install chromium
python scripts/browser_check.py
```

Linux CI is pinned to Ubuntu 24.04 and uses the runner browser when present, installing dependencies and a compatible headless shell otherwise. The browser test starts the real launcher, checks map and keyboard controls, changes weekday and hour, verifies mobile fit, and asserts no external page requests. `--screenshots` captures the running tour and, if built, the real research layer. Set `CHROMIUM_BIN` to use an installed compatible Chromium. The GitHub Actions workflow tests and packages the offline app as a downloadable artifact; it does not host a public server.

## Data and credits

- Historical trip data: [system-data page](https://citibikenyc.com/system-data), [January 2024 Jersey City archive](https://s3.amazonaws.com/tripdata/JC-202401-citibike-tripdata.csv.zip), [provider's data agreement](https://citibikenyc.com/data-sharing-policy). This is an independent educational analysis, not an operator product. No operator logos, rider identifications, raw or stand-alone trip extracts.
- [U.S. Census Bureau hydrography](https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Hydro/MapServer/1) provides water geometry for geographic context, not routing. [Leaflet](https://leafletjs.com/) is vendored for offline use.
- MIT covers the original software, not source data or other parties' work. See [notices](THIRD_PARTY.md).

For an independent full check, manually dispatch the workflow's additional `reproduce` job: it downloads the official archive and compares held-out scores against the release reference (absolute MAE tolerance 0.0002 for numerical differences).
