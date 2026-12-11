# Prompt Evaluation Workflow (AUTO-052)

Run fixed sample inputs against **two prompts** and record rubric scores.
One request carries `prompt_a` and `prompt_b`; the workflow runs the model on each in turn, scores
each answer against a four-criterion rubric, logs both, and replies with the scorecards and a winner.

Built for the **AI Automations / AUTO-052** assignment: standalone prototype, simulated environment,
no real company integration. Mock mode is the default and makes no external calls.

## Two implementations, one contract

| | |
|---|---|
| **n8n cloud workflow** (`n8n-workflow.json`) | webhook trigger → validation → mock/Gemini connector → rubric scorer → data-table log → JSON response |
| **Python prototype** (`src/`, `run_all.py`) | the same nodes and the same score math, runnable offline |
| **Demo page** (`frontend/index.html`) | two views: *with n8n* (POSTs to the webhook) and *with python* (local endpoint, in-browser fallback) |

## Structure

```
n8n-workflow.json      exported n8n workflow (source of truth for the cloud build)
src/                   workflow nodes: trigger, validation, transform, connector, scorer, logger, gate, export
config/rubric.yaml     rubric weights and the two prompt templates
data/samples.json      five fixed synthetic events (valid A, valid B, invalid, failure, repeat)
tests/                 pytest suite (23 tests)
frontend/index.html    demo page, no build step
scripts/               canonical JS for the n8n Code nodes + MCP helper
NOTES.md               implementation notes: requirements mapping, setup, verification
PRD.md, CRITIQUE.md    requirements and critique
build_ppt.py           generates the submission deck into presentation/
logs/, results/, benchmark/   runtime output (gitignored)
```

## Run

```bash
pip install -r requirements.txt
pytest                                    # 23 tests
python run_all.py                         # mock mode: samples + benchmark + logs
python run_all.py --api-key <gemini key>  # real Gemini (runtime key only)
python -m src.__main__ --webhook          # http://127.0.0.1:8765/webhook
python build_ppt.py                       # regenerate the submission deck
```

Open `frontend/index.html` in a browser for the demo. The n8n view needs the workflow published
(or the editor listening for a test event); otherwise the page falls back to local scoring.

## Request

```bash
curl -X POST "$N8N_URL/webhook/prompt-eval" -H 'Content-Type: application/json' \
  -d '{"id":"evt-1","prompt_a":"…","prompt_b":"…","use_real_ai":false}'
```

Response: `{ event_id, status, winner, decided_by, margin, totals: { prompt-a, prompt-b }, results[] }`.
Invalid input returns HTTP 400 with `EMPTY_INPUT`.

## Acceptance

- Fixed inputs × two prompts, rubric scores recorded (relevance 0.30, accuracy 0.40, conciseness 0.20, format 0.10 → total /20)
- Invalid event rejected and logged, never scored; simulated failure logged; repeats deterministic
- Mock connectors and bounded retries (max 3); real AI only with explicit opt-in
- No secrets in the repo; runtime-only keys; `.env` gitignored
- See `NOTES.md` for the full requirement-by-requirement mapping and setup notes

Deadline: 13 Dec 2026, 11:59 PM IST.
