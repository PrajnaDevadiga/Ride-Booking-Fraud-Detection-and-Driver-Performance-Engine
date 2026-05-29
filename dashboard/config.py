"""Dashboard theme, paths, and styling constants."""

from pathlib import Path

from ride_processor.config import (
    RAPID_ACTIVITY_MIN_RIDES,
    RAPID_ACTIVITY_WINDOW_MINUTES,
    SUSPICIOUS_FARE_THRESHOLD,
)

BASE_DIR = Path(__file__).resolve().parent.parent

SUSPICIOUS_REPORT_PATH = BASE_DIR / "suspicious_rides_report.csv"
PERFORMANCE_SUMMARY_PATH = BASE_DIR / "driver_performance_summary.json"
RIDE_REQUESTS_PATH = BASE_DIR / "ride_requests.csv"
DRIVER_MASTER_PATH = BASE_DIR / "ride_driver_master.csv"

# Color palette
COLOR_NORMAL = "#22c55e"
COLOR_SUSPICIOUS = "#ef4444"
COLOR_RAPID = "#f97316"
COLOR_REVENUE = "#3b82f6"
COLOR_NEUTRAL = "#64748b"
COLOR_BG_LIGHT = "#f8fafc"
COLOR_BG_DARK = "#0f172a"
COLOR_CARD_LIGHT = "#ffffff"
COLOR_CARD_DARK = "#1e293b"

FRAUD_CATEGORIES = {
    "SUSPICIOUS": "High Fare",
    "RAPID_ACTIVITY": "Rapid Activity",
}
