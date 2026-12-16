'''Download selected native EE image bands without Drive or quantization.'''
from __future__ import annotations

import hashlib
import json
import math
import os
import re

import easygee_project as settings
from gee_common import asset_id, directory, numeric, require, write_json

# Local guardrails, not account quotas. computePixels caps the uncompressed response at 48 MB.
TILE_BYTES = 24 * 1024**2
DIRECT_BYTES = 256 * 1024**2
MAX_TILES = 32
MAX_SIDE = 4096


def _band_bytes(band):
    dtype = band.get("dataType", {})
    require(not dtype.get("dimensionsCount"), "Array bands need a separate EE export.")
    precision = dtype.get("precision")
    if precision in ("FLOAT", "DOUBLE"):
        return 4 if precision == "FLOAT" else 8
    require(precision == "INT", "Unknown band precision. Use a batch export.")
    limits = dtype.get("range", {})
    lo, hi = limits.get("min", 0), limits.get("max")
    if numeric(lo) and numeric(hi):
        for size in (1, 2, 4):
            high = 2 ** (8 * size - int(lo < 0))
            if -high <= lo <= hi < high:
                return size
    return 8


def _window(grid, bbox):
    from rasterio.warp import transform_bounds
    crs = grid.get("crsCode", "")
    dims, t = grid.get("dimensions", {}), grid.get("affineTransform", {})
    sx, sy = t.get("scaleX"), t.get("scaleY")
    ox, oy = t.get("translateX", 0), t.get("translateY", 0)
    width, height = dims.get("width", 0), dims.get("height", 0)
    require(re.fullmatch(r"EPSG:\d+", crs) and numeric(sx) and numeric(sy) and sx > 0 > sy
            and width > 0 and height > 0 and not t.get("shearX") and not t.get("shearY"),
            "Direct downloads need a north-up EPSG grid with dimensions. Use Drive for this asset.")
    left, bottom, right, top = transform_bounds("EPSG:4326", crs, *bbox, densify_pts=41)
    require(all(numeric(n) for n in (left, bottom, right, top)) and left < right and bottom < top,
            "The area does not transform to a single rectangle on this grid.")
    # Snap outwards to native cell edges, tolerating projection roundoff at integer indices.
    x0 = math.floor((left - ox) / sx + 1e-8)
    y0 = math.floor((top - oy) / sy + 1e-8)
    x1 = math.ceil((right - ox) / sx - 1e-8)
    y1 = math.ceil((bottom - oy) / sy - 1e-8)
    require(0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height,
            "The requested envelope is outside or only partly covered by this image grid. Check the bounds.")
    return {"crs": crs, "transform": [sx, 0, ox + x0*sx, 0, sy, oy + y0*sy],
            "width": x1 - x0, "height": y1 - y0}


