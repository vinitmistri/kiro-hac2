"""
Approval Executor

Takes an approved item from the approval queue and runs the actual action.
This is the ONLY place where side-effectful, external actions are triggered —
everything else just queues.
"""
from __future__ import annotations

import logging

from .approvals import approve, reject
from .mcp_client import create_calendar_event, save_draft, send_draft

log = logging.getLogger(__name__)


async def execute_approved(item_id: str) -> str:
    """
    Approve and execute one queued action.
    Returns a human-readable outcome string.
    """
    item = approve(item_id)
    if not item:
        return f"Item '{item_id}' not found or already processed."

    action_type = item["type"]
    payload     = item["payload"]

    try:
        if action_type == "send_email":
            # Save the draft via MCP, then send it
            draft = await save_draft(
                to=payload.get("to", ""),
                subject=payload.get("subject", ""),
                body=payload.get("body", ""),
            )
            sent = await send_draft(draft["id"])
            return (
                f"✅ Email sent to {payload.get('to')}  "
                f"(subject: '{payload.get('subject')}')"
            )

        elif action_type == "create_calendar_event":
            event = await create_calendar_event(
                summary=payload.get("summary", ""),
                start=payload.get("start", ""),
                end=payload.get("end", ""),
                description=payload.get("description", ""),
            )
            return (
                f"✅ Calendar event created: '{event.get('summary')}'  "
                f"{event.get('start')} – {event.get('end')}"
            )

        elif action_type == "make_purchase":
            # Placeholder — integrate with purchasing API here
            return f"✅ Purchase approved: {payload}"

        else:
            return f"⚠️  Unknown action type '{action_type}' — marked approved but not executed."

    except ValueError as ve:
        # Scheduling rule violation etc.
        reject(item_id)
        return f"❌ Action blocked by personal-os rule: {ve}"
    except Exception as exc:  # noqa: BLE001
        log.exception("Executor error for item %s", item_id)
        return f"❌ Execution failed: {exc}"


def run_execute(item_id: str) -> str:
    import asyncio
    return asyncio.run(execute_approved(item_id))
