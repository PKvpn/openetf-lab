# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Implement the standalone synthetic release candidate.
"""Validate inputs and preserve immutable revisions."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path

METRICS = ("shares", "nav", "aum", "turnover", "close", "share_factor")
UNITS = {"shares": "shares", "nav": "CNY/share", "aum": "CNY",
         "turnover": "CNY", "close": "CNY/share", "share_factor": "ratio"}


def day(value):
    """Parse a canonical ISO observation date."""
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("expected YYYY-MM-DD")
    return parsed


def instant(value):
    """Parse a timestamp with an explicit offset."""
    stamp = datetime.fromisoformat(value.removesuffix("Z") + "+00:00" if value.endswith("Z") else value)
    if stamp.utcoffset() is None:
        raise ValueError("timestamp requires an offset")
    return stamp


def canonical(value):
    """Encode stable UTF-8 JSON without nonfinite numeric tokens."""
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    """Return a stable content identifier."""
    return sha256(canonical(value)).hexdigest()


def unique_object(pairs):
    """Reject duplicate JSON keys to keep source interpretation auditable."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result



# 2026-12-27 | gpt-6-luna | Reject ambiguous overlapping history for each exchange listing.
def validate_membership_intervals(members):
    """Reject overlapping assignments for one exchange and fund while allowing exact copies."""
    by_listing = {}
    for member in members:
        key = (member["exchange"], member["fund"])
        start = day(member["start"])
        end = day(member["end"]) if member.get("end") else date.max
        by_listing.setdefault(key, []).append((start, end, digest(member)))

    for assignments in by_listing.values():
        unique = sorted(set(assignments), key=lambda item: (item[0], item[1], item[2]))
        latest_end = None
        for start, end, _ in unique:
            if latest_end is not None and start < latest_end:
                raise ValueError("overlapping membership intervals")
            latest_end = end



def parse_dataset(raw):
    """Read version one JSON and validate units, identities, and revision metadata."""
    if len(raw) > 20_000_000:
        raise ValueError("dataset exceeds 20 MB")
    doc = json.loads(raw, object_pairs_hook=unique_object)
    if doc["schema"] != 1 or doc["units"] != UNITS:
        raise ValueError("unsupported schema or units")
    calendar = doc["calendar"]
    if not calendar or calendar != sorted(set(calendar)):
        raise ValueError("calendar must be sorted and unique")
    for value in calendar:
        day(value)
    products = set()
    for member in doc["members"]:
        for key in ("exchange", "fund", "pool", "index", "name"):
            if not isinstance(member[key], str) or not member[key].strip():
                raise ValueError("identity fields require nonempty text")
        products.add((member["exchange"], member["fund"]))
        start = day(member["start"])
        if member.get("end") and day(member["end"]) <= start:
            raise ValueError("membership end must follow start")
        if member["style"] not in ("passive", "enhanced"):
            raise ValueError("unknown fund style")
    # 2026-12-27 | gpt-6-luna | Apply the same listing interval check to validated file input.
    validate_membership_intervals(doc["members"])
    sessions = set(calendar)
    for row in doc["observations"]:
        if (row["exchange"], row["fund"]) not in products or row["day"] not in sessions:
            raise ValueError("unknown product or session")
        available = instant(row["available"])
        acquired = instant(row["acquired"])
        downloaded = instant(row["downloaded"])
        if available.date() < day(row["day"]) or not available <= acquired <= downloaded:
            raise ValueError("inconsistent provenance dates")
        if type(row["revision"]) is not int or row["revision"] < 1:
            raise ValueError("revision must be a positive integer")
        if not isinstance(row["source"], str) or not row["source"].strip():
            raise ValueError("source requires nonempty text")
        if type(row.get("action", False)) is not bool:
            raise ValueError("action must be boolean")
        for key in METRICS:
            value = row.get(key)
            if value is None:
                continue
            if not isinstance(value, str) or len(value) > 40:
                raise ValueError("metrics require decimal strings")
            try:
                number = Decimal(value)
            except InvalidOperation as error:
                raise ValueError("invalid decimal") from error
            if (not number.is_finite() or abs(number.adjusted()) > 24 or number < 0
                    or (key in ("nav", "close", "share_factor") and not number)):
                raise ValueError("decimal outside supported range")
    return doc


class SnapshotStore:
    """Archive original input by its byte digest."""

    def __init__(self, directory):
        """Create the user-selected archive root."""
        self.root = Path(directory).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def ingest(self, raw):
        """Validate and exclusively publish an immutable original, idempotently."""
        from tempfile import NamedTemporaryFile
        import os

        parse_dataset(raw)
        key = sha256(raw).hexdigest()
        target = self.root / (key + ".json")
        with NamedTemporaryFile(dir=self.root, delete=False) as temporary:
            temp = Path(temporary.name)
            temporary.write(raw)
        try:
            try:
                os.link(temp, target)
            except FileExistsError:
                if target.is_symlink() or target.read_bytes() != raw:
                    raise ValueError("archive entry failed integrity check")
        finally:
            temp.unlink()
        return key

    def load(self, key):
        """Verify original bytes before loading an archived version."""
        if len(key) != 64 or any(char not in "0123456789abcdef" for char in key):
            raise ValueError("invalid archive identifier")
        path = self.root / (key + ".json")
        if path.is_symlink():
            raise ValueError("unexpected archive symlink")
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != key:
            raise ValueError("archive entry failed integrity check")
        return parse_dataset(raw)


def visible_observations(rows, cutoff):
    """Select the latest visible revision and flag conflicting source values."""
    candidates = {}
    for row in rows:
        if max(instant(row["available"]), instant(row["acquired"])) <= cutoff:
            key = row["exchange"], row["fund"], row["day"]
            candidates.setdefault(key, {})[digest(row)] = row
    selected = {}
    for key, distinct in candidates.items():
        by_source = {}
        for identifier, row in distinct.items():
            by_source.setdefault(row["source"], []).append((identifier, row))
        latest = []
        for revisions in by_source.values():
            version = max(row["revision"] for _, row in revisions)
            latest.extend((identifier, row) for identifier, row in revisions
                          if row["revision"] == version)
        signatures = {
            tuple(None if row.get(metric) is None else Decimal(row[metric])
                  for metric in METRICS) + (row.get("action", False),)
            for _, row in latest
        }
        latest.sort(key=lambda item: item[0])
        selected[key] = (latest[0][1] if len(signatures) == 1 else None,
                         sorted(identifier for identifier, _ in latest))
    return selected
