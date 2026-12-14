#!/usr/bin/env python3
"""Silent when fresh; alerts only on age, pending work, or archive drift."""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime

H = Path(os.environ.get('HERMES_HOME') or Path.home() / '.hermes')
STATE = Path(os.environ.get('BRAIN_JOB_STATE', H / 'state/brain'))
BRAIN = Path(os.environ.get('WIKI_PATH', Path.home() / 'brain'))


def main():
    now = datetime.now().timestamp()
    jobs = {j['name']: j for j in json.loads((H/'cron/jobs.json').read_text())['jobs']}
    issues = []
    for name, limit in {
        'brain-notes-vault-report': 30, 'brain-daily-digest': 30, 'brain-nightly-ingest': 30,
        'brain-backup': 30, 'brain-weekly-lint': 8*24,
    }.items():
        j = jobs.get(name, {})
        if name in {'brain-notes-vault-report', 'brain-daily-digest'} and not j.get('enabled'):
            continue
        at = j.get('last_run_at')
        nxt = j.get('next_run_at')
        if not j.get('enabled'):
            issues.append(f'{name}: missing or disabled')
        elif not at and nxt and datetime.fromisoformat(nxt).timestamp() > now:
            continue
        elif not at or now - datetime.fromisoformat(at).timestamp() > limit*3600:
            issues.append(f'{name}: no recent run')
        elif j.get('last_status') not in {'ok', 'delivery_queued'}:
            issues.append(f'{name}: last run did not succeed')
    if (STATE/'pending-ingest.json').exists():
        issues.append('Brain intake has a pending claim; preserve it and check the ingest log before retrying.')
    count = sum(p.is_file() and not p.name.startswith('.') and '.sync-conflict-' not in p.name and
                now - p.stat().st_mtime > 30*3600 for p in (BRAIN/'inbox').glob('*.md'))
    if count:
        issues.append(f'{count} inbox note(s) older than 30 hours; review blocked or duplicate sources.')
    v = subprocess.run([sys.executable, str(Path(__file__).with_name('brain_receipts.py')), 'verify'], capture_output=True, text=True, timeout=30)
    if v.returncode:
        issues.append('One or more archive receipts did not verify. Run brain_receipts.py verify on the server.')
    if issues:
        print('Brain health:\n' + '\n'.join('- '+issue for issue in issues))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        print('Brain health check could not read its inputs; check local job state.')
        sys.exit(1)
