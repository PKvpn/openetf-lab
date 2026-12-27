# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Implement offline research and reproducible examples.
"""Trading-calendar windows over daily instrument results."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, localcontext

from .provenance import day


def anniversary(value, years):
    """Clamp leap-day anniversaries to the last day of February."""
    year = value.year - years
    return value.replace(year=year, day=min(value.day, monthrange(year, value.month)[1]))


def bounds(end, window):
    """Determine the inclusive civil bounds of a calendar period."""
    if window == "day":
        return end, end
    if window == "week":
        start = end - timedelta(days=end.weekday())
        return start, start + timedelta(days=6)
    month = end.month
    if window == "month":
        start, finish = month, month
    elif window == "quarter":
        start = 1 + 3 * ((month - 1) // 3)
        finish = start + 2
    elif window == "year":
        start, finish = 1, 12
    else:
        raise ValueError("unknown calendar period")
    return date(end.year, start, 1), date(end.year, finish, monthrange(end.year, finish)[1])


def aggregate(rows, calendar, through, window):
    """Summarize a window, reporting metric coverage and the return baseline."""
    end = day(through)
    sessions = [day(value) for value in calendar]
    if sessions != sorted(set(sessions)) or end not in sessions:
        raise ValueError("invalid calendar or observation session")
    history = [value for value in sessions if value <= end]
    if window in (3, 5, 10, 20, 100):
        expected = history[-window:]
        start, finish = expected[0], end
        truncated = len(expected) < window
    else:
        if window in ("1y", "3y"):
            start, finish = anniversary(end, int(window[0])) + timedelta(days=1), end
        else:
            start, finish = bounds(end, window)
        expected = [value for value in history if start <= value]
        truncated = calendar[0] > start.isoformat() and window != "day"
    future_period = any(end < value <= finish for value in sessions)
    calendar_ends_early = finish > sessions[-1]
    by_day = {}
    for row in rows:
        if row["day"] in by_day:
            raise ValueError("duplicate daily row")
        by_day[row["day"]] = row
    keys = [value.isoformat() for value in expected]
    baseline = None
    baseline_day = None
    for value in reversed(history):
        if value < start:
            key = value.isoformat()
            close = by_day.get(key, {}).get("close")
            if close is not None:
                baseline, baseline_day = Decimal(close), key
                break
    final = by_day.get(through, {})
    close = final.get("close")
    with localcontext() as context:
        context.prec = 128
        result = {"start": start.isoformat(), "end": through, "window": window,
                  "expected": len(keys), "missing_sessions": [key for key in keys if key not in by_day],
                  "truncated_history": truncated, "period_open": future_period or calendar_ends_early,
                  "aum": final.get("aum"), "shares": final.get("shares"), "close": close,
                  "baseline_day": baseline_day,
                  "return": Decimal(close) / baseline - 1 if close is not None and baseline else None}
        for metric in ("flow", "turnover"):
            values = [Decimal(by_day[key][metric]) for key in keys
                      if key in by_day and by_day[key].get(metric) is not None]
            result[metric + "_covered"] = len(values)
            subtotal = sum(values, Decimal(0)) if values else None
            result["covered_" + metric] = subtotal
            result[metric] = subtotal if not truncated and len(values) == len(keys) else None
        return result
