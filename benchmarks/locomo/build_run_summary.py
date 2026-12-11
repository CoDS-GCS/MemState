"""Build the final run summary from a completed run's artifacts (no LLM calls).

Usage: build_run_summary.py <run_id>
Reads runs/<run_id>/{ingest_summary.json, answer_summary.json, memory_dump.json,
ingest_log.jsonl, results.jsonl} and writes RUN_SUMMARY.md + run_summary.json.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

CHATTER = ("greeting", "question", "comment", "statement", "remark", "farewell",
           "reply", "response", "acknowledg", "closing", "pleasantr", "banter",
           "supportive_comment", "last_message")


def is_chatter(name: str) -> bool:
    return any(c in name.lower() for c in CHATTER)


def classify_fields(dump):
    facts = chat = hist = 0
    per_topic = []
    rels = 0
    for t in dump["topics"]:
        tf = tc = th = 0
        for fn, f in (t.get("fields") or {}).items():
            h = len(f.get("history") or [])
            th += h
            if is_chatter(fn):
                tc += 1
            else:
                tf += 1
        rels += len(t.get("relationships_out") or [])
        facts += tf
        chat += tc
        hist += th
        per_topic.append({"title": t["title"], "facts": tf, "chatter": tc,
                          "fields": tf + tc, "history_entries": th})
    return {"real_facts": facts, "chatter": chat, "fields_total": facts + chat,
            "field_history_entries": hist, "relationships": rels, "per_topic": per_topic}


def hhmmss(sec):
    sec = int(sec)
    return f"{sec//3600}h{(sec%3600)//60:02d}m{sec%60:02d}s"


def main():
    run_id = sys.argv[1]
    d = (REPO / "benchmarks/locomo/runs" / run_id).resolve()
    ing = json.loads((d / "ingest_summary.json").read_text())
    ans = json.loads((d / "answer_summary.json").read_text())
    dump = json.loads((d / "memory_dump.json").read_text())
    cfg = json.loads((d / "config.json").read_text())
    ing_log = [json.loads(l) for l in (d / "ingest_log.jsonl").read_text().splitlines() if l.strip()]
    res = [json.loads(l) for l in (d / "results.jsonl").read_text().splitlines() if l.strip()]

    fields = classify_fields(dump)
    ing_time = sum(x["latency_s"] for x in ing_log)
    ans_time = sum(x["latency_s"] for x in res)
    ing_u = ing["usage_totals"]
    ans_u = ans["usage_totals"]
    cost = ans.get("cost_estimate_usd", {})

    cat_counts = ans.get("questions_per_category", {})
    ing_cap = sum(1 for x in ing_log if x.get("hit_tool_round_cap"))
    ans_cap = sum(1 for x in res if x.get("hit_tool_round_cap"))

    summary = {
        "run_id": run_id,
        "feeding_mode": ing.get("feeding_mode"),
        "reference_date": ans.get("reference_date"),
        "questions_total": len(res),
        "questions_per_category": cat_counts,
        "topics": dump["topic_count"],
        "fields": fields,
        "ingest": {
            "chunks": ing.get("n_chunks"),
            "tool_census": ing.get("ingest_tool_census"),
            "tokens": ing_u,
            "time": hhmmss(ing_time),
            "time_seconds": round(ing_time, 1),
            "hit_tool_round_cap": ing_cap,
            "cost_usd_openrouter": ing_u.get("upstream_cost_usd"),
        },
        "answer": {
            "model": ans.get("model"),
            "tool_census": ans.get("answer_tool_census"),
            "tokens": ans_u,
            "time": hhmmss(ans_time),
            "time_seconds": round(ans_time, 1),
            "hit_tool_round_cap": ans_cap,
            "cost_estimate_usd": cost,
        },
        "total_time": hhmmss(ing_time + ans_time),
        "total_cost_usd_est": round((ing_u.get("upstream_cost_usd") or 0) + (cost.get("total_usd") or 0), 4),
        "v1_query_probe_nonempty": sum(1 for r in res if (r.get("v1_query_probe") or {}).get("n_candidates")),
        "versions": cfg.get("versions"),
    }
    (d / "run_summary.json").write_text(json.dumps(summary, indent=2, default=str))

    L = []
    L.append(f"# Run summary — {run_id} (MemState LoCoMo conv 0 baseline, mode {ing.get('feeding_mode')})")
    L.append("")
    L.append("Unmodified MemState behaviour. Ingest = gpt-oss-120b via OpenRouter; "
             "answer = gpt-5 via OpenAI. No judge.")
    L.append("")
    L.append(f"- **Questions:** {len(res)} total — by category "
             + ", ".join(f"cat{k}:{v}" for k, v in sorted(cat_counts.items(), key=lambda x: int(x[0]))))
    L.append(f"- **Reference date (answer):** {ans.get('reference_date')}")
    L.append(f"- **Topics:** {dump['topic_count']}")
    L.append(f"- **Fields:** {fields['fields_total']} = {fields['real_facts']} real facts "
             f"+ {fields['chatter']} chatter")
    L.append(f"- **Field history entries:** {fields['field_history_entries']}")
    L.append(f"- **Relationships (RELATED edges):** {fields['relationships']}")
    L.append(f"- **/v1/query probe non-empty:** {summary['v1_query_probe_nonempty']}/{len(res)} "
             "(chat-ingested topics carry no embeddings)")
    L.append("")
    L.append("## Per-topic facts vs chatter")
    L.append("| topic | facts | chatter | fields | history |")
    L.append("|---|---|---|---|---|")
    for t in fields["per_topic"]:
        L.append(f"| {t['title']} | {t['facts']} | {t['chatter']} | {t['fields']} | {t['history_entries']} |")
    L.append("")
    L.append("## Tool-call census")
    L.append("| stage | census |")
    L.append("|---|---|")
    L.append(f"| ingest | {ing.get('ingest_tool_census')} |")
    L.append(f"| answer | {ans.get('answer_tool_census')} |")
    L.append("")
    L.append("## Tokens, time, cost")
    L.append("| stage | llm_calls | prompt_tok | completion_tok | total_tok | time | cost USD |")
    L.append("|---|---|---|---|---|---|---|")
    L.append(f"| ingest | {ing_u.get('llm_calls')} | {ing_u.get('prompt_tokens')} | "
             f"{ing_u.get('completion_tokens')} | {ing_u.get('total_tokens')} | {hhmmss(ing_time)} | "
             f"{ing_u.get('upstream_cost_usd')} (OpenRouter actual) |")
    L.append(f"| answer | {ans_u.get('llm_calls')} | {ans_u.get('prompt_tokens')} | "
             f"{ans_u.get('completion_tokens')} | {ans_u.get('total_tokens')} | {hhmmss(ans_time)} | "
             f"{cost.get('total_usd')} (gpt-5 est) |")
    L.append("")
    L.append(f"- **Total time (sum of call latencies):** {hhmmss(ing_time + ans_time)}")
    L.append(f"- **Total cost (est):** ${summary['total_cost_usd_est']}")
    L.append(f"- **Ingest tool-round-cap hits:** {ing_cap} · **Answer cap hits:** {ans_cap}")
    L.append("")
    L.append("_No judge/accuracy in this run — predictions are in results.jsonl for later scoring._")
    (d / "RUN_SUMMARY.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
