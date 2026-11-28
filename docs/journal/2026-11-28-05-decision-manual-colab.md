# Colab 側の実行方法: MCP ではなく手動実行に決定

- 日時: 2026-11-28
- 環境: GPU=（未実行）/ モデル=Qwen3-8B / 量子化=Q4_K_M / サーバ=llama.cpp b12823 / Pi バージョン=1.7.0 / llama.cpp リリース=b12823

## やろうとしたこと

Colab 実機での Phase 1〜5 をエージェント（Claude Code）側から自動化できないか、2026-11-17 公開の公式 Colab MCP エンドポイント（`https://colaboratory.googleapis.com/mcp`）を検討した。

## やったこと

- `tools/list`（認証不要）でツール一覧を実機確認、手順を `docs/COLAB_MCP.md` にまとめ、`headersHelper` 用の `tools/colab_mcp_headers.py` を作成
- 課金を調査:
  - 公式リファレンスに料金の記載なし。`get_subscription`（free / Pro / Pro+）・`list_runtime_specs`（ユーザーの適格性）・`create_runtime` の「usage quota を使い切った」エラーから、Cloud 従量課金ではなく個人の Colab 契約・使用枠にひも付くと推測
  - Google AI Pro には月 200 コンピューティングユニットが付くとの第三者情報あり（公式未確認）
  - quota project は必要だが、課金有効化が必須との記載は見つからず

## 結果

**手動実行（MANUAL.md のノートブック）を採用**。MCP ルートは参考として残す。

理由:
1. 初期設定（colaboratory scope の OAuth、GCP プロジェクトで API 有効化、headersHelper 登録、Claude Code 再起動）が、ノートブックを開いて上から実行するより重い
2. API で作ったランタイムで `drive.mount()` が使える保証がなく、PLAN ゴール 2（Drive から読み込み）と衝突しうる
3. 課金の扱いが公式に明記されていない

## 次にやること

- ユーザーが Colab でノートブックを実行（MANUAL §2〜3、控えるものは §3.1）
- 出力の `COLAB_BASE_URL` / `COLAB_API_KEY` を `pi/.env` に記入
- ローカルで `python3 tests/api/run_all.py` → `bash pi/pi.sh` → `bash tests/agent/run_scenarios.sh`
