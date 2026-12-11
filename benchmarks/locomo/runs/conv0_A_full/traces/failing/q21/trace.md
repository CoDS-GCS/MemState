# q21 — When did Caroline have a picnic?

- **category:** 2 (temporal)
- **gold:** `The week before 6 July 2023`
- **prediction:** `Last week—between Oct 15 and Oct 21, 2023. I don’t have the exact day.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date range (Oct 15–21, 2023) does not match or fall within 14 days of the gold answer (the week before 6 July 2023), so there is no overlap.

## 1. Evidence → chunk → what MemState ingested

- **D6:11** (chunk [52]): “Caroline: Wow, that's great! It sure shows how important friendship and compassion are. It's made me appreciate how lucky I am to have my friends and family helping with my transition. They make all the difference. We even had a picnic last week!”
    - append `statement` = "Wow, that's great! It sure shows how important friendship and compassion are. It's made me appreciate how lucky I am to " → **Caroline.statement** h[20]/27 (older revision)
    - append `image_description` = "Group of women sitting on a blanket in a park, captured in a photo Caroline shared." → **Caroline.image_description** h[8]/11 (older revision)
    - append `picnic` = "Caroline and friends had a picnic last week, enjoying the park together." → **Caroline.picnic** h[0]/1 (current)
    - append `statement` = "That's a gorgeous photo, Caroline! Wow, the love around you is awesome." → **Melanie.statement** h[17]/23 (older revision)
    - append `question` = "How have your friends and family been helping you out with your transition?" → **Melanie.question** h[11]/20 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline have a picnic?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(picnic)']
- final answer: `Last week—between Oct 15 and Oct 21, 2023. I don’t have the exact day.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._