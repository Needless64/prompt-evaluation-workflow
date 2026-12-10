from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

DARK = RGBColor(0x09, 0x0A, 0x0B)
PANEL = RGBColor(0x11, 0x13, 0x15)
INK = RGBColor(0xE7, 0xED, 0xF1)
MUTED = RGBColor(0x8A, 0x93, 0x9D)
ACCENT = RGBColor(0xFF, 0xB7, 0x03)
OK = RGBColor(0x39, 0xFF, 0x14)
BAD = RGBColor(0xFF, 0x4D, 0x4D)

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


def textbox(s, x, y, w, h, text, size=18, color=INK, bold=False, font="Space Mono", align=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    lines = text.split("\n") if isinstance(text, str) else text
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if align: p.alignment = align
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
        r.font.name = font
    return tb


def bullets(s, x, y, w, h, items, size=16, color=INK, font="Space Mono"):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    first = True
    for lvl, txt, col in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = lvl
        r = p.add_run(); r.text = ("• " if lvl == 0 else "– ") + txt
        r.font.size = Pt(size); r.font.color.rgb = col; r.font.name = font
    return tb


# ---- Slide 1: Title ----
s = add_slide()
textbox(s, 0.9, 1.6, 11.5, 1.2, "PROMPT EVALUATION WORKFLOW", size=44, color=ACCENT, bold=True)
textbox(s, 0.9, 2.9, 11.5, 0.6, "AUTO-052 · Individual Assignment · AI Automations", size=22, color=MUTED)
textbox(s, 0.9, 3.7, 11.5, 1.0, "Run fixed sample inputs against two prompts and record rubric scores.\nStandalone prototype — no real company integration.", size=16, color=INK)
textbox(s, 0.9, 5.2, 11.5, 0.5, "Tools: Python · pytest · Gemini Flash (real-AI mode) · Mock webhook · Git", size=14, color=MUTED)
textbox(s, 0.9, 6.6, 11.5, 0.4, "Deadline: 13 December 2026, 11:59 PM IST   |   Branch: codex/codex-branch → main", size=14, color=ACCENT)

# ---- Slide 2: Overview ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "What this project does", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.4, 11.5, 5.2, [
    (0, "Input: fixed sample text (typed or uploaded via webhook).", INK),
    (0, "Two prompts: Prompt A (baseline) and Prompt B (candidate) answer the same input.", INK),
    (0, "Rubric grades each answer: relevance, accuracy, conciseness, format compliance (0–5 each, weighted total /20).", INK),
    (0, "Mock mode by default — no external calls. Real Gemini Flash mode optional (runtime API key only).", INK),
    (0, "Every run logged with trace ID; results stored as JSONL + CSV; workflow exportable with setup notes.", INK),
    (0, "Frontend page: submit input, see scores + raw output on screen, local fallback if webhook down.", INK),
], size=16)

# ---- Slide 3: Architecture ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Workflow nodes", size=28, color=ACCENT, bold=True)
flow = "Trigger → Validation → Transform/Decision → Connector (mock or Gemini Flash) → Rubric Scorer → JSONL Logger → Approval Gate → Export"
textbox(s, 0.9, 1.2, 11.5, 0.7, flow, size=16, color=INK, bold=True)
bullets(s, 0.9, 2.2, 11.5, 4.6, [
    (0, "Trigger: ingests fixed sample inputs.", INK),
    (0, "Validation: rejects blank/missing input and unknown prompt IDs; invalid events route to error branch, no score, no external action.", INK),
    (0, "Transform/Decision: selects Prompt A or B, fills the template.", INK),
    (0, "Connector: mock (bounded retries, max 3) OR real Gemini Flash generateContent (runtime key, approval-gated).", INK),
    (0, "Scorer: deterministic 0–5 per criterion; same input → same score.", INK),
    (0, "Logger: append-only JSONL, trace IDs, secrets redacted.", INK),
    (0, "Approval gate: default OFF; blocks any real external action.", INK),
], size=15)

# ---- Slide 4: Security ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Safety & security", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.4, 11.5, 5.2, [
    (0, "No real external action by default — mock connector simulates all AI calls.", OK),
    (0, "Real AI only when you paste a Gemini API key and click Run (explicit consent).", INK),
    (0, "API key used per-request, never written to disk, never logged, never committed.", OK),
    (0, "Secrets redacted at log write (api_key, token, password, sk-… patterns).", OK),
    (0, ".env gitignored; only .env.example committed.", OK),
    (0, "Human approval gate blocks any external action unless consent given.", INK),
], size=15)

