"""Prompt evaluation workflow orchestrator.

Nodes: trigger -> validate -> transform/decision -> (mock | real AI) connector ->
scorer -> logger -> result.

When an API key is provided, the real Gemini Flash connector is used behind the
human-approval gate. Otherwise the mock connector runs (simulated, no external
action). Every run is logged with a trace ID; secrets are redacted.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from ai_connector import call as ai_call
from connector import call as mock_call
from gate import check as gate_check
from logger import RunLogger
from scorer import score as scorer_score
from transform import build_prompt, load_rubric
from trigger import receive
from validation import validate


@dataclass
class RunResult:
    event_id: str
    kind: str
    prompt_id: str
    model: str  # "mock" or the Gemini model name
    status: str  # ok | invalid | failed | recovered
    score: dict | None
    attempts: int
    latency_ms: int
    error_code: str | None
    run_id: str
    raw: str | None


class PromptEvalWorkflow:
    def __init__(self, config_dir: str = "config", log_dir: str = "logs"):
        self.config_dir = config_dir
        self.logger = RunLogger(log_dir=log_dir)
        self.max_retries = 3

    def run(self, sample: dict[str, Any], api_key: str | None = None, model_name: str | None = None) -> RunResult:
        # Trigger
        event = receive(sample)
        rubric = load_rubric(self.config_dir)

        # Validation
        validation = validate(event.input_text, event.prompt_id, config_dir=self.config_dir)
        if not validation.valid:
            run_id = self.logger.write({
                "event_id": event.event_id,
                "kind": event.kind,
                "prompt_id": event.prompt_id,
                "status": "invalid",
                "error_code": validation.error_code,
                "reason": validation.reason,
                "score": None,
            })
            return RunResult(
                event_id=event.event_id,
                kind=event.kind,
                prompt_id=event.prompt_id,
                model="mock",
                status="invalid",
                score=None,
                attempts=0,
                latency_ms=0,
                error_code=validation.error_code,
                run_id=run_id,
                raw=None,
            )

        # Transform / decision
        prompt_id, prompt_name, rendered = build_prompt(
            event.prompt_id, str(event.input_text), config_dir=self.config_dir
        )

        use_real_ai = bool(api_key and api_key.strip())

        # Human approval gate before any external action (real AI call is external)
        gate_check(f"ai-call:{prompt_id}", api_key_provided=use_real_ai)

        if use_real_ai:
            # Real AI: Gemini Flash
            ai = ai_call(api_key=api_key, prompt=rendered, model=model_name)
            conn_output = ai.output
            conn_error = ai.error_code
            conn_attempts = 1
            conn_latency = 0  # REST call is single-shot; latency not measured here
            model_used = ai.model
        else:
            # Mock connector with bounded retries
            conn = mock_call(
                prompt=rendered,
                input_text=str(event.input_text),
                max_retries=self.max_retries,
            )
            conn_output = conn.output
            conn_error = conn.error_code
            conn_attempts = conn.attempts
            conn_latency = conn.latency_ms
            model_used = "mock"

        # Failure / recovery branch
        if conn_error:
            run_id = self.logger.write({
                "event_id": event.event_id,
                "kind": event.kind,
                "prompt_id": prompt_id,
                "status": "failed",
                "error_code": conn_error,
                "reason": "connector failure after bounded retries",
                "score": None,
                "attempts": conn_attempts,
                "latency_ms": conn_latency,
                "model": model_used,
            })
            return RunResult(
                event_id=event.event_id,
                kind=event.kind,
                prompt_id=prompt_id,
                model=model_used,
                status="failed",
                score=None,
                attempts=conn_attempts,
                latency_ms=conn_latency,
                error_code=conn_error,
                run_id=run_id,
                raw=None,
            )

        # Score (content-based rubric; LLM-as-judge accuracy when API key given)
        score = scorer_score(
            conn_output, prompt_id, str(event.input_text), rubric,
            api_key=api_key if use_real_ai else None,
        )

        # Log (API key never written to logs)
        run_id = self.logger.write({
            "event_id": event.event_id,
            "kind": event.kind,
            "prompt_id": prompt_id,
            "status": "ok",
            "score": asdict(score),
            "attempts": conn_attempts,
            "latency_ms": conn_latency,
            "model": model_used,
        })

        return RunResult(
            event_id=event.event_id,
            kind=event.kind,
            prompt_id=prompt_id,
            model=model_used,
            status="ok",
            score=asdict(score),
            attempts=conn_attempts,
            latency_ms=conn_latency,
            error_code=None,
            run_id=run_id,
            raw=conn_output,
        )
