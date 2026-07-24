import pandas as pd
import pytest

import spotify_viz as viz


@pytest.fixture
def listening_data():
    return pd.DataFrame(
        {
            "ts": pd.date_range("2025-01-01", periods=100, freq="D", tz="UTC"),
            "ms_played": [60_000] * 100,
            "master_metadata_track_name": ["Track"] * 100,
            "master_metadata_album_album_name": ["Album"] * 100,
            "master_metadata_album_artist_name": ["Artist"] * 100,
        }
    )


@pytest.mark.parametrize("freq", ["D", "W", "M"])
def test_rolling_frame_supports_daily_and_calendar_frequencies(listening_data, freq):
    result = viz._rolling_frame(listening_data, window=2, freq=freq)

    assert not result.empty
    assert result["rolling_ms_played"].notna().all()


def test_grouped_rolling_frame_consolidates_duplicate_timestamps():
    grouped = pd.DataFrame(
        {
            "ts": ["2025-01-01", "2025-01-01", "2025-01-02"],
            "ms_played": [1_000, 2_000, 4_000],
        }
    )

    result = viz._rolling_frame(grouped, window=1, grouped=True)

    assert result["ms_played"].tolist() == [3_000, 4_000]
    assert result["rolling_ms_played"].tolist() == [3_000, 4_000]


def test_weekly_chart_uses_week_window_labels(listening_data):
    chart = viz.rolling_time_series(listening_data, window=2, freq="W")
    spec = chart.to_dict()

    y_titles = {
        layer["encoding"]["y"]["title"]
        for layer in spec["layer"]
        if "y" in layer.get("encoding", {})
    }
    assert "2-week center total" in y_titles
    assert "week listening" in y_titles


def test_invalid_window_alignment_is_rejected(listening_data):
    with pytest.raises(ValueError, match="window_align"):
        viz._rolling_frame(
            listening_data,
            window=2,
            window_align="sideways",
        )


def test_public_chart_helpers_generate_valid_altair_specs(listening_data):
    charts = [
        viz.top_songs(listening_data),
        viz.top_albums(listening_data),
        viz.top_artists(listening_data),
        viz.listening_heatmap(listening_data),
        viz.time_series(listening_data),
    ]

    for chart in charts:
        assert "$schema" in chart.to_dict()


def test_heatmap_labels_the_selected_timezone(listening_data):
    spec = viz.listening_heatmap(
        listening_data,
        timezone="America/Los_Angeles",
    ).to_dict()

    assert spec["layer"][0]["encoding"]["x"]["title"] == (
        "hour of day (America/Los_Angeles)"
    )
