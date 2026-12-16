"""Offline interaction tests with real Leaflet and a browser.

Set EASYGEE_TEST_LEAFLET to the cached leaflet-1.9.4.js and optionally
EASYGEE_TEST_BROWSER to a Playwright channel such as chrome.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "easygee" / "scripts"


@pytest.fixture(scope="module")
def browser():
    if not os.environ.get("EASYGEE_TEST_LEAFLET"):
        pytest.skip("Set EASYGEE_TEST_LEAFLET to the local Leaflet file for browser tests")
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as playwright:
        instance = playwright.chromium.launch(channel=os.environ.get("EASYGEE_TEST_BROWSER"))
        yield instance
        instance.close()


@pytest.fixture
def page(browser, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import create_map_console as console

    state = console.sample_state("ui-test", "Map Console")
    state["catalogSource"]["localOnly"] = True
    html = console.render_html(state, "/leaflet.js", "/pmtiles.js")
    tab = browser.new_page(viewport={"width": 480, "height": 670}, reduced_motion="reduce")
    errors = []
    tab.on("pageerror", lambda error: errors.append(str(error)))

    def offline(route):
        if route.request.resource_type == "document":
            route.fulfill(content_type="text/html", body=html)
        elif route.request.url.endswith("/leaflet.js"):
            route.fulfill(content_type="text/javascript", path=os.environ["EASYGEE_TEST_LEAFLET"])
        elif "/api/" in route.request.url:
            route.fulfill(json={"ok": True, "actions": [], "profile": {}})
        else:
            route.fulfill(status=204)

    tab.route("**/*", offline)
    tab.goto("http://localhost/")
    tab.set_default_timeout(3500)
    tab.wait_for_function("() => window.EasyGEE")
    # Wait for the initial delayed fitBounds before clicking map coordinates.
    tab.wait_for_timeout(250)
    yield tab
    tab.close()
    assert not errors


def test_tool_switch_and_escape_never_commit_drafts(page):
    page.click("#measure-btn")
    page.mouse.click(150, 165)
    page.keyboard.press("Escape")
    assert page.is_hidden("#capture-tools")
    page.click("#measure-btn")
    page.mouse.click(185, 180)
    page.click("#inspector-btn")
    page.mouse.click(215, 160)
    assert page.evaluate("EasyGEE.getMeasurements()") == []
    assert page.text_content("#lat-value") != "-"
    page.click("#measure-btn")
    page.mouse.click(120, 145)
    page.mouse.click(240, 200)
    page.mouse.click(180, 265)
    page.click("#measure-undo-btn")
    page.click("#capture-exit-btn")
    assert len(page.evaluate("EasyGEE.getMeasurements()")) == 1
    page.click("#layers-btn")
    page.click('[data-layer="__easygee_measurements__"] [data-action="remove"]')
    page.keyboard.press("Escape")
    assert len(page.evaluate("EasyGEE.getMeasurements()")) == 1
    page.click('[data-layer="__easygee_measurements__"] [data-action="remove"]')
    page.click('.layer-clear [data-action="confirm"]')
    assert page.evaluate("EasyGEE.getMeasurements()") == []


def test_polygon_rejects_bad_edges_and_keeps_previous_aoi(page):
    old = page.evaluate("EasyGEE.getAoi()")
    page.click("#draw-aoi-btn")
    page.click("#polygon-btn")
    page.mouse.click(120, 120)
    page.mouse.dblclick(310, 310)
    assert page.is_disabled("#aoi-finish-btn")
    page.mouse.click(120, 310)
    page.click("#quota-btn")
    assert page.is_hidden("#capture-tools")
    page.click("#draw-aoi-btn")
    assert page.is_enabled("#aoi-finish-btn")
    page.mouse.click(310, 120)
    page.click("#aoi-finish-btn")
    assert page.evaluate("EasyGEE.getAoi()") == old
    page.click("#aoi-undo-btn")
    page.click("#aoi-finish-btn")
    assert len(page.evaluate("EasyGEE.getAoi().coordinates")) == 3
    assert page.is_hidden("#capture-tools")


def test_drawers_focus_and_short_window(page):
    assert not page.get_by_role("button", name="关闭").count()
    page.click("#data-btn")
    page.locator(".dataset-favorite").first.press("Enter")
    assert len(page.evaluate("EasyGEE.getProjectState().favoriteDatasets")) == 1
    assert page.is_hidden("#dataset-detail")
    page.click(".favorite-chip")
    assert page.locator(".type-chip.active").count() == 1
    page.locator(".dataset-item").first.press("Enter")
    assert page.is_visible("#dataset-detail")
    page.keyboard.press("Escape")
    assert page.is_visible(".data-panel")
    page.keyboard.press("Escape")
    assert page.evaluate("document.activeElement.id") == "data-btn"
    page.evaluate("EasyGEE.openUploadPanel(); EasyGEE.openUploadPanel()")
    assert page.is_visible(".upload-panel")
    page.click("#quota-btn")
    assert page.is_hidden(".upload-panel")
    page.click('[data-close-panel="bottom"]')
    assert page.get_attribute("#quota-btn", "aria-expanded") == "false"
    page.set_viewport_size({"width": 650, "height": 390})
    assert page.locator(".tool-rail button").evaluate_all(
        "buttons => buttons.every(b => b.getBoundingClientRect().bottom <= innerHeight)"
    )


def test_catalog_retry_and_reuse(page):
    requests = []

    def layer(route):
        dataset = route.request.post_data_json["datasetId"]
        requests.append(dataset)
        if len(requests) == 1:
            return route.fulfill(json={"ok": False, "error": "Test failure"})
        route.fulfill(json={"ok": True, "layer": {
            "id": "preview", "dataset": dataset, "name": "Preview",
            "type": "image", "tileUrl": "/tiles/{z}/{x}/{y}",
        }})

    page.route("**/api/layer", layer)
    page.click("#data-btn")
    page.locator(".dataset-add").first.press("Enter")
    page.wait_for_selector(".dataset-status.error")
    assert page.is_hidden("#dataset-detail")
    page.locator(".dataset-item").first.click()
    page.click("#dataset-detail-add")
    page.wait_for_function("() => EasyGEE.getProjectState().layers.length === 1")
    page.click("#dataset-detail-add")
    page.wait_for_selector(".layers-panel.open")
    assert len(requests) == 2
    page.click("#inspector-btn")
    with page.expect_download() as download:
        page.click("#download-btn")
    state = json.loads(download.value.path().read_text(encoding="utf-8"))
    assert [row["id"] for row in state["layers"]] == ["preview"]


def test_carto_key_gate_preserves_map_and_never_exports_key(page):
    page.click("#basemap-btn")
    page.click('[data-basemap="CartoLight"]')
    assert page.is_visible("#carto-key")
    assert page.evaluate("EasyGEE.getCurrentBasemap()") == "OSM"
    page.keyboard.press("Escape")
    assert page.is_visible(".basemap-panel")
    page.click('[data-basemap-overlay="CartoDark"]')
    page.fill("#carto-key", "offline-test-only")
    page.press("#carto-key", "Enter")
    page.wait_for_selector(".layers-panel.open")
    assert page.evaluate("EasyGEE.getCurrentBasemap()") == "OSM"
    state = page.evaluate("EasyGEE.getProjectState()")
    assert state["layers"][0]["sourceId"] == "CartoDark"
    assert "offline-test-only" not in json.dumps(state)
    assert "offline-test-only" not in page.evaluate("JSON.stringify([localStorage,sessionStorage])")
    assert page.is_visible("#carto-credit")


def test_undo_last_line_sends_explicit_clear_after_inflight_save(page):
    pending = []
    page.route("**/api/session/state", lambda route: pending.append(route), times=1)
    page.click("#measure-btn")
    page.mouse.click(100, 130)
    with page.expect_request("**/api/session/state") as saving:
        page.mouse.click(280, 200)
    assert len(saving.value.post_data_json["state"]["measurements"]) == 1
    page.click("#measure-undo-btn")
    with page.expect_request("**/api/session/state") as clearing:
        pending[0].fulfill(json={"ok": True})
    cleared = clearing.value.post_data_json["state"]
    assert cleared["measurements"] == []
    assert cleared["sessionReason"] == "measurements-cleared"
