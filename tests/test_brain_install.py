import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class InstallTest(unittest.TestCase):
    def test_create_and_update_without_duplicate_registrations(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'brain').mkdir()
            hermes = p/'hermes-home'
            jobs = hermes/'cron/jobs.json'
            jobs.parent.mkdir(parents=True)
            jobs.write_text(json.dumps({'jobs': [{'id': 'existing', 'name': 'brain-nightly-ingest', 'enabled': False}]}))
            log = p/'calls.jsonl'
            fake = p/'hermes'
            fake.write_text(f"#!{sys.executable}\nimport json, os, sys\nwith open(os.environ['CALL_LOG'], 'a') as f:\n    f.write(json.dumps(sys.argv[1:])+'\\n')\n")
            fake.chmod(0o755)
            env = dict(os.environ, HOME=d, HERMES_HOME=str(hermes), CALL_LOG=str(log), PATH=f'{d}:{os.environ["PATH"]}')
            command = [sys.executable, str(REPO/'brain-jobs/install.py'), '--timezone', 'Europe/Berlin', '--deliver', 'local', '--with-notes', '--with-digest']
            subprocess.run(command+['--dry-run'], check=True, env=env, capture_output=True)
            self.assertFalse(log.exists())
            self.assertFalse((hermes/'scripts').exists())
            subprocess.run(command, check=True, env=env, capture_output=True)
            calls = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual(calls[0], ['config','set','cron.max_parallel_jobs','1'])
            new = {c[c.index('--name')+1]: c for c in calls if c[:2]==['cron','create']}
            self.assertEqual(set(new), {'brain-backup','brain-daily-digest','brain-weekly-lint','brain-notes-vault-report','brain-health'})
            self.assertEqual(new['brain-notes-vault-report'][2], '0 21 * * *')
            self.assertTrue(all('Europe/Berlin' in c for c in new.values()))
            edit, = [c for c in calls if c[:2]==['cron','edit']]
            self.assertEqual(edit[2],'existing')
            self.assertNotIn('{{HOME}}', edit[edit.index('--prompt')+1])
            self.assertNotIn('resume', [c[1] for c in calls])
            for f in ('brain_common.py','brain_notes_report.py','brain_receipts.py','brain_health.py','brain_backup.sh','brain_digest.py'):
                self.assertTrue((hermes/'scripts'/f).is_file())
                self.assertEqual((hermes/'scripts'/f).stat().st_mode & 0o777, 0o700)
            self.assertFalse(json.loads((hermes/'state/brain/install-args.json').read_text())['jobs']['brain-nightly-ingest'])


if __name__ == '__main__':
    unittest.main()
