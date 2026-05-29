"""Main ride processing orchestration."""

from pathlib import Path

import pandas as pd

from ride_processor.analytics import DriverAnalytics
from ride_processor.fraud_detector import FraudDetector
from ride_processor.logger import setup_logger
from ride_processor.validators import RideValidator


class RideProcessor:
    """Processes ride requests with validation, fraud detection, and analytics."""

    def __init__(
        self,
        driver_master_path: str | Path,
        ride_requests_path: str | Path,
    ):
        self.logger = setup_logger()
        self.driver_master = pd.read_csv(driver_master_path)
        self.ride_requests = pd.read_csv(ride_requests_path)
        self.validator = RideValidator(self.driver_master)
        self.fraud_detector = FraudDetector()
        self.analytics = DriverAnalytics()

        self.valid_rides = pd.DataFrame()
        self.rejected_rides: list[dict] = []

    def process(self) -> tuple[pd.DataFrame, dict]:
        """
        Validate rides, detect fraud, and compute driver performance.

        Returns:
            Tuple of (suspicious_report_df, driver_performance_summary).
        """
        valid_rows: list[pd.Series] = []

        for _, ride in self.ride_requests.iterrows():
            is_valid, reason = self.validator.validate(ride)
            if is_valid:
                valid_rows.append(ride)
                self.logger.info("Accepted ride %s", ride["ride_id"])
            else:
                self.rejected_rides.append(
                    {"ride_id": ride["ride_id"], "reason": reason}
                )
                self.logger.warning(
                    "Rejected ride %s: %s", ride["ride_id"], reason
                )

        self.valid_rides = pd.DataFrame(valid_rows) if valid_rows else pd.DataFrame(
            columns=self.ride_requests.columns
        )

        rapid_activity_ids = self.fraud_detector.detect_rapid_activity(self.valid_rides)
        suspicious_report = self.fraud_detector.build_suspicious_report(
            self.valid_rides, rapid_activity_ids
        )
        performance_summary = self.analytics.calculate_performance(self.valid_rides)

        self.logger.info(
            "Processing complete: %d valid, %d rejected, %d suspicious",
            len(self.valid_rides),
            len(self.rejected_rides),
            len(suspicious_report),
        )

        return suspicious_report, performance_summary

    def generate_reports(
        self,
        suspicious_output: str | Path = "suspicious_rides_report.csv",
        performance_output: str | Path = "driver_performance_summary.json",
    ) -> None:
        """Process rides and write output reports."""
        suspicious_report, performance_summary = self.process()

        suspicious_path = Path(suspicious_output)
        suspicious_path.parent.mkdir(parents=True, exist_ok=True)
        suspicious_report.to_csv(suspicious_path, index=False)
        self.logger.info("Wrote suspicious rides report to %s", suspicious_path)

        self.analytics.save_performance_summary(
            performance_summary, Path(performance_output)
        )
        self.logger.info("Wrote driver performance summary to %s", performance_output)
