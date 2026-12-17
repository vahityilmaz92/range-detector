"""Start the scanner and local Streamlit panel together."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    data = ROOT / "data"
    data.mkdir(exist_ok=True)
    log = (data / "scanner.log").open("a", encoding="utf-8")
    scanner = subprocess.Popen(
        [sys.executable, "-m", "range_detector.scanner"], cwd=ROOT,
        stdout=log, stderr=subprocess.STDOUT,
    )
    try:
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", "app.py",
             "--server.address", "127.0.0.1", "--server.port", "8501",
             "--server.headless", "true", "--browser.gatherUsageStats", "false"],
            cwd=ROOT, check=False,
        )
    finally:
        scanner.terminate()
        try:
            scanner.wait(timeout=10)
        except subprocess.TimeoutExpired:
            scanner.kill()
        log.close()


if __name__ == "__main__":
    main()
