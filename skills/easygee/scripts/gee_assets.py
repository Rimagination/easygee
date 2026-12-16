'''Project assets. Only explicitly requested, reviewed changes can leave the client.'''
from __future__ import annotations

import json
import os
import re
from copy import deepcopy
from pathlib import Path

import easygee_project as settings
from gee_common import asset_id, diagnose, directory, integer, require, write_json

ACTIONS = ("list", "roots", "info", "quota", "permissions", "favorites", "pin", "unpin",
           "mkdir", "collection", "copy", "move", "ingest", "share_reader")
CHANGES = ("mkdir", "collection", "copy", "move", "ingest", "share_reader", "pin", "unpin")


def summary(asset):
    fields = ("id", "name", "type", "sizeBytes", "startTime", "endTime", "updateTime", "version")
    return {**{k: asset[k] for k in fields if k in asset},
            "bands": [b.get("id") for b in asset.get("bands", [])]}


def browse(data, root, p):
    parent = asset_id(p.get("parent", root))
    limit = integer(p.get("limit", 50), 1, 200)
    query = str(p.get("query", "")).casefold()
    kind = str(p.get("type", "")).upper()
    token = p.get("page_token")
    rows = []
    # Limit sparse searches to ten pages per call and never skip the end of a page.
    for _ in range(10):
        params = {"parent": parent, "pageSize": limit - len(rows), "view": "BASIC"}
        if token:
            params["pageToken"] = token
        result = data.listAssets(params)
        for a in result.get("assets", []):
            if kind and kind != a.get("type"):
                continue
            if query in (a.get("name") or a.get("id", "")).rsplit("/", 1)[-1].casefold():
                rows.append(summary(a))
        token = result.get("nextPageToken")
        if not token or len(rows) >= limit:
            break
    return {"parent": parent, "assets": rows, "next_page_token": token}


def local_sources(src, uri):
    """Restrict uploads to a dedicated import directory, including shapefile sidecars."""
    root = Path(os.environ.get("EASYGEE_IMPORT_DIR") or (settings.workspace_root() / "imports")).resolve()
    require(isinstance(src, str) and src and not Path(src).is_absolute(), "Use a relative import path.")
    local = (root / src).resolve()
    require(root in local.parents and local.is_file(), "File must be inside the EasyGEE import directory.")
    ext = local.suffix.lower()
    require(uri.endswith(ext), "Match local and destination extensions, using lowercase in the bucket.")
    files = [(local, uri)]
    if ext == ".shp":
        for side in (".shx", ".dbf", ".prj", ".cpg"):
            companion = local.with_suffix(side).resolve()
            if not companion.is_file() and side == ".cpg":
                continue
            require(root in companion.parents and companion.is_file(),
                    "The local shapefile needs matching .shx, .dbf and .prj files.")
            files.append((companion, uri[:-4] + side))
    return [{"file": f.relative_to(root).as_posix(), "bytes": f.stat().st_size, "uri": dest}
            for f, dest in files]


def stage_files(client, files, uploaded):
    root = Path(os.environ.get("EASYGEE_IMPORT_DIR") or (settings.workspace_root() / "imports")).resolve()
    for entry in files:
        path = (root / entry["file"]).resolve()
        require(root in path.parents and path.is_file() and path.stat().st_size == entry["bytes"],
                "Local file changed. Review the upload again.")
        bucket, key = entry["uri"][5:].split("/", 1)
        blob = client.bucket(bucket).blob(key)
        blob.upload_from_filename(str(path), if_generation_match=0, checksum="auto")
        uploaded.append(entry["uri"])


