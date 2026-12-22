"""Tests for evidence_index.py. From the qa folder: python3 -m unittest discover -s tests"""
import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import evidence_index as ei


class Names(unittest.TestCase):
    def test_letters_and_words_after_the_step(self):
        d = Path(tempfile.mkdtemp()) / "PROJ-21 Demo" / "2026-01-05 partial R1"
        (d / "screenshots").mkdir(parents=True)
        for f in ("S1", "S1a", "S1-billing-agent", "S10", "S10-other", "S1.old"):
            (d / "screenshots" / f"PROJ-21-{f}.png").write_text("")
        (d / "results.json").write_text(json.dumps({"results": [{"id": "S1", "title": "t", "passed": True, "evidence": ["screenshot"]}]}))
        rows, problems = ei.index(d)
        self.assertEqual(problems, [])
        self.assertEqual(rows[0]["screenshots"], "PROJ-21-S1-billing-agent.png; PROJ-21-S1.png; PROJ-21-S1a.png")


if __name__ == "__main__":
    unittest.main()
