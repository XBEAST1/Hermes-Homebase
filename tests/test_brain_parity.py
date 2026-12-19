import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.brain_parity import installer_manifest

ROOT = Path(__file__).resolve().parents[1]
INSTALL = installer_manifest()
JOBS, SCRIPTS = INSTALL['JOBS'], INSTALL['SCRIPTS']


class Parity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.h = self.home / '.hermes'
        self.vault = self.home / 'brain'
        self.values = self.h / 'brain-values.json'
        for folder in (self.h / 'scripts', self.h / 'cron', self.h / 'state/brain', self.vault / 'concepts'):
            folder.mkdir(parents=True)
        values = dict(home=str(self.home), hermes_home=str(self.h), wiki_path=str(self.vault),
                      hostname='fixture', user_name='private-marker', tz='UTC', date='2026-01-01')
        self.values.write_text(json.dumps(values))
        self.values.chmod(0o600)

        def render(path):
            text = path.read_text()
            for key, value in values.items():
                text = text.replace('{{' + key.upper() + '}}', value)
            return text

        for name in ('AGENTS.md', 'SCHEMA.md', 'index.md', 'me.md', 'concepts/work-activity.md'):
            (self.vault / name).write_text(render(ROOT / 'templates/brain' / name))
        for name in SCRIPTS:
            # Explicit modes avoid relying on the runner’s umask.
            (self.h / 'scripts' / name).write_bytes((ROOT / 'brain-jobs' / name).read_bytes())
            (self.h / 'scripts' / name).chmod(0o700)
        migration = self.h / 'scripts/brain_migration.py'
        migration.write_bytes((ROOT / 'tools/brain_migration.py').read_bytes())
        migration.chmod(0o700)
        self.jobs = []
        for name, schedule, script, prompt in JOBS:
            self.jobs.append(dict(name=name, enabled='digest' not in name, timezone='UTC',
                                  schedule={'expr': schedule}, script=script, no_agent=bool(script),
                                  prompt=render(ROOT / 'brain-jobs/prompts' / prompt) if prompt else ''))
        self.registry = self.h / 'cron/jobs.json'
        self.registry.write_text(json.dumps({'jobs': self.jobs}))
        (self.h / 'state/brain/install-args.json').write_text(json.dumps({
            'timezone': 'UTC', 'jobs': {j['name']: j['enabled'] for j in self.jobs}}))

        self.registry.chmod(0o600)
        (self.h / 'state/brain/install-args.json').chmod(0o600)

    def check(self, code, values=None):
        script = ROOT / 'tools/brain_parity.py'
        self.assertTrue(script.is_file(), 'parity checker missing')
        p = subprocess.run([sys.executable, str(script), '--values', str(values or self.values)],
                           text=True, capture_output=True)
        self.assertEqual(p.returncode, code, p.stderr + p.stdout)
        for private in ('private-marker', str(self.home)):
            self.assertNotIn(private, p.stdout + p.stderr)
        return p.stdout.strip()

    def test_match_and_one_difference(self):
        with (self.vault / 'me.md').open('a') as f:
            f.write('private-marker\n')
        self.check(0)
        (self.h / 'scripts' / SCRIPTS[0]).write_text('private-marker')
        self.assertEqual(self.check(1), 'scripts/' + SCRIPTS[0])

    def test_missing_insecure_or_linked(self):
        missing = self.h / 'absent'
        self.check(2, missing)
        self.assertFalse(missing.exists())
        linked = self.h / 'linked'
        linked.symlink_to(self.values)
        self.check(2, linked)
        self.values.chmod(0o644)
        self.check(2)

    def test_job_and_page_drift(self):
        self.jobs[1]['enabled'] = True
        self.jobs[2]['prompt'] = 'private-marker'
        self.registry.write_text(json.dumps(self.jobs))
        (self.vault / 'me.md').write_text('private-marker')
        self.assertEqual(set(self.check(1).splitlines()), {
            'brain-daily-digest.enabled', 'brain-nightly-ingest.prompt', 'structure/me.md'})

    def test_script_prompt_and_configuration_drift(self):
        self.jobs[0].update(prompt='private-marker', timezone='Europe/Berlin', schedule={'expr': 'changed'})
        self.registry.write_text(json.dumps(self.jobs))
        (self.vault / 'AGENTS.md').write_text('private-marker')
        self.assertEqual(set(self.check(1).splitlines()), {
            'brain-notes-vault-report.prompt', 'brain-notes-vault-report.timezone',
            'brain-notes-vault-report.schedule', 'AGENTS.md'})

    def test_writable_and_hardlinked_inputs(self):
        for path in (self.h / 'scripts' / SCRIPTS[0], self.registry, self.h / 'state/brain/install-args.json'):
            with self.subTest(path=path.name):
                path.chmod(0o664)
                self.check(2)
                path.chmod(0o600)
        (self.home / 'alias').hardlink_to(self.registry)
        self.check(2)

    def test_migration_drift(self):
        (self.h / 'scripts/brain_migration.py').write_text('private-marker')
        self.assertEqual(self.check(1), 'scripts/brain_migration.py')

    def test_linked_script(self):
        script = self.h / 'scripts' / SCRIPTS[0]
        original = script.rename(self.home / 'copy')
        script.symlink_to(original)
        self.check(2)

    def test_malformed_json(self):
        self.registry.write_text('{private-marker')
        self.check(2)

    def test_duplicate_job_is_an_error(self):
        self.registry.write_text(json.dumps(self.jobs + self.jobs[:1]))
        self.check(2)
