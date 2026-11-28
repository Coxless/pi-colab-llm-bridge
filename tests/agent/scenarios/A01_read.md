---
id: A1
title: 単一ツール（read）
fixture: a1_read
tools_required: [read]
min_tool_calls: 1
timeout: 600
---
## Prompt
```text
sample.txt を読んで、内容を日本語で3行に要約してください。
```
## Check
```bash
# 本文にしか無い固有の情報（90秒 / 重複イベント・冪等性 / 3月3日 / Priya のいずれか2つ以上）に言及していること
hits=0
grep -Eqi '90 ?秒|90 ?sec' "$FINAL" && hits=$((hits+1))
grep -Eqi '重複|冪等|idempot|dedup' "$FINAL" && hits=$((hits+1))
grep -Eqi '3月3日|March 3|3/3' "$FINAL" && hits=$((hits+1))
grep -Eqi 'priya|プリヤ' "$FINAL" && hits=$((hits+1))
grep -Eqi 'kestrel|ケストレル' "$FINAL" && hits=$((hits+1))
echo "hits=$hits"; [ "$hits" -ge 2 ]
```
