"""Fraud pattern detection for validated ride records."""

from datetime import timedelta

import pandas as pd

from ride_processor.config import (
    RAPID_ACTIVITY_MIN_RIDES,
    RAPID_ACTIVITY_WINDOW_MINUTES,
    SUSPICIOUS_FARE_THRESHOLD,
)


class FraudDetector:
    """Detects suspicious fares and rapid driver activity."""

    def detect_suspicious_fare(self, ride: pd.Series) -> bool:
        """Return True if fare exceeds the suspicious threshold."""
        return float(ride["fare_amount"]) > SUSPICIOUS_FARE_THRESHOLD

    def detect_rapid_activity(self, valid_rides: pd.DataFrame) -> set[str]:
        """
        Flag ride IDs involved in rapid activity per driver.

        A driver with more than 2 rides within any 5-minute window is flagged.
        """
        if valid_rides.empty:
            return set()

        rides = valid_rides.copy()
        rides["ride_time"] = pd.to_datetime(rides["ride_time"])
        rides = rides.sort_values(["driver_id", "ride_time"])

        flagged_ride_ids: set[str] = set()
        window = timedelta(minutes=RAPID_ACTIVITY_WINDOW_MINUTES)

        for _, group in rides.groupby("driver_id"):
            times = group["ride_time"].tolist()
            ride_ids = group["ride_id"].tolist()

            for i in range(len(times)):
                window_end = times[i] + window
                count = sum(1 for t in times if times[i] <= t <= window_end)
                if count >= RAPID_ACTIVITY_MIN_RIDES:
                    for j, t in enumerate(times):
                        if times[i] <= t <= window_end:
                            flagged_ride_ids.add(ride_ids[j])

        return flagged_ride_ids

    def build_suspicious_report(
        self, valid_rides: pd.DataFrame, rapid_activity_ids: set[str]
    ) -> pd.DataFrame:
        """Build suspicious rides report with fraud flags."""
        if valid_rides.empty:
            return pd.DataFrame(
                columns=["ride_id", "driver_id", "fare_amount", "ride_time", "fraud_flag"]
            )

        report_rows = []
        for _, ride in valid_rides.iterrows():
            flags: list[str] = []
            if self.detect_suspicious_fare(ride):
                flags.append("SUSPICIOUS")
            if ride["ride_id"] in rapid_activity_ids:
                flags.append("RAPID_ACTIVITY")

            if flags:
                report_rows.append(
                    {
                        "ride_id": ride["ride_id"],
                        "driver_id": ride["driver_id"],
                        "fare_amount": float(ride["fare_amount"]),
                        "ride_time": pd.to_datetime(ride["ride_time"]).isoformat(),
                        "fraud_flag": "|".join(flags),
                    }
                )

        return pd.DataFrame(report_rows)
