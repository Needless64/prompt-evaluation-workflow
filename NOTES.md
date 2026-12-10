# Implementation Notes — Prompt Evaluation Workflow (AUTO-052)

## Approach
Standalone Python prototype implementing the mandatory workflow nodes: trigger, validation, transformation/decision, mock LLM connector with bounded retries, rubric scorer, JSONL logger, human-approval gate, and export. No real company integration; all external calls are mocked.

## Tools
- Python 3 (stdlib only) + PyYAML for rubric config
- Real AI mode: Gemini Flash (`gemini-1.5-flash`) via REST `generateContent` with `x-goog-api-key` header (no SDK required; `urllib` only)
- pytest for automated tests
- Git for version control; repo on `codex/codex-branch`, target `main`
- Mock webhook/JSON input via `data/samples.json`; local test endpoints simulated in-process

## Key features
- Explicit trigger node ingests fixed sample inputs.
- Validation node rejects blank/missing input and unknown prompt IDs; invalid events route to error branch, no score, no external action.
- Transformation/decision node selects Prompt A (baseline) or Prompt B (candidate) and fills the template.
- Two connector modes:
  - Mock (default): bounded retries (max 3), simulated latency, fault injection. No external action.
  - Real AI (Gemini Flash): runtime API key only, never stored or logged. Routes through human-approval gate. User entering the key + clicking Run = explicit consent.
- Rubric scorer: relevance, accuracy, conciseness, format compliance (0-5 each, weighted total / 20), deterministic (same input -> same score).
- JSONL append-only logger with per-run trace ID and secret redaction (API keys, tokens, passwords).
- Human approval gate default OFF; blocks any external action.
- Export: zips logs, results CSV, config, source, and setup notes.

## Files
- `src/ai_connector.py` — real Gemini Flash REST connector (runtime key only)
- `src/connector.py` — mock connector (bounded retries, fault injection)
- `src/gate.py` — human approval gate (consent = API key provided or env flag)
- `src/workflow.py` — orchestrator; mock or real AI based on api_key
- `src/webhook.py` — HTTP POST /webhook listener; passes key through
- `src/trigger.py`, `validation.py`, `transform.py`, `scorer.py`, `logger.py`, `export.py` — nodes
- `config/rubric.yaml` — rubric criteria, weights, prompt templates
- `data/samples.json` — synthetic test events (valid x2, invalid, failure, repeat)
- `tests/` — automated test suite (unit + E2E + AI connector mocked)
- `run_all.py` — runs all samples, writes results CSV, generates benchmark report (`--api-key` for real AI)
- `frontend/index.html` — standalone page: input form, API key field, real-AI toggle, POST to webhook, on-screen scores, local fallback
- `logs/`, `results/`, `benchmark/`, `export/` — runtime output dirs (gitignored)

## How to run
```
pip install -r requirements.txt
pytest
python run_all.py                       # mock mode
python run_all.py --api-key <your key>  # real Gemini Flash mode
python -m src.__main__ --webhook        # start webhook listener, then open frontend/index.html
```
Logs: `logs/runs_<date>.jsonl`. Results: `results/summary_<ts>.csv`. Benchmark: `benchmark/report_<ts>.md`.

## Security
- API key entered at runtime only; never written to disk, never logged, never committed.
- `.env` gitignored; only `.env.example` committed.
- Real AI call is treated as an external action: blocked unless user supplies a key (explicit consent).

