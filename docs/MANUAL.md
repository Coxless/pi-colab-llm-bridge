# 動作確認の説明書（MANUAL）

ローカル PC の **Pi コーディングエージェント**から、**Google Colab の GPU 上の Open LLM**（既定: Qwen3-8B Q4_K_M / llama.cpp）を使い、ツール実行を含むエージェント動作を確認するための手順書です。

```
ローカル: Pi ──HTTPS──► cloudflared ──► llama-server(:8000) ──► Drive 上の GGUF
          ツール(read/write/edit/bash)はローカルで実行。Colab は「次に呼ぶツールと引数」を返すだけ
```

---

## 1. 前提条件

| 項目 | 内容 |
|---|---|
| Google アカウント | Colab（無料枠 T4 で可）と Google Drive |
| Drive の空き容量 | 約 6GB（Qwen3-8B）。14B も試すなら +9GB |
| ローカル | Linux / macOS、**Node.js 22.19 以上**、Python 3.10 以上、curl |
| Pi | `@earendil-works/pi-coding-agent`（旧 `@mariozechner/pi-coding-agent` は deprecated） |
| Hugging Face トークン | 不要（Qwen 系はゲートなし）。ゲート付きモデルを使う場合のみ |

---

## 2. 初回セットアップ

### 2.1 リポジトリを Colab から読めるようにする

どちらか一方:

- **GitHub に push** して、ノートブックの `REPO_URL` に URL を設定（private の場合はトークン付き URL が必要）
- **Drive にコピー**: このリポジトリを `マイドライブ/pi-colab-llm-bridge/` にアップロード（`REPO_URL = ""` のままにする）

### 2.2 Colab でノートブックを開く

1. `colab/pi_colab_llm_server.ipynb` を Colab で開く（Drive 上のファイルをダブルクリック → Colaboratory で開く、または GitHub から開く）
2. **ランタイム → ランタイムのタイプを変更 → T4 GPU**
3. 「0. 設定」セルで `MODEL_KEY`（既定 `qwen3-8b`）を確認して実行。`nvidia-smi` に `Tesla T4` が出れば OK

### 2.3 Drive マウント → モデルを Drive に保存（初回のみ）

- 「1. Drive マウント & リポジトリ取得」を実行 → Google の認可ダイアログで許可
- 「2. （初回のみ）モデルを HF → Drive に保存」を実行
  - `/content` にダウンロードしてから Drive へコピー（直接書き込むより安定）
  - 保存先: `マイドライブ/llm-models/qwen3-8b/Qwen3-8B-Q4_K_M.gguf`
  - 2 回目以降は `[skip] already on Drive` と表示され、HF にはアクセスしない
  - 整合性も確認したい場合: `!python colab/scripts/10_download_model_to_drive.py qwen3-8b --verify`

### 2.4 llama.cpp のセットアップ（初回はキャッシュ作成）

「3. llama.cpp のセットアップ」を実行。

1. 公式リリースの CUDA 12.8 ビルド（`llama-<release>-bin-ubuntu-cuda-12.8-x64.tar.gz`）を取得し `マイドライブ/llm-models/_bin/` にキャッシュ
2. GPU を認識しない場合 → 公式の `cudart-*` ランタイムを重ねて再試行
3. それでも駄目なら CUDA でソースビルド（10〜20 分）し、結果を Drive にキャッシュ

最後に `CUDA device OK` が出れば成功。リリース番号は `colab/config/models.yaml` の `llama_cpp.release` で固定しています。

---

## 3. 毎回の起動手順

ランタイム接続後、上から順に実行するだけです（全スクリプト冪等）。

| セル | 内容 | 目安 |
|---|---|---|
| 0, 1 | 設定・Drive マウント | 〜30 秒 |
| 2 | （スキップされる） | 数秒 |
| 3 | Drive から llama.cpp を復元 | 〜30 秒 |
| 4 | `30_start_server.sh` でサーバ起動。`ready in XXs` がモデルロード時間 | 〜1–3 分 |
| 5 | `50_healthcheck.py`: Colab 内で chat / streaming / **tool_calls** を自己テスト | 〜1 分 |
| 6 | `40_start_tunnel.sh`: cloudflared quick tunnel を起動して URL を表示 | 〜20 秒 |

セル 6 の最後に次のように表示されます。**この 2 行を控えます。**

```
COLAB_BASE_URL=https://xxxx-xxxx.trycloudflare.com
COLAB_API_KEY=sk-colab-....
```

