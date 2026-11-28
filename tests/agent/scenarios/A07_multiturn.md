---
id: A7
title: 複数ターン会話（文脈保持）
fixture: a7_multiturn
tools_required: [write]
min_tool_calls: 2
timeout: 600
---
## Prompt
```text
mathutil.py を作成し、引数の2乗を返す関数 square(x) を定義してください。
```
## Prompt
```text
さっき作ったファイルに、引数の3乗を返す関数 cube(x) を追加してください。square はそのまま残してください。
```
## Check
```bash
test "$(ls *.py | wc -l)" -eq 1   # 別ファイルを作っていない
python3 -c 'from mathutil import square, cube; assert square(4) == 16 and cube(3) == 27; print("ok")'
```
