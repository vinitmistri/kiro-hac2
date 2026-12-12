# Behavioral Patterns & Lessons Learned

> This file is maintained by Kiro. Each entry is appended after a daily review analysis.
> Format: `[YYYY-MM-DD] — Category — Observation — Recommended fix`

---

## Recurring Bottlenecks

### 🔴 Late Afternoon Start Drift
- **Pattern:** Tasks scheduled at 2:00 PM routinely start 20–30 minutes late because the 1:00–2:00 PM lunch buffer bleeds over or an unplanned call slips in.
- **Root cause:** No hard calendar block protecting the 2:00 PM restart slot.
- **Fix:** Add a recurring 1:55 PM "Focus reset" 5-minute block as a re-entry cue. Treat 2:00 PM blocks as immovable.
- **First observed:** 2026-12-12

### 🔴 Deep Work Underestimation on SEO Deliverables
- **Pattern:** SEO content and audit tasks (reports, keyword decks) consistently take 1.5–2× longer than planned.
- **Root cause:** Revision cycles (H1, meta, structure edits) are not accounted for in initial estimates.
- **Fix:** Add a 30-minute "revision buffer" to any SEO deliverable block. If not used, treat it as a bonus.
- **First observed:** 2026-12-12

### 🟡 Context Switching Mid-Block
- **Pattern:** Slack and unplanned pings disrupt afternoon deep work blocks, costing ~20–30 minutes of recovery time each.
- **Root cause:** Notifications not silenced during focus blocks.
- **Fix:** Default all deep work blocks (10 AM–1 PM and 2 PM–5 PM) to DND. Batch async responses at 5:00 PM.
- **First observed:** 2026-12-12

### 🟡 End-of-Day Task Deferral
- **Pattern:** The last task of the day is frequently skipped when earlier tasks overran.
- **Root cause:** No time buffer at the end of the deep work window; tasks pile up.
- **Fix:** Never schedule more than 3 deep work tasks in a single day. Keep the 6:00–7:00 PM slot as overflow/carry-forward, not new work.
- **First observed:** 2026-12-12

---

## What Works Well

| Pattern | Evidence |
|---------|----------|
| Morning block (10 AM–1 PM) is reliably high-output | Consistently rated 🟢 High focus |
| Short async task batches (email replies) are fast and clean | Completed within or under planned time |
| Friday admin batching aligns with low-energy end-of-week | Steering rule confirmed effective |

---

## Decision Rules Reinforced

- Respect the **1:00–2:00 PM hard lunch block** — do not let calls slip past 1:00 PM.
- **Deep work hours are 10 AM–7 PM** but effective output degrades after 5 PM; schedule creative/strategic work before 5 PM.
- SEO deliverables = always add a 30-min revision buffer.

---

## Carry-Forward Signals

When a task is deferred two days in a row, flag it for one of:
1. **Break it down** — it's probably too large for a single block.
2. **Delegate or drop** — apply the "does this move the needle?" test from the steering manual.
3. **Batch it** — if it's admin-flavored, move it to Friday afternoon.

---

_Last updated: 2026-12-12 by Kiro (daily-review analysis)_