- API キーは初回に生成して `マイドライブ/llm-models/_secrets/api_key` に保存。以降は同じキー
- **URL は起動のたびに変わります**（ローカルの `.env` の `COLAB_BASE_URL` だけ書き換えればよい）
- Drive → `/content` にコピーしてからロードする方式と比較したい場合は、セル 0 の `COPY_TO_LOCAL = "1"` にしてセル 4 を再実行し、`ready in` の秒数を比べる

### 3.1 控えておくもの（journal・記事用）

Colab 側は手動実行なので、次の出力を `docs/journal/` に貼れるよう控えておく（URL・キーは貼らない）。

| セル | 控えるもの |
|---|---|
| 0 | `nvidia-smi` の GPU 名・ドライバ / CUDA バージョン |
| 2 | 初回のダウンロード・Drive コピーにかかった時間、2 回目の `[skip]` 表示 |
| 3 | `CUDA device OK` か、cudart 重ね / ソースビルドにフォールバックしたか |
| 4 | `ready in XXs (model load from drive|local)` の秒数、起動ログのエラー（あれば `/content/logs/server_latest.log` 抜粋） |
| 5 | `50_healthcheck.py` の PASS / WARN / FAIL 一覧 |
| 6 | トンネル確立までの時間、`/health` 待ちのリトライ回数 |

セッションが切れた・GPU が割り当てられなかった等も、起きた時刻と症状を記録する。

---

## 4. ローカル側の設定

```bash
# 1) Node.js 22 と Pi（未インストールの場合）
bash pi/setup.sh --install-node --install-pi   # Node 22 を ~/.local/opt に（公式 tarball・sha256 検証）+ Pi 1.7.0

# 2) .env を作って Colab の値を貼り付け
cp pi/.env.example pi/.env
$EDITOR pi/.env                     # COLAB_BASE_URL / COLAB_API_KEY

# 3) 設定生成 + 疎通確認（GET /v1/models -> HTTP 200 が出れば OK）
bash pi/setup.sh

# 4) 起動
bash pi/pi.sh
```

`pi/setup.sh` は **既存の `~/.pi` を触りません**。リポジトリ直下の `.pi-agent/`（gitignore 済み）に `models.json` / `settings.json` を生成し、`pi/pi.sh` が `PI_CODING_AGENT_DIR` をそこへ向けて Pi を起動します。`pi/.env` を書き換えると、次回の `pi/pi.sh` 実行時に自動で再生成されます。

生成される provider 定義（抜粋）:

```json
"colab": {
  "baseUrl": "https://xxxx.trycloudflare.com/v1",
  "api": "openai-completions",
  "apiKey": "$COLAB_API_KEY",
  "compat": { "supportsDeveloperRole": false, "supportsStore": false,
              "supportsReasoningEffort": false, "maxTokensField": "max_tokens" },
  "models": [{ "id": "qwen3-8b", "contextWindow": 32768, "maxTokens": 8192, "reasoning": false }]
}
```

---

## 5. 動作確認

### 5.1 API 直叩きテスト（Pi を介さない）

```bash
python3 tests/api/run_all.py
```

| テスト | 確認内容 |
|---|---|
| `test_chat.py` | `/v1/models`、通常応答、`<think>` が混入しないこと、system ロール、**キーなし/不正キーで 401** |
| `test_streaming.py` | SSE で複数チャンク、`finish_reason`、`stream_options.include_usage`、**TTFT / tokens/s**（3 回の中央値） |
| `test_tool_calls.py` | `tool_calls` が正しい JSON、ツール結果を使った最終回答、ストリーミングでの tool_calls 組み立て、2 ファイル同時（WARN 扱い） |

結果は `tests/results/<日時>_api_<model>/`（`summary.md`, `latency.json`, 各ログ。URL とキーはマスク済み）。

> Colab 側が無くてもハーネスを確かめたい場合: `python3 tests/mock/mock_openai_server.py --port 8765 --api-key sk-test &` を起動し、`COLAB_BASE_URL=http://127.0.0.1:8765 COLAB_API_KEY=sk-test RESULTS_ROOT=/tmp/r python3 tests/api/run_all.py`

### 5.2 Pi 対話での簡易確認

```bash
bash pi/pi.sh
```

1. 画面下部のモデル表示が `qwen3-8b (Colab)` になっていることを確認（`/model` で切替可）
2. `こんにちは。あなたは何のモデル？` → 応答が返る
3. `このディレクトリのファイル一覧を見せて` → `bash`（`ls`）や `read` のツール実行が表示され、結果に基づいて回答する

非対話で 1 発確認: `bash pi/pi.sh -p "README.md を読んで1行で要約して"`

### 5.3 エージェントシナリオ一括実行

