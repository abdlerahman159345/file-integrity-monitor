import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
FIM = os.path.join(ROOT, "fim.py")

sys.path.insert(0, ROOT)
import fim


def run(*cli_args):
    return subprocess.run([sys.executable, FIM] + list(cli_args),
                          capture_output=True, text=True)


class HashTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w") as f:
            f.write(text)

    def test_same_content_same_hash(self):
        self.write("a.txt", "hello")
        first = fim.scan(self.dir)
        second = fim.scan(self.dir)
        self.assertEqual(first, second)

    def test_edit_changes_hash(self):
        self.write("a.txt", "hello")
        before = fim.scan(self.dir)
        self.write("a.txt", "hello!")
        after = fim.scan(self.dir)
        self.assertNotEqual(before["a.txt"], after["a.txt"])

    def test_skips_junk_dirs(self):
        os.mkdir(os.path.join(self.dir, "__pycache__"))
        self.write("__pycache__/x.pyc", "junk")
        self.write("real.txt", "hi")
        self.assertEqual(list(fim.scan(self.dir)), ["real.txt"])

    def test_diff(self):
        old = {"a": "1", "b": "2", "c": "3"}
        new = {"a": "1", "b": "XX", "d": "4"}
        changed, added, removed = fim.diff(old, new)
        self.assertEqual(changed, ["b"])
        self.assertEqual(added, ["d"])
        self.assertEqual(removed, ["c"])


class CliTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w") as f:
            f.write(text)

    def test_check_without_baseline_fails(self):
        r = run("check", self.dir)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no baseline", r.stderr)

    def test_init_then_clean_check(self):
        self.write("a.txt", "one")
        r = run("init", self.dir)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "baseline.json")))
        r = run("check", self.dir)
        self.assertEqual(r.returncode, 0)
        self.assertIn("nothing changed", r.stdout)

    def test_detects_edit(self):
        self.write("a.txt", "one")
        run("init", self.dir)
        self.write("a.txt", "two")
        r = run("check", self.dir)
        self.assertEqual(r.returncode, 1)
        self.assertIn("CHANGED", r.stdout)
        self.assertIn("a.txt", r.stdout)

    def test_detects_new_and_deleted(self):
        self.write("a.txt", "one")
        run("init", self.dir)
        os.remove(os.path.join(self.dir, "a.txt"))
        self.write("b.txt", "new file")
        r = run("check", self.dir)
        self.assertEqual(r.returncode, 1)
        self.assertIn("ADDED", r.stdout)
        self.assertIn("REMOVED", r.stdout)

    def test_update_resets_baseline(self):
        self.write("a.txt", "one")
        run("init", self.dir)
        self.write("a.txt", "two")
        r = run("check", self.dir, "--update")
        self.assertEqual(r.returncode, 0)
        r = run("check", self.dir)
        self.assertIn("nothing changed", r.stdout)

    def test_reset(self):
        self.write("a.txt", "one")
        run("init", self.dir)
        run("reset", self.dir)
        self.assertFalse(os.path.isfile(os.path.join(self.dir, "baseline.json")))


if __name__ == "__main__":
    unittest.main()
