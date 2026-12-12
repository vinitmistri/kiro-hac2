"""
Morning Briefing Engine

Pulls together:
  • Today's calendar events (via MCP → Google Calendar)
  • Unread priority emails   (via MCP → Gmail)
  • Pending tasks            (via local SQLite memory)

…and renders a concise Markdown digest that respects the personal-os rules
(e.g. flags meetings scheduled outside allowed hours, highlights urgent emails).
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from .config import PERSONAL_OS
from .mcp_client import list_today_events, list_unread_emails
from .memory import list_tasks


def _flag_event(event: dict) -> str:
    """Return a warning string if an event violates scheduling rules, else ''."""
    rules = PERSONAL_OS["schedule"]
    start_str = event.get("start", "")
    warnings = []
    try:
        hour = int(start_str.split(":")[0])
        if hour < rules["no_meeting_before_hour"]:
            warnings.append(f"⚠️  Scheduled before {rules['no_meeting_before_hour']:02d}:00")
        if rules["lunch_start"] <= hour < rules["lunch_end"]:
            warnings.append("⚠️  Overlaps lunch window")
    except (ValueError, IndexError):
        pass
    return "  " + " | ".join(warnings) if warnings else ""


def _flag_email(email: dict) -> str:
    """Return a priority tag for an email based on personal-os rules."""
    kw = PERSONAL_OS["email"]["urgent_keywords"]
    subject = (email.get("subject") or "").lower()
    sender  = (email.get("from") or "").lower()
    priority_senders = [s.lower() for s in PERSONAL_OS["email"]["priority_senders"] if s]

    if any(k in subject for k in kw):
        return "🔴 URGENT"
    if any(s in sender for s in priority_senders):
        return "🟡 PRIORITY"
    return "⚪ Normal"


async def build_briefing() -> str:
    """
    Async entry-point.  Returns the full Markdown briefing string.
    """
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%A, %d %B %Y")

    # Fetch data concurrently
    events, emails = await asyncio.gather(
        list_today_events(),
        list_unread_emails(max_results=10),
    )
    tasks = list_tasks(status="pending")

    lines: list[str] = []

    # ── Header ────────────────────────────────────────────────────────────────
    lines += [
        f"# 🌅 Morning Briefing — {date_str}",
        "",
        f"_Generated at {now.strftime('%H:%M UTC')}_",
        "",
    ]

    # ── Calendar ──────────────────────────────────────────────────────────────
    lines += ["## 📅 Today's Calendar", ""]
    if events:
        for ev in events:
            flag = _flag_event(ev)
            lines.append(
                f"- **{ev.get('start', '?')} – {ev.get('end', '?')}**  "
                f"{ev.get('summary', '(no title)')}{flag}"
            )
    else:
        lines.append("_No events today._")
    lines.append("")

    # ── Email ─────────────────────────────────────────────────────────────────
    lines += ["## 📬 Unread Priority Emails", ""]
    if emails:
        for em in emails:
            tag = _flag_email(em)
            lines.append(
                f"- {tag}  **{em.get('subject', '(no subject)')}**  "
                f"← {em.get('from', 'unknown')}"
            )
            snippet = em.get("snippet", "")
            if snippet:
                lines.append(f"  > {snippet[:120]}{'…' if len(snippet) > 120 else ''}")
    else:
        lines.append("_Inbox zero — nice!_")
    lines.append("")

    # ── Pending tasks ─────────────────────────────────────────────────────────
    lines += ["## ✅ Pending Tasks", ""]
    if tasks:
        for t in tasks:
            due = f" _(due {t['due']})_" if t.get("due") else ""
            lines.append(f"- [ ] **{t['title']}**{due}  `{t['id']}`")
    else:
        lines.append("_No pending tasks. Great work!_")
    lines.append("")

    # ── Personal OS reminders ─────────────────────────────────────────────────
    lines += [
        "## 🧠 Personal OS Reminders",
        "",
        f"- Peak focus hours: **{PERSONAL_OS['schedule']['deep_work_start']:02d}:00 – "
        f"{PERSONAL_OS['schedule']['deep_work_end']:02d}:00**  (protect this time)",
        f"- Tone guideline: _{PERSONAL_OS['email']['tone']}_",
        "",
    ]

    return "\n".join(lines)


def run_briefing() -> str:
    """Synchronous wrapper — safe to call from CLI or non-async contexts."""
    return asyncio.run(build_briefing())
