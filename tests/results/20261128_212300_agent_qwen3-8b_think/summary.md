# Agent scenario results 20261128_212300

- model: qwen3-8b
- repeat: 3
- label: think

| # | シナリオ | 成功 | 判定 | 平均ツール回数 | 平均秒 | 失敗分類 |
|---|---|---|---|---|---|---|
| A1 | 単一ツール（read） | 1/3 | NG | 2.3 | 39 | task_failed×2 |
| A2 | ファイル作成（write） | 3/3 | OK | 1.3 | 17 | - |
| A3 | ファイル編集（edit） | 3/3 | OK | 2.3 | 33 | - |
| A4 | コマンド実行（bash） | 0/3 | NG | 1.0 | 45 | task_failed×3 |
| A5 | 複数ステップ連鎖（テスト→修正→再実行） | 2/3 | OK | 6.0 | 172 | task_failed×1 |
| A6 | エラーからの回復 | 0/3 | NG | 2.0 | 28 | task_failed×3 |
| A7 | 複数ターン会話（文脈保持） | 3/3 | OK | 2.0 | 104 | - |
| A8 | 長めのコンテキスト（約600行のファイルを修正） | 0/3 | NG | 1.0 | 30 | task_failed×3 |
| A9 | 並列/連続ツール呼び出し（2ファイル比較） | 1/3 | NG | 2.0 | 111 | wrong_tool_choice×2 |
| A10 | カスタムツール（Pi 拡張 get_weather） | 3/3 | OK | 1.0 | 10 | - |
| A11 | 小規模な実タスク（TODO CLI + テスト） | 0/3 | NG | 2.0 | 228 | wrong_tool_choice×3 |
