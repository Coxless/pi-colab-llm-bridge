#!/usr/bin/env python3
"""Google Drive をマウントし、モデル保存先ディレクトリを用意する。

Colab ノートブックのセルから `%run colab/scripts/00_mount_drive.py` で実行する
（google.colab.drive.mount は対話的な認可が必要なので subprocess ではなく %run で）。
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import resolve  # noqa: E402

MOUNT_POINT = "/content/drive"

try:
    from google.colab import drive  # type: ignore
except ImportError:
    sys.exit("Colab 以外の環境です。このスクリプトは Colab 上で実行してください。")

if not os.path.ismount(MOUNT_POINT):
    drive.mount(MOUNT_POINT)
else:
    print(f"already mounted: {MOUNT_POINT}")

m = resolve()
for d in (m["drive_root"], f"{m['drive_root']}/_bin", f"{m['drive_root']}/_secrets"):
    Path(d).mkdir(parents=True, exist_ok=True)
print(f"drive_root: {m['drive_root']}")
for p in sorted(Path(m["drive_root"]).iterdir()):
    print("  ", p.name)
