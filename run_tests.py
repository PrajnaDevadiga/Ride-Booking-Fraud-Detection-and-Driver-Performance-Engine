"""Run unit tests with coverage and generate test case reports."""

import subprocess
import sys
from pathlib import Path


def main() -> int:
    project_dir = Path(__file__).parent
    reports_dir = project_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        "-m",
        "pytest",
        str(project_dir / "tests"),
        "-c",
        str(project_dir / "pytest.ini"),
    ]
    result = subprocess.run(command, cwd=project_dir, check=False)

    print("\n--- Test artifacts ---")
    artifacts = [
        reports_dir / "test_case_report.csv",
        reports_dir / "test_case_report.json",
        reports_dir / "test_report.html",
        reports_dir / "coverage.xml",
        reports_dir / "coverage" / "index.html",
        reports_dir / "junit.xml",
    ]
    for path in artifacts:
        status = "generated" if path.exists() else "missing"
        print(f"  [{status}] {path}")

    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
