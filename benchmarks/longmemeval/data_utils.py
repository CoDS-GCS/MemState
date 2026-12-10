"""LongMemEval-S data loading + mode-A chunk building (no memstate imports)."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

PREAMBLE = (
    "This is a transcript of a past chat between the user and an AI assistant. "
    "Store facts about the user, and also what the assistant said, recommended or "
    "provided, since both may be asked about later."
)


def parse_lme_date(s: str) -> datetime:
    """'2023/11/08 (Wed) 09:08' -> datetime."""
    return datetime.strptime(s, "%Y/%m/%d (%a) %H:%M")


def load_dataset(path: str) -> dict[str, dict[str, Any]]:
    return {e["question_id"]: e for e in json.loads(Path(path).read_text())}


def read_ids(path: str) -> list[str]:
    return [l.strip() for l in Path(path).read_text().splitlines()
            if l.strip() and not l.startswith("#")]


def _is_answer(turn: dict[str, Any]) -> bool:
    return str(turn.get("has_answer", "")).lower() == "true"


def sort_sessions(q: dict[str, Any]) -> list[dict[str, Any]]:
    """Haystack sessions in date order, each with its id/date/turns."""
    trip = list(zip(q["haystack_session_ids"], q["haystack_dates"], q["haystack_sessions"]))
    trip.sort(key=lambda x: parse_lme_date(x[1]))
    return [{"session_id": sid, "date": dt, "turns": turns} for sid, dt, turns in trip]


def _role_label(role: str) -> str:
    return "User" if role == "user" else "Assistant"


def build_chunks(sorted_sessions: list[dict[str, Any]], *, lines_per_chunk: int = 2) -> list[dict[str, Any]]:
    """Mode A: lines_per_chunk turns per chunk. Each chunk = one user message of transcript text.

    Records session_id, turn indices (within the session), and whether any turn in the window
    is a has_answer evidence turn (from the dataset's own labels).
    """
    step = max(1, int(lines_per_chunk))
    chunks: list[dict[str, Any]] = []
    for s in sorted_sessions:
        turns = s["turns"]
        for lo in range(0, len(turns), step):
            win = turns[lo:lo + step]
            lines = [f"{_role_label(t['role'])}: {t.get('content', '')}" for t in win]
            text = (PREAMBLE + "\n" + f"[Session date: {s['date']}]" + "\n" + "\n".join(lines))
            chunks.append({
                "session_id": s["session_id"],
                "session_date": s["date"],
                "turn_indices": list(range(lo, lo + len(win))),
                "has_answer": any(_is_answer(t) for t in win),
                "text": text,
            })
    return chunks


def question_stats(q: dict[str, Any]) -> dict[str, Any]:
    ns = len(q["haystack_sessions"])
    nt = sum(len(s) for s in q["haystack_sessions"])
    nc = sum(len(t.get("content", "")) for s in q["haystack_sessions"] for t in s)
    ha = sum(1 for s in q["haystack_sessions"] for t in s if _is_answer(t))
    return {"sessions": ns, "turns": nt, "chars": nc, "has_answer_turns": ha}
