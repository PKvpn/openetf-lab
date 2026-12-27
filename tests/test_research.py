# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Cover candidate acceptance with synthetic regression tests.
"""Regression tests for offline research and input safety."""
import copy
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import tempfile
import unittest

from openetf_lab import SnapshotStore, aggregate, parse_dataset, report, synthetic
from openetf_lab.cli import write_report
from openetf_lab.provenance import canonical
from openetf_lab.samples import DEMO_CUTOFF, DEMO_DAY


def atlas(result):
    """Select the fictional passive gold-standard group."""
    return next(group for group in result["groups"] if group["index"] == "Fictional Atlas"
                and group["style"] == "passive")


class ResearchTest(unittest.TestCase):
    def test_gold_standard(self):
        """Assert pool deduplication and exact hand-calculated totals."""
        result = report(synthetic(), DEMO_DAY, DEMO_CUTOFF)
        group = atlas(result)
        self.assertEqual(group["expected"], 2)
        self.assertEqual(group["aum"], 400_000_000)
        self.assertEqual(group["inflow"], 20_000_000)
        self.assertEqual(group["outflow"], 20_000_000)
        self.assertEqual(group["net"], 0)
        self.assertEqual(result["pools"][0]["share_change"], 10_000_000)
        self.assertEqual(result["pools"][0]["aum_share"], Decimal("0.55"))

    def test_partial(self):
        """Distinguish an incomplete total, an observed subtotal, and stale AUM."""
        result = report(synthetic(), "2025-01-03", "2025-01-03T20:00:00Z")
        group = atlas(result)
        self.assertEqual(group["aum_covered"], 1)
        self.assertIsNone(group["aum"])
        self.assertIsNone(group["net"])
        self.assertEqual(group["covered_aum"], 220_000_000)
        self.assertEqual(group["covered_net"], 0)
        listing = result["pools"][1]["listings"][0]
        self.assertIn("stale_aum", listing["issues"])
        self.assertEqual(listing["aum_day"], DEMO_DAY)

    def test_replay(self):
        """Verify a late correction changes only a later snapshot."""
        doc = synthetic()
        before = report(doc, DEMO_DAY, DEMO_CUTOFF)
        after = report(doc, DEMO_DAY, "2025-01-07T20:00:00Z")
        self.assertEqual(atlas(before)["net"], 0)
        self.assertEqual(atlas(after)["net"], 4_000_000)
        self.assertEqual(atlas(after)["aum"], 404_000_000)

    def test_split(self):
        """Calculate an adjusted zero and reject an unadjusted split."""
        doc = synthetic()
        session, stamp = "2025-01-06", "2025-01-06T20:00:00Z"
        pool = lambda: next(row for row in report(doc, session, stamp)["pools"] if row["pool"] == "D")
        self.assertEqual(pool()["flow"], 0)
        row = next(r for r in doc["observations"] if r["fund"] == "D" and r["day"] == session)
        row["share_factor"] = None
        self.assertIsNone(pool()["flow"])
        self.assertIn("missing_action_adjustment", pool()["listings"][0]["issues"])

    def test_conflict(self):
        """Quarantine contradictory disclosures and preserve both input references."""
        doc = synthetic()
        original = next(r for r in doc["observations"] if r["fund"] == "B" and r["day"] == DEMO_DAY)
        doc["observations"].append(original | {"source": "alternate", "aum": "1"})
        result = report(doc, DEMO_DAY, DEMO_CUTOFF)
        listing = result["pools"][1]["listings"][0]
        self.assertEqual(len(listing["input_ids"]), 2)
        self.assertIn("conflicting_current", listing["issues"])
        self.assertIsNone(atlas(result)["aum"])

    def test_direct_aum_and_previous_session(self):
        """Keep direct AUM priority and use independent previous-session shares."""
        doc = synthetic()
        for row in doc["observations"]:
            if row["fund"] in ("A", "A2") and row["day"] == DEMO_DAY:
                row["aum"] = "221000000"
            if row["fund"] in ("A", "A2") and row["day"] == "2024-12-31":
                row["nav"] = None
        pool = report(doc, DEMO_DAY, DEMO_CUTOFF)["pools"][0]
        self.assertEqual(pool["aum"], 221_000_000)
        self.assertEqual(pool["flow"], 20_000_000)

    def test_windows(self):
        """Exercise cross-year windows, holiday gaps, and incomplete coverage."""
        calendar = ["2024-12-30", "2024-12-31", "2025-01-02", "2025-01-03"]
        rows = [{"day": calendar[0], "close": "2", "flow": "4"},
                {"day": calendar[2], "close": "3", "flow": "-2"}]
        week = aggregate(rows, calendar, calendar[2], "week")
        self.assertTrue(week["period_open"])
        self.assertEqual(week["missing_sessions"], [calendar[1]])
        self.assertEqual(week["covered_flow"], 2)
        self.assertIsNone(week["flow"])
        year = aggregate(rows, calendar, calendar[2], "year")
        self.assertEqual(year["baseline_day"], calendar[0])
        self.assertEqual(year["return"], Decimal("0.5"))
        self.assertTrue(aggregate(rows, calendar, calendar[2], 100)["truncated_history"])
        leap = aggregate([], ["2023-02-28", "2023-03-01", "2024-02-29"], "2024-02-29", "1y")
        self.assertEqual(leap["start"], "2023-03-01")

    def test_snapshots(self):
        """Keep original bytes and reject archive identifiers with traversal."""
        raw = canonical(synthetic())
        with tempfile.TemporaryDirectory() as directory:
            store = SnapshotStore(directory)
            key = store.ingest(raw)
            self.assertEqual(store.ingest(raw), key)
            self.assertEqual(len(list(Path(directory).iterdir())), 1)
            self.assertEqual(store.load(key), synthetic())
            with self.assertRaises(ValueError):
                store.load("../input")

    def test_invalid_inputs(self):
        """Reject duplicate keys, ambiguous timestamps, and nonfinite values."""
        with self.assertRaises(ValueError):
            parse_dataset(b'{"schema":1,"schema":2}')
        doc = synthetic()
        for key, value in (("nav", "NaN"), ("acquired", "2025-01-02T17:00:00")):
            example = copy.deepcopy(doc)
            example["observations"][0][key] = value
            with self.assertRaises(ValueError):
                parse_dataset(canonical(example))

    def test_exports(self):
        """Check JSON totals, safe text embedding, and signed CSV values."""
        doc = synthetic()
        doc["members"][0]["name"] = "</script><script>unexpected</script>"
        doc["members"][0]["pool"] = doc["members"][1]["pool"] = "=Formula"
        with tempfile.TemporaryDirectory() as directory:
            page = write_report(canonical(doc), directory, DEMO_DAY, DEMO_CUTOFF)
            self.assertNotIn("</script><script>unexpected", page.read_text(encoding="utf-8"))
            result = json.loads(page.with_name("report.json").read_bytes())
            self.assertEqual(atlas(result)["aum"], "400000000.00")
            rows = list(csv.DictReader(io.StringIO(page.with_name("report.csv").read_text(encoding="utf-8"))))
            self.assertEqual(rows[0]["pool"], "'=Formula")
            self.assertEqual(next(row["flow"] for row in rows if row["pool"] == "B"), "-20000000.00")

    def test_output_symlink(self):
        """Refuse to write reports through a link outside the output directory."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "reports"
            output.mkdir()
            outside = root / "outside.json"
            outside.write_text("sentinel", encoding="utf-8")
            link = output / "report.json"
            try:
                link.symlink_to(outside)
            except OSError as error:
                self.skipTest(str(error))
            with self.assertRaises(ValueError):
                write_report(canonical(synthetic()), output, DEMO_DAY, DEMO_CUTOFF)
            self.assertEqual(outside.read_text(encoding="utf-8"), "sentinel")
