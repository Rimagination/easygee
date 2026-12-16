'''Shared boundaries for short-lived EasyGEE operations.'''
from __future__ import annotations

import json
import math
import os
import re
import tempfile
from pathlib import Path

import easygee_project as settings


class InputError(ValueError):
    '''Only include fixed messages here. Other exceptions may contain credentials.'''


def require(ok, message):
    if not ok:
        raise InputError(message)


def integer(n, lo, hi):
    require(type(n) is int and lo <= n <= hi, f"Expected an integer between {lo} and {hi}.")
    return n


def numeric(n):
    return type(n) in (float, int) and math.isfinite(n)


def project_id(value):
    require(isinstance(value, str) and settings.is_concrete_project(value)
            and value == value.strip(), "Specify a concrete Cloud project ID.")
    return value


def asset_id(value):
    require(isinstance(value, str) and len(value) <= 1024 and
            re.fullmatch(r"[\w.-]+(?:/[\w.-]+)*", value, re.ASCII)
            and all(s not in (".", "..") for s in value.split("/")), "Invalid Earth Engine asset ID.")
    return value


def operation_name(project, name):
    require(isinstance(name, str) and re.fullmatch(
        rf"projects/{re.escape(project)}/operations/[a-zA-Z0-9_-]+", name),
        "Use the full operation name from this project's task list.")
    return name


def directory(project):
    return settings.workspace_root() / "earth-engine" / project_id(project)


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf8") as tmp:
        try:
            json.dump(data, tmp, ensure_ascii=False, allow_nan=False, indent=2)
        except Exception:
            tmp.close()
            Path(tmp.name).unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def diagnose(message):
    '''Return actionable categories without relaying tracebacks, request URLs or tokens.'''
    if isinstance(message, InputError):
        return {"code": "input", "hint": str(message)}
    if isinstance(message, ImportError):
        return {"code": "environment", "hint": "Check the configured EasyGEE Python and optional dependencies."}
    text = str(message).lower()
    for terms, code, hint in (
        (("not registered", "noncommercial"), "registration", "Check Earth Engine registration for this Cloud project."),
        (("not been used", "service_disabled", "api is disabled"), "api_disabled", "Check Earth Engine API enablement."),
        (("invalid_grant", "authenticate", "credential", "401", "unauthenticated"), "auth", "Check the selected identity and refresh its login."),
        (("too many pixels", "maxpixels"), "pixels", "Check area and scale. Split the region if necessary."),
        (("memory limit", "out of memory"), "memory", "Select bands earlier and reduce per-tile workload."),
        (("timed out", "deadline exceeded"), "timeout", "Check task state before retrying. Prefer batch exports for long work."),
        (("429", "quota", "too many concurrent", "rate limit"), "quota", "Check quota and queued tasks. Back off before resubmitting."),
        (("not found", "404", "does not exist"), "missing_or_private", "Check the asset ID, collection version and read access."),
        (("permission", "forbidden", "403", "insufficient", "access denied"), "access", "Verify project roles, asset access and destination scopes for the selected identity."),
        (("no bands", "did not match", "band pattern", "empty collection"), "bands", "Verify band names and whether the date and area filters match imagery."),
        (("connection", "503", "502"), "network", "Check connectivity and reconcile any pending operation before retrying."),
    ):
        if any(term in text for term in terms):
            return {"code": code, "hint": hint}
    return {"code": "unclassified", "hint": "Inspect the operation in Earth Engine and check the selected project and runtime."}


def gcloud(*args):
    from show_ee_quotas import find_gcloud, run_gcloud
    exe = find_gcloud()
    require(exe, "Google Cloud CLI is unavailable. Use the default EE identity or configure gcloud.")
    result = run_gcloud(exe, list(args))
    require(result.returncode == 0, "Check gcloud login and account selection.")
    return result.stdout.strip()


def initialize(project, account=None):
    import ee
    project_id(project)
    if account:
        from google.oauth2.credentials import Credentials
        require(isinstance(account, str) and re.fullmatch(
            r"[a-zA-Z0-9_][a-zA-Z0-9_.+-]*@[a-zA-Z0-9.-]+", account), "Invalid gcloud account.")
        token = gcloud("auth", "print-access-token", "--account=" + account, "--quiet")
        require(token, "No access token for this account.")
        credentials = Credentials(token)
    else:
        credentials = ee.data.get_persistent_credentials()
    ee.Initialize(project=project, credentials=credentials)
    return ee, credentials