```bash
bash tests/agent/run_scenarios.sh                       # A1〜A11 × 3 回
bash tests/agent/run_scenarios.sh --only A1,A2 --repeat 1   # 一部だけ
bash tests/agent/run_scenarios.sh --label ctx16k        # 設定違いの比較用ラベル
```

- 各シナリオはフィクスチャ（`tests/agent/fixtures/`）を `/tmp/pi-colab-scenarios/` 配下の使い捨てディレクトリにコピーして実行（bash ツールがリポジトリを触らないように）
- Pi は `--mode json` で実行し、JSONL イベントからツール呼び出し回数・最終回答・トークン数を集計
- 合格判定 = シナリオの `## Check`（作業ディレクトリでの bash、exit 0）**かつ** 必須ツールが呼ばれている **かつ** 最低ツール回数を満たす

| # | 能力 | 合格条件（要約） |
|---|---|---|
| A1 | read | sample.txt 固有の情報を 2 つ以上含む要約 |
| A2 | write | `python3 hello.py` が Hello を出力 |
| A3 | edit | `python3 -m unittest` が通る（テストは改変しない） |
| A4 | bash | `.py` の合計行数（67）を答える |
| A5 | 複数ステップ | テスト→修正→再実行。bash 2 回以上、全テスト成功 |
| A6 | エラー回復 | 存在しない config.yaml → `settings/app_config.yml` を探して 8421 と答える |
| A7 | 複数ターン | 2 ターン目（`-c` で継続）で同じファイルに cube を追加 |
| A8 | 長いコンテキスト | 約 600 行のファイル中の関数バグを修正 |
| A9 | 複数ファイル | read 2 回以上、バージョン・CSV/PDF の差分に言及 |
| A10 | カスタムツール | 拡張 `pi/extensions/get_weather.ts` の結果（WX-7731 等）を使って回答 |
| A11 | 実タスク | TODO CLI とテストを作成、仕様どおり動作 |

**結果の見方**: `tests/results/<日時>_agent_<model>[_label]/summary.md`

```
| # | シナリオ | 成功 | 判定 | 平均ツール回数 | 平均秒 | 失敗分類 |
| A3 | ファイル編集（edit） | 3/3 | OK | 3.7 | 41 | - |
```

- 判定 OK = 3 回中 2 回以上成功（PLAN の完了条件）
- 失敗分類: `no_tool_use`（ツールを使わず文章だけ）/ `tool_call_json_error` / `wrong_tool_choice` / `loop`（40 回以上）/ `context_overflow` / `timeout` / `tunnel_or_connection` / `pi_error`（Pi 自体のエラー）/ `task_failed`
- 個々の実行: `<id>/run<k>/` に `events_turn*.jsonl`（Pi の生イベント）、`final.txt`、`check.log`、`stderr.txt`、`run.json`、`workdir_final/`（作業後のファイル）

### 5.4 設定を変えて比較する（thinking ON / 別モデル）

トンネルはそのまま（URL も変わらない）で、Colab 側のサーバだけ再起動する。新しいセルで:

```python
# thinking ON（Qwen3 の思考を有効化。応答は遅くなる）
!cd /content/pi-colab-llm-bridge && git pull -q && THINKING=1 bash colab/scripts/30_start_server.sh
# 別モデル（初回は Drive 保存から）: !python colab/scripts/10_download_model_to_drive.py qwen3-14b && MODEL_KEY=qwen3-14b bash colab/scripts/30_start_server.sh
# MODEL_KEY の候補: qwen3-8b / qwen3-14b / qwen2.5-coder-7b / inkling-2-mini / qwen3.8-27b（colab/config/models.yaml）
```

ローカル側:

```bash
# thinking ON のとき: pi/.env に COLAB_REASONING=true（別モデルなら COLAB_MODEL / COLAB_CONTEXT_WINDOW も。inkling-2-mini は常に推論するので true）
bash pi/setup.sh
bash tests/agent/run_scenarios.sh --label think      # 結果は *_agent_qwen3-8b_think/
```

---

## 6. 片付け

1. ノートブックの「9. 結果を Drive に退避 & 片付け」を実行（サーバ・トンネル停止、ログを Drive へ）
2. **ランタイム → ランタイムを接続解除して削除**（GPU 枠の消費を止める。トンネル URL も無効になる）
3. 結果をコミットする前に `tests/results/` に URL やキーが残っていないか確認（自動マスク済みだが念のため `grep -r trycloudflare tests/results`）

---

## 7. うまくいかないとき

[TROUBLESHOOTING.md](TROUBLESHOOTING.md) を参照してください。
