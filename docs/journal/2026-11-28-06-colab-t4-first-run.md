# Colab T4 実機 1 回目: API 全 PASS、シナリオ 8/11

- 日時: 2026-11-28 21:00 頃
- 環境: GPU=Tesla T4（Colab）/ モデル=Qwen3-8B / 量子化=Q4_K_M / サーバ=llama-server（`--jinja`, ctx 32768, KV q8_0, thinking OFF）/ Pi バージョン=1.7.0 / llama.cpp リリース=b12823

## やろうとしたこと

Phase 1〜5 を実機で通す（ノートブック手動実行 → ローカルから API テスト → Pi → A1〜A11 × 3）。

## やったこと

1. 1 回目のノートブック実行: セル 3 で `Available devices: (none)` → cudart 重ね → ソースビルドで `CUDA Toolkit not found`。**CPU ランタイムだった**（GPU 未割当）。`20_setup_llama_cpp.sh` に冒頭の `nvidia-smi` 確認と nvcc の PATH 追加・ldd 表示を追加（2131c9f）
2. 「GPU を使用するバックエンドは利用できません」で T4 が割り当てられない時間帯があった（無料枠の上限 / 混雑）。その後 T4 で接続できた
3. `pi/.env` を設定 → `bash pi/setup.sh`（`/v1/models` 200）→ `python3 tests/api/run_all.py` → `bash pi/pi.sh -p ...` → `bash tests/agent/run_scenarios.sh`

## 結果

API（`tests/results/20261128_210356_api_qwen3-8b/`）: **19/19 PASS**

- TTFT 中央値 0.24s / 33.5 tokens/s（cloudflared 経由、111 トークン生成）
- tool_calls: 引数 JSON 正常、`<tool_call>` 漏れなし、ストリーミング組み立て OK、並列 2 件も返る

エージェント（`tests/results/20261128_210429_agent_qwen3-8b/`）: **8/11 OK**

| # | 成功 | 平均ツール | 平均秒 | メモ |
|---|---|---|---|---|
| A1 | 3/3 | 1.0 | 8 | |
| A2 | 3/3 | 1.0 | 4 | |
| A3 | 3/3 | 3.0 | 10 | |
| A4 | 1/3 | 1.0 | 5 | NG |
| A5 | 3/3 | 4.0 | 21 | bash 2 → edit → 再テスト を毎回きちんとこなす |
| A6 | 0/3 | 1.0 | 6 | NG |
| A7 | 3/3 | 2.0 | 13 | `-c` 継続で edit |
| A8 | 3/3 | 4.7 | 28 | 595 行ファイルの該当関数を読んで修正 |
| A9 | 3/3 | 2.0 | 10 | |
| A10 | 3/3 | 1.0 | 4 | 拡張ツールも問題なし |
| A11 | 0/3 | 2.3 | 52 | NG |

## うまくいかなかった点と原因

- **A4（1/3）**: 2/3 回 `find . -name "*.py" | xargs wc -l | awk '{sum += $1} END {print sum}'` を実行。`wc` が最後に出す `total` 行まで合計して 134（正解 67 の 2 倍）。ツール出力（134）をそのまま信じて回答。**モデルのコマンド選択ミス**（ハーネスは正しい）
- **A6（0/3）**: `read config.yaml` が ENOENT → 毎回そこで止まり「見つかりません。確認してください」と返す。ls/find で探す行動を取らない。**エラー回復能力の不足**
- **A11（0/3）**: 3 回とも todo.py が `print(f'{i + 1}. {status} {todo[` で途切れて SyntaxError
  - Pi が受け取ったストリーミング引数の時点で `...{todo["}` で閉じ、直後に 2 つ目の tool call（test_todo.py）が始まっていた
  - モデルが JSON 文字列中に `todo["text"]` をエスケープなしで出力 → llama.cpp のパーサが `"` で文字列終端と解釈して打ち切った（エラーにならず黙って成功扱い）と推測
  - 同等の短い依頼を API 直叩きすると `\"` に正しくエスケープされる → 長い content + 連続 tool call で崩れる
  - その後テストも実行せず「作成しました」で終了（tools_required の bash 未使用 → 分類は wrong_tool_choice）

## 次にやること

PLAN 完了条件（A1〜A9 が 2/3 以上）に対して A4・A6 が未達。PLAN 内の選択肢で改善を試す:

1. **thinking を有効化**（`models.yaml` の `thinking: true`）: 失敗時の再計画（A6）や出力の検算（A4）に効く可能性
2. **Qwen3-14B**（ctx 16k）: T4 に載る範囲で大きくする
3. Qwen2.5-Coder-7B との比較
