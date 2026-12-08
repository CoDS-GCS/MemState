"""Judge the MemState LoCoMo predictions with Mem0's exact judge (gpt-5, JSON mode).

Reuses the verbatim prompt in prompts/judge_prompt.txt (copied from the Mem0 harness).
Resumable. No MemState code involved — pure grading of results.jsonl vs gold.

Usage: judge.py <run_id>
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[2]
PROMPT_FILE = REPO / "benchmarks/locomo/prompts/judge_prompt.txt"
JUDGE_MODEL = "gpt-5-2025-08-07"
OPENAI_BASE = "https://api.openai.com/v1"
MAX_COMPLETION_TOKENS = 4096  # matches Mem0 llm_client.generate_structured default
RETRY_STATUS = {429, 500, 502, 503, 504, 529}

# LoCoMo category id -> Mem0 result label; Mem0 conv-0 per-category accuracy (top_200).
CAT_LABEL = {1: "multi-hop", 2: "temporal", 3: "open-domain", 4: "single-hop"}
MEM0_BASELINE = {  # 2026-11-10_1447-locomo-conv0-default (J=71.7%)
    "overall": (109, 152), 1: (27, 32), 2: (6, 37), 3: (13, 13), 4: (63, 70),
}
MEM0_SESSION_DATE = {  # 2026-11-14_0302-locomo-conv0-session-date (J=85.5%)
    "overall": (130, 152), 1: (27, 32), 2: (36, 37), 3: (13, 13), 4: (54, 70),
}


def read_dotenv(path: Path) -> dict[str, str]:
    env = {}
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def load_prompts() -> tuple[str, str]:
    txt = PROMPT_FILE.read_text()
    sys_block = txt.split("# <<<JUDGE_SYSTEM_PROMPT>>>\n", 1)[1].split("# <<<END_JUDGE_SYSTEM_PROMPT>>>", 1)[0]
    user_block = txt.split("# <<<JUDGE_USER_PROMPT>>>\n", 1)[1].split("# <<<END_JUDGE_USER_PROMPT>>>", 1)[0]
    # strip the single trailing newline added when writing the file
    system = sys_block[:-1] if sys_block.endswith("\n") else sys_block
    template = user_block[:-1] if user_block.endswith("\n") else user_block
    return system, template


def preprocess_answer(category: int, answer: str) -> str:
    """Mem0 preprocess_answer: category 3 -> text before first ';'."""
    if category == 3 and ";" in answer:
        return answer.split(";")[0].strip()
    return answer


def judge_call(client: httpx.Client, api_key: str, system: str, user: str) -> dict:
    payload = {
        "model": JUDGE_MODEL,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
        "max_completion_tokens": MAX_COMPLETION_TOKENS,
        # temperature omitted: gpt-5 accepts only its default (matches Mem0 _openai_chat_temperature_kwargs)
    }
    hdr = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    url = OPENAI_BASE + "/chat/completions"
    attempt = 0
    while True:
        try:
            r = client.post(url, headers=hdr, json=payload, timeout=120.0)
            if r.status_code == 200:
                return r.json()
            if r.status_code in RETRY_STATUS and attempt < 6:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:160]}")
            r.raise_for_status()
        except (httpx.TransportError, httpx.TimeoutException, RuntimeError) as e:
            attempt += 1
            if attempt >= 7:
                raise
            delay = min(3.0 * (2 ** (attempt - 1)), 60.0) + random.uniform(0, 1.5)
            print(f"[retry] judge attempt {attempt} after {type(e).__name__}: {str(e)[:120]}; sleep {delay:.1f}s", flush=True)
            time.sleep(delay)


def main() -> None:
    run_id = sys.argv[1]
    d = (REPO / "benchmarks/locomo/runs" / run_id).resolve()
    results = [json.loads(l) for l in (d / "results.jsonl").read_text().splitlines() if l.strip()]
    system, template = load_prompts()
    api_key = read_dotenv(REPO / ".env")["OPENAI_API_KEY"]

    judged_path = d / "judged.jsonl"
    done: set[int] = set()
    if judged_path.exists():
        for l in judged_path.read_text().splitlines():
            if l.strip():
                done.add(json.loads(l)["index"])
    mode = "a" if done else "w"
    print(f"[judge] {len(results)} predictions, model={JUDGE_MODEL}, resume: {len(done)} done", flush=True)

    with httpx.Client() as client, judged_path.open(mode) as jf:
        for r in results:
            idx = r["index"]
            if idx in done:
                continue
            cat = r["category"]
            gold = preprocess_answer(cat, str(r["gold"]))
            user = template.format(question=r["question"], answer=gold, response=r["prediction"])
            resp = judge_call(client, api_key, system, user)
            model = resp.get("model")
            usage = resp.get("usage") or {}
            content = resp["choices"][0]["message"]["content"]
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                parsed = {}
            label = str(parsed.get("label", "")).upper()
            correct = label == "CORRECT"
            rec = {
                "index": idx,
                "id": r.get("id"),
                "category": cat,
                "category_label": CAT_LABEL.get(cat),
                "verdict": "CORRECT" if correct else "WRONG",
                "score": 1.0 if correct else 0.0,
                "judge_reasoning": parsed.get("reasoning", ""),
                "gold_processed": gold,
                "prediction": r["prediction"],
                "tokens": {
                    "prompt": usage.get("prompt_tokens"),
                    "completion": usage.get("completion_tokens"),
                    "total": usage.get("total_tokens"),
                    "reasoning": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                },
                "model": model,
            }
            jf.write(json.dumps(rec, default=str) + "\n")
            jf.flush()
            done.add(idx)
            print(f"  q{idx+1}/{len(results)} cat{cat} {rec['verdict']} (model={model})", flush=True)

    # Summary
    judged = [json.loads(l) for l in judged_path.read_text().splitlines() if l.strip()]
    by_cat: dict[int, list[int]] = {}
    tot_c = tot_n = 0
    tok_p = tok_c = tok_t = 0
    models = set()
    for j in judged:
        by_cat.setdefault(j["category"], []).append(int(j["score"]))
        tot_c += int(j["score"]); tot_n += 1
        tk = j.get("tokens") or {}
        tok_p += tk.get("prompt") or 0; tok_c += tk.get("completion") or 0; tok_t += tk.get("total") or 0
        if j.get("model"):
            models.add(j["model"])

    def acc(c, n):
        return round(100.0 * c / n, 2) if n else None

    per_cat = {}
    for cat in sorted(by_cat):
        c = sum(by_cat[cat]); n = len(by_cat[cat])
        mb = MEM0_BASELINE.get(cat); ms = MEM0_SESSION_DATE.get(cat)
        per_cat[cat] = {
            "label": CAT_LABEL.get(cat),
            "memstate": {"correct": c, "total": n, "accuracy": acc(c, n)},
            "mem0_baseline": {"correct": mb[0], "total": mb[1], "accuracy": acc(*mb)},
            "mem0_session_date": {"correct": ms[0], "total": ms[1], "accuracy": acc(*ms)},
        }
    summary = {
        "run_id": run_id,
        "judge_model": JUDGE_MODEL,
        "judge_models_seen": sorted(models),
        "prompt_source": "Mem0 memory-benchmarks 59ce4ee (no-evidence variant); see prompts/judge_prompt.txt",
        "overall": {
            "memstate": {"correct": tot_c, "total": tot_n, "accuracy": acc(tot_c, tot_n)},
            "mem0_baseline": {"correct": 109, "total": 152, "accuracy": 71.71},
            "mem0_session_date": {"correct": 130, "total": 152, "accuracy": 85.53},
        },
        "per_category": per_cat,
        "judge_tokens": {"prompt": tok_p, "completion": tok_c, "total": tok_t},
    }
    (d / "judge_summary.json").write_text(json.dumps(summary, indent=2, default=str))

    # Print table
    print("\n=== JUDGE SUMMARY (J-accuracy %, conv 0, cat 1-4) ===")
    print(f"{'category':<14}{'n':>4}  {'MemState':>9}  {'Mem0 base':>10}  {'Mem0 sess-date':>15}")
    for cat in sorted(per_cat):
        p = per_cat[cat]
        print(f"{p['label']:<14}{p['memstate']['total']:>4}  "
              f"{p['memstate']['accuracy']:>8}%  {p['mem0_baseline']['accuracy']:>9}%  {p['mem0_session_date']['accuracy']:>14}%")
    o = summary["overall"]
    print(f"{'OVERALL':<14}{o['memstate']['total']:>4}  "
          f"{o['memstate']['accuracy']:>8}%  {o['mem0_baseline']['accuracy']:>9}%  {o['mem0_session_date']['accuracy']:>14}%")


if __name__ == "__main__":
    main()
