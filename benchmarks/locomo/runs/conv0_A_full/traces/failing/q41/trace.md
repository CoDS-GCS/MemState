# q41 — When did Caroline join a new activist group?

- **category:** 2 (temporal)
- **gold:** `The Tuesday before 20 July 2023`
- **prediction:** `Tuesday, October 17, 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date (Tuesday, October 17, 2023) does not match or fall within 14 days of the gold date (the Tuesday before July 20, 2023, i.e., July 18, 2023).

## 1. Evidence → chunk → what MemState ingested

- **D10:3** (chunk [99]): “Caroline: Hey Mel! A lot's happened since we last chatted - I just joined a new LGBTQ activist group last Tues. I'm meeting so many cool people who are as passionate as I am about rights and community support. I'm giving my voice and making a real difference, plus it's fulfilling in so many ways. It's just great, you know?”
    - append `joined_activist_group` = "Joined a new LGBTQ activist group" → **Caroline.joined_activist_group** h[0]/1 (current)
    - append `joined_activist_group_date` = "last Tuesday" → **Caroline.joined_activist_group_date** h[0]/1 (current)
    - append `activist_group_experience` = "Meeting many cool people who are passionate about rights and community support; giving my voice, making a real differenc" → **Caroline.activist_group_experience** h[0]/1 (current)
    - append `supportive_response` = "Glad to hear you found a great group where you can have impact; encourages you to speak your truth and stand up for what" → **Melanie.supportive_response** h[2]/3 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline join a new activist group?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(joined_activist_group_date)']
- final answer: `Tuesday, October 17, 2023.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._