'''Download Earth Engine GeoTIFFs from Drive with integrity and grid checks.'''
from __future__ import annotations

import hashlib
import json
import os
import re

import easygee_project as settings
from gee_common import directory, integer, operation_name, require, write_json
from gee_tasks import operation

DRIVE = "https://www.googleapis.com/drive/v3/files"


def drive_list(session, query):
    params = {"q": "trashed=false and " + query, "pageSize": 1000,
              "fields": "nextPageToken,incompleteSearch,files(id,name,size,md5Checksum,mimeType)"}
    while True:
        response = session.get(DRIVE, params=params, timeout=45)
        response.raise_for_status()
        payload = response.json()
        require(not payload.get("incompleteSearch"), "Drive returned an incomplete search. Try again.")
        yield from payload.get("files", [])
        if not payload.get("nextPageToken"):
            return
        params["pageToken"] = payload["nextPageToken"]


def drive_id(value):
    require(isinstance(value, str) and re.fullmatch("[a-zA-Z0-9_-]+", value), "Invalid Drive file ID.")
    return value


def shard_name(prefix, name):
    return isinstance(name, str) and re.fullmatch(
        re.escape(prefix) + r"(?:-\d+-\d+)?\.tif(?:f)?", name, re.IGNORECASE)


def drive_files(session, folder, prefix):
    folders = list(drive_list(session, f"name='{folder}' and mimeType='application/vnd.google-apps.folder'"))
    require(len(folders) == 1, "Drive folder missing or ambiguous. Check folder names and the selected identity.")
    parent = drive_id(folders[0]["id"])
    rows = [f for f in drive_list(session, f"'{parent}' in parents and name contains '{prefix}'")
            if shard_name(prefix, f["name"])]
    require(rows, "No matching GeoTIFFs in Drive yet. Check task status and Drive access.")
    require(len({r["name"].lower() for r in rows}) == len(rows), "Duplicate Drive filenames. Review before fetching.")
    return sorted(rows, key=lambda r: r["name"])


def md5(path):
    digest = hashlib.md5()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verified(path, row):
    return (path.is_file() and not path.is_symlink() and path.stat().st_size == int(row["size"])
            and md5(path) == row["md5Checksum"])


def download_one(session, row, folder):
    checksum = row.get("md5Checksum", "")
    require(re.fullmatch("[a-f0-9]{32}", checksum) and int(row.get("size", 0)) > 0,
            "Drive did not return size and MD5. Cannot verify the file.")
    target = folder / row["name"]
    partial = target.with_suffix("." + checksum + ".part")
    require(not partial.is_symlink() and not target.is_symlink(), "Refusing a symlink as download destination.")
    if target.exists():
        require(verified(target, row), "An existing local file differs from Drive. Move it before retrying.")
        return "verified"
    size = int(row["size"])
    start = partial.stat().st_size if partial.exists() else 0
    if start >= size:
        if verified(partial, row):
            os.replace(partial, target)
            return "verified"
        start = 0
    headers = {"Accept-Encoding": "identity"}
    if start:
        headers["Range"] = f"bytes={start}-"
    url = DRIVE + "/" + drive_id(row["id"])
    with session.get(url, params={"alt": "media"}, headers=headers, stream=True, timeout=90) as response:
        response.raise_for_status()
        if response.status_code == 206:
            require(response.headers.get("Content-Range") == f"bytes {start}-{size-1}/{size}",
                    "Drive returned a different byte range. Retry the download.")
        else:
            require(response.status_code == 200, "Unexpected download response.")
            start = 0
        with partial.open("ab" if start else "wb") as stream:
            for chunk in response.iter_content(1024 * 1024):
                stream.write(chunk)
    require(verified(partial, row), "File verification failed. Kept the partial download for recovery.")
    os.replace(partial, target)
    return "downloaded"


def has_matching_color(src, base):
    # Palette rasters require their original class table to be propagated.
    return src.colorinterp == base.colorinterp and not any(c.name == "palette" for c in src.colorinterp)


