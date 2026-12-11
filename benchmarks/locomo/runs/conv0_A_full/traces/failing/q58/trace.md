# q58 — When did Melanie make a plate in pottery class?

- **category:** 2 (temporal)
- **gold:** `24 August 2023`
- **prediction:** `I don’t see any mention of her making a plate. She said she made a bowl in class “yesterday,” which—relative to 9:55 am on 22 Oct 2023—would be 21 October 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer cites making a bowl on 21 Oct 2023 and denies a plate, which does not match the gold answer’s plate on 24 Aug 2023.

## 1. Evidence → chunk → what MemState ingested

- **D14:4** (chunk [140]): “Melanie: Yeah, I made it in pottery class yesterday. I love it! Pottery's so relaxing and creative. Have you tried it yet?”
    - append `statement` = "Thanks, Melanie! That plate is awesome! Did you make it?" → **Caroline.statement** h[10]/27 (older revision)
    - append `statement` = "Yeah, I made it in pottery class yesterday. I love it! Pottery's so relaxing and creative. Have you tried it yet?" → **Melanie.statement** h[8]/23 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Melanie make a plate in pottery class?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_topic', 'memory_get_topic_schema']
- **read_evidence_field:** yes ['get_topic(all fields)']
- final answer: `I don’t see any mention of her making a plate. She said she made a bowl in class “yesterday,” which—relative to 9:55 am on 22 Oct 2023—would be 21 October 2023.`

## 3. PROPOSED reason it failed under MemState

**hidden by a newer value in the same field** — *proposed, needs manual verification.*

A later ingest chunk appended to the SAME `field_name`, so the evidence value is now an older revision in that field's history. The answer agent reads the current (newest) value, so the evidence value is shadowed.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._