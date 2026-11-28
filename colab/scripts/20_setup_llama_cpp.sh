#!/usr/bin/env bash
# llama.cpp (llama-server) を用意する。冪等。
#
# 優先順位:
#   1. /content/llama/bin/llama-server が既にある → 何もしない
#   2. Drive キャッシュ (<drive_root>/_bin/<asset>) がある → 展開
#   3. GitHub Releases の公式 CUDA プレビルドを取得 → Drive にキャッシュ → 展開
#   4. (BUILD_FROM_SOURCE=1 または 3 が失敗/GPU を認識しない) → ソースから CUDA ビルドし Drive にキャッシュ
#
# 使い方: bash colab/scripts/20_setup_llama_cpp.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
eval "$(python3 "$HERE/config.py" --shell)"

INSTALL_DIR=/content/llama
BIN="$INSTALL_DIR/bin/llama-server"
CACHE_DIR="$DRIVE_ROOT/_bin"
PREBUILT_CACHE="$CACHE_DIR/$LLAMA_ASSET"
SRC_CACHE="$CACHE_DIR/llama-$LLAMA_RELEASE-src-build-cuda.tar.gz"
URL="https://github.com/ggml-org/llama.cpp/releases/download/$LLAMA_RELEASE/$LLAMA_ASSET"
mkdir -p "$CACHE_DIR"
export LD_LIBRARY_PATH="$INSTALL_DIR/bin:${LD_LIBRARY_PATH:-}"

log() { echo "[20_setup] $*"; }

# 0. GPU ランタイムか（CPU ランタイムだとプレビルドは "(none)"、ソースビルドは "CUDA Toolkit not found" で失敗する）
if ! command -v nvidia-smi >/dev/null 2>&1 || ! nvidia-smi -L >/dev/null 2>&1; then
  log "ERROR: GPU が見えません（nvidia-smi が無い / 失敗）。"
  log "       Colab メニュー「ランタイム → ランタイムのタイプを変更 → T4 GPU」にして、セル 0 から再実行してください。"
  log "       （GPU 枠が無い場合は T4 を選べない・接続時に CPU になることがあります）"
  exit 2
fi
log "GPU: $(nvidia-smi -L | head -1)"
# ソースビルド用: Colab の CUDA Toolkit は /usr/local/cuda にあるが PATH に無いことがある
if [[ -x /usr/local/cuda/bin/nvcc ]]; then
  export PATH="/usr/local/cuda/bin:$PATH" CUDACXX=/usr/local/cuda/bin/nvcc
fi

gpu_ok() {
  # llama-server が CUDA デバイスを認識しているか
  "$BIN" --list-devices 2>&1 | tee /tmp/llama_devices.txt | grep -qi "cuda"
}

extract_prebuilt() {
  rm -rf "$INSTALL_DIR" && mkdir -p "$INSTALL_DIR/bin"
  local tmp; tmp="$(mktemp -d)"
  tar -xzf "$1" -C "$tmp"
  # アーカイブ内のレイアウト（build/bin/ や llama-bXXXX/ 等）に依存しないよう、llama-server の場所を探す
  local found; found="$(find "$tmp" -type f -name llama-server | head -1)"
  [[ -n "$found" ]] || { log "llama-server not found in archive"; return 1; }
  cp -a "$(dirname "$found")"/. "$INSTALL_DIR/bin/"
  rm -rf "$tmp"
  chmod +x "$INSTALL_DIR/bin/"* || true
}

build_from_source() {
  local t0=$SECONDS
  log "building llama.cpp $LLAMA_RELEASE from source with CUDA (初回は 10〜20 分程度)"
  rm -rf /content/llama-src
  git clone --depth 1 --branch "$LLAMA_RELEASE" https://github.com/ggml-org/llama.cpp /content/llama-src
  # T4=sm75, L4=sm89, A100=sm80
  cmake -S /content/llama-src -B /content/llama-src/build \
    -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="75;80;89" -DLLAMA_CURL=OFF \
    -DCMAKE_BUILD_TYPE=Release > /tmp/llama_cmake.log
  cmake --build /content/llama-src/build --config Release -j"$(nproc)" --target llama-server llama-cli > /tmp/llama_build.log
  rm -rf "$INSTALL_DIR" && mkdir -p "$INSTALL_DIR/bin"
  cp -a /content/llama-src/build/bin/. "$INSTALL_DIR/bin/"
  tar -czf "$SRC_CACHE" -C "$INSTALL_DIR" bin
  log "build done in $((SECONDS - t0))s, cached to $SRC_CACHE"
}

t0=$SECONDS
if [[ -x "$BIN" ]] && gpu_ok; then
  log "already installed: $BIN"
elif [[ "${BUILD_FROM_SOURCE:-0}" != "1" && -f "$SRC_CACHE" ]]; then
  log "restore source-build cache: $SRC_CACHE"
  rm -rf "$INSTALL_DIR" && mkdir -p "$INSTALL_DIR" && tar -xzf "$SRC_CACHE" -C "$INSTALL_DIR"
elif [[ "${BUILD_FROM_SOURCE:-0}" != "1" ]]; then
  if [[ ! -f "$PREBUILT_CACHE" ]]; then
    log "download prebuilt: $URL"
    curl -fL --retry 3 -o "/content/$LLAMA_ASSET" "$URL"
    cp "/content/$LLAMA_ASSET" "$PREBUILT_CACHE"
  else
    log "restore prebuilt cache: $PREBUILT_CACHE"
  fi
  extract_prebuilt "$PREBUILT_CACHE"
  if ! gpu_ok; then
    # Colab の CUDA ランタイムと合わない場合、公式の cudart 同梱アーカイブを重ねて再試行
    CUDART="cudart-$LLAMA_ASSET"
    log "CUDA not detected; trying bundled runtime $CUDART"
    if [[ ! -f "$CACHE_DIR/$CUDART" ]]; then
      curl -fL --retry 3 -o "/content/$CUDART" \
        "https://github.com/ggml-org/llama.cpp/releases/download/$LLAMA_RELEASE/$CUDART" \
        && cp "/content/$CUDART" "$CACHE_DIR/$CUDART" || true
    fi
    if [[ -f "$CACHE_DIR/$CUDART" ]]; then
      tmp="$(mktemp -d)"; tar -xzf "$CACHE_DIR/$CUDART" -C "$tmp"
      find "$tmp" -name '*.so*' -exec cp -a {} "$INSTALL_DIR/bin/" \;
      rm -rf "$tmp"
    fi
  fi
  if ! gpu_ok; then
    log "prebuilt binary does not see CUDA device:"; cat /tmp/llama_devices.txt || true
    # 共有ライブラリの解決失敗が原因かを表示（libcuda.so.1 / libcublas 等）
    for so in "$INSTALL_DIR"/bin/libggml-cuda*.so*; do
      [[ -e "$so" ]] && { log "ldd $(basename "$so") (not found のみ):"; ldd "$so" | grep "not found" || echo "  (なし)"; }
    done
    command -v nvcc >/dev/null || { log "ERROR: nvcc が無いためソースビルドもできません（/usr/local/cuda を確認）"; exit 3; }
    log "falling back to source build"
    build_from_source
  fi
else
  build_from_source
fi

"$BIN" --version 2>&1 | head -3
gpu_ok && log "CUDA device OK" || { log "WARNING: CUDA device not detected"; cat /tmp/llama_devices.txt; }
log "setup took $((SECONDS - t0))s"
