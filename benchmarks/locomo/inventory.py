"""Inventory of what is physically recorded in a run folder (no LLM calls, no reconstruction).

Lists every field in each file with one truncated real example and a count
(records that contain the field). Usage: inventory.py <run_id>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def trunc(v, n=70):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)
    s = s.replace("\n", "\\n")
    return s if len(s) <= n else s[:n] + "…"


def walk(prefix, obj, fields):
    """Collect leaf + container field paths with an example value."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            if p not in fields:
                fields[p] = trunc(v)
            if isinstance(v, dict):
                walk(p, v, fields)
            elif isinstance(v, list) and v and isinstance(v[0], dict):
                walk(p + "[]", v[0], fields)


def inv_jsonl(path: Path):
    recs = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    counts: dict[str, int] = {}
    examples: dict[str, str] = {}
    for r in recs:
        seen: set[str] = set()
        f: dict[str, str] = {}
        walk("", r, f)
        for k, ex in f.items():
            if k not in examples:
                examples[k] = ex
            seen.add(k)
        for k in seen:
            counts[k] = counts.get(k, 0) + 1
    return len(recs), counts, examples


def inv_json(path: Path):
    obj = json.loads(path.read_text())
    f: dict[str, str] = {}
    walk("", obj, f)
    return f


def main():
    run_id = sys.argv[1]
    d = (REPO / "benchmarks/locomo/runs" / run_id).resolve()
    jsonl = ["results.jsonl", "judged.jsonl", "ingest_log.jsonl", "answer_timing.jsonl"]
    jsons = ["evidence_map.json", "memory_dump.json", "ingest_summary.json",
             "answer_summary.json", "judge_summary.json", "config.json", "run_summary.json"]
    other = ["progress.log", "judge_progress.log", "last_session_date.txt", "RUN_SUMMARY.md"]

    for name in jsonl:
        p = d / name
        if not p.exists():
            continue
        n, counts, ex = inv_jsonl(p)
        print(f"\n===== {name}  ({n} records) =====")
        for k in sorted(counts):
            print(f"  {k:<42} count={counts[k]:<4} e.g. {ex[k]}")

    for name in jsons:
        p = d / name
        if not p.exists():
            continue
        f = inv_json(p)
        print(f"\n===== {name}  (single JSON object) =====")
        for k in sorted(f):
            print(f"  {k:<48} e.g. {f[k]}")

    for name in other:
        p = d / name
        if not p.exists():
            continue
        txt = p.read_text()
        lines = txt.splitlines()
        print(f"\n===== {name}  ({len(lines)} lines, {len(txt)} bytes) =====")
        print(f"  first line: {trunc(lines[0]) if lines else '(empty)'}")
        print(f"  last line:  {trunc(lines[-1]) if lines else '(empty)'}")


if __name__ == "__main__":
    main()
