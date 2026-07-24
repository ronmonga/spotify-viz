# Spotify listening analysis

This project analyzes personal Spotify extended streaming-history exports with pandas and Altair. Project dependencies and the Python environment are managed with [uv](https://docs.astral.sh/uv/).

Raw Spotify exports and generated data files belong under `data/`, which is intentionally ignored by Git.

## Setup

Install uv, then create the project environment and install the locked runtime and development dependencies:

```sh
uv sync
```

UV reads `.python-version`, installs a UV-managed Python runtime when needed, creates an isolated `.venv`, and installs the exact versions recorded in `uv.lock`. This project is configured not to fall back to Conda or another system Python.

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

## Common commands

```sh
# Run the test suite
uv run pytest

# Combine a directory of Spotify JSON exports into a sorted CSV
uv run python datagetter.py data/EXPORT_DIRECTORY --output data/listening.csv

# Print the top 25 artists from a CSV for a date range
uv run python main.py data/listening.csv \
  --start-date 2025-01-01 \
  --end-date 2025-12-31 \
  --group-by artist \
  --limit 25

# Filter the summary; repeat a flag for alternatives
uv run python main.py data/listening.csv --artist Hozier --artist Lorde

# Exclude a value by prefixing it with a minus sign
uv run python main.py data/listening.csv --artist=-Hozier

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
