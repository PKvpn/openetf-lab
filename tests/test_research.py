# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Cover candidate acceptance with synthetic regression tests.
"""Regression tests for offline research and input safety."""
import copy
import csv
from decimal import Decimal
import io
import json
import os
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

    # 2026-12-27 | gpt-6-luna | Reproduce overlapping listing-to-pool assignments and guard release entry points.
    def test_membership_conflict_reproduces_duplicate_pool_totals(self):
        """Reject one listing assigned to distinct active pools before totals inflate."""
        doc = synthetic()
        member = next(row for row in doc["members"] if row["fund"] == "B")
        doc["members"].append(member | {"pool": "B-duplicate"})
        with self.assertRaisesRegex(ValueError, "overlapping membership"):
            parse_dataset(canonical(doc))
        doc["members"].reverse()
        with self.assertRaisesRegex(ValueError, "overlapping membership"):
            parse_dataset(canonical(doc))
        with self.assertRaisesRegex(ValueError, "overlapping membership"):
            report(doc, DEMO_DAY, DEMO_CUTOFF)

    def test_identical_member_rows_do_not_double_count(self):
        """Allow exact duplicate membership rows while counting their asset pool once."""
        doc = synthetic()
        member = next(row for row in doc["members"] if row["fund"] == "B")
        doc["members"].append(member.copy())
        result = report(parse_dataset(canonical(doc)), DEMO_DAY, DEMO_CUTOFF)
        self.assertEqual(atlas(result)["expected"], 2)
        self.assertEqual(atlas(result)["aum"], 400_000_000)
        self.assertEqual(atlas(result)["net"], 0)

    def test_overlapping_member_intervals_are_rejected(self):
        """Reject partial overlaps, including open-ended ranges and same-pool aliases."""
        for end, pool in (("2025-01-03", "B"), (None, "B-duplicate")):
            doc = synthetic()
            member = next(row for row in doc["members"] if row["fund"] == "B")
            overlap = member | {"start": "2025-01-02", "pool": pool}
            if end is not None:
                overlap["end"] = end
            doc["members"].append(overlap)
            with self.subTest(end=end, pool=pool):
                with self.assertRaisesRegex(ValueError, "overlapping membership"):
                    parse_dataset(canonical(doc))
                doc["members"].reverse()
                with self.assertRaisesRegex(ValueError, "overlapping membership"):
                    parse_dataset(canonical(doc))

    def test_adjacent_membership_intervals_are_allowed(self):
        """Allow a listing to change pools exactly at the prior interval end."""
        doc = synthetic()
        member = next(row for row in doc["members"] if row["fund"] == "B")
        doc["members"].remove(member)
        doc["members"].append(member | {"end": "2025-01-03"})
        doc["members"].append(member | {"start": "2025-01-03", "pool": "B-next"})
        parsed = parse_dataset(canonical(doc))
        result = report(parsed, "2025-01-03", "2025-01-03T20:00:00Z")
        self.assertEqual(sum(pool["pool"] == "B" for pool in result["pools"]), 0)
        self.assertEqual(sum(pool["pool"] == "B-next" for pool in result["pools"]), 1)

    def test_different_exchanges_can_reuse_fund_code(self):
        """Treat exchange and fund together as the listing identity."""
        doc = synthetic()
        source = next(row for row in doc["members"] if row["fund"] == "B")
        doc["members"].append(source | {"exchange": "SIM-X", "pool": "X"})
        parsed = parse_dataset(canonical(doc))
        self.assertTrue(any(row["exchange"] == "SIM-X" for row in parsed["members"]))

    def test_multiple_listings_in_one_asset_pool_are_counted_once(self):
        """Retain multiple exchange listings in a single independent asset pool."""
        result = report(synthetic(), DEMO_DAY, DEMO_CUTOFF)
        pool = next(row for row in result["pools"] if row["pool"] == "A")
        self.assertEqual({row["exchange"] for row in pool["listings"]}, {"SIM-A", "SIM-B"})
        self.assertEqual(pool["aum"], 220_000_000)
        self.assertEqual(atlas(result)["aum"], 400_000_000)

    def test_cli_validate_and_report_reject_membership_conflict(self):
        """Require CLI validation and report commands to reject the same input."""
        from contextlib import redirect_stderr
        from openetf_lab.cli import main

        doc = synthetic()
        member = next(row for row in doc["members"] if row["fund"] == "B")
        doc["members"].append(member | {"pool": "B-duplicate"})
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "conflict.json"
            source.write_bytes(canonical(doc))
            with redirect_stderr(io.StringIO()):
                validated = main(["validate", str(source)])
                rendered = main(["report", str(source), "--day", DEMO_DAY,
                                 "--cutoff", DEMO_CUTOFF, "--output",
                                 str(Path(directory) / "report")])
        self.assertEqual(validated, 2)
        self.assertEqual(rendered, 2)

    # 2026-12-27 | gpt-6-luna | Require the path escape check to execute on Linux CI.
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
                if os.name != "nt":
                    raise
                self.skipTest(str(error))
            with self.assertRaises(ValueError):
                write_report(canonical(synthetic()), output, DEMO_DAY, DEMO_CUTOFF)
            self.assertEqual(outside.read_text(encoding="utf-8"), "sentinel")
