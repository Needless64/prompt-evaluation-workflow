"""TC-07: secrets redacted in logs; JSONL append-only."""
import json
import os
import tempfile
from logger import RunLogger, redact


def test_redaction_masks_secrets():
    text = "api_key=sk-abcdef1234567890 and password=hunter2"
    out = redact(text)
    assert "sk-abcdef" not in out
    assert "hunter2" not in out
    assert "[REDACTED]" in out


def test_write_appends_jsonl():
    with tempfile.TemporaryDirectory() as d:
        log_path = os.path.join(d, "runs_test.jsonl")
        # monkeypatch path by direct file write via logger subclass behavior
        logger = RunLogger(log_dir=d)
        run_id = logger.write({"event_id": "evt-1", "status": "ok", "token": "sk-abcdef1234567890"})
        with open(logger.path, "r", encoding="utf-8") as fh:
            lines = [json.loads(l) for l in fh if l.strip()]
        assert len(lines) == 1
        assert lines[0]["run_id"] == run_id
        assert "sk-abcdef" not in json.dumps(lines)
        assert "[REDACTED]" in json.dumps(lines)
