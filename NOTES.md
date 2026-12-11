# Implementation Notes — Prompt Evaluation Workflow (AUTO-052)

**Repository:** https://github.com/Needless64/prompt-evaluation-workflow
**Brief:** AI Automations — Prompt evaluation workflow (AUTO-052, individual assignment)
**Deadline:** 13 December 2026, 11:59 PM IST
**Client context:** independent fictional client, simulated environment, no real company integration.

---

## 1. What was built

One webhook request carries **both** prompts. n8n splits them into one item per prompt, runs
Gemini on each **in turn**, scores each answer against a rubric, records every run, and replies
once with both scorecards and a winner.

Three deliverables share one contract and one rubric:

| Deliverable | Path | Purpose |
|---|---|---|
| n8n workflow (primary) | `n8n-workflow.json` | Cloud workflow: webhook trigger → validation → mock/Gemini connector → rubric → data-table log → JSON response |
| Python prototype (equivalent) | `src/`, `run_all.py`, `tests/` | Same nodes and same score math, runnable offline; proves the logic is not tied to n8n |
| Demo page | `frontend/index.html` | Two switchable views — **with n8n** (POSTs to the webhook) and **with python** (calls the local endpoint, falls back to in-browser scoring) |

---

## 2. How the brief is met

### 2.1 Mandatory requirements

> Run fixed sample inputs against two prompts and record rubric scores. Build a workflow with
> explicit trigger, validation, transformation or decision, and a logged output. Use mock
> connectors, bounded retries where relevant and human approval before any external action.

| Requirement | Where it is satisfied | Evidence |
|---|---|---|
| Fixed sample inputs run against **two** prompts | `Run Mock Dataset` holds five fixed events; `Build Prompt Pairs` turns one request (or event) into a `prompt-a` item and a `prompt-b` item | Dataset execution scored 4 items (valid A, valid B, repeat, failure path) from the fixed fixture |
| **Rubric scores recorded** | `Score Output` computes the four criteria; `Log Run To Data Table` writes one row per scored answer to `prompt_eval_runs` | Rows carry `total_score`, `relevance`, `accuracy`, `conciseness`, `format_compliance`, `raw_output`, `status` |
| **Explicit trigger** | `Evaluation Webhook` (`POST /webhook/prompt-eval`, `responseMode: responseNode`) and `Run Mock Dataset` (manual trigger) | Both paths feed the same `Normalize Request` node |
| **Validation** | `Input Valid?` requires non-empty `input_text`; the false branch runs `Build Rejection` (`status: invalid`, `error_code: EMPTY_INPUT`) | Invalid event is rejected in exec 35 (`status: invalid`, no score row, no connector call) |
| **Transformation / decision** | `Build Prompt Pairs` (split), `Select Prompt` (template A/B), `Use Real AI?` (mock vs Gemini), `Aggregate Results` (winner decision) | Execution logs show one item per prompt, then a single aggregated reply |
| **Logged output** | n8n data table `prompt_eval_runs` (17 columns), plus `Log Rejection To Data Table` for invalid events; Python writes append-only JSONL in `logs/` | Both rejection and scored rows appear in the table |
| **Mock connectors** | `Mock LLM Call` is the default connector and never leaves n8n; Python `src/connector.py` simulates the provider in-process | Mock executions produce `model: "mock"` outputs |
| **Bounded retries** | Mock connector retries at most 3 times (4 attempts total), then returns `error_code`; Python connector is bounded the same way | `evt-failure` (`"trigger simulated connector failure"`) is logged with the failure code and `attempts` |
| **Human approval before any external action** | Real AI is opt-in: `use_real_ai` is `false` unless the caller sends it, and the Gemini model is only reached on the true branch. Python: `src/gate.py` approval flag defaults OFF | Mock runs make zero network calls; the page's real-AI checkbox is the explicit consent step |

### 2.2 Acceptance checks

> Normal event produces the specified result; invalid event is rejected or routed safely;
> simulated failure is logged; no real external action occurs; repeated events are handled as documented.

