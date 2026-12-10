"""Entry point: run the workflow over all fixed sample inputs, or start webhook."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workflow import PromptEvalWorkflow


def run_samples(api_key: str | None = None, model_name: str | None = None) -> None:
    samples = json.loads(Path("data/samples.json").read_text(encoding="utf-8"))["events"]
    wf = PromptEvalWorkflow()
    for sample in samples:
        result = wf.run(sample, api_key=api_key, model_name=model_name)
        print(f"{result.event_id} | {result.kind} | {result.prompt_id} | {result.model} | "
              f"status={result.status} | attempts={result.attempts} | "
              f"latency={result.latency_ms}ms | error={result.error_code} | "
              f"score={result.score}")
    print("Done. Logs in logs/ directory.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prompt evaluation workflow")
    parser.add_argument("--webhook", action="store_true", help="start mock webhook listener")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--api-key", default=None, help="Gemini API key for real AI mode (runtime only)")
    parser.add_argument("--model", default="gemini-2.5-flash", help="Gemini model name (runtime only)")
    args = parser.parse_args()

    if args.webhook:
        import webhook
        webhook.run(host=args.host, port=args.port)
        return

    run_samples(api_key=args.api_key, model_name=args.model)


if __name__ == "__main__":
    main()