def prepare(root, action, p):
    fields = {"target"}
    if action in ("copy", "move"):
        fields.add("source")
    if action == "ingest":
        fields.update(("kind", "uri", "file"))
    if action == "share_reader":
        fields.add("member")
    require("items" not in p or set(p) == {"items"}, "Keep all batch arguments inside each item.")
    items = p.get("items", [p])
    require(isinstance(items, list) and 1 <= len(items) <= 50, "Provide 1 to 50 items.")
    changes = []
    staged = set()
    seen = set()
    for item in items:
        require(isinstance(item, dict), "Each item must be an object.")
        require(set(item) <= fields, "Check the allowed asset operation fields.")
        target = asset_id(item.get("target"))
        require(target not in seen, "Repeated target in one batch.")
        seen.add(target)
        if action not in ("pin", "unpin"):
            require(target.startswith(root + "/"), "Write targets must belong to this project's assets.")
        change = {"target": target}
        if action in ("copy", "move"):
            source = asset_id(item.get("source"))
            require(target != source and not target.startswith(source + "/"), "Choose a distinct destination.")
            if action == "move":
                require(source.startswith(root + "/"), "Moves must stay inside this project.")
            change["source"] = source
        if action == "ingest":
            uri = item.get("uri")
            kind = item.get("kind", "IMAGE")
            require(kind in ("IMAGE", "TABLE"), "Use IMAGE or TABLE.")
            require(isinstance(uri, str) and re.fullmatch(r"gs://[a-z0-9_.-]+/[^?#\r\n]+", uri)
                    and uri.lower().endswith((".tiff", ".tif") if kind == "IMAGE" else (".csv", ".shp")),
                    "Use a gs:// GeoTIFF, CSV or .shp with matching sidecars. Do not supply a signed URL.")
            change.update(uri=uri, kind=kind)
            if "file" in item:
                change["uploads"] = local_sources(item["file"], uri)
                destinations = {entry["uri"] for entry in change["uploads"]}
                require(not staged.intersection(destinations), "Repeated staging URI in batch.")
                staged.update(destinations)
        if action == "share_reader":
            member = item.get("member")
            require(isinstance(member, str) and re.fullmatch(
                r"(user|group|serviceAccount):[a-zA-Z0-9_.+-]+@[a-zA-Z0-9.-]+", member),
                "Specify one named user, group or service account. Public grants are disabled.")
            change["member"] = member
        changes.append(change)
    if action == "move":
        sources = [c["source"] for c in changes]
        require(len(set(sources)) == len(sources) and not any(
            dest == src or dest.startswith(src + "/") or src.startswith(dest + "/")
            for dest in seen for src in sources), "Separate overlapping moves into distinct batches.")
    return changes


def change_asset(data, action, change):
    target = change["target"]
    if action == "mkdir":
        data.createFolder(target)
    elif action == "collection":
        data.createAsset({"type": "IMAGE_COLLECTION"}, target)
    elif action == "copy":
        data.copyAsset(change["source"], target, allowOverwrite=False)
    elif action == "move":
        data.renameAsset(change["source"], target)
    elif action == "ingest":
        sources = [{"uris": [change["uri"]]}]
        request = data.newTaskId()[0]
        if change["kind"] == "IMAGE":
            task = data.startIngestion(request, {"name": target, "tilesets": [{"sources": sources}]},
                                       allow_overwrite=False)
        else:
            task = data.startTableIngestion(request, {"name": target, "sources": sources},
                                            allow_overwrite=False)
        return {"state": "submitted", "id": task.get("id"), "name": task.get("name")}
    elif action == "share_reader":
        policy = deepcopy(data.getIamPolicy(target))
        member = change["member"]
        role = "roles/viewer"
        binding = next((b for b in policy.get("bindings", []) if b["role"] == role and not b.get("condition")), None)
        if binding and member in binding.get("members", []):
            return {"state": "already_granted"}
        require(policy.get("etag"), "Policy has no etag. Review sharing in the Cloud console.")
        if binding is None:
            binding = {"role": role, "members": []}
            policy.setdefault("bindings", []).append(binding)
        binding.setdefault("members", []).append(member)
        data.setIamPolicy(target, policy)
    return {"state": "completed"}


def assets(project, action, p, apply, connect):
    root = f"projects/{project}/assets"
    if action in CHANGES:
        changes = prepare(root, action, p)
        if not apply:
            return {"preview": True, "changes": changes}
    if action in ("favorites", "pin", "unpin"):
        path = directory(project) / "favorites.json"
        ids = json.loads(path.read_text(encoding="utf8")) if path.exists() else []
        if action != "favorites":
            for c in changes:
                if action == "pin" and c["target"] not in ids:
                    ids.append(c["target"])
                if action == "unpin" and c["target"] in ids:
                    ids.remove(c["target"])
            write_json(path, ids)
        return {"favorites": ids}
    data = connect()[0].data
    if action == "list":
        return browse(data, root, p)
    if action == "roots":
        return {"root": root, "roots": [summary(a) for a in data.getAssetRoots()]}
    if action == "quota":
        return data.getAssetRootQuota(root)
    if action in ("info", "permissions"):
        name = asset_id(p.get("target"))
        if action == "permissions":
            return {"bindings": data.getIamPolicy(name).get("bindings", [])}
        return {"asset": summary(data.getAsset(name))}
    require(action in CHANGES, "Unknown asset action.")
    results = []
    storage_client = None
    for c in changes:
        uploaded = []
        try:
            if c.get("uploads"):
                if storage_client is None:
                    from google.cloud import storage
                    storage_client = storage.Client(project=project, credentials=connect()[1])
                stage_files(storage_client, c["uploads"], uploaded)
            result = change_asset(data, action, c)
        except Exception as exc:
            result = {"state": "error", "error": diagnose(exc)}
        if uploaded:
            result["staged_objects"] = uploaded
        results.append({"target": c["target"], **result})
    return {"results": results, "ok": all(r["state"] != "error" for r in results)}
