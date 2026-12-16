'''Return requested sample values as a table without downloading a raster.'''
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import easygee_project as settings
from gee_common import directory, numeric, require, write_json
from gee_direct import checksum, expression, validate_bands
from gee_download import job_lock


def request_plan(p):
    require(set(p) == {"image", "bands", "points"}, "Supply one image, bands and [longitude, latitude] points.")
    validate_bands(p)
    points = p["points"]
    require(isinstance(points, list) and 1 <= len(points) <= 1000, "Provide 1 to 1000 points. Use a batch table for more.")
    require(all(isinstance(pt, list) and len(pt) == 2 and all(numeric(v) for v in pt)
                and -180 <= pt[0] <= 180 and -90 <= pt[1] <= 90 for pt in points),
            "Use WGS84 [longitude, latitude] pairs.")
    lookup = {}
    order = []
    for pt in points:
        order.append(lookup.setdefault(tuple(pt), len(lookup)))
    return list(lookup), order


def point_table(ee, p, unique):
    # Unmask after adding the validity bits so even fully masked locations retain their row.
    image = expression(ee, p).unmask(0, False)
    locations = ee.FeatureCollection([ee.Feature(ee.Geometry.Point(list(pt)), {"row_id": i})
                                      for i, pt in enumerate(unique)])
    return image.sampleRegions(collection=locations, properties=["row_id"],
                               projection=image.select([0]).projection(), geometries=False)


def fetch_values(ee, table, n, band_count):
    rows = {}
    request = {"expression": table, "pageSize": n}
    tokens = set()
    while True:
        page = ee.data.computeFeatures(request.copy())
        for feature in page.get("features", []):
            fields = feature["properties"]
            row_id = fields.get("row_id")
            require(type(row_id) is int and 0 <= row_id < n and row_id not in rows,
                    "Unexpected or duplicate row in EE sample response.")
            row = []
            for i in range(band_count):
                code = fields.get(f"v{i//8}")
                require(type(code) is int and 0 <= code <= 255, "Missing sample validity flags.")
                valid = code & (1 << (i % 8))
                value = fields.get(f"d{i}") if valid else None
                require(not valid or numeric(value), "Invalid sample value.")
                row.append(value)
            rows[row_id] = row
        token = page.get("nextPageToken")
        if not token:
            break
        require(token not in tokens and page.get("features"), "Non-advancing sample page.")
        tokens.add(token)
        request["pageToken"] = token
    require(len(rows) == n, "Missing sample rows. No CSV was published.")
    return rows


def write_samples(path: Path, p, values, order):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["row", "longitude", "latitude", *["value_" + b for b in p["bands"]]])
        for i, index in enumerate(order):
            writer.writerow([i+1, *p["points"][i], *values[index]])


def points(project, account, p, apply, connect):
    unique, order = request_plan(p)
    summary = {"rows": len(order), "unique_points": len(unique), "bands": p["bands"], "image": p["image"],
               "sample_count": len(unique)*len(p["bands"]), "masked": "empty CSV fields"}
    if not apply:
        return {**summary, "preview": True, "offline": True,
                "scope": "Only the unique WGS84 coordinates and their row numbers are sent with the EE image query."}
    ee = connect()[0]
    asset = ee.data.getAsset(p["image"])
    bands = {b["id"]: b for b in asset.get("bands", [])}
    require(asset.get("type") == "IMAGE" and all(name in bands for name in p["bands"]), "Check image and band IDs.")
    grid = bands[p["bands"][0]].get("grid")
    require(grid and all(bands[b].get("grid") == grid for b in p["bands"]),
            "Point sampling requires a common native grid. Sample each resolution separately.")
    revision = asset.get("updateTime") or asset.get("version")
    require(revision, "No asset revision available for verified sample reuse.")
    key = json.dumps([project, account, p, revision], sort_keys=True, allow_nan=False).encode()
    job = hashlib.sha256(key).hexdigest()[:20]
    root = (settings.export_root() or directory(project) / "downloads") / "points"
    target, staging = root / job, root / (job + ".building")
    path, manifest = target / "samples.csv", target / "manifest.json"
    with job_lock(target):
        require(not target.is_symlink() and not staging.is_symlink(), "Invalid output directory.")
        reused = target.exists()
        if reused:
            require(path.is_file() and manifest.is_file() and not path.is_symlink()
                    and checksum(path) == json.loads(manifest.read_text(encoding="utf8")).get("sha256"),
                    "Existing sample table failed verification. Move it before retrying.")
        else:
            table = point_table(ee, p, unique)
            rows = fetch_values(ee, table, len(unique), len(p["bands"]))
            current = ee.data.getAsset(p["image"])
            require((current.get("updateTime") or current.get("version")) == revision,
                    "Image changed while sampling. Run a new request.")
            staging.mkdir(parents=True, exist_ok=True)
            tmp = staging / path.name
            require(not tmp.is_symlink(), "Invalid staging path.")
            write_samples(tmp, p, rows, order)
            write_json(staging / manifest.name, {**summary, "revision": revision, "grid": grid, "project": project,
                                                 "sha256": checksum(tmp), "job": job})
            staging.rename(target)
    return {**summary, "job": job, "reused": reused, "csv": str(path), "manifest": str(manifest),
            "file_bytes": path.stat().st_size}
