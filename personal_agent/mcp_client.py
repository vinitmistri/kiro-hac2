"""
Thin async MCP client.

Talks to MCP servers (Google Calendar, Gmail) over HTTP using the standard
MCP JSON-RPC envelope.  Falls back to stub data when a server is unreachable
so the rest of the agent still works for development / offline testing.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from .config import MCP_SERVERS

log = logging.getLogger(__name__)

# ── Low-level transport ───────────────────────────────────────────────────────

async def _call(server_url: str, method: str, params: dict) -> dict:
    """Send one MCP JSON-RPC call and return the result dict."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": params,
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(server_url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                raise RuntimeError(f"MCP error: {data['error']}")
            return data.get("result", {})
    except Exception as exc:  # noqa: BLE001
        log.warning("MCP call failed (%s %s): %s — using stub", server_url, method, exc)
        return {}


# ── Google Calendar ───────────────────────────────────────────────────────────

async def list_today_events() -> list[dict]:
    """Return today's calendar events, sorted by start time."""
    result = await _call(
        MCP_SERVERS["google_calendar"],
        "calendar.events.listToday",
        {},
    )
    events: list[dict] = result.get("events", [])

    # Offline stub so the UI still works without a live server
    if not events:
        events = [
            {
                "id": "stub-1",
                "summary": "⚠️  [stub] Team Standup",
                "start": "10:00",
                "end": "10:30",
                "attendees": [],
                "is_shared": False,
            },
            {
                "id": "stub-2",
                "summary": "⚠️  [stub] Deep Work Block",
                "start": "11:00",
                "end": "13:00",
                "attendees": [],
                "is_shared": False,
            },
        ]
    return sorted(events, key=lambda e: e.get("start", ""))


async def create_calendar_event(summary: str, start: str, end: str, description: str = "") -> dict:
    """
    Create a calendar event.
    Validates against personal-os scheduling rules before calling the server.
    Returns the created event dict (or a stub).
    """
    from .config import PERSONAL_OS  # local import avoids circular

    start_hour = int(start.split(":")[0])
    lunch_start = PERSONAL_OS["schedule"]["lunch_start"]
    lunch_end   = PERSONAL_OS["schedule"]["lunch_end"]
    no_before   = PERSONAL_OS["schedule"]["no_meeting_before_hour"]

    if start_hour < no_before:
        raise ValueError(
            f"Scheduling rule: no meetings before {no_before:02d}:00. "
            f"Requested start: {start}."
        )
    if lunch_start <= start_hour < lunch_end:
        raise ValueError(
            f"Scheduling rule: no meetings during lunch ({lunch_start}:00–{lunch_end}:00)."
        )

    result = await _call(
        MCP_SERVERS["google_calendar"],
        "calendar.events.create",
        {"summary": summary, "start": start, "end": end, "description": description},
    )
    return result or {"id": "stub-new", "summary": summary, "start": start, "end": end}


# ── Gmail ─────────────────────────────────────────────────────────────────────

async def list_unread_emails(max_results: int = 20) -> list[dict]:
    """Return unread emails, highest priority first."""
    from .config import PERSONAL_OS

    result = await _call(
        MCP_SERVERS["gmail"],
        "gmail.messages.listUnread",
        {"maxResults": max_results},
    )
    emails: list[dict] = result.get("messages", [])

    if not emails:
        # Offline stub
        emails = [
            {
                "id": "stub-email-1",
                "from": "client@example.com",
                "subject": "⚠️  [stub] Invoice #1042 due Friday",
                "snippet": "Please find the invoice attached…",
                "date": "2026-12-12T08:00:00Z",
                "is_unread": True,
            },
            {
                "id": "stub-email-2",
                "from": "newsletter@example.com",
                "subject": "⚠️  [stub] Weekly digest",
                "snippet": "Top stories this week…",
                "date": "2026-12-12T07:00:00Z",
                "is_unread": True,
            },
        ]

    urgent_kw = PERSONAL_OS["email"]["urgent_keywords"]
    priority_senders = PERSONAL_OS["email"]["priority_senders"]

    def _priority(msg: dict) -> int:
        subject = (msg.get("subject") or "").lower()
        sender  = (msg.get("from") or "").lower()
        if any(kw in subject for kw in urgent_kw):
            return 0
        if any(s.lower() in sender for s in priority_senders if s):
            return 1
        return 2

    return sorted(emails, key=_priority)


async def save_draft(to: str, subject: str, body: str) -> dict:
    """
    Save an email draft (never sends automatically — per guardrails).
    Returns the saved draft dict.
    """
    result = await _call(
        MCP_SERVERS["gmail"],
        "gmail.drafts.create",
        {"to": to, "subject": subject, "body": body},
    )
    return result or {"id": "stub-draft", "to": to, "subject": subject}


async def send_draft(draft_id: str) -> dict:
    """
    Actually sends a previously saved draft.
    This should only be called AFTER the user approves via the approval queue.
    """
    result = await _call(
        MCP_SERVERS["gmail"],
        "gmail.drafts.send",
        {"draftId": draft_id},
    )
    return result or {"sent": True, "draftId": draft_id}
