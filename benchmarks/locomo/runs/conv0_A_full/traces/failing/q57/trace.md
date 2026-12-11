# q57 — When did Caroline encounter people on a hike and have a negative experience?

- **category:** 2 (temporal)
- **gold:** `The week before 25 August 2023`
- **prediction:** `I don’t have a date or time for that. I only know it happened during a hike when she encountered a group of religious conservatives who said something upsetting.`
- **verdict:** WRONG
- **judge reasoning (recorded):** It provides no date or time and thus does not match the gold timing of the week before 25 August 2023.

## 1. Evidence → chunk → what MemState ingested

- **D14:1** (chunk [139]): “Caroline: Hey, Mel! How's it going? There's something I want to tell you. I went hiking last week and got into a bad spot with some people. It really bugged me, so I tried to apologize to them.”
    - append `apology_to_encounter` = "I apologized to the people I encountered during the hike after the upsetting incident." → **Caroline.apology_to_encounter** h[0]/1 (current)
    - append `supportive_response` = "Sorry that happened to you. It’s tough, but I’m proud you apologized—takes courage and maturity!" → **Melanie.supportive_response** h[1]/3 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline encounter people on a hike and have a negative experience?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(apology_to_encounter)']
- final answer: `I don’t have a date or time for that. I only know it happened during a hike when she encountered a group of religious conservatives who said something upsetting.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._