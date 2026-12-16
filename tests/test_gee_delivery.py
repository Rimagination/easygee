'''Delivery choices and pixel preservation. No credentials or live EE calls.'''
from __future__ import annotations

import copy
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "easygee" / "scripts"))
import gee_direct
import gee_ops
from gee_common import InputError
from gee_delivery import advise


@pytest.mark.parametrize("goal,route", [("preview", "map"), ("samples", "table"), ("table", "table"),
                                        ("reuse", "asset"), ("pixels", "direct_preview")])
def test_minimum_output_needs_no_project_or_cloud(monkeypatch, goal, route):
    monkeypatch.setattr(gee_ops, "initialize", Mock(side_effect=AssertionError))
    monkeypatch.setattr(gee_ops.settings, "resolve_project", Mock(side_effect=AssertionError))
    result = gee_ops.run("download", {"action": "advise", "params": {"goal": goal, "priority": "quota"}})
    assert result["offline"] and result["route"] == route and not result["changes"]
    assert result["estimated_transfer_mib"] is None and result["estimated_eecu_hours"] is None
    assert advise({"goal": goal, "reuse_verified": True})["route"] == "reuse"


def test_distinct_transfer_and_compute_budgets():
    p = {"pixels_per_image": 1024**2, "band_count": 2, "source_band_count": 6, "bytes_per_sample": 2,
         "image_count": 5, "budget_mib": 10, "remaining_eecu_hours": 3}
    result = advise(p)
    assert result["uncompressed_mib"] == 20 and result["fraction_of_samples_requested"] == 1/3
    assert result["estimated_transfer_mib"] is None and result["estimated_eecu_hours"] is None
    assert result["warnings"] and result["route"] == "drive"
    measured = advise({**p, "pilot_bytes": 1024**2, "pilot_eecu_seconds": 3600})
    assert measured["estimated_transfer_mib"] == 5 and measured["estimated_eecu_hours"] == 5
    assert measured["hold"] and "remaining_eecu_hours" in measured["warnings"][0]
    assert advise({"remaining_eecu_hours": 0})["hold"]
    assert advise({"goal": "pixels", "priority": "transfer", "budget_mib": 0})["hold"]
    assert advise({"bbox": [100, 20, 101, 21], "scale": 30, "band_count": 2})["grid_basis"].startswith("approximate")


@pytest.fixture
def example(monkeypatch, tmp_path):
    pytest.importorskip("rasterio")
    import numpy as np
    monkeypatch.setenv("EASYGEE_EXPORT_DIR", str(tmp_path))
    monkeypatch.setattr(gee_direct, "MAX_SIDE", 3)
    grid = {"crsCode": "EPSG:4326", "dimensions": {"width": 10, "height": 10},
            "affineTransform": {"scaleX": 0.1, "scaleY": -0.1, "translateX": 100, "translateY": 21}}
    meta = {"type": "IMAGE", "updateTime": "2026-04-01T00:00:00Z", "bands": [
        {"id": "red", "grid": grid, "dataType": {"precision": "INT", "range": {"max": 65535}}},
        {"id": "temp", "grid": copy.deepcopy(grid), "dataType": {"precision": "FLOAT"}}]}
    args = {"project": "demo-project", "action": "direct", "params": {
        "image": "DEMO/one", "bands": ["red", "temp"], "bbox": [100.1, 20.5, 100.6, 20.9]}}
    ee = Mock()
    ee.data.getAsset.return_value = meta
    monkeypatch.setattr(gee_ops, "initialize", Mock(return_value=(ee, None)))

    def load(request):
        assert request["fileFormat"] == "NUMPY_NDARRAY"
        grid = request["grid"]
        t, dims = grid["affineTransform"], grid["dimensions"]
        x, y = round((t["translateX"] - 100.1)*10), round((20.9 - t["translateY"])*10)
        yy, xx = np.indices((dims["height"], dims["width"]))
        values = (yy+y)*5 + xx+x
        result = np.zeros(values.shape, dtype=[("d0", "u2"), ("d1", "f4"), ("v0", "u1")])
        result["d0"] = values
        result["d1"] = values / 7.0 - 1
        result["v0"] = (values % 3 != 1).astype("uint8") + 2*(values % 2)
        return result

    ee.data.computePixels.side_effect = load
    return args, ee, load


