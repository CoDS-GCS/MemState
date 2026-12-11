# q20 — When did Melanie go to the museum?

- **category:** 2 (temporal)
- **gold:** `5 July 2023`
- **prediction:** `October 21, 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date (October 21, 2023) does not match the gold date (5 July 2023) and is far outside the 14-day tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D6:4** (chunk [48]): “Melanie: That's awesome, Caroline! Congrats on following your dreams. Yesterday I took the kids to the museum - it was so cool spending time with them and seeing their eyes light up!”
    - append `career_interest` = "Looking into counseling or mental health work more; passionate about helping people and making a positive impact; it's t" → **Caroline.career_interest** h[1]/5 (older revision)
    - append `activity` = "Took the kids to a museum, enjoying a dinosaur exhibit and watching them laugh in the water play area." → **Melanie.activity** h[0]/4 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Melanie go to the museum?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_topic_schema', 'memory_get_topic']
- **read_evidence_field:** yes ['get_topic(all fields)']
- final answer: `October 21, 2023.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._