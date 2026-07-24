import pandas as pd

import main


def test_main_summarizes_a_path_supplied_on_the_command_line(tmp_path, capsys):
    input_path = tmp_path / "listening.csv"
    pd.DataFrame(
        {
            "ts": ["2025-01-01T00:00:00Z", "2025-01-02T00:00:00Z"],
            "master_metadata_track_name": ["First", "Second"],
            "master_metadata_album_album_name": ["Album", "Album"],
            "master_metadata_album_artist_name": ["Artist", "Other"],
            "spotify_track_uri": ["uri:1", "uri:2"],
            "ms_played": [60_000, 120_000],
        }
    ).to_csv(input_path, index=False)

    exit_code = main.main(
        [
            str(input_path),
            "--artist",
            "Artist",
            "--group-by",
            "artist",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Artist" in output
    assert "00:01:00" in output


def test_main_rejects_missing_input(tmp_path):
    missing_path = tmp_path / "missing.csv"

    try:
        main.main([str(missing_path)])
    except SystemExit as exc:
        assert "Input CSV does not exist" in str(exc)
    else:
        raise AssertionError("Expected main() to reject a missing input file")
