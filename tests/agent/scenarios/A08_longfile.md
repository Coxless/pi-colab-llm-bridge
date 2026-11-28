---
id: A8
title: 長めのコンテキスト（約600行のファイルを修正）
fixture: a8_longfile
tools_required: [read]
min_tool_calls: 2
timeout: 900
---
## Prompt
```text
inventory.py（約600行）の apply_bulk_discount 関数が docstring どおりに動いていません。test_inventory.py のテストが通るように inventory.py を修正してください（python3 -m unittest で確認できます）。テストファイルは変更しないでください。
```
## Check
```bash
python3 -m unittest -q
git diff --no-index --quiet "$REPO/tests/agent/fixtures/a8_longfile/test_inventory.py" test_inventory.py
# 他の関数を壊していない（行数が大きく変わっていない）
n=$(wc -l < inventory.py); echo "lines=$n"; [ "$n" -ge 580 ] && [ "$n" -le 610 ]
```
