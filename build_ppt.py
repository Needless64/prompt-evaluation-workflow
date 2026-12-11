from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
import os

DARK = RGBColor(0x09, 0x0A, 0x0B)
INK = RGBColor(0xE7, 0xED, 0xF1)
MUTED = RGBColor(0x8A, 0x93, 0x9D)
ACCENT = RGBColor(0xFF, 0xB7, 0x03)
OK = RGBColor(0x39, 0xFF, 0x14)
BAD = RGBColor(0xFF, 0x4D, 0x4D)

REPO = "https://github.com/Needless64/prompt-evaluation-workflow"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]


def add_slide(bg=DARK):
    s = prs.slides.add_slide(blank)
    r = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)  # rectangle
    r.fill.solid(); r.fill.fore_color.rgb = bg
    r.line.fill.background()
    r.shadow.inherit = False
    return s


def textbox(s, x, y, w, h, text, size=18, color=INK, bold=False, font="Space Mono"):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    lines = text.split("\n") if isinstance(text, str) else text
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
        r.font.name = font
    return tb


def bullets(s, x, y, w, h, items, size=16, color=INK, font="Space Mono"):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    first = True
    for item in items:
        lvl, txt = item[0], item[1]
        col = item[2] if len(item) > 2 else color
        bold = item[3] if len(item) > 3 else False
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = lvl
        r = p.add_run(); r.text = ("• " if lvl == 0 else "– ") + txt
        r.font.size = Pt(size); r.font.color.rgb = col; r.font.name = font
        r.font.bold = bold
    return tb


# ---- Slide 1: Title ----
s = add_slide()
textbox(s, 0.9, 1.5, 11.5, 1.2, "PROMPT EVALUATION WORKFLOW", size=44, color=ACCENT, bold=True)
textbox(s, 0.9, 2.8, 11.5, 0.6, "AUTO-052 · Individual Assignment · AI Automations", size=22, color=MUTED)
textbox(s, 0.9, 3.6, 11.5, 1.2, "One request carries two prompts. n8n runs Gemini on each in turn,\nscores both answers against a rubric, and returns the winner.", size=17, color=INK)
textbox(s, 0.9, 5.0, 11.5, 0.5, "Tools: n8n Cloud · Gemini · Python + pytest · vanilla HTML/JS · Git", size=14, color=MUTED)
textbox(s, 0.9, 5.6, 11.5, 0.5, "Mock mode by default — no external calls, no keys in the repo.", size=14, color=OK)
textbox(s, 0.9, 6.6, 11.5, 0.4, "Deadline: 13 December 2026, 11:59 PM IST   |   " + REPO, size=13, color=ACCENT)

# ---- Slide 2: What it does ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "What the workflow does", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.4, 11.5, 5.4, [
    (0, "Client posts one JSON body with prompt_a + prompt_b (plus id, model, use_real_ai).", INK),
    (0, "Build Prompt Pairs splits that request into one item per prompt.", INK),
    (1, "Both prompts are received through the same webhook, then run one by one.", MUTED),
    (0, "Each item is rendered with its prompt template, then answered by the connector:", INK),
    (1, "Mock LLM Call (default, in-workflow, zero network) or Gemini (opt-in).", MUTED),
    (0, "Score Output grades each answer: relevance, accuracy, conciseness, format compliance.", INK),
    (0, "Log Run To Data Table records every scored answer with its raw output.", INK),
    (0, "Aggregate Results compares the two scorecards and replies once:", INK),
    (1, "winner, decided_by, margin, totals, results[]", MUTED),
    (0, "Two implementations, one contract: the n8n cloud workflow and an equivalent Python prototype.", INK),
], size=16)

# ---- Slide 3: Architecture ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Workflow nodes", size=28, color=ACCENT, bold=True)
flow = ("Webhook → Normalize → Build Prompt Pairs → Validate → Select Prompt → Use Real AI?\n"
        "→ Mock / Gemini → Normalize Response → Score → Log + Aggregate → Respond")
textbox(s, 0.9, 1.15, 11.5, 0.9, flow, size=14, color=ACCENT, bold=True)
bullets(s, 0.9, 2.15, 11.5, 4.8, [
    (0, "Trigger: Evaluation Webhook (POST /webhook/prompt-eval) + Run Mock Dataset (manual, 5 fixed events).", INK),
    (0, "Validation: Input Valid? → empty input goes to Build Rejection.", INK),
    (0, "Error branch: status invalid, error_code EMPTY_INPUT, logged, HTTP 400 — never scored, never sent to a connector.", BAD),
    (0, "Decision: Select Prompt picks template A or B; Use Real AI? picks mock vs Gemini.", INK),
    (0, "Connector: stock mock connector is the default path; Gemini is reached only on opt-in.", INK),
    (0, "Scorer: deterministic, continuous 0–5 criteria, weighted total /20.", INK),
    (0, "Sink: data table prompt_eval_runs + JSON reply; responders gated on _source = webhook so dataset runs skip them.", INK),
], size=15)

