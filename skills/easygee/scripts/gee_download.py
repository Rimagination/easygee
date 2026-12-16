'''Resumable batches of explicit Earth Engine image exports to Drive.'''
from __future__ import annotations

import hashlib
import json
import os
import re
from contextlib import contextmanager

from gee_common import (asset_id, diagnose, directory, integer, numeric, operation_name,
                        project_id, require, write_json)
from gee_tasks import operation

ACTIONS = ("advise", "points", "direct", "plan", "submit", "jobs", "status", "resume", "retry", "fetch", "mosaic", "handoff")


def plan(project, p, account=None):
    project_id(project)
    images = p.get("images")
    if "pattern" in p:
        require(images is None and isinstance(p["pattern"], str) and p["pattern"].count("{year}") == 1,
                "Specify images or one image ID pattern containing {year}.")
        first = integer(p.get("start_year"), 1900, 2200)
        last = integer(p.get("end_year"), first, min(first + 99, 2200))
        images = [p["pattern"].replace("{year}", str(y)) for y in range(first, last + 1)]
    require(isinstance(images, list) and 1 <= len(images) <= 100, "Provide 1 to 100 image asset IDs.")
    images = [asset_id(i) for i in images]
    require(len(set(images)) == len(images), "Remove duplicate images.")
    box = p.get("bbox")
    require(isinstance(box, list) and len(box) == 4 and all(numeric(n) for n in box)
            and -180 <= box[0] < box[2] <= 180 and -90 <= box[1] < box[3] <= 90,
            "Use [west,south,east,north] in degrees. Split dateline-crossing boxes.")
    scale = p.get("scale")
    require(numeric(scale) and 0 < scale <= 100000, "Specify scale in metres.")
    crs = p.get("crs")
    require(crs is None or isinstance(crs, str) and re.fullmatch(r"EPSG:\d{4,6}", crs), "Use an EPSG code.")
    bands = p.get("bands", [])
    require(isinstance(bands, list) and len(bands) <= 256 and all(
        isinstance(b, str) and re.fullmatch(r"[a-zA-Z0-9_-]+", b) for b in bands), "Use exact band names.")
    side = integer(p.get("file_dimensions", 8192), 256, 32768)
    require(side % 256 == 0, "file_dimensions must be a multiple of 256.")
    folder = p.get("folder", "EasyGEE")
    require(isinstance(folder, str) and re.fullmatch(r"[\w-][\w .-]{0,79}", folder) and folder == folder.strip(),
            "Choose a single Drive folder name, without slashes.")
    spec = dict(images=images, bbox=box, scale=scale, crs=crs, bands=bands, folder=folder,
                file_dimensions=side, max_pixels=integer(p.get("max_pixels", 100000000), 1, 10**13))
    identity = json.dumps([project, account, spec], sort_keys=True, allow_nan=False).encode()
    job = hashlib.sha256(identity).hexdigest()[:20]
    return {"job": job, "project": project, "account": account, "spec": spec,
            "items": [{"image": img, "prefix": f"eg_{job}_{i:03d}", "state": "PLANNED"}
                      for i, img in enumerate(images)]}


def export_config(ee, spec, item):
    image = ee.Image(item["image"])
    if spec["bands"]:
        image = image.select(spec["bands"])
    options = dict(image=image, description=item["prefix"], folder=spec["folder"],
                   fileNamePrefix=item["prefix"], fileFormat="GeoTIFF",
                   region=ee.Geometry.Rectangle(spec["bbox"], proj="EPSG:4326", geodesic=False),
                   scale=spec["scale"], fileDimensions=spec["file_dimensions"], maxPixels=spec["max_pixels"])
    if spec["crs"]:
        options["crs"] = spec["crs"]
    return ee.batch.Export.image.toDrive(**options).config


@contextmanager
def job_lock(path):
    '''Advisory lock released by the OS even after an interrupted download.'''
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a+b") as stream:
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            require(False, "This job is in use. Check its status before retrying.")
        yield


def launch(ee, record, path, action, count, selected=None):
    submitted = []
    for index, item in enumerate(record["items"]):
        if selected is not None and index != selected:
            continue
        if len(submitted) >= count:
            break
        if action == "retry":
            if not item.get("name"):
                continue
            name = operation_name(record["project"], item["name"])
            if operation(ee.data.getOperation(name))["state"] != "FAILED":
                continue
            item.setdefault("failed_attempts", []).append(name)
            item["prefix"] = f"eg_{record['job']}_{index:03d}_r{len(item['failed_attempts'])}"
            item.pop("request_id", None)
            item.pop("name")
        elif item.get("name") or (item.get("request_id") and action != "resume"):
            continue
        try:
            config = export_config(ee, record["spec"], item)
            if not item.get("request_id"):
                item["request_id"] = ee.data.newTaskId()[0]
            # If the response is lost, resume uses the same server-side request ID.
            item["state"] = "SUBMITTING"
            write_json(path, record)
            response = ee.data.exportImage(item["request_id"], config)
            item["name"] = operation_name(record["project"], response.get("name"))
            item["state"] = "SUBMITTED"
            submitted.append(item["name"])
            write_json(path, record)
        except Exception as exc:
            return {"ok": False, "submitted": submitted, "stopped_at": index, "error": diagnose(exc)}
    return {"submitted": submitted, "unsubmitted": sum(not i.get("name") for i in record["items"])}


