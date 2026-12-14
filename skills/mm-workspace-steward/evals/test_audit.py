"""Run with python3 -B evals/test_audit.py from the skill folder."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fixture import create

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit


class AuditTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "工作 区"
        create(self.root)

    def snapshot(self):
        return audit.scan(self.root, "all", True)

    def test_metadata_only(self):
        with patch.object(audit, "inspect_file", side_effect=AssertionError):
            data = audit.scan(self.root)
        self.assertEqual(data["summary"]["files"], 11)
        self.assertEqual(data["summary"]["max_dir_depth"], 1)
        self.assertFalse(data["same_sha256"])
        self.assertFalse(data["errors"])

    def test_boundaries(self):
        (self.root / ".git").mkdir()
        (self.root / ".git/private").touch()
        (self.root / "循环").symlink_to(self.root)
        (self.root / "空").mkdir()
        os.mkfifo(str(self.root / "pipe"))
        data = audit.scan(self.root, "all", True, ["附件"])
        self.assertEqual(data["skipped"], {".git": "excluded", "附件": "excluded",
                                          "循环": "symlink", "pipe": "special"})
        self.assertEqual(data["empty_dirs"], ["空"])
        self.assertNotIn("附件/内部.csv", [f["path"] for f in data["files"]])
        with self.assertRaises(ValueError):
            audit.scan(self.root / "循环")

    def test_hash_candidates_and_links(self):
        initial = self.snapshot()
        data = audit.scan(self.root, "duplicates", True)
        self.assertEqual(len(data["same_sha256"]), 1)
        self.assertEqual(set(data["same_sha256"][0]), {"备份/空表副本.md", "模板/空表.md"})
        self.assertFalse(data["unresolved"])
        self.assertEqual(next(f for f in data["files"] if f["path"] == "邮件/周五.md")["targets"],
                         ["旧的/1.md"])
        self.assertEqual(initial, self.snapshot())

    def test_changed_missing_added_collision(self):
        before = self.snapshot()
        (self.root / "文件/1.md").write_text("不同", encoding="utf-8")
        (self.root / "杂物/没标题.txt").unlink()
        (self.root / "新.txt").touch()
        after = self.snapshot()
        self.assertEqual(set(audit.compare(before, after, {})["issues"]),
                         {"changed", "missing", "unexpected"})
        result = audit.compare(before, before, {"文件/1.md": "旧的/1.MD"})
        self.assertIn("collisions", result["issues"])

    def test_broken_or_wrong_link(self):
        before = self.snapshot()
        (self.root / "旧的/1.md").rename(self.root / "旧的/B.md")
        moves = {"旧的/1.md": "旧的/B.md"}
        broken = audit.compare(before, self.snapshot(), moves)
        self.assertIn("unresolved", broken["issues"])
        receipt = self.root / "邮件/周五.md"
        receipt.write_text("[附件](../文件/1.md)", encoding="utf-8")
        wrong = audit.compare(before, self.snapshot(), moves)
        self.assertIn("review_links", wrong["issues"])
        receipt.write_text("[附件](../旧的/B.md)", encoding="utf-8")
        repaired = audit.compare(before, self.snapshot(), moves)
        self.assertEqual(set(repaired["issues"]), {"changed"})

    def test_bad_input(self):
        full = self.snapshot()
        for plan in ({"文件/1.md": "../越界"}, {"x": "y"}, {"文件/1.md": "/abs"}):
            with self.assertRaises(ValueError):
                audit.compare(full, full, plan)
        with self.assertRaises(ValueError):
            audit.compare(full, audit.scan(self.root), {})
        with self.assertRaises(ValueError):
            json.loads('{"x":"a","x":"b"}', object_pairs_hook=audit.unique_keys)

    def test_partial_read(self):
        (self.root / "乱码.md").write_bytes(b"\xff")
        data = self.snapshot()
        self.assertIn("乱码.md", data["errors"])
        self.assertFalse(audit.compare(data, data, {})["ok"])

    def test_cli_move_roundtrip(self):
        def call(*args):
            return subprocess.run([sys.executable, "-B", audit.__file__, *args],
                                  capture_output=True, text=True)

        def inventory(name):
            target = self.base / name
            result = call("scan", self.root, "--hash", "all", "--links")
            self.assertEqual(result.returncode, 0, result.stderr)
            target.write_text(result.stdout, encoding="utf-8")
            return target

        before = inventory("before.json")
        src, dest = "文件/1.md", "南岭书社/Q-N.md"
        (self.root / "南岭书社").mkdir()
        (self.root / src).rename(self.root / dest)
        after = inventory("after.json")
        plan = self.base / "moves.json"
        plan.write_text(json.dumps({src: dest}), encoding="utf-8")
        result = call("compare", before, after, plan)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["ok"])
        plan.write_text("{}", encoding="utf-8")
        self.assertEqual(call("compare", before, after, plan).returncode, 1)
        (self.root / dest).rename(self.root / src)
        (self.root / "南岭书社").rmdir()
        self.assertEqual(json.loads(before.read_text()), self.snapshot())


if __name__ == "__main__":
    unittest.main(verbosity=2)
