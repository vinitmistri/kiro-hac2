"""
Personal Automation Agent — CLI

Usage
─────
  python -m personal_agent                      # interactive REPL
  python -m personal_agent briefing             # print morning briefing
  python -m personal_agent dump "I need to..."  # route a brain-dump
  python -m personal_agent queue                # list pending approvals
  python -m personal_agent approve <id>         # approve & execute one item
  python -m personal_agent reject  <id>         # reject one item
  python -m personal_agent tasks                # list pending tasks
  python -m personal_agent notes                # list recent notes
  python -m personal_agent search <query>       # search memory
  python -m personal_agent clear                # remove processed approvals
"""
from __future__ import annotations

import json
import sys
import textwrap


# ── Helpers ──────────────────────────────────────────────────────────────────

def _hr(char: str = "─", width: int = 60) -> str:
    return char * width


def _print_briefing() -> None:
    from .briefing import run_briefing
    print(run_briefing())


def _print_queue() -> None:
    from .approvals import list_pending
    items = list_pending()
    if not items:
        print("✅ Approval queue is empty.")
        return
    print(f"\n{_hr()}")
    print(f"  Pending Approvals ({len(items)})")
    print(_hr())
    for item in items:
        print(f"\n  ID : {item['id']}")
        print(f"  Type  : {item['type']}")
        print(f"  Desc  : {item['description']}")
        print(f"  Created: {item['created_at']}")
        print(f"  Payload: {json.dumps(item['payload'], indent=4)}")
    print()


def _do_dump(text: str) -> None:
    from .router import run_route
    result = run_route(text)
    print("\n" + result.summary())
    if result.tasks:
        print("\nTasks saved:")
        for t in result.tasks:
            print(f"  [{t['id']}] {t['title']}")
    if result.events:
        print("\nEvents queued for approval:")
        for ev in result.events:
            print(f"  [approval:{ev['approval_id']}] {ev.get('summary')} @ {ev.get('start')}")
    if result.notes:
        print("\nNotes saved:")
        for n in result.notes:
            print(f"  [{n['id']}] {n['title']}")
    if result.emails:
        print("\nEmail drafts queued for approval:")
        for em in result.emails:
            print(f"  [approval:{em['approval_id']}] → {em.get('to')}  '{em.get('subject')}'")
    print()


def _do_approve(item_id: str) -> None:
    from .executor import run_execute
    print(run_execute(item_id))


def _do_reject(item_id: str) -> None:
    from .approvals import reject
    ok = reject(item_id)
    print(f"Rejected {item_id}." if ok else f"Item '{item_id}' not found.")


def _do_tasks() -> None:
    from .memory import list_tasks
    tasks = list_tasks(status="pending")
    if not tasks:
        print("No pending tasks.")
        return
    print(f"\nPending tasks ({len(tasks)}):")
    for t in tasks:
        due = f"  due {t['due']}" if t.get("due") else ""
        print(f"  [{t['id']}] {t['title']}{due}")
    print()


def _do_notes() -> None:
    from .memory import list_notes
    notes = list_notes()
    if not notes:
        print("No notes yet.")
        return
    print(f"\nNotes ({len(notes)}):")
    for n in notes:
        print(f"  [{n['id']}] {n['title']}  ({n['created_at'][:10]})")
    print()


def _do_search(query: str) -> None:
    from .memory import search_memory
    result = search_memory(query)
    tasks = result["tasks"]
    notes = result["notes"]
    if not tasks and not notes:
        print(f"No results for '{query}'.")
        return
    if tasks:
        print(f"\nTasks matching '{query}':")
        for t in tasks:
            print(f"  [{t['id']}] {t['title']}")
    if notes:
        print(f"\nNotes matching '{query}':")
        for n in notes:
            print(f"  [{n['id']}] {n['title']}")
    print()


def _do_clear() -> None:
    from .approvals import clear_processed
    n = clear_processed()
    print(f"Cleared {n} processed item(s) from queue.")


# ── Interactive REPL ─────────────────────────────────────────────────────────

_HELP = textwrap.dedent("""\
    Commands:
      briefing            Morning briefing
      dump <text>         Route a brain-dump
      queue               Show pending approvals
      approve <id>        Approve & execute
      reject  <id>        Reject
      tasks               List pending tasks
      notes               List notes
      search <q>          Search memory
      clear               Clear processed approvals
      help / ?            This help
      quit / exit         Exit
""")


def _repl() -> None:
    print("🤖 Personal Automation Agent  (type 'help' for commands)")
    while True:
        try:
            line = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break
        if not line:
            continue
        parts = line.split(maxsplit=1)
        cmd   = parts[0].lower()
        arg   = parts[1] if len(parts) > 1 else ""

        if cmd in ("quit", "exit"):
            print("Bye!")
            break
        elif cmd in ("help", "?"):
            print(_HELP)
        elif cmd == "briefing":
            _print_briefing()
        elif cmd == "dump":
            if arg:
                _do_dump(arg)
            else:
                print("Usage: dump <text>")
        elif cmd == "queue":
            _print_queue()
        elif cmd == "approve":
            if arg:
                _do_approve(arg)
            else:
                print("Usage: approve <id>")
        elif cmd == "reject":
            if arg:
                _do_reject(arg)
            else:
                print("Usage: reject <id>")
        elif cmd == "tasks":
            _do_tasks()
        elif cmd == "notes":
            _do_notes()
        elif cmd == "search":
            if arg:
                _do_search(arg)
            else:
                print("Usage: search <query>")
        elif cmd == "clear":
            _do_clear()
        else:
            print(f"Unknown command '{cmd}'. Type 'help'.")


# ── Entry point ───────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> None:
    args = argv if argv is not None else sys.argv[1:]

    if not args:
        _repl()
        return

    cmd  = args[0].lower()
    rest = " ".join(args[1:])

    if cmd == "briefing":
        _print_briefing()
    elif cmd == "dump":
        _do_dump(rest or input("Brain dump text: "))
    elif cmd == "queue":
        _print_queue()
    elif cmd == "approve":
        _do_approve(rest or input("Approval ID: "))
    elif cmd == "reject":
        _do_reject(rest or input("Approval ID: "))
    elif cmd == "tasks":
        _do_tasks()
    elif cmd == "notes":
        _do_notes()
    elif cmd == "search":
        _do_search(rest or input("Search query: "))
    elif cmd == "clear":
        _do_clear()
    else:
        print(f"Unknown command '{cmd}'.")
        print(_HELP)
        sys.exit(1)
