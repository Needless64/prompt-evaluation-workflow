"""Real AI connector: Gemini Flash via REST. Runtime API key only, never stored or logged."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass


DEFAULT_MODEL = "gemini-1.5-flash"
BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


@dataclass
class AIResult:
    output: str | None
    model: str
    error_code: str | None = None
    status_code: int | None = None


def call(api_key: str, prompt: str, model: str = DEFAULT_MODEL, timeout: int = 60) -> AIResult:
    """Call Gemini Flash generateContent.

    The API key is passed per-request and never persisted or logged.
    Returns AIResult with output text on success, or error_code on failure.
    """
    if not api_key or not api_key.strip():
        return AIResult(output=None, model=model, error_code="MISSING_API_KEY", status_code=401)

    url = BASE_URL.format(model=model)
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key.strip(),
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return AIResult(
            output=None,
            model=model,
            error_code=f"HTTP_{e.code}",
            status_code=e.code,
        )
    except Exception as exc:  # network, timeout, etc.
        return AIResult(output=None, model=model, error_code=type(exc).__name__, status_code=None)

    try:
        candidates = payload.get("candidates", []) or []
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", []) or []
            text = "".join(part.get("text", "") for part in parts if part.get("text"))
            if text:
                return AIResult(output=text, model=model, status_code=status)
    except Exception:  # malformed response shape
        pass

    return AIResult(output=None, model=model, error_code="NO_OUTPUT_TEXT", status_code=status)
