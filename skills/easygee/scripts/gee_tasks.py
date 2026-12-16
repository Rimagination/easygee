'''Read live Operations metadata and keep local export intent separate.'''
from __future__ import annotations

import re
from collections import Counter

from gee_common import diagnose, integer, numeric, operation_name, require

TERMINAL = {"SUCCEEDED", "FAILED", "CANCELLED"}


def operation(record):
    meta = record.get("metadata", {})
    error = record.get("error")
    state = meta.get("state") or ("FAILED" if error else "SUCCEEDED" if record.get("done") else "UNKNOWN")
    item = {"name": record.get("name"), "state": state}
    for key in ("description", "type", "createTime", "startTime", "endTime", "updateTime",
                "attempt", "workloadTag", "progress", "batchEecuUsageSeconds"):
        if key in meta:
            item[key] = meta[key]
    if error:
        item["error"] = {**diagnose(error.get("message")), "status": error.get("code")}
    return item


def tasks(project, action, p, apply, connect):
    if action == "list":
        limit = integer(p.get("limit", 50), 1, 250)
        offset = integer(p.get("offset", 0), 0, 1000000)
        state = str(p.get("state", "")).upper()
        query = str(p.get("query", "")).casefold()
        rows = [operation(r) for r in connect()[0].data.listOperations()]
        matched = [r for r in rows if (not state or r["state"] == state) and
                   query in (str(r.get("description", "")) + " " + str(r["name"])).casefold()]
        return {"source": "earth_engine_operations", "counts": dict(Counter(r["state"] for r in rows)),
                "total_matched": len(matched), "tasks": matched[offset:offset + limit]}
    name = operation_name(project, p.get("name"))
    if action == "cancel" and not apply:
        return {"preview": True, "cancel": name}
    data = connect()[0].data
    task = operation(data.getOperation(name))
    if action == "cancel":
        require(task["state"] in ("PENDING", "RUNNING"), "Only pending or running operations can be cancelled.")
        data.cancelOperation(name)
        return {"task_before_request": task, "cancellation_requested": True}
    return {"task": task}


def usage(rows, p):
    '''Group by UTC end date. A partial batch subtotal cannot establish quota remaining.'''
    month = p.get("month")
    require(isinstance(month, str) and re.fullmatch(r"\d{4}-(0[1-9]|1[012])", month),
            "Supply the UTC month as YYYY-MM.")
    days, workloads = Counter(), Counter()
    missing = active = undated = measured = 0
    for row in rows:
        task = operation(row)
        if task["state"] not in TERMINAL:
            active += 1
            continue
        date = task.get("endTime", "")[:10]
        if not date:
            undated += 1
            continue
        if date[:7] != month:
            continue
        seconds = task.get("batchEecuUsageSeconds")
        if not numeric(seconds) or seconds < 0:
            missing += 1
            continue
        days[date] += seconds
        workloads[task.get("workloadTag") or task.get("type") or "unclassified"] += seconds
        measured += 1
    total = sum(days.values()) / 3600 if measured else None
    result = {"source": "visible_recent_operations", "month": month, "partial": True,
              "scope": "Visible completed batch tasks by UTC end date. Excludes interactive usage.",
              "batch_eecu_hours": total, "daily_hours": {d: days[d] / 3600 for d in sorted(days)},
              "workload_hours": {k: v / 3600 for k, v in workloads.items()},
              "measured": measured, "missing_usage": missing, "active": active, "undated": undated}
    if "budget_hours" in p:
        budget = p["budget_hours"]
        require(numeric(budget) and budget > 0, "Provide a positive monthly budget in EECU-hours.")
        threshold = integer(p.get("warn_percent", 80), 1, 100)
        result.update(budget_hours=budget, warn_percent=threshold,
                      observed_above_threshold=None if total is None else total >= budget * threshold / 100)
    return result
