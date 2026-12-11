# Run summary — conv0_A_full (MemState LoCoMo conv 0 baseline, mode A)

Unmodified MemState behaviour. Ingest = gpt-oss-120b via OpenRouter; answer = gpt-5 via OpenAI. No judge.

- **Questions:** 152 total — by category cat1:32, cat2:37, cat3:13, cat4:70
- **Reference date (answer):** 9:55 am on 22 October, 2023
- **Topics:** 2
- **Fields:** 298 = 233 real facts + 65 chatter
- **Field history entries:** 601
- **Relationships (RELATED edges):** 1
- **/v1/query probe non-empty:** 0/152 (chat-ingested topics carry no embeddings)

## Per-topic facts vs chatter
| topic | facts | chatter | fields | history |
|---|---|---|---|---|
| Caroline | 128 | 29 | 157 | 299 |
| Melanie | 105 | 36 | 141 | 302 |

## Tool-call census
| stage | census |
|---|---|
| ingest | {'memory_append_field': 601, 'memory_get_topic_schema': 388, 'memory_list_topics': 225, 'memory_get_field': 76, 'memory_create_topic': 6, 'memory_update_topic': 5, 'memory_delete_topic': 4, 'memory_topics_schema_page': 2, 'memory_get_topic': 2, 'memory_add_relationship': 1} |
| answer | {'memory_get_field': 345, 'memory_get_topic_schema': 185, 'memory_list_topics': 152, 'memory_get_topic': 42, 'memory_get_field_history': 20, 'memory_graph_snapshot': 2} |

## Tokens, time, cost
| stage | llm_calls | prompt_tok | completion_tok | total_tok | time | cost USD |
|---|---|---|---|---|---|---|
| ingest | 1487 | 14103822 | 268277 | 14372099 | 0h41m41s | 1.070735 (OpenRouter actual) |
| answer | 898 | 8933486 | 426232 | 9359718 | 1h46m50s | 15.4292 (gpt-5 est) |

- **Total time (sum of call latencies):** 2h28m31s
- **Total cost (est):** $16.4999
- **Ingest tool-round-cap hits:** 0 · **Answer cap hits:** 0

_No judge/accuracy in this run — predictions are in results.jsonl for later scoring._
## Answer-stage per-question timing (152 Q)

_LLM time = total latency − measured DB/tool time. Per-model-call latencies were not persisted, so DB/tool time was measured by replaying each question's logged read-tool calls against a copy of the post-ingest DB (local reads, no LLM)._

| metric | mean | p50 | p95 | min | max |
|---|---|---|---|---|---|
| total latency (s) | 42.174 | 35.0145 | 87.1448 | 9.949 | 124.438 |
| LLM+overhead (s) | 42.1596 | 35.0008 | 87.1176 | 9.944 | 124.4123 |
| tool/DB time (s) | 0.0144 | 0.0119 | 0.0311 | 0.0005 | 0.0626 |
| tool calls | 4.9079 | 4.0 | 11.0 | 1 | 14 |
| LLM calls (rounds) | 5.9079 | 5.0 | 12.0 | 2 | 15 |
| tokens | 61577.0921 | 43425.5 | 166487.0 | 6893 | 279269 |

- Tool/DB time is **0.03%** of total latency (mean) — gpt-5 generation dominates.
- Per-question DB copy on disk: **4.5 MB data (memstate.kuzu) + 16 MB WAL = ~20.5 MB per per-question copy**; copies are **deleted after each question** (`answer_dbs/` is empty).

## Answer-stage token breakdown — per round, averaged over questions

_152 questions, 898 model-calls total (rounds = usage.llm_calls). tiktoken **o200k_base** (gpt-5 maps to it); text counts are **approximate** — they omit OpenAI message/tool formatting overhead. Reconstructed prompt covers 102.1% of recorded prompt_tokens._

| component | per-round | rec/calc | exact? | source |
|---|---|---|---|---|
| PROMPT tokens / round (API) | 9948.2 | recorded | exact | results.jsonl usage.prompt_tokens / usage.llm_calls (summed) |
|   • fixed: system prompt | 1722 | calculated | approx | token_breakdown.fixed_text_tokens() on build_chat_system_prompt('query') |
|   • fixed: tool schemas | 1376 | calculated | approx | token_breakdown.fixed_text_tokens() on tools_for_intent_route('query') (7 tools, json.dumps) |
|   • question (resent each round) | 27.1 | calculated | approx | token_breakdown: tok(results.jsonl message_sent), per round |
|   • earlier tool-call msgs + results resent | 7035.9 | calculated | approx | token_breakdown: tok(results.jsonl tool_calls[].args/.result), cumulative per round |
|   • cached prompt tokens |  | NOT RECORDED |  | usage.prompt_tokens_details.cached_tokens — NOT RECORDED (dropped by sum_usage) |
|   • uncached prompt tokens |  | NOT RECORDED |  | prompt_tokens - cached_tokens — NOT RECORDED (cached unknown) |
| COMPLETION tokens / round (API) | 474.6 | recorded | exact | results.jsonl usage.completion_tokens / usage.llm_calls (summed) |
|   • reasoning tokens / round | 427.5 | recorded | exact | results.jsonl usage.reasoning_tokens / usage.llm_calls (summed) |
|   • visible output / round | 47.2 | calculated | exact-arith | (usage.completion_tokens - usage.reasoning_tokens) / usage.llm_calls |
| TOTAL tokens / round (API) | 10422.8 | recorded | exact | results.jsonl usage.total_tokens / usage.llm_calls (summed) |

### Per-model-call latency (Task 2)

- **This run:** NOT RECORDED (only per-question total latency_s in results.jsonl; per-round latencies were computed in-memory by install_usage_hook but not persisted)
- **Retrieval-vs-answer split:** NOT AVAILABLE for this run (needs per-round latency)
- **Future runs:** harness.py now persists results.jsonl[].llm_rounds[].latency_s (round_records(); timestamps before/after each model call in install_usage_hook), so future runs can split retrieval time (rounds 1..n-1 latency + DB time) from answer time (last round latency). Not backfilled.

## Cost (billed, provider dashboards, all runs Dec 7–8)

Covers smoke tests, connectivity checks, the full conv-0 run, and the judge:

| provider | amount |
|---|---|
| OpenAI | $0.37 + $9.30 = **$9.67** |
| OpenRouter | **$1.37** |
| **Total** | **$11.04** |

- **Judge ≈ $0.56** — *calculated: $9.30 after judge minus $8.74 before.*
