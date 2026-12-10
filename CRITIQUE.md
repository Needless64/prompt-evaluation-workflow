# Critique — Prompt Evaluation Workflow (AUTO-052)

## 1. How the pieces tie together
The assignment asks for one thing: run fixed sample inputs against two prompts and record rubric scores. Everything else — trigger, validation, transformation/decision, logging, mock connectors, bounded retries, human approval — exists to make that one thing safe, observable, and repeatable.

Flow: trigger starts a run; validation gates bad inputs before they waste a prompt call; transformation/decision picks Prompt A or B and fills the template; mock connector calls the (simulated) model with bounded retries; rubric scorer turns raw output into numbers; logger writes one JSONL line per run with trace ID; the approval gate blocks any real external action. Results land in JSONL logs and CSV summaries; benchmark compares the two prompts; automated tests prove each link in the chain.

No piece is ornamental. Validation protects the scorer from garbage input. Retries protect against flaky mocks. The approval gate satisfies the hard rule: no real external action without human sign-off. Redaction satisfies the secrecy rule: logs and exports never carry credentials. Determinism (same input → same score) makes the benchmark trustworthy.

## 2. Evaluation metrics
Metrics answer: which prompt is better, and is the workflow itself correct?

**Workflow correctness metrics (pass/fail):**
- valid-event success rate: target 100 % (TC-01/TC-02)
- invalid-event rejection rate: target 100 % routed to error branch, zero scores (TC-03)
- failure logging coverage: 100 % of simulated failures have log row + error_code + retry count (TC-04)
- recovery success rate: target 100 % on retry/fallback re-run (TC-05)
- external-action suppression: 0 real actions without approval flag (TC-08)
- redaction coverage: 0 secret tokens in logs/export (TC-07)
- dedup rate on repeated events: as documented, no double action (TC-06)

**Prompt quality metrics (scored 0–5 per criterion, weighted total / 20):**
- relevance, accuracy, conciseness, format compliance (rubric in `config/rubric.yaml`)
- weighted total per prompt per input
- win rate: share of inputs where Prompt B beats Prompt A
- score variance across repeated runs (target 0 — deterministic)
- p95 latency per prompt (mock-connector simulated)
- retry rate and invalid rate per prompt

**Benchmark output:** `benchmark/report_<date>.md` with mean weighted score per prompt, delta (B − A), confidence interval, per-criterion breakdown, latency, retry/invalid rates, and a chart for the PowerPoint.

## 3. Strengths of this design
- Maps 1:1 to mandatory requirements and acceptance checks; nothing unasked-for.
- Three-day plan matches the assignment calendar; Day 4 buffer absorbs slippage.
- Mock-first by default: safe to demo, no real credentials, no external side effects.
- JSONL + CSV storage is simple, human-readable, and easy to export/zip for submission.
- Tests run in CI on every push; safety/security tests fail-fast.
- Benchmark gives the client a concrete answer (which prompt scores higher) rather than just raw logs.

## 4. Weaknesses / open risks
- Rubric scoring is heuristic (rule-based or mock-scored), not a second LLM judge; client may want LLM-as-judge later. Mitigation: rubric is versioned in YAML; swap scorer implementation without changing the workflow.
- No real LLM provider integration (by design — simulated environment). If client later wants real calls, swap mock connector for real one behind the approval gate.
- PowerPoint must be built manually; not auto-generated from logs. Mitigation: benchmark report markdown converts to slides directly.
- Deadline is 13 Dec 2026 — three days away; scope must stay locked to mandatory items only.

## 5. Submission mapping
| Assignment requirement | Where it lives |
|---|---|
| GitHub repo link with source | Repo root + `main` branch |
| Implementation notes | `CRITIQUE.md` + `PRD.md` + in-repo NOTES.md |
| PowerPoint (PPT/PPTX) | `presentation/` |
| Fixed inputs × two prompts + rubric scores | `results/summary_*.csv`, `logs/runs_*.jsonl` |
| Trigger / validation / transform / decision / log | Workflow source + tests |
| Mock connectors + bounded retries | `connectors/mock.py` |
| Human approval before external action | `gate/approval.py` (default-off) |
| Failure/recovery test, log inspect, secret redaction, export | Day 3 + `export/` package |

Bottom line: build the workflow, prove it with tests, store every run, check accuracy by determinism and golden diffs, benchmark the two prompts, and ship repo + notes + slides before the 13 Dec 2026, 11:59 PM IST deadline.
