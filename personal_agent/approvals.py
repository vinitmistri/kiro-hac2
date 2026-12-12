"""
Approval Queue — pending_approvals.json

Any action that the guardrails mark as requiring user confirmation is written
here instead of executed.  The CLI's `approve` command reads this file and
triggers the deferred action.

File format (array of objects):
[
  {
    "id":          "abc12345",
    "type":        "send_email" | "create_calendar_event" | ...,
    "description": "Human-readable summary",
    "payload":     { ...action-specific data... },
    "created_at":  "2026-12-12T10:00:00+00:00",
    "status":      "pending" | "approved" | "rejected"
  },
  ...
]
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from .config import APPROVALS_FILE

ActionType = Literal[
    "send_email",
    "create_calendar_event",
    "modify_shared_calendar_invite",
    "delete_file",
    "make_purchase",
]


# ── Internal helpers ──────────────────────────────────────────────────────────

def _load() -> list[dict]:
    if not APPROVALS_FILE.exists():
        return []
    return json.loads(APPROVALS_FILE.read_text(encoding="utf-8"))


def _save(queue: list[dict]) -> None:
    APPROVALS_FILE.parent.mkdir(parents=True, exist_ok=True)
    APPROVALS_FILE.write_text(
        json.dumps(queue, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


# ── Public API ────────────────────────────────────────────────────────────────

def enqueue(action_type: ActionType, description: str, payload: dict[str, Any]) -> str:
    """
    Add an action to the approval queue.
    Returns the new item's id.
    """
    queue = _load()
    item_id = str(uuid.uuid4())[:8]
    queue.append(
        {
            "id": item_id,
            "type": action_type,
            "description": description,
            "payload": payload,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "pending",
        }
    )
    _save(queue)
    return item_id


def list_pending() -> list[dict]:
    return [item for item in _load() if item["status"] == "pending"]


def approve(item_id: str) -> dict | None:
    """
    Mark an item as approved and return it so the caller can execute the action.
    Returns None if item not found.
    """
    queue = _load()
    for item in queue:
        if item["id"] == item_id and item["status"] == "pending":
            item["status"] = "approved"
            _save(queue)
            return item
    return None


def reject(item_id: str) -> bool:
    queue = _load()
    for item in queue:
        if item["id"] == item_id and item["status"] == "pending":
            item["status"] = "rejected"
            _save(queue)
            return True
    return False


def clear_processed() -> int:
    """Remove all approved/rejected items. Returns count removed."""
    queue = _load()
    before = len(queue)
    queue = [i for i in queue if i["status"] == "pending"]
    _save(queue)
    return before - len(queue)
