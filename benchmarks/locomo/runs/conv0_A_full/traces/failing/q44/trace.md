# q44 — When is Melanie's daughter's birthday?

- **category:** 2 (temporal)
- **gold:** `13 August`
- **prediction:** `I don’t know the exact date. I only know she celebrated her daughter’s birthday at a summer concert.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The answer does not state the date 13 August or any equivalent, providing no correct item from the gold answer.

## 1. Evidence → chunk → what MemState ingested

- **D11:1** (chunk [110]): “Melanie: Hey Caroline! Last night was amazing! We celebrated my daughter's birthday with a concert surrounded by music, joy and the warm summer breeze. Seeing my kids' smiles was so awesome, and I'm so thankful for our special moments together.”
    - append `birthday_concert` = "Celebrated my daughter's birthday with a concert, surrounded by music, joy and a warm summer breeze; saw my kids' smiles" → **Melanie.birthday_concert** h[0]/1 (current)
    - append `advocacy_event_experience` = "The advocacy event was a cool experience with lots of love and support, amazing!" → **Caroline.advocacy_event_experience** h[0]/1 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When is Melanie's daughter's birthday?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_topic', 'memory_get_topic_schema']
- **read_evidence_field:** yes ['get_topic(all fields)', 'get_topic_schema(detail=current)']
- final answer: `I don’t know the exact date. I only know she celebrated her daughter’s birthday at a summer concert.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._