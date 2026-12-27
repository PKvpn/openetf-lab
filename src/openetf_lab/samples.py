# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Implement offline research and reproducible examples.
"""Deterministic fictional funds and year-boundary disclosures."""
from .provenance import UNITS

DEMO_DAY = "2025-01-02"
DEMO_CUTOFF = "2025-01-02T20:00:00+00:00"


def synthetic():
    """Return two fictional indexes, six listings, and a late revision."""
    days = ["2024-12-30", "2024-12-31", "2025-01-02", "2025-01-03",
            "2025-01-06", "2025-01-07"]
    members, rows = [], []
    for fund, pool, index, style, base, current, nav in (
        ("A", "A", "Fictional Atlas", "passive", 100, 110, "2.00"),
        ("A2", "A", "Fictional Atlas", "passive", 100, 110, "2.00"),
        ("B", "B", "Fictional Atlas", "passive", 50, 45, "4.00"),
        ("C", "C", "Fictional Atlas", "enhanced", 10, 12, "1.00"),
        ("D", "D", "Fictional Boreal", "passive", 30, 30, "1.20"),
        ("E", "E", "Fictional Boreal", "passive", 20, 20, "3.00"),
    ):
        exchange = "SIM-B" if fund == "A2" else "SIM-A"
        members.append(dict(exchange=exchange, fund=fund, pool=pool, index=index,
                            name=f"Fictional {fund}", style=style, start=days[0]))
        for position, session in enumerate(days):
            shares = base if position < 2 else current
            split = fund == "D" and position == 4
            if fund == "D" and position >= 4:
                shares *= 2
            rows.append(dict(exchange=exchange, fund=fund, day=session,
                             revision=1, source="synthetic-disclosures",
                             available=session + "T17:00:00+00:00",
                             acquired=session + "T17:01:00+00:00",
                             downloaded=session + "T17:01:00+00:00",
                             shares=str(shares * 1_000_000),
                             nav=None if fund == "B" and position == 3 else "0.60" if split else nav,
                             action=split, share_factor="2" if split else None,
                             turnover=str(shares * 1000), close=nav))
    original = next(row for row in rows if row["fund"] == "B" and row["day"] == DEMO_DAY)
    rows.append({**original, "revision": 2, "shares": "46000000",
                 "available": "2025-01-07T17:00:00+00:00",
                 "acquired": "2025-01-07T17:01:00+00:00",
                 "downloaded": "2025-01-07T17:01:00+00:00"})
    return {"schema": 1, "synthetic": True, "units": dict(UNITS),
            "calendar": days, "members": members, "observations": rows}
