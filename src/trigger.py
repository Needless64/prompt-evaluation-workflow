"""Trigger node: ingests a fixed sample input into a runnable event."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict
import uuid


@dataclass
class Event:
    event_id: str
    kind: str
    input_text: Any
    prompt_id: str


def receive(sample: Dict[str, Any]) -> Event:
    """Build an Event from one fixed sample input."""
    return Event(
        event_id=sample.get("id") or str(uuid.uuid4()),
        kind=sample.get("kind", "manual"),
        input_text=sample.get("input_text"),
        prompt_id=sample.get("prompt_id", "prompt-a"),
    )
