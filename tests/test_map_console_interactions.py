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
def page(browser, monkeypatch, request):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import create_map_console as console

    state = console.sample_state("ui-test", "Map Console")
    state["catalogSource"]["localOnly"] = True
    html = console.render_html(state, "/leaflet.js", "/pmtiles.js")
    touch = getattr(request, "param", None)
    tab = browser.new_page(viewport=touch or {"width": 480, "height": 670},
                           has_touch=bool(touch), reduced_motion="reduce")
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
    page.locator(".dataset-open").first.press("Enter")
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


def test_keyboard_import_catalog_and_capture_focus(page):
    page.press("#upload-btn", "Enter")
    assert page.evaluate("document.activeElement.id") == "upload-choose"
    with page.expect_file_chooser() as chooser:
        page.keyboard.press("Enter")
    chooser.value.set_files([])
    page.keyboard.press("Escape")
    page.press("#data-btn", "Enter")
    assert page.evaluate("document.activeElement.id") == "dataset-search"
    assert not page.locator(".dataset-item[role=button] button, .dataset-item button button").count()
    page.locator(".dataset-open").first.press("Space")
    assert page.evaluate("document.activeElement.id") == "dataset-detail-close"
    page.keyboard.press("Escape")
    assert page.locator(".dataset-open:focus").count() == 1
    page.keyboard.press("Escape")
    for button in ("draw-aoi-btn", "measure-btn"):
        page.press("#" + button, "Enter")
        assert page.locator("#capture-tools :focus").count() == 1
        page.keyboard.press("Escape")
        assert page.evaluate("document.activeElement.id") == button


@pytest.mark.parametrize("page", [{"width": 320, "height": 568}], indirect=True)
def test_touch_targets_mobile_filters_and_layer_position(page):
    assert page.locator(".tool-rail .icon-btn").evaluate_all(
        "all => all.length === 11 && all.every(el => el.offsetWidth >= 48 && el.offsetHeight >= 48)"
    )
    page.tap("#data-btn")
    assert page.is_visible("#catalog-category") and page.is_visible("#catalog-type")
    page.select_option("#catalog-type", "favorites")
    assert not page.locator(".dataset-open").count()
    page.select_option("#catalog-type", "all")
    page.select_option("#catalog-category", index=1)
    assert page.locator(".dataset-open").count() and page.input_value("#catalog-category") != "all"
    page.tap("#layers-btn")
    page.evaluate("""() => EasyGEE.addGeneratedLayer({
        id:'second', type:'ee-raster', name:'Example', dataset:'TEST/1', tileUrl:'/tiles/{z}/{x}/{y}.png'
    })""")
    rows = page.locator('.layer-item[data-reorderable="true"]')
    order = rows.evaluate_all("items => items.map(item => item.dataset.layer)")
    assert len(order) == 2
    assert page.locator('.layer-visibility').first.bounding_box()["width"] >= 48
    assert page.locator('[data-action="opacity"]').first.get_attribute('aria-label')
    rows.first.locator(".layer-drag-handle").tap()
    page.select_option(".layer-order", index=1)
    assert rows.evaluate_all("items => items.map(item => item.dataset.layer)") == order[::-1]
    assert rows.last.locator(".layer-drag-handle:focus").count() == 1
    assert page.evaluate("document.querySelector('.layers-panel').scrollWidth <= document.querySelector('.layers-panel').clientWidth")


def test_drive_opens_once_and_keeps_the_map(page):
    page.context.route("https://drive.google.com/**", lambda route: route.fulfill(body="Offline Drive"))
    original = page.url
    with page.expect_popup() as other:
        page.click("#drive-btn")
    other.value.wait_for_load_state()
    assert other.value.url.startswith("https://drive.google.com/")
    assert not other.value.evaluate("Boolean(window.opener)")
    assert page.url == original and len(page.context.pages) == 2
    other.value.close()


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


def test_project_views_are_read_only_and_keep_ledger_separate(page):
    reads = []

    def handler(route):
        args = route.request.post_data_json
        reads.append(args)
        key = (args["family"], args["action"])
        fake = {
            ("assets", "list"): {"assets": [{"name": "projects/ui-test/assets/sample", "type": "FOLDER"}]},
            ("assets", "quota"): {"asset_count": {"usage": 5, "limit": 10}, "asset_size": {"usage": 0, "limit": 32}},
            ("tasks", "list"): {"tasks": [{"description": "One", "name": "op", "state": "FAILED"}], "total_matched": 1},
            ("download", "jobs"): {"jobs": [{"job": "offline", "folder": "One", "submitted": 1, "images": 4}]},
            ("quota", "history"): {"batch_eecu_hours": 0},
        }
        route.fulfill(json={"ok": True, **fake[key]})

    page.route("**/api/project/read", handler)
    page.click("#layers-btn")
    assert not reads
    page.click('[data-project-tab="assets"]')
    page.click("#project-items button")
    assert page.input_value("#project-parent").endswith("/sample")
    page.click("#project-storage")
    page.wait_for_selector('#project-items :text("5 / 10")')
    page.click('[data-project-tab="tasks"]')
    page.wait_for_selector('#project-items :text("FAILED")')
    page.click('[data-project-tab="jobs"]')
    page.wait_for_selector('#project-items :text("offline")')
    assert "FAILED" not in page.inner_text("#project-items")
    assert page.evaluate("document.querySelector('.layers-panel').scrollWidth <= document.querySelector('.layers-panel').clientWidth")
    page.click("#quota-btn")
    page.click("#usage-read")
    page.wait_for_selector('#usage-result:text("0 EECU-h")')
    assert all("apply" not in r for r in reads)


