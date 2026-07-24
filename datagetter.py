import argparse
from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = {"ts", "ms_played"}


def read_export_directory(input_dir):
    """Read and combine the JSON files in a Spotify export directory."""
    input_dir = Path(input_dir)
    if not input_dir.is_dir():
        raise FileNotFoundError(f"Export directory does not exist: {input_dir}")

    json_files = sorted(
        (path for path in input_dir.iterdir() if path.is_file() and path.suffix.lower() == ".json"),
        key=lambda path: path.name,
    )
    if not json_files:
        raise FileNotFoundError(f"No JSON export files found in: {input_dir}")

    frames = []
    for path in json_files:
        frame = pd.read_json(path)
        missing = REQUIRED_COLUMNS.difference(frame.columns)
        if missing:
            columns = ", ".join(sorted(missing))
            raise ValueError(f"{path.name} is missing required columns: {columns}")
        frames.append(frame)

    combined = pd.concat(frames, ignore_index=True)
    timestamps = pd.to_datetime(combined["ts"], format="mixed", utc=True, errors="coerce")
    if timestamps.isna().any():
        raise ValueError("One or more export rows contain an invalid timestamp")

    return (
        combined.assign(_sort_timestamp=timestamps)
        .sort_values("_sort_timestamp", kind="stable")
        .drop(columns="_sort_timestamp")
        .reset_index(drop=True)
    )


def convert_exports(input_dir, output_path=None):
    """Combine an export directory and write an index-free CSV."""
    input_dir = Path(input_dir)
    output_path = Path(output_path) if output_path else input_dir.with_suffix(".csv")
    data = read_export_directory(input_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(output_path, index=False)
    return output_path, len(data)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Combine Spotify extended-history JSON files into one sorted CSV."
    )
    parser.add_argument("input_dir", type=Path, help="Directory containing Spotify JSON exports")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output CSV path (default: INPUT_DIR.csv)",
    )
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        output_path, row_count = convert_exports(args.input_dir, args.output)
    except (FileNotFoundError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc

    print(f"Wrote {row_count:,} rows to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
