---
id: A10
title: カスタムツール（Pi 拡張 get_weather）
fixture: a10_custom_tool
extensions: [pi/extensions/get_weather.ts]
tools_required: [get_weather]
min_tool_calls: 1
timeout: 600
---
## Prompt
```text
今の東京の天気と気温を、レポートコードも添えて教えてください。
```
## Check
```bash
# ダミーツールの返す固有値（WX-7731 / 13℃ / rainy）を使っていること
grep -q 'WX-7731' "$FINAL" || { grep -q '13' "$FINAL" && grep -Eqi 'rain|雨' "$FINAL"; }
```
