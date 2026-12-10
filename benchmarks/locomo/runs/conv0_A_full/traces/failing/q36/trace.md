# q36 — When did Caroline join a mentorship program?

- **category:** 2 (temporal)
- **gold:** `The weekend before 17 July 2023`
- **prediction:** `The prior weekend—around October 14–15, 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer gives a date in mid-October 2023, which does not match or fall within tolerance of the gold answer’s “weekend before 17 July 2023.”

## 1. Evidence → chunk → what MemState ingested

- **D9:2** (chunk [89]): “Caroline: Hey Melanie! That sounds great! Last weekend I joined a mentorship program for LGBTQ youth - it's really rewarding to help the community.”
    - append `mentorship_program` = "Joined a mentorship program for LGBTQ youth last weekend; found it rewarding to help the community." → **Caroline.mentorship_program** h[2]/3 (older revision)
    - append `weekend_activity` = "Had a quiet weekend after camping with family two weekends ago; hung out with the kids." → **Melanie.weekend_activity** h[0]/1 (current)
    - append `camping_with_family` = "True" → **Melanie.camping_with_family** h[0]/1 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline join a mentorship program?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(mentorship_program)']
- final answer: `The prior weekend—around October 14–15, 2023.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._