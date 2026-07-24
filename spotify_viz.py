import altair as alt
import pandas as pd

import methods as m


def _time_label_frame(data, value_col="ms_played", label_col="time"):
    data = data.copy()
    data[label_col] = data[value_col].apply(m.ms_to_time)
    return data


def _top_chart(data, *, groupby, x, color, tooltips, n=50, width=1000, height=700, scheme="plasma"):
    grouped = (
        data.dropna(subset=groupby)
        .groupby(groupby, as_index=False)["ms_played"]
        .sum()
        .sort_values("ms_played", ascending=False)
        .head(n)
    )
    grouped = _time_label_frame(grouped)

    return (
        alt.Chart(grouped)
        .mark_bar()
        .encode(
            x=alt.X(f"{x}:N", sort="-y"),
            y=alt.Y("ms_played:Q", title="ms played"),
            color=alt.Color(f"{color}:N", legend=None).scale(scheme=scheme),
            tooltip=[alt.Tooltip("time:N", title="Time")] + tooltips,
        )
        .properties(width=width, height=height)
    )


def top_songs(data, *, n=50, width=1000, height=700):
    return _top_chart(
        data,
        groupby=[
            "master_metadata_track_name",
            "master_metadata_album_artist_name",
            "master_metadata_album_album_name",
        ],
        x="master_metadata_track_name",
        color="master_metadata_track_name",
        tooltips=[
            alt.Tooltip("master_metadata_track_name:N", title="Song"),
            alt.Tooltip("master_metadata_album_artist_name:N", title="Artist"),
            alt.Tooltip("master_metadata_album_album_name:N", title="Album"),
        ],
        n=n,
        width=width,
        height=height,
        scheme="redpurple",
    )


def top_albums(data, *, n=50, width=1000, height=500):
    return _top_chart(
        data,
        groupby=["master_metadata_album_artist_name", "master_metadata_album_album_name"],
        x="master_metadata_album_album_name",
        color="master_metadata_album_album_name",
        tooltips=[
            alt.Tooltip("master_metadata_album_artist_name:N", title="Artist"),
            alt.Tooltip("master_metadata_album_album_name:N", title="Album"),
        ],
        n=n,
        width=width,
        height=height,
        scheme="darkgreen",
    )


def top_artists(data, *, n=50, width=1000, height=700):
    return _top_chart(
        data,
        groupby=["master_metadata_album_artist_name"],
        x="master_metadata_album_artist_name",
        color="master_metadata_album_artist_name",
        tooltips=[alt.Tooltip("master_metadata_album_artist_name:N", title="Artist")],
        n=n,
        width=width,
        height=height,
        scheme="plasma",
    )


def listening_heatmap(
    data,
    *,
    freq="H",
    y="yearmonthdate(ts):O",
    width=700,
    height=700,
    scheme="inferno",
    cap_ms=60 * 60 * 1000,
    over_cap_compression=0.08,
    mark_outliers=True,
    timezone="UTC",
):
    grouped = m.groupify(data, freq=freq, timezone=timezone)
    grouped = _time_label_frame(grouped)
    grouped["over_cap"] = grouped["ms_played"] > cap_ms
    grouped["visual_ms_played"] = grouped["ms_played"].where(
        grouped["ms_played"] <= cap_ms,
        cap_ms + ((grouped["ms_played"] - cap_ms) * over_cap_compression),
    )

    max_ms = grouped["ms_played"].max()
    max_ms = 0 if max_ms != max_ms else max_ms
    max_visual_ms = grouped["visual_ms_played"].max()
    max_visual_ms = cap_ms if max_visual_ms != max_visual_ms else max(max_visual_ms, cap_ms)
    legend_values, legend_expr = _compressed_legend(cap_ms, over_cap_compression, max_ms)

    base = alt.Chart(grouped).encode(
        x=alt.X("hoursminutes(ts):O").title(f"hour of day ({timezone})"),
        y=alt.Y(y).title("date"),
    )

    heatmap = base.mark_rect().encode(
        color=alt.Color("visual_ms_played:Q").scale(
            domain=[0, max_visual_ms],
            scheme=scheme,
        ).legend(
            title=f"Listening time (compressed above {m.ms_to_time(cap_ms)})",
            values=legend_values,
            labelExpr=legend_expr,
        ),
        tooltip=[
            alt.Tooltip("yearmonthdate(ts):O", title="Date"),
            alt.Tooltip("hoursminutes(ts):O", title="Hour"),
            alt.Tooltip("time:N", title="Listening time"),
        ],
    )

    if not mark_outliers:
        return heatmap.properties(width=width, height=height)

    outliers = (
        base.transform_filter(f"datum.ms_played > {cap_ms}")
        .mark_rect(fillOpacity=0, stroke="white", strokeWidth=0.3)
        .encode(
            tooltip=[
                alt.Tooltip("yearmonthdate(ts):O", title="Date"),
                alt.Tooltip("hoursminutes(ts):O", title="Hour"),
                alt.Tooltip("time:N", title="Listening time"),
            ],
        )
    )

    return (heatmap + outliers).properties(width=width, height=height)


