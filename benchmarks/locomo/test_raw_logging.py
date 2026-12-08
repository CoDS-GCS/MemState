"""Task-4 test: exercise raw per-call logging on ONE ingest chunk + ONE answer question.

Makes real API calls (OpenRouter gpt-oss-120b for ingest, OpenAI gpt-5 for answer),
writes the raw trace to a throwaway dir, and prints its structure. Not part of a benchmark run.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from benchmarks.locomo import harness as H
from benchmarks.locomo.data_utils import build_chunks, load_conversation, sessions_chrono

CFG = H.load_config(str(REPO / "benchmarks/locomo/config.yaml"))
DOTENV = H.read_dotenv(REPO / ".env")
WORK = Path("/tmp/claude-1000/-shared-mnt-loubna-MemStateBench/raw_log_test")


def run():
    import shutil
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True, exist_ok=True)

    conv = load_conversation(CFG["data_path"], CFG["conv_idx"])
    convo = conv["conversation"]
    sess = [s for s in sessions_chrono(conv) if s["session_num"] == 1]
    chunk = build_chunks(sess, speaker_a=convo["speaker_a"], speaker_b=convo["speaker_b"],
                         feeding_mode="A", lines_per_chunk=2)[0]
    last_date = sess[-1]["date"]

    # ---- INGEST one chunk (OpenRouter) ----
    ing = CFG["ingest"]; k = DOTENV[ing["key_env"]]
    os.environ["MEMSTATE_GROQ_BASE_URL"] = ing["base_url"]
    os.environ["MEMSTATE_GROQ_MODEL"] = ing["model"]
    os.environ["GROQ_API_KEY"] = k
    os.environ["MEMSTATE_GROQ_API_KEY"] = k
    H.install_usage_hook()
    H.set_raw_trace(WORK, "ingest")
    from memstate.config import get_settings
    store = H.fresh_store(str(WORK / "memstate.kuzu"))
    settings = get_settings()
    H.set_raw_context(stage="ingest", chunk_index=0, session_num=1)
    reply, tool_log, model, usage, lat = H.chat_once(
        store, settings, messages=[{"role": "user", "content": chunk["text"]}],
        model=None, intent="ingest", max_rounds=32, intent_turns=8)
    print(f"[ingest] 1 chunk -> rounds(usage.llm_calls)={H.sum_usage(usage)['llm_calls']} tools={len(tool_log)} {lat}s")

    # ---- ANSWER one question (OpenAI gpt-5) ----
    ans = CFG["answer"]; k2 = DOTENV[ans["key_env"]]
    os.environ["MEMSTATE_GROQ_BASE_URL"] = ans["base_url"]
    os.environ["MEMSTATE_GROQ_MODEL"] = ans["model"]
    os.environ["GROQ_API_KEY"] = k2
    os.environ["MEMSTATE_GROQ_API_KEY"] = k2
    H.install_usage_hook()
    H.set_raw_trace(WORK, "answer")
    store2 = H.fresh_store(str(WORK / "memstate.kuzu"))
    settings2 = get_settings()
    question = "What did Caroline research?"
    H.set_raw_context(stage="answer", index=0, id="test_q0")
    reply2, tlog2, model2, usage2, lat2 = H.chat_once(
        store2, settings2, messages=[{"role": "user", "content": f"Reference date: {last_date}\n{question}"}],
        model=ans["model"], intent="query", max_rounds=32, intent_turns=8)
    print(f"[answer] 1 question -> rounds={H.sum_usage(usage2)['llm_calls']} tools={len(tlog2)} {lat2}s ; pred={reply2[:60]!r}")

    # ---- inspect the trace ----
    print("\n=== fixed_blobs.json (stored once, referenced by hash) ===")
    blobs = json.loads((WORK / "fixed_blobs.json").read_text())
    for h, b in blobs.items():
        c = b["content"]
        size = len(c) if isinstance(c, str) else len(json.dumps(c))
        print(f"  {h}  kind={b['kind']:<13} ~{size} chars")

    for stage in ("ingest", "answer"):
        recs = [json.loads(l) for l in (WORK / f"raw_calls_{stage}.jsonl").read_text().splitlines() if l.strip()]
        print(f"\n=== raw_calls_{stage}.jsonl : {len(recs)} model-call records ===")
        r0 = recs[0]
        print("  record keys:", list(r0.keys()))
        print("  ctx:", r0["ctx"], "| round:", r0["round"])
        print("  ts_before:", r0["ts_before"], "ts_after:", r0["ts_after"], "latency_s:", r0["latency_s"])
        print("  request.params:", r0["request"]["params"])
        print("  request.tools (by hash):", r0["request"]["tools"])
        sysmsg = [m for m in r0["request"]["messages"] if m.get("role") == "system"]
        print("  system msg dereferenced:", sysmsg[0] if sysmsg else None)
        print("  request.messages roles:", [m.get("role") for m in r0["request"]["messages"]])
        resp = r0["response"]
        u = resp.get("usage") or {}
        print("  response.finish_reason:", resp["finish_reason"], "| model:", resp["model"], "| provider:", resp["provider"])
        print("  response.tool_calls[0]:", resp["tool_calls"][0] if resp["tool_calls"] else None)
        print("  response.content (text this round):", (resp["content"] or "")[:80])
        print("  usage.cached_tokens:", (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
              "| usage.reasoning_tokens:", (u.get("completion_tokens_details") or {}).get("reasoning_tokens"))
        # last round text (final answer / reply)
        print("  LAST round content:", (recs[-1]["response"]["content"] or "")[:80])
    shutil.rmtree(WORK, ignore_errors=True)
    print("\n(cleaned up throwaway dir)")


if __name__ == "__main__":
    run()
