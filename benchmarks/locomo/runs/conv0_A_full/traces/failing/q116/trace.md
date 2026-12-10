# q116 — What inspired Caroline's painting for the art show?

- **category:** 4 (single-hop)
- **gold:** `visiting an LGBTQ center and wanting to capture unity and strength`
- **prediction:** `A beach sunset she saw about a week earlier—around August 18, 2023.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer cites a beach sunset, which does not match the gold answer about visiting an LGBTQ center and capturing unity and strength.

## 1. Evidence → chunk → what MemState ingested

- **D9:16** (chunk [96]): “Caroline: Thanks, Melanie! I painted this after I visited a LGBTQ center. I wanted to capture everyone's unity and strength.”
    - append `painting_comment` = "I painted this after visiting an LGBTQ center, aiming to capture everyone's unity and strength." → **Caroline.painting_comment** h[7]/10 (older revision)
    - append `caroline_praise` = "Melanie exclaimed that Caroline's painting is awesome, the colors vivid, and the piece looks unified, then asked what in" → **Melanie.caroline_praise** h[3]/6 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `What inspired Caroline's painting for the art show?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field_history']
- **read_evidence_field:** no 
- final answer: `A beach sunset she saw about a week earlier—around August 18, 2023.`

## 3. PROPOSED reason it failed under MemState

**hidden by a newer value in the same field** — *proposed, needs manual verification.*

A later ingest chunk appended to the SAME `field_name`, so the evidence value is now an older revision in that field's history. The answer agent reads the current (newest) value, so the evidence value is shadowed.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._