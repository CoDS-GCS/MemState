# q0 — When did Caroline go to the LGBTQ support group?

- **category:** 2 (temporal)
- **gold:** `7 May 2023`
- **prediction:** `October 21, 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date (October 21, 2023) does not match the gold date (May 7, 2023) and is not within the 14-day tolerance window.

## 1. Evidence → chunk → what MemState ingested

- **D1:3** (chunk [1]): “Caroline: I went to a LGBTQ support group yesterday and it was so powerful.”
    - append `support_group_experience` = "Went to a LGBTQ support group yesterday; found it powerful." → **Caroline.support_group_experience** h[1]/2 (older revision)
    - append `response` = "Wow, that's cool, Caroline! What happened that was so awesome? Did you hear any inspiring stories?" → **Melanie.response** h[8]/10 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline go to the LGBTQ support group?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(support_group_experience)']
- final answer: `October 21, 2023.`

## 3. PROPOSED reason it failed under MemState

**hidden by a newer value in the same field** — *proposed, needs manual verification.*

A later ingest chunk appended to the SAME `field_name`, so the evidence value is now an older revision in that field's history. The answer agent reads the current (newest) value, so the evidence value is shadowed.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._