from __future__ import annotations

import argparse
import datetime as dt
import sys
from urllib.parse import parse_qs, urlsplit
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "easygee" / "scripts"))

import create_map_console as console
import show_ee_quotas as quotas


def report_with_limit(value, unit="s{CPU}"):
    rows = quotas.normalize_quota_infos([{
        "quotaDisplayName": "Noncommercial EECU-seconds per month",
        "metric": quotas.MONTHLY_EECU_METRIC, "metricUnit": unit, "value": value,
    }], "Cloud Quotas REST API")
    return quotas.QuotaReport(
        project="demo", service=quotas.DEFAULT_SERVICE, console_url="", live_source="Cloud Quotas REST API",
        live_quotas=rows, usage_source=None, usage_rows=[], default_quotas=[], commands=[], warnings=[],
    )


@pytest.mark.parametrize("raw, expected", [(0, 0), ("3,600,000", 1000), ("36000000", 10000),
                                           ("Unlimited", None), ("nan", None), ("-12", None)])
def test_monthly_hours_only_for_real_limits(raw, expected):
    assert quotas.report_to_json(report_with_limit(raw))["monthly_eecu_limit_hours"] == expected


def test_no_guess_for_unknown_units_or_ambiguous_limits():
    assert quotas.monthly_eecu_limit_hours(report_with_limit("1200", "hours")) is None
    report = report_with_limit("3600000")
    report.live_quotas += report_with_limit("36000000").live_quotas
    assert quotas.monthly_eecu_limit_hours(report) is None
    report.live_quotas.pop()
    report.live_source = None
    assert quotas.monthly_eecu_limit_hours(report) is None


@pytest.mark.parametrize("hours,band", [
    (150, "Community"), (1000, "Contributor"), (10_000, "Partner"), (100_000, "Partner"),
    (149.99, None), (500, None), (100_001, None), (0, None), (None, None),
])
def test_noncommercial_quota_bands_are_not_approval_status(hours, band):
    assert quotas.noncommercial_quota_band(hours) == band


def test_console_prioritizes_monthly_limit_without_guessing_monthly_usage():
    report = report_with_limit(36_000_000)
    report.live_quotas += quotas.normalize_quota_infos(
        [{"quotaDisplayName": f"Asset {i}", "metric": f"asset/{i}", "value": 1} for i in range(10)], "cloud"
    )
    report.usage_source = "monitoring"
    report.usage_rows = [quotas.UsageRow(quotas.MONTHLY_EECU_METRIC, "", "net_usage", "25", "", "")]
    state = console.quota_state_from_report(report)
    assert state["monthlyEecuLimitHours"] == 10_000
    assert state["tier"] == {"name": "Partner", "kind": "noncommercial", "source": "monthly_eecu_limit"}
    assert len(state["rows"]) == len(report.live_quotas)
    row = state["rows"][0]
    assert row["metric"] == quotas.MONTHLY_EECU_METRIC
    assert row["remaining"] == "N/A" and not row["usageKnown"]
    report.usage_rows.append(quotas.UsageRow(quotas.MONTHLY_EECU_METRIC, "", "usage", "9000000", "2026-11-02T18:00:00Z", ""))
    assert console.quota_state_from_report(report)["rows"][0]["percent"] == 25
    report.live_source = None
    assert console.quota_state_from_report(report)["tier"] is None


@pytest.mark.parametrize("now,expected", [
    ("2026-01-01T07:59", "2025-12-01T08:00"), ("2026-03-25T12:00", "2026-03-01T08:00"),
    ("2026-04-01T06:59", "2026-03-01T08:00"), ("2026-04-01T07:00", "2026-04-01T07:00"),
    ("2026-11-02T08:00", "2026-11-01T07:00"), ("2026-12-01T08:00", "2026-12-01T08:00"),
])
def test_pacific_month_boundary_including_hosts_without_tzdata(now, expected, monkeypatch):
    def missing(key):
        raise quotas.ZoneInfoNotFoundError(key)

    instant = dt.datetime.fromisoformat(now + "+00:00")
    start = dt.datetime.fromisoformat(expected + "+00:00")
    assert quotas.pacific_month_start(instant) == start
    monkeypatch.setattr(quotas, "ZoneInfo", missing)
    assert quotas.pacific_month_start(instant) == start


