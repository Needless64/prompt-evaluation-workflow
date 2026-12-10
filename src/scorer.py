"""Rubric scorer: real content-based evaluation of model output.

Scores 0-5 per criterion (relevance, accuracy, conciseness, format_compliance),
weighted total / 20. Replaces the old hash trick — scores now derive from the
actual model output text.

Criteria:
- relevance: output addresses the input (keyword overlap + semantic tokens)
- accuracy: factual soundness — heuristic by default, LLM-as-judge when api_key given
- conciseness: output length appropriate to input complexity
- format_compliance: structure detected (bullets, paragraphs, sections)
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class RubricScore:
    criteria: dict[str, int]
    total: float
    max_total: float
    breakdown: dict[str, str]  # human-readable why per criterion


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9']+", text.lower()))


def _stopwords() -> set[str]:
    return {
        "the", "a", "an", "and", "or", "but", "if", "then", "else", "when",
        "at", "from", "by", "for", "with", "about", "into", "through", "during",
        "before", "after", "above", "below", "to", "of", "in", "is", "are", "was",
        "were", "be", "been", "being", "have", "has", "had", "having", "do", "does",
        "did", "doing", "i", "you", "he", "she", "it", "we", "they", "what", "which",
        "who", "whom", "this", "that", "these", "those", "am", "is", "are", "was",
        "were", "can", "could", "should", "would", "may", "might", "must", "shall",
    }


def score(
    output: str | None,
    prompt_id: str,
    input_text: str,
    rubric: dict,
    api_key: str | None = None,
) -> RubricScore:
    """Score a model output against the rubric using real content analysis.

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
    out_tokens = _tokenize(out_clean) - _stopwords()
    in_tokens = _tokenize(input_text) - _stopwords()

    # ---- relevance: keyword overlap between input and output ----
    if in_tokens:
        overlap = len(out_tokens & in_tokens) / max(len(in_tokens), 1)
        relevance = min(5, int(round(overlap * 5)))
    else:
        relevance = 3
    breakdown["relevance"] = (
        f"{len(out_tokens & in_tokens)} shared content words with input"
    )

    # ---- conciseness: length appropriate to input complexity ----
    in_len = len(input_text.split())
    out_len = len(out_clean.split())
    if in_len > 0:
        ratio = out_len / in_len
        # ideal ratio 0.5–2.0; score drops outside that band
        if 0.5 <= ratio <= 2.0:
            conciseness = 5
        elif ratio < 0.5:
            conciseness = max(1, int(round(ratio * 10)))
        else:
            conciseness = max(1, 5 - int(round((ratio - 2.0))))
    else:
        conciseness = 3
    conciseness = min(5, max(1, conciseness))
    breakdown["conciseness"] = f"{out_len} words vs {in_len} input words"

    # ---- format_compliance: structure detected in output ----
    has_bullets = bool(re.search(r"^[\s]*[-*•]|\d+\.\s", out_clean, re.MULTILINE))
    has_sections = bool(re.search(r"^[A-Z][A-Za-z ]{3,}:\s*$", out_clean, re.MULTILINE))
    has_paragraphs = out_clean.count("\n\n") >= 1
    has_numbered = bool(re.search(r"\d+\.\s", out_clean))
    structure_score = sum([has_bullets, has_sections, has_paragraphs, has_numbered])
    format_compliance = min(5, structure_score + 1)  # at least 1 for plain text
    breakdown["format_compliance"] = "structure detected: " + ", ".join(
        [s for s, f in [
            ("bullets", has_bullets), ("sections", has_sections),
            ("paragraphs", has_paragraphs), ("numbered list", has_numbered)
        ] if f]
    ) or "plain text"

    # ---- accuracy: heuristic by default, LLM-as-judge with API key ----
    accuracy = _heuristic_accuracy(out_clean, input_text)
    breakdown["accuracy"] = "heuristic plausibility check"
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
                    accuracy = max(0, min(5, int(judge.output.strip())))
                    breakdown["accuracy"] = "LLM-as-judge (Gemini)"
                except ValueError:
                    pass  # keep heuristic
        except Exception:
            pass  # keep heuristic on judge failure

    criteria: dict[str, int] = {
        "relevance": relevance,
        "accuracy": accuracy,
        "conciseness": conciseness,
        "format_compliance": format_compliance,
    }

    weights = {k: float(v.get("weight", 0.25)) for k, v in criteria_cfg.items()}
    total = round(
        relevance * weights.get("relevance", 0.3)
        + accuracy * weights.get("accuracy", 0.4)
        + conciseness * weights.get("conciseness", 0.2)
        + format_compliance * weights.get("format_compliance", 0.1),
        2,
    )

    return RubricScore(
        criteria=criteria,
        total=total,
        max_total=max_total,
        breakdown=breakdown,
    )


def _heuristic_accuracy(output: str, input_text: str) -> int:
    """Heuristic plausibility score 0-5 when no judge API key available."""
    score = 3  # neutral start
    out_lower = output.lower()
    in_lower = input_text.lower()

    # penalize obvious non-answers
    if any(p in out_lower for p in ["i don't know", "i cannot", "unsure", "not sure"]):
        score -= 1
    # reward if key input terms appear in output (grounding signal)
    in_keywords = _tokenize(in_lower) - _stopwords()
    if in_keywords:
        hit = len(_tokenize(out_lower) & in_keywords) / max(len(in_keywords), 1)
        score += int(round(hit * 2))
    # reward moderate length (too short = likely incomplete)
    if 20 <= len(output.split()) <= 200:
        score += 1
    return min(5, max(0, score))
