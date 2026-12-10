# q28 — When did Caroline go to the adoption meeting?

- **category:** 2 (temporal)
- **gold:** `The friday before 15 July 2023`
- **prediction:** `On October 20, 2023—two days before the reference date.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date (October 20, 2023) does not match the gold date (the Friday before 15 July 2023) and is not within the 14-day tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D8:9** (chunk [73]): “Caroline: That photo is stunning! So glad you bonded over our love of nature. Last Friday I went to a council meeting for adoption. It was inspiring and emotional - so many people wanted to create loving homes for children in need. It made me even more determined to adopt.”
    - append `activity` = "Attended council meeting for adoption; felt inspired and determined to adopt." → **Caroline.activity** h[0]/2 (current)
    - append `photo_comment` = "The photo is stunning and reflects a shared love of nature." → **Caroline.photo_comment** h[1]/2 (older revision)
    - append `response` = "Wow, Caroline, way to go! Your future fam will get a kick out of having you." → **Melanie.response** h[2]/10 (older revision)
    - append `flower_image_description` = "Blue vase with a bouquet of sunflowers and roses" → **Melanie.flower_image_description** h[0]/2 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline go to the adoption meeting?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field']
- **read_evidence_field:** no 
- final answer: `On October 20, 2023—two days before the reference date.`

## 3. PROPOSED reason it failed under MemState

**stored but not read by the agent** — *proposed, needs manual verification.*

The evidence fact is in the store, but the answer agent's read tools never opened that topic+field, so it answered without ever seeing it — a retrieval miss, not a storage miss.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._