def test_cloud_monthly_gauge_and_completed_requests_are_independent(monkeypatch):
    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz):
            return cls(2026, 12, 12, 10, tzinfo=tz)

    monkeypatch.setattr(quotas.dt, "datetime", Clock)
    calls = []
    monkeypatch.setattr(quotas, "get_access_token", lambda *_: ("test", None))

    def fake(url, token):
        query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        calls.append(query)
        filt = query["filter"]
        assert 'project="demo"' in filt
        if quotas.MONTHLY_EECU_METRIC in filt:
            assert query["pageSize"] == "1" and 'location="global"' in filt
            assert "aggregation.perSeriesAligner" not in query
            return {"nextPageToken": "older", "timeSeries": [{"metricKind": "GAUGE", "points": [
                {"interval": {"endTime": query["interval.endTime"]}, "value": {"int64Value": "0"}}
            ]}]}
        if quotas.COMPLETED_EECU_METRIC in filt:
            assert query["aggregation.perSeriesAligner"] == "ALIGN_SUM"
            assert query["aggregation.crossSeriesReducer"] == "REDUCE_SUM"
            return {"unit": "s{CPU}", "timeSeries": [{"metricKind": "DELTA", "points": [
                {"interval": {"startTime": query["interval.startTime"], "endTime": query["interval.endTime"]},
                 "value": {"doubleValue": 7200}}
            ]}]}
        return {"timeSeries": [{"metric": {"labels": {"quota_metric": quotas.MONTHLY_EECU_METRIC}},
                               "points": [{"value": {"int64Value": "9999"}}]}]}

    monkeypatch.setattr(quotas, "fetch_json", fake)
    report = report_with_limit("36000000")
    report.usage_rows, error = quotas.monitoring_usage_rows("cli", "demo", quotas.DEFAULT_SERVICE, 1)
    report.usage_source = "Cloud Monitoring API"
    state = console.quota_state_from_report(report)
    assert not error and len(calls) == 4
    assert calls[0]["interval.startTime"] == calls[1]["interval.startTime"]
    assert calls[0]["interval.startTime"] == "2026-12-01T08:00:00+00:00"
    assert state["monthlyEecuUsageHours"] == 0 and state["monthlyEecuCompletedHours"] == 2
    assert state["rows"][0]["percent"] == 0
    report.usage_rows = [r for r in report.usage_rows if r.quota_metric == quotas.COMPLETED_EECU_METRIC]
    state = console.quota_state_from_report(report)
    assert state["monthlyEecuUsageHours"] is None and state["rows"][0]["remaining"] == "N/A"


def test_monthly_counter_rejects_stale_or_partial_results(monkeypatch):
    end = dt.datetime(2026, 4, 1, 8, tzinfo=dt.timezone.utc)
    point = {"interval": {"endTime": "2026-04-01T06:59:59Z"}, "value": {"int64Value": "33"}}
    data = {"timeSeries": [{"metricKind": "GAUGE", "points": [point]}]}
    monkeypatch.setattr(quotas, "fetch_json", lambda *_: data)
    assert quotas.monthly_usage_row("url", "test", "demo", end, completed=False) is None
    point["interval"]["endTime"] = "2026-04-01T07:59:59Z"
    data["executionErrors"] = [{"code": 7}]
    assert quotas.monthly_usage_row("url", "test", "demo", end, completed=False) is None


def test_missing_slot_usage_and_daily_deltas_never_supply_a_balance():
    report = report_with_limit(36_000_000)
    report.usage_source = "Cloud Monitoring API"
    daily = quotas.DEFAULT_SERVICE + "/daily_eecu_usage_time"
    slot = quotas.DEFAULT_SERVICE + "/bigquery_slot_usage_time"
    report.live_quotas += quotas.normalize_quota_infos([
        {"metric": metric, "metricUnit": "s{CPU}", "value": "1260000"} for metric in (daily, slot)
    ], report.live_source)
    report.usage_rows.append(quotas.UsageRow(daily, "", "net_usage", "5", "", ""))
    state = console.quota_state_from_report(report)
    assert all(not row["usageKnown"] and row["remaining"] == "N/A" for row in state["rows"])


def test_offline_report_never_initializes_or_probes_project(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("unexpected live request")

    monkeypatch.setattr(quotas.easygee_project, "project_from_env", lambda: None)
    monkeypatch.setattr(quotas.easygee_project, "project_from_settings", lambda: None)
    monkeypatch.setattr(quotas.easygee_project, "resolve_project", forbidden)
    monkeypatch.setattr(quotas, "find_gcloud", lambda: "gcloud")
    monkeypatch.setattr(quotas, "run_gcloud", forbidden)
    report = quotas.build_report(argparse.Namespace(service=None, project=None, console_url=None, no_live=True))
    assert report.project is None and report.live_source is None
