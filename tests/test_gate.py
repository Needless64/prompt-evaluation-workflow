"""TC-08: human approval gate blocks external action by default."""
import os
from gate import is_approved, check


def test_gate_default_off():
    os.environ["APPROVE_EXTERNAL_ACTIONS"] = "0"
    assert is_approved() is False
    assert check("mock-llm-call") is False


def test_gate_can_open():
    os.environ["APPROVE_EXTERNAL_ACTIONS"] = "1"
    assert is_approved() is True
    assert check("mock-llm-call") is True
