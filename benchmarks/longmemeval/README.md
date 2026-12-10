# MemState LongMemEval-S harness (60 questions)

Same pipeline as LoCoMo mode A, adapted to LongMemEval-S. One fresh Kuzu DB per question;
feed that question's haystack sessions in date order (2 turns/chunk, real roles inside the
text); answer in query mode; grade with Mem0's exact LME judge. Parallel across questions
via worker shards. Raw tracing on in every stage. No changes to MemState.

Stages: `harness.py run` (orchestrator: first-question safety check → worker fan-out);
`judge.py <run_id>`; `build_run_summary.py <run_id>`. See `config.yaml`.

## STEP 1 — Investigation (recorded)

- **Dataset / variant:** LongMemEval-**S** (cleaned), `…/mem0/experiments/data/longmemeval_s_cleaned.json`
  (500 items). Each item: `question_id, question_type, question, question_date, answer,
  answer_session_ids, haystack_dates, haystack_session_ids, haystack_sessions` (sessions =
  lists of `{role, content[, has_answer]}` turns).
- **The 60 ids:** `…/prep/lme_C_sessiondate_oss120b_60q/question_ids.txt` — the exact 60 that
  `lme_A_default_oss120b_60q` scored (stratified `--per-type 10 --seed 42`), reused verbatim by
  the session-date run via `--question-ids-file` (prep README).
- **By question_type (×10 each):** knowledge-update, multi-session, single-session-assistant,
  single-session-preference, single-session-user, temporal-reasoning. **Abstention (`_abs`): 4**
  (`15745da0_abs, 2133c1b5_abs, bc8a6e93_abs, edced276_abs`).
- **Per-question scale (recorded):** mean 48.1 sessions / 498.9 turns / 489,556 chars;
  **max 56 sessions / 591 turns / 506,478 chars**; **totals 2,887 sessions / 29,936 turns /
  29.37M chars**. Evidence turns labelled `has_answer="True"`: 93 across the 60.
- **How Mem0 fed sessions** (`…/memory-benchmarks/benchmarks/longmemeval/run.py`): `CHUNK_SIZE=2`
  (one user+assistant pair per `add()`), real roles `{role, content}`, sessions sorted
  chronologically by `haystack_dates`, per-session date forwarded as `add(timestamp=…)` in lme_C
  (`forward_timestamp=1`). `top_k=200`, cutoffs 200/50/20/10, `--max-workers 10`.
- **Mem0 judge:** `gpt-5` (OpenAI), single unified `JUDGE_PROMPT` (prompts.py:265-342), free text
  "step-by-step in `<judge_thinking>` then `yes`/`no`"; parsed by `_parse_yes_no_judgment`
  (llm_client.py:366); `temperature=0` (omitted for gpt-5); **not JSON mode**. Accuracy =
  correct/total ×100, overall + `by_question_type`, per cutoff. mem-benchmarks commit `59ce4ee`.
- **Mem0 lme_C results for these 60 (recorded, top_200):** overall **59/60 = 98.33%**;
  knowledge-update 100, multi-session 90 (9/10), single-session-assistant 100,
  single-session-preference 100, single-session-user 100, temporal-reasoning 100.
  (`…/runs/lme_C_sessiondate_oss120b_60q/longmemeval_results_20261206_065657.json`.)

## STEP 3 — Estimate for the 60-question MemState run

Rates extrapolated from the recorded LoCoMo `conv0_A_full` run (214 ingest chunks, 152 answers).

| input | value | source |
|---|---|---|
| total ingest chunks | **14,968** | recorded (29,936 turns ÷ 2) |
| per-chunk ingest: time / tokens / OpenRouter cost | 11.69 s / 67,159 / $0.00500 | recorded (conv0_A_full ÷214) |
| per-question answer: time / tokens / est cost | 42.17 s / 61,577 / $0.1015 | recorded (conv0_A_full ÷152) |
| judge per call (billed) | $0.56 ÷ 152 = $0.0037 | recorded LoCoMo billed judge |

| line | estimate | note |
|---|---|---|
| **Ingest cost (OpenRouter)** | **≈ $74.9** | extrapolated (14,968 × $0.00500) |
| Ingest tokens | ≈ 1.0 B | extrapolated |
| Ingest time — serial / **workers=4** / **workers=8** | 48.6 h / **12.2 h** / **6.1 h** | extrapolated (linear worker scaling; ignores rate limits) |
| **Answer cost (gpt-5)** | **≈ $6.1** | extrapolated (60 × $0.1015) |
| Answer time — w4 / w8 | ~11 min / ~5 min | extrapolated |
| **Judge cost (gpt-5)** | **≈ $0.2–0.6** | extrapolated; LME judge prompt is longer than LoCoMo's, so likely the high end |
| **TOTAL** | **≈ $81 (±)** | **ingest-dominated**; ~6–12 h wall depending on workers |

Caveats (proposed): LME stores are per-question (grow from empty over ~240 chunks), vs LoCoMo's
single 214-chunk store — per-chunk tokens/time are of the same order but not identical; answer
reads over a per-question store could run higher than LoCoMo. OpenRouter per-chunk cost uses the
recorded `usage.upstream_cost_usd` (billed OpenRouter for LoCoMo was $1.37 incl. smoke; the
$0.00500/chunk here is the recorded per-chunk figure, not the billed total). Set `budget_usd`
in config before launch — the cost guard stops the run when recorded cost exceeds it.
