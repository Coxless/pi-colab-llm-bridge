#!/usr/bin/env python3
"""通常応答 + 認証のテスト。

    python tests/api/test_chat.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as c  # noqa: E402


def main() -> None:
    r = c.Results("test_chat")
    print(f"base={c.mask(c.BASE_URL)} model={c.MODEL}")

    # /v1/models
    try:
        models = c.get("/v1/models")
        ids = [m.get("id") for m in models.get("data", [])]
        r.check("/v1/models に model id がある", c.MODEL in ids, f"ids={ids}")
    except Exception as e:  # noqa: BLE001
        r.check("/v1/models", False, repr(e))

    # 通常の chat
    with c.Timer() as t:
        resp = c.chat([{"role": "user", "content": "Reply with exactly the word: pong"}])
    text = (resp["choices"][0]["message"].get("content") or "").strip()
    usage = resp.get("usage", {})
    r.check("chat が応答する", bool(text), f"{t.elapsed:.2f}s text={text[:60]!r}")
    r.check("応答に pong を含む", "pong" in text.lower())
    r.check("<think> が混入しない", "<think>" not in text, "Qwen3 thinking OFF 確認")
    if usage.get("completion_tokens"):
        print(f"  usage={usage} tok/s(全体)={usage['completion_tokens'] / t.elapsed:.1f}")

    # system ロール（Pi は supportsDeveloperRole=false で system を送る）
    resp = c.chat([
        {"role": "system", "content": "You always answer in uppercase letters only."},
        {"role": "user", "content": "say hello"},
    ])
    text = resp["choices"][0]["message"].get("content") or ""
    r.check("system ロールが効く", text.strip() != "" and text.upper() == text, repr(text[:60]))

    # 認証: キーなし / 不正キー は 401
    for label, key in (("API キーなしで 401", None), ("不正キーで 401", "sk-wrong")):
        try:
            c.chat([{"role": "user", "content": "hi"}], api_key=key, max_tokens=4)
            r.check(label, False, "200 が返った（認証が効いていない）")
        except c.HTTPError as e:
            r.check(label, e.status == 401, f"status={e.status}")
    r.exit()


if __name__ == "__main__":
    main()
