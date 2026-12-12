"""
Central configuration for the Personal Automation Agent.
All paths, constants, and decision rules derived from .kiro/steering/personal-os.md
are centralised here so every module imports from one place.
"""
import os
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

MEMORY_DB = DATA_DIR / "memory.db"
APPROVALS_FILE = DATA_DIR / "pending_approvals.json"
NOTES_DIR = DATA_DIR / "notes"
NOTES_DIR.mkdir(exist_ok=True)

STEERING_FILE = ROOT / ".kiro" / "steering" / "personal-os.md"

# ── Personal OS decision rules (mirrors personal-os.md) ─────────────────────
PERSONAL_OS = {
    "identity": {
        "role": "SEO",
        "location": "Ahmedabad",
    },
    "schedule": {
        # 24h clock
        "deep_work_start": 10,
        "deep_work_end": 19,
        "lunch_start": 13,
        "lunch_end": 14,
        "no_meeting_before_hour": 10,
        "buffer_between_calls_minutes": 15,
        "batch_admin_day": "Friday",
        "batch_admin_start": 14,
    },
    "email": {
        "urgent_keywords": ["invoice", "urgent", "deadline"],
        "priority_senders": [],          # populate from env or config file
        "archive_patterns": ["newsletter", "unsubscribe", "promotional"],
        "tone": "Direct, warm, concise, zero corporate fluff.",
    },
    "finance": {
        "flag_purchases_above_usd": 100,
        "cooling_off_hours": 24,
    },
    "guardrails": {
        # Actions that ALWAYS require explicit user approval
        "require_approval": [
            "send_email",
            "delete_file",
            "modify_shared_calendar_invite",
            "make_purchase",
        ],
    },
}

# ── MCP server endpoints  (adjust to match your mcp.json) ───────────────────
MCP_SERVERS = {
    "google_calendar": os.getenv("MCP_GCAL_URL", "http://localhost:3001"),
    "gmail":           os.getenv("MCP_GMAIL_URL", "http://localhost:3002"),
}

# ── LLM (used by brain-dump router) ─────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL      = os.getenv("LLM_MODEL", "gpt-4o-mini")
