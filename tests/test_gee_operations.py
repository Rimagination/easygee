'''Offline contracts for the Earth Engine adapter. No real account, project or network.'''
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "easygee" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import gee_assets
import gee_catalog
import gee_files
import gee_ops
from gee_common import InputError, diagnose
from route_easygee_interaction import route

PROJECT = "demo-project"
ROOT = "projects/demo-project/assets"
OP = "projects/demo-project/operations/abc"
PLAN = {"pattern": "DEMO/ANNUAL/{year}", "start_year": 2000, "end_year": 2025,
        "bbox": [100, 25, 101, 26], "scale": 30, "bands": ["classification"]}


def call(family, action, apply=False, **params):
    return gee_ops.run(family, dict(project=PROJECT, action=action, params=params, apply=apply))


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    for name in ("EASYGEE_USER_CONFIG_DIR", "EASYGEE_WORKSPACE", "EASYGEE_EXPORT_DIR", "EASYGEE_CACHE_DIR"):
        monkeypatch.setenv(name, str(tmp_path / name))
    ee = Mock()
    monkeypatch.setattr(gee_ops, "initialize", Mock(return_value=(ee, None)))
    return ee


@pytest.mark.parametrize("prompt,expected", [
    ("查看项目资产空间", "gee-assets"), ("取消任务", "gee-tasks"), ("断点续传到本地", "gee-download"),
    ("切换项目", "gee-doctor"), ("配额历史", "quota"), ("核对 Partner 批复", "gee-partner"),
])
def test_routing(prompt, expected):
    assert route(prompt).triggers == [expected]
    assert route(prompt).browser_policy == "defer_and_offer"


def test_unauthorized_calls_and_wrong_project():
    for family, action, params in [
        ("assets", "mkdir", {"target": ROOT + "/demo"}), ("tasks", "cancel", {"name": OP}),
        ("download", "submit", PLAN), ("doctor", "switch", {})]:
        assert call(family, action, **params)["preview"]
        with pytest.raises(InputError):
            gee_ops.run(family, {"action": action, "params": params, "apply": True})
        with pytest.raises(InputError):
            gee_ops.run(family, {"action": action, "project": PROJECT, "params": params}, browser=True)
        with pytest.raises(InputError):
            call(family, action, "false", **params)
    with pytest.raises(InputError):
        call("tasks", "cancel", True, name="projects/unrelated/operations/abc")
    with pytest.raises(InputError):
        call("assets", "move", True, target=ROOT + "/test", source="projects/unrelated/assets/one")
    gee_ops.initialize.assert_not_called()


def test_asset_pages_favorites_and_no_partial_invalid_writes(isolated):
    isolated.data.listAssets.side_effect = [
        {"assets": [{"name": ROOT + "/one", "type": "TABLE"}], "nextPageToken": "b"},
        {"assets": [{"name": ROOT + "/two", "type": "IMAGE"}], "nextPageToken": "c"}]
    result = call("assets", "list", type="IMAGE", query="Two", limit=1)
    assert result["next_page_token"] == "c"
    assert result["assets"][0]["name"].endswith("two")
    assert isolated.data.listAssets.call_args.args[0]["pageToken"] == "b"
    with pytest.raises(InputError):
        call("assets", "mkdir", True, items=[{"target": ROOT + "/first"}, {"target": ROOT + "/../escape"}])
    isolated.data.createFolder.assert_not_called()
    call("assets", "pin", True, target=ROOT + "/favorite")
    assert call("assets", "favorites")["favorites"] == [ROOT + "/favorite"]
    assert not gee_ops.run("assets", {"action": "favorites", "project": "demo-second"})["favorites"]


def test_asset_policy_preserves_roles_and_etag(isolated):
    policy = {"etag": "stamp", "bindings": [{"role": "roles/owner", "members": ["user:owner@example.org"]}]}
    isolated.data.getIamPolicy.return_value = policy
    for member in ("allUsers", "allAuthenticatedUsers", "domain:example.org"):
        with pytest.raises(InputError):
            call("assets", "share_reader", True, target=ROOT + "/a", member=member)
    call("assets", "share_reader", True, target=ROOT + "/a", member="user:reader@example.org")
    sent = isolated.data.setIamPolicy.call_args.args[1]
    assert sent["bindings"][0] == policy["bindings"][0] and sent["etag"] == policy["etag"]
    assert sent["bindings"][1] == {"role": "roles/viewer", "members": ["user:reader@example.org"]}
    assert len(policy["bindings"]) == 1


