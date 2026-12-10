"""Transformation / decision node: select prompt and fill template."""
from __future__ import annotations

import yaml
from pathlib import Path


def load_rubric(config_dir: str = "config") -> dict:
    with open(Path(config_dir) / "rubric.yaml", "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def build_prompt(prompt_id: str, input_text: str, config_dir: str = "config") -> tuple[str, str, str]:
    """Return (prompt_id, prompt_name, rendered_prompt)."""
    rubric = load_rubric(config_dir)
    prompts = rubric.get("prompts", {})
    spec = None
    for key, candidate in prompts.items():
        if candidate.get("id") == prompt_id or key == prompt_id:
            spec = candidate
            break
    if spec is None:
        raise ValueError(f"unknown prompt_id: {prompt_id}")
    rendered = spec["template"].replace("{input_text}", input_text)
    return prompt_id, spec.get("name", prompt_id), rendered
