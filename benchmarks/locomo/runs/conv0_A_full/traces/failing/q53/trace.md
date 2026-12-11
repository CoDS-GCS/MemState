# q53 — When did Caroline apply to adoption agencies?

- **category:** 2 (temporal)
- **gold:** `The week of 23 August 2023`
- **prediction:** `I don’t have an exact application date. I only know Caroline had an adoption interview on Oct 20, 2023, so she must have applied before then—at least two days before your reference time (9:55 am on Oct 22, 2023).`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer does not mention the week of 23 August 2023 (or a date within the tolerance), instead inferring an October timeframe, so it contains no correct item from the gold answer.

## 1. Evidence → chunk → what MemState ingested

- **D13:1** (chunk [130]): “Caroline: Hi Melanie! Hope you're doing good. Guess what I did this week? I took the first step towards becoming a mom - I applied to adoption agencies! It's a big decision, but I think I'm ready to give all my love to a child. I got lots of help from this adoption advice/assistance group I attended. It was great!”
    - append `adoption_application` = "Applied to adoption agencies as the first step toward becoming a mom" → **Caroline.adoption_application** h[0]/1 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline apply to adoption agencies?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(adoption_application)']
- final answer: `I don’t have an exact application date. I only know Caroline had an adoption interview on Oct 20, 2023, so she must have applied before then—at least two days before your reference time (9:55 am on Oct 22, 2023).`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._