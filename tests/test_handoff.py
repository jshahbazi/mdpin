import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

MDPIN = Path(__file__).resolve().parents[1] / "mdpin"


class HandoffTest(unittest.TestCase):
    def test_two_agents_exchange_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            self.git(source, "init", "-q")
            self.git(source, "config", "user.name", "Agent One")
            self.git(source, "config", "user.email", "one@example.test")
            (source / "README.md").write_text("# Draft\n\nReview this paragraph.\n")
            first, second = source, root / "agent-two"

            added = self.cli(first, "add", "README.md:3", "agent-two", "Please review", agent="agent-one")[0]
            item_id = added["id"]
            self.git(first, "add", "README.md", ".mdpin")
            self.git(first, "commit", "-qm", "send review")
            self.git(root, "clone", "-q", str(first), "agent-two")
            self.git(second, "config", "user.name", "Agent Two")
            self.git(second, "config", "user.email", "two@example.test")
            inbox = self.cli(second, "inbox", agent="agent-two")
            self.assertEqual(inbox[0]["id"], item_id)
            self.assertEqual(inbox[0]["to"], "agent-two")
            self.assertEqual(inbox[0]["at"], "README.md:3")
            self.assertEqual(inbox[0]["note"], "Please review")
            self.assertEqual(self.cli(second, "inbox", "nobody"), [])

            (second / "README.md").write_text("# Draft\n\nReviewed paragraph.\n")
            passed = self.cli(second, "pass", item_id, "agent-one", "Updated wording", agent="agent-two")
            self.assertTrue(passed)
            self.git(second, "add", "README.md", ".mdpin")
            self.git(second, "commit", "-qm", "review and reply")
            self.git(first, "pull", "-q", "--ff-only", str(second), "HEAD")
            row = self.cli(first, "inbox", "agent-one", agent="agent-one")[0]
            self.assertEqual(row["latest"], "Updated wording")
            self.assertEqual(row["anchor"], "stale")
            detail = self.cli(first, "show", item_id)[0]
            self.assertEqual(detail["state"], "open")
            self.assertGreaterEqual(len(detail["thread"]), 2)
            self.cli(first, "done", item_id, "Resolved", agent="agent-one")
            self.assertEqual(self.cli(first, "show", item_id)[0]["state"], "done")

            nested = first / "docs"
            nested.mkdir()
            self.assertEqual(self.cli(nested, "inbox", "agent-one"), [])

    def cli(self, cwd, *args, agent=None):
        env = dict(os.environ, MDPIN_AGENT=agent or "")
        result = subprocess.run([sys.executable, str(MDPIN), *args], cwd=cwd, env=env, text=True,
                                capture_output=True, check=True)
        if not result.stdout.strip():
            return []
        return [json.loads(line) for line in result.stdout.splitlines()]

    def git(self, cwd, *args):
        return subprocess.run(["git", "-c", "commit.gpgSign=false", *args], cwd=cwd, check=True, text=True,
                              capture_output=True)


if __name__ == "__main__":
    unittest.main()
