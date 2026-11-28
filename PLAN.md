# PLAN: Pi エージェント × Google Colab 上の Open LLM 接続テスト

作成日: 2026-11-28

## 0. ゴール

1. ローカルPCで動く **Pi コーディングエージェント**（`@mariozechner/pi-coding-agent`）の推論バックエンドを、**Google Colab の GPU 上で動く Open LLM** にする。
2. モデルの重みは **Google Drive に保存**しておき、Colab 起動のたびに Drive から読み込む（毎回 HF からダウンロードしない）。
3. このアーキテクチャでも、**ツール実行（read / write / edit / bash）や複数ステップのタスクなど、一般的なエージェントができること**が実際にできることを確認する。
4. 試行錯誤の過程をすべてリポジトリに残し、あとで記事にできるようにする。

成果物（このモノレポに入れるもの）:

- Colab 用コード（ノートブック＋スクリプト）
- Pi 側の設定・セットアップスクリプト
- 動作確認用のテストシナリオとスクリプト
- 動作確認の説明書（手順書）
- 試行錯誤ログと記事の下書き

---

## 1. アーキテクチャ

```
┌──────────────── ローカルPC ────────────────┐        ┌──────────── Google Colab (GPU) ────────────┐
│                                            │        │                                            │
│  Pi coding agent                           │  HTTPS │  cloudflared (quick tunnel)                │
│   ├ 組み込みツール: read/write/edit/bash   │ ─────► │        │                                   │
│   ├ ~/.pi/agent/models.json                │        │        ▼                                   │
│   │   provider "colab"                     │        │  OpenAI 互換サーバ (:8000)                 │
│   │   api: openai-completions              │        │   llama-server (llama.cpp) ※第1候補        │
│   │   baseUrl: https://xxx.trycloudflare.  │ ◄───── │   vLLM                     ※第2候補        │
│   │            com/v1                      │ stream │        │                                   │
│   └ ツールはローカルで実行される           │        │        ▼                                   │
│                                            │        │  /content/drive/MyDrive/llm-models/...     │
└────────────────────────────────────────────┘        │   (Google Drive をマウントして重みを読む)  │
                                                      └────────────────────────────────────────────┘
```

ポイント:

- **ツールはローカル（Pi 側）で実行され、Colab は「次に呼ぶツールと引数」を返すだけ**。そのため、LLM サーバが OpenAI 互換の `tools` / `tool_calls` を正しく扱えることが成立条件になる。
- 通信は Colab → 外部公開のトンネル経由。認証は API キー（`Authorization: Bearer`）で最低限守る。

### 1.1 技術選定（初期案。試行錯誤で変更してよい）

| 項目 | 第1候補 | 代替 | 理由 |
|---|---|---|---|
| 推論サーバ | **llama.cpp `llama-server`**（`--jinja` でツール呼び出し対応） | vLLM（`--enable-auto-tool-choice --tool-call-parser hermes`） | GGUF は単一ファイルで Drive 保存と相性が良い。T4 (16GB) でも量子化モデルが動く |
| モデル | **Qwen3-8B GGUF (Q4_K_M)** | Qwen2.5-Coder-7B-Instruct / Qwen3-14B (Q4) / gpt-oss-20b | ツール呼び出し性能とサイズのバランス。Apache-2.0 |
| GPU | 無料枠 T4 | L4 / A100（Colab Pro） | まず無料枠で成立するかを見る |
| トンネル | **cloudflared quick tunnel**（アカウント不要） | ngrok（要トークン） | 手軽さ |
| Pi | npm グローバルインストール | — | ※2026-11-28 調査: パッケージは **`@earendil-works/pi-coding-agent`** に移管（旧名は deprecated）、**Node.js 22.19+** が必要（journal 02） |

---

## 2. リポジトリ構成（予定）

