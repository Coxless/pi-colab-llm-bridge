# トラブルシューティング

journal（`docs/journal/`）で遭遇した問題・事前に想定される問題をまとめます。実機で遭遇したものは **[実測]**、事前調査・想定は **[想定]** と表記し、実測で確認したら更新してください。

## ローカル / Pi

### `npm i -g @mariozechner/pi-coding-agent` で deprecated 警告 **[実測: 2026-11-28 調査]**
- Pi はリポジトリが `earendil-works/pi` に移り、npm パッケージも **`@earendil-works/pi-coding-agent`** に変わった（旧パッケージは `please use @earendil-works/pi-coding-agent instead` と deprecated）
- 新パッケージは **Node.js 22.19 以上**が必要（`bash pi/setup.sh --install-node` は公式 tarball を sha256 検証して `~/.local/opt` に入れる。`pi/pi.sh` が自動で PATH に追加）（旧は 20.6+）。拡張の import も `@earendil-works/pi-coding-agent`

### カスタムモデルが `/model` に出てこない **[想定]**
- ドキュメント上「provider に使える認証情報が無いとカスタムモデルが `/model` に出ない場合がある」。`apiKey: "$COLAB_API_KEY"` が環境変数から解決できているか確認 → `pi/pi.sh` 経由で起動しているか（.env を読み込む）
- `PI_CODING_AGENT_DIR` が `.pi-agent/` を指しているか（`pi/pi.sh` 以外から `pi` を直接起動すると `~/.pi/agent` が使われる）

### `baseUrl` に環境変数を書きたい **[調査]**
- ドキュメント上、`$NAME` 補間が明記されているのは `apiKey` と `headers` のみ。`baseUrl` は `pi/setup.sh` で値を直接埋め込む方式にしている

### `pi --mode json` / `-p` が何も出力せずに止まる **[実測: 2026-11-28]**
- 非 TTY の stdin（バックグラウンド実行・subprocess など）が開いていると、Pi はパイプ入力を待ち続ける
- `< /dev/null` を付ける。`tests/agent/runner.py` は `stdin=DEVNULL` で起動している

### print / json モードで止まる（trust） **[調査]**
- 非対話モードは trust プロンプトを出せない。プロジェクトローカル設定（`.pi/`）は `-a/--approve` か `-na/--no-approve` で明示。ランナーは `-na` を付けている
- ツール実行ごとの承認プロンプトは Pi には無い（＝ bash で何でも実行できる。シナリオは使い捨てディレクトリで実行）

## Colab / llama.cpp

### `Available devices: (none)` → ソースビルドで `CUDA Toolkit not found` **[実測: 2026-11-28]**
- プレビルド・cudart 重ね・ソースビルドが全部失敗する場合は、**GPU ランタイムになっていない**（CPU ランタイム）のが第一候補
- 「ランタイム → ランタイムのタイプを変更 → T4 GPU」→ セル 0 の `nvidia-smi` に `Tesla T4` が出ることを確認してから再実行。無料枠の GPU 割当が尽きていると T4 にならないことがある
- `20_setup_llama_cpp.sh` は冒頭で `nvidia-smi` を確認し、GPU が無ければ即エラー終了するようにした。GPU があるのに失敗する場合は、出力の `ldd ... not found` 行（足りない共有ライブラリ）を確認

### `CUDA device not detected`（プレビルドが GPU を認識しない） **[想定]**
- Colab のドライバ / CUDA ランタイムとプレビルド（CUDA 12.8）が合わない可能性。`20_setup_llama_cpp.sh` は自動で ① cudart 同梱アーカイブを重ねる → ② ソースビルド、の順にフォールバックする
- 強制的にソースビルド: `!BUILD_FROM_SOURCE=1 bash colab/scripts/20_setup_llama_cpp.sh`

### サーバが起動直後に落ちる / `failed to allocate` **[想定]**
- VRAM 不足。T4 は 15GB。`colab/config/models.yaml` の `ctx` を下げる、`-ctk q8_0 -ctv q8_0`（既定で有効）、14B なら 16k から
- `-fa on` が使えない GPU / ビルドの場合は `-fa auto` に変更（KV 量子化には flash attention が必要）

### `tool_calls` が返らず、content に `<tool_call>{...}</tool_call>` が文字列で出る **[想定]**
- `--jinja` が無いとモデル固有のツール呼び出し書式がパースされない（30_start_server.sh では常に付与）
- それでも駄目なら GGUF 埋め込みのテンプレートの問題。`--chat-template-file` で公式テンプレートを指定、または vLLM（`--tool-call-parser hermes`）と比較

### write したファイルが途中で切れている（SyntaxError） **[実測: 2026-11-28]**
- A11 で 3/3 回、`todo.py` が `print(f'... {todo[` で終わっていた。Pi が受け取った tool_call 引数の時点で切れており、Pi 側の問題ではない
- 原因: モデル（Qwen3-8B）が tool call の JSON 文字列中の `"` をエスケープせずに出力 → llama.cpp のパーサがそこで文字列が閉じたものとして扱い、引数を打ち切って次の tool call に進む（エラーにならない）
- 短い同等ケースを API で直接投げると正しく `\"` にエスケープされる（＝長い出力・2 つの tool call を連続で出すときに崩れやすい）
- 対策候補: より大きいモデル（Qwen3-14B）、thinking 有効化、Coder 系モデル、温度を下げる。エージェント側では「書いたら実行して確認する」指示

### thinking ON にすると最終回答が空になる **[実測: 2026-11-28]**
- Qwen3-8B + `--reasoning-format deepseek` + Pi `reasoning: true` で、ツール結果を受け取った後のメッセージが thinking だけ（text なし）で終わることが多い（A1, A8）。エージェント用途では thinking OFF を推奨（journal 07）

### 応答に `<think>...</think>` が混ざる / 応答が遅い **[想定]**
- Qwen3 の thinking。`models.yaml` の `thinking: false` で `--reasoning-budget 0 --chat-template-kwargs '{"enable_thinking":false}'` を付けて無効化
- thinking を使う場合は `thinking: true`（`--reasoning-format deepseek` で `reasoning_content` に分離）にし、Pi 側の model 定義を `"reasoning": true` に

### 2 回目以降も HF からダウンロードしている **[想定]**
- Drive マウント前に 10_download を実行していないか。`DRIVE_ROOT` が `/content/drive/MyDrive/llm-models` か確認

## トンネル

### HTTP 530 / `error code: 1033` **[実測: 2026-11-28]**
- cloudflared（quick tunnel）が落ちている。サーバ再起動のタイミングで起きたが、30_start_server.sh は cloudflared を止めないので別要因（quick tunnel 側の切断等）
- `!pgrep -af cloudflared` で確認 → トンネルセル（40_start_tunnel.sh）を再実行。**URL が変わる**ので `pi/.env` を更新

### URL 発行直後に `curl: Could not resolve host` / HTTP 530 **[想定]**
- quick tunnel は発行直後に DNS が浸透していないことがある。`40_start_tunnel.sh` は最大 60 秒 `/health` を待つ。ローカルの DNS キャッシュも疑う

### 長い応答の途中で切れる **[想定]**
- quick tunnel は SLA なし（テスト用途）。`tunnel_or_connection` 分類が多い場合は ngrok（要トークン）や named tunnel を検討
- `--protocol http2` を指定済み（QUIC/UDP が通らない環境対策）

### Python テストが 403 になる **[想定]**
- Cloudflare がデフォルト UA（`Python-urllib`）を弾く場合がある。`tests/api/common.py` は独自 UA を送っている
