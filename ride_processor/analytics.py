"""Driver performance analytics."""

import json
from pathlib import Path

import pandas as pd


class DriverAnalytics:
    """Calculates driver performance metrics from validated rides."""

    @staticmethod
    def calculate_performance(valid_rides: pd.DataFrame) -> dict:
        """
        Calculate total completed rides and revenue per driver.

        Returns:
            Dictionary keyed by driver_id with ride counts and revenue.
        """
        if valid_rides.empty:
            return {}

        summary: dict[str, dict[str, float | int]] = {}
        grouped = valid_rides.groupby("driver_id")

        for driver_id, rides in grouped:
            summary[str(driver_id)] = {
                "total_completed_rides": int(len(rides)),
                "total_revenue": float(rides["fare_amount"].astype(float).sum()),
            }

        return summary

    @staticmethod
    def save_performance_summary(summary: dict, output_path: Path) -> None:
        """Write driver performance summary to JSON."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8") as file:
            json.dump(summary, file, indent=2)
