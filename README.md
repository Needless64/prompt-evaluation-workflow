# Prompt Evaluation Workflow (AUTO-052)

Standalone prototype: run fixed sample inputs against two prompts and record rubric scores.

## Structure
- `src/` — workflow nodes (trigger, validate, transform/decision, mock connector, scorer, logger, gate, export)
- `config/rubric.yaml` — rubric criteria, weights, prompt templates
- `data/samples.json` — fixed synthetic test events
- `tests/` — automated test suite
- `PRD.md`, `CRITIQUE.md` — product requirements and critique
- `logs/`, `results/`, `benchmark/`, `export/` — runtime output (gitignored)

## Run
```
pip install -r requirements.txt
pytest
python run_all.py
```

## Acceptance
- Fixed inputs x two prompts, rubric scores recorded
- Invalid event rejected/routed safely; failure logged; recovery path tested
- No real external action; human approval gate default OFF
- Secrets redacted; repeat events handled deterministically

Deadline: 13 Dec 2026, 11:59 PM IST.