| Check | Result | Where to look |
|---|---|---|
| **Normal event → specified result** | Pass. A dual-prompt request returns `status: ok`, both scorecards, `winner`, `decided_by`, `margin` | n8n executions #34 (mock: A 18.4 vs B 18.1) and #32/#33 (pinned Gemini answers: B 19.2 vs A 17.6, `decided_by: score`) |
| **Invalid event rejected / routed safely** | Pass. `EMPTY_INPUT` → `status: invalid`, no score, no connector call; webhook callers get **HTTP 400** with `event_id`, `error_code`, `reason` | `Build Rejection` → `Log Rejection To Data Table` → `Is Webhook Rejection?` → `Respond Invalid` |
| **Simulated failure logged** | Pass. `SIMULATED_CONNECTOR_FAILURE` recorded with attempts and `status: failed`; the run does not crash the workflow | `evt-failure` row in the data table / `logs/runs_*.jsonl` |
| **No real external action** | Pass by default. Mock mode is the default path on both implementations; Gemini is only called when `use_real_ai: true` **and** the credential is configured by the owner | `Use Real AI?` false branch; `src/gate.py` |
| **Repeated events handled as documented** | Pass. `evt-repeat` is byte-identical input to `evt-valid` and produces the identical total (deterministic scorer); each run gets its own `run_id` (`event_id` + timestamp) so history is not overwritten | Dataset execution: repeat total equals valid total |

### 2.3 Three-day execution plan

| Day | Expected progress (brief) | What was actually done |
|---|---|---|
| **Day 1** | Map trigger, input schema, nodes and expected output; prepare three synthetic test events | Wrote `PRD.md` (schema, node map, data model, test plan) and defined the five-event fixture in `data/samples.json`: `evt-valid`, `evt-valid-b`, `evt-invalid`, `evt-failure`, `evt-repeat` — covering the required valid / invalid / failure trio plus a second prompt and a repeat. Rubric fixed as relevance 0.30, accuracy 0.40, conciseness 0.20, format 0.10, total /20 |
| **Day 2** | Implement workflow and error branch; run normal and invalid events against mock services | Built the n8n graph — webhook, `Normalize Request`, `Build Prompt Pairs`, `Input Valid?`, `Select Prompt`, `Use Real AI?`, `Mock LLM Call` / `AI Agent` + Gemini, `Normalize AI Response`, `Score Output`, `Log Run To Data Table`, `Aggregate Results`, `Is Webhook Response?` → `Respond With Result`; error branch `Build Rejection` → log → `Respond Invalid` (400). Python mirror in `src/` with the same node boundaries. Ran normal, invalid and repeat events |
| **Day 3** | Run failure/recovery test, inspect logs, redact secrets, export workflow with setup notes | Ran the failure path and inspected execution logs (which is how a false "both lanes look identical" report was traced to `use_real_ai: false` in the posted body, not a workflow bug). Added secret redaction in `src/logger.py`, `.env`/`.mcp.json`/`.n8n-refs/` to `.gitignore`, exported the workflow to `n8n-workflow.json`, and wrote these notes plus the setup section below |

### 2.4 Suggested tools used

n8n Cloud (workflow runtime + its MCP server for programmatic edits), Google Gemini via the n8n
LangChain Gemini node and the REST `generateContent` endpoint, Python 3 (stdlib + PyYAML),
pytest, plain HTML/JS with no build step, Git and the GitHub CLI.

---

## 3. Workflow architecture (n8n)

```
Run Mock Dataset (manual) ──┐
                            ├─► Normalize Request ─► Build Prompt Pairs ─► Input Valid?
Evaluation Webhook (POST) ──┘                                                    │
                                                                        valid ───┴─── invalid
                                                                          │              │
                                                                   Select Prompt    Build Rejection
                                                                          │              ├─► Log Rejection To Data Table
                                                                   Use Real AI?          └─► Is Webhook Rejection? ─► Respond Invalid (400)
                                                                    │        │
                                                        true ───────┘        └─────── false
                                                            │                        │
                                        AI Agent + Gemini Chat Model          Mock LLM Call
                                        (+ Think tool)                             │
                                                            └──────┬─────────────────┘
                                                                   ▼
                                                        Normalize AI Response
                                                                   ▼
                                                             Score Output
                                                          │            │
                                          Log Run To Data Table    Aggregate Results
                                                                        ▼
                                                              Is Webhook Response?
                                                                        ▼
                                                             Respond With Result (200)
```

