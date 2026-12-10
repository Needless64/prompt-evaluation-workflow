"""Logged output: append-only JSONL with trace ID and secret redaction."""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path


_SECRET_PATTERNS = [
    re.compile(r"(api[_-]?key|secret|token|password)\s*[:=]\s*\S+", re.IGNORECASE),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"[A-Za-z0-9+/]{40,}={0,2}"),
]


def redact(text: str) -> str:
    """Mask likely secrets in a string before persisting."""
    for pat in _SECRET_PATTERNS:
        text = pat.sub("[REDACTED]", text)
    return text


class RunLogger:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.path = self.log_dir / f"runs_{today}.jsonl"

    def write(self, record: dict) -> str:
        record = {k: redact(str(v)) if isinstance(v, str) else v for k, v in record.items()}
        record.setdefault("run_id", str(uuid.uuid4()))
        record.setdefault("timestamp_iso", datetime.now(timezone.utc).isoformat())
        line = json.dumps(record, sort_keys=True)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        return record["run_id"]
