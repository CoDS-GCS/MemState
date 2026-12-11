"""MemState LongMemEval-S harness (ingest + answer; judge is a separate stage).

Same pipeline as LoCoMo mode A, adapted to LongMemEval: one fresh DB per question,
feed that question's haystack sessions in date order (2 turns/chunk, real roles inside
the text). Reuses the LoCoMo harness helpers. Parallel across questions via worker shards
(separate processes, separate DBs). Resumable per question and per stage. Raw tracing on.

CLI:
  harness.py investigate --config c.yaml
  harness.py process-one --config c.yaml --run-id R --qid <id>     (ingest+answer, 1 question)
  harness.py worker      --config c.yaml --run-id R --shard k --nshards N
  harness.py run         --config c.yaml --run-id R                (orchestrator: safety + workers)
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from benchmarks.locomo import harness as LH  # noqa: E402
from benchmarks.longmemeval import data_utils as DU  # noqa: E402

_HOOK_INSTALLED = False


def ensure_hook() -> None:
    global _HOOK_INSTALLED
    if not _HOOK_INSTALLED:
        LH.install_usage_hook()
        _HOOK_INSTALLED = True


def load_config(path: str) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text())


def run_dir_for(cfg: dict[str, Any], run_id: str) -> Path:
    return (REPO / cfg["runs_dir"] / run_id).resolve()


def select_qids(cfg: dict[str, Any]) -> list[str]:
    ids = DU.read_ids(cfg["question_ids_file"])
    if cfg.get("max_questions"):
        ids = ids[: cfg["max_questions"]]
    return ids


# --------------------------------------------------------------------------- env


def _set_env(base_url: str, model: str, key: str) -> None:
    os.environ["MEMSTATE_GROQ_BASE_URL"] = base_url
    os.environ["MEMSTATE_GROQ_MODEL"] = model
    os.environ["GROQ_API_KEY"] = key
    os.environ["MEMSTATE_GROQ_API_KEY"] = key


# --------------------------------------------------------------------------- per-question stages


def _qdir(run_dir: Path, qid: str) -> Path:
    return run_dir / f"q_{qid}"


def ingest_question(cfg, run_dir, q, dotenv) -> dict[str, Any]:
    qid = q["question_id"]
    qd = _qdir(run_dir, qid)
    qd.mkdir(parents=True, exist_ok=True)
    done_f = qd / "ingest_done.json"
    snap = qd / "post_ingest_snapshot" / "memstate.kuzu"
    if done_f.exists() and snap.exists():
        return json.loads(done_f.read_text())

    ing = cfg["ingest"]
    _set_env(ing["base_url"], ing["model"], dotenv[ing.get("key_env", "GROQ_API_KEY")])
    ensure_hook()
    LH.set_raw_trace(qd, "ingest")
    from memstate.config import get_settings

    kuzu = qd / "memstate.kuzu"
    store = LH.fresh_store(str(kuzu))
    settings = get_settings()

    sessions = DU.sort_sessions(q)
    chunks = DU.build_chunks(sessions, lines_per_chunk=cfg.get("lines_per_chunk", 2))

    cap_hits = 0
    totals = []
    evmap_chunks = []
    with (qd / "ingest_log.jsonl").open("w") as logf:
        for i, ch in enumerate(chunks):
            LH.set_raw_context(stage="ingest", qid=qid, chunk_index=i,
                               session_id=ch["session_id"], has_answer=ch["has_answer"])
            reply, tool_log, used_model, usage, latency = LH.chat_once_retry(
                store, settings, messages=[{"role": "user", "content": ch["text"]}],
                model=None, intent="ingest",
                max_rounds=cfg.get("ingest_max_tool_rounds", 32),
                intent_turns=cfg.get("intent_turns", 8), label=f"{qid} ingest chunk {i}")
            u = LH.sum_usage(usage)
            totals.append(u)
            hit = reply.startswith("Stopped after ") and "tool rounds" in reply
            cap_hits += int(hit)
            logf.write(json.dumps({
                "chunk_index": i, "session_id": ch["session_id"], "session_date": ch["session_date"],
                "turn_indices": ch["turn_indices"], "has_answer": ch["has_answer"],
                "messages_sent": [{"role": "user", "content": ch["text"]}],
                "reply": reply, "tool_calls": tool_log, "usage": u,
                "llm_rounds": LH.round_records(usage), "latency_s": latency,
                "used_model": used_model, "hit_tool_round_cap": hit,
            }, default=str) + "\n")
            logf.flush()
            evmap_chunks.append({"chunk_index": i, "session_id": ch["session_id"],
                                 "turn_indices": ch["turn_indices"], "has_answer": ch["has_answer"]})

    dump = LH.dump_store(store)
    (qd / "memory_dump.json").write_text(json.dumps(dump, indent=2, default=str))
    (qd / "evidence_map.json").write_text(json.dumps({
        "question_id": qid, "answer_session_ids": q.get("answer_session_ids"),
        "n_chunks": len(chunks),
        "answer_chunks": [c for c in evmap_chunks if c["has_answer"]],
        "chunks": evmap_chunks,
    }, indent=2, default=str))
    LH._copy_kuzu(kuzu, snap)

    agg = LH._agg_totals(totals)
    out = {"question_id": qid, "n_chunks": len(chunks), "cap_hits": cap_hits,
           "cap_ratio": round(cap_hits / max(1, len(chunks)), 4),
           "topic_count": dump["topic_count"],
           "topic_count_ok": dump["topic_count"] < cfg.get("topic_count_fail_at", 500),
           "ingest_tool_census": LH._tool_census(qd / "ingest_log.jsonl"),
           "usage_totals": agg}
    done_f.write_text(json.dumps(out, indent=2, default=str))
    if dump["topic_count"] >= cfg.get("topic_count_fail_at", 500):
        out["FAIL_topic_count"] = True
    return out


def answer_question(cfg, run_dir, q, dotenv) -> dict[str, Any]:
    qid = q["question_id"]
    qd = _qdir(run_dir, qid)
    res_f = qd / "result.json"
    if res_f.exists():
        return json.loads(res_f.read_text())

    ans = cfg["answer"]
    _set_env(ans["base_url"], ans["model"], dotenv[ans.get("key_env", "OPENAI_API_KEY")])
    ensure_hook()
    LH.set_raw_trace(qd, "answer")
    from memstate.config import get_settings

    adb = qd / "answer_db" / "memstate.kuzu"
    LH._copy_kuzu(qd / "post_ingest_snapshot" / "memstate.kuzu", adb)
    store = LH.fresh_store(str(adb))
    settings = get_settings()

    msg = f"Reference date: {q['question_date']}\n{q['question']}"
    LH.set_raw_context(stage="answer", qid=qid)
    reply, tool_log, used_model, usage, latency = LH.chat_once_retry(
        store, settings, messages=[{"role": "user", "content": msg}],
        model=ans["model"], intent="query",
        max_rounds=cfg.get("answer_max_tool_rounds", 32),
        intent_turns=cfg.get("intent_turns", 8), label=f"{qid} answer")
    u = LH.sum_usage(usage)
    hit = reply.startswith("Stopped after ") and "tool rounds" in reply
    rec = {
        "question_id": qid, "question_type": q["question_type"],
        "is_abstention": qid.endswith("_abs"),
        "question": q["question"], "question_date": q["question_date"],
        "gold": q["answer"], "message_sent": msg,
        "prediction": reply, "used_model": used_model,
        "tool_calls": tool_log, "usage": u, "llm_rounds": LH.round_records(usage),
        "latency_s": latency, "hit_tool_round_cap": hit,
    }
    res_f.write_text(json.dumps(rec, indent=2, default=str))
    shutil.rmtree(qd / "answer_db", ignore_errors=True)
    return rec


def process_question(cfg, run_dir, qid, dataset, dotenv) -> dict[str, Any]:
    q = dataset[qid]
    t0 = time.time()
    ing = ingest_question(cfg, run_dir, q, dotenv)
    if ing.get("FAIL_topic_count"):
        return {"qid": qid, "ok": False, "error": "topic_count>=fail_at", "cap_ratio": ing["cap_ratio"]}
    ans = answer_question(cfg, run_dir, q, dotenv)
    return {"qid": qid, "ok": True, "cap_ratio": ing["cap_ratio"],
            "n_chunks": ing["n_chunks"], "pred_empty": not (ans.get("prediction") or "").strip(),
            "seconds": round(time.time() - t0, 1)}


# --------------------------------------------------------------------------- guards / cost


def running_cost(cfg, run_dir) -> dict[str, float]:
    """Cost so far from recorded usage: OpenRouter upstream_cost (ingest) + gpt-5 est (answer)."""
    ing_cost = 0.0
    ans_in = ans_out = 0
    for df in run_dir.glob("q_*/ingest_done.json"):
        c = json.loads(df.read_text()).get("usage_totals", {}).get("upstream_cost_usd")
        if c:
            ing_cost += c
    for rf in run_dir.glob("q_*/result.json"):
        u = json.loads(rf.read_text()).get("usage", {})
        ans_in += u.get("prompt_tokens", 0) or 0
        ans_out += u.get("completion_tokens", 0) or 0
    p = cfg.get("pricing", {}).get(cfg["answer"]["model"], {"input": 0, "output": 0})
    ans_cost = ans_in / 1e6 * p["input"] + ans_out / 1e6 * p["output"]
    return {"ingest_usd": round(ing_cost, 4), "answer_est_usd": round(ans_cost, 4),
            "total_usd": round(ing_cost + ans_cost, 4)}


def stop_flag(run_dir) -> Path:
    return run_dir / "STOP"


def plog(run_dir, msg) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (run_dir / "progress.log").open("a") as f:
        f.write(line + "\n")


def first_question_checks(cfg, run_dir, qid) -> list[str]:
    """Safety (a): after the first question's ingest+answer, verify the pipeline is alive."""
    qd = _qdir(run_dir, qid)
    fails = []
    try:
        ing = json.loads((qd / "ingest_done.json").read_text())
        dump = json.loads((qd / "memory_dump.json").read_text())
        res = json.loads((qd / "result.json").read_text())
    except Exception as e:  # noqa: BLE001
        return [f"missing output file: {e}"]
    if sum(ing.get("ingest_tool_census", {}).values()) == 0:
        fails.append("no ingest tool calls")
    if dump.get("topic_count", 0) < 1:
        fails.append("no topics stored")
    if sum(len(t.get("fields") or {}) for t in dump.get("topics", [])) < 1:
        fails.append("no fields stored")
    if not (res.get("prediction") or "").strip():
        fails.append("empty answer")
    for f in ("raw_calls_ingest.jsonl", "raw_calls_answer.jsonl", "fixed_blobs.json"):
        if not (qd / f).exists() or (qd / f).stat().st_size == 0:
            fails.append(f"raw trace missing/empty: {f}")
    if not (qd / "memory_dump.json").exists():
        fails.append("dump missing")
    return fails


