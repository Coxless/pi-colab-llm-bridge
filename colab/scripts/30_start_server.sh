#!/usr/bin/env bash
# OpenAI 互換サーバを :8000 でバックグラウンド起動する。
#
#   MODEL_KEY=qwen3-8b bash colab/scripts/30_start_server.sh
#
# 環境変数:
#   MODEL_KEY       colab/config/models.yaml のキー（省略時 default_model）
#   API_KEY         省略時は Drive の _secrets/api_key を使う（無ければ生成して保存）
#   COPY_TO_LOCAL   1 なら Drive → /content にコピーしてからロード（読み込み速度比較用）
#   PORT            既定 8000
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
eval "$(python3 "$HERE/config.py" --shell)"
PORT="${PORT:-8000}"
LOG_DIR=/content/logs
mkdir -p "$LOG_DIR"
log() { echo "[30_server] $*"; }

# ---- API キー（Drive に保存して再起動後も同じキーを使う → ローカル .env の書き換えは URL だけで済む）
KEY_FILE="$DRIVE_ROOT/_secrets/api_key"
if [[ -z "${API_KEY:-}" ]]; then
  if [[ ! -s "$KEY_FILE" ]]; then
    mkdir -p "$(dirname "$KEY_FILE")"
    python3 -c 'import secrets; print("sk-colab-" + secrets.token_urlsafe(24))' > "$KEY_FILE"
    log "generated new API key -> $KEY_FILE"
  fi
  API_KEY="$(cat "$KEY_FILE")"
fi
echo -n "$API_KEY" > /content/api_key   # 他スクリプト用

# ---- 既存プロセスを停止
pkill -f "llama-server" 2>/dev/null || true
pkill -f "vllm.entrypoints" 2>/dev/null || true
sleep 1

# ---- モデルの場所
[[ -e "$MODEL_PATH" ]] || { log "model not found: $MODEL_PATH (10_download_model_to_drive.py を先に実行)"; exit 1; }
LOAD_PATH="$MODEL_PATH"
if [[ "${COPY_TO_LOCAL:-0}" == "1" ]]; then
  LOCAL="/content/models/$MODEL_KEY"
  mkdir -p "$LOCAL"
  t0=$SECONDS
  if [[ "$BACKEND" == "llama.cpp" ]]; then
    [[ -f "$LOCAL/$(basename "$MODEL_PATH")" ]] || cp "$MODEL_PATH" "$LOCAL/"
    LOAD_PATH="$LOCAL/$(basename "$MODEL_PATH")"
  else
    cp -r "$MODEL_PATH/." "$LOCAL/"
    LOAD_PATH="$LOCAL"
  fi
  log "copied Drive -> /content in $((SECONDS - t0))s"
fi

START_TS=$(date +%s)
echo "$START_TS" > /content/server_start_ts
SERVER_LOG="$LOG_DIR/server_${MODEL_KEY}_$(date +%Y%m%d_%H%M%S).log"
ln -sf "$SERVER_LOG" "$LOG_DIR/server_latest.log"

if [[ "$BACKEND" == "llama.cpp" ]]; then
  BIN=/content/llama/bin/llama-server
  [[ -x "$BIN" ]] || { log "llama-server not installed. run 20_setup_llama_cpp.sh"; exit 1; }
  export LD_LIBRARY_PATH="/content/llama/bin:${LD_LIBRARY_PATH:-}"
  THINK_ARGS=()
  if [[ "$THINKING" == "0" ]]; then
    # Qwen3 の chat template に enable_thinking=false を渡す
    THINK_ARGS=(--reasoning-budget 0 --chat-template-kwargs '{"enable_thinking":false}')
  else
    THINK_ARGS=(--reasoning-format deepseek)
  fi
  # shellcheck disable=SC2086
  nohup "$BIN" -m "$LOAD_PATH" --host 0.0.0.0 --port "$PORT" \
    -ngl 99 -c "$CTX" --jinja --api-key "$API_KEY" --alias "$SERVED_NAME" \
    --parallel 1 --metrics "${THINK_ARGS[@]}" $SAMPLING_ARGS $EXTRA_ARGS \
    > "$SERVER_LOG" 2>&1 &
else
  pip -q install vllm >/dev/null 2>&1 || pip install vllm
  THINK_ARGS=()
  [[ "$THINKING" == "0" ]] && THINK_ARGS=(--default-chat-template-kwargs '{"enable_thinking":false}')
  # shellcheck disable=SC2086
  nohup python3 -m vllm.entrypoints.openai.api_server --model "$LOAD_PATH" \
    --served-model-name "$SERVED_NAME" --host 0.0.0.0 --port "$PORT" \
    --max-model-len "$CTX" --api-key "$API_KEY" "${THINK_ARGS[@]}" $EXTRA_ARGS \
    > "$SERVER_LOG" 2>&1 &
fi
echo $! > /content/server.pid
log "pid=$(cat /content/server.pid) log=$SERVER_LOG"

# ---- 起動待ち（/health が 200 になるまで）
for i in $(seq 1 600); do
  if curl -sf "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
    SRC=drive; [[ "${COPY_TO_LOCAL:-0}" == "1" ]] && SRC=local
    log "ready in $(( $(date +%s) - START_TS ))s  (model load from $SRC)"
    exit 0
  fi
  if ! kill -0 "$(cat /content/server.pid)" 2>/dev/null; then
    log "server exited. tail of log:"; tail -50 "$SERVER_LOG"; exit 1
  fi
  sleep 1
done
log "timeout waiting for server"; tail -50 "$SERVER_LOG"; exit 1
