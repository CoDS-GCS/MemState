# q29 — When did Melanie go to the pottery workshop?

- **category:** 2 (temporal)
- **gold:** `The Friday before 15 July 2023`
- **prediction:** `She went on Friday, October 20, 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date (Oct 20, 2023) does not match the gold date (the Friday before July 15, 2023—July 14, 2023) and is not within the 14-day tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D8:2** (chunk [69]): “Melanie: Hey Caroline, it's been super busy here. So much since we talked! Last Fri I finally took my kids to a pottery workshop. We all made our own pots, it was fun and therapeutic!”
    - append `recent_message` = "Hey Mel, what's up? Been a busy week since we talked." → **Caroline.recent_message** h[1]/3 (older revision)
    - append `pottery_fan` = "Took my kids to a pottery workshop last Friday; we all made our own pots and it was fun and therapeutic." → **Melanie.pottery_fan** h[0]/4 (current)
    - append `pottery_image_description` = "A photography of a group of children making clay sculptures in a classroom." → **Melanie.pottery_image_description** h[3]/5 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Melanie go to the pottery workshop?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_topic_schema']
- **read_evidence_field:** yes ['get_topic_schema(detail=current)']
- final answer: `She went on Friday, October 20, 2023.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._