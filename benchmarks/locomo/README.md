# MemState LoCoMo baseline harness

Unmodified-baseline MemState on LoCoMo conv 0 (no judge during the run).
Ingest = `openai/gpt-oss-120b` via OpenRouter; answer = `gpt-5` via OpenAI;
grading reuses Mem0's exact judge (`gpt-5`, JSON mode). See `RUN_SUMMARY.md`
inside each run folder and `docs`/commits for details.

Stages: `harness.py ingest|answer|pipeline`; grading: `judge.py <run_id>`;
analysis: `build_run_summary.py`, `answer_timing.py`, `token_breakdown.py`,
`inventory.py`, `build_traces.py` (all read recorded files only).

## Cost

Billed, from provider dashboards — all runs **Dec 7–8** (smoke tests,
connectivity checks, the full conv-0 run, and the judge):

| provider | amount |
|---|---|
| OpenAI | $0.37 + $9.30 = **$9.67** |
| OpenRouter | **$1.37** |
| **Total** | **$11.04** |

- **Judge ≈ $0.56** — *calculated: $9.30 after judge minus $8.74 before.*

(These are account-level dashboard totals for the two days, not per-run API
`usage` figures; the full-run per-stage token/cost estimates are in each run's
`run_summary.json`.)
