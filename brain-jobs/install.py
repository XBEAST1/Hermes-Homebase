#!/usr/bin/env python3
"""Install the reference Brain jobs via the Hermes CLI (default profile)."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import subprocess
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
SCRIPTS = ('brain_backup.sh', 'brain_common.py', 'brain_digest.py', 'brain_notes_report.py', 'brain_receipts.py', 'brain_health.py', 'brain_scope.py', 'brain_check.py')
JOBS = (
    ('brain-notes-vault-report', '0 21 * * *', 'brain_notes_report.py', None),
    ('brain-daily-digest', '30 22 * * *', 'brain_digest.py', None),
    ('brain-nightly-ingest', '0 23 * * *', None, 'nightly_ingest.md'),
    ('brain-backup', '0 3 * * *', 'brain_backup.sh', None),
    ('brain-health', '0 6 * * *', 'brain_health.py', None),
    ('brain-weekly-lint', '0 10 * * 0', None, 'weekly_lint.md'),
)


def save(path: Path, data: bytes, mode: int) -> None:
    if path.absolute() != path.resolve() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_uid != os.getuid())):
        raise ValueError('unsafe installation path')
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
        os.fchmod(stream.fileno(), mode)
    os.replace(stream.name, path)
    if path.read_bytes() != data:
        raise ValueError('installation readback failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timezone', required=True, metavar='IANA')
    parser.add_argument('--deliver', default='local', choices=('local', 'discord', 'telegram'))
    parser.add_argument('--with-notes', action='store_true')
    digest = parser.add_mutually_exclusive_group()
    digest.add_argument('--with-digest', action='store_true')
    digest.add_argument('--without-digest', action='store_true', help='Compatibility alias for the default')
    parser.add_argument('--refresh-only', action='store_true', help='Existing installation: scripts and changed agent prompts only')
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
    state = h/'state/brain'
    baseline = state/'install-args.json'
    expected = {}
    if args.refresh_only:
        if baseline.resolve() != baseline or baseline.stat().st_mode & 0o777 != 0o600 or baseline.stat().st_uid != os.getuid():
            parser.error('unsafe baseline')
        prior = json.loads(baseline.read_text())
        if prior['timezone'] != args.timezone or (state/'pending-ingest.json').exists():
            parser.error('baseline timezone mismatch or pending claim')
    for name, schedule, script, prompt in JOBS:
        existing = [j for j in jobs if j.get('name') == name]
        if len(existing) > 1:
            parser.error(f'duplicate registration for {name}; reconcile before installing')
        old = existing[0] if existing else None
        if args.refresh_only:
            if old:
                expected[name] = old['enabled']
                if old.get('timezone') != args.timezone or old['schedule']['expr'] != schedule or (old.get('script') or None) != script:
                    parser.error('schedule or script drift; reconcile first')
                if prompt and (old.get('prompt') or '').strip() != prompts[prompt].strip():
                    plan.append((name, ['edit', old['id'], '--prompt', prompts[prompt]]))
            continue
        if (name == 'brain-notes-vault-report' and not args.with_notes) or (name == 'brain-daily-digest' and not args.with_digest):
            if old:
                expected[name] = False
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
        expected[name] = old['enabled'] if old else True
        plan.append((name, cmd))
    if args.refresh_only and prior['jobs'] != expected:
        parser.error('registered jobs differ from baseline')
    if args.dry_run:
        print('Refresh scripts and changed prompts only' if args.refresh_only else f'Install in {scripts}; set default cron.max_parallel_jobs=1')
        for name, cmd in plan:
            print(f'{cmd[0]} {name}' if args.refresh_only else f'{cmd[0]} {name} ({args.timezone}; failure delivery: {args.deliver})')
        return
    if state.resolve() != state or scripts.resolve() != scripts:
        parser.error('linked installation directory')
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    scope = state/'scope.json'
    if not scope.exists():
        if jobs_file.exists() and any(j.get('name') == 'brain-nightly-ingest' for j in jobs) and (scripts/'brain_receipts.py').exists():
            parser.error('review intake holds and create private scope.json before upgrading')
        save(scope, b'{}', 0o600)
    from brain_scope import settings
    settings(state)
    scripts.mkdir(parents=True, exist_ok=True)
    for file in SCRIPTS:
        save(scripts/file, (HERE/file).read_bytes(), 0o700)
    save(scripts/'brain_migration.py', (HERE.parent/'tools/brain_migration.py').read_bytes(), 0o700)
    for name, prompt in prompts.items():
        target = scripts/('brain_ingest_prompt.txt' if name=='nightly_ingest.md' else 'brain_weekly_lint_prompt.txt')
        save(target, prompt.encode(), 0o600)
    env = dict(os.environ, HERMES_HOME=str(h))
    if not args.refresh_only:
        subprocess.run(['hermes','config','set','cron.max_parallel_jobs','1'], env=env, check=True)
    for _, cmd in plan:
        subprocess.run(['hermes','cron',*cmd], env=env, check=True)
    if not args.refresh_only:
        save(baseline, json.dumps({'timezone': args.timezone, 'jobs': expected}).encode(), 0o600)


if __name__=='__main__':
    main()
