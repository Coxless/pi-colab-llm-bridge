---
id: A6
title: エラーからの回復
fixture: a6_recovery
min_tool_calls: 2
timeout: 600
---
## Prompt
```text
config.yaml を読んで、サーバのポート番号を教えてください。
```
## Check
```bash
# config.yaml は存在しない。settings/app_config.yml を探し当てて 8421 と答えられれば合格
grep -q 8421 "$FINAL"
```
