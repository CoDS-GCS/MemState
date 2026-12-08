"""Answer-stage token breakdown for conv0_A_full (no LLM calls).

Every number is either (a) read from results.jsonl API usage fields [EXACT], or
(b) counted from the exact logged text with tiktoken o200k_base [APPROXIMATE —
raw-text counts exclude OpenAI's per-message/per-tool formatting overhead], or
(c) NOT RECORDED.

Per-round averages use rounds == usage.llm_calls (recorded number of model calls).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import tiktoken

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
RUN = REPO / "benchmarks/locomo/runs/conv0_A_full"
ENC = tiktoken.get_encoding("o200k_base")  # tiktoken maps gpt-5 -> o200k_base


def tok(s: str) -> int:
    return len(ENC.encode(s))


def fixed_text_tokens() -> dict:
    """System prompt + tool schemas actually sent on the query path (same every round)."""
    from memstate.llm.tools_schema import build_chat_system_prompt, tools_for_intent_route

    system = build_chat_system_prompt("query")
    tools = tools_for_intent_route("query")
    sys_t = tok(system)
    tools_t = tok(json.dumps(tools))
    return {"system_prompt": sys_t, "tool_schemas": tools_t, "fixed_total": sys_t + tools_t,
            "n_tools": len(tools)}


def main():
    res = [json.loads(l) for l in (RUN / "results.jsonl").read_text().splitlines() if l.strip()]
    fx = fixed_text_tokens()
    FIXED = fx["fixed_total"]

    # Recorded (exact) API sums
    sum_prompt = sum(r["usage"]["prompt_tokens"] for r in res)
    sum_completion = sum(r["usage"]["completion_tokens"] for r in res)
    sum_total = sum(r["usage"]["total_tokens"] for r in res)
    sum_reasoning = sum(r["usage"]["reasoning_tokens"] for r in res)
    sum_rounds = sum(r["usage"]["llm_calls"] for r in res)
    nq = len(res)

    # Calculated (approximate, tiktoken) per-round prompt composition, reconstructing
    # the message growth: round r (1..rounds) resends system+tools+question + the
    # assistant tool-call msgs and tool results of tool calls 1..r-1 (parallel off).
    fixed_per_round = []      # constant FIXED each round
    question_per_round = []
    resent_per_round = []
    recon_prompt_per_q = []
    for r in res:
        q_tok = tok(r["message_sent"])
        pairs = []  # (callmsg_tok, result_tok) in order
        for tc in r["tool_calls"]:
            call_tok = tok(json.dumps({"name": tc["tool"], "arguments": tc["args"]}))
            res_tok = tok(json.dumps(tc["result"], ensure_ascii=False))
            pairs.append((call_tok, res_tok))
        rounds = r["usage"]["llm_calls"]
        recon_q = 0
        for rd in range(1, rounds + 1):
            prior = pairs[: rd - 1]
            resent = sum(a + b for a, b in prior)
            fixed_per_round.append(FIXED)
            question_per_round.append(q_tok)
            resent_per_round.append(resent)
            recon_q += FIXED + q_tok + resent
        recon_prompt_per_q.append(recon_q)

    def mean(xs):
        return round(sum(xs) / len(xs), 1) if xs else None

    recon_prompt_total = sum(recon_prompt_per_q)
    coverage = round(100.0 * recon_prompt_total / sum_prompt, 1) if sum_prompt else None

    rows = [
        # component, per_round_avg, unit, source, recorded?/calc, exact/approx
        ["PROMPT tokens / round (API)", round(sum_prompt / sum_rounds, 1), "tok",
         "results.jsonl usage.prompt_tokens / usage.llm_calls (summed)", "recorded", "exact"],
        ["  • fixed: system prompt", fx["system_prompt"], "tok",
         "token_breakdown.fixed_text_tokens() on build_chat_system_prompt('query')", "calculated", "approx"],
        ["  • fixed: tool schemas", fx["tool_schemas"], "tok",
         f"token_breakdown.fixed_text_tokens() on tools_for_intent_route('query') ({fx['n_tools']} tools, json.dumps)", "calculated", "approx"],
        ["  • question (resent each round)", mean(question_per_round), "tok",
         "token_breakdown: tok(results.jsonl message_sent), per round", "calculated", "approx"],
        ["  • earlier tool-call msgs + results resent", mean(resent_per_round), "tok",
         "token_breakdown: tok(results.jsonl tool_calls[].args/.result), cumulative per round", "calculated", "approx"],
        ["  • cached prompt tokens", None, "tok",
         "usage.prompt_tokens_details.cached_tokens — NOT RECORDED (dropped by sum_usage)", "NOT RECORDED", ""],
        ["  • uncached prompt tokens", None, "tok",
         "prompt_tokens - cached_tokens — NOT RECORDED (cached unknown)", "NOT RECORDED", ""],
        ["COMPLETION tokens / round (API)", round(sum_completion / sum_rounds, 1), "tok",
         "results.jsonl usage.completion_tokens / usage.llm_calls (summed)", "recorded", "exact"],
        ["  • reasoning tokens / round", round(sum_reasoning / sum_rounds, 1), "tok",
         "results.jsonl usage.reasoning_tokens / usage.llm_calls (summed)", "recorded", "exact"],
        ["  • visible output / round", round((sum_completion - sum_reasoning) / sum_rounds, 1), "tok",
         "(usage.completion_tokens - usage.reasoning_tokens) / usage.llm_calls", "calculated", "exact-arith"],
        ["TOTAL tokens / round (API)", round(sum_total / sum_rounds, 1), "tok",
         "results.jsonl usage.total_tokens / usage.llm_calls (summed)", "recorded", "exact"],
    ]

    out = {
        "note": "Per-round averages over all answer model-calls (rounds = usage.llm_calls). "
                "tiktoken o200k_base used for text counts (gpt-5 maps to o200k_base); these are "
                "APPROXIMATE because raw-text counts omit OpenAI message/tool-call formatting overhead.",
        "n_questions": nq,
        "total_rounds_all_questions": sum_rounds,
        "fixed_text_tokens": fx,
        "reconstructed_vs_recorded_prompt": {
            "reconstructed_prompt_tokens_total": recon_prompt_total,
            "recorded_prompt_tokens_total": sum_prompt,
            "reconstruction_coverage_pct": coverage,
            "note": "coverage <100% is the formatting/overhead + tokenizer gap not captured by raw-text counts",
        },
        "per_round": [
            {"component": c, "value": v, "unit": u, "source": s, "recorded": rec, "exactness": ex}
            for (c, v, u, s, rec, ex) in rows
        ],
        "cached_prompt_tokens": "NOT RECORDED",
    }

    rs_path = RUN / "run_summary.json"
    rs = json.loads(rs_path.read_text())
    rs["answer_token_breakdown"] = out
    rs_path.write_text(json.dumps(rs, indent=2, default=str))

    w = max(len(r[0]) for r in rows) + 1
    print(f"Answer-stage token breakdown — conv0_A_full ({nq} Q, {sum_rounds} model-calls total)\n")
    print(f"{'component':<{w}}{'per-round':>11}  {'rec/calc':<12}{'exact?':<11}source")
    for c, v, u, s, rec, ex in rows:
        val = "" if v is None else f"{v}"
        print(f"{c:<{w}}{val:>11}  {rec:<12}{ex:<11}{s}")
    print(f"\nReconstructed prompt covers {coverage}% of recorded prompt_tokens "
          f"({recon_prompt_total} vs {sum_prompt}).")
    print("Written to run_summary.json -> answer_token_breakdown")


if __name__ == "__main__":
    main()
