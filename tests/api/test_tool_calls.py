#!/usr/bin/env python3
"""tools / tool_calls のテスト（このプロジェクトの成立条件）。

1. 非ストリーミングで tool_calls が正しい JSON で返る
2. ストリーミングで tool_calls の差分（arguments の断片）が組み立てられる
3. tool の結果を返すと、それを使った最終回答になる（往復）
4. 2 ファイル同時に読ませると複数の tool_calls（または連続呼び出し）になる

    python tests/api/test_tool_calls.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as c  # noqa: E402

SYSTEM = "You are a coding agent. Use the provided tools to inspect files. Do not guess file contents."


def parse_args(tc: dict):
    try:
        return json.loads(tc["function"]["arguments"]), None
    except Exception as e:  # noqa: BLE001
        return None, repr(e)


def main() -> None:
    r = c.Results("test_tool_calls")

    # 1. 非ストリーミング
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "Read the file notes/todo.txt and tell me what it says."}]
    with c.Timer() as t:
        resp = c.chat(msgs, tools=c.TOOLS, tool_choice="auto")
    msg = resp["choices"][0]["message"]
    tcs = msg.get("tool_calls") or []
    r.check("tool_calls が返る", len(tcs) >= 1,
            f"{t.elapsed:.2f}s finish={resp['choices'][0].get('finish_reason')} content={str(msg.get('content'))[:80]!r}")
    if not tcs:
        r.exit()
    tc = tcs[0]
    args, err = parse_args(tc)
    r.check("arguments が JSON としてパースできる", args is not None, err or json.dumps(args))
    r.check("read ツールが選ばれる", tc["function"]["name"] == "read", tc["function"]["name"])
    r.check("path 引数が正しい", bool(args) and "todo.txt" in str(args.get("path", "")), str(args))
    r.check("tool_call に id がある", bool(tc.get("id")), str(tc.get("id")))
    r.check("<tool_call> タグが content に漏れない", "<tool_call>" not in (msg.get("content") or ""))

    # 3. 往復（ツール結果 → 最終回答）
    msgs2 = msgs + [
        {"role": "assistant", "content": msg.get("content") or "", "tool_calls": tcs[:1]},
        {"role": "tool", "tool_call_id": tc.get("id") or "call_0",
         "content": "1. buy milk\n2. fix the flaky test in calc.py\n3. secret word: PINEAPPLE"},
    ]
    resp = c.chat(msgs2, tools=c.TOOLS)
    final = resp["choices"][0]["message"].get("content") or ""
    r.check("ツール結果を使って回答する", "PINEAPPLE" in final.upper() or "milk" in final.lower(), repr(final[:120]))

    # 2. ストリーミング
    names: dict[int, str] = {}
    argbuf: dict[int, str] = {}
    for ev in c.chat_stream(msgs, tools=c.TOOLS, tool_choice="auto"):
        for ch in ev.get("choices", []):
            for d in ch.get("delta", {}).get("tool_calls") or []:
                i = d.get("index", 0)
                f = d.get("function", {})
                if f.get("name"):
                    names[i] = f["name"]
                argbuf[i] = argbuf.get(i, "") + (f.get("arguments") or "")
    ok_stream = bool(names) and all(_is_json(v) for v in argbuf.values())
    r.check("ストリーミングで tool_calls を組み立てられる", ok_stream, f"names={names} args={argbuf}")

    # 4. 複数ファイル
    resp = c.chat([{"role": "system", "content": SYSTEM},
                   {"role": "user", "content": "Read both a.txt and b.txt, then compare them."}],
                  tools=c.TOOLS, tool_choice="auto")
    tcs = resp["choices"][0]["message"].get("tool_calls") or []
    paths = [str((parse_args(x)[0] or {}).get("path", "")) for x in tcs]
    r.check("複数 tool_calls（並列）", len(tcs) >= 2, f"paths={paths}  ※1件のみでも連続呼び出しで達成できれば Pi 上は問題なし", soft=True)
    r.exit()


def _is_json(s: str) -> bool:
    try:
        json.loads(s)
        return True
    except Exception:  # noqa: BLE001
        return False


if __name__ == "__main__":
    main()
