"""Groq OpenAI-compatible chat completions with tool calling."""

from __future__ import annotations

import asyncio
import json
import random
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from memstate.config import get_settings
from memstate.llm.agent_viz import build_viz_hint
from memstate.llm.groq_rate_limit import (
    groq_rate_limit_sleep_seconds,
    groq_response_is_rate_limited,
)
from memstate.llm.ollama_chat import _parse_tool_args
from memstate.llm.tools_schema import DEFAULT_LLM_SYSTEM_PROMPT_FALLBACK, OLLAMA_TOOLS
from memstate.llm.tool_runner import MemoryToolRunner

# Default Groq chat endpoint; actual URL is derived from settings.groq_base_url at call time
# (override via MEMSTATE_GROQ_BASE_URL to use OpenRouter, OpenAI, etc.). Kept as a module
# constant for backward-compatible imports.
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MAX_TOOL_ROUNDS = 32


def groq_chat_url() -> str:
    """Chat/completions URL from settings.groq_base_url (+ '/chat/completions')."""
    base = (get_settings().groq_base_url or "").strip().rstrip("/")
    if not base:
        return GROQ_CHAT_URL
    return f"{base}/chat/completions"


def model_is_gpt5(model: str) -> bool:
    """GPT-5 models accept only their default temperature (1) and use max_completion_tokens."""
    return "gpt-5" in (model or "").lower()


# Long read timeout: large prompts + tool rounds can exceed Cloudflare/Groq limits anyway,
# but a generous client timeout avoids local premature aborts on slow responses.
GROQ_HTTP_TIMEOUT = httpx.Timeout(connect=30.0, read=600.0, write=120.0, pool=30.0)

# Re-use same JSON-schema tools as Ollama (OpenAI format).
MEMORY_TOOLS = OLLAMA_TOOLS

ChatEventCallback = Callable[[dict[str, Any]], Awaitable[None] | None]


async def _emit(on_event: ChatEventCallback | None, event: dict[str, Any]) -> None:
    if on_event is None:
        return
    out = on_event(event)
    if out is not None:
        await out


async def groq_post_chat_completions_with_retries(
    client: httpx.AsyncClient,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
) -> dict[str, Any]:
    """
    POST chat/completions; retry on rate limit (429 / rate_limit_exceeded).
    Used by intent classification and other single-shot Groq calls.
    """
    settings = get_settings()
    cap = max(1, int(settings.groq_rate_limit_max_retries))
    backoff_cap = float(settings.groq_rate_limit_backoff_cap_seconds)
    last: httpx.Response | None = None
    url = groq_chat_url()
    for attempt in range(cap):
        r = await client.post(url, headers=headers, json=payload)
        last = r
        if r.status_code == 200:
            return r.json()
        if groq_response_is_rate_limited(r) and attempt < cap - 1:
            sleep_s = min(groq_rate_limit_sleep_seconds(r), backoff_cap)
            sleep_s += random.uniform(0.05, 0.45)
            await asyncio.sleep(sleep_s)
            continue
        r.raise_for_status()
    if last is not None:
        last.raise_for_status()
    raise RuntimeError("Groq request failed")


