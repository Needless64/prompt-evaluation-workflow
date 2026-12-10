"""Webhook endpoint: POST /webhook runs the workflow and returns the result."""
import json
import socket
import threading
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer

import webhook


def _free_port() -> int:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_webhook_valid_input():
    port = _free_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), webhook.WebhookHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        sample = {"id": "evt-wh", "kind": "valid",
                  "input_text": "Explain bounded retries in HTTP clients.",
                  "prompt_id": "prompt-a"}
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/webhook",
            data=json.dumps(sample).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            body = json.loads(resp.read().decode("utf-8"))
        assert body["status"] == "ok"
        assert body["prompt_id"] == "prompt-a"
        assert body["score"] is not None
        assert body["run_id"]
    finally:
        server.shutdown()


def test_webhook_invalid_input():
    port = _free_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), webhook.WebhookHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        sample = {"id": "evt-wh-invalid", "kind": "invalid",
                  "input_text": None, "prompt_id": "prompt-a"}
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/webhook",
            data=json.dumps(sample).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            body = json.loads(resp.read().decode("utf-8"))
        assert body["status"] == "invalid"
        assert body["error_code"] == "EMPTY_INPUT"
    finally:
        server.shutdown()


def test_webhook_bad_json():
    port = _free_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), webhook.WebhookHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/webhook",
            data=b"{not json",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req, timeout=5)
            assert False, "expected HTTPError"
        except urllib.error.HTTPError as e:
            assert e.code == 400
    finally:
        server.shutdown()