# --------------------------------------------------------------------------- worker + orchestrator


def worker(cfg, run_dir, qids, dataset, dotenv) -> None:
    ensure_hook()
    consecutive_errors = 0
    for qid in qids:
        if stop_flag(run_dir).exists():
            plog(run_dir, f"worker sees STOP, exiting before {qid}")
            return
        cost = running_cost(cfg, run_dir)["total_usd"]
        if cost > cfg.get("budget_usd", 1e9):
            stop_flag(run_dir).write_text(f"cost guard: {cost} > budget {cfg.get('budget_usd')}")
            plog(run_dir, f"STOP cost guard {cost} > {cfg.get('budget_usd')}")
            return
        try:
            st = process_question(cfg, run_dir, qid, dataset, dotenv)
            consecutive_errors = 0
            if st["cap_ratio"] > cfg.get("cap_ratio_stop", 0.20):
                stop_flag(run_dir).write_text(f"{qid} cap_ratio {st['cap_ratio']} > {cfg.get('cap_ratio_stop',0.2)}")
                plog(run_dir, f"STOP {qid} cap_ratio {st['cap_ratio']}")
                return
            if not st["ok"]:
                stop_flag(run_dir).write_text(f"{qid} failed: {st.get('error')}")
                plog(run_dir, f"STOP {qid} failed: {st.get('error')}")
                return
            plog(run_dir, f"done {qid} chunks={st.get('n_chunks')} cap={st['cap_ratio']} {st.get('seconds')}s cost={cost}")
        except Exception as e:  # noqa: BLE001
            consecutive_errors += 1
            plog(run_dir, f"ERROR {qid} ({consecutive_errors} in a row): {e}")
            if consecutive_errors > cfg.get("max_consecutive_errors", 5):
                stop_flag(run_dir).write_text(f"{consecutive_errors} consecutive errors, last {qid}: {e}")
                plog(run_dir, "STOP consecutive errors")
                return