`Is Webhook Response?` / `Is Webhook Rejection?` gate the responder nodes on `_source === "webhook"`,
so dataset runs and pinned test runs skip them instead of trying to answer a request that does not
exist.

**Nodes (23):** `Evaluation Webhook`, `Normalize Request`, `Build Prompt Pairs`, `Input Valid?`,
`Select Prompt`, `Use Real AI?`, `AI Agent`, `Google Gemini Chat Model`, `Think`, `Normalize AI Response`,
`Mock LLM Call`, `Score Output`, `Log Run To Data Table`, `Aggregate Results`, `Is Webhook Response?`,
`Respond With Result`, `Build Rejection`, `Log Rejection To Data Table`, `Is Webhook Rejection?`,
`Respond Invalid`, `Run Mock Dataset`, `Load Mock Dataset`, `Sticky Note bf400f1d`.

The stock **Mock LLM Call** connector is the default; Gemini is only reached when the request asks
for it. `Score Output` and `Aggregate Results` are `Code` nodes so the rubric lives in version
control (`scripts/score_output.js`, `scripts/aggregate_results.js` are the canonical sources).

---

## 4. Contract

### Request

```bash
curl -X POST "$N8N_URL/webhook/prompt-eval" \
  -H 'Content-Type: application/json' \
  -d '{
    "id": "evt-42",
    "prompt_a": "Explain how a bounded retry works in an HTTP client.",
    "prompt_b": "Explain how a bounded retry works in an HTTP client.",
    "model": "gemini-2.5-flash",
    "use_real_ai": true
  }'
```

| Field | Required | Default | Notes |
|---|---|---|---|
| `id` | no | `evt-<epoch ms>` | Response `event_id` and the log row's `event_id` |
| `prompt_a` / `prompt_b` | one of them | — | Both are accepted in a single request; each becomes its own item |
| `input_text` + `prompt_id` | legacy | `prompt-a` | Single-event contract used by the dataset and the Python page |
| `model` | no | `gemini-2.5-flash` | Gemini model id |
| `use_real_ai` | no | `false` | Mock unless truthy (`true`, `1`, `yes`, `on`) |
| `kind` | no | `manual` | Free-text label stored with the run |

`Normalize Request` reads `$json.body?.x ?? $json.x`, so the webhook payload and the dataset items
share one node. `has_dual` is computed from whether either prompt field is present at all, so
`prompt_a: ""` is a real (empty) prompt rather than a missing one.

### Response (200)

```json
{
  "event_id": "evt-42",
  "status": "ok",
  "winner": "prompt-b",
  "decided_by": "score",
  "margin": 1.6,
  "totals": { "prompt-a": 17.6, "prompt-b": 19.2 },
  "results": [
    {
      "prompt_id": "prompt-a",
      "status": "ok",
      "model": "gemini-2.5-flash",
      "score": {
        "criteria": { "relevance": 4.4, "accuracy": 4.9, "conciseness": 4.3, "format_compliance": 2 },
        "total": 17.6, "total_raw": 17.6125, "max_total": 20,
        "breakdown": { "relevance": "…", "accuracy": "…", "conciseness": "…", "format_compliance": "…" }
      },
      "raw": "…",
      "attempts": 1,
      "latency_ms": 0,
      "error_code": null
    }
  ]
}
```

### Response (400)

```json
{ "event_id": "evt-42", "status": "invalid", "error_code": "EMPTY_INPUT", "reason": "input_text is missing or blank" }
```

---

## 5. Rubric

