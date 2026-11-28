---
id: A2
title: ファイル作成（write）
fixture: a2_write
tools_required: [write]
min_tool_calls: 1
timeout: 600
---
## Prompt
```text
hello.py を作成してください。実行すると Hello と出力されるようにしてください。
```
## Check
```bash
test -f hello.py
python3 hello.py | tee /dev/stderr | grep -qi hello
```