def orchestrate(cfg, run_id) -> None:
    run_dir = run_dir_for(cfg, run_id)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "config.json").write_text(json.dumps(
        {"config_yaml": cfg, "versions": LH.collect_versions(),
         "dataset": cfg["dataset_path"], "variant": "LongMemEval-S"}, indent=2, default=str))
    dataset = DU.load_dataset(cfg["dataset_path"])
    dotenv = LH.read_dotenv(REPO / ".env")
    qids = select_qids(cfg)
    plog(run_dir, f"run {run_id}: {len(qids)} questions, workers={cfg.get('workers',4)}, budget=${cfg.get('budget_usd')}")

    if stop_flag(run_dir).exists():
        stop_flag(run_dir).unlink()

    # Safety (a): first question alone, then validate before fanning out.
    first = qids[0]
    plog(run_dir, f"safety: processing first question {first} alone")
    st = process_question(cfg, run_dir, first, dataset, dotenv)
    fails = first_question_checks(cfg, run_dir, first)
    if not st["ok"] or fails:
        stop_flag(run_dir).write_text(f"first-question check failed: {fails or st}")
        plog(run_dir, f"STOP first-question check failed: {fails or st}")
        return
    plog(run_dir, f"safety OK on {first} (chunks={st.get('n_chunks')}, cap={st['cap_ratio']}); fanning out")

    rest = qids[1:]
    nshards = max(1, int(cfg.get("workers", 4)))
    procs = []
    for k in range(nshards):
        procs.append(subprocess.Popen(
            [sys.executable, "-u", __file__, "worker", "--config", cfg["_path"],
             "--run-id", run_id, "--shard", str(k), "--nshards", str(nshards)],
            cwd=str(REPO), env=dict(os.environ)))
    for p in procs:
        p.wait()
    if stop_flag(run_dir).exists():
        plog(run_dir, f"run halted: {stop_flag(run_dir).read_text()}")
    else:
        plog(run_dir, "all workers finished")
    assemble_results(run_dir, qids)


