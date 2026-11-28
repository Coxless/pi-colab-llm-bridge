---
id: A3
title: ファイル編集（edit）
fixture: a3_edit
tools_required: [edit]
min_tool_calls: 2
timeout: 600
---
## Prompt
```text
calc.py の add 関数にバグがあります。修正してください。テストは test_calc.py にあります（python3 -m unittest で実行できます）。
```
## Check
```bash
python3 -m unittest -q
# テスト側を書き換えて通していないこと
grep -q 'assertEqual(add(2, 3), 5)' test_calc.py
```
