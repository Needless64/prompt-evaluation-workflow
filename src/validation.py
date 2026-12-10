"""Validation node: schema check on input. Invalid events route to error branch."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ValidationResult:
    valid: bool
    error_code: str | None = None
    reason: str | None = None


def _valid_prompt_ids(config_dir: str = "config") -> set[str]:
    with open(Path(config_dir) / "rubric.yaml", "r", encoding="utf-8") as fh:
        rubric = yaml.safe_load(fh)
    return {spec.get("id") for spec in rubric.get("prompts", {}).values() if spec.get("id")}


def validate(event_input: Any, prompt_id: str | None, config_dir: str = "config") -> ValidationResult:
    """Require non-empty input_text and a prompt_id defined in rubric.yaml."""
    if event_input is None or (isinstance(event_input, str) and not event_input.strip()):
        return ValidationResult(valid=False, error_code="EMPTY_INPUT", reason="input_text is missing or blank")
    if prompt_id not in _valid_prompt_ids(config_dir):
        return ValidationResult(valid=False, error_code="UNKNOWN_PROMPT", reason=f"unknown prompt_id: {prompt_id}")
    return ValidationResult(valid=True)
