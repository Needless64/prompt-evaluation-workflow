# Prompt Evaluation Workflow (AUTO-052)

**One request, two prompts, two answers, one rubric, one winner.**

A prompt-evaluation workflow built for the **AI Automations / AUTO-052** assignment. You send two
prompts in a single webhook call; the workflow runs the model on each in turn, scores both answers
against the same four-criterion rubric, records every run, and replies once with two scorecards, a
winner, the reason for the decision and the margin.

> **Live walkthrough:** https://auto-052-walkthrough.pages.dev — the interactive deck (arrow keys,
> live rubric calculator, every command copyable)
> **Live demo page:** https://auto-052-walkthrough.pages.dev/frontend/
> **n8n workflow:** https://needless64.app.n8n.cloud/workflow/xx8ywABfI3Iph5Qe

Mock mode is the default and makes **zero network calls**, so the whole pipeline — including the
failure fixture — runs offline with no credentials.

---

## Table of contents

1. [What this is](#1-what-this-is)
2. [How the evaluation works](#2-how-the-evaluation-works)
3. [A walkthrough of the project](#3-a-walkthrough-of-the-project)
4. [Run it yourself](#4-run-it-yourself)
5. [Test it yourself](#5-test-it-yourself)
6. [The demo page](#6-the-demo-page)
7. [The n8n workflow](#7-the-n8n-workflow)
8. [Request and response](#8-request-and-response)
9. [The rubric](#9-the-rubric)
10. [Deploying the site](#10-deploying-the-site)
11. [What is verified, and what is not](#11-what-is-verified-and-what-is-not)

---

## 1. What this is

Prompt tuning usually ends in taste. This project turns it into a measurement you can defend.

| Piece | Path | Role |
|---|---|---|
| **n8n cloud workflow** | `n8n-workflow.json` | The deliverable: webhook → validation → mock/Gemini → rubric → data table → JSON reply (23 nodes) |
| **Python prototype** | `src/`, `run_all.py`, `tests/` | Same node boundaries and same score maths, runnable offline; proves the logic is not welded to n8n |
| **Demo page** | `frontend/index.html` | Two tabs — *with n8n* and *with Python* — A/B prompt panels, live scorecards, local fallback |
| **Walkthrough deck** | `presentation/index.html` | Interactive HTML presentation; the PPTX is the submission equivalent |

Three builds, one contract, one rubric. A score produced by the page, the Python prototype or the n8n
workflow is the same arithmetic.

---

## 2. How the evaluation works

```
        ┌──────────── one HTTP request ────────────┐
        │  { prompt_a: "...", prompt_b: "...",     │
        │    use_real_ai: false }                  │
        └───────────────────┬──────────────────────┘
                            ▼
                  Normalize Request
                            ▼
                  Build Prompt Pairs   ── splits into two items: prompt-a, prompt-b
                            ▼
                     Input Valid?      ── no ──► 400 EMPTY_INPUT + logged rejection
                            ▼
                     Select Prompt     ── fills template A or template B
                            ▼
                    Use Real AI?       ── false ──► Mock LLM Call (default, offline)
                            │ true                     retries ≤ 3, then error_code
                            ▼
                   AI Agent + Gemini
                   (+ Think tool)
                            ▼
                 Normalize AI Response
                            ▼
                     Score Output      ── four continuous 0–5 criteria
                            ▼
          ┌─────────────────┴─────────────────┐
          ▼                                   ▼
  Log Run To Data Table            Aggregate Results
  (one row per answer)              (winner + decided_by + margin)
                                              ▼
                                     Respond With Result 200
```

**Why both prompts in one request.** Comparing two prompts across two separate runs invites
differences in model version, latency and sampling. One request, one model setting, two items in
sequence — the only variable left is the prompt.

**How an answer is scored.** Four criteria on a continuous 0–5 scale are weighted, then scaled by 4
so the ceiling is genuinely 20:

```
total = 4 × (0.30·relevance + 0.40·accuracy + 0.20·conciseness + 0.10·format_compliance)
```

Two design decisions came out of testing, not taste:

1. **Continuous sub-scores.** Integer 1–5 criteria collapsed unrelated answers onto identical totals
   (`3.8 vs 3.8`), so every comparison looked like a tie. Continuous scores keep small real
   differences alive.
2. **A word band, not a length ratio.** `outLen / inLen` gave a 1/5 to any honest answer, because a
   real answer is longer than the question. Conciseness now measures against a band sized to the
   question: `min = clamp(qWords × 3, 12, 40)`, `max = clamp(qWords × 20, 60, 200)`.

**How the winner is chosen.** Unrounded `total_raw` first, then `accuracy → relevance → conciseness →
format → answer word count`. The reply names what settled it (`decided_by`) and by how much
(`margin`), so a close call is visible instead of hidden behind rounding. `tie` is reserved for
byte-identical answers.

**What makes it safe.** Mock connectors by default, bounded retries, an explicit `use_real_ai`
opt-in, honest `400` on bad input, a logged rejection rather than a silent drop, and no credentials
anywhere in the repository.

---

## 3. A walkthrough of the project

```
n8n-workflow.json      exported workflow — the source of truth for the cloud build
src/
  trigger.py           normalize the incoming event
  validation.py        EMPTY_INPUT gate
  transform.py         pick template A/B, fill it
  gate.py              human-approval flag for external calls (default OFF)
  connector.py         mock provider, bounded retries
  ai_connector.py      real Gemini connector (opt-in, key at runtime)
  scorer.py            the rubric; optional LLM-as-judge with a key
  logger.py            append-only JSONL with secret redaction
  export.py            CSV summary
  workflow.py          wiring: the same node order as the n8n graph
config/rubric.yaml     weights, max total, both prompt templates
data/samples.json      five fixed events: valid A, valid B, invalid, failure, repeat
tests/                 23 pytest tests across seven files
frontend/index.html    demo page, no build step
scripts/
  score_output.js      canonical JS for the n8n Code node
  aggregate_results.js canonical JS for the winner decision
  deploy_site.sh       builds dist/ and publishes the pages
presentation/
  index.html           interactive walkthrough deck
  AUTO-052_...pptx     submission deck (generated)
build_ppt.py           regenerates the PPTX
```

**Reading order.** `config/rubric.yaml` (what is being judged) → `src/scorer.py` (how) →
`src/workflow.py` (order) → `n8n-workflow.json` (the same graph in n8n) → `tests/` (what is pinned
down).

**Where the logic lives.** The rubric exists in three places by necessity — Python, the n8n Code
node, and the browser fallback. `config/rubric.yaml` holds the weights; `scripts/score_output.js` is
the canonical JS and is pasted into the n8n node; `src/scorer.py` is the executable reference. If you
change one, change all three — the tests assert the Python side.

---

## 4. Run it yourself

Python 3.10+. No credentials needed for anything below except the last command.

```bash
git clone https://github.com/Needless64/prompt-evaluation-workflow
cd prompt-evaluation-workflow

python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Mock run: the whole pipeline, offline

```bash
python run_all.py
```

Expected: five fixture events flow through trigger → validation → transform → mock connector →
scorer → logger. You get scored rows for the valid, second-prompt, failure and repeat events, a
rejected row for the invalid event, plus:

- `logs/runs_<date>.jsonl` — append-only run log, secrets redacted
- `results/summary_<timestamp>.csv` — one row per run
- `benchmark/report_<timestamp>.md` — A vs B comparison

### Real Gemini, key at runtime only

```bash
python run_all.py --api-key "$GEMINI_KEY"
```

The key is used in memory and never written to the repository or the logs.

### Local webhook, for the demo page

```bash
python -m src.__main__ --webhook      # http://127.0.0.1:8765/webhook
```

Then open the demo page and use the **with python** tab.

---

## 5. Test it yourself

```bash
python -m pytest tests -q          # 23 passed
python -m pytest tests -v          # per-test names
```

What the suite pins down:

| File | Covers |
|---|---|
| `test_validation.py` | blank and missing input rejected, never scored |
| `test_scorer.py` | score bounds, determinism, the word band, tie-break ordering |
| `test_connector.py` | mock provider, bounded retries, failure code after the budget |
| `test_ai_connector.py` | opt-in gate, error mapping, no call without a key |
| `test_logger.py` | append-only writes, secret redaction |
| `test_gate.py` | external action blocked unless approved |
| `test_webhook.py`, `test_workflow_e2e.py` | end-to-end: valid, invalid, failure, repeat |

The fixture is deterministic, so a repeat run must reproduce the same totals — that is the property
the benchmark depends on.

---

## 6. The demo page

`frontend/index.html` — single file, no build step, no dependencies.

| | |
|---|---|
| **with n8n** | POSTs `{ id, prompt_a, prompt_b, model, use_real_ai }` to the workflow webhook. URL is editable; the Gemini toggle is on by default |
| **with python** | POSTs to `http://127.0.0.1:8765/webhook` while `python -m src.__main__ --webhook` runs |
| **fallback** | if neither endpoint answers, the page scores in-browser with the same rubric, so the demo never dead-ends |

Open it locally by opening the file, or use the deployed copy:
**https://auto-052-walkthrough.pages.dev/frontend/**

To point it at your own n8n instance, publish the workflow first and paste the production webhook
URL into the page's URL field.

---

## 7. The n8n workflow

**Import**

1. Download `n8n-workflow.json` and import it (Workflows → Import from file).
2. Attach a **Gemini credential** to `Google Gemini Chat Model`. The default path needs none —
   `Mock LLM Call` runs offline.
3. Point `Log Run To Data Table` and `Log Rejection To Data Table` at your own data table (the export
   references table id `DDgy3DWUgBLzQvNn`).
4. **Publish/activate** the workflow. While it is inactive the production webhook URL returns 404 and
   only the editor's "Listen for test event" works.
5. Smoke test with the `curl` in §8 and `"use_real_ai": false`; expect `status: ok` and two
   scorecards. Then send `{}` and expect `400 EMPTY_INPUT`.
6. Press **Execute workflow** for the dataset run: five fixture events, scored, with the responder
   nodes skipped (`_source: dataset`).

**23 nodes:** `Evaluation Webhook`, `Normalize Request`, `Build Prompt Pairs`, `Input Valid?`,
`Select Prompt`, `Use Real AI?`, `AI Agent`, `Google Gemini Chat Model`, `Think`,
`Normalize AI Response`, `Mock LLM Call`, `Score Output`, `Log Run To Data Table`,
`Aggregate Results`, `Is Webhook Response?`, `Respond With Result`, `Build Rejection`,
`Log Rejection To Data Table`, `Is Webhook Rejection?`, `Respond Invalid`, `Run Mock Dataset`,
`Load Mock Dataset`, `Sticky Note`.

---

## 8. Request and response

```bash
curl -X POST "$N8N_URL/webhook/prompt-eval" \
  -H 'Content-Type: application/json' \
  -d '{
    "id": "evt-42",
    "prompt_a": "Explain how a bounded retry works in an HTTP client.",
    "prompt_b": "Explain how a bounded retry works in an HTTP client.",
    "model": "gemini-2.5-flash",
    "use_real_ai": false
  }'
```

| Field | Required | Default | Notes |
|---|---|---|---|
| `prompt_a` / `prompt_b` | one of them | — | Both accepted in one request; each becomes its own item |
| `use_real_ai` | no | `false` | Mock unless truthy (`true`, `1`, `yes`, `on`) |
| `model` | no | `gemini-2.5-flash` | Passed through to Gemini |
| `id` | no | `evt-<epoch ms>` | Echoed as `event_id`, used in the log row |
| `input_text` + `prompt_id` | no | `prompt-a` | Legacy single-event contract used by the dataset |

Response:

```json
{
  "event_id": "evt-42",
  "status": "ok",
  "winner": "prompt-b",
  "decided_by": "score",
  "margin": 1.6,
  "totals": { "prompt-a": 17.6, "prompt-b": 19.2 },
  "results": [
    { "prompt_id": "prompt-a", "status": "ok", "model": "gemini-2.5-flash",
      "score": { "criteria": { "relevance": 4.4, "accuracy": 4.9,
                               "conciseness": 4.3, "format_compliance": 2 },
                 "total": 17.6, "total_raw": 17.6125, "max_total": 20,
                 "breakdown": { } },
      "raw": "…", "attempts": 1, "latency_ms": 0, "error_code": null }
  ]
}
```

Invalid input returns HTTP 400 with `event_id`, `error_code: "EMPTY_INPUT"` and a `reason`.

---

## 9. The rubric

| Criterion | Weight | Computed as |
|---|---|---|
| Relevance | 0.30 | Share of the question's content words the answer covers: `5 × min(1, coverage / 0.8)` |
| Accuracy | 0.40 | `2.5 + 2 × coverage`, `+0.5` in the 12–200 word band, `−1.5` for hedging, `−1.5` for meta-commentary; an LLM judge can replace this in Python |
| Conciseness | 0.20 | Length against a question-sized band (see §2) |
| Format | 0.10 | `1 +` structures detected (bullets, `Heading:`, paragraphs, numbered lists), capped at 5 |

Full rationale and worked examples: [`NOTES.md`](NOTES.md). Requirements analysis:
[`PRD.md`](PRD.md) and [`CRITIQUE.md`](CRITIQUE.md).

---

## 10. Deploying the site

The deck and demo are published to Cloudflare Pages with Wrangler:

```bash
bash scripts/deploy_site.sh
```

The script stages `dist/` from the real sources (deck → `index.html` + `presentation/index.html`,
demo → `frontend/index.html`, PPTX alongside), writes a `/demo` redirect, and runs
`wrangler pages deploy`. `dist/` is gitignored and rebuilt on every deploy, so nothing is kept in
sync by hand.

- Deck: https://auto-052-walkthrough.pages.dev
- Demo: https://auto-052-walkthrough.pages.dev/frontend/
- Project: `auto-052-walkthrough` (production branch `main`)

---

## 11. What is verified, and what is not

Verified in this repository:

- `python -m pytest tests -q` → **23 passed**
- n8n exec #34 (mock, dual prompt) → A 18.4 · B 18.1, both `status: ok`
- n8n exec #32/#33 (Gemini answers) → B 19.2 over A 17.6, `decided_by: score`, `margin: 1.6`
- n8n exec #35 (dataset) → invalid rejected, failure logged, repeat equal to valid, 4 items scored
- Deployed pages return `200` for the deck, the demo, the deck's sub-path and the PPTX

Known limitations:

- **The n8n workflow ships `active: false`.** Until it is published the production webhook 404s, and
  the demo page falls back to in-browser scoring. Publishing is a deliberate owner action.
- **The rubric scores answers, not prompt templates.** When A and B are two different questions it
  measures answer quality. The honest fix is a Gemini judge step; the Python scorer already supports
  an LLM judge when given a key, n8n does not call one yet.
- **Live Gemini runs vary run to run**, so scores are stable per answer rather than per prompt.
- **The HTML deck was verified by HTTP, not by eye** — no visual browser pass was performed.

---

*Deadline: 13 Dec 2026, 11:59 PM IST. Submission: repository + implementation notes + PPTX +
walkthrough deck.*