```
pi-colab-llm-bridge/
├── PLAN.md                      # このファイル
├── README.md                    # 概要と最短手順へのリンク
├── docs/
│   ├── MANUAL.md                # 動作確認の説明書（手順書）
│   ├── TROUBLESHOOTING.md       # ハマりどころ集（ログから抽出）
│   ├── journal/                 # 試行錯誤ログ（記事の素材）
│   │   ├── TEMPLATE.md
│   │   └── 2026-11-28-01-planning.md ...
│   └── article/
│       └── outline.md           # 記事の構成案・下書き
├── colab/
│   ├── pi_colab_llm_server.ipynb  # Colab で開くノートブック（セルは scripts を呼ぶだけ）
│   ├── scripts/
│   │   ├── 00_mount_drive.py
│   │   ├── 10_download_model_to_drive.py   # 初回のみ: HF → Drive
│   │   ├── 20_setup_llama_cpp.sh           # ビルド or Drive キャッシュからバイナリ復元
│   │   ├── 30_start_server.sh              # llama-server / vLLM 起動
│   │   ├── 40_start_tunnel.sh              # cloudflared 起動 → URL 表示
│   │   └── 50_healthcheck.py               # Colab 内での自己テスト
│   └── config/
│       └── models.yaml          # モデル名・ファイル名・コンテキスト長などの定義
├── pi/
│   ├── setup.sh                 # node / pi のインストール確認、設定生成
│   ├── models.json.template     # provider "colab" の定義テンプレート
│   ├── .env.example             # COLAB_BASE_URL, COLAB_API_KEY
│   └── extensions/              # （Phase 5）カスタムツール検証用の Pi 拡張
├── tests/
│   ├── api/                     # Pi を介さない API 直叩きテスト（Python）
│   │   ├── test_chat.py
│   │   ├── test_streaming.py
│   │   └── test_tool_calls.py
│   ├── agent/                   # Pi を使ったエージェント能力テスト
│   │   ├── scenarios/*.md       # 各シナリオのプロンプトと合格条件
│   │   ├── fixtures/            # テスト用の作業ディレクトリ雛形
│   │   └── run_scenarios.sh     # 非対話モードで一括実行し結果を保存
│   └── results/                 # 実行結果（日時ごと、記事用に残す）
└── .gitignore                   # .env, モデルファイル, 巨大ログ等
```

---

## 3. フェーズ別の実施計画

各フェーズの終わりに `docs/journal/` へログを書き、コミットする（後述「6. 試行錯誤の残し方」）。

### Phase 0: 下準備（ローカル）

- [x] リポジトリ骨格（ディレクトリ、README、.gitignore、journal テンプレート）を作成
- [x] ローカルに Node.js 20+ をインストール（nvm 推奨）→ 22.23.5 を公式 tarball で導入（journal 04）
- [x] `npm i -g @earendil-works/pi-coding-agent`（旧 `@mariozechner/pi-coding-agent` は deprecated）で Pi を導入し、`pi --version` を確認
- [x] Pi のカスタムプロバイダ設定方法（`~/.pi/agent/models.json` の書式、`api: "openai-completions"`、`compat` オプション、設定ディレクトリを環境変数で切り替えられるか）を**最新ドキュメントで確認**して journal に記録
- [ ] 比較用ベースライン: 可能ならローカル or 既存の API プロバイダで Pi を一度動かし、「正常時の挙動」を記録

**完了条件**: Pi がローカルで起動し、カスタムプロバイダの書き方が確定している。

### Phase 1: モデルを Google Drive に保存する

- [ ] `colab/scripts/10_download_model_to_drive.py` を作成
  - `huggingface_hub.hf_hub_download` で GGUF を `/content/drive/MyDrive/llm-models/<model>/` に保存
  - 既に存在すればスキップ（サイズ／ハッシュ確認）
  - vLLM 用には `snapshot_download` でディレクトリごと保存
- [ ] ノートブックに「初回のみ実行」セルとして組み込む
- [ ] Drive からの読み込み速度を計測（Drive → GPU ロードにかかる秒数）。遅ければ `/content` へのローカルコピーを挟む案も比較

**完了条件**: Colab ランタイムを再起動しても、HF へアクセスせずに Drive 上のモデルを参照できる。

### Phase 2: Colab 上で OpenAI 互換サーバを立てる

- [ ] `20_setup_llama_cpp.sh`: llama.cpp を CUDA 付きでビルド（初回）。ビルド済みバイナリを Drive に保存し、2回目以降は復元してビルド時間を省略
- [ ] `30_start_server.sh`: 例
  ```bash
  llama-server -m "$MODEL_PATH" --host 0.0.0.0 --port 8000 \
    -ngl 99 -c 32768 --jinja --api-key "$API_KEY" \
    --alias qwen3-8b
  ```
  - コンテキスト長は Pi のシステムプロンプト＋ツール定義が入る長さを確保（最低 16k、目標 32k）
  - バックグラウンド起動＋ログをファイルへ
- [ ] `50_healthcheck.py`: Colab 内から `/v1/models`, `/v1/chat/completions`（通常・ストリーミング・tools 付き）を叩く
- [ ] （代替）vLLM 版の起動スクリプトも用意し、llama.cpp で問題が出た場合に比較

**完了条件**: Colab 内で、tools 付きリクエストに対して `tool_calls` が正しい JSON で返る。

### Phase 3: トンネルで外部公開し、ローカルから API を叩く

- [ ] `40_start_tunnel.sh`: cloudflared を取得・起動し、`https://*.trycloudflare.com` の URL を抽出して表示
- [ ] ローカルで `tests/api/*.py` を実行（`COLAB_BASE_URL`, `COLAB_API_KEY` を `.env` から読む）
  - 通常応答 / SSE ストリーミング / tool_calls / API キーなしで 401 になること
