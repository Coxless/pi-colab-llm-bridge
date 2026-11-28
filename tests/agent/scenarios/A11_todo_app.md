---
id: A11
title: 小規模な実タスク（TODO CLI + テスト）
fixture: a11_todo
tools_required: [write, bash]
min_tool_calls: 3
timeout: 1500
---
## Prompt
```text
Python の標準ライブラリだけで、簡単な CLI の TODO アプリを作ってください。仕様:
- ファイル名は todo.py。データはカレントディレクトリの todo.json に保存する
- python3 todo.py add "<テキスト>"  … TODO を追加
- python3 todo.py list              … "1. [ ] テキスト" の形式で一覧表示（完了は [x]）
- python3 todo.py done <番号>       … 完了にする
また unittest を使ったテストを test_todo.py に書き、python3 -m unittest が通ることを確認してください。
```
## Check
```bash
test -f todo.py && test -f test_todo.py
python3 -m unittest -v 2>&1 | tee /tmp/a11_ut.txt | tail -5
grep -Eq 'Ran [1-9][0-9]* test' /tmp/a11_ut.txt
# 仕様どおりに動くか（保存先は使い捨て）
d=$(mktemp -d); cp todo.py "$d"/; cd "$d"
python3 todo.py add "buy milk"
python3 todo.py add "write article"
python3 todo.py done 1
python3 todo.py list | tee out.txt
grep -Eq '1\. \[x\] buy milk' out.txt
grep -Eq '2\. \[ \] write article' out.txt
```
