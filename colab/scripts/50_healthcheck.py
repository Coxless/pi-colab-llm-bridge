#!/usr/bin/env python3
"""Colab 内での自己テスト。localhost:8000 に対して tests/api を一括実行する。

    python colab/scripts/50_healthcheck.py           # localhost
    python colab/scripts/50_healthcheck.py --public  # トンネル URL 経由（外から見えるか）
"""
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import resolve  # noqa: E402

m = resolve()
env = dict(os.environ)
env["COLAB_MODEL"] = m["served_name"]
env["COLAB_API_KEY"] = Path("/content/api_key").read_text().strip()
if "--public" in sys.argv:
    env["COLAB_BASE_URL"] = Path("/content/tunnel_url").read_text().strip()
else:
    env["COLAB_BASE_URL"] = f"http://127.0.0.1:{os.environ.get('PORT', '8000')}"

# GPU / VRAM の状況もログに残す
subprocess.run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv"])
sys.exit(subprocess.run([sys.executable, str(REPO / "tests/api/run_all.py")], env=env).returncode)
