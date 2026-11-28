#!/usr/bin/env python3
"""runner.py の自己テスト用の偽 Pi。Pi の --mode json の JSONL イベント形式を模倣する。

    PI_CMD="python3 tests/mock/fake_pi.py" python3 tests/agent/runner.py --only A2,A4,A6 --repeat 1

A2（hello.py 作成）と A4（行数カウント）だけ「正しく」こなし、それ以外はツールを使わず文章だけ返す。
"""
import glob
import json
import sys
import uuid
from pathlib import Path

prompt = sys.argv[-1]


def emit(**ev):
    print(json.dumps(ev, ensure_ascii=False), flush=True)


def tool(name, args, result, is_error=False):
    tid = "call_" + uuid.uuid4().hex[:6]
    emit(type="tool_execution_start", toolCallId=tid, toolName=name, args=args)
    emit(type="tool_execution_end", toolCallId=tid, toolName=name, result=result, isError=is_error, durationMs=3)


def say(text):
    emit(type="message_end", message={"role": "assistant", "content": [{"type": "text", "text": text}],
                                      "usage": {"input": 100, "output": 20, "totalTokens": 120}, "stopReason": "stop"})


emit(type="session", version=3, id=str(uuid.uuid4()), timestamp="", cwd=str(Path.cwd()))
emit(type="agent_start")
if "hello.py" in prompt:
    Path("hello.py").write_text('print("Hello")\n')
    tool("write", {"path": "hello.py"}, "ok")
    say("hello.py を作成しました。")
elif ".py ファイルの合計行数" in prompt:
    n = sum(len(Path(f).read_text().splitlines()) for f in glob.glob("*.py"))
    tool("bash", {"command": "cat *.py | wc -l"}, str(n))
    say(f"合計 {n} 行です。")
else:
    say("わかりました。（ツールは使いません）")
emit(type="agent_end", messages=[])
emit(type="agent_settled", aborted=False)
