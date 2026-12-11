# q121 — Who performed at the concert at Melanie's daughter's birthday?

- **category:** 4 (single-hop)
- **gold:** `Matt Patterson`
- **prediction:** `I don’t know—the performer isn’t named. Do you remember who it was?`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer does not provide the correct performer, Matt Patterson, and instead claims the performer isn’t named.

## 1. Evidence → chunk → what MemState ingested

- **D11:3** (chunk [111]): “Melanie: Thanks, Caroline! It was Matt Patterson, he is so talented! His voice and songs were amazing. What's up with you? Anything interesting going on?”
    - append `pride_parade_experience` = "Attended a pride parade last Friday; felt proud and reminded of the importance of standing up for equality." → **Caroline.pride_parade_experience** h[1]/7 (older revision)
    - append `concert_experience` = "Attended Matt Patterson's concert; his voice and songs were amazing." → **Melanie.concert_experience** h[2]/3 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `Who performed at the concert at Melanie's daughter's birthday?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_topic']
- **read_evidence_field:** yes ['memory_get_field(concert_experience)', 'get_topic(all fields)']
- final answer: `I don’t know—the performer isn’t named. Do you remember who it was?`

## 3. PROPOSED reason it failed under MemState

**hidden by a newer value in the same field** — *proposed, needs manual verification.*

A later ingest chunk appended to the SAME `field_name`, so the evidence value is now an older revision in that field's history. The answer agent reads the current (newest) value, so the evidence value is shadowed.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._