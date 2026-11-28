#!/usr/bin/env python3
"""Pi エージェント能力シナリオのランナー。

    python tests/agent/runner.py [--repeat 3] [--only A1,A3] [--label memo]

シナリオ形式（tests/agent/scenarios/*.md）:

    ---
    id: A1
    title: 単一ツール（read）
    fixture: a1_read          # tests/agent/fixtures/<name> を使い捨てディレクトリへコピー（省略可）
    tools_required: [read]    # 最低 1 回呼ばれるべきツール
    min_tool_calls: 1
    min_calls: {read: 2}      # ツールごとの最低回数（任意）
    extensions: []            # リポジトリからの相対パス。pi -e で渡す
    timeout: 600              # 1 ターンあたりの秒数
    ---
    ## Prompt
    ```text
    1 ターン目のプロンプト
    ```
    ## Prompt
    ```text
    2 ターン目（-c で同じセッションを継続）
    ```
    ## Check
    ```bash
    # 作業ディレクトリで実行。exit 0 で合格。$FINAL に最終回答テキストのファイルパス
    grep -q foo "$FINAL"
    ```

環境変数:
    PI_CMD     Pi の起動コマンド（既定: "bash <repo>/pi/pi.sh"）
    WORK_ROOT  使い捨て作業ディレクトリの親（既定: $TMPDIR/pi-colab-scenarios）
    RESULTS_ROOT 結果保存先（既定: tests/results）
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tests" / "api"))
from common import mask  # noqa: E402  (URL / API キーのマスク)

LOOP_THRESHOLD = 40  # これ以上ツールを呼んだら「ループ」とみなす


# ---------------------------------------------------------------- scenario parsing
def _parse_value(v: str):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
    if v.startswith("{") and v.endswith("}"):
        out = {}
        for part in v[1:-1].split(","):
            if ":" in part:
                k, x = part.split(":", 1)
                out[k.strip()] = int(x.strip())
        return out
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    return v.strip("'\"")


def parse_scenario(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError(f"front matter がありません: {path}")
    meta = {}
    for line in m.group(1).splitlines():
        line = line.split(" #", 1)[0].rstrip()
        if ":" in line and not line.startswith("#"):
            k, v = line.split(":", 1)
            meta[k.strip()] = _parse_value(v)
    body = m.group(2)
    prompts, check = [], ""
    for sec in re.split(r"^## ", body, flags=re.M)[1:]:
        head, _, rest = sec.partition("\n")
        block = re.search(r"```[a-z]*\n(.*?)```", rest, re.S)
        content = block.group(1) if block else rest
        if head.strip().lower().startswith("prompt"):
            prompts.append(content.strip())
        elif head.strip().lower().startswith("check"):
            check = content
    meta.setdefault("tools_required", [])
    meta.setdefault("min_tool_calls", 0)
    meta.setdefault("min_calls", {})
    meta.setdefault("extensions", [])
    meta.setdefault("timeout", 600)
    meta.update(prompts=prompts, check=check, path=str(path.relative_to(REPO)))
    return meta


# ---------------------------------------------------------------- event parsing
def parse_events(lines: list[str]) -> dict:
    tools = Counter()
    tool_errors = []
    final_text = ""
    usage = Counter()
    error_messages = []
    for line in lines:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = ev.get("type")
        if t == "tool_execution_end":
            tools[ev.get("toolName", "?")] += 1
            if ev.get("isError"):
                tool_errors.append({"tool": ev.get("toolName"), "result": str(ev.get("result"))[:300]})
        elif t == "message_end":
            msg = ev.get("message") or {}
            if msg.get("role") == "assistant":
                texts = [c.get("text", "") for c in msg.get("content", []) if isinstance(c, dict) and c.get("type") == "text"]
                if any(x.strip() for x in texts):
                    final_text = "\n".join(texts)
                u = msg.get("usage") or {}
                for k in ("input", "output", "totalTokens"):
                    if isinstance(u.get(k), (int, float)):
                        usage[k] += u[k]
                if msg.get("stopReason") == "error" or msg.get("errorMessage"):
                    error_messages.append(str(msg.get("errorMessage") or "stopReason=error"))
    return {"tools": dict(tools), "tool_calls": sum(tools.values()), "tool_errors": tool_errors,
            "final_text": final_text, "usage": dict(usage), "errors": error_messages}


def classify(run: dict, sc: dict) -> str:
    """失敗原因の分類（PLAN.md 5 章の分類に対応）。"""
    if run["passed"]:
        return ""
    err = " ".join(run["errors"] + [run.get("stderr_tail", "")]).lower()
    if run["timed_out"]:
        return "timeout"
    if any(rc != 0 for rc in run.get("returncodes", [])) and run["tool_calls"] == 0 and not run["final_text"]:
        # Pi 自体が起動できない / 即エラー終了（設定ミス・接続不可など）。stderr.txt を見る
        if re.search(r"(econnrefused|fetch failed|enotfound|502|530|tunnel)", err):
            return "tunnel_or_connection"
        return "pi_error"
    if re.search(r"(context|n_ctx|too long|exceeds|maximum context)", err):
        return "context_overflow"
    if re.search(r"(econnrefused|econnreset|fetch failed|502|503|530|1033|bad gateway|tunnel|enotfound|socket)", err):
        return "tunnel_or_connection"
    if run["tool_calls"] >= LOOP_THRESHOLD:
        return "loop"
    if run["tool_calls"] == 0 and (sc["tools_required"] or sc["min_tool_calls"]):
        return "no_tool_use"
    if any(re.search(r"(invalid|validation|parse|json|unknown tool|not found tool)", e["result"], re.I)
           for e in run["tool_errors"]):
        return "tool_call_json_error"
    if run["missing_tools"]:
        return "wrong_tool_choice"
    return "task_failed"


# ---------------------------------------------------------------- run
def run_once(sc: dict, run_dir: Path, pi_cmd: list[str], work_root: Path) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f"{sc['id']}_", dir=work_root))
    if sc.get("fixture"):
        shutil.copytree(HERE / "fixtures" / sc["fixture"], work, dirs_exist_ok=True)
    sessions = run_dir / "sessions"
    ext_args = []
    for e in sc["extensions"]:
        ext_args += ["-e", str(REPO / e)]
    all_lines: list[str] = []
    stderr_all = ""
    timed_out = False
    returncodes: list[int] = []
    t0 = time.time()
    for i, prompt in enumerate(sc["prompts"]):
        cmd = pi_cmd + ["--mode", "json", "--session-dir", str(sessions), "-na", "-nc", *ext_args]
        if i > 0:
            cmd.append("-c")
        cmd.append(prompt)
        try:
            # stdin を閉じる: 非 TTY の stdin があると Pi はパイプ入力を待ち続ける（実測）
            p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=sc["timeout"],
                               stdin=subprocess.DEVNULL)
            out, err = p.stdout, p.stderr
            returncodes.append(p.returncode)
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
            err = (e.stderr or b"").decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
            timed_out = True
        (run_dir / f"events_turn{i + 1}.jsonl").write_text(mask(out), encoding="utf-8")
        all_lines += out.splitlines()
        stderr_all += err
        if timed_out:
            break
    duration = time.time() - t0
    ev = parse_events(all_lines)
    final = run_dir / "final.txt"
    final.write_text(ev["final_text"], encoding="utf-8")
    (run_dir / "stderr.txt").write_text(mask(stderr_all), encoding="utf-8")

    check_ok, check_log = False, ""
    if not timed_out:
        env = dict(os.environ, FINAL=str(final), REPO=str(REPO))
        cp = subprocess.run(["bash", "-c", "set -e\n" + sc["check"]], cwd=work, env=env,
                            capture_output=True, text=True, timeout=120)
        check_ok = cp.returncode == 0
        check_log = cp.stdout + cp.stderr
    (run_dir / "check.log").write_text(check_log, encoding="utf-8")

    missing = [t for t in sc["tools_required"] if ev["tools"].get(t, 0) < 1]
    missing += [f"{t}>={n}" for t, n in sc["min_calls"].items() if ev["tools"].get(t, 0) < n]
    enough_calls = ev["tool_calls"] >= sc["min_tool_calls"]
    passed = check_ok and not missing and enough_calls and not timed_out

    # 作業ディレクトリの最終状態を保存（記事用。小さいファイルのみ）
    snap = run_dir / "workdir_final"
    shutil.copytree(work, snap, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"),
                    dirs_exist_ok=True)
    shutil.rmtree(work, ignore_errors=True)

    run = {"passed": passed, "check_ok": check_ok, "missing_tools": missing, "duration_s": round(duration, 1),
           "timed_out": timed_out, "returncodes": returncodes, "stderr_tail": mask(stderr_all[-500:]), **ev}
    run["failure"] = classify(run, sc)
    (run_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    return run


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=int(os.environ.get("REPEAT", 3)))
    ap.add_argument("--only", default="")
    ap.add_argument("--label", default=os.environ.get("LABEL", ""))
    a = ap.parse_args()

    pi_cmd = shlex.split(os.environ.get("PI_CMD", f"bash {REPO / 'pi' / 'pi.sh'}"))
    # 相対パスの引数はリポジトリ基準で解決（Pi は作業ディレクトリで実行されるため）
    pi_cmd = [str(REPO / x) if not x.startswith("/") and (REPO / x).exists() else x for x in pi_cmd]
    work_root = Path(os.environ.get("WORK_ROOT", Path(tempfile.gettempdir()) / "pi-colab-scenarios"))
    work_root.mkdir(parents=True, exist_ok=True)
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    scenarios = [parse_scenario(p) for p in sorted((HERE / "scenarios").glob("*.md"))]
    scenarios = [s for s in scenarios if not only or s["id"] in only]

    model = os.environ.get("COLAB_MODEL", "")
    if not model and (REPO / "pi" / ".env").exists():
        mm = re.search(r"^COLAB_MODEL=(.+)$", (REPO / "pi" / ".env").read_text(), re.M)
        model = mm.group(1).strip() if mm else ""
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    name = "_".join(x for x in (stamp, "agent", model or "model", a.label) if x)
    out = Path(os.environ.get("RESULTS_ROOT", REPO / "tests" / "results")) / name
    out.mkdir(parents=True, exist_ok=True)
    print(f"results: {out}")

    rows = []
    for sc in scenarios:
        runs = []
        for k in range(a.repeat):
            print(f"[{sc['id']}] run {k + 1}/{a.repeat} ...", end=" ", flush=True)
            r = run_once(sc, out / sc["id"] / f"run{k + 1}", pi_cmd, work_root)
            runs.append(r)
            print(("PASS" if r["passed"] else f"FAIL({r['failure']})")
                  + f" tools={r['tools']} {r['duration_s']}s", flush=True)
        rows.append((sc, runs))

    lines = [f"# Agent scenario results {stamp}", "",
             f"- model: {model or '?'}", f"- repeat: {a.repeat}", f"- label: {a.label or '-'}", "",
             "| # | シナリオ | 成功 | 判定 | 平均ツール回数 | 平均秒 | 失敗分類 |", "|---|---|---|---|---|---|---|"]
    passed_all = True
    for sc, runs in rows:
        n_ok = sum(r["passed"] for r in runs)
        stable = n_ok * 3 >= 2 * len(runs)  # 3 回中 2 回以上
        passed_all &= stable
        fails = Counter(r["failure"] for r in runs if r["failure"])
        avg_calls = sum(r["tool_calls"] for r in runs) / len(runs)
        avg_s = sum(r["duration_s"] for r in runs) / len(runs)
        lines.append(f"| {sc['id']} | {sc['title']} | {n_ok}/{len(runs)} | {'OK' if stable else 'NG'} | "
                     f"{avg_calls:.1f} | {avg_s:.0f} | {', '.join(f'{k}×{v}' for k, v in fails.items()) or '-'} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if passed_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
