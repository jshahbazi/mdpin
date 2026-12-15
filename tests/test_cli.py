"""Exercise the installed interface, including independent writer processes."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "mdpin"


class PinTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.doc = self.root / "plan.md"
        self.doc.write_text("# Title\n\nStart here.\nMore detail.\n", encoding="utf-8")

    def cli(self, *args, fail=False, stdin="", cwd=None, author=""):
        p = subprocess.run([sys.executable, str(CLI), *args], cwd=cwd or self.root,
                           env=dict(os.environ, MDPIN_AGENT=author), input=stdin,
                           capture_output=True, encoding="utf-8", timeout=10)
        if fail:
            self.assertEqual(p.returncode, 1, p)
            self.assertEqual(p.stdout, "")
            return json.loads(p.stderr)["error"]
        self.assertEqual(p.returncode, 0, p)
        self.assertEqual(p.stderr, "")
        return [json.loads(row) for row in p.stdout.split("\n") if row]

    def add(self, where="plan.md:3", note="Fix this", *extra):
        return self.cli("add", where, "writer", note, *extra, author="reader")[0]["id"]

    def show(self, pin):
        return self.cli("show", pin)[0]

    def test_empty_inbox_does_not_create_files(self):
        self.assertEqual(self.cli("inbox"), [])
        self.assertFalse((self.root / ".mdpin").exists())

    def test_moved_stale_missing_and_reattached(self):
        raw = "# Título\r\n\r\nStart here.\r\nMore detail.".encode()
        self.doc.write_bytes(raw)
        pin = self.add("plan.md:3-4")
        self.assertEqual(self.doc.read_bytes(), raw)
        self.assertEqual(self.show(pin)["quote"], "Start here.\nMore detail.")
        self.doc.write_bytes(b"Header\r\n" + raw)
        item = self.show(pin)
        self.assertEqual((item["anchor"], item["at"]), ("moved", "plan.md:4-5"))
        self.doc.write_text("# New\n\nNew detail.\n")
        item = self.show(pin)
        self.assertEqual(item["anchor"], "stale")
        self.assertNotIn("at", item)
        self.doc.rename(self.root / "new file.MD")
        self.assertEqual(self.show(pin)["anchor"], "missing")
        self.cli("move", pin, "new file.MD:3")
        item = self.show(pin)
        self.assertEqual(item["at"], "new file.MD:3")
        self.assertEqual(item["thread"][0]["quote"], "Start here.\nMore detail.")
        self.assertEqual(item["quote"], "New detail.")

    def test_repeated_passages_never_silently_retarget(self):
        self.doc.write_text("same\nother\nsame\n")
        pin = self.add("plan.md:3")
        self.assertEqual(self.show(pin)["at"], "plan.md:3")
        self.doc.write_text("same\nother\nchanged\n")
        self.assertEqual(self.show(pin)["anchor"], "ambiguous")
        self.cli("move", pin, "plan.md:1")
        self.doc.write_text("same\nother\nsame\n")
        self.assertEqual(self.show(pin)["anchor"], "ambiguous")
        self.cli("add", "plan.md", "a", "note", "--quote", "same", fail=True)

    def test_quote_with_unicode_and_moving_column(self):
        self.doc.write_text("Café déjà vu.\n", encoding="utf-8")
        pin = self.add("plan.md", "Translate", "--quote", "déjà")
        self.assertEqual(self.show(pin)["column"], 6)
        self.doc.write_text("Le café déjà vu.\n", encoding="utf-8")
        row = self.show(pin)
        self.assertEqual((row["column"], row["anchor"]), (9, "moved"))
        self.cli("move", pin, "plan.md", "--quote", "café")
        self.assertEqual(self.show(pin)["column"], 4)
        self.cli("add", "plan.md", "a", "b", "--quote", "absent", fail=True)

    def test_last_blank_line_and_whole_line_boundaries(self):
        self.doc.write_text("start\n\nend\n")
        pin = self.add("plan.md:1-2")
        self.assertEqual(self.show(pin)["at"], "plan.md:1-2")
        self.doc.write_text("restart\n\nend\n")
        self.assertEqual(self.show(pin)["anchor"], "stale")

    def test_thread_routing_and_bounded_inbox(self):
        note = "Please review. " * 100
        self.doc.write_text("A" * 5000)
        pin = self.add("plan.md:1", note)
        self.assertEqual(self.cli("inbox", author="reader"), [])
        row = self.cli("inbox", "writer")[0]
        self.assertLessEqual(len(row["quote"]), 120)
        self.assertLessEqual(len(row["note"]), 200)
        self.assertEqual(row["by"], "reader")
        reply = 'Line one\n"quoted" `$HOME` \\ and $()'
        self.cli("reply", pin, "-", stdin=reply + "\n", author="writer")
        self.assertEqual(self.cli("inbox", "writer")[0]["latest"], reply)
        self.cli("pass", pin, "reader", "Updated", author="writer")
        self.assertEqual(self.cli("inbox", "writer"), [])
        self.assertEqual(self.cli("inbox", "reader")[0]["latest"], "Updated")
        self.cli("done", pin)
        self.assertEqual(self.cli("inbox"), [])
        self.assertEqual(self.cli("inbox", "--all")[0]["state"], "done")
        thread = self.show(pin)["thread"]
        self.assertEqual([e["op"] for e in thread], ["add", "reply", "pass", "done"])
        self.assertEqual(thread[0]["note"], note)
        self.assertEqual(thread[1]["note"], reply)
        self.cli("pass", pin, "writer", fail=True)

    def test_bad_input_and_corrupt_thread(self):
        for spec in ["plan.md:0", "plan.md:5", "plan.md:2", "plan.md:3-1",
                     "plan.md", "missing.md:1", "plan.txt:1"]:
            self.cli("add", spec, "writer", "x", fail=True)
        self.cli("add", "plan.md:1", "writer", " ", fail=True)
        self.cli("show", "../plan", fail=True)
        pin = self.add()
        path = self.root / ".mdpin" / (pin + ".jsonl")
        path.write_text("<<<<<<< conflict\n")
        self.cli("reply", pin, "x", fail=True)
        self.assertEqual(path.read_text(), "<<<<<<< conflict\n")

    def test_workspace_boundaries(self):
        root = self.root / "project"
        root.mkdir()
        (root / ".git").mkdir()
        (root / "alias.md").symlink_to(self.doc)
        for spec in ["../plan.md:1", "alias.md:1"]:
            self.cli("add", spec, "editor", "x", cwd=root, fail=True)
        nested = root / "nested"
        nested.mkdir()
        (nested / ".mdpin").symlink_to(self.root)
        self.cli("inbox", cwd=nested, fail=True)

    def test_concurrent_replies_survive(self):
        pin = self.add()
        notes = [f"review-{i}" for i in range(12)]
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(lambda note: self.cli("reply", pin, note), notes))
        self.assertCountEqual([e["note"] for e in self.show(pin)["thread"][1:]], notes)


if __name__ == "__main__":
    unittest.main()
