"""Build the Step-4 smoke comparison across modes A/B/C."""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "benchmarks/locomo/runs"


def load(mode):
    d = RUNS / f"smoke_{mode}"
    ing = json.loads((d / "ingest_summary.json").read_text())
    ans = json.loads((d / "answer_summary.json").read_text())
    dump = json.loads((d / "memory_dump.json").read_text())
    ing_log = [json.loads(l) for l in (d / "ingest_log.jsonl").read_text().splitlines() if l.strip()]
    res = [json.loads(l) for l in (d / "results.jsonl").read_text().splitlines() if l.strip()]
    return ing, ans, dump, ing_log, res


def date_in_values(dump):
    """Session date strings literally inside any stored field value."""
    hits = []
    for t in dump["topics"]:
        for fn, f in (t.get("fields") or {}).items():
            for h in (f.get("history") or []):
                s = str(h.get("value"))
                if ("2023" in s or "2022" in s or "May" in s) and any(
                    tok in s for tok in ("May", "2023", "2022", "date", "Session")
                ):
                    hits.append((t.get("title"), fn, s[:120]))
    return hits


modes = ["A", "B", "C"]
data = {m: load(m) for m in modes}

print("# Step 4 — Smoke test comparison (modes A/B/C, sessions 1–2, 5 questions)\n")

# ---- structural table
rows = []
hdr = ["metric", "A (2-line, no hist)", "B (whole session)", "C (2-line + history)"]
def cell(m, fn):
    ing, ans, dump, ing_log, res = data[m]
    return fn(ing, ans, dump, ing_log, res)

metrics = [
    ("topics", lambda i,a,d,il,r: i["store_counts"]["topics"]),
    ("fields", lambda i,a,d,il,r: i["store_counts"]["fields"]),
    ("field history entries", lambda i,a,d,il,r: i["store_counts"]["field_history_entries"]),
    ("duplicate field values", lambda i,a,d,il,r: i["store_counts"]["duplicate_field_values"]),
    ("User/me-named topics", lambda i,a,d,il,r: len(i["store_counts"]["userish_topics"])),
    ("ingest chunks", lambda i,a,d,il,r: i["n_chunks"]),
    ("ingest tool calls", lambda i,a,d,il,r: sum(i["ingest_tool_census"].values())),
    ("  create_topic", lambda i,a,d,il,r: i["ingest_tool_census"].get("memory_create_topic",0)),
    ("  append_field", lambda i,a,d,il,r: i["ingest_tool_census"].get("memory_append_field",0)),
    ("ingest hit 32-round cap", lambda i,a,d,il,r: sum(1 for x in il if x.get("hit_tool_round_cap"))),
    ("answer hit 32-round cap", lambda i,a,d,il,r: sum(1 for x in r if x.get("hit_tool_round_cap"))),
    ("ingest tokens (total)", lambda i,a,d,il,r: i["usage_totals"]["total_tokens"]),
    ("answer tokens (total)", lambda i,a,d,il,r: a["usage_totals"]["total_tokens"]),
    ("ingest time (s)", lambda i,a,d,il,r: round(sum(x["latency_s"] for x in il),1)),
    ("answer time (s)", lambda i,a,d,il,r: round(sum(x["latency_s"] for x in r),1)),
    ("ingest cost USD (OpenRouter)", lambda i,a,d,il,r: i["usage_totals"]["upstream_cost_usd"]),
    ("answer cost USD (est gpt-5)", lambda i,a,d,il,r: a["cost_estimate_usd"].get("total_usd")),
]
print("| " + " | ".join(hdr) + " |")
print("|" + "|".join(["---"]*len(hdr)) + "|")
for name, fn in metrics:
    print(f"| {name} | " + " | ".join(str(cell(m, fn)) for m in modes) + " |")

print("\n## Session dates inside field values?\n")
for m in modes:
    hits = date_in_values(data[m][2])
    print(f"- **Mode {m}**: {len(hits)} field value(s) literally contain a session date string.")
    for t,f,v in hits[:4]:
        print(f"    - {t}.{f} = {v!r}")

print("\n## 5 answers vs gold\n")
res_by_mode = {m: data[m][4] for m in modes}
for idx in range(5):
    q = res_by_mode["A"][idx]
    print(f"### Q{idx+1} [cat{q['category']}] {q['question']}")
    print(f"- GOLD: **{q['gold']}**")
    for m in modes:
        r = res_by_mode[m][idx]
        print(f"- {m}: {r['prediction'][:220]}")
    print()

print("## Topic titles per mode\n")
for m in modes:
    titles = [t.get("title") for t in data[m][2]["topics"]]
    print(f"- {m}: {titles}")
