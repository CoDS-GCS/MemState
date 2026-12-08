"""LoCoMo data loading + chunk building for the MemState baseline harness.

No memstate imports here, so it is safe to import before env is set.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

PREAMBLE = (
    "This is a transcript of a conversation between {a} and {b}. "
    "The user of this chat is not part of it; store facts under each speaker's own name."
)


def parse_locomo_date(dt: str) -> datetime:
    """'1:56 pm on 8 May, 2023' -> datetime."""
    return datetime.strptime(dt.replace(" on ", " "), "%I:%M %p %d %B, %Y")


def load_conversation(path: str, conv_idx: int) -> dict[str, Any]:
    import json

    data = json.loads(Path(path).read_text())
    return data[conv_idx]


def sessions_chrono(conv: dict[str, Any]) -> list[dict[str, Any]]:
    """Sessions that actually have turns, sorted chronologically by date."""
    convo = conv["conversation"]
    out: list[dict[str, Any]] = []
    for key in convo:
        if re.fullmatch(r"session_\d+", key) and isinstance(convo[key], list):
            n = int(key.split("_")[1])
            dt = convo.get(f"{key}_date_time")
            out.append(
                {
                    "session_key": key,
                    "session_num": n,
                    "date": dt,
                    "dt": parse_locomo_date(dt),
                    "turns": convo[key],
                }
            )
    out.sort(key=lambda s: s["dt"])
    return out


def turn_to_line(turn: dict[str, Any]) -> str:
    """'<Speaker>: <text>' with image captions folded in (mem0-style tags)."""
    speaker = turn.get("speaker", "")
    text = (turn.get("text") or "").strip()
    query = turn.get("query")
    blip = turn.get("blip_caption")
    photo = ""
    if query and blip:
        photo = f"[Sharing image - query: {query}. The image shows: {blip}]"
    elif query:
        photo = f"[Sharing image - query for: {query}]"
    elif blip:
        photo = f"[Sharing image that shows: {blip}]"
    if photo:
        text = f"{text} {photo}" if text else photo
    return f"{speaker}: {text}"


def _chunk_message(preamble: str, session_num: int, date: str, lines: list[str]) -> str:
    header = f"[Session {session_num}, date: {date}]"
    return preamble + "\n" + header + "\n" + "\n".join(lines)


def build_chunks(
    sessions: list[dict[str, Any]],
    *,
    speaker_a: str,
    speaker_b: str,
    feeding_mode: str,
    lines_per_chunk: int = 2,
) -> list[dict[str, Any]]:
    """
    Each chunk -> one user message of transcript text (preamble + session header + N lines).
      A: lines_per_chunk turns per chunk, one call per chunk, no history.
      B: whole session as one chunk.
      C: like A, but ingest carries prior chunks + replies as history (handled by caller).
    """
    preamble = PREAMBLE.format(a=speaker_a, b=speaker_b)
    chunks: list[dict[str, Any]] = []
    for s in sessions:
        lines = [turn_to_line(t) for t in s["turns"]]
        dia_ids = [t.get("dia_id") for t in s["turns"]]
        if feeding_mode == "B":
            windows = [(0, len(lines))]
        else:  # A or C
            step = max(1, int(lines_per_chunk))
            windows = [(i, min(i + step, len(lines))) for i in range(0, len(lines), step)]
        for (lo, hi) in windows:
            chunks.append(
                {
                    "session_key": s["session_key"],
                    "session_num": s["session_num"],
                    "date": s["date"],
                    "dia_ids": dia_ids[lo:hi],
                    "text": _chunk_message(preamble, s["session_num"], s["date"], lines[lo:hi]),
                }
            )
    return chunks
