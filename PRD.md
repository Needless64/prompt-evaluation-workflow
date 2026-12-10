# PRD — Prompt Evaluation Workflow (AUTO-052)

## 1. Overview
**Product:** Standalone prompt evaluation workflow prototype.  
**Client:** Independent fictional client, simulated environment, no real company integration.  
**Core job:** Run fixed sample inputs against two prompts; record rubric scores per run.  
**Deadline:** 13 December 2026, 11:59 PM IST (3 days from 10 Dec 2026).  
**Branch:** `codex/codex-branch`; merge target `main`.

## 2. Goals
- Build a runnable workflow with explicit trigger, validation, transformation/decision, and logged output.
- Evaluate two prompts on fixed sample inputs using a rubric; record scores.
- Satisfy mandatory requirements: mock connectors, bounded retries, human approval gate before any external action.
- Meet acceptance checks: normal event → specified result; invalid event → rejected or routed safely; simulated failure → logged; no real external action; repeated events handled as documented.
- Deliver GitHub repo + implementation notes + PowerPoint (PPT/PPTX).

## 3. Non-goals
- Real external API calls (human approval gate blocks them; actions are simulated/mocked).
- Production auth, multi-tenancy, persistent user accounts.
- Real secrets in repo (redacted or env-vared).

## 4. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-01 | Fixed sample inputs runnable against two prompts (Prompt A, Prompt B). | Mandatory |
| FR-02 | Rubric scored per prompt per input; scores recorded. | Mandatory |
| FR-03 | Explicit trigger node (webhook/file/manual). | Mandatory |
| FR-04 | Validation node: schema check on input; invalid events rejected/routed to error branch. | Mandatory + acceptance |
| FR-05 | Transformation/decision node: prompt selection, template fill, LLM-call mock, score computation. | Mandatory |
| FR-06 | Logged output: every run logged with input, prompt used, raw output, rubric score, status, timestamp. | Mandatory |
| FR-07 | Mock connectors for external services; bounded retries where relevant. | Mandatory |
| FR-08 | Human approval required before any external action; actions simulated in prototype. | Mandatory |
| FR-09 | Three synthetic test events: valid, invalid, failure. | Day 1 plan |
| FR-10 | Failure/recovery test on Day 3; secrets redacted in logs/export. | Day 3 plan |
| FR-11 | Repeated events handled idempotently/deduped as documented. | Acceptance |
| FR-12 | Workflow exportable with setup notes. | Day 3 plan |

## 5. Non-functional requirements
- **Reliability:** bounded retries (max 3), exponential backoff, failure branch never crashes the run.
- **Observability:** structured JSON logs, per-run trace ID, retry/failure reasons captured.
- **Security:** secrets never logged; redaction before export; no real credentials committed.
- **Determinism:** fixed inputs → deterministic scores for the same prompt version.
- **Portability:** runs locally via n8n or Python; mock webhook/JSON/CSV inputs; local test endpoints.

## 6. Architecture
```
Trigger (webhook / file drop / manual)
    │
    ▼
Validation (schema + required fields) ──invalid──► Error branch (route safely, log)
    │ valid
    ▼
Transformation/Decision (prompt A or B selector, template fill)
    │
    ▼
Mock LLM connector (bounded retry, simulated latency)
    │
    ▼
Rubric scorer (criteria → score 0–5 per criterion, weighted total)
    │
    ▼
Sink: JSONL log + CSV results summary + human-approval gate for any "external action"
    │
    ▼
Export: workflow JSON + setup notes
```

Node types: trigger, validate, transform/decision, mock-call, score, log, gate, export.

## 7. Data model
**Run record (JSONL line):**
- `run_id` (UUID), `trace_id`, `timestamp_iso`, `trigger_type`, `input_id`, `input_hash`, `prompt_id` (A|B), `prompt_version`, `raw_output`, `rubric` {criteria[], total, weighted}, `status` (ok|invalid|failed|recovered), `retries`, `error_code`, `redacted` (bool), `approved_external` (bool)

**Rubric criteria (example):**
- relevance (0–5), accuracy (0–5), conciseness (0–5), format compliance (0–5); weights configurable; weighted total / 20.

**Test events (three synthetic):**
1. `evt-valid`: well-formed input → Prompt A & B scored.
2. `evt-invalid`: missing required field → rejected at validation, routed to error branch.
3. `evt-failure`: mock connector throws → retry bounded, then failure branch logged; recovery test re-runs with fallback.

## 8. Automated test plan

### 8.1 Test layers
| Layer | What | Tool | Owner |
|---|---|---|---|
| Unit | schema validation, score math, redaction, dedup | pytest (Python) or n8n test nodes | Dev |
| Integration | trigger → mock connector → score → log | local endpoints, responses library | Dev |
| End-to-end | three synthetic events, normal + invalid + failure | Python driver script or n8n CLI | Dev |
| Recovery | failure branch + retry + re-run success | simulated fault injection | Dev |
| Determinism | same input × N runs → identical scores | property-based check | Dev |

