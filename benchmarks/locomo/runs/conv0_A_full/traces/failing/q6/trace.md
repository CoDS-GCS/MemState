# q6 — When is Melanie planning on going camping?

- **category:** 2 (temporal)
- **gold:** `June 2023`
- **prediction:** `She said she’s thinking about going camping next month—so, from 22 Oct 2023, that would be in November 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer gives November 2023, which does not match the gold answer of June 2023 and is not within the allowed date tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D2:7** (chunk [12]): “Melanie: Thanks, Caroline. It's still a work in progress, but I'm doing my best. My kids are so excited about summer break! We're thinking about going camping next month. Any fun plans for the summer?”
    - append `summer_plans` = "Kids are excited about summer break; thinking about going camping next month." → **Melanie.summer_plans** h[1]/2 (older revision)
    - append `adoption_agency_research` = "Researching adoption agencies; dreaming of having a family and giving a loving home to kids who need it." → **Caroline.adoption_agency_research** h[2]/3 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When is Melanie planning on going camping?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_topic_schema', 'memory_get_field_history', 'memory_get_topic', 'memory_get_field_history']
- **read_evidence_field:** yes ['get_topic_schema(detail=current)', 'get_topic(all fields)', 'memory_get_field_history(summer_plans)']
- final answer: `She said she’s thinking about going camping next month—so, from 22 Oct 2023, that would be in November 2023.`

## 3. PROPOSED reason it failed under MemState

**hidden by a newer value in the same field** — *proposed, needs manual verification.*

A later ingest chunk appended to the SAME `field_name`, so the evidence value is now an older revision in that field's history. The answer agent reads the current (newest) value, so the evidence value is shadowed.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._