Four criteria scored continuously on 0–5, weighted, then scaled so the total is genuinely **/20**:

```
total = 4 × (0.30·relevance + 0.40·accuracy + 0.20·conciseness + 0.10·format_compliance)
```

| Criterion | Weight | How it is computed |
|---|---|---|
| **Relevance** | 0.30 | Share of the question's content words (stop-words removed) that the answer covers: `5 × min(1, coverage / 0.8)` |
| **Accuracy** | 0.40 | `2.5 + 2 × coverage`, `+0.5` when the answer is 12–200 words, `−1.5` for hedging ("I don't know", "as an AI"), `−1.5` for meta-commentary ("the user is asking", "could you clarify"). Python can replace this with an LLM-as-judge call when an API key is supplied |
| **Conciseness** | 0.20 | Answer length against a band sized to the question: `min = clamp(qWords × 3, 12, 40)`, `max = clamp(qWords × 20, 60, 200)`. Full marks inside the band, gentle decay outside |
| **Format compliance** | 0.10 | `1 + number of structures detected` (bullets, `Heading:` sections, paragraphs, numbered lists), capped at 5 |

Two deliberate design decisions from testing:

1. **Continuous criteria.** Integer 1–5 sub-scores collapsed unrelated answers onto identical
   weighted totals (3.8 vs 3.8), which made every comparison look tied. Continuous sub-scores
   separate them.
2. **A word band, not a length ratio.** `outLen / inLen` gave every sane answer 1/5 on one-line
   questions, because any real answer is longer than the question. The band fixes that.

### Winner decision (`Aggregate Results`)

`total_raw` (unrounded) → `accuracy` → `relevance` → `conciseness` → `format_compliance` → answer
word count. The reply reports `decided_by` (`score`, `criteria:<name>`, `completeness`, or
`identical`) and `margin`, so a close call is visible instead of hidden behind rounding. `tie` is
reserved for byte-identical answers.

---

## 6. Determinism and repeated events

- No randomness in the rubric; same input + same answer → same total, run after run.
- Verified on the fixed fixture: `evt-repeat` and `evt-valid` produce the same total.
- Each run is a new row keyed by `run_id = <event_id>-<epoch ms>`; repeat events are recorded, never
  used to overwrite history, and never trigger a second external action in mock mode.
- With `use_real_ai: true` the *answer* varies (it is a live model), so identical scores are not
  guaranteed — this is the only non-deterministic path and it is opt-in.

---

## 7. Logged output

**n8n data table `prompt_eval_runs`** — one row per scored answer:
`run_id, timestamp_iso, event_id, kind, prompt_id, model, status, error_code, attempts, latency_ms,
total_score, relevance, accuracy, conciseness, format_compliance, raw_output, input_text`.

**Rejections** go to the same table shape via `Log Rejection To Data Table` with `status: invalid`,
the error code and null scores, so a rejected event is never silently dropped.

**Python** writes append-only JSONL to `logs/runs_<date>.jsonl` and a CSV summary to
`results/summary_<timestamp>.csv`; `benchmark/report_<timestamp>.md` summarises A vs B.

---

## 8. Security

- No credentials in the repository. `.env` is gitignored and only `.env.example` is committed;
  `.mcp.json` and `.n8n-refs/` (session artefacts) are gitignored too.
- The exported workflow references its Gemini credential **by name only** — the imported copy uses
  whichever credential the importer attaches; no key is embedded in the JSON.
- Python redacts API keys, tokens, passwords and `sk-…` patterns at log-write time (`src/logger.py`,
  covered by tests).
- Real AI calls require an explicit opt-in (`use_real_ai: true` in n8n, an API key or env flag in
  Python). Default runs are fully mocked and make no network calls.

---

## 9. Setup notes

### n8n (primary)

1. **Import** `n8n-workflow.json` into your instance (Workflows → Import from file).
2. **Attach a Gemini credential** to the `Google Gemini Chat Model` node. The default path needs no
   credential at all — `Mock LLM Call` runs in mock mode.
