"""Mock LLM connector: bounded retries, simulated latency, fault injection."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass


@dataclass
class ConnectorResult:
    output: str | None
    attempts: int
    latency_ms: int
    error_code: str | None = None


def call(prompt: str, input_text: str, max_retries: int = 3, latency_ms: int = 50) -> ConnectorResult:
    """Simulate an LLM call with bounded retries.

    Fault injection: input_text starting with 'trigger simulated connector failure'
    forces every attempt to fail, exercising the failure branch.
    """
    attempts = 0
    total_latency = 0
    last_error: str | None = None

    while attempts <= max_retries:
        attempts += 1
        if latency_ms:
            time.sleep(latency_ms / 1000.0)
            total_latency += latency_ms

        if input_text and input_text.startswith("trigger simulated connector failure"):
            last_error = "SIMULATED_CONNECTOR_FAILURE"
            if attempts <= max_retries:
                continue
            return ConnectorResult(
                output=None,
                attempts=attempts,
                latency_ms=total_latency,
                error_code=last_error,
            )

        output = (
            f"[mock-llm] response to: {input_text[:60]}{'...' if len(input_text) > 60 else ''}\n"
            f"prompt_used: {prompt[:40]}...\n"
            "status: ok\n"
        )
        return ConnectorResult(
            output=output,
            attempts=attempts,
            latency_ms=total_latency,
            error_code=None,
        )

    return ConnectorResult(
        output=None,
        attempts=attempts,
        latency_ms=total_latency,
        error_code=last_error or "UNKNOWN_ERROR",
    )
