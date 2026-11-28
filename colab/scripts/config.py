#!/usr/bin/env python3
"""colab/config/models.yaml を読む小さなヘルパ。

    python config.py --shell [MODEL_KEY]   # シェル用 export 文を出力（eval して使う）
    python config.py --json  [MODEL_KEY]   # JSON で出力

MODEL_KEY を省略すると環境変数 MODEL_KEY、無ければ default_model を使う。
"""
from __future__ import annotations

import json
import os
import shlex
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "models.yaml"


def _load_yaml(path: Path) -> dict:
    try:
        import yaml  # Colab には PyYAML が入っている
    except ImportError:  # pragma: no cover
        sys.exit("PyYAML が必要です: pip install pyyaml")
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve(model_key: str | None = None) -> dict:
    cfg = _load_yaml(CONFIG_PATH)
    key = model_key or os.environ.get("MODEL_KEY") or cfg["default_model"]
    if key not in cfg["models"]:
        sys.exit(f"unknown model key: {key} (choices: {', '.join(cfg['models'])})")
    m = dict(cfg["models"][key])
    drive_root = os.environ.get("DRIVE_ROOT", cfg["drive_root"])
    m["key"] = key
    m["drive_root"] = drive_root
    m["model_dir"] = f"{drive_root}/{key}"
    m["served_name"] = m.get("served_name", key)
    if m["backend"] == "llama.cpp":
        m["model_path"] = f"{m['model_dir']}/{m['file']}"
    else:
        m["model_path"] = m["model_dir"]
    lc = cfg["llama_cpp"]
    m["llama_release"] = lc["release"]
    m["llama_asset"] = f"llama-{lc['release']}-{lc['asset_suffix']}"
    return m


def main() -> None:
    args = sys.argv[1:]
    mode = "--shell"
    if args and args[0].startswith("--"):
        mode = args.pop(0)
    m = resolve(args[0] if args else None)
    if mode == "--json":
        print(json.dumps(m, ensure_ascii=False, indent=2))
        return
    # 環境変数 THINKING=1/0 で models.yaml の thinking を上書き（サーバ再起動だけで比較できるように）
    if os.environ.get("THINKING") in ("0", "1"):
        m["thinking"] = os.environ["THINKING"] == "1"
    sampling = m.get("sampling_thinking", m.get("sampling", "")) if m.get("thinking") else m.get("sampling", "")
    mapping = {
        "MODEL_KEY": m["key"],
        "BACKEND": m["backend"],
        "DRIVE_ROOT": m["drive_root"],
        "MODEL_DIR": m["model_dir"],
        "MODEL_PATH": m["model_path"],
        "MODEL_REPO": m["repo"],
        "SERVED_NAME": m["served_name"],
        "CTX": str(m.get("ctx", 32768)),
        "THINKING": "1" if m.get("thinking") else "0",
        "SAMPLING_ARGS": sampling,
        "EXTRA_ARGS": m.get("extra_args", ""),
        "LLAMA_RELEASE": m["llama_release"],
        "LLAMA_ASSET": m["llama_asset"],
    }
    for k, v in mapping.items():
        print(f"export {k}={shlex.quote(str(v))}")


if __name__ == "__main__":
    main()
