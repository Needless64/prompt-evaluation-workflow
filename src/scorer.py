"""Rubric scorer: content-based evaluation of model output.

Scores 0-5 per criterion (relevance, accuracy, conciseness, format_compliance),
weighted total out of 20. Criteria are continuous: integer-only components made
unrelated answers collapse onto identical totals.

Criteria:
- relevance: share of the question's content words the answer covers
- accuracy: grounding + adequate length, minus hedging and meta-commentary
  (LLM-as-judge when api_key is given)
- conciseness: answer length against a band sized to the question
- format_compliance: structure detected (bullets, paragraphs, sections)
"""
from __future__ import annotations

import re
from dataclasses import dataclass

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else", "when",
    "at", "from", "by", "for", "with", "about", "into", "through", "during",
    "before", "after", "above", "below", "to", "of", "in", "is", "are", "was",
    "were", "be", "been", "being", "have", "has", "had", "having", "do", "does",
    "did", "doing", "i", "you", "he", "she", "it", "we", "they", "what", "which",
    "who", "whom", "this", "that", "these", "those", "am", "can", "could",
    "should", "would", "may", "might", "must", "shall",
}

HEDGES = ["i don't know", "i cannot", "unsure", "not sure", "as an ai"]
META = [
    "the user is asking", "the user wants", "i need to understand",
    "to provide a structured", "here are a few possibilities",
    "could you clarify", "what specific aspect",
]
DEFAULT_WEIGHTS = {
    "relevance": 0.3, "accuracy": 0.4, "conciseness": 0.2, "format_compliance": 0.1,
}


@dataclass
class RubricScore:
    criteria: dict[str, float]
    total: float
    max_total: float
    breakdown: dict[str, str]  # human-readable why per criterion


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9']+", text.lower()))


def _content_words(text: str) -> set[str]:
    return _tokenize(text) - STOPWORDS


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def score(
    output: str | None,
    prompt_id: str,
    input_text: str,
    rubric: dict,
    api_key: str | None = None,
) -> RubricScore:
    """Score a model output against the rubric using content analysis.

    Same inputs -> same scores (deterministic heuristics). Accuracy falls back
    to heuristic when no API key; LLM-as-judge when api_key provided.
    """
    criteria_cfg = rubric.get("criteria", {})
    max_total = rubric.get("max_total", 20)
    breakdown: dict[str, str] = {}

    if output is None or not output.strip():
        zero = {c: 0 for c in criteria_cfg}
        return RubricScore(
            criteria=zero,
            total=0.0,
            max_total=max_total,
            breakdown={c: "no output produced" for c in criteria_cfg},
        )

    out_clean = output.strip()
    out_words = _content_words(out_clean)
    in_words = _content_words(input_text)
    shared = out_words & in_words
    coverage = len(shared) / len(in_words) if in_words else 0.0

    out_len = len(out_clean.split())
    in_len = len(input_text.split())

    # ---- relevance: how much of the question's content the answer covers ----
    relevance = 3.0 if not in_words else 5.0 * min(1.0, coverage / 0.8)
    breakdown["relevance"] = f"{len(shared)} of {len(in_words)} question terms covered"

    # ---- conciseness: length against a band sized to the question ----
    # A raw answer/question ratio punished every real answer to a short
    # question; the band keeps short questions from forcing a 1/5.
    min_words = _clamp(in_len * 3, 12, 40)
    max_words = _clamp(in_len * 20, 60, 200)
    if out_len < min_words:
        conciseness = 5.0 * (0.4 + 0.6 * out_len / min_words)
    elif out_len <= max_words:
        conciseness = 5.0
    else:
        conciseness = 5.0 * _clamp(1.0 - (out_len - max_words) / max_words, 0.2, 1.0)
    breakdown["conciseness"] = (
        f"{out_len} words (target {int(min_words)}-{int(max_words)} "
        f"for a {in_len}-word question)"
    )

    # ---- format_compliance: structure detected in output ----
    has_bullets = bool(re.search(r"^\s*[-*\u2022]|\d+\.\s", out_clean, re.MULTILINE))
    has_sections = bool(re.search(r"^[A-Z][A-Za-z ]{3,}:\s*$", out_clean, re.MULTILINE))
    has_paragraphs = out_clean.count("\n\n") >= 1
    has_numbered = bool(re.search(r"\d+\.\s", out_clean))
    structure_score = sum([has_bullets, has_sections, has_paragraphs, has_numbered])
    format_compliance = float(min(5, structure_score + 1))  # at least 1 for plain text
    detected = [
        name for name, found in [
            ("bullets", has_bullets), ("sections", has_sections),
            ("paragraphs", has_paragraphs), ("numbered list", has_numbered),
        ] if found
    ]
    breakdown["format_compliance"] = "structure detected: " + ", ".join(detected)

    # ---- accuracy: heuristic by default, LLM-as-judge with API key ----
    meta_hit = any(p in out_clean.lower() for p in META)
    hedge_hit = any(p in out_clean.lower() for p in HEDGES)
    accuracy = _heuristic_accuracy(coverage, out_len, meta_hit, hedge_hit)
    breakdown["accuracy"] = f"{coverage:.2f} grounding"
    if meta_hit:
        breakdown["accuracy"] += ", penalised for meta-commentary"
    if hedge_hit:
        breakdown["accuracy"] += ", penalised for hedging"
    if api_key and api_key.strip():
        try:
            from ai_connector import call as ai_call
            judge = ai_call(
                api_key=api_key,
                prompt=(
                    "You are an impartial evaluator. Rate the accuracy of the "
                    "model's answer below on a 0-5 integer scale. Consider whether "
                    "the answer is factually sound and directly answers the input. "
                    "Reply with ONLY the integer.\n\n"
                    f"INPUT: {input_text}\n\n"
                    f"MODEL ANSWER: {out_clean}\n\nSCORE:"
                ),
            )
            if judge.output and judge.output.strip():
                try:
                    accuracy = float(max(0, min(5, int(judge.output.strip()))))
                    breakdown["accuracy"] = "LLM-as-judge (Gemini)"
                except ValueError:
                    pass  # keep heuristic
        except Exception:
            pass  # keep heuristic on judge failure

    criteria: dict[str, float] = {
        "relevance": round(relevance, 2),
        "accuracy": round(accuracy, 2),
        "conciseness": round(conciseness, 2),
        "format_compliance": round(format_compliance, 2),
    }

    weights = {k: float(v.get("weight", DEFAULT_WEIGHTS.get(k, 0.25))) for k, v in criteria_cfg.items()}
    # weights sum to 1 over 0-5 criteria, scaled x4 so the total really is /20
    total = round(
        4 * (
            relevance * weights.get("relevance", 0.3)
            + accuracy * weights.get("accuracy", 0.4)
            + conciseness * weights.get("conciseness", 0.2)
            + format_compliance * weights.get("format_compliance", 0.1)
        ),
        2,
    )

    return RubricScore(
        criteria=criteria,
        total=total,
        max_total=max_total,
        breakdown=breakdown,
    )


def _heuristic_accuracy(
    coverage: float, out_len: int, meta_hit: bool = False, hedge_hit: bool = False
) -> float:
    """Heuristic plausibility score 0-5 when no judge API key available."""
    value = 2.5 + 2.0 * coverage
    if 12 <= out_len <= 200:
        value += 0.5
    if meta_hit:
        value -= 1.5
    if hedge_hit:
        value -= 1.5
    return _clamp(value, 0.0, 5.0)
