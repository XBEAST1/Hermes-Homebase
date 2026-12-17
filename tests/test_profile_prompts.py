import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import profile_prompts as prompts

REPO = Path(__file__).resolve().parents[1]
TEMPLATES = REPO / "templates/hermes"
ROSTER = {"default", "coder", "ops", "researcher", "reviewer", "business", "writer"}


class ProfilePromptsTest(unittest.TestCase):
    def test_complete_roster_without_extra_role_paragraphs(self):
        self.assertEqual({p.stem for p in (TEMPLATES / "soul").glob("*.md")}, ROSTER)
        for name in sorted(ROSTER):
            text = (TEMPLATES / "soul" / f"{name}.md").read_text()
            self.assertEqual(text.splitlines()[0], f"# {name.title()}")
            self.assertIn("Before deleting anything", text)
            self.assertNotIn("## Homebase role", text)
        self.assertTrue((TEMPLATES / "roles.json").exists())
        roles = json.loads((TEMPLATES / "roles.json").read_text())
        self.assertEqual(set(roles), ROSTER)
        self.assertEqual(len(set(roles.values())), len(ROSTER))
        for role in roles.values():
            self.assertTrue(role.strip() and "\n" not in role)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for home in (self.root, self.root / "profiles/ops", self.root / "profiles/default"):
            home.mkdir(parents=True, exist_ok=True)
            (home / "config.yaml").write_text("{}")
            (home / "SOUL.md").write_bytes(b"local prompt")
            (home / "profile.yaml").write_bytes(b"description: local")

    def test_read_only_selective_apply_backup_and_noop(self):
        descriptions = {"default": "local", "ops": "local"}

        def describe(name, value=None):
            if value is not None:
                descriptions[name] = value
            return descriptions[name]

        with patch.object(prompts, "describe", side_effect=describe):
            selected = ["default", "ops"]
            self.assertFalse(prompts.sync(self.root, selected, apply=False))
            self.assertEqual((self.root / "SOUL.md").read_bytes(), b"local prompt")
            self.assertFalse((self.root / "backups").exists())
            self.assertEqual(descriptions["ops"], "local")
            self.assertTrue(prompts.sync(self.root, ["ops"], apply=True))
            self.assertEqual(descriptions["default"], "local")
            self.assertTrue(prompts.sync(self.root, selected, apply=True))
            self.assertTrue(prompts.sync(self.root, selected, apply=False))
            self.assertTrue(prompts.sync(self.root, selected, apply=True))
            self.assertEqual((self.root / "profiles/default/SOUL.md").read_bytes(), b"local prompt")
            self.assertEqual(len(list((self.root / "backups").iterdir())), 2)
            for name in selected:
                home = self.root if name == "default" else self.root / "profiles" / name
                self.assertEqual((home / "SOUL.md").read_bytes(), (TEMPLATES / "soul" / f"{name}.md").read_bytes())
                self.assertEqual(descriptions[name], json.loads((TEMPLATES / "roles.json").read_text())[name])
                saved, = (self.root / "backups").glob(f"*/{name}")
                self.assertEqual((saved / "SOUL.md").read_bytes(), b"local prompt")
                self.assertEqual((saved / "profile.yaml").read_bytes(), b"description: local")

    def test_reject_missing_and_linked_targets_before_any_write(self):
        with patch.object(prompts, "describe", return_value="local"):
            with self.assertRaises(ValueError):
                prompts.sync(self.root, ["default", "writer"], apply=True)
            (self.root / "profiles/reviewer").symlink_to(self.root / "profiles/ops")
            with self.assertRaises(ValueError):
                prompts.sync(self.root, ["default", "reviewer"], apply=True)
            self.assertEqual((self.root / "SOUL.md").read_bytes(), b"local prompt")
            self.assertFalse((self.root / "backups").exists())

    def test_missing_cli_is_an_error_not_a_drift_report(self):
        home = self.root / ".hermes"
        home.mkdir()
        (home / "config.yaml").write_text("{}")
        (home / "SOUL.md").write_text("local")
        with (
            patch.object(Path, "home", return_value=self.root),
            patch.object(prompts, "hermes", side_effect=FileNotFoundError("hermes")),
            patch("sys.argv", ["profile_prompts.py"]),
            patch("sys.stderr"),
            self.assertRaises(SystemExit) as failure,
        ):
            prompts.main()
        self.assertEqual(failure.exception.code, 2)

    def test_check_does_not_start_hermes_on_missing_or_linked_default(self):
        # Even a CLI read can initialize a missing default identity.
        for linked in (False, True):
            with self.subTest(linked=linked), tempfile.TemporaryDirectory() as parent:
                home = Path(parent) / ".hermes"
                home.mkdir()
                (home / "config.yaml").write_text("{}")
                if linked:
                    (home / "SOUL.md").symlink_to(self.root / "SOUL.md")
                with (
                    patch.object(Path, "home", return_value=Path(parent)),
                    patch.object(prompts, "hermes", return_value="unrelated") as cli,
                    patch("sys.argv", ["profile_prompts.py"]),
                    patch("sys.stderr"),
                    self.assertRaises(SystemExit) as failure,
                ):
                    prompts.main()
                self.assertEqual(failure.exception.code, 2)
                cli.assert_not_called()
