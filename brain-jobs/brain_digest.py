#!/usr/bin/env python3
"""Daily digest: summarize the last day's Hermes conversations (all profiles) into one inbox note.

Runs as a no-agent Hermes cron script before the nightly ingest. Silent on success; prints one
line only when it fails. Usage: brain_digest.py [hours=24]
A first fill can cover a longer window, e.g. brain_digest.py 720 for the last 30 days.
"""
from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from brain_common import HOME, INBOX, REPORT_RULES, ask_model, chunk, hermes_sessions, render_session  # noqa: E402

STAMP = HOME / ".hermes/cache/brain-digest-last"


def main() -> int:
    hours = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
    now = time.time()
    since = now - hours * 3600
    # never re-digest turns an earlier digest (scheduled or manual) already covered
    if STAMP.exists():
        since = max(since, float(STAMP.read_text().strip() or 0))
    # sessions may have started earlier; keep only turns inside the window
    sessions = []
    for s in hermes_sessions(min(since, now - 30 * 86400)):
        turns = [t for t in s["turns"] if (t[2] or 0) >= since]
        if any(r == "user" for r, _, _ in turns):
            s["turns"] = turns
            sessions.append(s)
    STAMP.parent.mkdir(parents=True, exist_ok=True)
    if not sessions:
        STAMP.write_text(str(now))
        return 0
    day = datetime.fromtimestamp(now).strftime("%Y-%m-%d")
    out = INBOX / f"{datetime.fromtimestamp(now).strftime('%Y-%m-%d-%H%M%S')}-hermes-daily-digest.md"
    blocks = [render_session(s) for s in sessions]
    parts, models = [], set()
    for g in chunk(blocks, 120_000):
        text, model = ask_model(
            "Summarize the owner's Hermes Agent conversations for their personal context wiki. "
            "Capture durable facts only: what they worked on per project, decisions, outcomes "
            "(verified vs proposed), new preferences or corrections they stated, people (work context), "
            "tools/setup changes, open problems and next steps. Skip chit-chat and debugging noise.\n"
            "Headings (omit empty): ## Activity (per project, dated bullets) ## Decisions ## Preferences and "
            "corrections ## People ## Tools and setup ## Open items\n\n"
            f"{REPORT_RULES}\n\nEvidence ({len(g)} sessions):\n\n" + "\n\n".join(g)
        )
        parts.append(text)
        models.add(model)
    ids = ", ".join(f"{s['profile']}:{s['id']}" for s in sessions)
    out.write_text(
        f"---\ncreated: {datetime.fromtimestamp(now).astimezone().isoformat(timespec='seconds')}\n"
        f"contributor: hermes-daily-digest\ncoverage: {day}\nkind: daily-digest\n---\n"
        f"# Hermes daily digest {day}\n\n**Reviewed:** {len(sessions)} sessions active in the last {hours:g} h "
        f"(user/assistant text, tools excluded): {ids}. Summarized by {', '.join(sorted(models))}.\n\n"
        "**Limits:** assistant proposals are not proof of completion; long messages clipped.\n\n"
        + "\n\n".join(parts)
        + "\n"
    )
    STAMP.write_text(str(now))
    return 0  # silent on success; the nightly ingest reports what it processed


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"brain digest FAILED: {e}")
        sys.exit(1)
