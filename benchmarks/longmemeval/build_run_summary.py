"""Run summary for a LongMemEval run from recorded files (no LLM). Usage: build_run_summary.py <run_id>"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]


def main():
    run_id = sys.argv[1]
    cfg = yaml.safe_load((REPO / "benchmarks/longmemeval/config.yaml").read_text())
    d = (REPO / cfg["runs_dir"] / run_id).resolve()
    results = [json.loads(l) for l in (d / "results.jsonl").read_text().splitlines() if l.strip()] \
        if (d / "results.jsonl").exists() else []
    judged = {j["question_id"]: j for j in
              (json.loads(l) for l in (d / "judged.jsonl").read_text().splitlines() if l.strip())} \
        if (d / "judged.jsonl").exists() else {}

    ing_census, ans_census = {}, {}
    ing_cost = 0.0
    ing_tok = ans_tok = 0
    ing_time = ans_time = 0.0
    n_chunks = 0
    cap_q = 0
    for df in sorted(d.glob("q_*/ingest_done.json")):
        o = json.loads(df.read_text())
        n_chunks += o.get("n_chunks", 0)
        cap_q += int(o.get("cap_ratio", 0) > cfg.get("cap_ratio_stop", 0.2))
        for k, v in (o.get("ingest_tool_census") or {}).items():
            ing_census[k] = ing_census.get(k, 0) + v
        ut = o.get("usage_totals", {})
        ing_cost += ut.get("upstream_cost_usd") or 0
        ing_tok += ut.get("total_tokens") or 0
    for il in sorted(d.glob("q_*/ingest_log.jsonl")):
        for line in il.read_text().splitlines():
            if line.strip():
                ing_time += json.loads(line).get("latency_s", 0) or 0
    for r in results:
        ans_time += r.get("latency_s", 0) or 0
        ans_tok += r.get("usage", {}).get("total_tokens", 0) or 0
        for tc in r.get("tool_calls", []):
            ans_census[tc["tool"]] = ans_census.get(tc["tool"], 0) + 1
    ans_in = sum(r.get("usage", {}).get("prompt_tokens", 0) or 0 for r in results)
    ans_out = sum(r.get("usage", {}).get("completion_tokens", 0) or 0 for r in results)
    p = cfg.get("pricing", {}).get(cfg["answer"]["model"], {"input": 0, "output": 0})
    ans_cost = round(ans_in / 1e6 * p["input"] + ans_out / 1e6 * p["output"], 4)

    by_type = {}
    overall_c = 0
    for r in results:
        j = judged.get(r["question_id"])
        sc = int(j["score"]) if j else 0
        overall_c += sc
        by_type.setdefault(r["question_type"], [0, 0])
        by_type[r["question_type"]][0] += sc
        by_type[r["question_type"]][1] += 1

    summary = {
        "run_id": run_id, "variant": "LongMemEval-S", "n_questions": len(results),
        "accuracy_overall": (round(100 * overall_c / len(results), 2) if results and judged else "NOT RECORDED"),
        "accuracy_by_type": {t: {"correct": c, "total": n, "accuracy": round(100 * c / n, 2)}
                             for t, (c, n) in by_type.items()} if judged else "NOT RECORDED",
        "ingest": {"n_chunks": n_chunks, "questions_over_cap_ratio": cap_q,
                   "tool_census": dict(sorted(ing_census.items(), key=lambda x: -x[1])),
                   "total_tokens": ing_tok, "time_s": round(ing_time, 1),
                   "cost_usd_openrouter": round(ing_cost, 4)},
        "answer": {"tool_census": dict(sorted(ans_census.items(), key=lambda x: -x[1])),
                   "total_tokens": ans_tok, "time_s": round(ans_time, 1),
                   "cost_est_usd": ans_cost},
        "mem0_lme_C_overall_accuracy_top200": 98.33,
    }
    (d / "run_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
