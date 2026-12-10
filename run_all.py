"""Driver: run workflow on all samples, write results CSV, generate benchmark report."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import csv
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

from workflow import PromptEvalWorkflow


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Run workflow on all samples + benchmark")
    parser.add_argument("--api-key", default=None, help="Gemini API key for real AI mode (runtime only)")
    args = parser.parse_args()

    samples = json.loads(Path("data/samples.json").read_text(encoding="utf-8"))["events"]
    wf = PromptEvalWorkflow()
    results = [wf.run(s, api_key=args.api_key) for s in samples]

    # Results CSV
    Path("results").mkdir(parents=True, exist_ok=True)
    csv_path = f"results/summary_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["event_id", "kind", "prompt_id", "status", "attempts",
                         "latency_ms", "error_code", "total_score",
                         "relevance", "accuracy", "conciseness", "format_compliance"])
        for r in results:
            sc = r.score or {}
            criteria = sc.get("criteria", {})
            writer.writerow([
                r.event_id, r.kind, r.prompt_id, r.status, r.attempts,
                r.latency_ms, r.error_code, sc.get("total") if sc else None,
                criteria.get("relevance"), criteria.get("accuracy"),
                criteria.get("conciseness"), criteria.get("format_compliance"),
            ])
    print(f"Results written to {csv_path}")

    # Benchmark: compare Prompt A vs Prompt B on the same valid input
    a_by_input = {r.input_text if hasattr(r, "input_text") else None: r.score["total"]
                  for r in results
                  if r.prompt_id == "prompt-a" and r.status == "ok" and r.score}
    b_by_input = {r.input_text if hasattr(r, "input_text") else None: r.score["total"]
                  for r in results
                  if r.prompt_id == "prompt-b" and r.status == "ok" and r.score}

    # Re-map by input_text since RunResult doesn't carry it; rebuild from samples.
    samples = json.loads(Path("data/samples.json").read_text(encoding="utf-8"))["events"]
    a_by_input = {}
    b_by_input = {}
    for s in samples:
        text = str(s.get("input_text", ""))
        pid = s.get("prompt_id")
        match = next((r for r in results if r.event_id == s["id"]), None)
        if match and match.status == "ok" and match.score:
            if pid == "prompt-a":
                a_by_input[text] = match.score["total"]
            elif pid == "prompt-b":
                b_by_input[text] = match.score["total"]

    report_path = f"benchmark/report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.md"
    Path("benchmark").mkdir(parents=True, exist_ok=True)
    lines = [
        "# Prompt Comparison Benchmark",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Method",
        "Fixed sample inputs run against Prompt A (baseline) and Prompt B (candidate).",
        "Rubric: relevance, accuracy, conciseness, format compliance (0-5 each, weighted total / 20).",
        "Deterministic scoring: same input -> same score.",
        "Win rate is pairwise: Prompt B beats Prompt A on the same input.",
        "",
        "## Results",
        f"Prompt A (baseline): n={len(a_by_input)}, mean={statistics.mean(list(a_by_input.values())):.2f}" if a_by_input else "Prompt A: no valid runs",
        f"Prompt B (candidate): n={len(b_by_input)}, mean={statistics.mean(list(b_by_input.values())):.2f}" if b_by_input else "Prompt B: no valid runs",
    ]
    common = set(a_by_input) & set(b_by_input)
    if common:
        delta = statistics.mean(b_by_input[t] - a_by_input[t] for t in common)
        wins = sum(1 for t in common if b_by_input[t] > a_by_input[t])
        lines.append(f"Delta (B - A, pairwise): {delta:+.2f}")
        lines.append(f"Prompt B win rate (pairwise, n={len(common)}): {wins/len(common)*100:.0f}%")
    lines.append("")
    lines.append("## Per-run detail")
    for r in results:
        lines.append(f"- {r.event_id} [{r.kind}] {r.prompt_id}: {r.status}, score={r.score}")
    Path(report_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Benchmark report written to {report_path}")


if __name__ == "__main__":
    main()
