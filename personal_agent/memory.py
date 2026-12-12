"""
Local memory store: SQLite for structured tasks + Markdown files for notes.

Schema
──────
tasks  (id TEXT PK, title TEXT, status TEXT, source TEXT, created_at TEXT, due TEXT, tags TEXT)
notes  (id TEXT PK, title TEXT, body TEXT, created_at TEXT, tags TEXT)

Markdown notes are ALSO written to data/notes/<id>.md so they're human-readable
in any editor without needing to open the database.
"""
from __future__ import annotations

import sqlite3
import textwrap
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from .config import MEMORY_DB, NOTES_DIR

TaskStatus = Literal["pending", "in_progress", "done", "cancelled"]


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(MEMORY_DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    return con


def _ensure_schema(con: sqlite3.Connection) -> None:
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id         TEXT PRIMARY KEY,
            title      TEXT NOT NULL,
            status     TEXT NOT NULL DEFAULT 'pending',
            source     TEXT,
            created_at TEXT NOT NULL,
            due        TEXT,
            tags       TEXT
        );
        CREATE TABLE IF NOT EXISTS notes (
            id         TEXT PRIMARY KEY,
            title      TEXT NOT NULL,
            body       TEXT,
            created_at TEXT NOT NULL,
            tags       TEXT
        );
        """
    )
    con.commit()


# ── Tasks ─────────────────────────────────────────────────────────────────────

def add_task(
    title: str,
    source: str = "manual",
    due: str | None = None,
    tags: list[str] | None = None,
) -> dict:
    task_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc).isoformat()
    tags_str = ",".join(tags or [])
    with _db() as con:
        _ensure_schema(con)
        con.execute(
            "INSERT INTO tasks (id, title, status, source, created_at, due, tags) "
            "VALUES (?, ?, 'pending', ?, ?, ?, ?)",
            (task_id, title, source, now, due, tags_str),
        )
    return {"id": task_id, "title": title, "status": "pending", "due": due, "tags": tags or []}


def list_tasks(status: TaskStatus | None = "pending") -> list[dict]:
    with _db() as con:
        _ensure_schema(con)
        if status:
            rows = con.execute(
                "SELECT * FROM tasks WHERE status = ? ORDER BY created_at", (status,)
            ).fetchall()
        else:
            rows = con.execute("SELECT * FROM tasks ORDER BY created_at").fetchall()
    return [dict(r) for r in rows]


def update_task_status(task_id: str, status: TaskStatus) -> bool:
    with _db() as con:
        _ensure_schema(con)
        cur = con.execute(
            "UPDATE tasks SET status = ? WHERE id = ?", (status, task_id)
        )
    return cur.rowcount > 0


# ── Notes ─────────────────────────────────────────────────────────────────────

def add_note(title: str, body: str, tags: list[str] | None = None) -> dict:
    note_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc).isoformat()
    tags_str = ",".join(tags or [])

    with _db() as con:
        _ensure_schema(con)
        con.execute(
            "INSERT INTO notes (id, title, body, created_at, tags) VALUES (?, ?, ?, ?, ?)",
            (note_id, title, body, now, tags_str),
        )

    # Also write a human-readable Markdown file
    md_path = NOTES_DIR / f"{note_id}.md"
    md_path.write_text(
        textwrap.dedent(f"""\
            # {title}

            > Created: {now}  
            > Tags: {tags_str or '—'}

            {body}
        """),
        encoding="utf-8",
    )

    return {"id": note_id, "title": title, "created_at": now, "tags": tags or []}


def list_notes(tag: str | None = None) -> list[dict]:
    with _db() as con:
        _ensure_schema(con)
        if tag:
            rows = con.execute(
                "SELECT * FROM notes WHERE tags LIKE ? ORDER BY created_at DESC",
                (f"%{tag}%",),
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM notes ORDER BY created_at DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def search_memory(query: str) -> dict:
    """Full-text search across tasks and notes (simple LIKE)."""
    q = f"%{query}%"
    with _db() as con:
        _ensure_schema(con)
        tasks = [
            dict(r)
            for r in con.execute(
                "SELECT * FROM tasks WHERE title LIKE ? OR tags LIKE ?", (q, q)
            ).fetchall()
        ]
        notes = [
            dict(r)
            for r in con.execute(
                "SELECT * FROM notes WHERE title LIKE ? OR body LIKE ? OR tags LIKE ?",
                (q, q, q),
            ).fetchall()
        ]
    return {"tasks": tasks, "notes": notes}
