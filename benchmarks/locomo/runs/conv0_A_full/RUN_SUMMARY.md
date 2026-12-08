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