#!/usr/bin/env python3
"""Daily digest: summarize the last day's Hermes conversations (all profiles) into one inbox note.

Runs as a no-agent Hermes cron script before the nightly ingest. Silent on success; prints one
line only when it fails. Usage: brain_digest.py [hours=24]
A first fill can cover a longer window, e.g. brain_digest.py 720 for the last 30 days.
"""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent))
from brain_common import HERMES_HOME, INBOX, REPORT_RULES, ask_model, chunk, hermes_sessions, render_session  # noqa: E402

STAMP = HERMES_HOME / "cache/brain-digest-last"
ZONE = ZoneInfo(os.environ.get('BRAIN_TZ') or 'Asia/Karachi')

def advance(end: float) -> None:
    with tempfile.NamedTemporaryFile(mode='w', dir=STAMP.parent, prefix='.', delete=False) as f:
        f.write(str(end))
        p = Path(f.name)
    p.replace(STAMP)

def main() -> int:
    hours = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
    opened_at = time.time()
    if not 0 < hours <= 720:
        raise ValueError('window must be between 0 and 720 hours')
    since = float(STAMP.read_text().strip()) if STAMP.exists() else opened_at - hours * 3600
    if since >= opened_at:
        return 0
    # After downtime catch up from the last successful end, in bounded slices.
    now = min(opened_at, since + max(hours, 72) * 3600)
    sessions = []
    for s in hermes_sessions(since, now):
        turns = [t for t in s["turns"] if since <= (t[2] or 0) < now]
        if turns and any(r == "user" for r, _, _ in s["turns"]):
            s["turns"] = turns
            sessions.append(s)
    STAMP.parent.mkdir(parents=True, exist_ok=True)
    if not sessions:
        advance(now)
        return 0
    start, end = (datetime.fromtimestamp(t, ZONE) for t in (since, now))
    day = end.date().isoformat()
    token = hashlib.sha256(str(since).encode()).hexdigest()[:12]
    out = INBOX / f"{start.strftime('%Y-%m-%d-%H%M%S')}-hermes-daily-digest-{token}.md"
    prior = next((p for p in [out, *(INBOX.parent / 'raw').glob(f'*/*/{out.name}')] if p.is_file()), None)
    if prior:
        marker = next(line.partition(': ')[2] for line in prior.read_text().splitlines()[:12] if line.startswith('coverage_end: '))
        advance(datetime.fromisoformat(marker).timestamp())
        return 0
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
    report = (
        f"---\ncreated: {datetime.now(ZONE).isoformat(timespec='seconds')}\n"
        f"contributor: hermes-daily-digest\ncoverage: {day}\nkind: daily-digest\n"
        f"coverage_start: {start.isoformat()}\ncoverage_end: {end.isoformat()}\n---\n"
        f"# Hermes daily digest through {day}\n\n**Reviewed:** {len(sessions)} conversations with messages in the coverage window "
        f"(user/assistant text, tools excluded): {ids}. Summarized by {', '.join(sorted(models))}.\n\n"
        "**Limits:** assistant proposals are not proof of completion; long messages clipped. "
        "Conversation timestamps do not measure focus time.\n\n"
        + "\n\n".join(parts) + "\n"
    )
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=INBOX, prefix='.', delete=False) as f:
        temp = Path(f.name)
        f.write(report)
    try:
        os.link(temp, out)
    finally:
        temp.unlink(missing_ok=True)
    advance(now)
    return 0  # silent on success; the nightly ingest reports what it processed


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"brain digest FAILED: {e}")
        sys.exit(1)
