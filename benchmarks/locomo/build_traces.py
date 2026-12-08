"""Failure analysis for conv0_A_full from RECORDED fields only (no LLM, no reconstruction).

Sources (all physically in the run folder except the LoCoMo turn text, which is the
authoritative input dataset keyed by the recorded dia_id):
  results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json, config.json(data_path).
Writes traces/all_questions.json and traces/failures.md. All labels are PROPOSED.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = REPO / "benchmarks/locomo/runs/conv0_A_full"
TR = RUN / "traces"

READ_VALUE_TOOLS = {"memory_get_field", "memory_get_field_history", "memory_get_topic"}


def load_jsonl(p):
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def main():
    TR.mkdir(exist_ok=True)
    results = {r["index"]: r for r in load_jsonl(RUN / "results.jsonl")}
    judged = {j["index"]: j for j in load_jsonl(RUN / "judged.jsonl")}
    emap = {q["index"]: q for q in json.loads((RUN / "evidence_map.json").read_text())["questions"]}
    dump = json.loads((RUN / "memory_dump.json").read_text())
    cfg = json.loads((RUN / "config.json").read_text())["config_yaml"]

    # version_id -> (topic_title, field, position, history_len); topic_id -> title; (tid,field)->current value
    vid_index, tid2title = {}, {}
    field_current = {}
    for t in dump["topics"]:
        tid2title[t["id"]] = t["title"]
        for fname, f in (t.get("fields") or {}).items():
            hist = f.get("history") or []
            field_current[(t["id"], fname)] = f.get("value")
            for pos, h in enumerate(hist):  # newest-first; pos 0 == current
                vid_index[h.get("id")] = (t["title"], fname, pos, len(hist))

    # dia_id -> LoCoMo turn text (authoritative input, keyed by recorded dia_id)
    conv = json.loads(Path(cfg["data_path"]).read_text())[cfg["conv_idx"]]["conversation"]
    dia_text = {}
    for k, v in conv.items():
        if re.fullmatch(r"session_\d+", k) and isinstance(v, list):
            for turn in v:
                if turn.get("dia_id"):
                    dia_text[turn["dia_id"]] = f'{turn.get("speaker")}: {turn.get("text")}'

    entries = []
    for idx in sorted(results):
        r, j, em = results[idx], judged[idx], emap[idx]
        # evidence writes (append_field) -> store location; collect evidence (topic,field)
        ev_detail = []
        ev_fields = set()  # (topic_id, field_name)
        for ed in em.get("evidence_detail", []):
            writes = []
            for w in ed.get("write_tool_calls", []):
                loc = None
                if w["tool"] == "memory_append_field":
                    tid = w["args"].get("topic_id")
                    fn = w["args"].get("field_name")
                    ev_fields.add((tid, fn))
                    vid = (w.get("result") or {}).get("version_id")
                    if vid in vid_index:
                        tt, ff, pos, n = vid_index[vid]
                        loc = {"version_id": vid, "topic": tt, "field": ff,
                               "history_position": pos, "history_len": n,
                               "is_current": pos == 0}
                    else:
                        loc = {"version_id": vid, "found": "not in final store"}
                writes.append({"tool": w["tool"], "args": w["args"],
                               "result": w.get("result"), "store_location": loc})
            ev_detail.append({"dia_id": ed["dia_id"], "locomo_text": dia_text.get(ed["dia_id"]),
                              "chunk_indices": ed.get("chunk_indices"),
                              "ingest_writes_on_chunk": writes})

        # answer tool calls + whether evidence topic+field value was read
        ans_calls, read_ev, read_how = [], False, []
        for tc in r["tool_calls"]:
            a = tc.get("args", {})
            tool = tc["tool"]
            ans_calls.append({"tool": tool, "args": a,
                              "result_ok": (tc.get("result") or {}).get("ok")})
            tid = a.get("topic_id")
            if tool in ("memory_get_field", "memory_get_field_history"):
                if any(tid == et and a.get("field_name") == ef for et, ef in ev_fields):
                    read_ev = True; read_how.append(f"{tool}({a.get('field_name')})")
            elif tool == "memory_get_topic":
                if any(tid == et for et, _ in ev_fields):
                    read_ev = True; read_how.append("get_topic(all fields)")
            elif tool == "memory_get_topic_schema":
                if any(tid == et for et, _ in ev_fields) and str(a.get("detail", "minimal")) in ("current", "history"):
                    read_ev = True; read_how.append(f"get_topic_schema(detail={a.get('detail')})")

        entries.append({
            "index": idx, "id": r.get("id"), "category": r["category"],
            "question": r["question"], "gold": r["gold"], "prediction": r["prediction"],
            "verdict": j["verdict"], "judge_reasoning": j["judge_reasoning"],
            "gold_processed": j.get("gold_processed"),
            "evidence": ev_detail,
            "answer_tool_calls": ans_calls,
            "read_evidence_field": "yes" if read_ev else "no",
            "read_evidence_how": read_how,
        })

    (TR / "all_questions.json").write_text(json.dumps(entries, indent=2, default=str, ensure_ascii=False))

    # ---------- proposed failure labels (recorded signals only) ----------
    MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
              "september", "october", "november", "december")

    def stored_locs(e):
        locs = []
        for ed in e["evidence"]:
            for w in ed["ingest_writes_on_chunk"]:
                if w["tool"] == "memory_append_field" and w.get("store_location"):
                    locs.append(w["store_location"])
        return locs

    def has_date(e):
        # any stored evidence-field value (recorded) with a year or month token
        for (tid, fn) in {(w["args"].get("topic_id"), w["args"].get("field_name"))
                          for ed in e["evidence"] for w in ed["ingest_writes_on_chunk"]
                          if w["tool"] == "memory_append_field"}:
            v = str(field_current.get((tid, fn), "")).lower()
            if re.search(r"\b(19|20)\d{2}\b", v) or any(m in v for m in MONTHS):
                return True
        return False

    def propose_label(e):
        locs = stored_locs(e)
        in_store = [l for l in locs if "topic" in l]
        gp = (e.get("gold_processed") or "").strip().lower()
        pred = (e.get("prediction") or "").lower()
        if gp and len(gp) > 2 and gp in pred:
            return "judge disagreement"
        if not locs:
            return "never stored"
        if locs and not in_store:
            return "never stored"  # writes recorded but version_ids absent from final store
        if all(not l.get("is_current", False) for l in in_store):
            return "hidden by a newer value in the same field"
        if e["read_evidence_field"] == "no":
            return "stored but not read by the agent"
        if e["category"] == 2 and not has_date(e):
            return "stored without the date"
        if e["read_evidence_field"] == "yes":
            return "read but answered wrongly"
        return "stored with wrong value"

    wrong = [e for e in entries if e["verdict"] == "WRONG"]
    lines = ["# conv0_A_full — WRONG-question failure chains (recorded fields only)\n",
             f"{len(wrong)} WRONG of {len(entries)}. Every label is **PROPOSED — needs manual verification**. "
             "Chains use only recorded fields; LoCoMo text is keyed by recorded dia_id.\n"]
    from collections import defaultdict
    table = defaultdict(lambda: defaultdict(int))
    for e in wrong:
        lab = propose_label(e)
        table[lab][e["category"]] += 1
        locs = stored_locs(e)
        loc_str = "; ".join(
            (f"{l['topic']}.{l['field']} h[{l['history_position']}]/{l['history_len']}"
             f"{' (current)' if l.get('is_current') else ' (older)'}" if "topic" in l
             else f"version {l.get('version_id')}: {l.get('found')}") for l in locs) or "no append writes recorded"
        ev_short = "; ".join(f"{ed['dia_id']}: {ed['locomo_text']}" for ed in e["evidence"])[:300]
        lines.append(f"\n## q{e['index']} [cat{e['category']}] {e['question']}")
        lines.append(f"- gold: `{e['gold']}` | prediction: `{e['prediction'][:160]}`")
        lines.append(f"- evidence→text: {ev_short}")
        lines.append(f"- ingest wrote → store: {loc_str}")
        lines.append(f"- answer read: {[c['tool'] for c in e['answer_tool_calls']]} | "
                     f"read_evidence_field={e['read_evidence_field']} {e['read_evidence_how']}")
        lines.append(f"- judge: {e['judge_reasoning']}")
        lines.append(f"- **PROPOSED label: {lab}** — evidence: "
                     + _label_evidence(lab, e, loc_str))

    # count table
    labels = sorted(table)
    cats = [1, 2, 3, 4]
    lines.append("\n## Proposed label × category (counts) — PROPOSED, needs manual verification\n")
    lines.append("| label | cat1 | cat2 | cat3 | cat4 | total |")
    lines.append("|---|---|---|---|---|---|")
    for lab in labels:
        row = [table[lab].get(c, 0) for c in cats]
        lines.append(f"| {lab} | {row[0]} | {row[1]} | {row[2]} | {row[3]} | {sum(row)} |")
    tot = [sum(table[lab].get(c, 0) for lab in labels) for c in cats]
    lines.append(f"| **TOTAL** | {tot[0]} | {tot[1]} | {tot[2]} | {tot[3]} | {sum(tot)} |")

    (TR / "failures.md").write_text("\n".join(lines))
    # print table for the report
    print("\n".join(lines[-(len(labels) + 6):]))
    return {lab: dict(table[lab]) for lab in labels}


def _label_evidence(lab, e, loc_str):
    if lab == "judge disagreement":
        return f"gold text appears in prediction yet verdict WRONG"
    if lab == "never stored":
        return "no append_field write for evidence landed in final store"
    if lab == "hidden by a newer value in the same field":
        return f"evidence value is in history but not current ({loc_str})"
    if lab == "stored but not read by the agent":
        return f"evidence at {loc_str} but no answer tool read that topic+field value"
    if lab == "stored without the date":
        return "stored evidence-field value has no year/month token (recorded value)"
    if lab == "read but answered wrongly":
        return f"agent read {e['read_evidence_how']} but prediction wrong"
    return "evidence stored current but value differs (proposed)"


if __name__ == "__main__":
    main()
