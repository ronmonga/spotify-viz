import argparse
from pathlib import Path

import pandas as pd

import methods as m


FILTER_ARGUMENTS = {
    "album": "albums",
    "artist": "artists",
    "song": "songs",
    "ip": "ips",
    "uri": "uris",
}


def build_parser():
    parser = argparse.ArgumentParser(description="Summarize Spotify listening-history CSV data.")
    parser.add_argument("input_csv", type=Path, help="Listening-history CSV to analyze")
    parser.add_argument("--start-date", default="1990-01-01")
    parser.add_argument("--end-date", default="3000-12-31")
    parser.add_argument(
        "--group-by",
        choices=tuple(m.SQUASH_COLUMNS),
        default="song",
        help="Metadata field used for the ranking",
    )
    parser.add_argument("--unit", choices=("ms_played", "count"), default="ms_played")
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument(
        "--tracks-only",
        action="store_true",
        help="Exclude listening rows without a Spotify track URI",
    )

    for argument in FILTER_ARGUMENTS:
        parser.add_argument(
            f"--{argument}",
            action="append",
            default=[],
            help=(
                f"Filter by {argument}; repeat for alternatives and use "
                f"--{argument}=-VALUE to exclude"
            ),
        )

    return parser


def summarize(args):
    if not args.input_csv.is_file():
        raise FileNotFoundError(f"Input CSV does not exist: {args.input_csv}")
    if args.limit < 1:
        raise ValueError("--limit must be at least 1")

    data = pd.read_csv(args.input_csv, low_memory=False)
    filters = {
        filter_name: getattr(args, argument)
        for argument, filter_name in FILTER_ARGUMENTS.items()
        if getattr(args, argument)
    }
    filtered = m.filter(
        data,
        filters=filters,
        start_date=args.start_date,
        end_date=args.end_date,
        tracks_only=args.tracks_only,
    )
    summary = m.squash(filtered, args.group_by, unit=args.unit)
    m.print_sq(summary, num=args.limit)


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        summarize(args)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
