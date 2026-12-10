"""Real AI connector tests (network mocked - no live Gemini calls in tests)."""
import json
from unittest.mock import patch, MagicMock
from ai_connector import call, DEFAULT_MODEL


def _mock_urlopen(payload, status=200):
    m = MagicMock()
    m.status = status
    m.read.return_value = json.dumps(payload).encode("utf-8")
    cm = MagicMock()
    cm.__enter__.return_value = m
    cm.__exit__.return_value = False
    return cm


def test_flash_model_default():
    assert DEFAULT_MODEL == "gemini-2.5-flash"


def test_missing_api_key():
    res = call("", "hello")
    assert res.output is None
    assert res.error_code == "MISSING_API_KEY"
    assert res.status_code == 401


def test_success_returns_text():
    payload = {
        "candidates": [
            {"content": {"parts": [{"text": "bounded retry = cap retries at N"}]}},
        ]
    }
    with patch("urllib.request.urlopen", return_value=_mock_urlopen(payload)):
        res = call("sk-test1234567890", "Explain bounded retries", model="gemini-1.5-flash")
    assert res.output == "bounded retry = cap retries at N"
    assert res.model == "gemini-1.5-flash"
    assert res.error_code is None


def test_http_error_handled():
    class FakeHTTPError(Exception):
        code = 400
    class FakeURLError(Exception):
        pass
    import urllib.error
    # Simulate HTTPError by raising from urlopen
    def raise_http(*a, **k):
        raise urllib.error.HTTPError("http://x", 400, "bad key", {}, None)
    with patch("urllib.request.urlopen", side_effect=raise_http):
        res = call("sk-test1234567890", "hello")
    assert res.output is None
    assert res.error_code == "HTTP_400"
    assert res.status_code == 400


def test_no_output_text():
    payload = {"candidates": [{"content": {"parts": []}}]}
    with patch("urllib.request.urlopen", return_value=_mock_urlopen(payload)):
        res = call("sk-test1234567890", "hello")
    assert res.output is None
    assert res.error_code == "NO_OUTPUT_TEXT"