3. **Create/point the data table** for `Log Run To Data Table`, `Log Rejection To Data Table`
   (the export references table id `DDgy3DWUgBLzQvNn`; re-select your own table if it differs).
4. **Webhook** — path `prompt-eval`, method `POST`, `responseMode: responseNode`. While the workflow
   is unpublished, the production URL only answers during "Listen for test event" in the editor.
   **Publish/activate** the workflow before calling the production URL from the page.
5. **Smoke test** — send the `curl` from §4 with `use_real_ai: false`, expect `status: ok` and two
   scorecards. Then send `{}` and expect HTTP 400 `EMPTY_INPUT`.
6. **Dataset run** — press *Execute workflow*; five fixed events flow through the same nodes and the
   responder nodes are skipped (`_source: dataset`).

### Python (equivalent)

```bash
pip install -r requirements.txt
pytest                                   # 23 tests
python run_all.py                        # mock mode: samples + benchmark + logs
python run_all.py --api-key <gemini key> # real Gemini (runtime key only)
python -m src.__main__ --webhook         # http://127.0.0.1:8765/webhook
```

Then open `frontend/index.html`: the **n8n** tab posts to the webhook (URL editable, Gemini toggle
on by default), the **python** tab posts to `127.0.0.1:8765/webhook`. If both endpoints are
unreachable the page scores in-browser with the same rubric so the demo still runs.

---

## 10. Verification performed

| Check | Command / execution | Result |
|---|---|---|
| Unit + integration + E2E tests | `python -m pytest tests -q` | **23 passed** |
| Normal dual-prompt, mock | n8n exec #34 | `winner: prompt-a`, 18.4 vs 18.1, both `status: ok` |
| Normal dual-prompt, real Gemini answers | n8n exec #32 / #33 (pinned model output) | rambling 17.6 vs structured 19.2 → `winner: prompt-b`, `decided_by: score`, `margin: 1.6` |
| Invalid event | n8n exec #35 (`evt-invalid`) | `status: invalid`, `EMPTY_INPUT`, no score row, no connector call |
| Simulated failure | n8n exec #35 (`evt-failure`) | `SIMULATED_CONNECTOR_FAILURE` logged, run continues |
| Repeat event | n8n exec #35 (`evt-repeat`) | identical total to `evt-valid` |
| Dataset run skips responders | n8n exec #35 | 4 items scored, no webhook response attempted |
| Secrets | repo scan | no keys in tracked files; `.env`, `.mcp.json`, `.n8n-refs/` ignored |

---

## 11. Known limitations

- **Publish state.** The workflow ships `active: false`. Until it is published, the production webhook
  URL returns 404; the page works against the test URL while the editor is listening.
- **Heuristic rubric.** It scores *answer* quality well enough to rank clearly better answers, but
  when the two prompts are two different questions it measures answer quality, not prompt-template
  quality. The honest fix is a Gemini judge step (the Python scorer already supports an LLM judge
  when given a key); n8n does not yet call one.
- **`workflow-sdk.ts`** is an older SDK representation and does not include the dual-prompt nodes or
  the current scorer. `n8n-workflow.json` is the source of truth.
- Gemini real-mode runs vary run to run (live model), so scores are stable per answer, not per prompt.

## 12. Submission checklist (from Task1.webp)

- [x] **GitHub repository link** — https://github.com/Needless64/prompt-evaluation-workflow
- [x] **Source code / relevant project files** — `n8n-workflow.json`, `src/`, `frontend/`, `config/`, `tests/`, `data/`
- [x] **Implementation notes** (approach, tools, key features) — this file, plus `PRD.md` and `CRITIQUE.md`
- [x] **Exported workflow with setup notes** — `n8n-workflow.json` + §9
- [x] **Fixed inputs × two prompts with rubric scores recorded** — §2.1, §2.2, §7
- [x] **PowerPoint presentation (PPT/PPTX)** — `presentation/AUTO-052_Prompt_Evaluation_Workflow.pptx`, regenerate with `python build_ppt.py`
