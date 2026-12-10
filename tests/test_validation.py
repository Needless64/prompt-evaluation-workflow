"""TC-03: invalid input rejected at validation, routed to error branch."""
from validation import validate


def test_valid_input_passes():
    res = validate("some text", "prompt-a", config_dir="config")
    assert res.valid is True


def test_empty_input_rejected():
    res = validate(None, "prompt-a", config_dir="config")
    assert res.valid is False
    assert res.error_code == "EMPTY_INPUT"

    res = validate("", "prompt-a", config_dir="config")
    assert res.valid is False


def test_blank_input_rejected():
    res = validate("   ", "prompt-a", config_dir="config")
    assert res.valid is False


def test_unknown_prompt_rejected():
    res = validate("some text", "prompt-z", config_dir="config")
    assert res.valid is False
    assert res.error_code == "UNKNOWN_PROMPT"


def test_valid_prompts_come_from_config():
    assert validate("x", "prompt-a", config_dir="config").valid is True
    assert validate("x", "prompt-b", config_dir="config").valid is True
