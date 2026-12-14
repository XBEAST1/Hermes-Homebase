#!/usr/bin/env python3
"""Install the reference Brain jobs via the Hermes CLI (default profile)."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
SCRIPTS = ('brain_backup.sh', 'brain_common.py', 'brain_digest.py', 'brain_notes_report.py', 'brain_receipts.py', 'brain_health.py')
JOBS = (
    ('brain-notes-vault-report', '0 21 * * *', 'brain_notes_report.py', None),
    ('brain-daily-digest', '30 22 * * *', 'brain_digest.py', None),
    ('brain-nightly-ingest', '0 23 * * *', None, 'nightly_ingest.md'),
    ('brain-backup', '0 3 * * *', 'brain_backup.sh', None),
    ('brain-health', '0 6 * * *', 'brain_health.py', None),
    ('brain-weekly-lint', '0 10 * * 0', None, 'weekly_lint.md'),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timezone', required=True, metavar='IANA')
    parser.add_argument('--deliver', default='local', choices=('local', 'discord', 'telegram'))
    parser.add_argument('--with-notes', action='store_true')
    parser.add_argument('--without-digest', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    ZoneInfo(args.timezone)
    home = Path.home()
    if not args.dry_run and not (home/'brain').is_dir():
        parser.error('initialize ~/brain in Phase 05 before registering jobs')
    h = Path(os.environ.get('HERMES_HOME') or home/'.hermes').expanduser().resolve()
    # One profile owns these files and the default session database. Don't accidentally
    # apply this plan from a different active profile/environment.
    if h.parent.name == 'profiles':
        parser.error('run this installer from the default Hermes profile')
    jobs_file = h/'cron/jobs.json'
    raw = json.loads(jobs_file.read_text()) if jobs_file.exists() else {'jobs': []}
    jobs = raw if isinstance(raw, list) else raw['jobs']
    scripts = h/'scripts'
    prompts = {name: (HERE/'prompts'/name).read_text().replace('{{HOME}}', str(home)).replace('{{HERMES_HOME}}', str(h)) for _, _, _, name in JOBS if name}
    plan = []
    for name, schedule, script, prompt in JOBS:
        existing = [j for j in jobs if j.get('name') == name]
        if len(existing) > 1:
            parser.error(f'duplicate registration for {name}; reconcile before installing')
        old = existing[0] if existing else None
        if (name == 'brain-notes-vault-report' and not args.with_notes) or (name == 'brain-daily-digest' and args.without_digest):
            if old and old.get('enabled'):
                plan.append((name, ['pause', old['id']]))
            continue
        cmd = ['edit', old['id'], '--schedule', schedule] if old else ['create', schedule, '--name', name]
        cmd += ['--timezone', args.timezone, '--deliver', 'local' if name=='brain-notes-vault-report' else args.deliver, '--failure-deliver', args.deliver]
        if script:
            cmd += ['--script', script, '--no-agent']
            if name in ('brain-notes-vault-report', 'brain-health'):
                cmd += ['--interpreter', '/usr/bin/python3']
            if name == 'brain-notes-vault-report':
                cmd += ['--catch-up', 'on']
        else:
            cmd += ['--skill', 'llm-wiki', '--workdir', str(home/'brain'), '--reasoning-effort', 'low']
            cmd += ['--prompt', prompts[prompt], '--agent', '--script', ''] if old else [prompts[prompt]]
        plan.append((name, cmd))
    if args.dry_run:
        print(f'Install in {scripts}; set default cron.max_parallel_jobs=1')
        for name, cmd in plan:
            print(f'{cmd[0]} {name} ({args.timezone}; failure delivery: {args.deliver})')
        return
    scripts.mkdir(parents=True, exist_ok=True)
    for file in SCRIPTS:
        shutil.copyfile(HERE/file, scripts/file)
    for name, prompt in prompts.items():
        target = scripts/('brain_ingest_prompt.txt' if name=='nightly_ingest.md' else 'brain_weekly_lint_prompt.txt')
        target.write_text(prompt)
    env = dict(os.environ, HERMES_HOME=str(h))
    subprocess.run(['hermes','config','set','cron.max_parallel_jobs','1'], env=env, check=True)
    for _, cmd in plan:
        subprocess.run(['hermes','cron',*cmd], env=env, check=True)


if __name__=='__main__':
    main()
