"""Rubric scorer: deterministic 0-5 per criterion, weighted total / 20."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any


@dataclass
class RubricScore:
    criteria: dict[str, int]
    total: float
    max_total: float


def _bucket(digest_hex: str, start: int, length: int = 1) -> int:
    """Deterministic 0-5 from a slice of the hex digest."""
    chunk = int(digest_hex[start:start + length], 16)
    return chunk % 6


def score(output: str | None, prompt_id: str, input_text: str, rubric: dict) -> RubricScore:
    """Score a mock LLM output deterministically. Same inputs -> same scores."""
    criteria_cfg = rubric.get("criteria", {})
    max_total = rubric.get("max_total", 20)

    if output is None:
        return RubricScore(criteria={c: 0 for c in criteria_cfg}, total=0.0, max_total=max_total)

    seed = f"{prompt_id}:{input_text}:{output}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()

    criteria: dict[str, int] = {}
    offsets = {"relevance": 0, "accuracy": 1, "conciseness": 2, "format_compliance": 3}
    total = 0.0
    i = 0
    for name, cfg in criteria_cfg.items():
        value = _bucket(digest, offsets.get(name, i % 4))
        criteria[name] = value
        total += value * float(cfg.get("weight", 0.25))
        i += 1

    return RubricScore(criteria=criteria, total=round(total, 2), max_total=max_total)
