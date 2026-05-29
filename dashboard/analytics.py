"""Analytics computations for dashboard KPIs and insights."""

from __future__ import annotations

import pandas as pd

from dashboard.config import FRAUD_CATEGORIES
from dashboard.data_loader import DashboardData


def compute_kpis(data: DashboardData) -> dict[str, int | float]:
    """Compute top-level KPI metrics."""
    suspicious = data.suspicious_report
    rapid_cases = 0
    if not suspicious.empty and "fraud_flag" in suspicious.columns:
        rapid_cases = suspicious["fraud_flag"].str.contains("RAPID_ACTIVITY", na=False).sum()

    total_revenue = 0.0
    if not data.enriched_valid_rides.empty:
        total_revenue = float(data.enriched_valid_rides["fare_amount"].sum())

    active_drivers = int(
        data.driver_master.loc[
            data.driver_master["status"].str.upper() == "ACTIVE", "driver_id"
        ].nunique()
    )

    invalid_count = len(data.rejected_rides)

    return {
        "total_requests": len(data.ride_requests),
        "total_valid": len(data.valid_rides),
        "invalid_records": invalid_count,
        "suspicious_count": len(suspicious),
        "rapid_activity_cases": int(rapid_cases),
        "total_revenue": total_revenue,
        "active_drivers": active_drivers,
    }


def get_driver_profile(data: DashboardData, driver_id: str) -> dict | None:
    """Build driver detail metrics for search/selection."""
    master = data.driver_master
    match = master[master["driver_id"] == driver_id]
    if match.empty:
        return None

    driver_row = match.iloc[0]
    perf = data.performance_df[data.performance_df["driver_id"] == driver_id]
    driver_rides = data.enriched_valid_rides[
        data.enriched_valid_rides["driver_id"] == driver_id
    ]

    suspicious_count = int(driver_rides["is_suspicious"].sum()) if not driver_rides.empty else 0
    rapid_count = int(driver_rides["is_rapid"].sum()) if not driver_rides.empty else 0
    total_rides = int(perf["total_completed_rides"].iloc[0]) if not perf.empty else 0
    total_revenue = float(perf["total_revenue"].iloc[0]) if not perf.empty else 0.0
    avg_fare = float(driver_rides["fare_amount"].mean()) if not driver_rides.empty else 0.0

    return {
        "driver_id": driver_id,
        "driver_name": driver_row["driver_name"],
        "status": driver_row["status"],
        "rating": driver_row.get("rating", "N/A"),
        "total_completed_rides": total_rides,
        "total_revenue": total_revenue,
        "suspicious_ride_count": suspicious_count,
        "rapid_activity_flags": rapid_count,
        "average_fare": round(avg_fare, 2),
    }


def fraud_category_distribution(suspicious_report: pd.DataFrame) -> pd.DataFrame:
    """Expand pipe-separated fraud flags into category counts."""
    if suspicious_report.empty:
        return pd.DataFrame(columns=["category", "count"])

    counts: dict[str, int] = {}
    for flags in suspicious_report["fraud_flag"].fillna(""):
        for flag in str(flags).split("|"):
            flag = flag.strip()
            if not flag:
                continue
            label = FRAUD_CATEGORIES.get(flag, flag)
            counts[label] = counts.get(label, 0) + 1

    return pd.DataFrame(
        [{"category": k, "count": v} for k, v in counts.items()]
    )


def suspicious_vs_normal_counts(enriched: pd.DataFrame) -> pd.DataFrame:
    """Count normal vs any flagged rides."""
    if enriched.empty:
        return pd.DataFrame({"type": ["Normal", "Flagged"], "count": [0, 0]})

    flagged = enriched["fraud_flag"].astype(str).str.len() > 0
    return pd.DataFrame(
        {
            "type": ["Normal", "Flagged"],
            "count": [int((~flagged).sum()), int(flagged.sum())],
        }
    )


