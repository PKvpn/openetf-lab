# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Implement offline research and reproducible examples.
"""Offline command line and safe report serialization."""
import argparse
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from .periods import aggregate
from .provenance import SnapshotStore, canonical, digest, parse_dataset
from .research import report
from .samples import DEMO_CUTOFF, DEMO_DAY, synthetic

COLUMNS = ("pool", "index", "style", "aum", "flow", "shares", "share_change", "turnover", "close")


def encode(value):
    """Keep exact decimal values as JSON strings."""
    if isinstance(value, Decimal):
        return format(value, "f")
    raise TypeError(type(value).__name__)


def json_output(value):
    """Create stable report JSON."""
    return json.dumps(value, default=encode, ensure_ascii=True, sort_keys=True)


def csv_text(value):
    """Protect spreadsheet text cells while preserving signed numeric cells."""
    if isinstance(value, str) and (value.startswith(("\t", "\r", "\n"))
                                  or value.lstrip().startswith(("=", "+", "-", "@"))):
        return "'" + value
    return value


def export_csv(pools):
    """Write one exact-value row per asset pool."""
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(COLUMNS)
    for pool in pools:
        writer.writerow(csv_text(pool[key]) for key in COLUMNS)
    return stream.getvalue()


def publish(root, name, value):
    """Atomically replace a fixed output filename inside the chosen directory."""
    target = root / name
    if target.is_symlink() or target.resolve().parent != root:
        raise ValueError("unsafe output path")
    with NamedTemporaryFile(dir=root, delete=False) as temporary:
        slot = Path(temporary.name)
        temporary.write(value)
    try:
        slot.replace(target)
    finally:
        slot.unlink(missing_ok=True)


def write_report(raw, directory, target, cutoff):
    """Archive input and export JSON, CSV, and a self-contained dashboard."""
    data = parse_dataset(raw)
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=True)
    archive = root / "archive"
    if archive.is_symlink() or archive.resolve().parent != root:
        raise ValueError("unsafe archive path")
    store = SnapshotStore(archive)
    key = store.ingest(raw)
    result = report(data, target, cutoff)
    result["archive_id"] = key
    timelines = {}
    for session in data["calendar"]:
        if session > target:
            break
        for pool in report(data, session, cutoff)["pools"]:
            timelines.setdefault(pool["pool"], []).append(pool | {"day": session})
    for pool in result["pools"]:
        pool["periods"] = [aggregate(timelines[pool["pool"]], data["calendar"], target, window)
                           for window in ("day", "week", "month", "quarter", "year",
                                          3, 5, 10, 20, 100, "1y", "3y")]
    result["business_digest"] = digest(json.loads(json_output(result | {"archive_id": None})))
    encoded = json_output(result)
    template = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    embedded = encoded.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    publish(root, "report.json", (encoded + "\n").encode())
    publish(root, "report.csv", export_csv(result["pools"]).encode())
    publish(root, "index.html", template.replace("__REPORT_DATA__", embedded, 1).encode())
    return root / "index.html"


def main(argv=None):
    """Dispatch demo, input validation, or custom report generation."""
    parser = argparse.ArgumentParser(prog="openetf")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="render fictional samples")
    demo.add_argument("--output", type=Path, default=Path("reports/demo"))
    valid = commands.add_parser("validate", help="validate JSON input")
    valid.add_argument("input", type=Path)
    custom = commands.add_parser("report", help="export a point-in-time report")
    custom.add_argument("input", type=Path)
    custom.add_argument("--day", required=True)
    custom.add_argument("--cutoff", required=True)
    custom.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            print(write_report(canonical(synthetic()), args.output, DEMO_DAY, DEMO_CUTOFF))
        elif args.command == "validate":
            data = parse_dataset(args.input.read_bytes())
            print(f"Valid schema 1: {len(data['observations'])} observations")
        else:
            print(write_report(args.input.read_bytes(), args.output, args.day, args.cutoff))
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError) as error:
        print(f"openetf: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
