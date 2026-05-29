"""Pytest hooks for generating structured test case reports."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
_test_case_results: list[dict] = []

TEST_CASE_CATALOG: dict[str, str] = {
    "test_invalid_driver_rejected": "Reject ride when driver_id is not in master file",
    "test_suspended_driver_rejected": "Reject ride when driver status is SUSPENDED",
    "test_invalid_timestamp_rejected": "Reject ride when ride_time is invalid",
    "test_negative_fare_rejected": "Reject ride when fare_amount is negative",
    "test_invalid_fare_string_rejected": "Reject ride when fare_amount is not numeric",
    "test_null_timestamp_rejected": "Reject ride when ride_time is null",
    "test_zero_fare_rejected": "Reject ride when fare_amount is zero",
    "test_valid_ride_accepted": "Accept ride when all business rules pass",
    "test_suspicious_high_fare_detection": "Flag rides with fare greater than 3000 as SUSPICIOUS",
    "test_fare_at_threshold_not_suspicious": "Do not flag rides with fare equal to 3000",
    "test_rapid_activity_detection": "Flag driver with more than 2 rides within 5 minutes",
    "test_combined_fraud_flags": "Flag ride with both SUSPICIOUS and RAPID_ACTIVITY",
    "test_driver_revenue_calculation": "Calculate accurate total revenue per driver",
    "test_analytics_empty_rides": "Return empty summary when no valid rides exist",
    "test_empty_suspicious_report": "Return empty suspicious report for no valid rides",
    "test_logger_reuse": "Return existing logger instance on repeated setup",
    "test_main_entry_point": "Execute main entry point without errors",
    "test_integration_with_sample_data": "End-to-end processing with project CSV fixtures",
}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo) -> None:
    """Capture per-test results for the test case report."""
    outcome = yield
    report = outcome.get_result()

    if report.when != "call":
        return

    test_name = item.name
    status = report.outcome.upper() if report.outcome else "UNKNOWN"
    duration_ms = round(report.duration * 1000, 2) if report.duration is not None else 0.0

    _test_case_results.append(
        {
            "test_case_id": f"TC-{len(_test_case_results) + 1:03d}",
            "test_name": test_name,
            "description": TEST_CASE_CATALOG.get(
                test_name, (item.obj.__doc__ or "").strip() or "No description"
            ),
            "module": item.module.__name__ if item.module else "",
            "status": status,
            "duration_ms": duration_ms,
            "error_message": str(report.longrepr) if report.failed else "",
        }
    )


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Write test case report artifacts after the test session."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    passed = sum(1 for r in _test_case_results if r["status"] == "PASSED")
    failed = sum(1 for r in _test_case_results if r["status"] == "FAILED")
    skipped = sum(1 for r in _test_case_results if r["status"] == "SKIPPED")
    total = len(_test_case_results)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_tests": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "exit_status": exitstatus,
        "test_cases": _test_case_results,
    }

    json_path = REPORTS_DIR / "test_case_report.json"
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)

    csv_path = REPORTS_DIR / "test_case_report.csv"
    fieldnames = [
        "test_case_id",
        "test_name",
        "description",
        "module",
        "status",
        "duration_ms",
        "error_message",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(_test_case_results)
