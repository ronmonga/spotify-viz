# Spotify listening analysis

This project analyzes personal Spotify extended streaming-history exports with pandas and Altair. Project dependencies and the Python environment are managed with [uv](https://docs.astral.sh/uv/).

Raw Spotify exports and generated data files belong under `data/`, which is intentionally ignored by Git.

## Setup

Install uv, then create the project environment and install the locked runtime and development dependencies:

```sh
uv sync
```

UV reads `.python-version`, installs a UV-managed Python runtime when needed, creates an isolated `.venv`, and installs the exact versions recorded in `uv.lock`. This project is configured not to fall back to Conda or another system Python.

## Important usage situations

### Starting with a new Spotify export

Point `datagetter.py` at the directory containing Spotify's JSON files. It validates the required columns, combines every JSON file, sorts the rows by timestamp, and writes an index-free CSV:

```sh
uv run python datagetter.py data/EXPORT_DIRECTORY \
  --output data/listening.csv
```

### Getting a quick ranked summary

`main.py` prints a ranking by song, album, artist, IP, or Spotify URI. Rankings can use total listening duration (`ms_played`) or the number of listening records (`count`):

```sh
# Top songs by listening time
uv run python main.py data/listening.csv --group-by song --limit 25

# Top artists by number of listening records
uv run python main.py data/listening.csv \
  --group-by artist \
  --unit count \
  --limit 25
```

### Comparing a specific date range

Date-only end boundaries include the entire final day:

```sh
uv run python main.py data/listening.csv \
  --start-date 2025-01-01 \
  --end-date 2025-12-31 \
  --group-by artist
```

### Including or excluding music

Repeat a filter flag to accept alternatives. Prefix a value with `-` to exclude it; use the `--flag=-VALUE` form so the shell does not interpret the minus sign as another option:

```sh
# Hozier or Lorde
uv run python main.py data/listening.csv \
  --artist Hozier \
  --artist Lorde

# Everything except live albums and one artist
uv run python main.py data/listening.csv \
  --album=-Live \
  --artist=-Hozier
```

The same pattern works with `--song`, `--album`, `--artist`, `--ip`, and `--uri`. Matching ignores case, accents, and punctuation.

### Restricting analysis to Spotify tracks

General listening totals retain podcast, local-media, and incomplete rows that have no track URI. Add `--tracks-only` when the analysis should use Spotify track records exclusively:

```sh
uv run python main.py data/listening.csv \
  --tracks-only \
  --group-by artist
```

### Building charts in Python or Jupyter

Filter once with `methods.filter()` and pass the resulting DataFrame to the chart helpers:

```python
import pandas as pd

import methods as m
import spotify_viz as viz

data = pd.read_csv("data/listening.csv")
filtered = m.filter(
    data,
    start_date="2025-01-01",
    end_date="2025-12-31",
    filters={"artists": ["Hozier", "Lorde"]},
)

viz.top_songs(filtered, n=25)
viz.top_albums(filtered, n=25)
viz.top_artists(filtered, n=25)
viz.time_series(filtered, freq="W")
```

These functions return Altair chart objects, which Jupyter displays automatically.

### Viewing listening time in the correct timezone

The listening heatmap converts timestamps before grouping them into local hours:

```python
viz.listening_heatmap(
    filtered,
    timezone="America/Los_Angeles",
)
```

### Examining smoothed listening trends

Use a rolling chart to reduce day-to-day noise. Windows can be `trailing`, `center`, or `forward`, and the frequency can be daily, weekly, or monthly:

```python
viz.rolling_time_series(
    filtered,
    window=30,
    window_align="trailing",
    freq="D",
)
```

## Notebook workflow

Start JupyterLab inside the managed environment:

```sh
uv run jupyter lab
```

Open `plots.ipynb` and select the Python interpreter from `.venv`. Do not commit notebook outputs or personal identifiers such as IP addresses.

The notebook reads `data/albin.csv` by default. Override its local inputs without editing tracked cells:

```sh
export SPOTIFY_DATA_CSV=data/listening.csv
export SPOTIFY_SECONDARY_DATA_CSV=data/other-listening.csv
export SPOTIFY_EXCLUDED_IP=192.0.2.1
uv run jupyter lab
```

The secondary CSV and excluded IP are optional. Environment variables keep machine-specific paths and personal identifiers out of Git history.

## Development commands

```sh
# Run the test suite
uv run pytest

# Check code quality and formatting
uv run ruff check .
uv run ruff format --check .

# Add a runtime dependency
uv add PACKAGE

# Add a development-only dependency
uv add --dev PACKAGE

# Refresh locked dependency versions intentionally
uv lock --upgrade
```

## Notebook output filtering

This repository uses `nbstripout` as a Git clean filter. After `uv sync`, configure the repository-local filter if it is not already present:

```sh
git config --local filter.nbstripout.clean "uv run --locked nbstripout"
git config --local filter.nbstripout.smudge cat
git config --local filter.nbstripout.required true
git config --local diff.ipynb.textconv "uv run --locked nbstripout -t"
```