- [ ] レイテンシ計測（TTFT、tokens/s）を記録

**完了条件**: ローカル PC から Colab の LLM に対して、ストリーミング＋ツール呼び出しが通る。

### Phase 4: Pi と接続する

- [ ] `pi/models.json.template` を作成（イメージ。実際の書式は Phase 0 で確認したものに合わせる）
  ```json
  {
    "providers": {
      "colab": {
        "baseUrl": "${COLAB_BASE_URL}/v1",
        "api": "openai-completions",
        "apiKey": "${COLAB_API_KEY}",
        "models": [
          { "id": "qwen3-8b", "name": "Qwen3 8B (Colab)", "contextWindow": 32768, "maxTokens": 8192 }
        ]
      }
    }
  }
  ```
- [ ] `pi/setup.sh`: `.env` から値を埋めて設定ファイルを生成（既存の `~/.pi` 設定を壊さないようバックアップ or 専用ディレクトリを使う）
- [ ] 対話モードで簡単な会話 → `ls` 相当のツール実行を確認
- [ ] トンネル URL は Colab 再起動ごとに変わるため、URL 差し替え手順を簡単にする

**完了条件**: Pi の対話画面で Colab のモデルを選び、会話とツール 1 回の実行ができる。

### Phase 5: エージェント能力の検証（本題）

`tests/agent/scenarios/` に以下のシナリオを用意し、`tests/agent/run_scenarios.sh` で Pi の非対話モード（print / JSON モード）から実行、結果を `tests/results/<日時>/` に保存する。各シナリオに**合格条件を機械的に判定できる形で**書く（ファイルの有無・内容、コマンドの終了コードなど）。

| # | 能力 | シナリオ例 | 合格条件 |
|---|---|---|---|
| A1 | 単一ツール（read） | 「fixtures/sample.txt を読んで3行で要約して」 | read が呼ばれ、内容に基づいた要約 |
| A2 | ファイル作成（write） | 「hello.py を作成し Hello を出力するように」 | ファイルが存在し `python hello.py` が成功 |
| A3 | ファイル編集（edit） | 「calc.py の add 関数のバグを直して」 | テスト `pytest` が通る |
| A4 | コマンド実行（bash） | 「このディレクトリの .py の行数を数えて」 | bash が呼ばれ正しい数値 |
| A5 | 複数ステップ連鎖 | 「テストを実行し、失敗を修正し、再実行して全部通ることを確認して」 | 最終的に全テスト成功、ツール呼び出しが複数回 |
| A6 | エラーからの回復 | 存在しないファイルを指定 → 代わりを探させる | エラー後に ls/find で探索し続行 |
| A7 | 複数ターン会話 | 1ターン目で作成、2ターン目で「さっきのファイルに関数を追加」 | 文脈を保持して編集 |
| A8 | 長めのコンテキスト | 数百行のファイルを読ませて特定箇所を修正 | コンテキスト溢れせず正しく修正 |
| A9 | 並列/連続ツール呼び出し | 「a.txt と b.txt を両方読んで比較」 | 2ファイルとも読まれる |
| A10 | カスタムツール | Pi 拡張で独自ツール（例: `get_weather` のダミー）を登録して呼ばせる | 独自ツールが呼ばれ結果を使って回答 |
| A11 | 小規模な実タスク | 「簡単な CLI の TODO アプリを作ってテストも書いて」 | テストが通る、成果物が残る |

あわせて記録する指標:

- 成功/失敗、ツール呼び出し回数、所要時間、トークン数（取れれば）
- 失敗時の原因分類: ツール呼び出し JSON 崩れ / ツール未使用で文章だけ返す / ループ / コンテキスト不足 / タイムアウト / トンネル切断
- モデル・量子化・サーバ（llama.cpp / vLLM）を変えた比較（余力があれば Qwen3-8B vs Qwen3-14B vs Qwen2.5-Coder など）

**完了条件**: A1〜A9 が安定して成功（例: 3回中2回以上）し、失敗するケースは原因が説明できる状態。A10・A11 は挑戦項目。

### Phase 6: 説明書・記事素材の仕上げ

- [ ] `docs/MANUAL.md`: 初めての人が再現できる手順書（下記「5」の構成）
- [ ] `docs/TROUBLESHOOTING.md`: journal から頻出問題を抽出
- [ ] `docs/article/outline.md`: 記事構成案（動機 → 構成 → ハマりどころ → 検証結果の表 → 所感・限界）
- [ ] README に結果サマリと各ドキュメントへのリンク

---

## 4. 想定リスクと対策

