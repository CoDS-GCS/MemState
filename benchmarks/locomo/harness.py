"""MemState LoCoMo baseline harness (ingest + answer, no judge).

Stages run as separate processes so each can set its own LLM env:
  ingest  -> OpenRouter gpt-oss-120b (from config + GROQ_API_KEY in .env)
  answer  -> OpenAI gpt-5 (GROQ_API_KEY:=OPENAI_API_KEY, base/model overridden)

Env (esp. MEMSTATE_* and GROQ_API_KEY) is set BEFORE importing memstate, so all
memstate imports are lazy (inside functions).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from benchmarks.locomo.data_utils import (  # noqa: E402
    build_chunks,
    load_conversation,
    sessions_chrono,
)


# --------------------------------------------------------------------------- env / config


def read_dotenv(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.is_file():
        return env
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def load_config(path: str) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text())


# --------------------------------------------------------------------------- usage capture


_USAGE: list[dict[str, Any]] = []

# ---- raw per-model-call trace (full request/response). Off unless set_raw_trace() is called.
_RAW_TRACE_PATH: Path | None = None
_FIXED_BLOBS_PATH: Path | None = None
_FIXED_BLOBS: dict[str, Any] = {}
_RAW_CTX: dict[str, Any] = {}
_RAW_ROUND = 0

# System prompt + tool schemas repeat on every round; store them once per run by hash and
# reference them from each request so the trace stays small.
_FIXED_PARAM_KEYS = ("model", "temperature", "tool_choice", "parallel_tool_calls",
                     "max_tokens", "max_completion_tokens", "response_format")


def set_raw_trace(run_dir: Path, stage: str) -> None:
    """Enable raw-call logging for this stage into run_dir/raw_calls_<stage>.jsonl."""
    global _RAW_TRACE_PATH, _FIXED_BLOBS_PATH, _FIXED_BLOBS
    _RAW_TRACE_PATH = run_dir / f"raw_calls_{stage}.jsonl"
    _FIXED_BLOBS_PATH = run_dir / "fixed_blobs.json"
    _FIXED_BLOBS = json.loads(_FIXED_BLOBS_PATH.read_text()) if _FIXED_BLOBS_PATH.exists() else {}


def set_raw_context(**ctx: Any) -> None:
    """Tag the next calls (which question/chunk) and reset the per-context round counter."""
    global _RAW_CTX, _RAW_ROUND
    _RAW_CTX = ctx
    _RAW_ROUND = 0


def _store_fixed_blob(kind: str, content: Any) -> str:
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, sort_keys=True)
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    if h not in _FIXED_BLOBS:
        _FIXED_BLOBS[h] = {"kind": kind, "content": content}
        if _FIXED_BLOBS_PATH is not None:
            _FIXED_BLOBS_PATH.write_text(json.dumps(_FIXED_BLOBS, ensure_ascii=False, indent=2))
    return h


def _write_raw_call(payload: dict[str, Any], data: dict[str, Any], t0: float, t1: float) -> None:
    global _RAW_ROUND
    # Request: dereference the (constant) system prompt + tool schemas by hash; keep everything
    # else verbatim (messages incl. prior tool results = the raw input sent that round).
    msgs = []
    for m in payload.get("messages", []):
        if m.get("role") == "system":
            msgs.append({"role": "system", "__fixed_hash__": _store_fixed_blob("system_prompt", m.get("content"))})
        else:
            msgs.append(m)
    tools = payload.get("tools")
    tools_ref = None
    if tools is not None:
        tools_ref = {"__fixed_hash__": _store_fixed_blob("tool_schemas", tools), "n_tools": len(tools)}
    params = {k: payload[k] for k in _FIXED_PARAM_KEYS if k in payload}  # no api key (keys live in headers)

    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    resp = {
        "content": msg.get("content"),
        "tool_calls": [
            {"id": tc.get("id"), "name": (tc.get("function") or {}).get("name"),
             "arguments": (tc.get("function") or {}).get("arguments")}
            for tc in (msg.get("tool_calls") or [])
        ],
        "finish_reason": choice.get("finish_reason"),
        "model": data.get("model"),
        "provider": data.get("provider"),
        "usage": data.get("usage"),  # includes prompt_tokens_details.cached_tokens + reasoning_tokens
    }
    rec = {
        "ctx": _RAW_CTX,
        "round": _RAW_ROUND,
        "ts_before": datetime.fromtimestamp(t0, timezone.utc).isoformat(),
        "ts_after": datetime.fromtimestamp(t1, timezone.utc).isoformat(),
        "latency_s": round(t1 - t0, 3),
        "request": {"messages": msgs, "tools": tools_ref, "params": params},
        "response": resp,
    }
    _RAW_ROUND += 1
    with _RAW_TRACE_PATH.open("a") as f:  # type: ignore[union-attr]
        f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")


def install_usage_hook() -> None:
    """Tee every chat/completions response's usage+provider+latency into _USAGE.

    When set_raw_trace() is active, also append the full request/response to the raw trace.
    """
    import memstate.llm.groq_chat as gc

    orig = gc._groq_completion_post

    async def patched(client, *, headers, payload):  # type: ignore[no-untyped-def]
        t0 = time.time()
        data = await orig(client, headers=headers, payload=payload)
        t1 = time.time()
        _USAGE.append(
            {
                "usage": data.get("usage"),
                "provider": data.get("provider"),
                "model": data.get("model"),
                "latency_s": round(t1 - t0, 3),
            }
        )
        if _RAW_TRACE_PATH is not None:
            try:
                _write_raw_call(payload, data, t0, t1)
            except Exception as e:  # never let logging break a run
                print(f"[raw-trace] write failed: {e}", flush=True)
        return data

    gc._groq_completion_post = patched


def drain_usage() -> list[dict[str, Any]]:
    out = list(_USAGE)
    _USAGE.clear()
    return out


def round_records(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per-model-call detail for future runs: one record per LLM round.

    latency_s is the wall time of that single chat/completions call (timestamped
    before/after in install_usage_hook). Lets retrieval time (all rounds except the
    last + DB time) be split from answer time (the last round). Also persists
    cached_tokens, which sum_usage drops.
    """
    out: list[dict[str, Any]] = []
    for e in entries:
        u = e.get("usage") or {}
        ptd = u.get("prompt_tokens_details") or {}
        ctd = u.get("completion_tokens_details") or {}
        out.append({
            "model": e.get("model"),
            "latency_s": e.get("latency_s"),
            "prompt_tokens": u.get("prompt_tokens"),
            "completion_tokens": u.get("completion_tokens"),
            "total_tokens": u.get("total_tokens"),
            "reasoning_tokens": ctd.get("reasoning_tokens"),
            "cached_tokens": ptd.get("cached_tokens"),
        })
    return out


