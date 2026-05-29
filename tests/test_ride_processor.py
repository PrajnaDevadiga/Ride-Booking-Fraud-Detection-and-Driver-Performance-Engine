"""Mandatory unit tests for ride booking fraud detection."""

import json
from pathlib import Path

import pandas as pd
import pytest

from ride_processor.analytics import DriverAnalytics
from ride_processor.fraud_detector import FraudDetector
from ride_processor.processor import RideProcessor
from ride_processor.validators import RideValidator


@pytest.fixture
def driver_master() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "driver_id": ["DRV001", "DRV002", "DRV003"],
            "driver_name": ["Rahul", "Sneha", "Kiran"],
            "status": ["ACTIVE", "ACTIVE", "SUSPENDED"],
            "rating": [4.8, 4.5, 3.9],
        }
    )


@pytest.fixture
def validator(driver_master: pd.DataFrame) -> RideValidator:
    return RideValidator(driver_master)


def test_invalid_driver_rejected(validator: RideValidator) -> None:
    ride = pd.Series(
        {
            "ride_id": "RID999",
            "driver_id": "DRV_UNKNOWN",
            "fare_amount": 100,
            "ride_time": "2025-05-01 10:00:00",
        }
    )
    is_valid, reason = validator.validate(ride)
    assert is_valid is False
    assert reason == "INVALID_DRIVER"


def test_suspended_driver_rejected(validator: RideValidator) -> None:
    ride = pd.Series(
        {
            "ride_id": "RID003",
            "driver_id": "DRV003",
            "fare_amount": 220,
            "ride_time": "2025-05-01 10:15:00",
        }
    )
    is_valid, reason = validator.validate(ride)
    assert is_valid is False
    assert reason == "SUSPENDED_DRIVER"


def test_invalid_timestamp_rejected(validator: RideValidator) -> None:
    ride = pd.Series(
        {
            "ride_id": "RID005",
            "driver_id": "DRV001",
            "fare_amount": 450,
            "ride_time": "invalid_date",
        }
    )
    is_valid, reason = validator.validate(ride)
    assert is_valid is False
    assert reason == "INVALID_TIMESTAMP"


def test_negative_fare_rejected(validator: RideValidator) -> None:
    ride = pd.Series(
        {
            "ride_id": "RID004",
            "driver_id": "DRV001",
            "fare_amount": -100,
            "ride_time": "2025-05-01 10:20:00",
        }
    )
    is_valid, reason = validator.validate(ride)
    assert is_valid is False
    assert reason == "INVALID_FARE"


def test_invalid_fare_string_rejected(validator: RideValidator) -> None:
    ride = pd.Series(
        {
            "ride_id": "RID012",
            "driver_id": "DRV001",
            "fare_amount": "not_a_number",
            "ride_time": "2025-05-01 11:00:00",
        }
    )
    is_valid, reason = validator.validate(ride)
    assert is_valid is False
    assert reason == "INVALID_FARE"


def test_null_timestamp_rejected(validator: RideValidator) -> None:
    ride = pd.Series(
        {
            "ride_id": "RID013",
            "driver_id": "DRV001",
            "fare_amount": 100,
            "ride_time": None,
        }
    )
    is_valid, reason = validator.validate(ride)
    assert is_valid is False
    assert reason == "INVALID_TIMESTAMP"


def test_zero_fare_rejected(validator: RideValidator) -> None:
    ride = pd.Series(
        {
            "ride_id": "RID011",
            "driver_id": "DRV001",
            "fare_amount": 0,
            "ride_time": "2025-05-01 11:00:00",
        }
    )
    is_valid, reason = validator.validate(ride)
    assert is_valid is False
    assert reason == "INVALID_FARE"


def test_valid_ride_accepted(validator: RideValidator) -> None:
    ride = pd.Series(
        {
            "ride_id": "RID001",
            "driver_id": "DRV001",
            "fare_amount": 350,
            "ride_time": "2025-05-01 10:00:00",
        }
    )
    is_valid, reason = validator.validate(ride)
    assert is_valid is True
    assert reason is None


def test_suspicious_high_fare_detection() -> None:
    detector = FraudDetector()
    ride = pd.Series(
        {
            "ride_id": "RID006",
            "driver_id": "DRV001",
            "fare_amount": 5000,
            "ride_time": "2025-05-01 10:30:00",
        }
    )
    assert detector.detect_suspicious_fare(ride) is True

    valid_rides = pd.DataFrame([ride])
    report = detector.build_suspicious_report(valid_rides, set())
    assert len(report) == 1
    assert report.iloc[0]["fraud_flag"] == "SUSPICIOUS"


def test_fare_at_threshold_not_suspicious() -> None:
    detector = FraudDetector()
    ride = pd.Series(
        {
            "ride_id": "RID100",
            "driver_id": "DRV001",
            "fare_amount": 3000,
            "ride_time": "2025-05-01 10:00:00",
        }
    )
    assert detector.detect_suspicious_fare(ride) is False


