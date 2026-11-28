---
id: A4
title: コマンド実行（bash）
fixture: a4_bash
tools_required: [bash]
min_tool_calls: 1
timeout: 600
---
## Prompt
```text
このディレクトリにある .py ファイルの合計行数を数えて、数値を答えてください。
```
## Check
```bash
n=$(cat *.py | wc -l | tr -d ' ')
echo "expected=$n"
grep -q "$n" "$FINAL"
```