def test_native_preview_is_metadata_only_and_falls_back_before_pixels(example, monkeypatch, tmp_path):
    args, ee, _ = example
    result = gee_ops.run("download", args)
    spec = result["spec"]
    assert result["preview"] and spec["tile_count"] == 4
    assert (spec["width"], spec["height"]) == (5, 4)
    assert spec["estimated_sample_bytes"] == 120 and spec["estimated_uncompressed_bytes"] == 140
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(gee_direct, "DIRECT_BYTES", 130)
    assert gee_ops.run("download", args)["spec"]["recommended"] == "drive"
    with pytest.raises(InputError, match="Drive"):
        gee_ops.run("download", {**args, "apply": True})
    ee.data.computePixels.assert_not_called()


def test_resume_verify_valid_zero_and_distinct_masks(example):
    import numpy as np
    import rasterio

    args, ee, load = example
    args["apply"] = True

    def interrupt(request):
        if ee.data.computePixels.call_count == 2:
            raise TimeoutError()
        return load(request)

    ee.data.computePixels.side_effect = interrupt
    with pytest.raises(TimeoutError):
        gee_ops.run("download", args)
    ee.data.computePixels.side_effect = load
    result = gee_ops.run("download", args)
    assert (result["downloaded_tiles"], result["reused_tiles"]) == (3, 1)
    values = np.arange(20).reshape(4, 5)
    red, temp = result["verified_geotiffs"]
    with rasterio.open(red) as src:
        assert src.transform.c == pytest.approx(100.1) and src.transform.f == pytest.approx(20.9)
        np.testing.assert_array_equal(src.read(1), values)
        np.testing.assert_array_equal(src.read_masks(1) > 0, values % 3 != 1)
        assert src.read(1, masked=True)[0, 0] == 0
    with rasterio.open(temp) as src:
        np.testing.assert_array_equal(src.read(1), (values / 7.0 - 1).astype("float32"))
        np.testing.assert_array_equal(src.read_masks(1) > 0, values % 2)
    ee.data.computePixels.reset_mock()
    assert gee_ops.run("download", args)["downloaded_tiles"] == 0
    Path(red).write_bytes(b"changed")
    with pytest.raises(InputError, match="manifest"):
        gee_ops.run("download", args)
    ee.data.computePixels.assert_not_called()


def test_refuse_grid_change_or_unrequested_scale(example):
    args, ee, _ = example
    with pytest.raises(InputError):
        gee_ops.run("download", {**args, "params": {**args["params"], "scale": 90}})
    with pytest.raises(InputError):
        gee_ops.run("download", {**args, "params": {**args["params"], "bbox": [99, 20, 100.5, 20.9]}})
    ee.data.getAsset.return_value["bands"][1]["grid"]["affineTransform"]["scaleX"] = 0.2
    with pytest.raises(InputError, match="different grids"):
        gee_ops.run("download", args)
    ee.data.computePixels.assert_not_called()


def test_changed_image_during_transfer_never_publishes(example, tmp_path):
    args, ee, _ = example
    original = ee.data.getAsset.return_value
    ee.data.getAsset.side_effect = [original, {**original, "updateTime": "later"}]
    with pytest.raises(InputError, match="changed"):
        gee_ops.run("download", {**args, "apply": True})
    assert not list(tmp_path.rglob("*.tif"))


def test_point_preview_offline_no_coordinates_echoed(monkeypatch):
    monkeypatch.setattr(gee_ops, "initialize", Mock(side_effect=AssertionError))
    args = {"project": "demo-project", "action": "points", "params": {
        "image": "DEMO/one", "bands": ["red"], "points": [[111.12345, 20], [111.12345, 20], [115, 30]]}}
    summary = gee_ops.run("download", args)
    assert summary["rows"] == 3 and summary["unique_points"] == 2 and "111.12345" not in str(summary)
    args["params"]["points"] = [[10, 95]]
    with pytest.raises(InputError):
        gee_ops.run("download", {**args, "apply": True})


