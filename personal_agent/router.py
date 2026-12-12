"""
Brain-Dump Router

Accepts messy natural-language text (or a voice transcript) and:
  1. Calls an LLM to extract structured items (tasks, calendar events, notes,
     email drafts).
  2. Routes each item to the right tool:
       task  → memory.add_task()
       event → approvals.enqueue("create_calendar_event", …)   ← queued, not auto-created
       note  → memory.add_note()
       email → approvals.enqueue("send_email", …)              ← queued, never auto-sent
  3. Returns a summary of what was extracted and queued.

The LLM call is optional — if no API key is set the router falls back to a
simple keyword heuristic so the agent stays useful offline.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any

from .approvals import enqueue
from .config import OPENAI_API_KEY, LLM_MODEL, PERSONAL_OS
from .memory import add_note, add_task

log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Data shapes
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class RouterResult:
    tasks:  list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    notes:  list[dict] = field(default_factory=list)
    emails: list[dict] = field(default_factory=list)
    raw_llm: str = ""

    def summary(self) -> str:
        parts = []
        if self.tasks:
            parts.append(f"{len(self.tasks)} task(s) added to memory")
        if self.events:
            parts.append(f"{len(self.events)} calendar event(s) queued for approval")
        if self.notes:
            parts.append(f"{len(self.notes)} note(s) saved")
        if self.emails:
            parts.append(f"{len(self.emails)} email draft(s) queued for approval")
        return "Extracted: " + ("; ".join(parts) if parts else "nothing actionable found") + "."


# ─────────────────────────────────────────────────────────────────────────────
# LLM extraction (GPT-4o / gpt-4o-mini)
# ─────────────────────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """\
You are a personal productivity assistant.
Your job is to parse a brain-dump and extract structured items.

Personal OS context:
- Role: {role}
- No meetings before {no_before}:00 or during lunch ({lunch_start}:00–{lunch_end}:00)
- Urgent email keywords: {urgent_kw}

Return ONLY valid JSON (no markdown fences) with this exact shape:
{{
  "tasks":  [{{ "title": "...", "due": "YYYY-MM-DD or null", "tags": ["..."] }}],
  "events": [{{ "summary": "...", "start": "HH:MM", "end": "HH:MM", "description": "..." }}],
  "notes":  [{{ "title": "...", "body": "...", "tags": ["..."] }}],
  "emails": [{{ "to": "...", "subject": "...", "body": "..." }}]
}}
If a field has no items, use an empty array.
""".format(
    role=PERSONAL_OS["identity"]["role"],
    no_before=PERSONAL_OS["schedule"]["no_meeting_before_hour"],
    lunch_start=PERSONAL_OS["schedule"]["lunch_start"],
    lunch_end=PERSONAL_OS["schedule"]["lunch_end"],
    urgent_kw=", ".join(PERSONAL_OS["email"]["urgent_keywords"]),
)


async def _llm_extract(text: str) -> dict:
    """Call OpenAI and return parsed JSON dict."""
    if not OPENAI_API_KEY:
        raise RuntimeError("No OPENAI_API_KEY set")

    import httpx  # lazy import — not needed if falling back to heuristic

    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user",   "content": text},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
            json=payload,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
    return json.loads(content)


# ─────────────────────────────────────────────────────────────────────────────
# Keyword heuristic fallback (no LLM required)
# ─────────────────────────────────────────────────────────────────────────────

_TIME_RE = re.compile(r"\b(\d{1,2}:\d{2})\b")
_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")


def _heuristic_extract(text: str) -> dict:
    """
    Very simple keyword heuristic — good enough for a single-sentence dump.
    Returns the same shape as _llm_extract.
    """
    lower = text.lower()
    result: dict[str, list] = {"tasks": [], "events": [], "notes": [], "emails": []}

    times  = _TIME_RE.findall(text)
    dates  = _DATE_RE.findall(text)
    emails = _EMAIL_RE.findall(text)

    if any(kw in lower for kw in ("schedule", "meeting", "call", "event", "remind me at")):
        result["events"].append(
            {
                "summary": text[:80],
                "start": times[0] if times else "10:00",
                "end":   times[1] if len(times) > 1 else "11:00",
                "description": text,
            }
        )
    elif any(kw in lower for kw in ("email", "send", "reply", "write to")):
        result["emails"].append(
            {
                "to":      emails[0] if emails else "",
                "subject": text[:60],
                "body":    text,
            }
        )
    elif any(kw in lower for kw in ("todo", "task", "do ", "finish", "complete", "follow up")):
        result["tasks"].append(
            {
                "title": text[:120],
                "due":   dates[0] if dates else None,
                "tags":  [],
            }
        )
    else:
        # Default: save as a note
        result["notes"].append({"title": text[:60], "body": text, "tags": []})

    return result


# ─────────────────────────────────────────────────────────────────────────────
# Main router
# ─────────────────────────────────────────────────────────────────────────────

async def route(text: str) -> RouterResult:
    """
    Parse `text`, extract items, and route them to the correct tool.
    Returns a RouterResult with everything that was stored / queued.
    """
    # 1. Extract ---------------------------------------------------------------
    raw_json = ""
    try:
        extracted = await _llm_extract(text)
        raw_json  = json.dumps(extracted, indent=2)
        log.info("LLM extraction succeeded")
    except Exception as exc:  # noqa: BLE001
        log.warning("LLM unavailable (%s) — falling back to heuristic", exc)
        extracted = _heuristic_extract(text)

    result = RouterResult(raw_llm=raw_json)

    # 2. Route tasks -----------------------------------------------------------
    for t in extracted.get("tasks", []):
        saved = add_task(
            title=t.get("title", "Untitled task"),
            source="brain_dump",
            due=t.get("due"),
            tags=t.get("tags", []),
        )
        result.tasks.append(saved)

    # 3. Route calendar events — QUEUE for approval (never auto-create) --------
    for ev in extracted.get("events", []):
        item_id = enqueue(
            "create_calendar_event",
            description=f"Create event: '{ev.get('summary')}' at {ev.get('start')}",
            payload=ev,
        )
        result.events.append({"approval_id": item_id, **ev})

    # 4. Route notes -----------------------------------------------------------
    for n in extracted.get("notes", []):
        saved = add_note(
            title=n.get("title", "Untitled note"),
            body=n.get("body", ""),
            tags=n.get("tags", []),
        )
        result.notes.append(saved)

    # 5. Route emails — QUEUE as draft for approval (guardrail: never auto-send)
    for em in extracted.get("emails", []):
        item_id = enqueue(
            "send_email",
            description=f"Send email to {em.get('to')} — subject: '{em.get('subject')}'",
            payload=em,
        )
        result.emails.append({"approval_id": item_id, **em})

    return result


def run_route(text: str) -> RouterResult:
    """Synchronous wrapper."""
    import asyncio
    return asyncio.run(route(text))
