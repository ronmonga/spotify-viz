import json

import pandas as pd
import pytest

import datagetter


def _write_json(path, rows):
    path.write_text(json.dumps(rows))


def test_convert_exports_reads_only_json_sorts_rows_and_omits_index(tmp_path):
    export_dir = tmp_path / "export"
    export_dir.mkdir()
    _write_json(
        export_dir / "second.json",
        [{"ts": "2025-01-02T00:00:00Z", "ms_played": 2_000, "track": "Two"}],
    )
    _write_json(
        export_dir / "first.json",
        [{"ts": "2025-01-01T00:00:00Z", "ms_played": 1_000, "track": "One"}],
    )
    (export_dir / "README.pdf").write_text("not JSON")
    output_path = tmp_path / "combined.csv"

    written_path, row_count = datagetter.convert_exports(export_dir, output_path)
    result = pd.read_csv(written_path)

    assert row_count == 2
    assert result["track"].tolist() == ["One", "Two"]
    assert not any(column.startswith("Unnamed:") for column in result.columns)


def test_read_export_directory_rejects_empty_directory(tmp_path):
    with pytest.raises(FileNotFoundError, match="No JSON export files"):
        datagetter.read_export_directory(tmp_path)


def test_read_export_directory_reports_missing_required_columns(tmp_path):
    _write_json(tmp_path / "history.json", [{"ts": "2025-01-01T00:00:00Z"}])

    with pytest.raises(ValueError, match="ms_played"):
        datagetter.read_export_directory(tmp_path)