def test_asset_write_reports_per_item_and_uses_no_overwrite(isolated):
    isolated.data.copyAsset.side_effect = [None, RuntimeError("403 Bearer secret")]
    result = call("assets", "copy", True, items=[
        {"target": ROOT + "/one", "source": "SRC/one"}, {"target": ROOT + "/two", "source": "SRC/two"}])
    assert not result["ok"] and "secret" not in str(result)
    assert [i["state"] for i in result["results"]] == ["completed", "error"]
    assert isolated.data.copyAsset.call_args.kwargs["allowOverwrite"] is False
    isolated.data.newTaskId.return_value = ["ingest"]
    isolated.data.startIngestion.return_value = {"id": "test"}
    assert call("assets", "ingest", True, uri="gs://bucket/t.tif", target=ROOT + "/three")["ok"]
    assert isolated.data.startIngestion.call_args.kwargs["allow_overwrite"] is False


def test_tasks_diagnosis_and_history_are_not_total_quota(isolated):
    rows = [
        {"name": OP, "metadata": {"endTime": "2026-04-01T08:00:00Z", "state": "SUCCEEDED",
                                  "batchEecuUsageSeconds": 3600, "workloadTag": "tile"}},
        {"name": OP + "2", "metadata": {"endTime": "2026-04-03T08:00:00Z", "state": "FAILED"},
         "error": {"message": "Too many pixels, token=secret"}},
        {"name": OP + "3", "metadata": {"state": "RUNNING"}}]
    isolated.data.listOperations.return_value = rows
    result = call("quota", "history", month="2026-04", budget_hours=1)
    assert result["partial"] and result["batch_eecu_hours"] == 1 and result["observed_above_threshold"]
    assert result["workload_hours"] == {"tile": 1}
    assert result["missing_usage"] == result["active"] == 1
    assert call("quota", "history", month="2026-02")["batch_eecu_hours"] is None
    failed = call("tasks", "list", state="FAILED")
    assert failed["tasks"][0]["error"]["code"] == "pixels" and "secret" not in str(failed)
    isolated.data.getOperation.return_value = rows[0]
    with pytest.raises(InputError):
        call("tasks", "cancel", True, name=OP)
    isolated.data.cancelOperation.assert_not_called()
    isolated.data.getOperation.return_value = rows[2]
    assert call("tasks", "cancel", True, name=OP + "3")["cancellation_requested"]


def test_download_recovery_uses_same_request_id_and_only_retries_failed(isolated):
    data = isolated.data
    data.newTaskId.side_effect = [["first"], ["lost"], ["retry"]]
    data.exportImage.side_effect = [{"name": OP}, TimeoutError(), {"name": OP + "2"}, {"name": OP + "3"}]
    plan = call("download", "plan", **PLAN)
    assert len(plan["items"]) == 26 and plan["items"][0]["image"] == "DEMO/ANNUAL/2000"
    assert not call("download", "jobs")["jobs"]
    result = call("download", "submit", True, **PLAN)
    job = result["job"]
    assert not result["ok"] and result["stopped_at"] == 1
    assert isolated.batch.Export.image.toDrive.call_args.kwargs["fileDimensions"] == 8192
    with pytest.raises(InputError, match="already exists"):
        call("download", "submit", True, **PLAN)
    result = call("download", "resume", True, job=job, limit=1)
    assert result["submitted"] == [OP + "2"]
    assert [c.args[0] for c in data.exportImage.call_args_list] == ["first", "lost", "lost"]
    data.getOperation.side_effect = [{"metadata": {"state": "SUCCEEDED"}}, {"metadata": {"state": "FAILED"}}]
    result = call("download", "retry", True, job=job)
    assert result["submitted"] == [OP + "3"]
    assert isolated.batch.Export.image.toDrive.call_args.kwargs["fileNamePrefix"].endswith("_001_r1")
    assert call("download", "jobs")["jobs"][0]["submitted"] == 2
    assert call("download", "handoff", job=job)["items"][0]["verified_geotiffs"] == []


@pytest.mark.parametrize("bad", [{"bbox": [170, 1, -170, 2]}, {"file_dimensions": 500}, {"bands": [".*"]},
                                 {"scale": float("nan")}, {"folder": "../outside"}, {"max_pixels": True}])
def test_invalid_plans_are_rejected(bad):
    with pytest.raises(InputError):
        call("download", "submit", True, **{**PLAN, **bad})
    gee_ops.initialize.assert_not_called()


