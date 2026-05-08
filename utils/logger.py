"""
Logger utility — ROV Dashboard
CSV activity logging with auto-timestamp.
"""
import csv
import time
import os
from pathlib import Path


LOG_DIR = Path("logs")


def _ensure_dir():
    LOG_DIR.mkdir(exist_ok=True)


def get_log_path(prefix: str = "rov_log") -> Path:
    _ensure_dir()
    ts = time.strftime("%Y%m%d_%H%M%S")
    return LOG_DIR / f"{prefix}_{ts}.csv"


class ActivityLogger:
    """Logs events to a CSV file."""

    FIELDS = ["timestamp", "event", "value", "note"]

    def __init__(self, filepath: str | Path | None = None):
        _ensure_dir()
        self.filepath = Path(filepath) if filepath else get_log_path()
        self._init_file()

    def _init_file(self):
        with open(self.filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDS)
            writer.writeheader()

    def log(self, event: str, value: str = "", note: str = ""):
        row = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "event":     event,
            "value":     value,
            "note":      note,
        }
        with open(self.filepath, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDS)
            writer.writerow(row)

    def export_telemetry(self, data_list: list[dict], filepath: str | Path | None = None):
        """Export a list of telemetry dicts to CSV."""
        if not data_list:
            return
        out = Path(filepath) if filepath else get_log_path("telemetry")
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=data_list[0].keys())
            writer.writeheader()
            writer.writerows(data_list)
        return str(out)
