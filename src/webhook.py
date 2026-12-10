"""Mock webhook trigger: HTTP POST endpoint that runs the workflow.

Accepts optional `api_key` in the JSON body. When provided and `use_real_ai`
is true, the workflow calls real Gemini Flash behind the approval gate. The key
is used per-request and never logged or stored.
"""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workflow import PromptEvalWorkflow


class WebhookHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        body = (json.dumps(payload) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self._send_json(204, {})

    def do_POST(self) -> None:
        if self.path != "/webhook":
            self._send_json(404, {"error": "not found"})
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        try:
            sample = json.loads(body)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "invalid json"})
            return

        api_key = sample.pop("api_key", None)
        use_real_ai = bool(sample.pop("use_real_ai", False)) and bool(api_key)
        model_name = sample.pop("model", None) or "gemini-1.5-flash"

        event_id = sample.get("id")
        if not event_id:
            self._send_json(400, {"error": "missing required field: id"})
            return

        wf = PromptEvalWorkflow()
        result = wf.run(sample, api_key=api_key if use_real_ai else None, model_name=model_name)

        payload = {
            "event_id": result.event_id,
            "status": result.status,
            "prompt_id": result.prompt_id,
            "model": result.model,
            "score": result.score,
            "raw": result.raw,
            "attempts": result.attempts,
            "latency_ms": result.latency_ms,
            "error_code": result.error_code,
            "run_id": result.run_id,
        }
        self._send_json(200, payload)

    def log_message(self, format, *args) -> None:
        return  # silence default stderr logging


def run(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), WebhookHandler)
    print(f"[webhook] listening on http://{host}:{port}/webhook")
    server.serve_forever()


if __name__ == "__main__":
    run()