def test_range_resume_and_corruption(tmp_path):
    content = b"real bytes"
    digest = hashlib.md5(content).hexdigest()
    row = {"size": str(len(content)), "id": "abc", "md5Checksum": digest, "name": "example.tif"}
    partial = tmp_path / ("example." + digest + ".part")
    partial.write_bytes(content[:4])
    response = Mock(status_code=206, headers={"Content-Range": "bytes 4-9/10"})
    response.iter_content.return_value = [content[4:]]
    from contextlib import nullcontext
    session = Mock()
    session.get.return_value = nullcontext(response)
    assert gee_files.download_one(session, row, tmp_path) == "downloaded"
    assert session.get.call_args.kwargs["headers"]["Range"] == "bytes=4-"
    assert gee_files.download_one(session, row, tmp_path) == "verified"
    assert session.get.call_count == 1
    final = tmp_path / "example.tif"
    final.write_bytes(b"bad")
    with pytest.raises(InputError):
        gee_files.download_one(session, row, tmp_path)
    assert final.read_bytes() == b"bad"
    assert not gee_files.shard_name("example", "example_r2.tif")
    assert not gee_files.shard_name("example", "../../example.tif")


def test_mosaic_checks_alignment_and_content(tmp_path):
    rasterio = pytest.importorskip("rasterio")
    import numpy as np
    files = []
    for i in range(3):
        path = tmp_path / f"{i}.tif"
        with rasterio.open(path, "w", driver="GTiff", width=2, height=2, count=1, crs="EPSG:4326",
                           dtype="uint8", transform=rasterio.transform.from_origin(10 + 2*i, 20, 1, 1)) as dst:
            dst.write(np.full((1, 2, 2), i+1, dtype=np.uint8))
        files.append(path)
    with pytest.raises(InputError):
        gee_files.mosaic([files[0], files[2]], tmp_path / "bad.tif")
    gee_files.mosaic(files[:2], tmp_path / "ok.tif")
    with rasterio.open(tmp_path / "ok.tif") as src:
        assert src.read(1).tolist() == [[1, 1, 2, 2], [1, 1, 2, 2]]


def test_conversion_and_migration():
    text = 'import ee\na = ee.Image("TEST/a").select(["B1"])\nprint(a)'
    assert call("doctor", "to_js", text=text)["code"].startswith('var a = ee.Image("TEST/a")')
    with pytest.raises(InputError):
        call("doctor", "to_js", text="for i in []: pass")
    assert call("doctor", "review", text="for i in range(3):\n    a.getInfo()")["findings"]
    assert gee_catalog.migration("LANDSAT/LC08/C01/T1_SR")["candidate"] == "LANDSAT/LC08/C02/T1_L2"
    assert gee_catalog.migration("UNKNOWN") is None
    assert "secret" not in str(diagnose("api key=secret"))


def test_browser_adapter_restricts_action_and_project(tmp_path, monkeypatch):
    import serve_map_preview
    (tmp_path / "index.html").write_text('    const STATE = {"project":"demo-project"};\n', encoding="utf8")
    monkeypatch.setenv("EASYGEE_PYTHON", sys.executable)
    args = {"project": PROJECT, "family": "download", "action": "jobs"}
    assert serve_map_preview.project_read(tmp_path, args)["jobs"] == []
    for bad in [{"project": "other-project"}, {"action": "submit"}, {"apply": True}, {"account": "test"}]:
        with pytest.raises(InputError):
            serve_map_preview.project_read(tmp_path, {**args, **bad})


def test_browser_quota_summary_reads_only_the_active_project(monkeypatch):
    import create_map_console
    build = Mock(return_value={"project": PROJECT, "status": "live-limit-only", "warnings": ["private"]})
    monkeypatch.setattr(create_map_console, "build_quota_state", build)
    args = dict(project=PROJECT, action="summary")
    data = gee_ops.run("quota", args, browser=True)
    assert data["quota"]["project"] == PROJECT and "warnings" not in data["quota"]
    build.assert_called_once_with(PROJECT, include_usage=True, no_live=False, minutes=60)
    for override in ({"apply": True}, {"params": {"project": "other-project"}}, {"account": "test"}):
        with pytest.raises(InputError):
            gee_ops.run("quota", {**args, **override}, browser=True)
    build.return_value = {"status": "default-only", "project": PROJECT}
    with pytest.raises(InputError):
        gee_ops.run("quota", args, browser=True)
    gee_ops.initialize.assert_not_called()


