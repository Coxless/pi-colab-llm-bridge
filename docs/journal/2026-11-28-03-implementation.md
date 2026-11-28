# Phase 1〜5 のコード実装とローカルでの事前検証

- 日時: 2026-11-28
- 環境: ローカル（Colab 実機未実行）。llama.cpp リリース b12823 / Qwen3-8B-GGUF Q4_K_M

## やろうとしたこと

PLAN.md の Phase 1〜6 に必要なスクリプト・設定・テスト・ドキュメントを一通り揃え、Colab なしで検証できる部分は検証する。

## やったこと

### Colab 側（`colab/`）

- `config/models.yaml` にモデル定義を集約。シェルからは `eval "$(python3 config.py --shell)"` で読む
- HF のファイル情報を API で確認して sha256 / サイズを記載:

  ```
  Qwen/Qwen3-8B-GGUF  Qwen3-8B-Q4_K_M.gguf  5,027,783,488 B  sha256 d98cdcbd...
  Qwen/Qwen3-14B-GGUF Qwen3-14B-Q4_K_M.gguf 9,001,752,960 B
  Qwen/Qwen2.5-Coder-7B-Instruct-GGUF qwen2.5-coder-7b-instruct-q4_k_m.gguf 4,683,073,536 B
  ```

- **llama.cpp は公式が CUDA 版 Linux バイナリを配布していた**（`llama-b12823-bin-ubuntu-cuda-12.8-x64.tar.gz`, 227MB。別途 `cudart-...` 594MB）。PLAN では「CUDA ビルドに時間がかかるので Drive にキャッシュ」としていたが、プレビルド取得 → Drive キャッシュを第 1 手段にし、ソースビルドはフォールバックに格下げ
  - アーカイブ構造は `llama-b12823/llama-server` + `libggml-cuda.so` 等（`tar -tz` で確認）
  - 使うフラグが b12823 に存在するかをバイナリの文字列で確認: `--reasoning-budget`, `--chat-template-kwargs`, `--reasoning-format`, `-fa, --flash-attn <on|off|auto>`, `--list-devices`, `--metrics`, `--api-key`, `--alias`, `--jinja`, `--cache-type-k`
- `30_start_server.sh`: `--jinja --api-key --alias qwen3-8b -c 32768 -ngl 99 -ctk q8_0 -ctv q8_0 -fa on`。Qwen3 の thinking は `--reasoning-budget 0 --chat-template-kwargs '{"enable_thinking":false}'` で既定 OFF
- API キーは Drive（`_secrets/api_key`）に保存 → ランタイム再起動後も同じキー。ローカルで差し替えるのは URL だけ
- `40_start_tunnel.sh`: cloudflared quick tunnel（`--protocol http2`）。URL を抽出し、`/health` が 200 になるまで待ってから `.env` 用の 2 行を表示
- ノートブック `pi_colab_llm_server.ipynb`: セルはスクリプトを呼ぶだけ

### Pi 側（`pi/`）

- `models.json.template`（compat: `supportsDeveloperRole:false`, `supportsStore:false`, `supportsReasoningEffort:false`, `maxTokensField:"max_tokens"`）
- `setup.sh`（Node/Pi 確認・導入オプション、`.pi-agent/` に設定生成、`/v1/models` 疎通確認）、`pi.sh`（ラッパー）
- `extensions/get_weather.ts`（A10 用ダミーツール。固有値 `WX-7731` を返し、回答がツール結果を使ったか判定できる）

### テスト（`tests/`）

- `tests/api/`: 標準ライブラリのみ（Colab でもローカルでも追加インストール不要）
- `tests/agent/runner.py`: シナリオ Markdown（front matter + Prompt + Check）を解析し、Pi を `--mode json` で実行、JSONL の `tool_execution_end` を数えて判定・失敗分類
- `tests/mock/`: **ハーネス自体の検証用**に、ルールベースの OpenAI 互換モックサーバと偽 Pi を作成

## 結果

- モックサーバに対して `tests/api/run_all.py` → **3/3 テスト PASS**（chat 7 項目、streaming 3 項目、tool_calls 9 項目）
- 偽 Pi に対して runner → A2/A4 が PASS、他は `no_tool_use` に分類、Pi が起動しない場合は `pi_error` に分類されることを確認
  - 途中で、`PI_CMD` の相対パスが作業ディレクトリ基準になって偽 Pi が起動せず、それが `no_tool_use` と誤分類されるバグを発見 → 終了コードを記録して `pi_error` を追加、相対パスはリポジトリ基準で解決するよう修正
- フィクスチャ A3 / A5 / A8 は初期状態でテストが**失敗する**ことを確認（修正が必要な状態になっている）

## うまくいかなかった点と原因の推測

- 実機（Colab GPU）での検証はまだ。以下は実機で確認が必要:
  - プレビルド CUDA 12.8 バイナリが Colab のドライバで動くか（ダメなら cudart → ソースビルドへ自動フォールバック）
  - T4 で `-fa on` + q8_0 KV が動くか、32k コンテキストが VRAM に収まるか
  - Qwen3-8B の tool_calls 品質、Pi の compat 設定が足りているか

## 次にやること

1. ユーザー側: Colab でノートブック実行 → `tests/api/run_all.py` をローカルから実行（Phase 2〜3 の完了条件）
2. Node 導入 → `bash pi/pi.sh` で対話確認（Phase 4）
3. `bash tests/agent/run_scenarios.sh` で A1〜A11 × 3 回（Phase 5）→ 結果を journal 04 に
