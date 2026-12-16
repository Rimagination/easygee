'''Explain known migrations and compare a refreshed catalog to its previous local snapshot.'''
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

import easygee_project as settings
from gee_common import asset_id, diagnose, require, write_json

DOCS = "https://developers.google.com/earth-engine/"
SOURCES = {"api": DOCS + "docs/release-notes", "quota": DOCS + "guides/noncommercial_tiers",
           "access": DOCS + "guides/access_control"}


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active, self.words = False, []

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.active = True

    def handle_endtag(self, tag):
        if tag == "article":
            self.active = False

    def handle_data(self, text):
        if self.active:
            self.words.extend(text.split())


def updates():
    root = settings.cache_root() / "earth-engine"
    results = {}
    for key, url in SOURCES.items():
        path = root / (key + ".json")
        try:
            with urllib.request.urlopen(url, timeout=12) as response:
                parser = Article()
                parser.feed(response.read(4_000_000).decode("utf8"))
            content = " ".join(parser.words)
            require(len(content) > 300, "Unable to read the official article.")
            previous = json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}
            digest = hashlib.sha256(content.encode()).hexdigest()
            now = datetime.now(timezone.utc).isoformat()
            write_json(path, {"digest": digest, "checked": now})
            results[key] = {"url": url, "previous": previous.get("checked"), "checked": now,
                            "changed": digest != previous["digest"] if previous else None}
        except Exception as exc:
            results[key] = {"url": url, "error": diagnose(exc)}
    return {"pages": results, "note": "A page change requires human verification. First checks have no baseline."}


def migration(target):
    if target in ("COPERNICUS/S2", "COPERNICUS/S2_SR"):
        return {"candidate": target + "_HARMONIZED", "check": "Inspect baseline harmonization and QA60 coverage.",
                "source": DOCS + "datasets/catalog/" + target.replace("/", "_") + "_HARMONIZED"}
    match = re.fullmatch(r"LANDSAT/(LT04|LT05|LE07|LC08)/C01/(T[12])_SR", target)
    if match:
        return {"candidate": f"LANDSAT/{match[1]}/C02/{match[2]}_L2",
                "check": "Migrate band names, scale, offset and QA bits before using Collection 2.",
                "source": DOCS + "landsat_c1_to_c2"}
    return None


def catalog(action, p, connect):
    from dataset_catalog_engine import is_deprecated, load_catalog, verify_dataset
    if action == "updates":
        return updates()
    if action == "refresh":
        before, _ = load_catalog(catalog_mode="cached")
        after, info = load_catalog(catalog_mode="official", refresh=True, fetch_seconds=35)
        old = {r["id"] for r in before if r.get("source") == "official"}
        new = {r["id"] for r in after if r.get("source") == "official"}
        observed = (info.get("counts") or {}).get("official", 0)
        return {"ok": bool(observed) and not info.get("cached"), "source": info.get("source"),
                "cached": bool(info.get("cached")), "counts": info.get("counts"),
                "fetched": (info.get("fetchedAt") or datetime.now(timezone.utc).isoformat()) if observed else None,
                "warning_count": len(info.get("warnings", [])), "previous": len(old),
                "newly_observed": sorted(new - old)[:50] if old else None,
                "deprecated_examples": [r["id"] for r in after if is_deprecated(r)][:50],
                "note": "A partial or cached response cannot prove dataset removal."}
    target = asset_id(p.get("target"))
    rows, _ = load_catalog(catalog_mode="cached")
    result = verify_dataset(rows, target)
    result["migration"] = migration(target)
    if action == "bands":
        ee = connect()[0]
        kind = ee.data.getAsset(target).get("type")
        require(kind in ("IMAGE", "IMAGE_COLLECTION"), "Expected an image or image collection.")
        sample = ee.ImageCollection(target).first() if kind == "IMAGE_COLLECTION" else ee.Image(target)
        names = sample.bandNames().getInfo()
        result.update(observed_bands=names, scope="first_image" if kind == "IMAGE_COLLECTION" else "image",
                      live_checked=True, live_exists=True, status="verified")
    return result