def read_job(path, project, account, record=None):
    if record is None:
        record = json.loads(path.read_text(encoding="utf8"))
    require(record["project"] == project and record["account"] == account
            and record["job"] == path.stem, "Job project, identity or ID mismatch.")
    actual = plan(project, record["spec"], account)
    require(record["job"] == actual["job"] and len(record["items"]) == len(actual["items"]),
            "The saved export specification changed.")
    for item, expected in zip(record["items"], actual["items"]):
        require(item["image"] == expected["image"] and re.fullmatch(
            expected["prefix"] + r"(?:_r\d+)?", item["prefix"]), "Invalid saved export item.")
    return record


def downloads(project, account, action, p, apply, connect):
    if action == "advise":
        from gee_delivery import advise
        return advise(p)
    if action == "points":
        from gee_points import points
        return points(project, account, p, apply, connect)
    if action == "direct":
        from gee_direct import direct
        return direct(project, account, p, apply, connect)
    folder = directory(project) / "jobs"
    if action == "jobs":
        from gee_files import location
        jobs = []
        unreadable = 0
        for path in sorted(folder.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True):
            try:
                data = json.loads(path.read_text(encoding="utf8"))
                if data.get("account") != account or data.get("project") != project:
                    continue
                data = read_job(path, project, account, data)
                jobs.append({"job": path.stem, "images": len(data["items"]),
                             "submitted": sum(bool(i.get("name")) for i in data["items"]),
                             "manifests": sum((location(data) / (i["prefix"] + ".json")).is_file() for i in data["items"]),
                             "folder": data["spec"]["folder"]})
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                unreadable += 1
        return {"source": "local_ledger", "jobs": jobs, "unreadable": unreadable}
    if action in ("plan", "submit"):
        require(set(p) <= {"pattern", "images", "start_year", "end_year", "bbox", "scale", "bands",
                           "folder", "crs", "file_dimensions", "max_pixels", "limit"},
                "Unsupported export argument. Check the plan before submitting.")
        require("pattern" in p or not ({"start_year", "end_year"} & set(p)), "A year range requires a pattern.")
        record = plan(project, p, account)
        job = record["job"]
    else:
        job = p.get("job")
        require(isinstance(job, str) and re.fullmatch("[0-9a-f]{20}", job), "Use a saved job ID.")
    path = folder / (job + ".json")
    if path.is_file():
        record = read_job(path, project, account)
    else:
        require(action in ("plan", "submit"), "Job not found in this project's local ledger.")
    if action == "status":
        data = connect()[0].data
        return {"job": job, "tasks": [operation(data.getOperation(operation_name(project, i["name"])))
                if i.get("name") else {"description": i["prefix"], "state": i["state"]} for i in record["items"]]}
    if action == "handoff":
        from gee_files import handoff
        return handoff(record)
    limit = integer(p.get("limit", 3), 1, 10)
    selected = None
    if action in ("fetch", "mosaic", "resume", "retry"):
        allowed = {"job", "index"} if action in ("fetch", "mosaic") else {"job", "index", "limit"}
        require(set(p) <= allowed, "Specify a saved job and an optional zero-based index.")
        if "index" in p or action in ("fetch", "mosaic"):
            selected = integer(p.get("index", 0), 0, len(record["items"])-1)
    if action == "plan" or not apply:
        result = {"preview": True, "limit": limit, "selected_index": selected, **record}
        if action in ("plan", "submit"):
            from gee_delivery import advise
            spec = record["spec"]
            result["delivery"] = advise({"goal": "pixels", "bbox": spec["bbox"], "scale": spec["scale"],
                                         "image_count": len(spec["images"]), "band_count": len(spec["bands"]) or None})
            result["delivery"]["route"] = "drive"
            result["delivery"].pop("suggested_transport", None)
            result["delivery"]["checks"] = ["Check queue and quota before submitting. Inspect one output before the next batch."]
        if action in ("fetch", "mosaic"):
            from gee_files import location
            result["output_directory"] = str(location(record))
        return result
    with job_lock(path):
        if path.is_file():
            require(action != "submit", "Job already exists. Inspect status and use resume for unsubmitted items.")
            record = read_job(path, project, account)
        if action in ("submit", "resume", "retry"):
            return {"job": job, **launch(connect()[0], record, path, action, limit, selected)}
        from gee_files import retrieve
        return {"job": job, **retrieve(record, p, action, connect)}