def test_monthly_quota_refresh_readings_and_errors(page):
    data = dict(project="ui-test", status="live-with-usage", refreshedAt="2026-03-02T00:15:00Z",
                monthlyEecuLimitHours=10_000, monthlyEecuUsageHours=0, monthlyEecuUsageAsOf="2026-03-01T09:00:00Z",
                monthlyEecuCompletedHours=12.5, monthlyEecuCompletedThrough="2026-03-02T00:10:00Z",
                tier={"name": "Partner", "source": "monthly_eecu_limit"},
                rows=[{"name": "Monthly", "metric": "earthengine.googleapis.com/monthly_eecu_usage_time"},
                      {"name": "BigQuery", "metric": "earthengine.googleapis.com/bigquery_slot_usage_time",
                       "limit": "1260000 s{CPU}", "usageKnown": False}])
    requests = []

    def handle(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json={"ok": True, "quota": data})

    page.route("**/api/project/read", handle)
    page.click("#quota-btn")
    assert not requests and page.is_hidden("#quota-month")
    page.click("#quota-refresh")
    page.wait_for_selector('#quota-tier:text("Partner")')
    assert requests == [dict(project="ui-test", family="quota", action="summary", params={})]
    assert page.inner_text("#quota-tier") == "Partner" and not page.get_attribute("#quota-tier", "href")
    assert page.get_attribute("#quota-manage", "href").endswith("/manage-tier?project=ui-test")
    assert "新标签页" in page.get_attribute("#quota-manage", "aria-label")
    assert page.locator("#basemap-source-link svg").count() == 0
    assert page.inner_text("#quota-volume") == "0" and "10,000" in page.inner_text("#quota-left")
    assert "350 槽小时" in page.inner_text("#quota-list")
    assert "推测" not in page.inner_text(".bottom") and "Monthly" not in page.inner_text("#quota-list")
    page.click("#quota-attribution")
    assert "12.5" in page.inner_text("#quota-completed")
    page.set_viewport_size({"width": 360, "height": 640})
    page.click("#lang-btn")
    assert page.inner_text("#quota-tier") == "Partner"
    assert "new tab" in page.get_attribute("#quota-manage", "aria-label")
    assert "350 slot-h" in page.inner_text("#quota-list")
    assert page.evaluate("document.querySelector('.bottom-section').scrollWidth <= document.querySelector('.bottom-section').clientWidth")
    data["monthlyEecuUsageHours"] = None
    page.click("#quota-refresh")
    page.wait_for_selector('#quota-left:text("No monthly quota reading")')
    assert page.is_hidden("#quota-month-meter") and page.inner_text("#quota-volume") == "10,000"
    data["project"] = "other-project"
    page.click("#quota-refresh")
    page.wait_for_selector('#quota-refresh-status:text("Refresh failed")')
    assert page.inner_text("#quota-volume") == "10,000"


def test_compare_restores_tiles_and_sampling_requires_a_click(page):
    page.set_viewport_size({"width": 1152, "height": 760})
    page.evaluate("""() => {
      for (const year of [2021, 2023]) EasyGEE.addGeneratedLayer({
        id: 'demo' + year, type:'ee-raster', name:'Example ' + year, dataset:'TEST/' + year,
        recipe:{kind:'preview',startDate: year + '-01-01'}, tileUrl:'/tiles/{z}/{x}/{y}.png'
      });
    }""")
    before = page.evaluate("EasyGEE.getProjectState().layers")
    page.click("#layers-btn")
    page.select_option("#compare-mode", "swipe")
    assert page.locator('.leaflet-layer[style*="clip-path"]').count() == 2
    page.select_option("#compare-mode", "time")
    assert "2021" in page.text_content("#compare-label")
    page.press("#compare-range", "ArrowRight")
    assert "2023" in page.text_content("#compare-label")
    page.keyboard.press("Escape")
    assert page.locator('.leaflet-layer[style*="clip-path"],.leaflet-layer[style*="visibility: hidden"]').count() == 0
    assert page.evaluate("EasyGEE.getProjectState().layers") == before
    samples = []

    def sample(route):
        samples.append(route.request.post_data_json)
        route.fulfill(json={"ok": True, "method": "image", "scale": 30, "values": {"band": 0}})

    page.route("**/api/project/read", sample)
    page.click("#inspector-btn")
    assert page.is_disabled("#pixel-read")
    page.mouse.click(280, 230)
    assert not samples
    page.click("#pixel-read")
    page.wait_for_selector('#pixel-result:text("band")')
    assert samples[0]["params"]["datasetId"] == "TEST/2023"
    assert "0" in page.inner_text("#pixel-result")