def sum_usage(entries: list[dict[str, Any]]) -> dict[str, Any]:
    pt = ct = tt = rt = 0
    cost = 0.0
    providers: list[str] = []
    for e in entries:
        u = e.get("usage") or {}
        pt += int(u.get("prompt_tokens") or 0)
        ct += int(u.get("completion_tokens") or 0)
        tt += int(u.get("total_tokens") or 0)
        rt += int((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
        if u.get("cost") is not None:
            cost += float(u["cost"])
        if e.get("provider"):
            providers.append(str(e["provider"]))
    return {
        "llm_calls": len(entries),
        "prompt_tokens": pt,
        "completion_tokens": ct,
        "total_tokens": tt,
        "reasoning_tokens": rt,
        "upstream_cost_usd": round(cost, 6) if cost else None,
        "providers": sorted(set(providers)),
    }


# --------------------------------------------------------------------------- store helpers


def fresh_store(kuzu_path: str):
    os.environ["MEMSTATE_KUZU_PATH"] = str(Path(kuzu_path).resolve())
    from memstate.api.deps import get_graph_store, reset_singletons

    reset_singletons()
    return get_graph_store()


def dump_store(store) -> dict[str, Any]:
    """Topics (fields + full history), relationships, archived flag."""
    from memstate.llm.tool_runner import MemoryToolRunner

    runner = MemoryToolRunner(store, chat_route=None)
    metas = store.list_topics_meta(include_archived=True)
    topics: list[dict[str, Any]] = []
    for m in metas:
        tid = m["id"]
        full = runner.execute("memory_get_topic", {"topic_id": tid})
        t = full.get("topic", {}) if full.get("ok") else {}
        rels_out = store.list_relationships(tid, direction="out")
        topics.append(
            {
                "id": tid,
                "title": t.get("title"),
                "summary": t.get("summary"),
                "topic_kind": t.get("topic_kind"),
                "salience": t.get("salience"),
                "archived": t.get("archived"),
                "fields": t.get("fields", {}),
                "relationships_out": rels_out,
            }
        )
    return {"topic_count": len(topics), "topics": topics}


def snapshot_counts(dump: dict[str, Any]) -> dict[str, Any]:
    topics = dump["topics"]
    n_fields = 0
    n_hist = 0
    dup_values: list[dict[str, Any]] = []
    date_in_values = 0
    userish: list[str] = []
    for t in topics:
        title = (t.get("title") or "").strip().lower()
        if title in ("user", "me", "the user") or title.startswith("user "):
            userish.append(t["id"])
        seen: dict[tuple, int] = {}
        for fname, f in (t.get("fields") or {}).items():
            n_fields += 1
            hist = f.get("history") or []
            n_hist += len(hist)
            for h in hist:
                val = h.get("value")
                key = (fname, json.dumps(val, sort_keys=True, default=str))
                seen[key] = seen.get(key, 0) + 1
                sval = str(val)
                if any(mon in sval for mon in
                       ("Session", "2023", "2022", "2024", ", 20")) and ("date" in sval.lower() or "202" in sval):
                    date_in_values += 1
        for (fn, _v), c in seen.items():
            if c > 1:
                dup_values.append({"topic_id": t["id"], "field": fn, "count": c})
    return {
        "topics": len(topics),
        "fields": n_fields,
        "field_history_entries": n_hist,
        "duplicate_field_values": len(dup_values),
        "duplicate_detail": dup_values[:50],
        "userish_topics": userish,
        "field_values_containing_dates": date_in_values,
    }


# --------------------------------------------------------------------------- chat drivers


def chat_once(store, settings, *, messages, model, intent, max_rounds, intent_turns):
    """Run one native chat call; return (reply, tool_log, used_model, usage_entries, latency)."""
    import asyncio

    from memstate.llm.chat_api import ChatBody, _execute_chat_body

    body = ChatBody(
        messages=messages,
        provider="groq",
        model=model,
        intent_override=intent,
        study_ingest=False,
        max_tool_rounds=max_rounds,
        intent_turns=intent_turns,
    )
    drain_usage()
    t0 = time.time()
    result = asyncio.run(_execute_chat_body(body, store, settings))
    latency = round(time.time() - t0, 3)
    usage = drain_usage()
    return result.get("reply", ""), result.get("tool_log", []), result.get("model"), usage, latency


_RETRY_STATUS = {429, 500, 502, 503, 504, 529}


def _is_retryable(e: Exception) -> bool:
    import httpx
    from fastapi import HTTPException

    if isinstance(e, HTTPException):
        return getattr(e, "status_code", None) in _RETRY_STATUS
    if isinstance(e, (httpx.TransportError, httpx.TimeoutException)):
        return True
    s = str(e).lower()
    return any(x in s for x in ("rate limit", "429", "timeout", "temporarily",
                                "overloaded", "500", "502", "503", "504", "529"))


def chat_once_retry(store, settings, *, messages, model, intent, max_rounds, intent_turns,
                    max_attempts: int = 6, base_delay: float = 3.0, label: str = ""):
    """Harness-level retry around chat_once for transient 429/5xx; no MemState behaviour change."""
    import random

    attempt = 0
    while True:
        try:
            return chat_once(store, settings, messages=messages, model=model, intent=intent,
                             max_rounds=max_rounds, intent_turns=intent_turns)
        except Exception as e:  # noqa: BLE001
            attempt += 1
            if attempt >= max_attempts or not _is_retryable(e):
                raise
            delay = min(base_delay * (2 ** (attempt - 1)), 60.0) + random.uniform(0.0, 1.5)
            print(f"[retry] {label} attempt {attempt}/{max_attempts} "
                  f"after {type(e).__name__}: {str(e)[:140]}; sleeping {delay:.1f}s", flush=True)
            time.sleep(delay)


# --------------------------------------------------------------------------- ingest stage


def stage_ingest(cfg: dict[str, Any], run_dir: Path) -> None:
    dotenv = read_dotenv(REPO / ".env")
    ing = cfg["ingest"]
    key = dotenv[ing.get("key_env", "GROQ_API_KEY")]
    os.environ["MEMSTATE_GROQ_BASE_URL"] = ing["base_url"]
    os.environ["MEMSTATE_GROQ_MODEL"] = ing["model"]
    os.environ["GROQ_API_KEY"] = key
    os.environ["MEMSTATE_GROQ_API_KEY"] = key  # direct field (validator fallback is unreliable)

    if (run_dir / "ingest_summary.json").exists() and (run_dir / "post_ingest_snapshot" / "memstate.kuzu").exists():
        print("[ingest] already complete (ingest_summary.json + snapshot present); skipping.", flush=True)
        return

    install_usage_hook()
    set_raw_trace(run_dir, "ingest")
    from memstate.config import get_settings

    kuzu_path = run_dir / "memstate.kuzu"
    store = fresh_store(str(kuzu_path))
    settings = get_settings()

    conv = load_conversation(cfg["data_path"], cfg["conv_idx"])
    convo = conv["conversation"]
    speaker_a, speaker_b = convo["speaker_a"], convo["speaker_b"]
    sessions = sessions_chrono(conv)
    sel = cfg.get("sessions")
    if sel:
        sessions = [s for s in sessions if s["session_num"] in set(sel)]
    last_date = sessions[-1]["date"]

    mode = cfg["feeding_mode"]
    chunks = build_chunks(
        sessions,
        speaker_a=speaker_a,
        speaker_b=speaker_b,
        feeding_mode=mode,
        lines_per_chunk=cfg.get("lines_per_chunk", 2),
    )

    ingest_log_path = run_dir / "ingest_log.jsonl"
    running: list[dict[str, Any]] = []  # mode C thread
    totals = []
    print(f"[ingest] mode={mode} sessions={[s['session_num'] for s in sessions]} chunks={len(chunks)}")
    with ingest_log_path.open("w") as logf:
        for i, ch in enumerate(chunks):
            if mode == "C":
                messages = running + [{"role": "user", "content": ch["text"]}]
            else:
                messages = [{"role": "user", "content": ch["text"]}]
            set_raw_context(stage="ingest", chunk_index=i, session_num=ch["session_num"])
            reply, tool_log, used_model, usage, latency = chat_once_retry(
                store,
                settings,
                messages=messages,
                model=None,  # use settings.groq_model
                intent="ingest",
                max_rounds=cfg.get("ingest_max_tool_rounds", 32),
                intent_turns=cfg.get("intent_turns", 8),
                label=f"ingest chunk {i}",
            )
            u = sum_usage(usage)
            totals.append(u)
            hit_cap = reply.startswith("Stopped after ") and "tool rounds" in reply
            rec = {
                "chunk_index": i,
                "session_num": ch["session_num"],
                "dia_ids": ch["dia_ids"],
                "messages_sent": messages,
                "reply": reply,
                "tool_calls": tool_log,
                "usage": u,
                "llm_rounds": round_records(usage),
                "latency_s": latency,
                "used_model": used_model,
                "hit_tool_round_cap": hit_cap,
            }
            logf.write(json.dumps(rec, default=str) + "\n")
            logf.flush()
            if mode == "C":
                running = messages + [{"role": "assistant", "content": reply}]
                running = running[-(2 * cfg.get("intent_turns", 8) + 2):]
            print(f"  chunk {i+1}/{len(chunks)} s{ch['session_num']} tools={len(tool_log)} "
                  f"tok={u['total_tokens']} {latency}s cap={hit_cap}")

    dump = dump_store(store)
    (run_dir / "memory_dump.json").write_text(json.dumps(dump, indent=2, default=str))
    counts = snapshot_counts(dump)

    agg = _agg_totals(totals)
    tool_census = _tool_census(ingest_log_path)
    summary = {
        "stage": "ingest",
        "feeding_mode": mode,
        "sessions": [s["session_num"] for s in sessions],
        "last_session_date": last_date,
        "n_chunks": len(chunks),
        "store_counts": counts,
        "topic_count": dump["topic_count"],
        "topic_count_fail_at": cfg.get("topic_count_fail_at", 500),
        "topic_count_ok": dump["topic_count"] < cfg.get("topic_count_fail_at", 500),
        "ingest_tool_census": tool_census,
        "usage_totals": agg,
    }
    (run_dir / "ingest_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    # Freeze a post-ingest snapshot to copy per-question in the answer stage.
    snap = run_dir / "post_ingest_snapshot"
    _copy_kuzu(kuzu_path, snap / "memstate.kuzu")
    (run_dir / "last_session_date.txt").write_text(last_date)
    print(f"[ingest] done: topics={dump['topic_count']} fields={counts['fields']} "
          f"ok={summary['topic_count_ok']}")
    if dump["topic_count"] >= cfg.get("topic_count_fail_at", 500):
        print("[ingest] FAIL: topic_count >= limit", file=sys.stderr)
        sys.exit(2)


# --------------------------------------------------------------------------- answer stage


def _questions_for(cfg: dict[str, Any], conv: dict[str, Any]) -> list[dict[str, Any]]:
    cats = set(cfg.get("categories", [1, 2, 3, 4]))
    qs = [q for q in conv["qa"] if q.get("category") in cats]
    ev_sessions = cfg.get("evidence_sessions")
    if ev_sessions:
        allow = set(ev_sessions)

        def ok(q):
            ev = q.get("evidence") or []
            if not ev:
                return False
            nums = []
            for e in ev:
                m = str(e)
                if m.startswith("D") and ":" in m:
                    nums.append(int(m[1:].split(":")[0]))
            return nums and all(n in allow for n in nums)

        qs = [q for q in qs if ok(q)]
    ids = cfg.get("question_ids")
    if ids is not None:
        qs = [qs[i] for i in ids if i < len(qs)]
    maxq = cfg.get("max_questions")
    if maxq:
        qs = qs[:maxq]
    return qs


def stage_answer(cfg: dict[str, Any], run_dir: Path) -> None:
    dotenv = read_dotenv(REPO / ".env")
    ans = cfg["answer"]
    key = dotenv[ans.get("key_env", "OPENAI_API_KEY")]
    os.environ["MEMSTATE_GROQ_BASE_URL"] = ans["base_url"]
    os.environ["MEMSTATE_GROQ_MODEL"] = ans["model"]
    os.environ["GROQ_API_KEY"] = key
    os.environ["MEMSTATE_GROQ_API_KEY"] = key  # direct field (validator fallback is unreliable)

    install_usage_hook()
    set_raw_trace(run_dir, "answer")
    from memstate.config import get_settings

    conv = load_conversation(cfg["data_path"], cfg["conv_idx"])
    last_date = (run_dir / "last_session_date.txt").read_text().strip()
    questions = _questions_for(cfg, conv)
    snap_db = run_dir / "post_ingest_snapshot" / "memstate.kuzu"

    results_path = run_dir / "results.jsonl"
    qdir = run_dir / "answer_dbs"
    qdir.mkdir(exist_ok=True)
    done_ids: set[int] = set()
    if results_path.exists():
        for line in results_path.read_text().splitlines():
            if line.strip():
                done_ids.add(json.loads(line)["index"])
    mode = "a" if done_ids else "w"
    print(f"[answer] questions={len(questions)} model={ans['model']} "
          f"(resume: {len(done_ids)} already done)", flush=True)
    with results_path.open(mode) as rf:
        for i, q in enumerate(questions):
            if i in done_ids:
                continue
            qdb = qdir / f"q{i}" / "memstate.kuzu"
            _copy_kuzu(snap_db, qdb)
            store = fresh_store(str(qdb))
            settings = get_settings()
            question = q["question"]
            msg = f"Reference date: {last_date}\n{question}"
            set_raw_context(stage="answer", index=i, id=q.get("id") or f"conv{cfg['conv_idx']}_q{i}")
            reply, tool_log, used_model, usage, latency = chat_once_retry(
                store,
                settings,
                messages=[{"role": "user", "content": msg}],
                model=ans["model"],
                intent="query",
                max_rounds=cfg.get("answer_max_tool_rounds", 32),
                intent_turns=cfg.get("intent_turns", 8),
                label=f"answer q{i}",
            )
            probe = _query_probe(store, question, cfg.get("query_probe_top_k", 200))
            u = sum_usage(usage)
            hit_cap = reply.startswith("Stopped after ") and "tool rounds" in reply
            rec = {
                "index": i,
                "id": q.get("dia_id") or f"conv{cfg['conv_idx']}_q{i}",
                "category": q.get("category"),
                "question": question,
                "gold": q.get("answer"),
                "evidence": q.get("evidence"),
                "message_sent": msg,
                "tool_calls": tool_log,
                "prediction": reply,
                "v1_query_probe": probe,
                "usage": u,
                "llm_rounds": round_records(usage),
                "latency_s": latency,
                "used_model": used_model,
                "hit_tool_round_cap": hit_cap,
            }
            rf.write(json.dumps(rec, default=str) + "\n")
            rf.flush()
            # keep disk bounded during big runs
            shutil.rmtree(qdir / f"q{i}", ignore_errors=True)
            print(f"  q{i+1}/{len(questions)} cat{q.get('category')} tools={len(tool_log)} "
                  f"tok={u['total_tokens']} {latency}s", flush=True)

    # Aggregate from the full results file (resume-safe).
    recs = [json.loads(l) for l in results_path.read_text().splitlines() if l.strip()]
    agg = _agg_totals([r["usage"] for r in recs])
    cat_counts: dict[int, int] = {}
    for r in recs:
        cat_counts[r["category"]] = cat_counts.get(r["category"], 0) + 1
    census = _tool_census(results_path)
    evmap = build_evidence_map(run_dir, cfg)
    summary = {
        "stage": "answer",
        "model": ans["model"],
        "n_questions": len(recs),
        "questions_per_category": dict(sorted(cat_counts.items())),
        "reference_date": last_date,
        "answer_tool_census": census,
        "usage_totals": agg,
        "cost_estimate_usd": _estimate_cost(agg, ans["model"], cfg.get("pricing", {})),
        "evidence_map_dia_ids_not_unique": evmap["dia_ids_not_mapped_to_exactly_one_chunk"],
    }
    (run_dir / "answer_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(f"[answer] done: {len(recs)} questions tok={agg['total_tokens']} "
          f"per_cat={dict(sorted(cat_counts.items()))}", flush=True)


_WRITE_TOOLS = frozenset({
    "memory_create_topic", "memory_update_topic", "memory_delete_topic",
    "memory_add_relationship", "memory_remove_relationship", "memory_append_field",
    "memory_delete_field", "memory_set_field_ref", "memory_nest_fields_in_topic",
    "memory_unnest_fields_in_topic", "memory_promote_fields_to_nested_topic",
    "memory_undo_promote_nested_topic",
})


def build_evidence_map(run_dir: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """From the ingest log (not reasoning): dia_id -> chunk(s) -> write tool calls on those chunks.

    Also maps every question's evidence dia_ids through that index. Flags any dia_id that did
    not land in exactly one chunk.
    """
    conv = load_conversation(cfg["data_path"], cfg["conv_idx"])
    questions = _questions_for(cfg, conv)
    ing_log = [json.loads(l) for l in (run_dir / "ingest_log.jsonl").read_text().splitlines() if l.strip()]

    dia2chunks: dict[str, list[int]] = {}
    chunk_writes: dict[int, list[dict[str, Any]]] = {}
    chunk_session: dict[int, int] = {}
    for c in ing_log:
        ci = c["chunk_index"]
        chunk_session[ci] = c["session_num"]
        chunk_writes[ci] = [
            {"tool": t["tool"], "args": t["args"], "result": t.get("result")}
            for t in c["tool_calls"] if t["tool"] in _WRITE_TOOLS
        ]
        for d in c["dia_ids"]:
            dia2chunks.setdefault(str(d), []).append(ci)

    not_unique = {d: cs for d, cs in dia2chunks.items() if len(cs) != 1}

    emap = []
    for i, q in enumerate(questions):
        ev = [str(e) for e in (q.get("evidence") or [])]
        detail = []
        for d in ev:
            cs = dia2chunks.get(d, [])
            writes = [w for ci in cs for w in chunk_writes.get(ci, [])]
            detail.append({"dia_id": d, "chunk_indices": cs,
                           "sessions": [chunk_session.get(ci) for ci in cs],
                           "write_tool_calls": writes})
        emap.append({"index": i, "category": q.get("category"), "question": q["question"],
                     "gold": q.get("answer"), "evidence": ev, "evidence_detail": detail})

    out = {
        "n_questions": len(questions),
        "n_chunks": len(ing_log),
        "dia_ids_not_mapped_to_exactly_one_chunk": not_unique,
        "questions": emap,
    }
    (run_dir / "evidence_map.json").write_text(json.dumps(out, indent=2, default=str))
    return out


def _query_probe(store, question: str, top_k: int) -> dict[str, Any]:
    """Raw /v1/query semantic bundle (side probe; chat-ingested topics have no embeddings)."""
    try:
        from memstate.core.executor import Executor
        from memstate.core.models import QueryRequest

        ex = Executor(store)
        resp = ex.query(QueryRequest(q=question, top_k=top_k, explain=False))
        return {
            "n_candidates": len(resp.candidates),
            "topic_ids": [c.topic_id for c in resp.candidates][:top_k],
            "titles": [c.title for c in resp.candidates][:50],
        }
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}


# --------------------------------------------------------------------------- shared util


def _copy_kuzu(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    shutil.copy2(src, dst)
    wal = src.with_name(src.name + ".wal")
    if wal.exists():
        shutil.copy2(wal, dst.with_name(dst.name + ".wal"))


def _agg_totals(totals: list[dict[str, Any]]) -> dict[str, Any]:
    out = {"llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
           "total_tokens": 0, "reasoning_tokens": 0, "upstream_cost_usd": 0.0}
    provs: set[str] = set()
    any_cost = False
    for t in totals:
        for k in ("llm_calls", "prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens"):
            out[k] += t.get(k, 0) or 0
        if t.get("upstream_cost_usd") is not None:
            out["upstream_cost_usd"] += t["upstream_cost_usd"]
            any_cost = True
        provs.update(t.get("providers", []))
    out["upstream_cost_usd"] = round(out["upstream_cost_usd"], 6) if any_cost else None
    out["providers"] = sorted(provs)
    return out


def _tool_census(jsonl_path: Path) -> dict[str, int]:
    census: dict[str, int] = {}
    for line in jsonl_path.read_text().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        for tc in rec.get("tool_calls", []):
            name = tc.get("tool", "?")
            census[name] = census.get(name, 0) + 1
    return dict(sorted(census.items(), key=lambda kv: -kv[1]))


def _estimate_cost(agg: dict[str, Any], model: str, pricing: dict[str, Any]) -> dict[str, Any]:
    p = pricing.get(model)
    if not p:
        return {"note": "no pricing configured", "upstream_cost_usd": agg.get("upstream_cost_usd")}
    cin = agg["prompt_tokens"] / 1_000_000 * p["input"]
    cout = agg["completion_tokens"] / 1_000_000 * p["output"]
    return {"input_usd": round(cin, 4), "output_usd": round(cout, 4), "total_usd": round(cin + cout, 4)}


def write_config_json(cfg: dict[str, Any], run_dir: Path, versions: dict[str, Any]) -> None:
    doc = {
        "config_yaml": cfg,
        "versions": versions,
        "differences_from_mem0_run": {
            "extraction_model": f"{cfg['ingest']['model']} via {cfg['ingest']['base_url']} "
                                 "(mem0: gpt-4o-mini via OpenAI inside Mem0 server)",
            "answer_model": f"{cfg['answer']['model']} via {cfg['answer']['base_url']} (mem0 also gpt-5)",
            "embedder": "fastembed sentence-transformers/all-MiniLM-L6-v2 (384-d); "
                        "NOTE: chat-ingested topics store no embedding, so /v1/query semantic is inert "
                        "(mem0: text-embedding-3-small 1536-d in Qdrant)",
            "roles": "every transcript line lives INSIDE one user message as 'Speaker: text'; "
                     "no assistant role per speaker (mem0: Caroline=user, Melanie=assistant, one msg/turn)",
            "date_handling": "session date is TEXT inside the user message header '[Session n, date: ...]'; "
                             "field valid_from timestamps are ingest wall-clock, not session date "
                             "(mem0: epoch timestamp arg, dropped in baseline Run A)",
            "retrieval": "agent-chosen graph navigation via read tools (list/get_topic/get_field); "
                         "no top_k=200 semantic search (mem0: hybrid semantic+BM25, top_k=200)",
            "reasoner": f"run_reasoner={cfg.get('run_reasoner', False)}",
            "judge": "NONE in this task (mem0: gpt-5 judge, partial-credit rubric)",
        },
    }
    (run_dir / "config.json").write_text(json.dumps(doc, indent=2, default=str))


def collect_versions() -> dict[str, Any]:
    import kuzu

    import fastembed

    def git(*a):
        try:
            return subprocess.check_output(["git", *a], cwd=REPO, text=True).strip()
        except Exception:
            return None

    return {
        "git_head": git("rev-parse", "HEAD"),
        "git_branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "git_remotes": git("remote", "-v"),
        "upstream_fork_note": "repo uploaded as snapshot (commits are 'Add files via upload' / README edits); "
                              "upstream remote = CoDS-GCS/MemState; exact fork-base commit not in local history",
        "pyproject_version": _pyproject_version(),
        "python": sys.version.split()[0],
        "kuzu": kuzu.__version__,
        "fastembed": fastembed.__version__,
    }


def _pyproject_version() -> str | None:
    for line in (REPO / "pyproject.toml").read_text().splitlines():
        if line.strip().startswith("version"):
            return line.split("=", 1)[1].strip().strip('"')
    return None


# --------------------------------------------------------------------------- orchestration


def run_pipeline(cfg_path: str, run_id: str, stages: list[str]) -> Path:
    cfg = load_config(cfg_path)
    run_dir = (REPO / cfg["runs_dir"] / run_id).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    write_config_json(cfg, run_dir, collect_versions())
    env = dict(os.environ)
    for st in stages:
        print(f"\n===== stage: {st} (run {run_id}) =====")
        subprocess.run(
            [sys.executable, __file__, st, "--config", cfg_path, "--run-id", run_id],
            cwd=str(REPO),
            env=env,
            check=True,
        )
    return run_dir


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["ingest", "answer", "pipeline", "evidence-map"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--stages", default="ingest,answer")
    args = ap.parse_args()

    cfg = load_config(args.config)
    run_dir = (REPO / cfg["runs_dir"] / args.run_id).resolve()

    if args.stage == "pipeline":
        run_pipeline(args.config, args.run_id, args.stages.split(","))
        return
    run_dir.mkdir(parents=True, exist_ok=True)
    if not (run_dir / "config.json").exists():
        write_config_json(cfg, run_dir, collect_versions())
    if args.stage == "ingest":
        stage_ingest(cfg, run_dir)
    elif args.stage == "answer":
        stage_answer(cfg, run_dir)
    elif args.stage == "evidence-map":
        out = build_evidence_map(run_dir, cfg)
        print(json.dumps({"n_questions": out["n_questions"], "n_chunks": out["n_chunks"],
                          "dia_ids_not_unique": out["dia_ids_not_mapped_to_exactly_one_chunk"]},
                         indent=2))


if __name__ == "__main__":
    main()
