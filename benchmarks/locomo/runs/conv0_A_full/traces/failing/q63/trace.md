# q63 — When is Caroline's youth center putting on a talent show?

- **category:** 2 (temporal)
- **gold:** `September 2023`
- **prediction:** `Next month from that date—November 2023. I don’t have the exact day yet.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer states November 2023, which does not match the gold date of September 2023 and is not within the allowed tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D15:11** (chunk [162]): “Caroline: We're putting together a talent show for the kids next month. I'm looking forward to seeing how much fun everyone has and how proud they'll feel of their talents!”
    - append `upcoming_talent_show` = "Planning a talent show for the kids next month, excited for the fun and pride they'll feel showcasing their talents." → **Caroline.upcoming_talent_show** h[0]/1 (current)
    - append `live_music_preference` = "Loves live music and looks forward to hearing about the talent show." → **Caroline.live_music_preference** h[0]/1 (current)
    - append `talent_show_plan` = "Organizing a talent show for the kids next month, excited for the fun and pride they'll feel showcasing their talents." → **Caroline.talent_show_plan** h[0]/1 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When is Caroline's youth center putting on a talent show?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(upcoming_talent_show)', 'memory_get_field(talent_show_plan)']
- final answer: `Next month from that date—November 2023. I don’t have the exact day yet.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._