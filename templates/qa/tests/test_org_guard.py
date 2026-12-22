"""Tests for org_guard.py that need no org. From the qa folder: python3 -m unittest discover -s tests"""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import org_guard as g

ORG = "00D000000000001AAA"


class Check(unittest.TestCase):
    def setUp(self):
        self.file = Path(tempfile.mkdtemp()) / "allowed-orgs.json"

    def stops(self, words, *args, **kw):
        with self.assertRaises(g.NotAllowed) as e:
            g.check(*args, allowed_file=self.file, **kw)
        self.assertIn(words, str(e.exception))

    def test_sandbox_only(self):
        g.check("p", ORG, True, allowed_file=self.file)
        self.stops("isn't a sandbox", "p", ORG, False)
        self.stops("isn't a sandbox", "p", ORG, None)

    def test_production_has_to_be_asked_for(self):
        g.check("prod", ORG, False, production=True, allowed_file=self.file)
        self.stops("leave out --production", "p", ORG, True, production=True)

    def test_list(self):
        self.file.write_text(json.dumps({"p": ORG[:15]}))
        g.check("p", ORG, True, allowed_file=self.file)
        self.stops("isn't in allowed-orgs.json", "q", ORG, True)
        self.stops("points at org", "p", "00D000000000002AAA", True)
        self.stops("isn't a sandbox", "p", ORG, False)
        self.file.write_text("{")
        self.stops("can't be read", "p", ORG, True)

    def test_developer_edition_only_when_listed(self):
        dev = dict(org_type="Developer Edition")
        self.stops("list it with its org ID", "d", ORG, False, **dev)
        self.file.write_text(json.dumps({"other": ORG}))
        self.stops("isn't in allowed-orgs.json", "d", ORG, False, **dev)
        self.file.write_text(json.dumps({"d": "00D000000000002AAA"}))
        self.stops("points at org", "d", ORG, False, **dev)
        self.file.write_text(json.dumps({"d": ORG}))
        g.check("d", ORG, False, allowed_file=self.file, **dev)
        self.stops("isn't a sandbox", "d", ORG, False, org_type="Enterprise Edition")
        self.stops("isn't a sandbox", "d", ORG, None, org_type="Developer Edition")

    def test_unreadable_org_stops(self):
        with mock.patch.object(g.subprocess, "run", return_value=mock.Mock(stdout='{"status": 1, "message": "no auth"}')):
            with self.assertRaises(g.NotAllowed):
                g.require_sandbox("p")


if __name__ == "__main__":
    unittest.main()
