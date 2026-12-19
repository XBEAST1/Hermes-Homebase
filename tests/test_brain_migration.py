from pathlib import Path
import tempfile
import unittest


class Migration(unittest.TestCase):
    def test_snapshot_and_refusal(self):
        from tools.brain_migration import snapshot
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            vault = home / 'brain'
            (vault / 'entities').mkdir(parents=True)
            (home / '.hermes/backups').mkdir(parents=True, mode=0o700)
            for name in ('me.md','index.md','AGENTS.md','SCHEMA.md','entities/example.md'):
                (vault/name).write_text('example')
            out = snapshot(home)
            self.assertEqual((out/'entities/example.md').read_text(), 'example')
            self.assertEqual((out/'me.md').stat().st_mode & 0o777, 0o600)
            (vault/'entities/link.md').symlink_to(vault/'me.md')
            with self.assertRaises(ValueError):
                snapshot(home)
