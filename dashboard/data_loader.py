"""Load and prepare dashboard datasets."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from dashboard.config import (
    BASE_DIR,
    DRIVER_MASTER_PATH,
    PERFORMANCE_SUMMARY_PATH,
    RIDE_REQUESTS_PATH,
    SUSPICIOUS_REPORT_PATH,
)
from ride_processor.logger import setup_logger
from ride_processor.processor import RideProcessor

logger = setup_logger("dashboard")


@dataclass
class DashboardData:
    """Container for all dashboard data frames and summaries."""

    ride_requests: pd.DataFrame
    driver_master: pd.DataFrame
    valid_rides: pd.DataFrame
    rejected_rides: pd.DataFrame
    suspicious_report: pd.DataFrame
    performance_summary: dict
    enriched_valid_rides: pd.DataFrame
    rapid_activity_ids: set[str]
    performance_df: pd.DataFrame


def _load_performance_json(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def _performance_to_dataframe(summary: dict, driver_master: pd.DataFrame) -> pd.DataFrame:
    if not summary:
        return pd.DataFrame(
            columns=[
                "driver_id",
                "driver_name",
                "status",
                "total_completed_rides",
                "total_revenue",
            ]
        )

    rows = []
    for driver_id, metrics in summary.items():
        name = ""
        status = "UNKNOWN"
        if driver_id in driver_master["driver_id"].values:
            row = driver_master.loc[driver_master["driver_id"] == driver_id].iloc[0]
            name = row["driver_name"]
            status = row["status"]
        rows.append(
            {
                "driver_id": driver_id,
                "driver_name": name,
                "status": status,
                "total_completed_rides": metrics["total_completed_rides"],
                "total_revenue": metrics["total_revenue"],
            }
        )
    return pd.DataFrame(rows)


def _enrich_valid_rides(
    valid_rides: pd.DataFrame,
    suspicious_report: pd.DataFrame,
    rapid_activity_ids: set[str],
    driver_master: pd.DataFrame,
) -> pd.DataFrame:
    if valid_rides.empty:
        return valid_rides.copy()

    enriched = valid_rides.copy()
    enriched["ride_time"] = pd.to_datetime(enriched["ride_time"])
    enriched["fare_amount"] = enriched["fare_amount"].astype(float)

    flag_map = {}
    if not suspicious_report.empty:
        flag_map = dict(zip(suspicious_report["ride_id"], suspicious_report["fraud_flag"]))

    enriched["fraud_flag"] = enriched["ride_id"].map(flag_map).fillna("")
    enriched["is_suspicious"] = enriched["fraud_flag"].str.contains("SUSPICIOUS", na=False)
    enriched["is_rapid"] = enriched["ride_id"].isin(rapid_activity_ids)
    enriched["ride_status"] = enriched.apply(
        lambda r: "Suspicious"
        if r["is_suspicious"]
        else ("Rapid Activity" if r["is_rapid"] else "Normal"),
        axis=1,
    )

    name_map = dict(zip(driver_master["driver_id"], driver_master["driver_name"]))
    status_map = dict(zip(driver_master["driver_id"], driver_master["status"]))
    enriched["driver_name"] = enriched["driver_id"].map(name_map).fillna("Unknown")
    enriched["driver_status"] = enriched["driver_id"].map(status_map).fillna("UNKNOWN")

    return enriched.sort_values("ride_time")


def load_dashboard_data(
    suspicious_path: Path = SUSPICIOUS_REPORT_PATH,
    performance_path: Path = PERFORMANCE_SUMMARY_PATH,
    ride_requests_path: Path = RIDE_REQUESTS_PATH,
    driver_master_path: Path = DRIVER_MASTER_PATH,
) -> DashboardData:
    """Load CSV/JSON outputs and process rides for full analytics."""
    logger.info("Loading dashboard data from %s", BASE_DIR)

    ride_requests = pd.read_csv(ride_requests_path)
    driver_master = pd.read_csv(driver_master_path)

    processor = RideProcessor(
        driver_master_path=driver_master_path,
        ride_requests_path=ride_requests_path,
    )
    _, computed_performance = processor.process()

    # Prefer generated files when present; fall back to in-memory processing
    if suspicious_path.exists():
        suspicious_report = pd.read_csv(suspicious_path)
    else:
        suspicious_report = processor.fraud_detector.build_suspicious_report(
            processor.valid_rides,
            processor.fraud_detector.detect_rapid_activity(processor.valid_rides),
        )

    performance_summary = _load_performance_json(performance_path) or computed_performance

    rapid_activity_ids = processor.fraud_detector.detect_rapid_activity(processor.valid_rides)
    rejected_df = pd.DataFrame(processor.rejected_rides)

    enriched = _enrich_valid_rides(
        processor.valid_rides,
        suspicious_report,
        rapid_activity_ids,
        driver_master,
    )

    performance_df = _performance_to_dataframe(performance_summary, driver_master)

    logger.info(
        "Dashboard data ready: %d requests, %d valid, %d suspicious",
        len(ride_requests),
        len(processor.valid_rides),
        len(suspicious_report),
    )

    return DashboardData(
        ride_requests=ride_requests,
        driver_master=driver_master,
        valid_rides=processor.valid_rides,
        rejected_rides=rejected_df,
        suspicious_report=suspicious_report,
        performance_summary=performance_summary,
        enriched_valid_rides=enriched,
        rapid_activity_ids=rapid_activity_ids,
        performance_df=performance_df,
    )