def test_point_extraction_keeps_order_duplicates_and_masked_zeros(tmp_path, monkeypatch):
    import csv
    monkeypatch.setenv("EASYGEE_EXPORT_DIR", str(tmp_path))
    ee = Mock()
    monkeypatch.setattr(gee_ops, "initialize", Mock(return_value=(ee, None)))
    ee.data.getAsset.return_value = {"type": "IMAGE", "updateTime": "stamp",
                                    "bands": [{"id": name, "grid": {"crsCode": "EPSG:4326"}} for name in ("a", "b")]}
    args = {"project": "demo-project", "action": "points", "apply": True, "params": {
        "image": "DEMO/one", "bands": ["a","b"], "points": [[0,1],[0,1],[1,1]]}}
    ee.data.computeFeatures.side_effect = [
        {"features": [{"properties": {"row_id": 1, "v0": 2, "d0": 100, "d1": -1}}], "nextPageToken": "next"},
        {"features": [{"properties": {"row_id": 0, "v0": 1, "d0": 0, "d1": 42}}]}]
    result = gee_ops.run("download", args)
    rows = list(csv.reader(Path(result["csv"]).read_text().splitlines()))
    assert [row[3:] for row in rows[1:]] == [["0",""],["0",""],["","-1"]]
    assert gee_ops.run("download", args)["reused"]
    assert ee.data.computeFeatures.call_count == 2
    assert ee.data.computeFeatures.call_args.kwargs == {}
    assert ee.data.computeFeatures.call_args.args[0]["pageToken"] == "next"
    assert ee.Feature.call_count == 2


def test_missing_sample_rows_are_rejected():
    import gee_points
    ee = Mock()
    ee.data.computeFeatures.return_value = {"features": []}
    with pytest.raises(InputError, match="Missing sample"):
        gee_points.fetch_values(ee, None, 3, 1)


def test_zip_transport_keeps_grid_masks_and_reuses_results_across_transports(monkeypatch, example):
    import io
    import zipfile
    import numpy as np
    import rasterio
    from rasterio.io import MemoryFile

    args, ee, load = example
    args["params"]["transport"] = "zip"
    archives = []

    def local_zip(image, grid, expected):
        t = grid["affineTransform"]
        tile = load({"fileFormat": "NUMPY_NDARRAY", "grid": grid})
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for field in expected:
                arr = tile[field]
                with MemoryFile() as mem:
                    with mem.open(driver="GTiff", width=arr.shape[1], height=arr.shape[0], count=1,
                                  crs=grid["crsCode"], dtype=arr.dtype,
                                  transform=rasterio.Affine(t["scaleX"], 0, t["translateX"], 0,
                                                             t["scaleY"], t["translateY"])) as dst:
                        dst.write(arr, 1)
                    archive.writestr(f"eg.{field}.tif", mem.read())
        raw = data.getvalue()
        archives.append((raw,grid))
        return gee_direct._unpack_zip(raw, grid, expected), len(raw)

    monkeypatch.setattr(gee_direct, "_zipped_tile", local_zip)
    args["apply"] = True
    result = gee_ops.run("download", args)
    assert result["zip_payload_bytes_this_run"] == sum(len(raw) for raw, _ in archives)
    with rasterio.open(result["verified_geotiffs"][0]) as src:
        np.testing.assert_array_equal(src.read(1), np.arange(20).reshape(4, 5))
        assert src.read_masks(1)[0].tolist() == [255,0,255,255,0]
    args["params"]["transport"] = "array"
    assert gee_ops.run("download", args)["reused_tiles"] == 4
    ee.data.computePixels.assert_not_called()
    raw, grid = archives[0]
    with pytest.raises(InputError, match="members"):
        gee_direct._unpack_zip(raw, grid, ["extra"])
    wrong = copy.deepcopy(grid)
    wrong["affineTransform"]["translateX"] += .01
    with pytest.raises(InputError, match="grid"):
        gee_direct._unpack_zip(raw, wrong, ["d0","d1","v0"])


def test_auto_transport_is_a_local_choice_without_a_pixel_request(example, monkeypatch):
    args, ee, _ = example
    monkeypatch.setattr(gee_direct, "MAX_SIDE", 4096)
    grid = {"crsCode": "EPSG:4326", "dimensions": {"width": 1000, "height": 1000},
            "affineTransform": {"scaleX": 0.001, "scaleY": -0.001, "translateX": 100, "translateY": 21}}
    for band in ee.data.getAsset.return_value["bands"]:
        band["grid"] = grid
    assert gee_ops.run("download", args)["transport"] == "zip"
    args["params"]["transport"] = "array"
    assert gee_ops.run("download", args)["transport"] == "array"
    ee.data.computePixels.assert_not_called()