def test_local_ingest_preview_is_bounded_and_no_overwrite(tmp_path, monkeypatch):
    root = tmp_path / "imports"
    root.mkdir()
    monkeypatch.setenv("EASYGEE_IMPORT_DIR", str(root))
    (tmp_path / "outside.tif").write_bytes(b"secret")
    (root / "test.tif").write_bytes(b"dummy")
    params = dict(uri="gs://example-bucket/one.tif", target=ROOT + "/one", file="test.tif")
    result = call("assets", "ingest", **params)
    staged = result["changes"][0]["uploads"]
    assert staged == [{"file": "test.tif", "bytes": 5, "uri": params["uri"]}]
    gee_ops.initialize.assert_not_called()
    with pytest.raises(InputError):
        call("assets", "ingest", True, **{**params, "file": "../outside.tif"})
    client = Mock()
    uploaded = []
    gee_assets.stage_files(client, staged, uploaded)
    assert uploaded == [params["uri"]]
    assert client.bucket.return_value.blob.return_value.upload_from_filename.call_args.kwargs["if_generation_match"] == 0
    (root / "sites.shp").write_bytes(b"dummy")
    params.update(kind="TABLE", file="sites.shp", uri="gs://example-bucket/sites.shp")
    with pytest.raises(InputError):
        call("assets", "ingest", **params)
    for ext in (".dbf", ".shx", ".prj"):
        (root / ("sites" + ext)).write_bytes(b"dummy")
    assert len(call("assets", "ingest", **params)["changes"][0]["uploads"]) == 4


def test_drive_download_and_handoff(tmp_path, isolated, monkeypatch):
    import contextlib
    google = pytest.importorskip("google.auth.transport.requests")
    isolated.data.newTaskId.return_value = ["first"]
    isolated.data.exportImage.return_value = {"name": OP}
    job = call("download", "submit", True, **PLAN, limit=1)["job"]
    preview = call("download", "fetch", job=job)
    name = preview["items"][0]["prefix"] + ".tif"
    session = Mock()
    monkeypatch.setattr(google, "AuthorizedSession", lambda _: contextlib.nullcontext(session))
    isolated.data.getOperation.return_value = {"metadata": {"state": "RUNNING"}}
    with pytest.raises(InputError):
        call("download", "fetch", True, job=job)
    session.get.assert_not_called()
    isolated.data.getOperation.return_value = {"metadata": {"state": "SUCCEEDED"}}
    folder, files, content = Mock(), Mock(), Mock(status_code=200)
    folder.json.return_value = {"files": [{"id": "folder"}]}
    files.json.return_value = {"files": [{"id": "file", "name": name, "size": "5",
                                          "md5Checksum": hashlib.md5(b"image").hexdigest()}]}
    content.iter_content.return_value = [b"image"]
    session.get.side_effect = [folder, files, contextlib.nullcontext(content)]
    result = call("download", "fetch", True, job=job)
    assert result["verified_files"] == 1 and Path(result["manifest"]).exists()
    assert call("download", "jobs")["jobs"][0]["manifests"] == 1
    path = Path(call("download", "handoff", job=job)["items"][0]["verified_geotiffs"][0])
    assert path.read_bytes() == b"image"
    path.write_bytes(b"other")
    with pytest.raises(InputError):
        call("download", "handoff", job=job)


def test_cloud_preview_and_map_routes():
    for prompt in ("卷帘", "像元查询", "图层时间轴", "layer swipe"):
        assert route(prompt).mode == "map_first"
    assert route("不要打开地图，查看云任务").triggers == ["gee-tasks"]
    with pytest.raises(InputError):
        call("download", "submit", True, **PLAN, geometry={"unsupported": True})
    with pytest.raises(InputError):
        call("assets", "ingest", True, target=ROOT + "/one", uri="gs://bucket/a.tif", local="oops")
    gee_ops.initialize.assert_not_called()


def test_project_selection_is_local_and_keeps_unrelated_settings(monkeypatch):
    from gee_common import settings
    for key in settings.ENV_PROJECT_KEYS:
        monkeypatch.delenv(key, raising=False)
    settings.save_settings({"other": 42, "earthEngineProject": "other-project"})
    assert call("doctor", "switch", True)["default_project"] == PROJECT
    assert settings.load_settings()["other"] == 42
    monkeypatch.setenv("EASYGEE_PROJECT", "env-project")
    result = call("doctor", "project")
    assert result["default_project"] == "env-project"
    assert result["remembered_projects"] == [PROJECT, "other-project"]
    gee_ops.initialize.assert_not_called()