def mosaic(files, target):
    '''Copy aligned shards into a tiled GeoTIFF without a full-size memory buffer.'''
    from contextlib import ExitStack
    import rasterio
    from rasterio.windows import Window
    require(len(files) >= 2, "This image needs at least two downloaded shards for a mosaic.")
    require(not target.exists() and not target.is_symlink(), "Mosaic already exists.")
    with ExitStack() as stack:
        sources = [stack.enter_context(rasterio.open(f)) for f in files]
        base = sources[0]
        windows = []
        for src in sources:
            require(all(rasterio.enums.MaskFlags.all_valid in flags or rasterio.enums.MaskFlags.nodata in flags
                        for flags in src.mask_flag_enums),
                    "Shards use separate masks. Preserve them with a mask-aware GIS mosaic.")
        for src in sources:
            t = src.transform
            require(src.crs and src.crs == base.crs and src.dtypes == base.dtypes
                    and src.scales == base.scales and src.offsets == base.offsets
                    and src.descriptions == base.descriptions and has_matching_color(src, base)
                    and str(src.nodatavals) == str(base.nodatavals) and t.a > 0 and t.e < 0
                    and not t.b and not t.d and t.a == base.transform.a and t.e == base.transform.e,
                    "Incompatible raster properties. Keep the shards separate.")
            x, y = (~base.transform) * (t.c, t.f)
            require(abs(x-round(x)) < 1e-5 and abs(y-round(y)) < 1e-5, "Incompatible pixel grids.")
            win = Window(round(x), round(y), src.width, src.height)
            require(not any(rasterio.windows.intersect(win, other) for other in windows), "Shards overlap.")
            windows.append(win)
        union = rasterio.windows.union(windows)
        require(sum(w.width * w.height for w in windows) == union.width * union.height,
                "Missing shards. Cannot create a complete rectangle.")
        profile = base.profile.copy()
        profile.update(width=union.width, height=union.height, transform=base.window_transform(union),
                       tiled=True, blockxsize=256, blockysize=256, compress="deflate", BIGTIFF="IF_SAFER")
        tmp = target.with_suffix(".part.tif")
        require(not tmp.is_symlink(), "Invalid temporary raster path.")
        with rasterio.open(tmp, "w", **profile) as out:
            out.descriptions = base.descriptions
            out.colorinterp = base.colorinterp
            out.scales, out.offsets = base.scales, base.offsets
            for src, position in zip(sources, windows):
                for _, block in src.block_windows(1):
                    dest = Window(block.col_off + position.col_off - union.col_off,
                                  block.row_off + position.row_off - union.row_off, block.width, block.height)
                    out.write(src.read(window=block), window=dest)
    os.replace(tmp, target)


def location(record):
    base = settings.export_root() or (directory(record["project"]) / "downloads")
    return base / record["job"]


def local_files(folder, prefix):
    manifest = folder / (prefix + ".json")
    if not manifest.is_file():
        return []
    rows = json.loads(manifest.read_text(encoding="utf8"))["files"]
    paths = []
    for row in rows:
        require(shard_name(prefix, row["name"]) and verified(folder / row["name"], row),
                "Local manifest or shard no longer matches. Check the download.")
        paths.append(folder / row["name"])
    return paths


def retrieve(record, p, action, connect):
    index = integer(p.get("index", 0), 0, len(record["items"]) - 1)
    item = record["items"][index]
    prefix = item["prefix"]
    folder = location(record)
    if action == "mosaic":
        output = folder / (prefix + "_mosaic.tif")
        mosaic(local_files(folder, prefix), output)
        return {"mosaic": str(output), "md5": md5(output)}
    from google.auth.transport.requests import AuthorizedSession
    name = operation_name(record["project"], item.get("name"))
    ee, credentials = connect()
    task = operation(ee.data.getOperation(name))
    require(task["state"] == "SUCCEEDED", "Wait for a successful operation before downloading.")
    folder.mkdir(parents=True, exist_ok=True)
    with AuthorizedSession(credentials) as session:
        rows = drive_files(session, record["spec"]["folder"], prefix)
        states = [download_one(session, row, folder) for row in rows]
    manifest = folder / (prefix + ".json")
    write_json(manifest, {"operation": name, "image": item["image"], "spec": record["spec"], "files": rows})
    return {"manifest": str(manifest), "verified_files": len(states), "downloaded": states.count("downloaded"),
            "scope": "All matching files returned by Drive. The export may have additional files not yet indexed."}


def handoff(record):
    folder = location(record)
    rows = []
    for item in record["items"]:
        files = local_files(folder, item["prefix"])
        rows.append({"image": item["image"], "operation": item.get("name"),
                     "verified_geotiffs": [str(path) for path in files]})
    return {"job": record["job"], "spec": record["spec"], "items": rows,
            "open_with": {"GeoTIFF": ["QGIS", "GDAL", "rasterio"], "image": ["ee.Image", "geemap"]}}
