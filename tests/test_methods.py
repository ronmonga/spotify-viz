import pandas as pd
import pytest

import methods as m


@pytest.fixture
def listening_data():
    return pd.DataFrame(
        {
            "ts": [
                "2025-01-01T00:00:00Z",
                "2025-01-02T12:00:00Z",
                "2025-01-02T23:59:59Z",
                "2025-01-03T00:00:00Z",
            ],
            "master_metadata_track_name": ["One", "Two", "Three", "Four"],
            "master_metadata_album_album_name": ["A", "B", "C", "D"],
            "master_metadata_album_artist_name": ["Alpha", "Beta", "Gamma", None],
            "spotify_track_uri": ["uri:1", "uri:2", "uri:3", "uri:4"],
            "ms_played": [1_000, 2_000, 3_000, 4_000],
        }
    )


def test_multiple_exclusions_all_act_as_vetoes(listening_data):
    result = m.filter(listening_data, filters={"artists": ["-Alpha", "-Beta"]})

    assert result["master_metadata_track_name"].tolist() == ["Three", "Four"]


def test_positive_filters_are_orred_before_exclusions(listening_data):
    result = m.filter(
        listening_data,
        filters={"artists": ["Alpha", "Gamma", "-Gamma"]},
    )

    assert result["master_metadata_track_name"].tolist() == ["One"]


def test_exact_filter_marker_requires_the_whole_normalized_value():
    assert m.fancy_compare("*Beyonce", "Beyoncé")
    assert not m.fancy_compare("*Beyonce", "Beyoncé Live")


def test_date_only_end_boundary_includes_the_entire_day(listening_data):
    result = m.filter(
        listening_data,
        start_date="2025-01-02",
        end_date="2025-01-02",
    )

    assert result["master_metadata_track_name"].tolist() == ["Two", "Three"]


def test_filter_does_not_mutate_the_input(listening_data):
    original = listening_data.copy(deep=True)

    m.filter(listening_data, filters={"artists": ["Alpha"]})

    pd.testing.assert_frame_equal(listening_data, original)


def test_non_track_rows_are_retained_unless_tracks_only_is_requested(listening_data):
    data = listening_data.copy()
    data.loc[0, "spotify_track_uri"] = None

    all_listening = m.filter(data)
    tracks = m.filter(data, tracks_only=True)

    assert all_listening["master_metadata_track_name"].tolist() == [
        "One",
        "Two",
        "Three",
        "Four",
    ]
    assert tracks["master_metadata_track_name"].tolist() == ["Two", "Three", "Four"]


def test_squash_supports_duration_and_play_count(listening_data):
    durations = m.squash(listening_data, "artist")
    counts = m.squash(listening_data, "artist", unit="count")

    assert durations.loc["Gamma", "ms_played"] == 3_000
    assert counts.loc["Alpha", "count"] == 1


def test_squash_rejects_unknown_units(listening_data):
    with pytest.raises(ValueError, match="unit must be"):
        m.squash(listening_data, "artist", unit="minutes")


@pytest.mark.parametrize("squasher", ["song", "album"])
def test_squash_disambiguates_matching_names_by_artist(listening_data, squasher):
    data = listening_data.iloc[:2].copy()
    if squasher == "song":
        data["master_metadata_track_name"] = "Shared Name"
    else:
        data["master_metadata_album_album_name"] = "Shared Name"

    result = m.squash(data, squasher)

    assert result.index.tolist() == ["Shared Name — Beta", "Shared Name — Alpha"]


def test_groupify_does_not_mutate_input_and_drops_invalid_timestamps(listening_data):
    data = listening_data.copy()
    data.loc[0, "ts"] = "not-a-date"
    original = data.copy(deep=True)

    grouped = m.groupify(data, freq="D")

    assert grouped.columns.tolist() == ["ts", "ms_played"]
    assert grouped["ms_played"].sum() == 9_000
    pd.testing.assert_frame_equal(data, original)


def test_groupify_converts_to_requested_timezone_before_grouping():
    data = pd.DataFrame({"ts": ["2025-01-01T01:00:00Z"], "ms_played": [1_000]})

    grouped = m.groupify(data, freq="D", timezone="America/Los_Angeles")

    assert grouped.loc[0, "ts"].isoformat() == "2024-12-31T00:00:00-08:00"
