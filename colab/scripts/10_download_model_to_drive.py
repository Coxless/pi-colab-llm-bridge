#!/usr/bin/env python3
"""（初回のみ）Hugging Face からモデルを Google Drive に保存する。

    python 10_download_model_to_drive.py [MODEL_KEY] [--verify]

- llama.cpp 用: GGUF 単一ファイルを hf_hub_download で <drive_root>/<key>/ に保存
- vLLM 用    : snapshot_download でリポジトリごと保存
- 既に存在しサイズが一致すればスキップ。--verify で sha256 も確認（5GB で数十秒〜数分）
- HF トークンが必要なゲート付きモデルは環境変数 HF_TOKEN を設定しておく
"""
from __future__ import annotations

import hashlib
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import resolve  # noqa: E402


def sha256sum(path: Path, chunk: int = 16 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def download_gguf(m: dict, verify: bool) -> None:
    from huggingface_hub import hf_hub_download

    dest_dir = Path(m["model_dir"])
    dest = dest_dir / m["file"]
    dest_dir.mkdir(parents=True, exist_ok=True)

    if dest.exists() and dest.stat().st_size == m.get("size", dest.stat().st_size):
        print(f"[skip] already on Drive: {dest} ({dest.stat().st_size / 1e9:.2f} GB)")
    else:
        # Drive に直接書き込むと遅く途中失敗もしやすいので、/content に落としてからコピーする
        tmp_dir = Path("/content/hf_tmp")
        t0 = time.time()
        print(f"[download] start {m['repo']}/{m['file']} ({m.get('size', 0) / 1e9:.1f} GB) -> {tmp_dir}", flush=True)
        local = hf_hub_download(repo_id=m["repo"], filename=m["file"], local_dir=str(tmp_dir))
        t1 = time.time()
        print(f"[download] {m['repo']}/{m['file']} in {t1 - t0:.0f}s", flush=True)
        print(f"[copy->drive] start (Drive への書き込みは数分〜十数分かかる) -> {dest}.partial", flush=True)
        shutil.copyfile(local, str(dest) + ".partial")
        Path(str(dest) + ".partial").rename(dest)
        print(f"[copy->drive] {dest} in {time.time() - t1:.0f}s")
        shutil.rmtree(tmp_dir, ignore_errors=True)

    if verify and m.get("sha256"):
        t0 = time.time()
        got = sha256sum(dest)
        ok = got == m["sha256"]
        print(f"[sha256] {'OK' if ok else 'MISMATCH'} ({time.time() - t0:.0f}s) {got}")
        if not ok:
            sys.exit(1)


def download_snapshot(m: dict) -> None:
    from huggingface_hub import snapshot_download

    dest = Path(m["model_dir"])
    if (dest / "config.json").exists():
        print(f"[skip] already on Drive: {dest}")
        return
    t0 = time.time()
    snapshot_download(repo_id=m["repo"], local_dir=str(dest))
    print(f"[download] {m['repo']} -> {dest} in {time.time() - t0:.0f}s")


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    verify = "--verify" in sys.argv
    m = resolve(args[0] if args else None)
    if not Path("/content/drive/MyDrive").exists() and m["drive_root"].startswith("/content/drive"):
        sys.exit("Drive がマウントされていません。先に 00_mount_drive.py を実行してください。")
    if m["backend"] == "llama.cpp":
        download_gguf(m, verify)
    else:
        download_snapshot(m)


if __name__ == "__main__":
    main()
