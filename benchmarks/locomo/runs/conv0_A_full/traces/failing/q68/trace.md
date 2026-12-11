# q68 — How long has Melanie been practicing art?

- **category:** 2 (temporal)
- **gold:** `Since 2016`
- **prediction:** `I don’t know for that specific date. The only figure I have is that she’s been practicing art for 7 years, but I don’t have the “as of” date for that.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer only says “for 7 years” without an as-of date and does not mention 2016, so it doesn’t match the gold item “Since 2016.”

## 1. Evidence → chunk → what MemState ingested

- **D16:8** (chunk [174]): “Melanie: Seven years now, and I've finally found my real muses: painting and pottery. It's so calming and satisfying. Check out my pottery creation in the pic!”
    - append `art_involvement_start` = "Since age 17, I have been into art." → **Caroline.art_involvement_start** h[0]/1 (current)
    - append `art_feeling` = "Empowering and cathartic; art shows things hard to put into words." → **Caroline.art_feeling** h[1]/2 (older revision)
    - append `art_experience_years` = "7" → **Melanie.art_experience_years** h[0]/1 (current)
    - append `art_muses` = "['painting', 'pottery']" → **Melanie.art_muses** h[0]/1 (current)
    - append `art_feeling` = "Calming and satisfying" → **Melanie.art_feeling** h[0]/1 (current)
    - append `pottery_image_description` = "A photo of a group of bowls and a starfish on a white surface, with intricate purple glaze patterns." → **Melanie.pottery_image_description** h[0]/5 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `How long has Melanie been practicing art?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field_history', 'memory_get_field', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field_history(art_experience_years)']
- final answer: `I don’t know for that specific date. The only figure I have is that she’s been practicing art for 7 years, but I don’t have the “as of” date for that.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._