def time_series(data, *, freq="W", grouped=False, point=True, width=1000, height=500):
    if not grouped:
        data = m.groupify(data, freq=freq)
    data = _time_label_frame(data)

    return (
        alt.Chart(data)
        .mark_line(point=point)
        .encode(
            x=alt.X("yearmonthdate(ts):T").title("date"),
            y=alt.Y("ms_played:Q").title("ms_played"),
            tooltip=[
                alt.Tooltip("yearmonthdate(ts):T", title="Start Date"),
                alt.Tooltip("time:N", title="Time"),
            ],
        )
        .properties(width=width, height=height)
    )


def rolling_time_series(
    data,
    *,
    window=30,
    window_align="center",
    start_date=None,
    end_date=None,
    available_start_date=None,
    available_end_date=None,
    freq="D",
    grouped=False,
    show_raw=True,
    width=1000,
    height=500,
):
    window = _normalize_window(window)
    freq = _normalize_frequency(freq)
    data = _rolling_frame(
        data,
        window=window,
        window_align=window_align,
        start_date=start_date,
        end_date=end_date,
        available_start_date=available_start_date,
        available_end_date=available_end_date,
        freq=freq,
        grouped=grouped,
    )
    frequency_unit = _frequency_unit(freq)
    window_label = f"{window}-{frequency_unit} {window_align} total"
    period_label = f"{frequency_unit.capitalize()} listening"

    area = (
        alt.Chart(data)
        .mark_area(interpolate="monotone", opacity=0.3)
        .encode(
            x=alt.X("ts:T").title("date"),
            y=alt.Y("rolling_ms_played:Q", title=window_label),
            tooltip=[
                alt.Tooltip("ts:T", title="Date"),
                alt.Tooltip("rolling_time:N", title=window_label),
                alt.Tooltip("time:N", title=period_label),
            ],
        )
        .properties(width=width, height=height)
    )

    line = (
        alt.Chart(data)
        .mark_line(interpolate="monotone", strokeWidth=2.5)
        .encode(
            x=alt.X("ts:T").title("date"),
            y=alt.Y("rolling_ms_played:Q", title=window_label),
            tooltip=[
                alt.Tooltip("ts:T", title="Date"),
                alt.Tooltip("rolling_time:N", title=window_label),
                alt.Tooltip("time:N", title=period_label),
            ],
        )
        .properties(width=width, height=height)
    )

    if not show_raw:
        return area + line

    raw = (
        alt.Chart(data[data["ms_played"] > 0])
        .mark_bar(opacity=0.18)
        .encode(
            x=alt.X("ts:T").title("date"),
            y=alt.Y("ms_played:Q", title=period_label.lower()),
            tooltip=[
                alt.Tooltip("ts:T", title="Date"),
                alt.Tooltip("time:N", title=period_label),
            ],
            color=alt.value("gray"),
        )
        .properties(width=width, height=height)
    )

    return raw + area + line


