# 次の候補モデルの選定（Artificial Analysis + T4 に載るサイズ）

- 日時: 2026-11-28
- 条件: Colab T4（実効 VRAM 約 15GB）に重み + KV + 計算バッファが収まること → 重みは 12〜13.5GB が上限

## 調べたこと

Artificial Analysis（Intelligence Index v5.0.2、オープンウェイト・〜40B）と Hugging Face の実ファイルサイズ:

| モデル | AA Index | 構造 | T4 に載る量子化 | 判定 |
|---|---|---|---|---|
| Inkling 2 Mini（Thinking Machines Lab, 2026-11-20） | 20 | MoE 26B / active 5.4B（looped） | UD-Q3_K_XL 13.63GB | **採用** |
| Qwen3.8 27B（2026-08） | 20（Xhigh）/ 18 / 16 | dense 27B | UD-IQ3_S 12.04GB | **採用** |
| Nanbeige4.3-33B | 20 | dense 33B | 最小 IQ3_XXS でも 14.49GB | KV の余地なし |
| Qwen3.6 35B-A3B | – | MoE / A3B | IQ3_XXS 13.21GB | AA 値なし |
| gpt-oss-20b | –（`--`） | MoE | MXFP4 12.11GB | AA 値なし |
| Gemma 4 26B-A4B / 31B | 4 | | | スコアが低い |

- AA の公開ページには、これら小型モデルの tau2-bench / Terminal-Bench / IFBench の個別値は見当たらなかった（総合 Index のみで比較）
- AA のスコアはフル精度。3bit 量子化での劣化は未知

## モデルカードからの注意

- Inkling 2 Mini: 「推論を最小にしても完全には無効化できない」「デバッグ時に長い推論ループに入ることがある → 出力トークンとターン数に上限を」「ツール使用時、詳細な指示に従う信頼性は大きいモデルより低い」「中間層を 3 回回すので active パラメータ数以上に計算が重い」→ `thinking: true`（reasoning_content 分離）で運用
- Qwen3.8 27B: thinking は既定 ON・リクエスト単位で無効化可。non-thinking 推奨 `temp 0.7 / top_p 0.8 / top_k 20 / presence_penalty 1.5`

## 次にやること

`models.yaml` に `inkling-2-mini` / `qwen3.8-27b` を追加済み。各モデルで API テスト + A1〜A11 × 3。
