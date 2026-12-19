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


RECEIPTS = Path(__file__).with_name('brain_receipts.py')


def queue_status(now, ingest):
    scan = subprocess.run([sys.executable, str(RECEIPTS), 'scan'], capture_output=True,
                          text=True, timeout=30, check=True)
    snapshot = json.loads(scan.stdout)
    pending = snapshot['pending']
    counts = dict.fromkeys(('ready', 'blocked', 'duplicate', 'held', 'pending'), 0)
    old = dict.fromkeys(('ready', 'blocked', 'duplicate'), 0)
    counts['held'] = len(snapshot.get('held', []))
    counts['blocked'] = len(snapshot['blocked'])
    counts['pending'] = int(pending is not None)
    oldest = None
    for item in snapshot['inbox']:
        name = item['name']
        if pending and name == pending['inbox_name']:
            continue
        kind = item['status']
        try:
            age = (now - (BRAIN / 'inbox' / name).stat().st_mtime) / 3600
        except FileNotFoundError:  # A maintainer may have archived it since scan.
            continue
        counts[kind] += 1
        if age > 30:
            old[kind] += 1
        if kind == 'ready' and (oldest is None or age > oldest):
            oldest = age
    return {'counts': counts, 'over_30h': old, 'oldest_ready_hours': oldest,
            'last_ingest_run_at': ingest.get('last_run_at'),
            'last_ingest_status': ingest.get('last_status')}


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
    status = queue_status(now, jobs.get('brain-nightly-ingest', {}))
    if sys.argv[1:] == ['--status']:
        print(json.dumps(status))
        return
    if status['counts']['pending']:
        issues.append('Brain intake has a pending claim; preserve it and check the ingest log before retrying.')
    old = sum(status['over_30h'].values())
    if old:
        issues.append(f'{old} ready or duplicate note(s) older than 30 hours.')
    if status['counts']['blocked']:
        issues.append(f"{status['counts']['blocked']} blocked note(s) need owner review.")
    report = subprocess.run([sys.executable, str(Path(__file__).with_name('brain_check.py')), '--json', str(BRAIN)],
                            text=True, capture_output=True, timeout=30)
    if report.returncode not in (0,1):
        issues.append('Published pages could not be checked.')
    elif (count := json.loads(report.stdout)['count']):
        issues.append(f'{count} published-page findings; run brain_check.py --strict locally.')
    v = subprocess.run([sys.executable, str(Path(__file__).with_name('brain_receipts.py')), 'verify'], capture_output=True, text=True, timeout=30)
    if v.returncode:
        issues.append('One or more archive receipts did not verify. Run brain_receipts.py verify on the server.')
    if issues:
        print('Brain health: ' + ' '.join(issues))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        print('Brain health check could not read its inputs; check local job state.')
        sys.exit(1)
