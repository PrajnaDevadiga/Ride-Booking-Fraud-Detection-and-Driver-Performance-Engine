"""Entry point for the ride booking fraud detection engine."""

from pathlib import Path

from ride_processor.processor import RideProcessor


def main() -> None:
    base_dir = Path(__file__).parent
    processor = RideProcessor(
        driver_master_path=base_dir / "ride_driver_master.csv",
        ride_requests_path=base_dir / "ride_requests.csv",
    )
    processor.generate_reports(
        suspicious_output=base_dir / "suspicious_rides_report.csv",
        performance_output=base_dir / "driver_performance_summary.json",
    )


if __name__ == "__main__":
    main()
