"""Command-line interface for the PGP-0 reliability harness scaffold.

Commands:
    python -m pgp validate <jsonl> [--kind episode|stream]
    python -m pgp run-sim --smoke [--out DIR] [--trials-per-cell N] [--run-id ID]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .sim_smoke import DEFAULT_RUN_ID, format_smoke_summary, run_sim_smoke
from .validate import validate_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m pgp",
        description=(
            "PGP-0 reliability harness scaffold (draft v0.1). "
            "Reliability evidence only; nothing here is a benchmark result."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser(
        "validate", help="validate a JSONL file against a PGP-0 schema"
    )
    validate_parser.add_argument("path", type=Path, help="JSONL file to validate")
    validate_parser.add_argument(
        "--kind",
        choices=("episode", "stream"),
        default="episode",
        help="record kind (default: episode)",
    )

    sim_parser = subparsers.add_parser(
        "run-sim", help="run the deterministic pipeline smoke placeholder"
    )
    sim_parser.add_argument(
        "--smoke",
        action="store_true",
        help="run the 10 tasks x 7 conditions pipeline smoke placeholder (not MuJoCo, not benchmark data)",
    )
    sim_parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output directory (default: runs/sim-smoke)",
    )
    sim_parser.add_argument(
        "--trials-per-cell",
        type=int,
        default=1,
        help="placeholder trials per task x condition cell (default: 1)",
    )
    sim_parser.add_argument(
        "--run-id",
        default=DEFAULT_RUN_ID,
        help=f"run id used for seed derivation (default: {DEFAULT_RUN_ID})",
    )
    return parser


def _cmd_validate(path: Path, kind: str) -> int:
    report = validate_jsonl(path, kind=kind)
    if report.ok:
        print(f"OK: {report.records} {report.kind} record(s) valid ({report.path})")
        return 0
    for error in report.errors:
        print(error, file=sys.stderr)
    print(
        f"FAIL: {report.invalid} invalid of {report.records} {report.kind} record(s) ({report.path})",
        file=sys.stderr,
    )
    return 1


def _cmd_run_sim(args: argparse.Namespace) -> int:
    if not args.smoke:
        print(
            "error: only `python -m pgp run-sim --smoke` is implemented in this scaffold; "
            "the MuJoCo backend is not part of the day 1-7 foundations.",
            file=sys.stderr,
        )
        return 2
    try:
        summary = run_sim_smoke(
            output_dir=args.out,
            trials_per_cell=args.trials_per_cell,
            run_id=args.run_id,
        )
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(format_smoke_summary(summary))
    if not summary.validation.ok:
        for error in summary.validation.errors:
            print(f"INVALID: {error}", file=sys.stderr)
        print(
            f"FAIL: {summary.validation.invalid_episode_records} invalid episode record(s), "
            f"{summary.validation.invalid_stream_records} invalid stream record(s)",
            file=sys.stderr,
        )
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "validate":
        return _cmd_validate(args.path, args.kind)
    if args.command == "run-sim":
        return _cmd_run_sim(args)
    parser.print_help()
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
