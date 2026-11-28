#!/usr/bin/env python3
"""SSE ストリーミングのテスト + TTFT / tokens/s 計測。

    python tests/api/test_streaming.py [--json OUT.json]
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as c  # noqa: E402


def measure(prompt: str, max_tokens: int = 256) -> dict:
    t0 = time.perf_counter()
    ttft = None
    chunks = 0
    text = ""
    usage = {}
    finish = None
    for ev in c.chat_stream([{"role": "user", "content": prompt}], max_tokens=max_tokens):
        if ev.get("usage"):
            usage = ev["usage"]
        for ch in ev.get("choices", []):
            delta = ch.get("delta", {})
            piece = delta.get("content") or ""
            if piece:
                if ttft is None:
                    ttft = time.perf_counter() - t0
                chunks += 1
                text += piece
            if ch.get("finish_reason"):
                finish = ch["finish_reason"]
    total = time.perf_counter() - t0
    gen_tokens = usage.get("completion_tokens") or chunks
    decode_time = max(total - (ttft or 0), 1e-6)
    return {
        "ttft_s": round(ttft or -1, 3),
        "total_s": round(total, 3),
        "chunks": chunks,
        "completion_tokens": gen_tokens,
        "prompt_tokens": usage.get("prompt_tokens"),
        "tokens_per_s": round(gen_tokens / decode_time, 1),
        "finish_reason": finish,
        "usage_in_stream": bool(usage),
        "text_head": text[:80],
    }


def main() -> None:
    r = c.Results("test_streaming")
    out = None
    if "--json" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--json") + 1])

    runs = []
    for i in range(3):
        m = measure("Count from 1 to 40 separated by spaces.", max_tokens=200)
        runs.append(m)
        print(f"  run{i}: {m}")
    first = runs[0]
    r.check("複数チャンクで届く（ストリーミングになっている）", first["chunks"] > 3, f"chunks={first['chunks']}")
    r.check("finish_reason が返る", first["finish_reason"] in ("stop", "length"), str(first["finish_reason"]))
    r.check("stream_options.include_usage で usage が返る", first["usage_in_stream"],
            "False なら Pi の compat.supportsUsageInStreaming=false を検討")
    ttfts = sorted(x["ttft_s"] for x in runs)
    tps = sorted(x["tokens_per_s"] for x in runs)
    summary = {"ttft_median_s": ttfts[1], "tokens_per_s_median": tps[1], "runs": runs}
    print(f"  TTFT median={ttfts[1]}s  tokens/s median={tps[1]}")
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(c.mask(json.dumps(summary, ensure_ascii=False, indent=2)))
    r.exit()


if __name__ == "__main__":
    main()
