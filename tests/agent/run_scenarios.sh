#!/usr/bin/env bash
# エージェント能力シナリオを Pi の JSON モードで一括実行し、tests/results/<日時>_agent_<model>/ に保存する。
#
#   bash tests/agent/run_scenarios.sh                    # 全シナリオ × 3 回
#   bash tests/agent/run_scenarios.sh --only A1,A2 --repeat 1
#   bash tests/agent/run_scenarios.sh --label q8kv       # 比較用ラベル
#
# 各シナリオは使い捨てディレクトリ（$WORK_ROOT、既定 /tmp/pi-colab-scenarios）にフィクスチャを
# コピーして実行する（bash ツールがリポジトリを触らないように）。
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
exec python3 "$REPO/tests/agent/runner.py" "$@"