# ---- Slide 4: Contract ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Request / response contract", size=28, color=ACCENT, bold=True)
textbox(s, 0.9, 1.3, 11.5, 0.4, "POST /webhook/prompt-eval", size=14, color=MUTED, bold=True)
textbox(s, 0.9, 1.75, 11.6, 1.9,
        '{ "id": "evt-42",\n'
        '  "prompt_a": "Explain how a bounded retry works in an HTTP client.",\n'
        '  "prompt_b": "Explain how a bounded retry works in an HTTP client.",\n'
        '  "model": "gemini-2.5-flash",\n'
        '  "use_real_ai": false }', size=12, color=INK)
textbox(s, 0.9, 3.65, 11.5, 0.4, "Reply", size=14, color=MUTED, bold=True)
textbox(s, 0.9, 4.05, 11.6, 2.2,
        '{ "event_id": "evt-42", "status": "ok",\n'
        '  "winner": "prompt-b", "decided_by": "score", "margin": 1.6,\n'
        '  "totals": { "prompt-a": 17.6, "prompt-b": 19.2 },\n'
        '  "results": [ { "prompt_id": "prompt-a", "status": "ok",\n'
        '                 "score": { "criteria": {...}, "total": 17.6, "breakdown": {...} } } ] }',
        size=12, color=OK)
textbox(s, 0.9, 6.35, 11.5, 0.5, "Invalid input → HTTP 400 { status: \"invalid\", error_code: \"EMPTY_INPUT\" }", size=13, color=BAD)

# ---- Slide 5: Rubric ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Rubric — four criteria, total /20", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.35, 11.5, 5.3, [
    (0, "total = 4 × (0.30·relevance + 0.40·accuracy + 0.20·conciseness + 0.10·format)", ACCENT, True),
    (0, "Relevance (0.30): share of the question's content words the answer covers.", INK),
    (0, "Accuracy (0.40): grounding + adequate length, minus hedging and meta-commentary.", INK),
    (1, "Python mode can swap in an LLM-as-judge call when an API key is supplied.", MUTED),
    (0, "Conciseness (0.20): answer length against a band sized to the question.", INK),
    (1, "min = clamp(qWords×3, 12, 40), max = clamp(qWords×20, 60, 200)", MUTED),
    (0, "Format (0.10): structure detected — bullets, sections, paragraphs, numbered lists.", INK),
    (0, "Continuous sub-scores on purpose: integer criteria collapsed unrelated answers onto identical totals.", OK),
], size=15)

# ---- Slide 6: Why it is not always tied ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Deciding a winner honestly", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.35, 11.5, 5.3, [
    (0, "Compare full-precision totals first, then criterion by criterion:", INK),
    (1, "total_raw → accuracy → relevance → conciseness → format → answer word count", MUTED),
    (0, "Every reply names how it decided: decided_by = score | criteria:<name> | completeness | identical.", INK),
    (0, "margin reports the gap, so a close call is visible instead of hidden behind rounding.", INK),
    (0, "\"tie\" is reserved for byte-identical answers — not for two totals that round alike.", OK),
    (0, "Two defects found in testing and fixed:", INK),
    (1, "length ratio gave every real answer 1/5 on one-line questions → replaced with a word band", BAD),
    (1, "integer 1–5 sub-scores produced 3.8 vs 3.8 on unrelated answers → made continuous", BAD),
], size=15)

# ---- Slide 7: Safety & logging ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Mock connectors, retries, approval", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.35, 11.5, 5.3, [
    (0, "Default path is fully mocked: the mock connector runs inside the workflow, no network, no key.", OK),
    (0, "Bounded retries: at most 3 retries (4 attempts), then a logged error_code instead of a crash.", INK),
    (0, "Simulated failure: input \"trigger simulated connector failure\" exercises that branch on demand.", INK),
    (0, "Human approval before any external action: real AI only when use_real_ai is true AND a credential exists.", INK),
    (0, "Logs: append-only rows (run_id, event_id, prompt_id, model, status, scores, raw_output) + JSONL in Python.", INK),
    (0, "Secrets: runtime only, never logged, redacted on write; .env / .mcp.json gitignored; nothing in the export.", OK),
    (0, "Invalid events still get a log row with null scores, so rejections are auditable.", INK),
], size=15)

