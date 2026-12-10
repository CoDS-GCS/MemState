# q33 — When did Caroline go to a pride parade during the summer?

- **category:** 2 (temporal)
- **gold:** `The week before 3 July 2023`
- **prediction:** `Early August 2023—she said she’d gone to a pride parade a few weeks before August 23 and shared a photo from it.`
- **verdict:** WRONG
- **judge reasoning (recorded):** The generated date places the event in early August 2023, which is more than a month after the gold timeframe (the week before July 3, 2023) and exceeds the 14-day tolerance.

## 1. Evidence → chunk → what MemState ingested

- **D5:1** (chunk [39]): “Caroline: Since we last spoke, some big things have happened. Last week I went to an LGBTQ+ pride parade. Everyone was so happy and it made me feel like I belonged. It showed me how much our community has grown, it was amazing!”
    - append `pride_parade_experience` = "Attended an LGBTQ+ pride parade last week; felt happy, belonging, and amazed by community growth." → **Caroline.pride_parade_experience** h[6]/7 (older revision)
    - append `supportive_comment` = "Wow, Caroline, sounds like the parade was an awesome experience! It's great to see the love and support for the LGBTQ+ c" → **Melanie.supportive_comment** h[1]/2 (older revision)
    - append `question_about_goals` = "Has this experience influenced your goals at all?" → **Melanie.question_about_goals** h[1]/2 (older revision)
    - append `melanie_comment` = "Melanie praised the parade experience and asked if it influenced Caroline's goals." → **Caroline.melanie_comment** h[0]/2 (current)

## 2. What the answer agent did

- reference date + question sent (recorded): `When did Caroline go to a pride parade during the summer?`
- tool calls in order: ['memory_list_topics', 'memory_get_topic_schema', 'memory_get_field', 'memory_get_field', 'memory_get_topic']
- **read_evidence_field:** yes ['memory_get_field(pride_parade_experience)', 'get_topic(all fields)']
- final answer: `Early August 2023—she said she’d gone to a pride parade a few weeks before August 23 and shared a photo from it.`

## 3. PROPOSED reason it failed under MemState

**stored without the date** — *proposed, needs manual verification.*

MemState stored the fact but no explicit date on it. Field revisions carry `valid_from` = the ingestion wall-clock (2026-12-08…), never the conversation date, so a temporal question cannot be grounded from the store — the date was dropped at ingest.

_Every statement above is from recorded run fields (results.jsonl, judged.jsonl, evidence_map.json, memory_dump.json) or the LoCoMo turn text keyed by the recorded dia_id. See `trace.json` for the full recorded pipeline._