async def _groq_completion_post(
    client: httpx.AsyncClient,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
) -> dict[str, Any]:
    """
    POST chat/completions; retry on Groq output_parse_failed (some models emit plain text
    instead of valid tool calls) and on rate limits.

    Retries use tool_choice=required so the model must emit at least one tool call, without
    locking to a single tool name (locking caused tool_use_failed when the model correctly
    chose memory_list_topics before memory_reorganize_*).
    """
    settings = get_settings()
    max_rate = max(1, int(settings.groq_rate_limit_max_retries))
    backoff_cap = float(settings.groq_rate_limit_backoff_cap_seconds)
    parse_fixes = 0
    url = groq_chat_url()
    is_gpt5 = model_is_gpt5(str(payload.get("model") or ""))

    while True:
        r: httpx.Response | None = None
        for _ in range(max_rate):
            r = await client.post(url, headers=headers, json=payload)
            if r.status_code == 200:
                return r.json()
            if groq_response_is_rate_limited(r):
                sleep_s = min(groq_rate_limit_sleep_seconds(r), backoff_cap) + random.uniform(0.05, 0.55)
                await asyncio.sleep(sleep_s)
                continue
            break

        if r is None:
            raise RuntimeError("Groq request failed")

        if r.status_code == 400:
            try:
                err_body = r.json()
            except Exception:
                r.raise_for_status()
                raise
            code = (err_body.get("error") or {}).get("code")
            if code == "output_parse_failed" and parse_fixes < 2:
                # GPT-5 rejects an explicit temperature; only set it for other models.
                if is_gpt5:
                    payload.pop("temperature", None)
                else:
                    payload["temperature"] = 0
                payload["tool_choice"] = "required"
                parse_fixes += 1
                continue
        r.raise_for_status()


async def run_groq_chat(
    *,
    api_key: str,
    model: str,
    messages: list[dict[str, Any]],
    runner: MemoryToolRunner,
    system_prompt: str | None = None,
    tools: list[dict[str, Any]] | None = None,
    max_tool_rounds: int = DEFAULT_MAX_TOOL_ROUNDS,
    on_event: ChatEventCallback | None = None,
) -> tuple[str, list[dict[str, Any]], str]:
    """
    Groq chat/completions with tools; execute tool calls until the model returns text.
    If system_prompt is None, uses DEFAULT_LLM_SYSTEM_PROMPT_FALLBACK (base system text plus topic-vs-entity).
    """
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    sys = system_prompt if system_prompt is not None else DEFAULT_LLM_SYSTEM_PROMPT_FALLBACK
    tool_defs = tools if tools is not None else MEMORY_TOOLS
    full: list[dict[str, Any]] = [{"role": "system", "content": sys}, *messages]
    tool_log: list[dict[str, Any]] = []
    used_model = model
    tool_index = 0

    rounds = max(1, int(max_tool_rounds))
    async with httpx.AsyncClient(timeout=GROQ_HTTP_TIMEOUT) as client:
        for _ in range(rounds):
            await _emit(on_event, {"type": "llm_round"})

            payload: dict[str, Any] = {
                "model": model,
                "messages": full,
                "tools": tool_defs,
                "tool_choice": "auto",
                "parallel_tool_calls": False,
            }
            # GPT-5 accepts only its default temperature (1); other models use 0.2.
            if not model_is_gpt5(model):
                payload["temperature"] = 0.2

            data = await _groq_completion_post(
                client,
                headers=headers,
                payload=payload,
            )
            used_model = data.get("model") or model
            choice = (data.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            tool_calls = msg.get("tool_calls") or []

            if not tool_calls:
                text = (msg.get("content") or "").strip()
                if not tool_log:
                    return (text or "How can I help?", tool_log, used_model)
                return text, tool_log, used_model

            full.append(msg)

            for tc in tool_calls:
                tc_id = tc.get("id") or ""
                fn = tc.get("function") or {}
                name = fn.get("name") or ""
                raw_args = fn.get("arguments")
                args = _parse_tool_args(raw_args)
                viz_start = build_viz_hint(name, args, None)
                await _emit(
                    on_event,
                    {
                        "type": "tool_start",
                        "index": tool_index,
                        "tool": name,
                        "args": args,
                        "viz": viz_start,
                    },
                )
                result = runner.execute(name, raw_args)
                viz_end = build_viz_hint(name, args, result)
                entry = {"tool": name, "args": args, "result": result}
                tool_log.append(entry)
                await _emit(
                    on_event,
                    {
                        "type": "tool_end",
                        "index": tool_index,
                        "tool": name,
                        "args": args,
                        "result": result,
                        "viz": viz_end,
                    },
                )
                tool_index += 1
                full.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc_id,
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )

        return (
            f"Stopped after {rounds} tool rounds (max {rounds}); check tool_log for partial results.",
            tool_log,
            used_model,
        )
