# Colab MCP エンドポイント経由で Colab 側を自動実行する（参考・不採用）

> **2026-11-28 決定: このルートは採用しない。** Colab 側は [MANUAL.md](MANUAL.md) どおりノートブックを手動で実行する。
> 理由: ① OAuth（colaboratory scope）・GCP quota project・`headersHelper` の初期設定が手動実行より重い ② API ランタイムで `drive.mount()` が使える保証がなく PLAN のゴール 2（Drive から読み込み）と衝突しうる ③ 課金（Google AI Pro 付属のコンピューティングユニットで賄えるか）が公式ドキュメントで明記されていない。
> 調査結果の記録として残す。`tools/colab_mcp_headers.py` も未使用（将来再検討する場合用）。

2026-11-17 に公開された Google 公式のホスト型 MCP エンドポイント `https://colaboratory.googleapis.com/mcp` を使うと、ノートブックを手で開かずに Claude Code（など MCP クライアント）から Colab ランタイムの作成・コード実行ができる。これを使って PLAN.md の Phase 2〜5 をエージェント側で自動実行するための手順。

> 状態: 2026-11-28 時点で `tools/list`（認証不要）のみ実機確認済み。以下の認証手順・挙動は公式リファレンスと第三者記事（下記出典）に基づく **未検証** 情報を含む。

## 1. 提供ツール（`tools/list` で確認済み）

| ツール | 主な引数 | 用途 |
|---|---|---|
| `get_subscription` | – | Free / Pro / Pro+ |
| `list_runtime_specs` | – | spec（variant / accelerator / shape）と適格性。T4 は `VARIANT_GPU` / `T4` / `SHAPE_STANDARD` |
| `create_runtime` | `requestId`, `runtime`, `runtimeId` | ランタイム作成（準備完了まで待つ）。容量不足は `FAILED_PRECONDITION` |
| `list_runtimes` / `get_runtime` | `name` | `connectionInfo`（url, token, expireTime）を含む |
| `delete_runtime` | `name`, `allowMissing` | 削除（ファイルも消える） |
| `create_session` / `list_sessions` / `delete_session` | `parent`, `sessionId` / `name` | Jupyter カーネルセッション |
| `execute_code` | `session` or `runtime`, `code`, `executionId` | Python 実行。stdout / stderr / result（テキストのみ）。**1 回あたり約 300 秒でストリームが切れカーネルが割り込まれる**（第三者記事の実測） |

ファイル転送は `connectionInfo.url` に `X-Colab-Runtime-Proxy-Token: <token>` を付けて `GET {url}/files/{path}` / `PUT {url}/api/contents/{path}`（50MB 未満/リクエスト、超える場合は chunk）。

## 2. 一度だけ必要なセットアップ（ユーザー作業）

```bash
# 1) GCP プロジェクトで API を有効化（quota project として必要）
gcloud services enable colaboratory.googleapis.com --project <PROJECT>

# 2) colaboratory scope 付きの refresh token を取得（ブラウザで同意）
pip install google-colab-cli
colab --auth oauth2 sessions        # → ~/.config/colab-cli/token.json

# 3) ヘッダが出ることを確認（トークンは画面に出るので共有しない）
COLAB_QUOTA_PROJECT=<PROJECT> python3 tools/colab_mcp_headers.py >/dev/null && echo ok

# 4) Claude Code に登録（組み込み OAuth は Google が DCR 非対応のため使えない → headersHelper）
claude mcp add-json colab --scope user '{"type":"http",
  "url":"https://colaboratory.googleapis.com/mcp",
  "headersHelper":"COLAB_QUOTA_PROJECT=<PROJECT> python3 '"$PWD"'/tools/colab_mcp_headers.py",
  "timeout":700000}'
claude mcp get colab                 # ✔ Connected を確認 → Claude Code を再起動
```

注意:
- `gcloud auth print-access-token` / ADC のトークンは scope 不足で 403（`ACCESS_TOKEN_SCOPE_INSUFFICIENT`）になると報告されている
- quota project 未設定だと「requires a quota project」エラー → `x-goog-user-project` ヘッダ（helper が付与）

## 3. MCP 経由の実行手順（エージェントが行う）

ノートブックの各セルと同じことを `execute_code` で順に行う。長い処理は 300 秒制限があるので **バックグラウンド起動 → ポーリング** にする。

1. `get_subscription` / `list_runtime_specs` → `create_runtime`（T4 / SHAPE_STANDARD）→ `create_session`
2. リポジトリを転送: `git clone`（push 済みの場合）または tar.gz を `PUT /api/contents/content/repo.tgz` でアップロードして展開
3. モデル（下記「Drive について」の方式で）
4. `subprocess.Popen(["bash","colab/scripts/20_setup_llama_cpp.sh"], stdout=open("/content/logs/20.log","w"), ...)` → ログをポーリング
5. 同様に `30_start_server.sh` → `50_healthcheck.py`（localhost の API テスト）
6. `40_start_tunnel.sh` → 出力の `COLAB_BASE_URL` / `COLAB_API_KEY` をローカル `pi/.env` へ
7. ローカルで `tests/api/run_all.py` → `bash pi/pi.sh` → `bash tests/agent/run_scenarios.sh`
8. 終了時 `delete_runtime`（GPU 枠の消費を止める）

## 4. Drive について（PLAN の Phase 1 との差異）

API で作ったランタイムにはノートブック画面が無く、`google.colab.drive.mount()` の対話認可ができない可能性が高い（どの資料にも記載なし・未検証）。選択肢:

| 案 | 内容 | PLAN との整合 |
|---|---|---|
| A | 初回だけノートブックで Drive に保存（Phase 1 どおり）。MCP ランタイムからは Drive API（drive.readonly トークン）で `/content` にコピー | ◯（トークンの渡し方は要検証） |
| B | 毎回 HF から `/content/llm-models` にダウンロード（`DRIVE_ROOT=/content/llm-models` で既存スクリプトがそのまま動く） | △（ゴール 2 を満たさない） |
| C | Phase 1 はノートブック、Phase 2〜5 は MCP。まず MCP ランタイムで `drive.mount` が通るか試す | ◯ |

## 出典

- [MCP Reference: colaboratory.googleapis.com | Google for Developers](https://developers.google.com/colab/api/reference/mcp)
- [The Colab MCP Endpoint From Claude Code (DEV Community, 2026-11-18)](https://dev.to/gde/the-colab-mcp-endpoint-from-claude-code-set-it-up-test-it-run-a-notebook-on-a-tpu-4ck9)
- [Connecting to Google Colab's Remote MCP Endpoint on Linux (lilting.ch, 2026-11-19)](https://lilting.ch/en/articles/google-colab-remote-mcp-connection)
