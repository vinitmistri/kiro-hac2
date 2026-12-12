# Personal Automation Agent

A modular Python agent that integrates Google Calendar, Gmail, and a local
Markdown/SQLite memory store via MCP.  It reads your personal decision rules
from `.kiro/steering/personal-os.md` before every action.

---

## Features

| Module | What it does |
|--------|-------------|
| **Morning Briefing** | Aggregates today's events, priority emails, and pending tasks into one Markdown digest |
| **Brain-Dump Router** | Accepts messy text, extracts tasks/events/notes/emails via LLM (falls back to heuristic offline), routes each to the right tool |
| **Approval Queue** | *Never* sends email or modifies shared calendars automatically — saves everything to `data/pending_approvals.json` for one-click approval |
| **Memory Store** | SQLite tasks + Markdown note files in `data/` |
| **Personal OS** | All scheduling, email triage, and finance guardrails come from `.kiro/steering/personal-os.md` |

---

## Quick Start

```bash
# 1. Install deps
pip install -r requirements.txt

# 2. Set environment variables
cp .env.example .env
# edit .env — add OPENAI_API_KEY and MCP server URLs

# 3. (Optional) Start MCP servers
#    See mcp.example.json — copy to .kiro/settings/mcp.json and configure OAuth
#    The agent works offline with stub data if MCP servers are unavailable.

# 4. Run
python -m personal_agent            # interactive REPL
python -m personal_agent briefing   # one-shot morning briefing
```

---

## CLI Reference

```
briefing              Print morning briefing
dump <text>           Route a brain-dump string
queue                 List items waiting for approval
approve <id>          Approve and execute one queued action
reject  <id>          Reject one queued action
tasks                 List pending tasks
notes                 List saved notes
search <query>        Full-text search across tasks and notes
clear                 Remove already-processed approval entries
```

**Interactive REPL example:**

```
> briefing
# 🌅 Morning Briefing — Saturday, 12 December 2026
...

> dump Send a follow-up email to client@example.com about the invoice
Extracted: 1 email draft(s) queued for approval.
  [approval:a3f2b1c0] → client@example.com  'Send a follow-up email...'

> queue
  ID : a3f2b1c0
  Type  : send_email
  Desc  : Send email to client@example.com — subject: '...'

> approve a3f2b1c0
✅ Email sent to client@example.com (subject: '...')
```

---

## Project Layout

```
personal_agent/
├── __init__.py
├── __main__.py        ← python -m personal_agent
├── cli.py             ← CLI + interactive REPL
├── config.py          ← paths, personal-os constants, MCP URLs
├── mcp_client.py      ← async MCP client (Calendar + Gmail)
├── memory.py          ← SQLite tasks + Markdown notes
├── approvals.py       ← pending_approvals.json read/write
├── briefing.py        ← Morning Briefing Engine
├── router.py          ← Brain-Dump Router (LLM + heuristic)
└── executor.py        ← executes approved actions

data/                  ← created at runtime (git-ignored)
├── memory.db
├── pending_approvals.json
└── notes/

.kiro/steering/personal-os.md   ← YOUR decision rules (always loaded)
mcp.example.json                ← MCP config template
.env.example                    ← environment variable template
```

---

## Personal OS Guardrails (from personal-os.md)

- **No meetings** before 10:00 AM or during lunch (13:00–14:00).
- **15-minute buffer** enforced between back-to-back calendar slots.
- Emails flagged urgent if subject contains: *invoice*, *urgent*, *deadline*.
- Purchases over **$100** are flagged with a 24-hour cooling-off rule.
- **Email, calendar modification, file deletion** → always queued, never automatic.

---

## MCP Setup

1. Copy `mcp.example.json` → `.kiro/settings/mcp.json`
2. Create a Google Cloud OAuth 2.0 client and generate a refresh token with
   `https://www.googleapis.com/auth/calendar` and `https://mail.google.com/` scopes.
3. Fill in `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN`.
4. Reload MCP servers from the Kiro MCP panel (or restart Kiro).

> **Without MCP servers the agent runs entirely on stub data** — all features
> still work, events/emails just show `[stub]` labels.
