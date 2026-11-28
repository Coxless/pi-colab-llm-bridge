#!/usr/bin/env python3
"""テストハーネス自体を検証するための、ルールベースの OpenAI 互換モックサーバ。

LLM は載っていない。tests/api の各スクリプトや Pi 設定が「正しく動く経路」を
Colab なしで確認するためのもの（GPU 不要・標準ライブラリのみ）。

    python tests/mock/mock_openai_server.py --port 8765 --api-key sk-test

挙動:
- /health, /v1/models
- Bearer キー不一致で 401
- tools があり、最後のメッセージが user で、ファイル名らしき語を含む → read の tool_calls を返す
  （a.txt と b.txt の両方なら 2 件）
- 最後のメッセージが tool → その内容を引用した最終回答
- それ以外 → 単純な応答（"pong" / 大文字指示 / 数え上げ）
- stream=True なら SSE（tool_calls は arguments を分割して送る）
"""
from __future__ import annotations

import argparse
import json
import re
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "qwen3-8b"
API_KEY = "sk-test"


def respond(body: dict) -> dict:
    msgs = body.get("messages", [])
    last = msgs[-1] if msgs else {"role": "user", "content": ""}
    content = last.get("content") or ""
    if isinstance(content, list):
        content = " ".join(p.get("text", "") for p in content if isinstance(p, dict))
    system = " ".join(str(m.get("content")) for m in msgs if m.get("role") in ("system", "developer"))

    if last.get("role") == "tool":
        return {"content": f"The tool returned: {content}", "tool_calls": None}
    if body.get("tools") and last.get("role") == "user":
        files = re.findall(r"[\w./-]+\.(?:txt|py|md)", content)
        if files:
            calls = [{"id": f"call_{uuid.uuid4().hex[:8]}", "type": "function",
                      "function": {"name": "read", "arguments": json.dumps({"path": f})}} for f in files]
            return {"content": None, "tool_calls": calls}
    if "uppercase" in system.lower():
        return {"content": content.upper(), "tool_calls": None}
    if "pong" in content.lower():
        return {"content": "pong", "tool_calls": None}
    m = re.search(r"from 1 to (\d+)", content)
    if m:
        return {"content": " ".join(str(i) for i in range(1, int(m.group(1)) + 1)), "tool_calls": None}
    return {"content": "OK.", "tool_calls": None}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 静かに
        pass

    def _json(self, code: int, obj: dict) -> None:
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _auth(self) -> bool:
        if self.headers.get("Authorization") != f"Bearer {API_KEY}":
            self._json(401, {"error": {"message": "Invalid API Key", "type": "authentication_error"}})
            return False
        return True

    def do_GET(self):
        if self.path == "/health":
            return self._json(200, {"status": "ok"})
        if self.path == "/v1/models":
            return self._json(200, {"object": "list", "data": [{"id": MODEL, "object": "model"}]})
        self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self._json(404, {"error": "not found"})
        if not self._auth():
            return
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        out = respond(body)
        finish = "tool_calls" if out["tool_calls"] else "stop"
        cid = f"chatcmpl-{uuid.uuid4().hex[:10]}"
        usage = {"prompt_tokens": 42, "completion_tokens": len((out["content"] or "x").split()),
                 "total_tokens": 0}
        if not body.get("stream"):
            msg = {"role": "assistant", "content": out["content"]}
            if out["tool_calls"]:
                msg["tool_calls"] = out["tool_calls"]
            return self._json(200, {"id": cid, "object": "chat.completion", "created": int(time.time()),
                                    "model": MODEL, "choices": [{"index": 0, "message": msg,
                                                                 "finish_reason": finish}], "usage": usage})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def send(delta: dict | None, fr=None, u=None):
            ev = {"id": cid, "object": "chat.completion.chunk", "model": MODEL,
                  "choices": [] if delta is None else [{"index": 0, "delta": delta, "finish_reason": fr}]}
            if u:
                ev["usage"] = u
            self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode())
            self.wfile.flush()

        send({"role": "assistant", "content": ""})
        if out["tool_calls"]:
            for i, tc in enumerate(out["tool_calls"]):
                args = tc["function"]["arguments"]
                send({"tool_calls": [{"index": i, "id": tc["id"], "type": "function",
                                      "function": {"name": "read", "arguments": ""}}]})
                for j in range(0, len(args), 5):
                    send({"tool_calls": [{"index": i, "function": {"arguments": args[j:j + 5]}}]})
        else:
            for w in re.findall(r"\S+\s*", out["content"] or ""):
                send({"content": w})
                time.sleep(0.005)
        send({}, fr=finish)
        if (body.get("stream_options") or {}).get("include_usage"):
            send(None, u=usage)
        self.wfile.write(b"data: [DONE]\n\n")


def main() -> None:
    global API_KEY
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--api-key", default=API_KEY)
    a = ap.parse_args()
    API_KEY = a.api_key
    print(f"mock server on http://127.0.0.1:{a.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
