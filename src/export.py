"""Export workflow package: logs, results summary, workflow JSON, setup notes."""
from __future__ import annotations

import csv
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path


def collect_logs(log_dir: str = "logs") -> list[dict]:
    records = []
    p = Path(log_dir)
    if not p.exists():
        return records
    for log_file in sorted(p.glob("runs_*.jsonl")):
        with open(log_file, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
    return records


def write_summary_csv(records: list[dict], out_path: str) -> None:
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fields = ["run_id", "timestamp_iso", "event_id", "kind", "prompt_id",
              "status", "error_code", "attempts", "latency_ms"]
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for r in records:
            row = {k: r.get(k) for k in fields}
            score = r.get("score")
            row["total_score"] = score.get("total") if isinstance(score, dict) else None
            writer.writerow(row)


def export(out_zip: str = "export/workflow_export.zip",
           log_dir: str = "logs",
           config_dir: str = "config",
           src_dir: str = "src") -> str:
    Path(out_zip).parent.mkdir(parents=True, exist_ok=True)
    records = collect_logs(log_dir)
    summary_csv = "export/summary.csv"
    write_summary_csv(records, summary_csv)

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for r in records:
            z.writestr(f"logs/{r.get('run_id', 'unknown')}.json", json.dumps(r, indent=2))
        z.write(summary_csv, arcname="results/summary.csv")
        for cfg in Path(config_dir).glob("*"):
            z.write(cfg, arcname=f"config/{cfg.name}")
        for src in Path(src_dir).glob("*.py"):
            z.write(src, arcname=f"src/{src.name}")
        z.writestr("setup_notes.txt", _setup_notes())
    return out_zip


def _setup_notes() -> str:
    return (
        "Prompt Evaluation Workflow - Setup Notes\n"
        f"Generated: {datetime.now(timezone.utc).isoformat()}\n\n"
        "1. Install deps: pip install -r requirements.txt\n"
        "2. Copy .env.example to .env; APPROVE_EXTERNAL_ACTIONS=0 (default).\n"
        "3. Run tests: pytest\n"
        "4. Logs: logs/runs_<date>.jsonl (append-only, secrets redacted)\n"
        "5. Results: export/summary.csv after export\n"
        "6. Mock connector: no real LLM provider, bounded retries (max 3).\n"
        "7. Human approval gate: default OFF; no real external action occurs.\n"
    )


if __name__ == "__main__":
    zip_path = export()
    print(f"Exported to {zip_path}")
