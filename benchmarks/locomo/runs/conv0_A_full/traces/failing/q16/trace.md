# q16 — When did Melanie sign up for a pottery class?

- **category:** 2 (temporal)
- **gold:** `2 July 2023`
- **prediction:** `I don’t know the date—just that she signed up for a pottery class.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated answer gives no date at all, so it includes none of the gold answer’s specific item (2 July 2023).

## 1. Evidence → chunk → what MemState ingested

- **D5:4** (chunk [40]): “Melanie: Wow, Caroline! That's great! I just signed up for a pottery class yesterday. It's like therapy for me, letting me express myself and get creative. Have you found any activities that make you feel the same way?”
    - append `career_interest` = "Considering counseling and mental health as a way to help others and give back." → **Caroline.career_interest** h[2]/5 (older revision)
    - append `activity` = "Signed up for a pottery class, using it as therapeutic creative expression." → **Melanie.activity** h[1]/4 (older revision)
    - append `question` = "Have you found any activities that make you feel the same way?" → **Melanie.question** h[13]/20 (older revision)
    - append `shared_image_description` = "Family frisbee game photo showing a person holding a frisbee." → **Melanie.shared_image_description** h[18]/22 (older revision)
    - append `thanks_message` = "Thanks, Mel! It really motivated me for sure." → **Caroline.thanks_message** h[4]/7 (older revision)
    - append `self_care_reflection` = "Pottery class feels like therapy, letting me express myself and get creative." → **Melanie.self_care_reflection** h[1]/3 (older revision)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Melanie sign up for a pottery class?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_field', 'memory_get_field']
- **read_evidence_field:** yes ['memory_get_field(activity)']
- final answer: `I don’t know the date—just that she signed up for a pottery class.`

## 3. PROPOSED reason it failed under MemState

**hidden by a newer value in the same field** — *proposed, needs manual verification.*

A later ingest chunk appended to the SAME `field_name`, so the evidence value is now an older revision in that field's history. The answer agent reads the current (newest) value, so the evidence value is shadowed.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._