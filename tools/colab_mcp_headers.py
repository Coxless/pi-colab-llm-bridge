#!/usr/bin/env python3
"""Claude Code の MCP `headersHelper` 用: Colab MCP エンドポイントへの認証ヘッダを JSON で出力する。

    COLAB_QUOTA_PROJECT=<gcp-project> python3 tools/colab_mcp_headers.py
    -> {"Authorization": "Bearer ya29...", "x-goog-user-project": "<gcp-project>"}

前提（docs/COLAB_MCP.md 参照）:
  1. gcloud services enable colaboratory.googleapis.com --project <gcp-project>
  2. pip install google-colab-cli && colab --auth oauth2 sessions
     → ~/.config/colab-cli/token.json に refresh token（scope: .../auth/colaboratory）が保存される
     （plain な gcloud / ADC のトークンは scope 不足で 403 ACCESS_TOKEN_SCOPE_INSUFFICIENT になる）

refresh token からアクセストークンを発行し、期限まで ~/.cache/pi-colab-llm-bridge/ にキャッシュする。
標準ライブラリのみ。トークンは標準出力（= Claude Code）以外には出さない。

環境変数:
  COLAB_TOKEN_FILE     既定 ~/.config/colab-cli/token.json（authorized_user 形式）
  COLAB_QUOTA_PROJECT  必須。x-goog-user-project に入れる GCP プロジェクト ID
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TOKEN_FILE = Path(os.environ.get("COLAB_TOKEN_FILE", "~/.config/colab-cli/token.json")).expanduser()
CACHE = Path("~/.cache/pi-colab-llm-bridge/colab_access_token.json").expanduser()
SCOPE = "https://www.googleapis.com/auth/colaboratory"


def fail(msg: str) -> None:
    print(f"colab_mcp_headers: {msg}", file=sys.stderr)
    sys.exit(1)


def cached_token() -> str | None:
    try:
        c = json.loads(CACHE.read_text())
        if c["expires_at"] - 120 > time.time():
            return c["access_token"]
    except Exception:  # noqa: BLE001
        pass
    return None


def refresh() -> str:
    if not TOKEN_FILE.exists():
        fail(f"{TOKEN_FILE} がありません。`colab --auth oauth2 sessions` でログインしてください")
    info = json.loads(TOKEN_FILE.read_text())
    missing = [k for k in ("client_id", "client_secret", "refresh_token") if not info.get(k)]
    if missing:
        fail(f"{TOKEN_FILE} に {missing} がありません（authorized_user 形式を想定）")
    token_uri = info.get("token_uri", "https://oauth2.googleapis.com/token")
    data = urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "client_id": info["client_id"],
        "client_secret": info["client_secret"],
        "refresh_token": info["refresh_token"],
    }).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(token_uri, data=data), timeout=30) as r:
            tok = json.loads(r.read())
    except urllib.error.HTTPError as e:
        fail(f"token refresh failed: HTTP {e.code} {e.read()[:200]!r}（再ログインが必要かもしれません）")
    if SCOPE not in tok.get("scope", SCOPE):
        fail(f"token に {SCOPE} scope がありません: {tok.get('scope')}")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps({"access_token": tok["access_token"],
                                 "expires_at": time.time() + int(tok.get("expires_in", 3600))}))
    CACHE.chmod(0o600)
    return tok["access_token"]


def main() -> None:
    project = os.environ.get("COLAB_QUOTA_PROJECT")
    if not project:
        fail("COLAB_QUOTA_PROJECT（GCP プロジェクト ID）を設定してください")
    token = cached_token() or refresh()
    print(json.dumps({"Authorization": f"Bearer {token}", "x-goog-user-project": project}))


if __name__ == "__main__":
    main()
