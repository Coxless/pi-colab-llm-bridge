#!/usr/bin/env bash
# ローカル側セットアップ。冪等。
#
#   bash pi/setup.sh                 # 前提確認 + Pi 設定生成
#   bash pi/setup.sh --install-node  # Node.js 22 を ~/.local/opt に入れる（公式 tarball, sha256 検証）
#   bash pi/setup.sh --install-pi    # npm -g で Pi を入れる
#
# 既存の ~/.pi は触らない。設定はリポジトリ直下の .pi-agent/ に生成し、
# PI_CODING_AGENT_DIR で切り替える（pi/pi.sh が自動で設定する）。
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PI_PKG="@earendil-works/pi-coding-agent"
PI_VERSION="${PI_VERSION:-1.7.0}"   # 検証したバージョン（旧 @mariozechner/pi-coding-agent は deprecated）
NODE_MIN="22.19.0"
AGENT_DIR="$REPO/.pi-agent"
ENV_FILE="$REPO/pi/.env"
log() { echo "[setup] $*"; }

ver_ge() { [[ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" == "$2" ]]; }

load_node() {
  # 1) nodejs.org 公式 tarball を ~/.local/opt に展開したもの（--install-node が入れる）
  local d; d="$(ls -d "$HOME"/.local/opt/node-v22.*-linux-x64 2>/dev/null | sort -V | tail -1 || true)"
  [[ -n "$d" ]] && export PATH="$d/bin:$PATH"
  # 2) nvm
  export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
  # shellcheck disable=SC1091
  [[ -s "$NVM_DIR/nvm.sh" ]] && . "$NVM_DIR/nvm.sh" >/dev/null 2>&1 || true
}

install_node() {
  # nodejs.org の公式 tarball を SHASUMS256 で検証して ~/.local/opt に展開（シェル設定は変更しない）
  local arch; case "$(uname -m)" in x86_64) arch=x64;; aarch64|arm64) arch=arm64;; *) log "unsupported arch"; exit 1;; esac
  local os; os="$(uname -s | tr '[:upper:]' '[:lower:]')"
  local v; v="$(curl -fsSL https://nodejs.org/dist/index.json | python3 -c 'import json,sys; print(next(x["version"] for x in json.load(sys.stdin) if x["version"].startswith("v22.")))')"
  local f="node-$v-$os-$arch.tar.xz" tmp; tmp="$(mktemp -d)"
  log "installing Node $v -> ~/.local/opt"
  curl -fsSL -o "$tmp/$f" "https://nodejs.org/dist/$v/$f"
  curl -fsSL -o "$tmp/SHASUMS256.txt" "https://nodejs.org/dist/$v/SHASUMS256.txt"
  (cd "$tmp" && grep " $f\$" SHASUMS256.txt | sha256sum -c -)
  mkdir -p "$HOME/.local/opt" && tar -xJf "$tmp/$f" -C "$HOME/.local/opt"
  rm -rf "$tmp"
  log "PATH に追加する場合: export PATH=\"$HOME/.local/opt/node-$v-$os-$arch/bin:\$PATH\"（pi/pi.sh は自動検出）"
}

for a in "$@"; do
  case "$a" in
    --install-node)
      load_node
      if command -v node >/dev/null && ver_ge "$(node -v | sed 's/^v//')" "$NODE_MIN"; then
        log "node $(node -v) already installed"
      else
        install_node
      fi
      ;;
    --install-pi)
      load_node
      npm install -g "$PI_PKG@$PI_VERSION"
      ;;
  esac
done

# ---- 前提確認
load_node
command -v python3 >/dev/null || { log "python3 が必要です"; exit 1; }
if ! command -v node >/dev/null 2>&1; then
  log "Node.js が見つかりません。'bash pi/setup.sh --install-node' を実行してください（Node >= $NODE_MIN）"
  exit 1
fi
NODE_VER="$(node -v | sed 's/^v//')"
ver_ge "$NODE_VER" "$NODE_MIN" || { log "Node $NODE_VER は古いです（>= $NODE_MIN 必要）"; exit 1; }
log "node v$NODE_VER OK"
if ! command -v pi >/dev/null 2>&1; then
  log "pi が見つかりません。'bash pi/setup.sh --install-pi' を実行してください"
  exit 1
fi
log "pi $(pi --version 2>/dev/null | head -1) OK"

# ---- .env
if [[ ! -f "$ENV_FILE" ]]; then
  cp "$REPO/pi/.env.example" "$ENV_FILE"
  log "pi/.env を作成しました。Colab に表示された COLAB_BASE_URL / COLAB_API_KEY を記入して再実行してください"
  exit 1
fi
# shellcheck disable=SC1090
set -a; . "$ENV_FILE"; set +a
: "${COLAB_MODEL:=qwen3-8b}" "${COLAB_CONTEXT_WINDOW:=32768}" "${COLAB_MAX_TOKENS:=8192}" "${COLAB_REASONING:=false}"
COLAB_BASE_URL="${COLAB_BASE_URL%/}"; COLAB_BASE_URL="${COLAB_BASE_URL%/v1}"
[[ "$COLAB_BASE_URL" == *xxxx* || -z "${COLAB_API_KEY:-}" ]] && { log "pi/.env が未記入です"; exit 1; }

# ---- 設定生成（.pi-agent/models.json, settings.json）
mkdir -p "$AGENT_DIR"
sed -e "s|__COLAB_BASE_URL__|$COLAB_BASE_URL|" \
    -e "s|__COLAB_MODEL__|$COLAB_MODEL|g" \
    -e "s|__COLAB_CONTEXT_WINDOW__|$COLAB_CONTEXT_WINDOW|" \
    -e "s|__COLAB_MAX_TOKENS__|$COLAB_MAX_TOKENS|" \
    -e "s|__COLAB_REASONING__|$COLAB_REASONING|" \
    "$REPO/pi/models.json.template" > "$AGENT_DIR/models.json"
python3 - "$AGENT_DIR/settings.json" "$COLAB_MODEL" <<'EOF'
import json, sys, pathlib
p = pathlib.Path(sys.argv[1])
s = json.loads(p.read_text()) if p.exists() else {}
s.update({"defaultProvider": "colab", "defaultModel": sys.argv[2], "defaultThinkingLevel": "off"})
p.write_text(json.dumps(s, indent=2) + "\n")
EOF
python3 -m json.tool "$AGENT_DIR/models.json" >/dev/null
log "generated $AGENT_DIR/models.json (baseUrl=$COLAB_BASE_URL/v1, model=$COLAB_MODEL)"

# ---- 疎通確認（/v1/models）
code="$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $COLAB_API_KEY" "$COLAB_BASE_URL/v1/models" || true)"
log "GET /v1/models -> HTTP $code"
[[ "$code" == "200" ]] || log "WARNING: Colab 側が起動していないか URL/キーが違います"
log "done. 起動: bash pi/pi.sh"
