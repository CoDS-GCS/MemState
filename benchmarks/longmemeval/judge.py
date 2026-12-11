"""Judge MemState LongMemEval predictions with Mem0's exact LME judge (gpt-5, yes/no).

Verbatim prompt from prompts/judge_prompt.txt. Free-text output; verdict parsed exactly as
Mem0's llm_client._parse_yes_no_judgment. Resumable. Usage: judge.py <run_id> [--config c.yaml]
"""
from __future__ import annotations

import json
import random
import re
import sys
import time
from pathlib import Path

import httpx
import yaml

REPO = Path(__file__).resolve().parents[2]
PROMPT_FILE = REPO / "benchmarks/longmemeval/prompts/judge_prompt.txt"
RETRY_STATUS = {429, 500, 502, 503, 504, 529}
CAT_ORDER = ["knowledge-update", "multi-session", "single-session-assistant",
             "single-session-preference", "single-session-user", "temporal-reasoning"]
# Mem0 lme_C_sessiondate_oss120b_60q recorded top_200 (runs/.../longmemeval_results_20261206_065657.json)
MEM0_LME_C = {"overall": (59, 60), "knowledge-update": (10, 10), "multi-session": (9, 10),
              "single-session-assistant": (10, 10), "single-session-preference": (10, 10),
              "single-session-user": (10, 10), "temporal-reasoning": (10, 10)}


def read_dotenv(path):
    env = {}
    for raw in Path(path).read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def load_prompt():
    txt = PROMPT_FILE.read_text()
    block = txt.split("# <<<JUDGE_PROMPT>>>\n", 1)[1].split("# <<<END_JUDGE_PROMPT>>>", 1)[0]
    return block[:-1] if block.endswith("\n") else block


def parse_yes_no(raw: str) -> bool:
    """Exact copy of Mem0 llm_client._parse_yes_no_judgment."""
    text = raw.strip()
    if not text:
        return False
    after_cot = re.split(r"</judge_thinking>|</thinking>", text, flags=re.IGNORECASE)
    region = after_cot[-1].strip() if after_cot else text
    lines = [l.strip().lower() for l in region.splitlines() if l.strip()]
    for l in reversed(lines):
        if l == "yes":
            return True
        if l == "no":
            return False
    toks = re.findall(r"\b(yes|no)\b", region.lower())
    if toks:
        return toks[-1] == "yes"
    return text.lower().startswith("yes")


def judge_call(client, api_key, model, user):
    payload = {"model": model, "messages": [{"role": "user", "content": user}]}
    # temperature omitted (Mem0 sends 0; gpt-5 accepts only default)
    hdr = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    url = "https://api.openai.com/v1/chat/completions"
    attempt = 0
    while True:
        try:
            r = client.post(url, headers=hdr, json=payload, timeout=180.0)
            if r.status_code == 200:
                return r.json()
            if r.status_code in RETRY_STATUS and attempt < 6:
                raise RuntimeError(f"HTTP {r.status_code}")
            r.raise_for_status()
        except (httpx.TransportError, httpx.TimeoutException, RuntimeError) as e:
            attempt += 1
            if attempt >= 7:
                raise
            time.sleep(min(3 * 2 ** (attempt - 1), 60) + random.uniform(0, 1.5))


def main():
    run_id = sys.argv[1]
    cfg_path = sys.argv[sys.argv.index("--config") + 1] if "--config" in sys.argv \
        else str(REPO / "benchmarks/longmemeval/config.yaml")
    cfg = yaml.safe_load(Path(cfg_path).read_text())
    d = (REPO / cfg["runs_dir"] / run_id).resolve()
    model = cfg.get("judge", {}).get("model", "gpt-5")
    api_key = read_dotenv(REPO / ".env")[cfg.get("judge", {}).get("key_env", "OPENAI_API_KEY")]
    template = load_prompt()

    results = [json.loads(l) for l in (d / "results.jsonl").read_text().splitlines() if l.strip()]
    judged_path = d / "judged.jsonl"
    done = set()
    if judged_path.exists():
        done = {json.loads(l)["question_id"] for l in judged_path.read_text().splitlines() if l.strip()}
    print(f"[judge] {len(results)} predictions, model={model}, resume {len(done)}", flush=True)
    with httpx.Client() as client, judged_path.open("a" if done else "w") as jf:
        for r in results:
            if r["question_id"] in done:
                continue
            user = template.format(question=r["question"], answer=str(r["gold"]), response=r["prediction"])
            resp = judge_call(client, api_key, model, user)
            raw = resp["choices"][0]["message"]["content"] or ""
            correct = parse_yes_no(raw)
            usage = resp.get("usage") or {}
            jf.write(json.dumps({
                "question_id": r["question_id"], "question_type": r["question_type"],
                "is_abstention": r.get("is_abstention"),
                "verdict": "PASS" if correct else "FAIL", "score": 1.0 if correct else 0.0,
                "judge_raw": raw, "model": resp.get("model"),
                "tokens": {"prompt": usage.get("prompt_tokens"), "completion": usage.get("completion_tokens"),
                           "total": usage.get("total_tokens"),
                           "reasoning": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")},
            }, default=str) + "\n")
            jf.flush()
            print(f"  {r['question_id']} [{r['question_type']}] {'PASS' if correct else 'FAIL'}", flush=True)

    # summary
    judged = [json.loads(l) for l in judged_path.read_text().splitlines() if l.strip()]
    by = {}
    for j in judged:
        by.setdefault(j["question_type"], []).append(int(j["score"]))
    tot_c = sum(int(j["score"]) for j in judged)
    n = len(judged)
    abst = [j for j in judged if j.get("is_abstention")]

    def acc(c, t):
        return round(100 * c / t, 2) if t else None

    per = {}
    for t in CAT_ORDER:
        s = by.get(t, [])
        mb = MEM0_LME_C.get(t)
        per[t] = {"memstate": {"correct": sum(s), "total": len(s), "accuracy": acc(sum(s), len(s))},
                  "mem0_lme_C": {"correct": mb[0], "total": mb[1], "accuracy": acc(*mb)}}
    summary = {
        "run_id": run_id, "judge_model": model,
        "judge_models_seen": sorted({j["model"] for j in judged if j.get("model")}),
        "prompt_source": "Mem0 memory-benchmarks 59ce4ee LME judge (verbatim); prompts/judge_prompt.txt",
        "overall": {"memstate": {"correct": tot_c, "total": n, "accuracy": acc(tot_c, n)},
                    "mem0_lme_C": {"correct": 59, "total": 60, "accuracy": 98.33}},
        "per_question_type": per,
        "abstention": {"correct": sum(int(j["score"]) for j in abst), "total": len(abst)},
        "judge_tokens": {"total": sum((j.get("tokens") or {}).get("total") or 0 for j in judged)},
    }
    (d / "judge_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print("\n=== LongMemEval J-accuracy (MemState vs Mem0 lme_C) ===")
    print(f"{'type':<28}{'MemState':>12}{'Mem0 lme_C':>12}")
    for t in CAT_ORDER:
        print(f"{t:<28}{str(per[t]['memstate']['accuracy'])+'%':>12}{str(per[t]['mem0_lme_C']['accuracy'])+'%':>12}")
    print(f"{'OVERALL':<28}{str(summary['overall']['memstate']['accuracy'])+'%':>12}{'98.33%':>12}")


if __name__ == "__main__":
    main()
