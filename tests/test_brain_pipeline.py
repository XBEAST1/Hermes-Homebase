import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'brain-jobs'

class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.vault = self.root / 'brain'
        (self.vault / 'inbox').mkdir(parents=True)
        self.env = dict(os.environ, WIKI_PATH=str(self.vault), BRAIN_JOB_STATE=str(self.root / 'state'))

    def run_script(self, script, *args, ok=True):
        p = subprocess.run(['python3', str(SCRIPTS / script), *args], env=self.env, capture_output=True, text=True)
        self.assertEqual(ok, p.returncode == 0, p.stderr + p.stdout)
        return p.stdout

    def test_exclusions_before_hash(self):
        import json
        self.env['BRAIN_HOLD_INBOX'] = 'held.md'
        (self.vault / 'log.md').write_text('## [2025-01-01] blocked | blocked.md\n')
        for name in ('held.md', 'blocked.md', 'ready.md'):
            path = self.vault / 'inbox' / name
            path.write_text('marker')
            os.utime(path, (1, 1))
        scan = json.loads(self.run_script('brain_receipts.py', 'scan'))
        self.assertEqual(scan['held'], ['held.md'])
        self.assertEqual(scan['blocked'], ['blocked.md'])
        self.assertEqual([i['name'] for i in scan['inbox']], ['ready.md'])
        for name in ('held.md', 'blocked.md'):
            self.run_script('brain_receipts.py', 'claim', name, hashlib.sha256(b'marker').hexdigest(), ok=False)

    def test_include_scope(self):
        import json
        root = self.root / 'notes'
        root.mkdir()
        for name in ('yes.md','no.md'):
            (root / name).write_text('test')
        self.env.update(BRAIN_NOTES_PATH=str(root), BRAIN_NOTES_INCLUDE='yes.md')
        self.run_script('brain_notes_report.py')
        self.assertEqual(list(json.loads((self.root / 'state/notes-snapshot.json').read_text())['files']), ['yes.md'])
        self.env['BRAIN_NOTES_INCLUDE'] = '../bad'
        self.run_script('brain_notes_report.py', ok=False)

    def test_notes_report_requires_explicit_source(self):
        self.env.pop('BRAIN_NOTES_PATH', None)
        output = self.run_script('brain_notes_report.py', ok=False)
        self.assertIn('BRAIN_NOTES_PATH', output)
        self.assertFalse((self.root / 'state/notes-snapshot.json').exists())

    def test_notes_bootstrap_then_new_evidence_only(self):
        notes = self.root / 'notes'
        folder = notes / 'Guides'
        folder.mkdir(parents=True)
        md = folder / 'Accessibility.md'
        md.write_text('old note body')
        self.env['BRAIN_NOTES_PATH'] = str(notes)
        run = lambda: self.run_script('brain_notes_report.py')
        run()
        self.assertEqual([], list((self.vault / 'inbox').iterdir()))
        md.write_text('new note body not to be copied')
        (notes / 'private.md').write_text('excluded')
        run()
        report, = (self.vault / 'inbox').glob('*.md')
        text = report.read_text()
        self.assertIn('coverage_start:', text)
        self.assertIn('coverage_end:', text)
        self.assertIn('Guides/Accessibility.md', text)
        self.assertNotIn(str(notes), text)
        self.assertNotIn('new note body', text)
        self.assertNotIn('private.md', text)
        run()
        self.assertEqual([report], list((self.vault / 'inbox').glob('*.md')))
        new_source = self.root / 'replacement'
        new_source.mkdir()
        (new_source / 'Overview.md').write_text('Replacement source')
        self.env['BRAIN_NOTES_PATH'] = str(new_source)
        run()
        self.assertEqual([report], list((self.vault / 'inbox').glob('*.md')))

    def test_receipt_and_duplicate_detection(self):
        md = self.vault / 'inbox/2026-12-13-221200-owner-test.md'
        data = b'---\ncontributor: owner\ncoverage: 2026-12-13\n---\nSafe test.\r\n'
        md.write_bytes(data)
        run = lambda *a, **kw: self.run_script('brain_receipts.py', *a, **kw)
        p = json.loads(run('claim', md.name, hashlib.sha256(data).hexdigest()))
        self.assertEqual(p['sha256'], hashlib.sha256(data).hexdigest())
        self.assertTrue(md.exists())
        self.assertIn('pending', run('scan'))
        run('finish', md.name, ok=False)
        (self.vault / 'log.md').write_text(f"## [2026-12-14] ingest | {md.name}\n- Source: {p['archived_path']}\n")
        run('finish', md.name)
        self.assertFalse(md.exists())
        self.assertEqual(data, (self.vault / p['archived_path']).read_bytes())
        receipt, = (self.vault / '_meta/ingestion').glob('*.json')
        self.assertEqual(p['sha256'], json.loads(receipt.read_text())['sha256'])
        md.write_bytes(data)
        os.utime(md, (1, 1))
        self.assertIn('duplicate', run('scan'))
        run('claim', md.name, p['sha256'], ok=False)
        (self.vault / p['archived_path']).write_text('changed')
        run('verify', ok=False)

if __name__ == '__main__':
    unittest.main(verbosity=2)
