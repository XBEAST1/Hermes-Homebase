import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class Check(unittest.TestCase):
    def test_rules(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'entities').mkdir()
            (root / 'SCHEMA.md').write_text(Path('templates/brain/SCHEMA.md').read_text())
            (root / 'index.md').write_text('Knowledge pages: 2\n- [[atlas|Atlas]]: overview\n- [[me]]')
            (root / 'me.md').write_text(Path('templates/brain/me.md').read_text().replace('{{DATE}}','2026-01-01').replace('[[work-activity]]','[[atlas#History]]'))
            page = (root / 'me.md').read_text().replace('type: me','type: entity').replace('[me]', '[tool]').split('# Me')[0] + '# Atlas\n## Current state\nVerified: 2026-01-01 via check\n- [verified] available [[me]]\n## History\n'
            for a,b,code in [('Current state','Before','current'),('Verified:', 'At:', 'verification'),('[verified]','[bad]','label'),('[[me]]','[[absent]]','link'),('[tool]','[odd]','tag'),('title:', 'other:', 'fields'),('## History','## History\n## History','heading'),('','','')]:
                with self.subTest(code=code):
                    (root/'entities/atlas.md').write_text(page.replace(a,b))
                    r = subprocess.run(['python3','brain-jobs/brain_check.py','--json','--strict',str(root)], capture_output=True,text=True)
                    self.assertEqual(r.returncode, int(bool(code)), r.stderr + r.stdout)
                    if code:
                        self.assertIn(code,json.loads(r.stdout)['issues'])
