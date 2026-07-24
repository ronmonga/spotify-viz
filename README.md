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

## Common commands

```sh
# Run the test suite
uv run pytest

# Add a runtime dependency
uv add PACKAGE

# Add a development-only dependency
uv add --dev PACKAGE

# Refresh locked dependency versions intentionally
uv lock --upgrade
```

The current `main.py` and `datagetter.py` scripts still use hardcoded data paths. Refactoring them into path-driven command-line tools is the next cleanup step.

## Notebook output filtering

This repository uses `nbstripout` as a Git clean filter. After `uv sync`, configure the repository-local filter if it is not already present:

```sh
git config --local filter.nbstripout.clean "uv run --locked nbstripout"
git config --local filter.nbstripout.smudge cat
git config --local filter.nbstripout.required true
git config --local diff.ipynb.textconv "uv run --locked nbstripout -t"
```
