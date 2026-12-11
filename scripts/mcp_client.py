"""Minimal MCP streamable-HTTP client for the n8n MCP server in .mcp.json."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

CFG = json.loads(Path(".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["n8n-mcp"]
URL, HEADERS = CFG["url"], CFG["headers"]
SESSION: dict[str, str] = {}


def _parse_sse(raw: str) -> list[dict]:
    out = []
    for block in raw.split("\n\n"):
        data = [ln[5:] for ln in block.splitlines() if ln.startswith("data:")]
        if data:
            try:
                out.append(json.loads("\n".join(data)))
            except json.JSONDecodeError:
                pass
    return out


def post(payload: dict) -> list[dict]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        **HEADERS,
        **SESSION,
    }
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            sid = resp.headers.get("Mcp-Session-Id")
            if sid:
                SESSION["Mcp-Session-Id"] = sid
            return _parse_sse(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise SystemExit(f"HTTP {e.code}: {body[:800]}")


def initialize() -> None:
    post({
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "buffy", "version": "1.0"}},
    })
    post({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})


def rpc(method: str, params: dict, rid: int = 2) -> dict:
    for msg in post({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}):
        if msg.get("id") == rid:
            if "error" in msg:
                raise SystemExit(json.dumps(msg["error"])[:1500])
            return msg.get("result", {})
    raise SystemExit("no response")


def call_tool(name: str, arguments: dict) -> str:
    result = rpc("tools/call", {"name": name, "arguments": arguments})
    parts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
    return "\n".join(parts) or json.dumps(result)[:4000]


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    initialize()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tools"
    if cmd == "tools":
        for t in rpc("tools/list", {}).get("tools", []):
            print(f"{t['name']}: {t.get('description', '')[:110]}")
    elif cmd == "call":
        print(call_tool(sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}))
    elif cmd == "save":
        Path(sys.argv[3]).write_text(call_tool(sys.argv[2], json.loads(sys.argv[4])), encoding="utf-8")
        print(f"saved {sys.argv[3]}")
    else:
        print(call_tool(cmd, json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}))
