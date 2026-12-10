"""Human approval gate: blocks external actions unless explicitly approved.

Consent model:
- APPROVE_EXTERNAL_ACTIONS=1 env var -> global approval.
- api_key_provided=True -> user explicitly entered credentials and clicked Run,
  which counts as consent for that real-AI action.
Default OFF: no real external action occurs without consent.
"""
from __future__ import annotations

import os


def is_approved() -> bool:
    return os.getenv("APPROVE_EXTERNAL_ACTIONS", "0") == "1"


def check(action: str, api_key_provided: bool = False) -> bool:
    """Return True only if the human approval gate is open for `action`.

    `api_key_provided` signals the user deliberately supplied credentials for
    this run, which is treated as explicit consent for the real-AI call.
    """
    approved = is_approved() or api_key_provided
    if not approved:
        print(f"[gate] BLOCKED external action (no human approval): {action}")
    else:
        print(f"[gate] APPROVED external action: {action}")
    return approved
