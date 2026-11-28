"""API テスト共通: 標準ライブラリのみの OpenAI 互換クライアント。

設定は環境変数 → pi/.env の順で読む:
    COLAB_BASE_URL  例: https://xxxx.trycloudflare.com   (末尾 /v1 は付けない)
    COLAB_API_KEY
    COLAB_MODEL     省略時 qwen3-8b
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Iterator

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_env(path: Path = REPO_ROOT / "pi" / ".env") -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()
BASE_URL = os.environ.get("COLAB_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
if BASE_URL.endswith("/v1"):
    BASE_URL = BASE_URL[:-3]
API_KEY = os.environ.get("COLAB_API_KEY", "")
MODEL = os.environ.get("COLAB_MODEL", "qwen3-8b")
TIMEOUT = float(os.environ.get("COLAB_TIMEOUT", "300"))


def mask(s: str) -> str:
    """ログ保存用: URL のサブドメインとキーを伏せる。"""
    if API_KEY:
        s = s.replace(API_KEY, "sk-***")
    import re

    return re.sub(r"https://[a-z0-9-]+\.trycloudflare\.com", "https://***.trycloudflare.com", s)


class HTTPError(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:300]}")
        self.status = status
        self.body = body


def _request(method: str, path: str, body: dict | None = None, api_key: str | None = API_KEY,
             stream: bool = False):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE_URL + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    # cloudflare が既定の Python UA を弾くことがあるので明示
    req.add_header("User-Agent", "pi-colab-llm-bridge-tests/0.1")
    if api_key:
        req.add_header("Authorization", f"Bearer {api_key}")
    try:
        resp = urllib.request.urlopen(req, timeout=TIMEOUT)
    except urllib.error.HTTPError as e:
        raise HTTPError(e.code, e.read().decode(errors="replace")) from None
    return resp


def get(path: str, api_key: str | None = API_KEY) -> dict:
    with _request("GET", path, api_key=api_key) as r:
        return json.loads(r.read())


def chat(messages: list[dict], api_key: str | None = API_KEY, **kw: Any) -> dict:
    body = {"model": MODEL, "messages": messages, "temperature": 0.2, "max_tokens": 512, **kw}
    with _request("POST", "/v1/chat/completions", body, api_key=api_key) as r:
        return json.loads(r.read())


def chat_stream(messages: list[dict], **kw: Any) -> Iterator[dict]:
    body = {"model": MODEL, "messages": messages, "temperature": 0.2, "max_tokens": 512,
            "stream": True, "stream_options": {"include_usage": True}, **kw}
    with _request("POST", "/v1/chat/completions", body, stream=True) as r:
        for raw in r:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                return
            yield json.loads(payload)


class Timer:
    def __enter__(self):
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, *a):
        self.elapsed = time.perf_counter() - self.t0


# --- ツール定義（Pi の read/bash を模したもの）
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read",
            "description": "Read the contents of a file at the given path.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "File path"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "Execute a bash command and return stdout/stderr.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string", "description": "Command to run"}},
                "required": ["command"],
            },
        },
    },
]


class Results:
    """各テストの PASS/FAIL を集計する簡易ランナー。"""

    def __init__(self, name: str):
        self.name = name
        self.rows: list[tuple[str, bool, str]] = []

    def check(self, label: str, cond: bool, detail: str = "", soft: bool = False) -> bool:
        """soft=True の項目は失敗しても全体の合否に影響しない（WARN 表示）。"""
        self.rows.append((label, bool(cond) or soft, detail))
        tag = "PASS" if cond else ("WARN" if soft else "FAIL")
        print(f"  [{tag}] {label}" + (f" — {detail}" if detail else ""))
        return bool(cond)

    @property
    def ok(self) -> bool:
        return all(r[1] for r in self.rows)

    def exit(self) -> None:
        print(f"== {self.name}: {'OK' if self.ok else 'NG'} ({sum(r[1] for r in self.rows)}/{len(self.rows)})")
        raise SystemExit(0 if self.ok else 1)
