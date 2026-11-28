#!/usr/bin/env bash
# Colab バックエンドで Pi を起動するラッパー。
#   bash pi/pi.sh                       # 対話モード
#   bash pi/pi.sh -p "hello"            # print モード
#   bash pi/pi.sh --mode json "..."     # JSONL イベント出力
#
# - pi/.env を読み込み、.env が models.json より新しければ設定を再生成（URL 差し替えは .env を書き換えるだけ）
# - PI_CODING_AGENT_DIR=<repo>/.pi-agent で ~/.pi を汚さない
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$REPO/pi/.env"
AGENT_DIR="$REPO/.pi-agent"

NODE_DIR="$(ls -d "$HOME"/.local/opt/node-v22.*-linux-x64 2>/dev/null | sort -V | tail -1 || true)"
[[ -n "$NODE_DIR" ]] && export PATH="$NODE_DIR/bin:$PATH"
export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
# shellcheck disable=SC1091
[[ -s "$NVM_DIR/nvm.sh" ]] && . "$NVM_DIR/nvm.sh" >/dev/null 2>&1 || true

[[ -f "$ENV_FILE" ]] || { echo "pi/.env がありません。bash pi/setup.sh を先に実行してください" >&2; exit 1; }
if [[ ! -f "$AGENT_DIR/models.json" || "$ENV_FILE" -nt "$AGENT_DIR/models.json" || "$REPO/pi/models.json.template" -nt "$AGENT_DIR/models.json" ]]; then
  bash "$REPO/pi/setup.sh" >&2
fi
# shellcheck disable=SC1090
set -a; . "$ENV_FILE"; set +a
export PI_CODING_AGENT_DIR="$AGENT_DIR"

# --model 指定が無ければ Colab のモデルを使う
if [[ " $* " != *" --model "* ]]; then
  set -- --provider colab --model "${COLAB_MODEL:-qwen3-8b}" "$@"
fi
exec pi "$@"
