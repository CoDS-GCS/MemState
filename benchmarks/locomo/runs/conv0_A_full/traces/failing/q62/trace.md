# q62 — When did Melanie go to the park?

- **category:** 2 (temporal)
- **gold:** `27 August 2023`
- **prediction:** `21 October 2023. I don’t have a specific time—just that it was the day before.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date (21 October 2023) does not match the gold date (27 August 2023) and is well outside the 14-day tolerance, so no correct items are present.

## 1. Evidence → chunk → what MemState ingested

- **D15:2** (chunk [157]): “Melanie: Hey Caroline! Since we last spoke, I took my kids to a park yesterday. They had fun exploring and playing. It was nice seeing them have a good time outdoors. Time flies, huh? What's new with you?”
    - append `park_visit` = "Took kids to a park yesterday; they had fun exploring and playing outdoors." → **Melanie.park_visit** h[1]/2 (older revision)
    - append `image_description` = "Photo of a playground with a climbing net and a slide where kids are climbing and sliding." → **Melanie.image_description** h[1]/5 (older revision)
    - append `has_kids` = "True" → **Melanie.has_kids** h[0]/1 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Melanie go to the park?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(park_visit)']
- final answer: `21 October 2023. I don’t have a specific time—just that it was the day before.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._