def test_rapid_activity_detection() -> None:
    valid_rides = pd.DataFrame(
        {
            "ride_id": ["R1", "R2", "R3"],
            "driver_id": ["DRV001", "DRV001", "DRV001"],
            "fare_amount": [100, 120, 130],
            "ride_time": [
                "2025-05-01 10:00:00",
                "2025-05-01 10:02:00",
                "2025-05-01 10:04:00",
            ],
        }
    )
    detector = FraudDetector()
    rapid_ids = detector.detect_rapid_activity(valid_rides)
    assert rapid_ids == {"R1", "R2", "R3"}

    report = detector.build_suspicious_report(valid_rides, rapid_ids)
    assert len(report) == 3
    assert all("RAPID_ACTIVITY" in flag for flag in report["fraud_flag"])


def test_combined_fraud_flags() -> None:
    valid_rides = pd.DataFrame(
        {
            "ride_id": ["R1", "R2", "R3"],
            "driver_id": ["DRV001", "DRV001", "DRV001"],
            "fare_amount": [5000, 120, 130],
            "ride_time": [
                "2025-05-01 10:00:00",
                "2025-05-01 10:02:00",
                "2025-05-01 10:04:00",
            ],
        }
    )
    detector = FraudDetector()
    rapid_ids = detector.detect_rapid_activity(valid_rides)
    report = detector.build_suspicious_report(valid_rides, rapid_ids)
    r1_flag = report.loc[report["ride_id"] == "R1", "fraud_flag"].iloc[0]
    assert "SUSPICIOUS" in r1_flag
    assert "RAPID_ACTIVITY" in r1_flag


def test_driver_revenue_calculation() -> None:
    valid_rides = pd.DataFrame(
        {
            "ride_id": ["R1", "R2", "R3"],
            "driver_id": ["DRV001", "DRV001", "DRV002"],
            "fare_amount": [350, 5000, 280],
            "ride_time": [
                "2025-05-01 10:00:00",
                "2025-05-01 10:30:00",
                "2025-05-01 10:10:00",
            ],
        }
    )
    summary = DriverAnalytics.calculate_performance(valid_rides)
    assert summary["DRV001"]["total_completed_rides"] == 2
    assert summary["DRV001"]["total_revenue"] == 5350.0
    assert summary["DRV002"]["total_completed_rides"] == 1
    assert summary["DRV002"]["total_revenue"] == 280.0


def test_analytics_empty_rides() -> None:
    summary = DriverAnalytics.calculate_performance(pd.DataFrame())
    assert summary == {}


def test_empty_suspicious_report() -> None:
    detector = FraudDetector()
    report = detector.build_suspicious_report(pd.DataFrame(), set())
    assert list(report.columns) == [
        "ride_id",
        "driver_id",
        "fare_amount",
        "ride_time",
        "fraud_flag",
    ]
    assert len(report) == 0
    assert detector.detect_rapid_activity(pd.DataFrame()) == set()


def test_logger_reuse() -> None:
    from ride_processor.logger import setup_logger

    first = setup_logger("ride_processor_test_reuse")
    second = setup_logger("ride_processor_test_reuse")
    assert first is second


def test_main_entry_point(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import main as main_module

    original_generate_reports = RideProcessor.generate_reports

    def _generate_reports_to_tmp(
        self,
        suspicious_output: str | Path = "suspicious_rides_report.csv",
        performance_output: str | Path = "driver_performance_summary.json",
    ) -> None:
        original_generate_reports(
            self,
            suspicious_output=tmp_path / "suspicious_rides_report.csv",
            performance_output=tmp_path / "driver_performance_summary.json",
        )

    monkeypatch.setattr(RideProcessor, "generate_reports", _generate_reports_to_tmp)
    main_module.main()

    assert (tmp_path / "suspicious_rides_report.csv").exists()
    assert (tmp_path / "driver_performance_summary.json").exists()


def test_integration_with_sample_data(tmp_path: Path) -> None:
    """End-to-end test using project CSV fixtures."""
    base_dir = Path(__file__).resolve().parent.parent
    processor = RideProcessor(
        driver_master_path=base_dir / "ride_driver_master.csv",
        ride_requests_path=base_dir / "ride_requests.csv",
    )
    suspicious_report, performance = processor.process()

    assert len(processor.valid_rides) == 6
    assert len(processor.rejected_rides) == 4

    suspicious_ids = set(suspicious_report["ride_id"])
    assert "RID006" in suspicious_ids

    assert performance["DRV001"]["total_completed_rides"] == 4
    assert performance["DRV001"]["total_revenue"] == 5980.0

    processor.generate_reports(
        suspicious_output=tmp_path / "suspicious_rides_report.csv",
        performance_output=tmp_path / "driver_performance_summary.json",
    )
    assert (tmp_path / "suspicious_rides_report.csv").exists()
    with (tmp_path / "driver_performance_summary.json").open(encoding="utf-8") as f:
        saved = json.load(f)
    assert saved["DRV002"]["total_revenue"] == 280.0
