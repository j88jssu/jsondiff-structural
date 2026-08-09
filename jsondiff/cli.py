"""Command line interface for the JSON structure differ."""

from __future__ import annotations

import argparse
import json
import sys

from .core import Change, diff, load_json, summarize, type_label

EXIT_SAME = 0
EXIT_DIFFERENT = 1
EXIT_ERROR = 2

_SYMBOLS = {"added": "+", "removed": "-", "changed": "~", "type_changed": "!"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jsondiff",
        description="Compare two JSON documents and print structural differences.",
    )
    parser.add_argument("left", help="Path to the first document, or - for stdin.")
    parser.add_argument("right", help="Path to the second document, or - for stdin.")
    parser.add_argument(
        "--ignore-keys",
        default="",
        help="Comma separated object keys to skip at every depth.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Report format.",
    )
    parser.add_argument(
        "--max-changes",
        type=int,
        default=0,
        help="Print at most N changes; 0 prints all.",
    )
    return parser


def parse_ignore_keys(raw: str) -> tuple:
    """Split the comma separated key list, dropping blanks and duplicates."""
    return tuple(sorted({part.strip() for part in raw.split(",") if part.strip()}))


def format_change(change: Change) -> str:
    """Render one change as a single text line."""
    symbol = _SYMBOLS.get(change.kind, "?")
    if change.kind == "added":
        return f"{symbol} {change.path} = {json.dumps(change.new, sort_keys=True)}"
    if change.kind == "removed":
        return f"{symbol} {change.path} = {json.dumps(change.old, sort_keys=True)}"
    if change.kind == "type_changed":
        return f"{symbol} {change.path}: {type_label(change.old)} -> {type_label(change.new)}"
    return (
        f"{symbol} {change.path}: {json.dumps(change.old, sort_keys=True)}"
        f" -> {json.dumps(change.new, sort_keys=True)}"
    )


def format_summary(counts: dict) -> str:
    """Render the closing summary line."""
    if not counts["total"]:
        return "no structural differences"
    parts = [
        f"{counts[kind]} {kind.replace('_', ' ')}"
        for kind in ("added", "removed", "changed", "type_changed")
        if counts[kind]
    ]
    return f"{counts['total']} change(s): " + ", ".join(parts)


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_changes < 0:
        parser.error("--max-changes must be zero or greater")
    try:
        left = load_json(args.left)
        right = load_json(args.right)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"jsondiff: {exc}", file=sys.stderr)
        return EXIT_ERROR
    changes = diff(left, right, parse_ignore_keys(args.ignore_keys))
    if args.max_changes:
        changes = changes[: args.max_changes]
    counts = summarize(changes)
    if args.format == "json":
        report = {"changes": [change.as_dict() for change in changes], "summary": counts}
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        for change in changes:
            print(format_change(change))
        print(format_summary(counts))
    return EXIT_DIFFERENT if counts["total"] else EXIT_SAME


if __name__ == "__main__":
    raise SystemExit(main())
