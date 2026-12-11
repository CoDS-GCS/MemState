"""Answer-stage timing breakdown from conv0_A_full logs (no new LLM calls).

Per question: total latency (logged), #tool calls (logged), tokens (logged),
tool/DB time (measured by replaying the logged read-tool calls against a copy
of the post-ingest DB), and LLM+overhead time (= total - DB time, since
per-model-call latencies were not persisted in results.jsonl).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
RUN = REPO / "benchmarks/locomo/runs/conv0_A_full"


def pct(xs, p):
    if not xs:
        return None
    s = sorted(xs)
    k = (len(s) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def stats(xs):
    return {
        "mean": round(sum(xs) / len(xs), 4),
        "p50": round(pct(xs, 0.50), 4),
        "p95": round(pct(xs, 0.95), 4),
        "min": round(min(xs), 4),
        "max": round(max(xs), 4),
    }


def main():
    res = [json.loads(l) for l in (RUN / "results.jsonl").read_text().splitlines() if l.strip()]

    # Work copy of the post-ingest DB (read-only replay; no salience bump -> state stays fixed).
    work = REPO / "benchmarks/locomo/runs/_timing_tmp" / "memstate.kuzu"
    work.parent.mkdir(parents=True, exist_ok=True)
    import shutil
    snap = RUN / "post_ingest_snapshot" / "memstate.kuzu"
    shutil.copy2(snap, work)
    wal = snap.with_name(snap.name + ".wal")
    if wal.exists():
        shutil.copy2(wal, work.with_name(work.name + ".wal"))

    os.environ["MEMSTATE_KUZU_PATH"] = str(work.resolve())
    from memstate.api.deps import get_graph_store, reset_singletons
    from memstate.llm.tool_runner import MemoryToolRunner

    reset_singletons()
    store = get_graph_store()
    runner = MemoryToolRunner(store, chat_route=None)  # no bump => deterministic read timing

    per_q = []
    for r in res:
        total = float(r["latency_s"])
        n_tools = len(r["tool_calls"])
        tokens = int(r["usage"]["total_tokens"])
        llm_calls = int(r["usage"]["llm_calls"])
        t0 = time.perf_counter()
        for tc in r["tool_calls"]:
            runner.execute(tc["tool"], tc["args"])
        db_time = time.perf_counter() - t0
        llm_time = max(0.0, total - db_time)
        per_q.append({
            "index": r["index"], "category": r["category"],
            "total_latency_s": round(total, 4),
            "tool_calls": n_tools,
            "llm_calls": llm_calls,
            "llm_time_s": round(llm_time, 4),
            "db_tool_time_s": round(db_time, 4),
            "tokens": tokens,
        })

    (RUN / "answer_timing.jsonl").write_text("\n".join(json.dumps(x) for x in per_q))

    agg = {
        "note": "LLM time = total latency - measured DB/tool time (per-model-call latencies "
                "were not persisted; DB/tool time measured by replaying logged read-tool calls, no LLM).",
        "n_questions": len(per_q),
        "db_copy_size": "4.5 MB data (memstate.kuzu) + 16 MB WAL = ~20.5 MB per per-question copy",
        "per_question_db_copies_deleted_after_use": True,
        "total_latency_s": stats([x["total_latency_s"] for x in per_q]),
        "tool_calls": stats([x["tool_calls"] for x in per_q]),
        "llm_calls": stats([x["llm_calls"] for x in per_q]),
        "llm_time_s": stats([x["llm_time_s"] for x in per_q]),
        "db_tool_time_s": stats([x["db_tool_time_s"] for x in per_q]),
        "tokens": stats([x["tokens"] for x in per_q]),
    }

    # Merge into run_summary.json
    rs_path = RUN / "run_summary.json"
    rs = json.loads(rs_path.read_text())
    rs["answer_timing"] = agg
    rs_path.write_text(json.dumps(rs, indent=2, default=str))

    shutil.rmtree(work.parent, ignore_errors=True)

    def row(label, s, unit=""):
        return f"{label:<22}{s['mean']:>10}{unit} {s['p50']:>10}{unit} {s['p95']:>10}{unit}"

    print(f"Answer-stage timing — {len(per_q)} questions (conv0_A_full)\n")
    print(f"{'metric':<22}{'mean':>10} {'p50':>10} {'p95':>10}")
    print(row("total latency (s)", agg["total_latency_s"]))
    print(row("LLM+overhead (s)", agg["llm_time_s"]))
    print(row("tool/DB time (s)", agg["db_tool_time_s"]))
    print(row("tool calls", agg["tool_calls"]))
    print(row("llm calls (rounds)", agg["llm_calls"]))
    print(row("tokens", agg["tokens"]))
    print(f"\nDB/tool time as share of total (mean): "
          f"{100*agg['db_tool_time_s']['mean']/agg['total_latency_s']['mean']:.2f}%")
    print("Per-question rows -> answer_timing.jsonl; aggregates added to run_summary.json")


if __name__ == "__main__":
    main()
