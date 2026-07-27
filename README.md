# Spotify Listening History Analysis

Disclaimer: This readme is unfortunately currently AI-generated, I will hopefully go in and rewrite it soon.

This project contains visualization tools for exploring a Spotify Extended Streaming History
export. Spotify lets you request this data from the privacy page of your account, and I thought it
would be a lot of fun to peruse a lifetime of listening habits.

This was one of the first projects I built to teach myself the basics of data visualization and
simple analysis. Much later, I revisited it with AI-assisted development tools to refactor and
clean it up, make the analysis more reliable, and make the project a little easier to grab and use
from GitHub.

The project can combine Spotify's JSON export files, filter the resulting history, print ranked
summaries, and build interactive [Altair](https://altair-viz.github.io/) charts of top songs,
albums, artists, and listening patterns over time.

## Getting your listening history

Request **Extended Streaming History** from Spotify's account privacy page. Unlike the shorter
recent-history export, this package describes streams from the lifetime of the account and includes
timestamps, listening duration, track metadata, and other contextual fields. Spotify documents the
export in [Understanding your data](https://support.spotify.com/article/understanding-your-data/).

After downloading and unzipping the export, combine its JSON files into one sorted CSV:

```sh
python datagetter.py path/to/spotify-export --output data/listening.csv
```

The `data/` directory is ignored by Git. Keep the raw export private: Spotify history can contain
IP addresses, device information, and other personal data.

## Visualizing the data

Load the CSV with pandas, then use `methods.filter()` to select the part of the history you want to
explore:

```python
import pandas as pd

import methods as m
import spotify_viz as viz

data = pd.read_csv("data/listening.csv")

listening = m.filter(
    data,
    start_date="2024-01-01",
    end_date="2024-12-31",
    filters={"artists": ["Hozier", "Lorde"]},
    tracks_only=True,
)
```

Multiple values for one field are treated as alternatives, so this example includes either artist.
Filters are case-, accent-, and punctuation-insensitive. Prefix a value with `-` to exclude it, such
as `filters={"artists": ["-Hozier"]}`. Available filter fields are `songs`, `albums`, `artists`,
`ips`, and `uris`.

Each visualization function accepts a pandas DataFrame and returns an Altair chart:

| Function | What it shows | Example |
| --- | --- | --- |
| `top_songs()` | The tracks with the most total listening time | `viz.top_songs(listening, n=25)` |
| `top_albums()` | The albums with the most total listening time | `viz.top_albums(listening, n=20)` |
| `top_artists()` | The artists with the most total listening time | `viz.top_artists(listening, n=20)` |
| `listening_heatmap()` | Listening time by date and hour of day | `viz.listening_heatmap(listening, timezone="America/Los_Angeles")` |
| `time_series()` | Listening time grouped into regular periods | `viz.time_series(listening, freq="W")` |
| `rolling_time_series()` | A smoothed moving total that makes longer trends easier to see | `viz.rolling_time_series(listening, window=30, freq="D")` |

Jupyter displays these chart objects automatically. They can also be saved as standalone interactive
HTML files:

```python
chart = viz.rolling_time_series(
    listening,
    window=30,
    window_align="trailing",
    freq="D",
)
chart.save("listening-trend.html")
```

For `time_series()` and `rolling_time_series()`, `freq` can be daily (`"D"`), weekly (`"W"`), or
monthly (`"M"`). A rolling window can be aligned as `"trailing"`, `"center"`, or `"forward"`.

## Command-line summaries

`main.py` provides a quick text summary without opening a notebook. It can rank songs, albums,
artists, IP addresses, or Spotify URIs by total listening time:

```sh
python main.py data/listening.csv --group-by song --limit 25
```

It can also rank by the number of listening records, restrict the dates, and apply the same metadata
filters used by the Python API:

```sh
python main.py data/listening.csv \
  --start-date 2024-01-01 \
  --end-date 2024-12-31 \
  --group-by artist \
  --unit count \
  --artist Hozier \
  --artist Lorde \
  --tracks-only
```

Repeat `--song`, `--album`, `--artist`, `--ip`, or `--uri` to include alternatives. To exclude a
match, prefix it with a minus sign and use the `--option=-VALUE` form, for example
`--artist=-Hozier`.

## The notebook

[`plots.ipynb`](plots.ipynb) is my playground for this project. It contains experiments and examples
rather than a polished walkthrough, but it gives a rough idea of how the filtering and visualization
functions can be combined in a real analysis. Set the primary input without editing the notebook:

```sh
SPOTIFY_DATA_CSV=data/listening.csv jupyter lab
```

## Running the project

The code targets Python 3.12. Its small runtime stack is pandas, NumPy, and Altair; JupyterLab is only
needed for the notebook. Use whichever Python environment manager you prefer and install the
dependencies listed in `pyproject.toml`. If you already use uv, the complete setup is simply:

```sh
uv sync
uv run jupyter lab
```

The main files are:

- `datagetter.py` — combines and validates Spotify's JSON files.
- `methods.py` — filtering, ranking, grouping, and time-formatting helpers.
- `spotify_viz.py` — the reusable Altair visualization functions.
- `main.py` — the command-line ranked-summary interface.
- `plots.ipynb` — exploratory analysis and chart experiments.
