"""Ride record validation against business rules."""

from typing import Any

import pandas as pd

from ride_processor.config import DRIVER_STATUS_ACTIVE


class RideValidator:
    """Validates ride records against driver master and business rules."""

    def __init__(self, driver_master: pd.DataFrame):
        self._drivers = driver_master.set_index("driver_id")
        self._active_driver_ids = set(
            driver_master.loc[
                driver_master["status"].str.upper() == DRIVER_STATUS_ACTIVE,
                "driver_id",
            ]
        )

    def validate(self, ride: pd.Series) -> tuple[bool, str | None]:
        """
        Validate a single ride record.

        Returns:
            Tuple of (is_valid, rejection_reason).
        """
        driver_id = ride.get("driver_id")

        if driver_id not in self._drivers.index:
            return False, "INVALID_DRIVER"

        driver_status = str(self._drivers.loc[driver_id, "status"]).upper()
        if driver_status != DRIVER_STATUS_ACTIVE:
            return False, "SUSPENDED_DRIVER"

        if not self._is_valid_timestamp(ride.get("ride_time")):
            return False, "INVALID_TIMESTAMP"

        fare = ride.get("fare_amount")
        if not self._is_positive_fare(fare):
            return False, "INVALID_FARE"

        return True, None

    @staticmethod
    def _is_valid_timestamp(value: Any) -> bool:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return False
        if isinstance(value, str) and value.strip().lower() in {"", "invalid_date", "nan"}:
            return False
        try:
            parsed = pd.to_datetime(value, errors="coerce")
            return pd.notna(parsed)
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _is_positive_fare(value: Any) -> bool:
        try:
            fare = float(value)
        except (TypeError, ValueError):
            return False
        return fare > 0
