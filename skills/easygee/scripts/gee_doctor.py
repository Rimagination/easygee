'''Earth Engine diagnosis, API discovery and deliberately limited code conversion.'''
from __future__ import annotations

import ast
import inspect
import json
import re
import tempfile
from dataclasses import asdict
from pathlib import Path

import easygee_project as settings
from gee_common import asset_id, diagnose, gcloud, require

ACTIONS = ("accounts", "project", "switch", "probe", "explain", "review", "api", "to_python", "to_js")


def js_expr(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return js_expr(node.value) + "." + node.attr
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, int, float, bool, type(None))):
        return json.dumps(node.value, ensure_ascii=False, allow_nan=False)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return "-" + js_expr(node.operand)
    if isinstance(node, (ast.List, ast.Tuple)):
        return "[" + ", ".join(map(js_expr, node.elts)) + "]"
    if isinstance(node, ast.Dict):
        require(all(isinstance(k, ast.Constant) and isinstance(k.value, str) for k in node.keys),
                "Only string dictionary keys are supported.")
        return "{" + ", ".join(js_expr(k) + ": " + js_expr(v) for k, v in zip(node.keys, node.values)) + "}"
    if isinstance(node, ast.Call):
        require(not (node.args and node.keywords) and all(k.arg for k in node.keywords),
                "Use positional or named arguments separately. Expanded dictionaries need manual review.")
        args = ", ".join(map(js_expr, node.args))
        if node.keywords:
            args = "{" + ", ".join(k.arg + ": " + js_expr(k.value) for k in node.keywords) + "}"
        return js_expr(node.func) + "(" + args + ")"
    require(False, "Unsupported expression. Translate functions and control flow manually.")


def python_to_js(source):
    lines = []
    for stmt in ast.parse(source).body:
        if isinstance(stmt, ast.Import) and all(n.name == "ee" and not n.asname for n in stmt.names):
            continue
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            lines.append(f"var {stmt.targets[0].id} = {js_expr(stmt.value)};")
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            if js_expr(stmt.value.func) not in ("ee.Initialize", "ee.Authenticate"):
                lines.append(js_expr(stmt.value) + ";")
        else:
            require(False, "Only simple Earth Engine assignments and calls are supported.")
    require(lines, "No translatable calls or assignments.")
    return "\n".join(lines)


def convert_js(source):
    from geemap.conversion import js_to_python
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "input.js", Path(tmp) / "output.py"
        src.write_text(source, encoding="utf8")
        js_to_python(str(src), str(dst), use_qgis=False, show_map=False, import_geemap=False, Map="Map")
        result = dst.read_text(encoding="utf8")
    require(result.strip(), "Conversion produced no Python.")
    ast.parse(result)
    return result


def lookup(name):
    import ee
    require(isinstance(name, str) and re.fullmatch(r"ee(?:\.[a-zA-Z][\w]*){1,3}", name), "Use ee.Type.method.")
    obj = ee
    for part in name.split(".")[1:]:
        obj = getattr(obj, part, None)
        require(obj is not None, "API absent from this local SDK. Check the official API reference.")
    require(callable(obj) and getattr(obj, "__module__", "").startswith("ee."), "Expected an EE SDK method.")
    return {"api": name, "sdk_version": ee.__version__, "signature": str(inspect.signature(obj)),
            "documentation": (inspect.getdoc(obj) or "")[:4000],
            "reference": "https://developers.google.com/earth-engine/apidocs/" + name.lower().replace(".", "-")}


def doctor(project, action, p, apply, connect):
    if action == "accounts":
        identities = json.loads(gcloud("auth", "list", "--format=json(account,status)"))
        return {"gcloud": [{"account": a.get("account"), "status": a.get("status")} for a in identities],
                "scope": "gcloud accounts only. EE default credentials can differ."}
    if action == "project":
        resolved = settings.resolve_project(remember_discovered=False)
        return {"default_project": resolved.project, "source": resolved.source,
                "remembered_projects": settings.load_settings().get("recentProjects", [])}
    if action == "switch":
        if not apply:
            return {"preview": True, "default_project": project, "scope": "EasyGEE settings only"}
        existing = settings.load_settings()
        recent = [project, existing.get("earthEngineProject"), *existing.get("recentProjects", [])]
        settings.remember_project(project)
        current = settings.load_settings()
        current["recentProjects"] = list(dict.fromkeys(x for x in recent if settings.is_concrete_project(x)))[:12]
        settings.save_settings(current)
        return doctor(project, "project", {}, False, connect)
    if action == "probe":
        ee, _ = connect()
        result = {"initialized": True, "sdk_version": ee.__version__, "compute": ee.Number(1).getInfo() == 1}
        if p.get("target"):
            result["asset_type"] = ee.data.getAsset(asset_id(p["target"]))["type"]
        return result
    if action == "api":
        return lookup(p.get("name"))
    source = p.get("text")
    require(isinstance(source, str) and 0 < len(source) <= 60000, "Supply a short snippet or redacted error.")
    if action == "explain":
        return {"diagnosis": diagnose(source)}
    if action == "review":
        from review_ee_code import review
        return {"findings": [{k: v for k, v in asdict(f).items() if k != "evidence"} for f in review(source)]}
    try:
        converted = convert_js(source) if action == "to_python" else python_to_js(source)
    except SyntaxError:
        require(False, "Check the input syntax and manually review the conversion.")
    return {"code": converted, "executed": False, "review_required": True}