# ---- Slide 5: Tests ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Automated tests (pytest)", size=28, color=ACCENT, bold=True)
textbox(s, 0.9, 1.3, 11.5, 0.5, "23 tests pass — unit + end-to-end, network mocked (no live Gemini calls in tests).", size=15, color=MUTED)
bullets(s, 0.9, 2.0, 11.5, 4.8, [
    (0, "Validation: blank/empty input rejected; unknown prompt rejected (TC-03).", INK),
    (0, "Scorer: deterministic — same input → same score; null output → zero (TC-01/TC-02).", INK),
    (0, "Connector: success in 1 attempt; failure bounded to 4 attempts (1 + 3 retries) (TC-04).", INK),
    (0, "Logger: secrets redacted; JSONL append-only with trace ID (TC-07).", INK),
    (0, "Approval gate: default OFF, blocks external action (TC-08).", INK),
    (0, "E2E: valid ×2 ok, invalid rejected, failure logged, repeat deterministic, gate stays off (TC-05/TC-06).", INK),
    (0, "Webhook: valid input 200, missing id → 400, invalid input rejected.", INK),
], size=15)

# ---- Slide 6: Benchmark ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Prompt comparison benchmark", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.4, 11.5, 5.2, [
    (0, "Fixed inputs run against Prompt A (baseline) and Prompt B (candidate) with identical rubric.", INK),
    (0, "Deterministic scoring: same input → same score, so results are comparable.", INK),
    (0, "Pairwise win rate: Prompt B beats Prompt A on the same input.", INK),
    (0, "Report: mean weighted score per prompt, delta (B − A), win rate, per-run detail.", INK),
    (0, "Output: benchmark/report_<date>.md + results/summary_<date>.csv.", INK),
], size=15)

# ---- Slide 7: Real AI mode ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Real AI mode — Gemini Flash", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.4, 11.5, 5.2, [
    (0, "Model: gemini-1.5-flash via REST generateContent (x-goog-api-key header).", INK),
    (0, "Same Flash model for both prompts — results not biased by model choice.", OK),
    (0, "API key entered at runtime in the frontend; never stored, never logged.", OK),
    (0, "Routes through human-approval gate — your click = consent for the real call.", INK),
    (0, "Falls back to mock mode if webhook down or no key provided.", INK),
], size=15)

# ---- Slide 8: Frontend ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Frontend demo page (frontend/index.html)", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.4, 11.5, 5.2, [
    (0, "Single HTML file, vanilla JS, no build step — open directly in browser.", INK),
    (0, "Input text + Prompt A/B selector + API key field + real-AI toggle.", INK),
    (0, "POSTs to mock webhook http://127.0.0.1:8765/webhook; shows run ID, status, model, raw output, rubric scores on screen.", INK),
    (0, "Local fallback mode when webhook unreachable — deterministic simulated scoring still works.", INK),
    (0, "Ctrl+Enter to submit; run log panel below.", INK),
], size=15)

# ---- Slide 9: Plan & submission ----
s = add_slide()
textbox(s, 0.9, 0.4, 11.5, 0.6, "Three-day plan & submission", size=28, color=ACCENT, bold=True)
bullets(s, 0.9, 1.4, 11.5, 5.2, [
    (0, "Day 1: map trigger, schema, nodes, expected output; prepare three synthetic test events; define rubric.", INK),
    (0, "Day 2: implement workflow + error branch; run normal and invalid events against mock services; wire logging + approval gate.", INK),
    (0, "Day 3: failure/recovery test; inspect logs; redact secrets; export workflow + setup notes; run benchmark; finalize notes + PPT.", INK),
    (0, "Deliverables: GitHub repo link · implementation notes (NOTES.md, PRD.md, CRITIQUE.md) · PowerPoint (this file).", INK),
    (0, "Deadline: 13 December 2026, 11:59 PM IST.", ACCENT, True),
], size=15)

prs.save("presentation/AUTO-052_Prompt_Evaluation_Workflow.pptx")
print("Saved presentation/AUTO-052_Prompt_Evaluation_Workflow.pptx with", len(prs.slides.__iter__.__self__._sldIdLst), "slides")
