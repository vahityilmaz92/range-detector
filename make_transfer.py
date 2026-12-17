"""Create a portable project archive with a consistent SQLite snapshot."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT.parent / "Range-Detector-transfer.zip"
SKIP_DIRS = {".venv", "__pycache__", ".pytest_cache"}
SKIP_FILES = {
    "data/range_detector.sqlite3",
    "data/range_detector.sqlite3-wal",
    "data/range_detector.sqlite3-shm",
}


def main() -> None:
    source_db = ROOT / "data" / "range_detector.sqlite3"
    if not source_db.is_file():
        raise FileNotFoundError(f"Missing scanner database: {source_db}")

    with tempfile.TemporaryDirectory(prefix="range-transfer-") as temporary:
        snapshot = Path(temporary) / "range_detector.sqlite3"
        source = sqlite3.connect(f"file:{source_db.as_posix()}?mode=ro", uri=True)
        target = sqlite3.connect(snapshot)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()

        check = sqlite3.connect(snapshot)
        try:
            integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise RuntimeError(f"SQLite backup failed integrity check: {integrity}")
            candle_count = check.execute("SELECT COUNT(*) FROM candles").fetchone()[0]
            range_count = check.execute("SELECT COUNT(*) FROM ranges").fetchone()[0]
            feedback_count = check.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
        finally:
            check.close()

        manifest = {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "sqlite_integrity": integrity,
            "candles": candle_count,
            "ranges": range_count,
            "feedback": feedback_count,
        }
        with ZipFile(ARCHIVE, "w", ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(ROOT.rglob("*")):
                if not path.is_file():
                    continue
                relative = path.relative_to(ROOT)
                if any(part in SKIP_DIRS for part in relative.parts):
                    continue
                if relative.as_posix() in SKIP_FILES:
                    continue
                archive.write(path, Path(ROOT.name) / relative)
            archive.write(snapshot, Path(ROOT.name) / "data" / "range_detector.sqlite3")
            archive.writestr((Path(ROOT.name) / "TRANSFER_MANIFEST.json").as_posix(),
                             json.dumps(manifest, indent=2) + "\n")

        with ZipFile(ARCHIVE, "r") as archive:
            bad = archive.testzip()
            if bad:
                raise RuntimeError(f"Corrupt ZIP member: {bad}")

    digest = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    (ARCHIVE.parent / (ARCHIVE.name + ".sha256")).write_text(
        f"{digest}  {ARCHIVE.name}\n", encoding="ascii")
    print(f"Created {ARCHIVE} ({ARCHIVE.stat().st_size:,} bytes)")
    print(f"SQLite: {candle_count:,} candles, {range_count:,} ranges, {feedback_count:,} feedback")
    print(f"SHA256 {digest}")


if __name__ == "__main__":
    main()