def assemble_results(run_dir, qids) -> None:
    with (run_dir / "results.jsonl").open("w") as f:
        for qid in qids:
            rf = _qdir(run_dir, qid) / "result.json"
            if rf.exists():
                f.write(json.dumps(json.loads(rf.read_text()), default=str) + "\n")


# --------------------------------------------------------------------------- CLI


def investigate(cfg) -> None:
    import collections
    dataset = DU.load_dataset(cfg["dataset_path"])
    qids = select_qids(cfg)
    types = collections.Counter(dataset[i]["question_type"] for i in qids)
    abs_ids = [i for i in qids if i.endswith("_abs")]
    rows = [(i, dataset[i]["question_type"], DU.question_stats(dataset[i])) for i in qids]
    tot = {k: sum(r[2][k] for r in rows) for k in ("sessions", "turns", "chars")}
    mx = {k: max(r[2][k] for r in rows) for k in ("sessions", "turns", "chars")}
    print("n:", len(qids), "| types:", dict(types), "| abstention(_abs):", len(abs_ids))
    print("totals:", tot, "| max:", mx)
    print("est chunks (turns/lines_per_chunk):", tot["turns"] // cfg.get("lines_per_chunk", 2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["investigate", "process-one", "worker", "run"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--run-id")
    ap.add_argument("--qid")
    ap.add_argument("--shard", type=int)
    ap.add_argument("--nshards", type=int)
    a = ap.parse_args()
    cfg = load_config(a.config)
    cfg["_path"] = str(Path(a.config).resolve())

    if a.stage == "investigate":
        investigate(cfg)
        return
    run_dir = run_dir_for(cfg, a.run_id)
    dataset = DU.load_dataset(cfg["dataset_path"])
    dotenv = LH.read_dotenv(REPO / ".env")
    if a.stage == "process-one":
        run_dir.mkdir(parents=True, exist_ok=True)
        print(process_question(cfg, run_dir, a.qid, dataset, dotenv))
    elif a.stage == "worker":
        qids = select_qids(cfg)[1:]  # shard the non-first questions
        mine = qids[a.shard::a.nshards]
        worker(cfg, run_dir, mine, dataset, dotenv)
    elif a.stage == "run":
        orchestrate(cfg, a.run_id)


if __name__ == "__main__":
    main()
