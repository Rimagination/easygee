'''Offline delivery advice. Keep output size, measured transfer and EECU separate.'''
from __future__ import annotations

from math import radians, sin

from gee_common import integer, numeric, require

GOALS = {
    "preview": ("map", "Check coverage and dates in the Map Console. Skip a full raster export."),
    "samples": ("table", "Use points for up to 1000 sites on one native grid. For larger inputs, export a batch table."),
    "table": ("table", "Use the requested EE reduction and export the resulting table. Keep the source grid unchanged."),
    "reuse": ("asset", "Look for a matching EE asset. Consider saving a reusable result after checking storage and access."),
    "pixels": ("raster", "Preserve the requested bands, dates, resolution and mask. Do not introduce a lossy encoding."),
}


def _volume(p):
    '''Approximate a rectangle on a sphere, or use the caller's exact pixel count.'''
    n = p.get("pixels_per_image")
    if n is not None:
        integer(n, 1, 10**16)
    if "bbox" in p:
        box = p["bbox"]
        require(isinstance(box, list) and len(box) == 4 and all(numeric(x) for x in box)
                and -180 <= box[0] < box[2] <= 180 and -90 <= box[1] < box[3] <= 90, "Check the WGS84 bounding box.")
    if "scale" in p:
        require(numeric(p["scale"]) and 0 < p["scale"] <= 100000, "Scale must be in metres.")
    if n is None and "bbox" in p and "scale" in p:
        w, s, e, north = map(radians, box)
        area = 6371008.8**2 * (e - w) * (sin(north) - sin(s))
        n = max(1, round(area / p["scale"]**2))
    return n


def advise(p):
    require(set(p) <= {"goal", "priority", "image_count", "pixels_per_image", "scale", "bbox", "band_count",
                       "source_band_count", "bytes_per_sample", "budget_mib", "remaining_eecu_hours",
                       "pilot_bytes", "pilot_eecu_seconds", "reuse_verified"},
            "Check the supported delivery planning arguments.")
    goal = p.get("goal", "pixels")
    priority = p.get("priority", "balanced")
    require(goal in GOALS and priority in ("balanced", "transfer", "quota", "time"), "Check goal and priority.")
    require(type(p.get("reuse_verified", False)) is bool, "reuse_verified must be a boolean.")
    for key in ("budget_mib", "remaining_eecu_hours", "pilot_bytes", "pilot_eecu_seconds"):
        if key in p:
            require(numeric(p[key]) and p[key] >= 0, "Budgets and comparable measurements must be nonnegative.")
    route, reason = GOALS[goal]
    result = {"offline": True, "goal": goal, "priority": priority, "changes": [], "hold": False,
              "estimated_transfer_mib": None, "estimated_eecu_hours": None}
    if p.get("reuse_verified"):
        return {**result, "route": "reuse", "reason": "Use the matching verified result. Skip another EE request.",
                "estimated_transfer_mib": 0, "estimated_eecu_hours": 0}
    count = integer(p.get("image_count", 1), 1, 1000000)
    checks = []
    if goal == "pixels":
        n, b, size = _volume(p), p.get("band_count"), p.get("bytes_per_sample")
        if b is not None:
            integer(b, 1, 100000)
        require(size is None or type(size) is int and size in (1, 2, 4, 8), "Use 1, 2, 4 or 8 bytes per sample.")
        if n and b:
            result["pixels_per_image"] = n
            result["grid_basis"] = "provided" if "pixels_per_image" in p else "approximate spherical bbox"
            result["samples"] = n * b * count
            if size:
                result["uncompressed_mib"] = n * b * count * size / 1024**2
            else:
                result["uncompressed_mib_by_bytes_per_sample"] = {
                    str(k): n * b * count * k / 1024**2 for k in (1, 2, 4, 8)}
            if "source_band_count" in p:
                source = integer(p["source_band_count"], b, 100000)
                result["fraction_of_samples_requested"] = b / source
        if count > 1 or result.get("uncompressed_mib", 0) > 256 or (b and b > 32):
            route = "drive"
            checks.append("Start with one representative image. Resume only missing items after checking its output.")
        else:
            route = "direct_preview"
            result["suggested_transport"] = {"transfer": "zip", "time": "array"}.get(priority, "auto")
            checks.append("Check the native grid and payload from metadata first. Use Drive for a different scale or CRS.")
            if priority == "time":
                checks.append("Array uses one pixel request per tile. Actual latency depends on network and server load.")
    if priority == "transfer":
        checks.append("Select only required bands and dates before transfer. Keep QA fields needed to interpret the result.")
    if priority == "quota":
        checks.append("Check measured project usage and existing results first. A smaller file need not use fewer EECU.")
    if priority == "time" and route == "drive":
        checks.append("Inspect the current task queue and avoid submitting the same operation twice.")
    # Only extrapolate from a measured unit with the same AOI, grid, processing and output.
    if "pilot_bytes" in p:
        result["estimated_transfer_mib"] = p["pilot_bytes"] * count / 1024**2
    if "pilot_eecu_seconds" in p:
        result["estimated_eecu_hours"] = p["pilot_eecu_seconds"] * count / 3600
    if "pilot_bytes" in p or "pilot_eecu_seconds" in p:
        result["basis"] = f"Linear estimate for {count} remaining comparable units. Completed pilots excluded. No guarantee."
    warnings = []
    for limit, value in (("budget_mib", "estimated_transfer_mib"), ("remaining_eecu_hours", "estimated_eecu_hours")):
        if limit not in p:
            continue
        measured = result[value]
        if measured is None:
            if limit == "budget_mib" and result.get("uncompressed_mib", 0) > p[limit]:
                warnings.append("Raw sample size exceeds the transfer budget. Actual transfer depends on encoding and masks.")
            warnings.append(f"No comparable measurement for {limit}. Check a representative unit before scaling up.")
        if p[limit] == 0 or measured is not None and measured > p[limit]:
            warnings.append(f"Review {limit} before requesting more data. Do not change precision or coverage automatically.")
            result["hold"] = True
    return {**result, "route": route, "reason": reason, "checks": checks, "warnings": warnings}