def top_suspicious_drivers(suspicious_report: pd.DataFrame, top_n: int = 5) -> pd.DataFrame:
    if suspicious_report.empty:
        return pd.DataFrame(columns=["driver_id", "suspicious_rides"])
    return (
        suspicious_report.groupby("driver_id")
        .size()
        .reset_index(name="suspicious_rides")
        .sort_values("suspicious_rides", ascending=False)
        .head(top_n)
    )


def build_rapid_activity_timeline(enriched: pd.DataFrame) -> pd.DataFrame:
    """Rides involved in rapid activity windows for timeline visualization."""
    rapid = enriched[enriched["is_rapid"]].copy()
    if rapid.empty:
        return pd.DataFrame(
            columns=["ride_id", "driver_id", "driver_name", "ride_time", "fare_amount"]
        )
    return rapid[["ride_id", "driver_id", "driver_name", "ride_time", "fare_amount"]]


def rapid_activity_by_driver(enriched: pd.DataFrame) -> pd.DataFrame:
    if enriched.empty:
        return pd.DataFrame(columns=["driver_id", "driver_name", "rapid_ride_count"])
    rapid = enriched[enriched["is_rapid"]]
    if rapid.empty:
        return pd.DataFrame(columns=["driver_id", "driver_name", "rapid_ride_count"])
    return (
        rapid.groupby(["driver_id", "driver_name"])
        .size()
        .reset_index(name="rapid_ride_count")
        .sort_values("rapid_ride_count", ascending=False)
    )


def revenue_trend(enriched: pd.DataFrame) -> pd.DataFrame:
    if enriched.empty:
        return pd.DataFrame(columns=["ride_time", "revenue"])
    trend = (
        enriched.groupby(enriched["ride_time"].dt.floor("h"))["fare_amount"]
        .sum()
        .reset_index()
        .rename(columns={"ride_time": "period", "fare_amount": "revenue"})
    )
    return trend


def high_fare_drivers(enriched: pd.DataFrame, threshold: float = 3000) -> pd.DataFrame:
    if enriched.empty:
        return pd.DataFrame(columns=["driver_id", "driver_name", "max_fare", "high_fare_rides"])
    high = enriched[enriched["fare_amount"] > threshold]
    if high.empty:
        return pd.DataFrame(columns=["driver_id", "driver_name", "max_fare", "high_fare_rides"])
    return (
        high.groupby(["driver_id", "driver_name"])
        .agg(max_fare=("fare_amount", "max"), high_fare_rides=("ride_id", "count"))
        .reset_index()
        .sort_values("max_fare", ascending=False)
    )


def fraud_trend_over_time(suspicious_report: pd.DataFrame) -> pd.DataFrame:
    if suspicious_report.empty:
        return pd.DataFrame(columns=["period", "fraud_cases"])
    df = suspicious_report.copy()
    df["ride_time"] = pd.to_datetime(df["ride_time"])
    return (
        df.groupby(df["ride_time"].dt.floor("h"))
        .size()
        .reset_index(name="fraud_cases")
        .rename(columns={"ride_time": "period"})
    )


def ride_frequency_trend(enriched: pd.DataFrame) -> pd.DataFrame:
    if enriched.empty:
        return pd.DataFrame(columns=["period", "ride_count"])
    return (
        enriched.groupby(enriched["ride_time"].dt.floor("h"))
        .size()
        .reset_index(name="ride_count")
        .rename(columns={"ride_time": "period"})
    )


def build_fraud_heatmap_data(enriched: pd.DataFrame) -> pd.DataFrame:
    """Driver vs hour-of-day ride counts for heatmap."""
    if enriched.empty:
        return pd.DataFrame(columns=["driver_id", "hour", "ride_count"])
    df = enriched.copy()
    df["hour"] = df["ride_time"].dt.hour
    return (
        df.groupby(["driver_id", "hour"])
        .size()
        .reset_index(name="ride_count")
    )
