#!/usr/bin/env bash
# cloudflared quick tunnel で :8000 を外部公開し、URL を表示する。
#   bash colab/scripts/40_start_tunnel.sh
# 出力の最後に、ローカルの .env に貼り付ける 2 行を表示する。
set -euo pipefail
PORT="${PORT:-8000}"
BIN=/content/cloudflared
LOG=/content/logs/tunnel.log
mkdir -p /content/logs
log() { echo "[40_tunnel] $*"; }

if [[ ! -x "$BIN" ]]; then
  curl -fsSL -o "$BIN" https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
  chmod +x "$BIN"
fi
"$BIN" --version

pkill -f "cloudflared tunnel" 2>/dev/null || true
sleep 1
: > "$LOG"
# --no-autoupdate: Colab で自己更新させない / http2: QUIC(UDP) が通らない環境向けに明示
nohup "$BIN" tunnel --no-autoupdate --protocol http2 --url "http://127.0.0.1:$PORT" > "$LOG" 2>&1 &
echo $! > /content/tunnel.pid

URL=""
for i in $(seq 1 60); do
  URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG" | head -1 || true)"
  [[ -n "$URL" ]] && break
  sleep 1
done
[[ -n "$URL" ]] || { log "failed to get tunnel URL"; tail -30 "$LOG"; exit 1; }
echo -n "$URL" > /content/tunnel_url

# DNS 伝播待ち（quick tunnel は URL 発行直後は名前解決できないことがある）
for i in $(seq 1 30); do
  code="$(curl -s -o /dev/null -w '%{http_code}' "$URL/health" || true)"
  [[ "$code" == "200" ]] && break
  sleep 2
done
log "public health check: HTTP ${code:-?}"

KEY="$(cat /content/api_key 2>/dev/null || echo '<API_KEY>')"
cat <<EOF

============================================================
 ローカルの pi/.env に以下を貼り付けてください
------------------------------------------------------------
COLAB_BASE_URL=$URL
COLAB_API_KEY=$KEY
============================================================
EOF
