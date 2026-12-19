import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


class BrainAccess(unittest.TestCase):
    def setUp(self):
        self.assertTrue(Path('tools/brain_access.py').exists(), 'missing access tool')
        from tools import brain_access
        self.tool = brain_access
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / 'profiles/coder').mkdir(parents=True)
        for home in (self.root, self.root / 'profiles/coder'):
            (home / 'config.yaml').write_text('{}')
            (home / 'SOUL.md').write_text('Test')

    def test_preserve_and_repeat(self):
        t = self.tool
        for old in ('engineering rules', ['keep', 'engineering rules'], []):
            new = t.merge(old, 'coder')
            self.assertEqual(t.merge(new, 'coder'), new)
            self.assertEqual(str(new).count(t.START), 1)
            if isinstance(old, list):
                self.assertEqual(new[:len(old)], old)
            else:
                self.assertTrue(isinstance(new, str) and new.startswith(old))
        self.assertEqual(set(t.HINTS), set(json.loads(Path('templates/hermes/roles.json').read_text())))

    def test_legacy_needs_exact_approval(self):
        t = self.tool
        legacy = t.LEGACY + '\nPrevious policy'
        before = ['engineering rules\n' + legacy]
        with self.assertRaises(ValueError):
            t.merge(before, 'coder')
        updated = t.merge(before, 'coder', hashlib.sha256(legacy.encode()).hexdigest())
        self.assertTrue(updated[0].startswith('engineering rules\n' + t.START))
        self.assertNotIn('Previous policy', updated[0])

    def test_bad_blocks(self):
        t = self.tool
        for text in (t.START, t.END, t.START + 'unknown' + t.END, t.START * 2 + t.END * 2,
                     '<!-- brain-access:bad -->', [t.START, t.END], ['ok', 7]):
            with self.assertRaises(ValueError):
                t.merge(text, 'coder')

    def test_prompt_not_in_process_arguments(self):
        t = self.tool
        runtime = ['/usr/bin/python3', '-I', '-c', "runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"]
        with patch.object(t.subprocess, 'check_output', return_value=json.dumps(runtime)), patch.object(t.subprocess, 'run') as run:
            run.return_value.returncode = 0
            t.cli('coder', 'set', t.KEY, 'private-marker')
            self.assertNotIn('private-marker', str(run.call_args.args))
            self.assertEqual(run.call_args.kwargs['input'], 'private-marker')

    def test_backup_and_noop(self):
        t = self.tool
        state = {'coder': ['engineering rules']}
        def cli(name, *args):
            if args[0] == 'path':
                return str(self.root / 'profiles' / name / 'config.yaml')
            if args[0] == 'get':
                return json.dumps(state[name])
            self.assertEqual(args[:2], ('set', 'agent.system_prompt'))
            state[name] = json.loads(args[2])
            return ''
        with patch.object(t, 'cli', side_effect=cli):
            self.assertFalse(t.sync(self.root, ['coder'], False))
            self.assertFalse((self.root / 'backups').exists())
            self.assertTrue(t.sync(self.root, ['coder'], True))
            self.assertTrue(t.sync(self.root, ['coder'], True))
            backup, = (self.root / 'backups').glob('*/coder.json')
            self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(backup.read_text()), ['engineering rules'])
            (self.root / 'profiles/ops').symlink_to(self.root / 'profiles/coder')
            with self.assertRaises(ValueError):
                t.sync(self.root, ['ops'], True)
