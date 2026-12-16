# energy-pipeline
![tests](https://github.com/fadiunicode/energy-pipeline/actions/workflows/tests.yml/badge.svg)
Builds an hourly table of electricity consumption and production in Provence-Alpes-Côte d'Azur,
joined with the weather in Marseille, from the live open-data APIs or from a frozen copy.

## Pipeline

```
ingest -> validate -> transform -> validate -> save
```

- **ingest**: download the raw data (`--source api`) or read the frozen copy (`--source frozen`)
- **validate**: check the raw consumption against a schema (pandera)
- **transform**: clean each source, average to one row per UTC hour, join on the hour
- **validate**: check the final table (types, ranges, unique and sorted UTC timestamps)
- **save**: merge with the existing file and write `data/processed/energy_hourly.parquet`

The pipeline can be re-run safely: it is idempotent. Running it several times gives the same
table, and an hour that already exists is replaced by its newest version.
If a validation fails, nothing is written and the command exits with code 1.

## Data sources

| File in `data/frozen/` | Content | Source |
|---|---|---|
| `consumption_paca.csv` | Consumption and production in PACA every 15 or 30 min, since Nov. 2024 (MW) | [ODRÉ, éCO2mix regional data](https://odre.opendatasoft.com/explore/dataset/eco2mix-regional-tr/) |
| `weather_marseille.csv` | Hourly temperature, wind speed, humidity in Marseille | [Open-Meteo historical weather API](https://open-meteo.com/en/docs/historical-weather-api) |

Neither API needs an account or a key. Settings (data folder, region code, coordinates) are in
`config.toml`; the data folder can be overridden with the `DATA_DIR` environment variable.

## Install

Requires Python 3.12 or newer and Git.

**With uv (recommended)**

```
uv sync
```

**With conda**

```
conda create -n mlops python=3.12 -y
conda activate mlops
python -m pip install --upgrade pip
pip install -e . --group dev
```

Conda users: type the commands below without the `uv run` prefix.

Check the installation:

```
uv run python check_setup.py
```

## Run

```
uv run python -m energy_pipeline.pipeline --source frozen
uv run python -m energy_pipeline.pipeline --source api --days 10
```

`--source frozen` works without internet. `--source api` fetches the last `--days` days
(default 10) and adds them to the existing table.

## Tests and code checks

```
uv run pytest
uv run ruff check
uv run ruff format
```

## Output columns (`data/processed/energy_hourly.parquet`)

| Column | Unit | Meaning |
|---|---|---|
| `timestamp` | UTC | Start of the hour |
| `consumption_mw` | MW | Mean regional electricity consumption over the hour |
| `solar_mw` | MW | Mean solar production |
| `wind_mw` | MW | Mean wind production |
| `hydro_mw` | MW | Mean hydro production (negative when pumping) |
| `thermal_mw` | MW | Mean thermal (fossil) production |
| `temperature_c` | °C | Air temperature at 2 m in Marseille |
| `wind_kmh` | km/h | Wind speed at 10 m in Marseille |
| `humidity_pct` | % | Relative humidity at 2 m in Marseille |

When ODRÉ publishes the same timestamp several times, the most reviewed version is kept:
définitives, then consolidées, then temps réel.

## Project layout

```
config.toml              settings
src/energy_pipeline/     config, ingest, validate, transform, pipeline
tests/                   pytest tests
notebooks/               exploration only (archived, not maintained)
data/frozen/             frozen copy of the data (in Git)
data/processed/          pipeline output (not in Git)
```

## Automation

Two GitHub Actions workflows run in `.github/workflows/`:

- **tests** (`tests.yml`): on every push and every pull request, runs `ruff check`,
  `ruff format --check` and `pytest`. The badge at the top of this file shows the result.
- **refresh data** (`refresh.yml`): every day at 05:17 UTC, runs the pipeline on the last
  10 days from the live APIs and commits `data/processed/energy_hourly.parquet` if it changed.
  It can also be started by hand: Actions > refresh data > Run workflow.

Results are in the **Actions** tab of the repository. A failed run (for example a validation
error) is marked in red and GitHub sends an email. Commits made by the scheduled run are
signed `github-actions[bot]`.

API keys are never written in the code: locally they go in a `.env` file (ignored by Git),
on GitHub in Settings > Secrets and variables > Actions.

## Application

Start the app:

```
uv run streamlit run app/streamlit_app.py
```

It opens in the browser at http://localhost:8501 (Ctrl+C to stop).
The app uses the table in `data/processed/` and the models in `models/`.
To get the new data, run `git pull` and start the app again.

## Monitoring

`uv run python -m energy_pipeline.monitoring` checks the hourly table and writes
`reports/monitoring.json` (committed) and `reports/monitoring.html` (the full Evidently page,
not committed). With `--check`, it stops with code 1 if a check fails.

- Freshness: the last row must be less than 72 hours old.
- Completeness: at most 2% of the hours of the last 30 days may be missing.
- Drift: the last 30 days are compared with the same days one year earlier (Wasserstein
  distance, threshold 0.1). Drift is reported but does not stop the workflow.

The daily refresh runs these checks. A red run at "Monitor the data" means the table is stale
or has a gap: read the CHECK FAILED line in the log. The full page is kept 14 days as an
artifact of the run.
