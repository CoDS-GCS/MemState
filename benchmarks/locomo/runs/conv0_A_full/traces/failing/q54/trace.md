# q54 — When did Caroline draw a self-portrait?

- **category:** 2 (temporal)
- **gold:** `The week before 23 August 2023`
- **prediction:** `I don’t know when she drew it—I only have that she made a self‑portrait painting.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The response gives no time frame for when the self-portrait was drawn, failing to match 'the week before 23 August 2023.'

## 1. Evidence → chunk → what MemState ingested

- **D13:11** (chunk [135]): “Caroline: Painting's great for expressing myself. I love creating art! Here's a recent self-portrait I made last week.”
    - append `painting_comment` = "Painting's great for expressing myself. I love creating art!" → **Caroline.painting_comment** h[4]/10 (older revision)
    - append `painting_title` = "self-portrait" → **Caroline.painting_title** h[0]/2 (current)
    - append `image_description` = "self-portrait painting vibrant colors. The image shows a woman with a blue face." → **Caroline.image_description** h[4]/11 (older revision)
    - append `painting_response` = "Caroline, that's great! The blue's really powerful, huh? How'd you feel while painting it?" → **Melanie.painting_response** h[2]/4 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline draw a self-portrait?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_topic', 'memory_get_topic_schema']
- **read_evidence_field:** yes ['get_topic(all fields)']
- final answer: `I don’t know when she drew it—I only have that she made a self‑portrait painting.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._