#!/usr/bin/env python3
"""API 直叩きテストを一括実行し、結果を tests/results/<日時>_api/ に保存する。

    python tests/api/run_all.py            # ローカル → トンネル経由
    COLAB_BASE_URL=http://127.0.0.1:8000 python tests/api/run_all.py   # Colab 内
"""
import datetime as dt
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as c  # noqa: E402


def main() -> int:
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    import os
    root = Path(os.environ.get("RESULTS_ROOT", c.REPO_ROOT / "tests" / "results"))
    out_dir = root / f"{stamp}_api_{c.MODEL}"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in ("test_chat", "test_streaming", "test_tool_calls"):
        cmd = [sys.executable, str(HERE / f"{name}.py")]
        if name == "test_streaming":
            cmd += ["--json", str(out_dir / "latency.json")]
        print(f"\n### {name}")
        p = subprocess.run(cmd, capture_output=True, text=True)
        log = c.mask(p.stdout + p.stderr)
        print(log)
        (out_dir / f"{name}.log").write_text(log, encoding="utf-8")
        rows.append((name, p.returncode == 0))
    summary = [f"# API test summary {stamp}", "", f"- base: {c.mask(c.BASE_URL)}", f"- model: {c.MODEL}", "",
               "| test | result |", "|---|---|"]
    summary += [f"| {n} | {'PASS' if ok else 'FAIL'} |" for n, ok in rows]
    (out_dir / "summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(f"\nsaved: {out_dir}")
    return 0 if all(ok for _, ok in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