def validate_bands(p):
    asset_id(p["image"])
    bands = p["bands"]
    require(isinstance(bands, list) and 1 <= len(bands) <= 32 and all(
        isinstance(b, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,100}", b) for b in bands)
        and len(set(bands)) == len(bands), "Specify 1–32 distinct band names.")


def validate(p):
    require(set(p) == {"image", "bands", "bbox"}, "Direct takes image, bands and bbox only. Use Drive to change scale or CRS.")
    validate_bands(p)
    box = p["bbox"]
    require(isinstance(box, list) and len(box) == 4 and all(numeric(n) for n in box)
            and -180 <= box[0] < box[2] <= 180 and -90 <= box[1] < box[3] <= 90,
            "Use [west,south,east,north] in degrees. Split boxes crossing the dateline.")


def describe(asset, p):
    require(asset.get("type") == "IMAGE", "Use one concrete image ID for direct download.")
    by_id = {b["id"]: b for b in asset.get("bands", [])}
    require(all(b in by_id for b in p["bands"]), "Check selected bands against the image metadata.")
    selected = [by_id[b] for b in p["bands"]]
    grid = selected[0].get("grid")
    require(grid and all(b.get("grid") == grid for b in selected),
            "Bands use different grids. Request each native resolution separately or choose a Drive resampling grid.")
    window = _window(grid, p["bbox"])
    width, height = window["width"], window["height"]
    # Pack one binary validity bit per band. No valid sample value is reserved for nodata.
    sample_bytes = sum(_band_bytes(b) for b in selected)
    per_pixel = sample_bytes + math.ceil(len(selected) / 8)
    side = min(MAX_SIDE, math.isqrt(TILE_BYTES // per_pixel))
    # Favor strips for narrow areas, without exceeding the per-request budget.
    tw = min(width, MAX_SIDE, TILE_BYTES // (per_pixel * min(height, side)))
    th = min(height, MAX_SIDE, TILE_BYTES // (per_pixel * tw))
    count = math.ceil(width/tw) * math.ceil(height/th)
    raw = width * height * per_pixel
    eligible = count <= MAX_TILES and raw <= DIRECT_BYTES
    return {**p, **window, "revision": asset.get("updateTime") or asset.get("version"),
            "tile_width": tw, "tile_height": th, "tile_count": count,
            "estimated_sample_bytes": width * height * sample_bytes,
            "estimated_uncompressed_bytes": raw, "recommended": "direct" if eligible else "drive",
            "scope": "Native grid envelope. Per-band masks preserve validity (>0), not fractional opacity."}


def expression(ee, spec):
    source = ee.Image(spec["image"]).select(spec["bands"])
    count = len(spec["bands"])
    image = source.rename([f"d{i}" for i in range(count)])
    valid = source.mask().gt(0).unmask(0, False)
    for first in range(0, count, 8):
        bits = valid.select([first])
        for i in range(first + 1, min(first + 8, count)):
            bits = bits.add(valid.select([i]).multiply(1 << (i-first)))
        image = image.addBands(bits.toUint8().rename(f"v{first//8}"))
    return image


def tiles(spec):
    sx, _, ox, _, sy, oy = spec["transform"]
    for y in range(0, spec["height"], spec["tile_height"]):
        for x in range(0, spec["width"], spec["tile_width"]):
            w = min(spec["tile_width"], spec["width"] - x)
            h = min(spec["tile_height"], spec["height"] - y)
            grid = {"crsCode": spec["crs"], "dimensions": {"width": w, "height": h},
                    "affineTransform": {"scaleX": sx, "scaleY": sy, "translateX": ox+x*sx,
                                        "translateY": oy+y*sy}}
            yield (x, y, w, h), grid


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024**2), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _unpack_zip(payload, grid, expected):
    """Read only the expected TIFF members in memory, verifying the native grid."""
    import io
    import zipfile
    import numpy as np
    import rasterio
    from rasterio.io import MemoryFile

    dims, t = grid["dimensions"], grid["affineTransform"]
    transform = rasterio.Affine(t["scaleX"], 0, t["translateX"], 0, t["scaleY"], t["translateY"])
    members = {f"eg.{field}.tif": field for field in expected}
    fields = {}
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        require(len(archive.infolist()) == len(members) and set(archive.namelist()) == set(members)
                and sum(item.file_size for item in archive.infolist()) <= 64 * 1024**2,
                "Unexpected members or sizes in EE response.")
        for name, field in members.items():
            with MemoryFile(archive.read(name)) as mem, mem.open() as src:
                require(src.count == 1 and (src.width, src.height) == (dims["width"], dims["height"])
                        and src.crs == rasterio.crs.CRS.from_string(grid["crsCode"])
                        and src.transform.almost_equals(transform, precision=1e-9),
                        "EE returned a different pixel grid. No output published.")
                fields[field] = src.read(1)
    tile = np.empty((dims["height"], dims["width"]), dtype=[(k, v.dtype) for k, v in fields.items()])
    for field, values in fields.items():
        tile[field] = values
    return tile


def _zipped_tile(image, grid, expected):
    from urllib.parse import urlsplit
    import requests
    t, dims = grid["affineTransform"], grid["dimensions"]
    params = {"name": "eg", "crs": grid["crsCode"], "dimensions": [dims["width"], dims["height"]],
              "crs_transform": [t["scaleX"], 0, t["translateX"], 0, t["scaleY"], t["translateY"]],
              "filePerBand": True}
    url = image.getDownloadURL(params)
    parsed = urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname in ("earthengine.googleapis.com",
            "earthengine-highvolume.googleapis.com"), "Unexpected Earth Engine download host.")
    with requests.get(url, headers={"Accept-Encoding": "identity"}, timeout=90, stream=True,
                      allow_redirects=False) as response:
        response.raise_for_status()
        require(response.status_code == 200, "Unexpected EE download response.")
        payload = bytearray()
        for chunk in response.iter_content(1024**2):
            payload.extend(chunk)
            require(len(payload) <= 64 * 1024**2, "EE response exceeded the tile download limit.")
    return _unpack_zip(payload, grid, expected), len(payload)


def _fetch(ee, spec, scratch, transport):
    import numpy as np
    scratch.mkdir(parents=True, exist_ok=True)
    state = scratch / "tiles.json"
    known = json.loads(state.read_text(encoding="utf8")) if state.exists() else {}
    # Resume with the original transport. EE can widen signed bytes in TIFF containers.
    transport = known.setdefault("transport", transport)
    count = len(spec["bands"])
    expected = [f"d{i}" for i in range(count)] + [f"v{i}" for i in range(math.ceil(count / 8))]
    image = None
    downloaded = 0
    zip_bytes = 0
    for n, ((_, _, w, h), grid) in enumerate(tiles(spec)):
        path = scratch / f"{n}.npy"
        if path.is_file() and known.get(path.name) == checksum(path):
            continue
        if image is None:
            image = expression(ee, spec)
        if transport == "zip":
            tile, size = _zipped_tile(image, grid, expected)
            zip_bytes += size
        else:
            tile = ee.data.computePixels({"expression": image, "fileFormat": "NUMPY_NDARRAY", "grid": grid})
        require(tile.shape == (h, w) and set(tile.dtype.names or ()) == set(expected)
                and all(tile[k].dtype.kind in "iuf" for k in expected)
                and all(tile[k].dtype == np.uint8 for k in expected if k.startswith("v")),
                "Unexpected pixel response. No final GeoTIFF was created.")
        tmp = path.with_suffix(".tmp")
        require(not tmp.is_symlink(), "Invalid temporary tile.")
        with tmp.open("wb") as stream:
            np.save(stream, tile, allow_pickle=False)
        os.replace(tmp, path)
        known[path.name] = checksum(path)
        write_json(state, known)
        downloaded += 1
    return downloaded, transport, zip_bytes


def _assemble(spec, scratch, staging):
    import numpy as np
    import rasterio
    from rasterio.windows import Window
    from contextlib import ExitStack
    staging.mkdir(parents=True, exist_ok=True)
    transform = rasterio.Affine(*spec["transform"])
    files = [staging / f"band_{i+1:02d}.tif" for i in range(len(spec["bands"]))]
    with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True), ExitStack() as stack:
        outputs = []
        for n, (window, _) in enumerate(tiles(spec)):
            tile = np.load(scratch / f"{n}.npy", allow_pickle=False)
            for i, (band, path) in enumerate(zip(spec["bands"], files)):
                data = tile[f"d{i}"]
                mask = ((tile[f"v{i//8}"] >> (i % 8)) & 1) * 255
                if n == 0:
                    require(not path.is_symlink(), "Invalid output path.")
                    dst = stack.enter_context(rasterio.open(
                        path, "w", driver="GTiff", width=spec["width"], height=spec["height"],
                        count=1, dtype=data.dtype, crs=spec["crs"], transform=transform, tiled=True,
                        blockxsize=256, blockysize=256, compress="deflate"))
                    dst.set_band_description(1, band)
                    outputs.append(dst)
                dst = outputs[i]
                require(np.dtype(dst.dtypes[0]) == data.dtype, "Tile data type changed. Check asset revision.")
                dst.write(data, 1, window=Window(*window))
                dst.write_mask(mask, window=Window(*window))
    # Reopen the written files, including masks, and compare each window against the original response.
    with ExitStack() as stack:
        sources = [stack.enter_context(rasterio.open(path)) for path in files]
        for n, (window, _) in enumerate(tiles(spec)):
            tile = np.load(scratch / f"{n}.npy", allow_pickle=False)
            for i, src in enumerate(sources):
                mask = ((tile[f"v{i//8}"] >> (i % 8)) & 1) * 255
                require(src.transform == transform and src.crs == rasterio.crs.CRS.from_string(spec["crs"])
                        and src.read(1, window=Window(*window)).tobytes() == tile[f"d{i}"].tobytes()
                        and np.array_equal(src.read_masks(1, window=Window(*window)), mask),
                        "Pixel or mask verification failed. No final files committed.")
    return [{"band": name, "name": path.name, "bytes": path.stat().st_size, "sha256": checksum(path)}
            for name, path in zip(spec["bands"], files)]


def direct(project, account, p, apply, connect):
    from gee_download import job_lock
    p = dict(p)
    transport = p.pop("transport", "auto")
    require(transport in ("auto", "zip", "array"), "Use transport auto, zip or array.")
    validate(p)
    import rasterio  # noqa: F401 - fail before making a cloud request if unavailable
    ee, _ = connect()
    spec = describe(ee.data.getAsset(p["image"]), p)
    if transport == "auto":
        transport = "zip" if spec["estimated_uncompressed_bytes"] >= 512 * 1024 else "array"
    key = json.dumps([project, account, spec], sort_keys=True, allow_nan=False)
    job = hashlib.sha256(key.encode()).hexdigest()[:20]
    root = (settings.export_root() or directory(project) / "downloads") / "direct"
    target, scratch, staging = root / job, root / (job + ".partial"), root / (job + ".building")
    result = {"job": job, "spec": spec, "output_directory": str(target), "transport": transport}
    if not apply:
        result["existing_manifest"] = (target / "manifest.json").is_file()
        result["has_partial_tiles"] = (scratch / "tiles.json").is_file()
        return {"preview": True, **result}
    require(spec["recommended"] == "direct", "Use Drive for this volume. No pixel request was sent.")
    require(spec["revision"], "No asset revision available for safe resumption. Use Drive.")
    with job_lock(target):
        require(not any(path.is_symlink() for path in (scratch, staging, target)), "Invalid download directory.")
        if target.exists():
            manifest = target / "manifest.json"
            require(manifest.is_file(), "An existing directory has no manifest. Check it before retrying.")
            saved = json.loads(manifest.read_text(encoding="utf8"))
            files = saved.get("files", [])
            require(saved.get("spec") == spec and len(files) == len(spec["bands"]) and all(
                f.get("name") == f"band_{i+1:02d}.tif" and (target / f["name"]).is_file()
                and checksum(target / f["name"]) == f.get("sha256") for i, f in enumerate(files)),
                "Existing files differ from the verified manifest. Move them before retrying.")
            downloaded, zip_bytes = 0, 0
            transport = saved.get("transport", "array")
        else:
            downloaded, transport, zip_bytes = _fetch(ee, spec, scratch, transport)
            require(describe(ee.data.getAsset(p["image"]), p) == spec,
                    "The image changed during the transfer. Start a fresh download.")
            files = _assemble(spec, scratch, staging)
            write_json(staging / "manifest.json", {"project": project, "job": job, "spec": spec,
                                                  "transport": transport, "files": files})
            staging.rename(target)
            # Only remove our own successful checkpoints. Leave interrupted jobs resumable.
            for name in ["tiles.json", *(f"{n}.npy" for n in range(spec["tile_count"]))]:
                (scratch / name).unlink(missing_ok=True)
            try:
                scratch.rmdir()
            except OSError:
                pass
    return {**result, "transport": transport, "zip_payload_bytes_this_run": zip_bytes if transport == "zip" else None,
            "downloaded_tiles": downloaded, "reused_tiles": spec["tile_count"]-downloaded,
            "manifest": str(target / "manifest.json"), "verified_geotiffs": [str(target / f["name"]) for f in files]}
