'''JSON entry point shared by CLI, MCP and the read-only Map Console adapter.'''
from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from functools import lru_cache

import easygee_project as settings
import gee_assets
import gee_doctor
import gee_download
import gee_tasks
from gee_common import diagnose, initialize, project_id, require

ACTIONS = {
    "assets": gee_assets.ACTIONS,
    "tasks": ("list", "status", "cancel"),
    "download": gee_download.ACTIONS,
    "doctor": gee_doctor.ACTIONS,
    "catalog": ("inspect", "bands", "refresh", "updates"),
    "quota": ("history",),
}
HELP = {
    "assets": "Browse assets (parent, query, type, limit, page_token), roots, quota or favorites. "
              "info/permissions take target. Changes take target or items[] with target, source for copy/move, "
              "member for share_reader or gs:// uri and kind for ingest. Optional file relative to EASYGEE_IMPORT_DIR or workspace/imports stages a local upload. No deletion or overwrite.",
    "tasks": "Read live operations. List filters: state, query, offset, limit. Status/cancel require full operation name in name.",
    "download": "Start with offline advise: goal preview/samples/table/reuse/pixels, priority balanced/transfer/quota/time, "
                "optional bbox, scale, pixels_per_image, image_count, band_count, source_band_count, bytes_per_sample, "
                "budget_mib, remaining_eecu_hours, pilot_bytes, pilot_eecu_seconds and reuse_verified. "
                "points takes image, bands[], points [[longitude,latitude],...] for a CSV of 1–1000 sites. "
                "direct takes image, bands[], bbox on its native grid and optional transport (auto, zip or array). "
                "Preview reads metadata, apply downloads verified GeoTIFFs. "
                "Drive plan/submit with images[] or pattern containing {year} plus start_year/end_year, "
                "bbox [W,S,E,N], scale, optional bands, folder, crs, file_dimensions, max_pixels. "
                "Use job for status, resume, retry failed only, handoff, fetch or mosaic (zero-based index). limit 1-10 submissions.",
    "doctor": "Check project, list gcloud accounts, switch local default, probe access (optional target), "
              "look up API by name, explain redacted errors or review/convert code via text. Never runs supplied code.",
    "catalog": "Inspect cached target ID and migration notes, verify bands live, refresh official catalog or check official page changes.",
    "quota": "Partial batch EECU history grouped by end date and workload. Supply UTC month YYYY-MM and optional budget_hours, warn_percent.",
}
NO_PROJECT = {"download": ("advise",),
              "doctor": ("accounts", "project", "api", "explain", "review", "to_python", "to_js"),
              "catalog": ("inspect", "updates", "refresh")}
WRITES = {"assets": gee_assets.CHANGES, "tasks": ("cancel",), "doctor": ("switch",),
          "download": ("direct", "points", "submit", "resume", "retry", "mosaic", "fetch")}
BROWSER = {"assets": {"list", "quota", "favorites"}, "tasks": {"list"}, "download": {"jobs"},
           "quota": {"history", "summary"}, "map": {"pixel"}}


def run(family, args, *, browser=False):
    action = args.get("action")
    if browser:
        require(action in BROWSER.get(family, ()), "Read-only browser operation required.")
        require(set(args) <= {"action", "project", "params"}, "Unsupported browser argument.")
    else:
        require(action in ACTIONS.get(family, ()), "Unknown EasyGEE operation.")
        require(set(args) <= {"action", "project", "params", "account", "apply"}, "Put action arguments inside params.")
    p = args.get("params", {})
    apply = args.get("apply", False)
    account = args.get("account")
    require(isinstance(p, dict) and type(apply) is bool, "Expected object params and boolean apply.")
    require(not apply or action in WRITES.get(family, ()), "This action has no apply mode.")
    if family == "doctor" and action == "switch":
        require(not p, "Supply the project at the top level.")
    if family == "tasks" and action == "cancel":
        require(set(p) == {"name"}, "Cancel one full operation name at a time.")
    project = args.get("project")
    if project is not None or browser or apply or action in WRITES.get(family, ()):
        project = project_id(project)
    elif action not in NO_PROJECT.get(family, ()):
        project = project_id(settings.resolve_project(remember_discovered=False).project)
    require(account is None or (isinstance(account, str) and account and action != "switch"),
            "A gcloud account is per request. Switch only changes the project.")

    @lru_cache(maxsize=1)
    def connect():
        return initialize(project, account)

    if family == "assets":
        result = gee_assets.assets(project, action, p, apply, connect)
    elif family == "tasks":
        result = gee_tasks.tasks(project, action, p, apply, connect)
    elif family == "download":
        result = gee_download.downloads(project, account, action, p, apply, connect)
    elif family == "doctor":
        result = gee_doctor.doctor(project, action, p, apply, connect)
    elif family == "catalog":
        from gee_catalog import catalog
        result = catalog(action, p, connect)
    elif family == "quota" and browser and action == "summary":
        from create_map_console import build_quota_state
        require(not p, "Quota refresh uses the current workbench project.")
        quota = build_quota_state(project, include_usage=True, no_live=False, minutes=60)
        require(quota.get("project") == project and quota.get("status") in ("live-limit-only", "live-with-usage"),
                "Could not read live project limits. Check Google Cloud access.")
        # Keep raw CLI/API diagnostics on the local side of the browser boundary.
        quota.pop("warnings", None)
        result = {"quota": quota}
    elif family == "quota":
        result = gee_tasks.usage(connect()[0].data.listOperations(), p)
    elif family == "map" and browser:
        from create_map_console import build_catalog_layer
        result = build_catalog_layer({**p, "project": project}, pixel=True)
    else:
        raise ValueError()
    return {"ok": True, "project": project, "action": action, **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=list(ACTIONS) + ["map"])
    parser.add_argument("action", nargs="?", help="Omit to supply the full request JSON on stdin.")
    parser.add_argument("--project")
    parser.add_argument("--account")
    parser.add_argument("--params", default="{}")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--browser", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        request = ({"action": args.action, "project": args.project, "params": json.loads(args.params),
                    "apply": args.apply, "account": args.account} if args.action else json.load(sys.stdin))
        with contextlib.redirect_stdout(io.StringIO()):
            result = run(args.family, request, browser=args.browser)
        output = json.dumps(result, ensure_ascii=False, allow_nan=False)
    except json.JSONDecodeError:
        result = {"ok": False, "error": {"code": "input", "hint": "Invalid JSON. Supply a JSON object on stdin."}}
        output = json.dumps(result)
    except Exception as exc:
        result = {"ok": False, "error": diagnose(exc)}
        output = json.dumps(result)
    print(output)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
