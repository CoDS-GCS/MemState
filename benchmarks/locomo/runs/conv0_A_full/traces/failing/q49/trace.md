# q49 — When did Caroline and Melanie go to a pride fesetival together?

- **category:** 2 (temporal)
- **gold:** `2022`
- **prediction:** `I don’t know of a time when Caroline and Melanie went to a pride festival together. Caroline mentioned going to one on Friday, Oct 20, 2023 (relative to your reference date) and also “last year” with friends, but not with Melanie.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The gold answer is 2022, but the generated answer denies any such event and does not mention 2022, providing no correct item.

## 1. Evidence → chunk → what MemState ingested

- **D12:15** (chunk [126]): “Caroline: I'm always here for you, Mel! We had a blast last year at the Pride fest. Those supportive friends definitely make everything worth it!”
    - append `pride_parade_experience` = "Had a blast last year at the Pride fest with supportive friends, making everything worth it." → **Caroline.pride_parade_experience** h[0]/7 (current)
    - append `summer_plans` = "Wants to do a family outing this summer." → **Melanie.summer_plans** h[0]/2 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline and Melanie go to a pride fesetival together?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(pride_parade_experience)']
- final answer: `I don’t know of a time when Caroline and Melanie went to a pride festival together. Caroline mentioned going to one on Friday, Oct 20, 2023 (relative to your reference date) and also “last year” with friends, but not with Melanie.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._