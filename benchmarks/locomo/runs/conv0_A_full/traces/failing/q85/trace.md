# q85 — What are Caroline's plans for the summer?

- **category:** 4 (single-hop)
- **gold:** `researching adoption agencies`
- **prediction:** `I don’t know—she hasn’t shared any summer plans.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer provides no matching item from the gold answer ('researching adoption agencies') and instead claims no plans are known.

## 1. Evidence → chunk → what MemState ingested

- **D2:8** (chunk [12]): “Caroline: Researching adoption agencies — it's been a dream to have a family and give a loving home to kids who need it.”
    - append `summer_plans` = "Kids are excited about summer break; thinking about going camping next month." → **Melanie.summer_plans** h[1]/2 (older revision)
    - append `adoption_agency_research` = "Researching adoption agencies; dreaming of having a family and giving a loving home to kids who need it." → **Caroline.adoption_agency_research** h[2]/3 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `What are Caroline's plans for the summer?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_topic_schema', 'memory_get_topic_schema', 'memory_get_topic_schema']
- **read_evidence_field:** yes ['get_topic_schema(detail=current)', 'get_topic_schema(detail=current)']
- final answer: `I don’t know—she hasn’t shared any summer plans.`

## 3. PROPOSED reason it failed under MemState

**hidden by a newer value in the same field** — *proposed, needs manual verification.*

A later ingest chunk appended to the SAME `field_name`, so the evidence value is now an older revision in that field's history. The answer agent reads the current (newest) value, so the evidence value is shadowed.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._