# q5 — When did Melanie run a charity race?

- **category:** 2 (temporal)
- **gold:** `The sunday before 25 May 2023`
- **prediction:** `She ran it on Saturday, 21 October 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date (Saturday, 21 Oct 2023) does not match the gold answer’s timeframe (the Sunday before 25 May 2023, i.e., 21 May 2023) and is far outside the 14-day tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D2:1** (chunk [9]): “Melanie: Hey Caroline, since we last chatted, I've had a lot of things happening to me. I ran a charity race for mental health last Saturday – it was really rewarding. Really made me think about taking care of our minds.”
    - append `activity` = "Ran a charity race for mental health last Saturday – rewarding and reflective" → **Melanie.activity** h[2]/4 (older revision)
    - append `encouragement` = "That charity race sounds great, Mel! Making a difference & raising awareness for mental health is super rewarding - I'm " → **Caroline.encouragement** h[2]/3 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Melanie run a charity race?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_topic']
- **read_evidence_field:** yes ['get_topic(all fields)']
- final answer: `She ran it on Saturday, 21 October 2023.`

## 3. PROPOSED reason it failed under MemState

**hidden by a newer value in the same field** — *proposed, needs manual verification.*

A later ingest chunk appended to the SAME `field_name`, so the evidence value is now an older revision in that field's history. The answer agent reads the current (newest) value, so the evidence value is shadowed.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._