# q17 — When is Caroline going to the transgender conference?

- **category:** 2 (temporal)
- **gold:** `July 2023`
- **prediction:** `She said she’s going this month. With your reference date, that means October 2023—but I don’t have the exact day.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer gives October 2023, which does not match the gold answer of July 2023 and is far outside the allowed date tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D5:13** (chunk [45]): “Caroline: Thanks Mel! I'm going to a transgender conference this month. I'm so excited to meet other people in the community and learn more about advocacy. It's gonna be great!”
    - append `upcoming_conference` = "Attending a transgender conference this month, excited to meet community and learn advocacy." → **Caroline.upcoming_conference** h[0]/1 (current)
    - append `conference_support` = "Wished Caroline a great time at the transgender conference and encouraged learning and fun." → **Melanie.conference_support** h[0]/1 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When is Caroline going to the transgender conference?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(upcoming_conference)']
- final answer: `She said she’s going this month. With your reference date, that means October 2023—but I don’t have the exact day.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._