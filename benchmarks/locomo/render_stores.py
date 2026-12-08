"""Step 3: render smoke-run stores from existing memory_dump.json (no LLM calls)."""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "benchmarks/locomo/runs"
MODES = ["A", "B", "C"]

CHATTER = ("greeting", "question", "comment", "statement", "remark", "farewell",
           "smalltalk", "small_talk", "reply", "response", "acknowledg", "closing",
           "pleasantr", "chit", "banter")


def is_chatter(field_name: str) -> bool:
    f = field_name.lower()
    return any(c in f for c in CHATTER)


def short(v, n=200):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)
    s = s.replace("\n", " ")
    return s if len(s) <= n else s[:n] + "…"


def load(mode):
    return json.loads((RUNS / f"smoke_{mode}" / "memory_dump.json").read_text())


def render_mode(mode) -> str:
    d = load(mode)
    out = [f"# Store view — smoke mode {mode}", "",
           f"Topics: {d['topic_count']}", ""]
    for t in d["topics"]:
        out.append(f"## Topic: {t['title']}  ·  kind=`{t.get('topic_kind')}`  ·  "
                   f"salience={t.get('salience')}  ·  archived={t.get('archived')}")
        out.append(f"- created_at: {t.get('created_at')!r} (MemState does not stamp topic created_at)")
        out.append(f"- summary: {t.get('summary')!r}")
        rels = t.get("relationships_out") or []
        out.append(f"- relationships_out: {rels if rels else 'none'}")
        out.append("")
        fields = t.get("fields") or {}
        for fname in sorted(fields):
            f = fields[fname]
            hist = f.get("history") or []
            tag = " ⚠️chatter" if is_chatter(fname) else ""
            out.append(f"### `{fname}`{tag}  (type={f.get('field_type')}, "
                       f"history={f.get('history_count', len(hist))}, ref={f.get('ref_topic_id')})")
            out.append(f"- current value: {short(f.get('value'))}")
            for i, h in enumerate(hist):
                out.append(
                    f"  - h[{i}] valid_from={h.get('valid_from')} "
                    f"provenance={h.get('provenance')} why={h.get('why_changed')!r}"
                )
                out.append(f"        value: {short(h.get('value'))}")
            out.append("")
    return "\n".join(out)


def comparison_table() -> str:
    data = {m: load(m) for m in MODES}
    # union of (topic, field) -> per-mode current value
    facts: dict[tuple, dict] = {}
    for m in MODES:
        for t in data[m]["topics"]:
            for fname, f in (t.get("fields") or {}).items():
                facts.setdefault((t["title"], fname), {})[m] = short(f.get("value"), 60)
    out = ["# Fact comparison across modes (topic · field)", "",
           "`⚠️` marks chatter fields (greeting/question/comment/statement…).", "",
           "| topic | field | A | B | C |", "|---|---|---|---|---|"]
    for (topic, fname) in sorted(facts):
        row = facts[(topic, fname)]
        mark = " ⚠️" if is_chatter(fname) else ""
        cells = [row.get(m, "*missing*") for m in MODES]
        cells = [c.replace("|", "\\|") for c in cells]
        out.append(f"| {topic} | `{fname}`{mark} | {cells[0]} | {cells[1]} | {cells[2]} |")
    # chatter census
    out.append("")
    for m in MODES:
        n = sum(1 for t in data[m]["topics"] for fn in (t.get("fields") or {}) if is_chatter(fn))
        tot = sum(len(t.get("fields") or {}) for t in data[m]["topics"])
        out.append(f"- Mode {m}: {n}/{tot} fields are chatter.")
    return "\n".join(out)


# ---- evidence presence for the 5 smoke questions (store content only, no judge) ----
QUESTIONS = [
    {"q": "When did Caroline go to the LGBTQ support group?", "gold": "7 May 2023",
     "ev": "D1:3", "topic": "Caroline", "keys": ["lgbtq", "support group", "support_group"]},
    {"q": "When did Melanie paint a sunrise?", "gold": "2022",
     "ev": "D1:12", "topic": "Melanie", "keys": ["sunrise", "sunset", "lake", "paint"]},
    {"q": "What fields would Caroline pursue in her education?", "gold": "Psychology, counseling certification",
     "ev": "D1:9/D1:11", "topic": "Caroline", "keys": ["counsel", "psycholog", "mental health", "career"]},
    {"q": "What did Caroline research?", "gold": "Adoption agencies",
     "ev": "D2:8", "topic": "Caroline", "keys": ["adoption", "research"]},
    {"q": "What is Caroline's identity?", "gold": "Transgender woman",
     "ev": "D1:5", "topic": "Caroline", "keys": ["transgender", "trans ", "identity"]},
]


def evidence_presence() -> str:
    data = {m: load(m) for m in MODES}
    out = ["# Evidence presence in each store (store content only; not whether the answer was right)", ""]
    for Q in QUESTIONS:
        out.append(f"## {Q['q']}  (gold: {Q['gold']}; evidence {Q['ev']})")
        for m in MODES:
            hits = []
            for t in data[m]["topics"]:
                for fname, f in (t.get("fields") or {}).items():
                    for h in (f.get("history") or []):
                        s = (h.get("value") if isinstance(h.get("value"), str)
                             else json.dumps(h.get("value"), default=str)).lower()
                        if any(k in s for k in Q["keys"]):
                            hits.append(f"{t['title']}.{fname}")
                            break
            hits = sorted(set(hits))
            verdict = "PRESENT" if hits else "MISSING"
            out.append(f"- **{m}: {verdict}** — {', '.join(hits) if hits else '(no matching field)'}")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    for m in MODES:
        md = render_mode(m)
        (RUNS / f"smoke_{m}" / "memory_view.md").write_text(md)
    combined = comparison_table() + "\n\n" + evidence_presence()
    (RUNS / "smoke_store_comparison.md").write_text(combined)
    print("WROTE: runs/smoke_{A,B,C}/memory_view.md and runs/smoke_store_comparison.md")
