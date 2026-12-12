"""
Smoke test — runs without any live MCP servers or API keys.
Verifies every module imports and the core happy paths work.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))

# ── 1. Config loads ───────────────────────────────────────────────────────────
from personal_agent.config import PERSONAL_OS, DATA_DIR
assert PERSONAL_OS["schedule"]["no_meeting_before_hour"] == 10
print("✅  config OK")

# ── 2. Memory: add task + note, list, search ──────────────────────────────────
from personal_agent.memory import add_task, list_tasks, add_note, list_notes, search_memory
t = add_task("Write smoke-test report", source="test", due="2026-12-15", tags=["test"])
assert t["status"] == "pending"
tasks = list_tasks(status="pending")
assert any(x["id"] == t["id"] for x in tasks)

n = add_note("Smoke test note", "This is a test body.", tags=["test"])
notes = list_notes()
assert any(x["id"] == n["id"] for x in notes)

results = search_memory("smoke")
assert results["tasks"] or results["notes"]
print("✅  memory OK")

# ── 3. Approvals: enqueue, list, reject ───────────────────────────────────────
from personal_agent.approvals import enqueue, list_pending, reject, clear_processed
item_id = enqueue(
    "send_email",
    description="Test email to nobody",
    payload={"to": "test@example.com", "subject": "Hi", "body": "Hello"},
)
pending = list_pending()
assert any(p["id"] == item_id for p in pending)
reject(item_id)
pending2 = list_pending()
assert not any(p["id"] == item_id for p in pending2)
clear_processed()
print("✅  approvals OK")

# ── 4. Brain-dump router (heuristic path, no LLM) ─────────────────────────────
from personal_agent.router import run_route
result = run_route("TODO: finish the quarterly SEO report by 2026-12-20")
assert result.tasks, "Expected at least one task extracted"
print(f"✅  router OK  — extracted: {result.summary()}")

# ── 5. Morning briefing (stub MCP data) ──────────────────────────────────────
from personal_agent.briefing import run_briefing
briefing = run_briefing()
assert "Morning Briefing" in briefing
assert "Calendar" in briefing
assert "Emails" in briefing
assert "Tasks" in briefing
print("✅  briefing OK")

print("\n🎉  All smoke tests passed.")
