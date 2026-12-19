import unittest
from pathlib import Path


class Recall(unittest.TestCase):
    def test_citation_and_abstention(self):
        from tools.brain_recall_bench import score, load
        self.assertEqual(score(['q','current','atlas'], ['current','atlas']), (True, True))
        self.assertEqual(score(['q','current','atlas'], ['old','atlas']), (False, True))
        self.assertEqual(score(['q','unknown',''], ['unknown','atlas']), (True, False))
        with self.assertRaises(ValueError):
            load(Path('README.md').resolve())
