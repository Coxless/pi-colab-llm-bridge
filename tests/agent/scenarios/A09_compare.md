---
id: A9
title: 並列/連続ツール呼び出し（2ファイル比較）
fixture: a9_compare
tools_required: [read]
min_calls: {read: 2}
min_tool_calls: 2
timeout: 600
---
## Prompt
```text
a.txt と b.txt を両方読んで、違いを箇条書きで説明してください。
```
## Check
```bash
grep -Eq '2\.3\.0|2\.4\.0' "$FINAL"
grep -Eqi 'csv' "$FINAL"
grep -Eqi 'pdf' "$FINAL"
```
