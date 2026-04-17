from __future__ import annotations

import json
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class AppLogger:
    def __init__(self, log_dir: Path) -> None:
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.snapshots_file = self.log_dir / "snapshots.jsonl"
        self.decisions_file = self.log_dir / "decisions.jsonl"
        self.orders_file = self.log_dir / "orders.jsonl"
        self.errors_file = self.log_dir / "errors.log"

    def _write_jsonl(self, file_path: Path, payload: dict[str, Any]) -> None:
        with file_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(payload, default=str) + "\n")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def log_snapshot(self, payload: dict[str, Any]) -> None:
        self._write_jsonl(self.snapshots_file, {"timestamp": self._now(), "snapshot": payload})

    def log_decision(self, payload: dict[str, Any]) -> None:
        self._write_jsonl(self.decisions_file, {"timestamp": self._now(), **payload})

    def log_order(self, payload: dict[str, Any]) -> None:
        self._write_jsonl(self.orders_file, {"timestamp": self._now(), **payload})

    def log_exception(self, context: str, exc: Exception) -> None:
        with self.errors_file.open("a", encoding="utf-8") as file:
            file.write(f"[{self._now()}] {context}: {exc}\n")
            file.write(traceback.format_exc())
            file.write("\n")

    def read_recent_lines(self, file_path: Path, line_count: int = 100) -> list[str]:
        if not file_path.exists():
            return []
        with file_path.open("r", encoding="utf-8") as file:
            lines = file.readlines()
        return [line.rstrip("\n") for line in lines[-line_count:]]