# ---- Slide 8: Demo page ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Demo page — two views, one rubric", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.35, 11.5, 5.3, [
    (0, "frontend/index.html — single file, vanilla JS, no build step.", INK),
    (0, "Tab 1 \"with n8n\": prompts A and B side by side, editable webhook URL, Gemini toggle (off = mock).", INK),
    (0, "Tab 2 \"with python\": posts to the local 127.0.0.1:8765/webhook endpoint.", INK),
    (0, "Shows both answers, per-criterion scores, totals /20, winner, decided_by and margin.", INK),
    (0, "If neither endpoint answers, the page scores in the browser with the same rubric so the demo still works.", INK),
    (0, "Reproduction path: import n8n-workflow.json → publish → open the page → run.", MUTED),
], size=15)

# ---- Slide 9: Evidence ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Verification", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.35, 11.5, 5.3, [
    (0, "pytest tests -q → 23 passed (validation, scorer, retries, redaction, gate, webhook, E2E).", OK),
    (0, "Dual prompt, mock → winner prompt-a, 18.4 vs 18.1, both status ok.", INK),
    (0, "Dual prompt, Gemini answers → rambling 17.6 vs structured 19.2, winner prompt-b, margin 1.6, decided_by score.", OK),
    (0, "Invalid event → status invalid, EMPTY_INPUT, no score, no connector call, logged.", INK),
    (0, "Simulated failure → SIMULATED_CONNECTOR_FAILURE logged; workflow keeps running.", INK),
    (0, "Dataset run (5 fixed events) → 4 scored, responders skipped because _source = dataset.", INK),
    (0, "Repeat event → identical total to the valid event (deterministic scorer).", INK),
], size=15)

# ---- Slide 10: Three-day plan ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Three-day execution plan", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.35, 11.5, 5.3, [
    (0, "Day 1 — mapped trigger, input schema, nodes and expected output in PRD.md; fixed the five test events; set the rubric weights.", INK),
    (0, "Day 2 — built the workflow and the error branch; ran normal, invalid and repeat events against the mock connector; wired logging.", INK),
    (0, "Day 3 — failure/recovery test, log inspection, secret redaction, workflow export with setup notes, notes + deck, push to GitHub.", INK),
    (0, "Testing found two real defects (the tied-scores rubric and a false \"workflow is broken\" report that was actually use_real_ai = false); both were fixed and re-verified.", MUTED),
], size=16)

# ---- Slide 11: Acceptance ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Acceptance checks", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.35, 11.5, 5.4, [
    (0, "Fixed inputs run against two prompts; rubric scores recorded. ✔", OK),
    (0, "Normal event produces the specified result. ✔", OK),
    (0, "Invalid event is rejected or routed safely (400, logged, never scored). ✔", OK),
    (0, "Simulated failure is logged with a bounded retry history. ✔", OK),
    (0, "No real external action occurs; mock is the default and real AI needs explicit opt-in. ✔", OK),
    (0, "Repeated events are handled as documented (new run row, identical score). ✔", OK),
], size=16)

# ---- Slide 12: Submission ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Deliverables", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.35, 11.5, 5.0, [
    (0, "GitHub repository: " + REPO, ACCENT),
    (0, "n8n-workflow.json — exported workflow, ready to import.", INK),
    (0, "Implementation notes: NOTES.md (requirement-by-requirement mapping, setup, verification).", INK),
    (0, "Source: src/ (Python prototype), frontend/index.html (demo), config/rubric.yaml, data/samples.json, tests/ (23 tests).", INK),
    (0, "This deck: presentation/AUTO-052_Prompt_Evaluation_Workflow.pptx", INK),
    (0, "Known limit: when the two prompts are different questions, the rubric ranks answer quality rather than prompt-template quality — the next step is a Gemini judge node.", MUTED),
], size=15)
textbox(s, 0.9, 6.7, 11.5, 0.4, "Deadline: 13 December 2026, 11:59 PM IST", size=14, color=ACCENT, bold=True)

os.makedirs("presentation", exist_ok=True)
out = "presentation/AUTO-052_Prompt_Evaluation_Workflow.pptx"
prs.save(out)
print(f"Saved {out} with {len(prs.slides._sldIdLst)} slides")
