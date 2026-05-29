# Ride Booking Fraud Detection & Driver Performance Engine

A Python application that processes ride-hailing transactions, validates records against business rules, detects fraudulent ride patterns, generates driver performance analytics, and provides an interactive Streamlit dashboard for monitoring.

---

## Features

- **Ride validation** — Rejects invalid drivers, suspended accounts, bad timestamps, and non-positive fares
- **Fraud detection** — Flags high-fare rides (`SUSPICIOUS`) and rapid driver activity (`RAPID_ACTIVITY`)
- **Driver analytics** — Total completed rides and revenue per driver
- **Structured outputs** — CSV and JSON reports for downstream use
- **Interactive dashboard** — Streamlit UI with KPIs, charts, filters, and downloads
- **Unit tests** — Mandatory test suite with coverage reporting (>80%)

---

## Business Rules

| Rule | Action |
|------|--------|
| `driver_id` must exist in `ride_driver_master.csv` | Reject → `INVALID_DRIVER` |
| Driver status must be `ACTIVE` | Reject → `SUSPENDED_DRIVER` |
| `ride_time` must be valid | Reject → `INVALID_TIMESTAMP` |
| `fare_amount` must be > 0 | Reject → `INVALID_FARE` |
| Fare > ₹3,000 | Flag → `SUSPICIOUS` |
| More than 2 rides by same driver within 5 minutes | Flag → `RAPID_ACTIVITY` |

---

## Project Structure

```
User Story21/
├── main.py                          # CLI entry — process rides & generate reports
├── app.py                           # Streamlit dashboard entry point
├── run_tests.py                     # Run tests with coverage & reports
├── pytest.ini                       # Pytest & coverage configuration
├── requirements.txt
├── ride_driver_master.csv           # Input: driver master data
├── ride_requests.csv                # Input: ride transactions
├── suspicious_rides_report.csv      # Output: flagged rides
├── driver_performance_summary.json  # Output: per-driver metrics
├── ride_processor/                  # Core processing engine
│   ├── config.py
│   ├── logger.py
│   ├── validators.py
│   ├── fraud_detector.py
│   ├── analytics.py
│   └── processor.py
├── dashboard/                       # Streamlit dashboard modules
│   ├── config.py
│   ├── data_loader.py
│   ├── analytics.py
│   ├── charts.py
│   └── components.py
├── tests/
│   ├── conftest.py                  # Test case report generation
│   └── test_ride_processor.py
└── reports/                         # Generated after running tests
    ├── test_case_report.csv
    ├── test_case_report.json
    ├── test_report.html
    └── coverage/
```

---

## Requirements

- Python 3.10+
- Dependencies listed in `requirements.txt`

---

## Installation

```bash
cd "User Story21"
pip install -r requirements.txt
```

---

## Usage

### 1. Process rides and generate reports

```bash
python main.py
```

**Outputs:**

- `suspicious_rides_report.csv` — Rides flagged with `SUSPICIOUS` and/or `RAPID_ACTIVITY`
- `driver_performance_summary.json` — Per-driver ride count and revenue

### 2. Run unit tests

```bash
python run_tests.py
```

Or:

```bash
python -m pytest
```

**Test artifacts** (in `reports/`):

| File | Description |
|------|-------------|
| `test_case_report.csv` | Structured test case results |
| `test_case_report.json` | Test summary with pass/fail counts |
| `test_report.html` | Interactive pytest HTML report |
| `coverage/index.html` | Line coverage report (minimum 80%) |

### 3. Launch the dashboard

```bash
streamlit run app.py
```

Open the URL shown in the terminal (typically `http://localhost:8501`).

**Dashboard pages:**

- **Overview** — KPI cards, fraud alerts, summary charts
- **Driver Insights** — Search drivers, view profiles and ride history
- **Fraud Detection** — Suspicious vs normal rides, fraud breakdown
- **Revenue Analysis** — Revenue per driver, trends, high-fare alerts
- **Rapid Activity** — Timeline and frequency of rapid ride patterns
- **Data Tables** — Searchable tables with CSV/JSON download
- **Advanced Analytics** — Leaderboard, heatmap, fraud trends

See `DASHBOARD.md` for layout details.

---

## Input Files

### `ride_driver_master.csv`

| Column | Description |
|--------|-------------|
| `driver_id` | Unique driver identifier |
| `driver_name` | Driver name |
| `status` | `ACTIVE` or `SUSPENDED` |
| `rating` | Driver rating |

### `ride_requests.csv`

| Column | Description |
|--------|-------------|
| `ride_id` | Unique ride identifier |
| `driver_id` | Assigned driver |
| `user_id` | Passenger identifier |
| `pickup_location` | Pickup location |
| `drop_location` | Drop location |
| `fare_amount` | Ride fare |
| `ride_time` | Timestamp (`YYYY-MM-DD HH:MM:SS`) |

---

## Output Files

### `suspicious_rides_report.csv`

| Column | Description |
|--------|-------------|
| `ride_id` | Ride identifier |
| `driver_id` | Driver identifier |
| `fare_amount` | Fare amount |
| `ride_time` | Ride timestamp (ISO format) |
| `fraud_flag` | `SUSPICIOUS`, `RAPID_ACTIVITY`, or both (pipe-separated) |

### `driver_performance_summary.json`

```json
{
  "DRV001": {
    "total_completed_rides": 4,
    "total_revenue": 5980.0
  }
}
```

---

## Mandatory Unit Tests

| Test | Validates |
|------|-----------|
| `test_invalid_driver_rejected` | Unknown driver rejection |
| `test_suspended_driver_rejected` | Suspended driver rejection |
| `test_invalid_timestamp_rejected` | Invalid date rejection |
| `test_negative_fare_rejected` | Negative fare rejection |
| `test_suspicious_high_fare_detection` | High-fare fraud flag |
| `test_rapid_activity_detection` | Rapid activity fraud flag |
| `test_driver_revenue_calculation` | Revenue accuracy |

---

## Configuration

Thresholds are defined in `ride_processor/config.py`:

```python
SUSPICIOUS_FARE_THRESHOLD = 3000
RAPID_ACTIVITY_MIN_RIDES = 3      # more than 2 rides in window
RAPID_ACTIVITY_WINDOW_MINUTES = 5
```

The dashboard re-uses these values from the same config.

---

## Logging

Processing logs are written to stdout with timestamps:

```
2025-05-01 10:00:00 - ride_processor - INFO - Accepted ride RID001
2025-05-01 10:00:00 - ride_processor - WARNING - Rejected ride RID003: SUSPENDED_DRIVER
```

---

## License

Internal use — UnifyCX Internship project.