def _rolling_frame(
    data,
    *,
    window,
    window_align="center",
    start_date=None,
    end_date=None,
    available_start_date=None,
    available_end_date=None,
    freq="D",
    grouped=False,
):
    window = _normalize_window(window)
    if window < 1:
        raise ValueError("window must be at least 1")
    if window_align not in {"trailing", "center", "forward"}:
        raise ValueError("window_align must be one of: trailing, center, forward")
    freq = _normalize_frequency(freq)

    if grouped:
        grouped_data = data.copy()
        grouped_data["ts"] = pd.to_datetime(
            grouped_data["ts"], format="mixed", utc=True, errors="coerce"
        )
    else:
        grouped_data = m.groupify(data, freq=freq)

    grouped_data = (
        grouped_data.dropna(subset=["ts"])
        .groupby("ts", as_index=False, sort=True)["ms_played"]
        .sum()
    )
    if grouped_data.empty:
        return grouped_data.assign(
            rolling_ms_played=[],
            time=[],
            rolling_time=[],
        )

    offset = pd.tseries.frequencies.to_offset(freq)
    left_pad, right_pad = _window_padding(window, window_align)

    requested_start = _date_boundary(start_date, freq=freq)
    requested_end = _date_boundary(end_date, freq=freq)
    if requested_start is None:
        requested_start = grouped_data["ts"].min()
    if requested_end is None:
        requested_end = grouped_data["ts"].max()

    context_start = requested_start - (offset * left_pad)
    context_end = requested_end + (offset * right_pad)
    available_start = _date_boundary(available_start_date, freq=freq)
    available_end = _date_boundary(available_end_date, freq=freq)
    if available_start is None:
        available_start = grouped_data["ts"].min()
    if available_end is None:
        available_end = grouped_data["ts"].max()
    range_start = max(context_start, available_start)
    range_end = min(context_end, available_end)

    if range_start > range_end:
        return grouped_data.iloc[0:0].assign(
            rolling_ms_played=[],
            time=[],
            rolling_time=[],
        )

    full_range = pd.date_range(
        range_start,
        range_end,
        freq=freq,
        tz="UTC",
    )

    grouped_data = (
        grouped_data.set_index("ts")
        .reindex(full_range, fill_value=0)
        .rename_axis("ts")
        .reset_index()
    )
    grouped_data["rolling_ms_played"] = _rolling_sum(
        grouped_data["ms_played"],
        window=window,
        window_align=window_align,
    )
    grouped_data = grouped_data.loc[
        grouped_data["ts"].between(requested_start, requested_end)
        & grouped_data["rolling_ms_played"].notna()
    ].copy()
    grouped_data["time"] = grouped_data["ms_played"].apply(m.ms_to_time)
    grouped_data["rolling_time"] = grouped_data["rolling_ms_played"].apply(m.ms_to_time)
    return grouped_data


def _date_boundary(value, *, freq):
    if value is None:
        return None
    timestamp = pd.to_datetime(value, utc=True, errors="raise")
    probe = pd.DataFrame({"ts": [timestamp], "ms_played": [0]})
    return m.groupify(probe, freq=_normalize_frequency(freq))["ts"].iat[0]


def _normalize_frequency(freq):
    return m.FREQUENCY_ALIASES.get(freq, freq)


def _frequency_unit(freq):
    name = pd.tseries.frequencies.to_offset(_normalize_frequency(freq)).name
    if name.startswith("W"):
        return "week"
    if name in {"ME", "MS"}:
        return "month"
    if name.startswith("QE") or name.startswith("QS"):
        return "quarter"
    if name.startswith("YE") or name.startswith("YS"):
        return "year"
    if name == "h":
        return "hour"
    if name == "D":
        return "day"
    return "period"


def _normalize_window(window):
    if isinstance(window, tuple):
        return max(abs(value) for value in window) + 1
    return int(window)


def _window_padding(window, window_align):
    if window_align == "trailing":
        return window - 1, 0
    if window_align == "forward":
        return 0, window - 1
    return (window - 1) // 2, window // 2


def _rolling_sum(series, *, window, window_align):
    if window_align == "trailing":
        return series.rolling(window=window, min_periods=window).sum()
    if window_align == "forward":
        return series[::-1].rolling(window=window, min_periods=window).sum()[::-1]
    return series.rolling(window=window, center=True, min_periods=window).sum()


def _duration_expr(field):
    return (
        f'(floor((datum.{field} / 3600000)) < 10 ? "0" : "") + '
        f'floor((datum.{field} / 3600000)) + ":" + '
        f'(floor((datum.{field} / 60000) % 60) < 10 ? "0" : "") + '
        f'floor((datum.{field} / 60000) % 60) + ":" + '
        f'(floor((datum.{field} / 1000) % 60) < 10 ? "0" : "") + '
        f'floor((datum.{field} / 1000) % 60)'
    )


def _compressed_legend(cap_ms, compression, max_ms):
    normal_ticks = [0, 15 * 60 * 1000, 30 * 60 * 1000, 45 * 60 * 1000, cap_ms]
    values = [tick for tick in normal_ticks if tick <= cap_ms]
    labels = {tick: m.ms_to_time(tick) for tick in values}

    if max_ms > cap_ms:
        visual_max = cap_ms + ((max_ms - cap_ms) * compression)
        values.append(visual_max)
        labels[visual_max] = m.ms_to_time(max_ms)

    label_expr = " : ".join(
        [f"datum.value === {value} ? '{label}'" for value, label in labels.items()] + ["datum.label"]
    )
    return values, label_expr