| リスク | 対策 |
|---|---|
| Colab 無料枠のセッション切断・GPU 割当なし | 手順を冪等にし、ノートブック上から数セルで復帰できるようにする。Drive キャッシュで再起動時間を短縮 |
| llama.cpp の CUDA ビルドに時間がかかる | ビルド済みバイナリを Drive にキャッシュ。ダメなら llama-cpp-python の CUDA wheel / vLLM へ切替 |
| モデルのツール呼び出し精度が低い（JSON 崩れ、ツールを使わない） | chat template（`--jinja` / 専用テンプレート）、温度を下げる、より大きいモデル / コーダー系モデルを比較 |
| Qwen3 の thinking 出力が Pi 側で邪魔になる | `/no_think` やテンプレート側で無効化、もしくは reasoning 出力の扱いを Pi の compat 設定で調整 |
| Pi が想定する OpenAI 互換仕様との差異（`developer` ロール、`max_completion_tokens`、usage 付きストリーム等） | Pi のモデル定義の compat オプションで調整。差異は journal に必ず記録（記事のネタ） |
| コンテキスト長不足（Pi のシステムプロンプト＋ツール定義＋履歴） | `-c` を増やす、KV キャッシュ量子化（`-ctk q8_0` 等）、モデルを小さくする |
| トンネル URL の流出 | API キー必須、使い終わったらランタイム停止。URL とキーはコミットしない（`.env` は gitignore） |
| Drive からの読み込みが遅い | `/content` へコピーしてからロード、の方式と比較計測 |
| bash ツールがローカルで任意コマンドを実行する | テストは `tests/agent/fixtures` をコピーした使い捨てディレクトリ内で実行する |

---

## 5. 説明書（docs/MANUAL.md）の構成案

1. 前提条件（Google アカウント、Drive 空き容量 ~10GB、ローカルに Node.js 20+ / Python 3.10+）
2. 初回セットアップ
   1. Colab でノートブックを開き GPU ランタイムを選択
   2. Drive マウント → モデルを Drive にダウンロード（初回のみ）
   3. llama.cpp のセットアップ（初回はビルド＆キャッシュ）
3. 毎回の起動手順（サーバ起動 → トンネル起動 → URL と API キーを控える）
4. ローカル側の設定（`.env` 記入 → `pi/setup.sh` → `pi` 起動 → モデル選択）
5. 動作確認
   1. API 直叩きテスト（`tests/api`）
   2. Pi 対話での簡易確認
   3. エージェントシナリオ一括実行（`tests/agent/run_scenarios.sh`）と結果の見方
6. 片付け（ランタイム停止、トンネル終了）
7. トラブルシューティングへのリンク

---

## 6. 試行錯誤の残し方（記事化のため）

- **journal**: `docs/journal/YYYY-MM-DD-NN-<topic>.md` に作業単位で追記。テンプレート:
  ```markdown
  # <タイトル>
  - 日時 / 環境（GPU 種別、モデル、量子化、サーバ、Pi バージョン）
  ## やろうとしたこと
  ## やったこと（コマンド・設定）
  ## 結果（ログ抜粋、スクリーンショットのパス）
  ## うまくいかなかった点と原因の推測
  ## 次にやること
  ```
- **失敗も消さない**: うまくいかなかった設定やスクリプトは削除せず、journal にコード片を残す or git の履歴で追えるようにする（失敗コミットも残す。squash しない）。
- **コミットメッセージ**: `phase2: llama.cpp の --jinja なしだと tool_calls が返らない問題を確認` のように、何を試し何が分かったかを書く。
- **テスト結果**: `tests/results/<日時>_<モデル>_<サーバ>/` に生ログ（Pi の JSON 出力）とサマリ（`summary.md`）を保存。API キー・URL はマスクしてから保存。
- **数値**: TTFT、tokens/s、モデルロード時間、シナリオ成功率は表にまとめて記事で使えるようにする。
- **スクリーンショット**: `docs/article/images/` に保存。

---

## 7. 進め方とチェックポイント

1. Phase 0〜1 を実施 → journal 01, 02
2. Phase 2〜3 で「ローカルから tool_calls が返る」までを最優先で通す（ここが最大の山場）
3. Phase 4 で Pi と接続 → 最初に通った瞬間のログ・スクショを残す
4. Phase 5 のシナリオを回し、モデル/設定を変えて比較
5. Phase 6 でドキュメントを仕上げ

ユーザー（あなた）側の作業が必要な箇所:

- Colab でのノートブック実行（GPU 割り当て、Drive マウントの許可）
- 必要に応じて Hugging Face トークン（ゲート付きモデルを使う場合のみ）
- トンネル URL / API キーをローカル `.env` に貼る