### 8.2 Test cases
- TC-01: valid input against Prompt A → status ok, rubric recorded, log written.
- TC-02: valid input against Prompt B → status ok, different scores possible, log written.
- TC-03: invalid input → status invalid, routed to error branch, no score, no external action.
- TC-04: mock connector failure → retries bounded (≤3), then status failed, logged.
- TC-05: recovery run after failure → status recovered, dedup vs original run_id.
- TC-06: repeated same input → deduped or handled as documented, no double external action.
- TC-07: secrets in payload → redacted in logs and export.
- TC-08: human approval gate → external action not executed without approval flag.

### 8.3 CI
- Run suite on every push; gate: all tests pass before merge to `main`.
- Fail fast on TC-03/TC-07 (safety/security tests).

## 9. Results storage
- **Raw logs:** `logs/runs_<date>.jsonl` — append-only, one JSON object per run, trace-ID keyed.
- **Results summary:** `results/summary_<run>.csv` — run_id, prompt_id, input_id, per-criterion scores, weighted total, status.
- **Rubric config:** `config/rubric.yaml` — criteria, weights, versioned.
- **Retention:** logs kept for assignment duration; export zip includes logs + summary + workflow JSON.
- **No PII/secrets stored:** redaction applied at write time; `.env.example` only, real `.env` gitignored.

## 10. Output accuracy check
- **Determinism check:** same fixed input + same prompt version → identical raw output + rubric score across repeated runs.
- **Rubric consistency:** two independent scorers (or rubric v1 vs v2) on same outputs → score delta within tolerance (±1 per criterion).
- **Golden outputs:** store expected outputs for fixed inputs; CI diffs actual vs golden; mismatch = fail.
- **Invalid-routing check:** invalid inputs never reach scorer; assert status=invalid and no score row.
- **Failure-log check:** every simulated failure has a log row with error_code and retry count.

## 11. Benchmark
- **Prompt comparison benchmark:** run N fixed inputs × 2 prompts → compare weighted totals, per-criterion breakdown, latency per run.
- **Metrics:** mean weighted score per prompt, win rate (prompt A > B), score variance, p95 latency, retry rate, invalid rate.
- **Baseline:** Prompt A = baseline; Prompt B = candidate; report delta (B − A) with confidence interval.
- **Output:** `benchmark/report_<date>.md` + chart; include in PowerPoint.
- **Repeatability:** benchmark re-runnable; same inputs → same ranking.

## 12. Acceptance criteria (gate before submission)
- [ ] Fixed sample inputs run against two prompts; rubric scores recorded (TC-01/TC-02).
- [ ] Normal event produces specified result; invalid event rejected/routed safely (TC-03).
- [ ] Simulated failure logged; recovery path tested (TC-04/TC-05).
- [ ] No real external action occurs; human approval gate present (TC-08).
- [ ] Repeated events handled as documented (TC-06).
- [ ] Secrets redacted; no credentials in repo (TC-07).
- [ ] Logs + results exported; setup notes included.
- [ ] All automated tests green; benchmark report generated.
- [ ] GitHub repo link + implementation notes + PPT/PPTX submitted by 13 Dec 2026, 11:59 PM IST.

## 13. Three-day execution plan
- **Day 1 (10 Dec):** map trigger, input schema, nodes, expected output; prepare three synthetic test events; define rubric.
- **Day 2 (11 Dec):** implement workflow + error branch; run normal and invalid events against mock services; wire logging + approval gate.
- **Day 3 (12 Dec):** failure/recovery test; inspect logs; redact secrets; export workflow + setup notes; run benchmark; finalize notes + PPT; push to GitHub.
- **Day 4 morning (13 Dec):** final review; submit before 11:59 PM IST.

## 14. Deliverables
1. GitHub repository (source code + project files).
2. Implementation notes (approach, tools, key features).
3. PowerPoint presentation (PPT/PPTX).
4. Artifacts in repo: `PRD.md`, `CRITIQUE.md`, `logs/`, `results/`, `benchmark/`, `config/rubric.yaml`, tests, export package.

## 15. Risks & mitigations
| Risk | Mitigation |
|---|---|
| Real external action accidentally triggered | Human approval gate default-off; actions mocked; safety tests TC-03/TC-08 |
| Secrets committed | Redaction at write; `.env` gitignored; `.env.example` only |
| Non-deterministic scores | Fixed inputs + prompt version pinning; golden-output diffs |
| Missing deadline | Three-day plan with buffer on Day 4 morning; scope locked to mandatory |
