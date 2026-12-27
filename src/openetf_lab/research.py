# SPDX-License-Identifier: AGPL-3.0-only
# 2026-12-27 | Codex (GPT-6) | Implement the standalone synthetic release candidate.
"""Pool-level daily ETF research and audit."""
from collections import defaultdict
from decimal import Decimal, localcontext

from .provenance import digest, instant, validate_membership_intervals, visible_observations


def metric(row, key):
    """Read an optional decimal disclosure."""
    return Decimal(row[key]) if row and row.get(key) is not None else None


def aum(row):
    """Prefer reported AUM and otherwise multiply same-session shares and NAV."""
    reported = metric(row, "aum")
    if reported is not None:
        return reported, "reported"
    shares, nav = metric(row, "shares"), metric(row, "nav")
    return (shares * nav, "estimated") if None not in (shares, nav) else (None, None)


def member_row(member, target, previous, visible):
    """Calculate one listing and preserve reasons and effective inputs."""
    product = member["exchange"], member["fund"]
    current, current_ids = visible.get((*product, target), (None, []))
    prior, prior_ids = visible.get((*product, previous), (None, []))
    scale, method = aum(current)
    shares, prior_shares = metric(current, "shares"), metric(prior, "shares")
    nav = metric(current, "nav")
    factor = metric(current, "share_factor")
    if current and not current.get("action") and factor is None:
        factor = Decimal(1)
    comparable = None not in (shares, prior_shares, factor)
    if previous is None or previous < member["start"]:
        comparable = False
    change = shares - prior_shares * factor if comparable else None
    flow = change * nav if None not in (change, nav) else None
    issues = []
    last_scale_day = target if scale is not None else None
    if scale is None:
        for (exchange, fund, session), (old, _) in visible.items():
            if (exchange, fund) == product and member["start"] <= session < target:
                if aum(old)[0] is not None:
                    last_scale_day = max(last_scale_day or session, session)
        issues.append("stale_aum" if last_scale_day else "missing_aum")
    if current is None:
        issues.append("conflicting_current" if current_ids else "missing_current")
    if prior_ids and prior is None:
        issues.append("conflicting_previous")
    if flow is None:
        if previous is not None and previous < member["start"]:
            issues.append("not_listed_on_previous_session")
        if current and current.get("action") and factor is None:
            issues.append("missing_action_adjustment")
        issues.append("unavailable_flow")
    return {**member, "day": target, "aum": scale, "aum_method": method,
            "aum_day": last_scale_day, "shares": shares, "share_change": change,
            "previous_shares": prior_shares, "nav": nav, "share_factor": factor,
            "flow": flow, "close": metric(current, "close"),
            "turnover": metric(current, "turnover"), "issues": issues,
            "input_ids": current_ids, "previous_input_ids": prior_ids}


def pool_row(pool, listings):
    """Deduplicate compatible listings and quarantine incompatible pools."""
    groups = {(row["index"], row["style"]) for row in listings}
    result = {"pool": pool, "listings": listings, "conflict": len(groups) != 1}
    for key in ("aum", "flow", "shares", "share_change", "turnover", "close"):
        values = {row[key] for row in listings if row[key] is not None}
        result[key] = next(iter(values)) if len(values) == 1 and not result["conflict"] else None
        if len(values) > 1:
            result.setdefault("conflicting_metrics", []).append(key)
    for key in ("aum", "flow"):
        if any("conflicting_current" in row["issues"] or
               (key == "flow" and "conflicting_previous" in row["issues"])
               for row in listings):
            result[key] = None
    if result["conflict"]:
        result.update(index=None, style=None)
    else:
        result["index"], result["style"] = next(iter(groups))
    return result


def summarize(pools):
    """Expose complete totals separately from covered subtotals."""
    size = [row["aum"] for row in pools if row["aum"] is not None]
    flows = [row["flow"] for row in pools if row["flow"] is not None]
    inflow = sum((value for value in flows if value > 0), Decimal(0)) if flows else None
    outflow = -sum((value for value in flows if value < 0), Decimal(0)) if flows else None
    covered_aum = sum(size, Decimal(0)) if size else None
    net = inflow - outflow if flows else None
    all_flows = bool(flows) and len(flows) == len(pools)
    return {"expected": len(pools), "aum_covered": len(size), "flow_covered": len(flows),
            "aum": covered_aum if len(size) == len(pools) else None,
            "covered_aum": covered_aum, "net": net if all_flows else None,
            "inflow": inflow if all_flows else None, "outflow": outflow if all_flows else None,
            "covered_net": net, "covered_inflow": inflow, "covered_outflow": outflow}


def report(dataset, target, cutoff):
    """Produce a reproducible point-in-time report for a listed session."""
    # 2026-12-27 | gpt-6-luna | Reject ambiguous assignments for direct Python API callers.
    validate_membership_intervals(dataset["members"])
    sessions = dataset["calendar"]
    position = sessions.index(target)
    previous = sessions[position - 1] if position else None
    cutoff = instant(cutoff)
    if cutoff.date().isoformat() < target:
        raise ValueError("cutoff precedes observation day")
    visible = visible_observations(dataset["observations"], cutoff)
    active = defaultdict(list)
    with localcontext() as context:
        context.prec = 128
        for member in sorted(dataset["members"], key=digest):
            if member["start"] <= target and (not member.get("end") or target < member["end"]):
                item = member_row(member, target, previous, visible)
                if item not in active[member["pool"]]:
                    active[member["pool"]].append(item)
        pools = [pool_row(key, active[key]) for key in sorted(active)]
        grouped = defaultdict(list)
        for pool in pools:
            for index, style in sorted({(row["index"], row["style"]) for row in pool["listings"]}):
                grouped[index, style].append(pool)
        groups = []
        for (index, style), rows in sorted(grouped.items()):
            totals = summarize(rows)
            groups.append({"index": index, "style": style, **totals})
            for pool in rows:
                if not pool["conflict"]:
                    pool["aum_share"] = (pool["aum"] / totals["aum"]
                                         if totals["aum"] and pool["aum"] is not None else None)
        inputs = {key for pool in pools for row in pool["listings"]
                  for key in row["input_ids"] + row["previous_input_ids"]}
        source_rows = {digest(row): row for row in dataset["observations"]}
        return {"day": target, "previous_session": previous, "cutoff": cutoff.isoformat(),
                "synthetic": dataset.get("synthetic") is True, "market": summarize(pools),
                "groups": groups, "pools": pools,
                "inputs": {key: source_rows[key] for key in sorted(inputs)}}
