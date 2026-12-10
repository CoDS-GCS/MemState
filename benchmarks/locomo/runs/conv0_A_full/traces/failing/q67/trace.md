# q67 — When did Caroline go biking with friends?

- **category:** 2 (temporal)
- **gold:** `The weekend before 13 September 2023`
- **prediction:** `She went biking last weekend. Relative to 9:55 am on Oct 22, 2023, that’s the weekend of Oct 14–15, 2023. I don’t have the exact day or time.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer gives Oct 14–15, 2023, which does not match the gold date (the weekend before Sep 13, 2023, i.e., Sep 9–10) and is outside the 14-day tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D16:1** (chunk [171]): “Caroline: Hey Mel, long time no chat! I had a wicked day out with the gang last weekend - we went biking and saw some pretty cool stuff. It was so refreshing, and the pic I'm sending is just stunning, eh?”
    - append `recent_message` = "Hey Mel, long time no chat! I had a wicked day out with the gang last weekend – we went biking and saw some pretty cool " → **Caroline.recent_message** h[0]/3 (current)
    - append `weekend_activity` = "Went biking with the gang last weekend, refreshing and fun." → **Caroline.weekend_activity** h[0]/1 (current)
    - append `image_description` = "Sunset lake photo showing a beach with a fence and a sunset." → **Caroline.image_description** h[1]/11 (older revision)
    - append `recent_message` = "Hey Caroline! We went camping with the kids a few weeks ago, exploring the forest and hiking. It was such a refreshing a" → **Melanie.recent_message** h[0]/2 (current)
    - append `recent_camping_trip` = "We camped with the kids a few weeks ago, exploring the forest and hiking." → **Melanie.recent_camping_trip** h[0]/3 (current)
    - append `image_description` = "Photo of a dirt road surrounded by trees with yellow leaves." → **Melanie.image_description** h[0]/5 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline go biking with friends?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(weekend_activity)']
- final answer: `She went biking last weekend. Relative to 9:55 am on Oct 22, 2023, that’s the weekend of Oct 14–15, 2023. I don’t have the exact day or time.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._