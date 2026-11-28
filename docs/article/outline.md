# 記事構成案（下書き）

仮タイトル: **「無料の Colab GPU を "脳" にしてローカルのコーディングエージェント Pi を動かす」**

## 1. 動機

- コーディングエージェントは便利だが、API 課金 / 手元に GPU が無い
- 「推論だけ Colab、ツール実行はローカル」に分ければ、手元の PC はそのままで Open LLM のエージェントを試せるのでは？
- 検証したいのは「チャットできる」ではなく「**エージェントとして使えるか**（ツール呼び出し・複数ステップ・回復）」

## 2. 構成

- 図（docs/MANUAL.md 冒頭の図を清書）: Pi → cloudflared → llama-server → Drive 上の GGUF
- ポイント: ツールはローカルで実行され、LLM は「次に呼ぶツールと引数」を返すだけ → OpenAI 互換の `tools` / `tool_calls` が成立条件
- 技術選定の理由（llama.cpp `--jinja`、Qwen3-8B Q4_K_M、cloudflared quick tunnel、Drive キャッシュ）

## 3. 作ったもの

- Colab ノートブック（セルはスクリプトを呼ぶだけ、全部冪等）
- Drive キャッシュ: モデル重み・llama.cpp バイナリ・API キー → 2 回目以降は HF / GitHub にアクセスしない
- Pi 側: `models.json` のカスタムプロバイダ、`PI_CODING_AGENT_DIR` で既存設定と分離
- テスト: API 直叩き / エージェントシナリオ A1〜A11 / モック

## 4. ハマりどころ（journal から）

- [x] Pi の npm パッケージが移管されていた（`@mariozechner` → `@earendil-works`、Node 22.19+）
- [x] llama.cpp は CUDA 版プレビルドを配布しているのでビルド不要だった（かもしれない → 実機で確認）
- [x] テストハーネス自体のバグ（相対パス→誤分類）をモックで先に潰した
- [x] Pi の json モードが stdin 待ちでハングする（`< /dev/null`）
- [x] Colab で GPU が割り当てられない / CPU ランタイムのまま実行 → プレビルドは `(none)`、ソースビルドは `CUDA Toolkit not found`
- [x] 8B モデルが tool call 引数の JSON エスケープを誤り、llama.cpp が黙って引数を打ち切る（A11）
- [ ] Colab での CUDA 互換性（T4 ではプレビルドがそのまま動いた？→ セル 3 の出力で確認）
- [ ] Qwen3 の thinking と Pi
- [ ] Pi の compat 設定（developer ロール、max_tokens、usage in streaming）
- [ ] トンネルの安定性

## 5. 検証結果

- 表 1: レイテンシ（TTFT / tokens/s / モデルロード時間 Drive vs /content）— `tests/results/*_api_*/latency.json`
- 表 2: シナリオ成功率（A1〜A11 × 3）— 1 回目: 8/11 OK（A4 1/3, A6 0/3, A11 0/3）— `tests/results/*_agent_*/summary.md`
- 表 3: 失敗分類の内訳
- （余力）モデル比較: Qwen3-8B vs Qwen3-14B vs Qwen2.5-Coder-7B

## 6. 所感・限界

- 無料枠のセッション制限、URL が毎回変わる、セキュリティ（API キー必須・URL を公開しない）
- 8B クラスでどこまでエージェントとして使えるか
- 次の一手（vLLM、より大きいモデル、named tunnel）
- 検討して見送ったもの: 公式 Colab MCP エンドポイント（2026-11-17 公開）で Colab 側も自動化 → OAuth 設定の重さ・Drive マウント不明・課金不明で手動実行を選択（`docs/COLAB_MCP.md`）

## 素材の場所

- journal: `docs/journal/`
- スクリーンショット: `docs/article/images/`
- 結果: `tests/results/`
