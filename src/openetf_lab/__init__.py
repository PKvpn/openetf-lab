# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Implement the standalone synthetic release candidate.
"""Standalone research API."""
from .provenance import SnapshotStore, parse_dataset
from .research import report
from .periods import aggregate
from .samples import synthetic

__all__ = ["SnapshotStore", "parse_dataset", "report", "aggregate", "synthetic"]
