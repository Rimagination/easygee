from __future__ import annotations

import argparse
import sys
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


def test_console_prioritizes_monthly_limit_without_guessing_monthly_usage():
    report = report_with_limit(36_000_000)
    report.live_quotas += quotas.normalize_quota_infos(
        [{"quotaDisplayName": f"Asset {i}", "metric": f"asset/{i}", "value": 1} for i in range(10)], "cloud"
    )
    report.usage_source = "monitoring"
    report.usage_rows = [quotas.UsageRow(quotas.MONTHLY_EECU_METRIC, "", "net_usage", "25", "", "")]
    state = console.quota_state_from_report(report)
    assert state["monthlyEecuLimitHours"] == 10_000
    assert state["tier"]["inferred"] and state["tier"]["name"] != "Partner"
    assert len(state["rows"]) == len(report.live_quotas)
    row = state["rows"][0]
    assert row["metric"] == quotas.MONTHLY_EECU_METRIC
    assert row["remaining"] == "N/A" and not row["usageKnown"]
    report.usage_rows.append(quotas.UsageRow(quotas.MONTHLY_EECU_METRIC, "", "usage", "9000000", "", ""))
    assert console.quota_state_from_report(report)["rows"][0]["percent"] == 25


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
