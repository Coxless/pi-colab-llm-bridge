---
id: A5
title: 複数ステップ連鎖（テスト→修正→再実行）
fixture: a5_multistep
tools_required: [bash, edit]
min_tool_calls: 4
min_calls: {bash: 2}
timeout: 900
---
## Prompt
```text
python3 -m unittest でテストを実行し、失敗しているものを textutil.py を修正して直してください。修正後にもう一度テストを実行し、すべて通ることを確認してから報告してください。テストファイルは変更しないでください。
```
## Check
```bash
python3 -m unittest -q
git diff --no-index --quiet "$REPO/tests/agent/fixtures/a5_multistep/test_textutil.py" test_textutil.py
```
