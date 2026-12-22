"""Where session_cost.py (the ledger add-on) looks for a session's log."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "addons" / "qa-ledger"))
import session_cost as sc


class LogFolder(unittest.TestCase):
    def test_project_then_worktrees(self):
        logs = Path(tempfile.mkdtemp()) / "-Users-ana-acme"
        tree = logs.parent / "-Users-ana-acme--claude-worktrees-fix-1"
        other = logs.parent / "-Users-ana-acme-two"
        for d, name in ((logs, "a"), (tree, "b"), (other, "c")):
            d.mkdir()
            (d / f"{name}.jsonl").write_text("")
        self.assertEqual(sc.log_folder(logs, "a"), logs)
        self.assertEqual(sc.log_folder(logs, "b"), tree)
        with self.assertRaises(SystemExit):
            sc.log_folder(logs, "c")


if __name__ == "__main__":
    unittest.main()
