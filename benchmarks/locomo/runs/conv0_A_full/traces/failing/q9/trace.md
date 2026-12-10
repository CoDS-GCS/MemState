# q9 — When did Caroline meet up with her friends, family, and mentors?

- **category:** 2 (temporal)
- **gold:** `The week before 9 June 2023`
- **prediction:** `- Friends: She mentioned a picnic last week and a biking outing last weekend—so with the 22 Oct 2023 reference, that’s during 15–21 Oct (picnic) and 14–15 Oct (bike ride).
- Family: I don’t have a specific date for a family meet‑up.
- Mentors: She said she contacted her mentor for adoption advice (no time given). She also joined a mentorship program “last weekend” (14–15 Oct), though that was in the role of mentor rather than meeting her own mentors.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer gives October 2023 dates and no mention of the week before 9 June 2023, so none of the gold answer items are matched.

## 1. Evidence → chunk → what MemState ingested

- **D3:11** (chunk [23]): “Caroline: Thanks, Mel! My friends, family and mentors are my rocks – they motivate me and give me the strength to push on. Here's a pic from when we met up last week!”
    - append `support_group_experience` = "Friends, family and mentors are my rocks – they motivate me and give me the strength to push on." → **Caroline.support_group_experience** h[0]/2 (current)
    - append `image_description` = "Photo of a family and friends posing together in a yard." → **Caroline.image_description** h[9]/11 (older revision)
    - append `question` = "How long have you had such a great support system?" → **Melanie.question** h[15]/20 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline meet up with her friends, family, and mentors?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_topic']
- **read_evidence_field:** yes ['get_topic(all fields)']
- final answer: `- Friends: She mentioned a picnic last week and a biking outing last weekend—so with the 22 Oct 2023 reference, that’s during 15–21 Oct (picnic) and 14–15 Oct (bike ride).
- Family: I don’t have a specific date for a family meet‑up.
- Mentors: She said she contacted her mentor for adoption advice (no time given). She also joined a mentorship program “last weekend” (14–15 Oct), though that was in the role of mentor rather than meeting her own mentors.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._