import math
import re
import unicodedata

import pandas as pd

SQUASH_COLUMNS = {
    "song": ("master_metadata_track_name",),
    "album": ("master_metadata_album_album_name",),
    "artist": ("master_metadata_album_artist_name",),
    "ip": ("ip_addr", "ip_addr_decrypted"),
    "uri": ("spotify_track_uri",),
}

SQUASH_CONTEXT_COLUMNS = {
    "song": ("master_metadata_album_artist_name",),
    "album": ("master_metadata_album_artist_name",),
}

FILTER_COLUMNS = {
    "songs": ("master_metadata_track_name",),
    "albums": ("master_metadata_album_album_name",),
    "artists": ("master_metadata_album_artist_name",),
    "ips": ("ip_addr", "ip_addr_decrypted"),
    "uris": ("spotify_track_uri",),
}

FREQUENCY_ALIASES = {
    "H": "h",
    "M": "ME",
}


def ms_to_time(duration):
    if pd.isna(duration):
        duration = 0

    duration = int(duration)
    seconds = math.floor((duration / 1000) % 60)
    minutes = math.floor((duration / (1000 * 60)) % 60)
    hours = math.floor(duration / (1000 * 60 * 60))

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def _minimize(value):
    normalized = unicodedata.normalize("NFKD", str(value))
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9\s]+", "", ascii_text.lower())


def _first_existing_column(data, column_names):
    for column_name in column_names:
        if column_name in data.columns:
            return column_name
    raise KeyError(f"None of these columns are present: {', '.join(column_names)}")


def _optional_existing_column(data, column_names):
    return next((column for column in column_names if column in data.columns), None)


def _normalize_filter_values(values):
    if values is None:
        return []
    if isinstance(values, str):
        values = [values]
    return [str(value).strip() for value in values if value is not None and str(value).strip()]


def _partition_filter_values(values):
    included = [value for value in values if not value.startswith("-")]
    excluded = [value for value in values if value.startswith("-")]
    return included, excluded


def _matches_filter_values(cell_value, included, excluded):
    positive_match = not included or any(fancy_compare(value, cell_value) for value in included)
    exclusions_pass = all(fancy_compare(value, cell_value) for value in excluded)
    return positive_match and exclusions_pass


def _parse_date(value, *, is_end=False):
    try:
        parsed = pd.to_datetime(value, utc=True, errors="raise")
    except pd.errors.OutOfBoundsDatetime:
        if is_end:
            return pd.Timestamp.max.tz_localize("UTC"), True
        return pd.Timestamp.min.tz_localize("UTC"), True

    date_only = isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)
    if is_end and date_only:
        return parsed + pd.Timedelta(1, unit="D"), False
    return parsed, True


def fancy_compare(query, control, minimizer=_minimize):
    query = str(query)
    exclude = query.startswith("-")
    query = query[1:] if exclude else query
    exact = "*" in query
    query_min = minimizer(query)

    if pd.isna(control):
        return exclude and bool(query_min)

    control_min = minimizer(control)

    if not query_min:
        return False

    valid = query_min == control_min if exact else query_min in control_min
    return not valid if exclude else valid


def squash(data, squasher, *, unit="ms_played"):
    if squasher not in SQUASH_COLUMNS:
        raise KeyError(f"Unknown squasher {squasher!r}. Use one of: {', '.join(SQUASH_COLUMNS)}")
    if unit not in {"ms_played", "count"}:
        raise ValueError("unit must be one of: ms_played, count")

    squasher_name = squasher
    squasher = _first_existing_column(data, SQUASH_COLUMNS[squasher_name])
    context = _optional_existing_column(data, SQUASH_CONTEXT_COLUMNS.get(squasher_name, ()))
    selected_columns = [squasher, "ms_played"] + ([context] if context else [])
    data = data[selected_columns].dropna(subset=[squasher]).copy()
    if context:
        context_present = data[context].notna() & data[context].astype(str).str.strip().ne("")
        data["_display_name"] = data[squasher].astype(str)
        data.loc[context_present, "_display_name"] += " — " + data.loc[
            context_present, context
        ].astype(str)
        squasher = "_display_name"
    if unit == "count":
        data = data.rename(columns={"ms_played": "count"})
        data["count"] = 1
    result = data.groupby(squasher)[unit].sum().to_frame().sort_values(by=unit, ascending=False)
    result.index.name = SQUASH_COLUMNS[squasher_name][0]
    return result


def filter(
    data,
    *,
    filters=None,
    start_date="1990-01-01",
    end_date="3000-12-31",
    tracks_only=False,
):
    """Filter listening history by date and metadata fields.

    Positive values within one field are ORed together. Values prefixed with
    ``-`` exclude matches and always act as vetoes. Rows without a track URI
    are retained unless ``tracks_only`` is enabled explicitly.
    """
    filtered = data.copy()
    if tracks_only and "spotify_track_uri" in filtered.columns:
        filtered = filtered.dropna(subset=["spotify_track_uri"])

    timestamps = pd.to_datetime(filtered["ts"], format="mixed", utc=True, errors="coerce")
    start_ts, _ = _parse_date(start_date)
    end_ts, end_is_inclusive = _parse_date(end_date, is_end=True)

    date_mask = timestamps.ge(start_ts)
    date_mask &= timestamps.le(end_ts) if end_is_inclusive else timestamps.lt(end_ts)
    filtered = filtered.loc[date_mask].copy()

    for key, values in (filters or {}).items():
        if key not in FILTER_COLUMNS:
            raise KeyError(f"Unknown filter {key!r}. Use one of: {', '.join(FILTER_COLUMNS)}")

        values = _normalize_filter_values(values)
        if not values:
            continue

        column = _first_existing_column(filtered, FILTER_COLUMNS[key])
        included, excluded = _partition_filter_values(values)
        match_mask = filtered[column].apply(
            _matches_filter_values,
            args=(included, excluded),
        )
        filtered = filtered.loc[match_mask].copy()

    return filtered


def print_sq(data, *, num=15, total=True):
    if data.empty:
        print("No matching results.")
        return

    unit, func = (
        ("ms_played", ms_to_time) if "ms_played" in data.columns else ("count", lambda value: value)
    )
    if total:
        print("\nTotal: ", func(int(data.sum().iloc[0])))
    data = data.head(num).copy()
    data[unit] = data[unit].apply(lambda x: func(x))
    data = data.reset_index()

    max_index = len(str(num + 1))
    max_track = min(data.iloc[:, 0].astype(str).map(len).max(), 40)
    max_time = data[unit].map(str).map(len).max()

    fmt = f"{{:{max_index}}} {{:>{max_track}}} {{:>{max_time + 2}}}"

    print(fmt.format("", "Name", unit))

    for i, row in data.iterrows():
        print(fmt.format(i + 1, str(row.iloc[0])[:max_track], row[unit]))


def groupify(input, *, freq="W", timezone="UTC"):
    data = input.copy()
    data["ts"] = pd.to_datetime(data["ts"], format="mixed", utc=True, errors="coerce")
    data = data.dropna(subset=["ts"])
    data["ts"] = data["ts"].dt.tz_convert(timezone)
    freq = FREQUENCY_ALIASES.get(freq, freq)
    return (
        data.groupby(pd.Grouper(key="ts", freq=freq))["ms_played"]
        .sum()
        .rename_axis("ts")
        .reset_index()
    )
