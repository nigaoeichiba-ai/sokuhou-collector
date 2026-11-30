"""sites/yorokobu/privatecontent.py: the content files with product data live outside the repository (owner 2026-11-30).  Made-up files only."""
import io
import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sites.yorokobu import askstats, content, minepage, privatecontent as pc
from sokuhou.sitekit import BuildError

OTHER = '{"checked": "x", "picks": []}\n'


class Case(unittest.TestCase):
    """A made-up repository (work copy) and master in a temporary folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name) / "repo"
        self.content = root / "sites" / "yorokobu" / "content"
        self.master = Path(self.tmp.name) / "master"
        (self.master / "content").mkdir(parents=True)
        self.content.mkdir(parents=True)
        for name, value in (("ROOT", root), ("CONTENT", self.content), ("LOG", root / "sites" / "yorokobu" / "private_content.log"),
                            ("STATE", root / "data" / "state.json"), ("BUNDLE", root / "data" / pc.BUNDLE_NAME)):
            p = mock.patch.object(pc, name, value)
            p.start()
            self.addCleanup(p.stop)
        env = mock.patch.dict(os.environ, {"YOROKOBU_PRIVATE_MASTER": str(self.master)})
        env.start()
        self.addCleanup(env.stop)

    def put(self, base, rel, text):
        f = base / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8", newline="")

    def mput(self, rel, text):
        self.put(self.master / "content", rel, text)


class SyncTest(Case):
    def test_the_work_copy_is_filled_and_follows_the_master(self):
        self.mput("picks.json", "{}\n")
        self.assertEqual(pc.sync(), ["picks.json"])
        self.assertEqual(pc.drafts(), {})
        self.mput("picks.json", '{"a": []}\n')
        pc.sync()
        self.assertEqual((self.content / "picks.json").read_text(encoding="utf-8"), '{"a": []}\n')

    def test_a_draft_is_never_overwritten_and_a_moved_master_is_a_conflict(self):
        self.mput("picks.json", "{}\n")
        pc.sync()
        self.put(self.content, "picks.json", '{"mine": []}\n')
        self.put(self.content, "daily/2030-01-01.json", "{}\n")
        self.assertEqual(pc.drafts(), {"picks.json": "modified", "daily/2030-01-01.json": "new"})
        self.mput("picks.json", '{"theirs": []}\n')
        pc.sync()
        self.assertIn("mine", (self.content / "picks.json").read_text(encoding="utf-8"))
        self.assertEqual(pc.drafts()["picks.json"], "conflict")
        pc.take(["sites/yorokobu/content/picks.json"])
        self.assertIn("theirs", (self.content / "picks.json").read_text(encoding="utf-8"))

    def test_line_endings_alone_are_not_a_change(self):
        self.mput("picks.json", "{\n}\n")
        self.put(self.content, "picks.json", "{\r\n}\r\n")
        self.assertEqual(pc.drafts(), {})


class PublishTest(Case):
    def test_publish_copies_pushes_and_logs_counts_only(self):
        self.mput("amazon_picks.json", OTHER)
        pc.sync()
        self.put(self.content, "daily/2030-01-01.json", '{"date": "2030-01-01"}\n')
        sent = []
        with mock.patch.object(pc, "validate", return_value=[]):
            self.assertEqual(pc.publish(commit=False, push=lambda: sent.append(pc.BUNDLE.read_bytes()) or 0), 0)
        self.assertTrue((self.master / "content" / "daily" / "2030-01-01.json").is_file())
        self.assertIn("content/daily/2030-01-01.json", pc.read_bundle(sent[0]))
        log = pc.LOG.read_text(encoding="utf-8")
        self.assertRegex(log, r"^\S+ bundle=[0-9a-f]{16} daily=1 features=0\n$")
        self.assertEqual(pc.verify(pull=lambda: sent[0]), 0)
        self.mput("daily/2030-01-02.json", "{}\n")
        self.assertEqual(pc.verify(pull=lambda: sent[0]), 1)                 # negative: a server that lags behind is reported

    def test_a_held_draft_is_never_published(self):
        (self.master / "hold.txt").write_text("daily/2030-01-01.json  # waiting for the owner", encoding="utf-8")
        self.put(self.content, "daily/2030-01-01.json", "{}")
        self.put(self.content, "picks.json", "{}")
        sent = []
        with mock.patch.object(pc, "validate", return_value=[]):
            self.assertEqual(pc.publish(["daily/2030-01-01.json", "picks.json"], commit=False, push=lambda: sent.append(pc.BUNDLE.read_bytes()) or 0), 0)
        self.assertEqual(sorted(pc.read_bundle(sent[0])), ["content/picks.json"])
        self.assertFalse((self.master / "content" / "daily" / "2030-01-01.json").exists())

    def test_a_draft_that_fails_the_gate_is_not_published(self):
        self.put(self.content, "daily/2030-01-01.json", '{"date": "2030-01-01"}\n')
        self.assertEqual(pc.publish(commit=False, push=lambda: self.fail("must not push")), 1)
        self.assertFalse((self.master / "content" / "daily" / "2030-01-01.json").exists())

    def test_a_conflict_stops_the_publish(self):
        self.mput("picks.json", "{}\n")
        self.put(self.content, "picks.json", '{"mine": []}\n')
        self.assertEqual(pc.publish(commit=False, push=lambda: self.fail("must not push")), 3)

    def test_a_failed_push_leaves_no_log_line(self):
        self.put(self.content, "picks.json", "{}\n")
        with mock.patch.object(pc, "validate", return_value=[]):
            self.assertEqual(pc.publish(commit=False, push=lambda: 1), 5)
        self.assertFalse(pc.LOG.exists())


class BundleTest(Case):
    def test_a_bundle_restores_every_file(self):
        for rel in ("picks.json", "amazon_rank.json", "daily/2030-01-01.json", "features/a-b.json"):
            self.mput(rel, rel + "\n")
        blob = pc.make_bundle(self.master / "content")
        self.assertEqual(blob, pc.make_bundle(self.master / "content"))
        out = Path(self.tmp.name) / "restored"
        self.assertEqual(pc.unpack(blob, out), 4)
        self.assertEqual({r: p.read_bytes() for r, p in pc.files_in(out).items()}, {r: p.read_bytes() for r, p in pc.files_in(self.master / "content").items()})

    def test_a_foreign_member_is_refused(self):
        import gzip
        for name in ("content/../../x.json", "content/themes.json", "../x"):
            raw = io.BytesIO()
            with tarfile.open(fileobj=raw, mode="w:") as tf:
                info = tarfile.TarInfo(name)
                info.size = 1
                tf.addfile(info, io.BytesIO(b"x"))
            with self.assertRaises(pc.PrivateContentError):
                pc.read_bundle(gzip.compress(raw.getvalue()))


class RequireTest(Case):
    def test_a_build_without_the_private_content_stops(self):
        pc.require()                                                          # nothing was ever published: nothing is expected
        pc.LOG.parent.mkdir(parents=True, exist_ok=True)
        pc.LOG.write_text("2030-01-02T00:00:00+09:00 bundle=ab daily=2 features=0\n2030-01-01T00:00:00+09:00 bundle=cd daily=1 features=0\n", encoding="utf-8")
        self.assertEqual(pc.expected(), {"daily": 2, "features": 0})
        with self.assertRaises(pc.PrivateContentError):
            pc.require()
        with self.assertRaises(BuildError):
            content.require_private()
        for rel in ("picks.json", "amazon_picks.json", "amazon_rank.json", "daily/2030-01-01.json"):
            self.put(self.content, rel, "{}\n")
        with self.assertRaises(pc.PrivateContentError):                       # one day short
            pc.require()
        self.put(self.content, "daily/2030-01-02.json", "{}\n")
        pc.require()


class AskStatsTest(unittest.TestCase):
    def test_product_counters_leave_the_public_file_and_come_back_for_the_page(self):
        data = {"months": {"2030-01": {"ask.n.all": 1, "pop.a.TESTTEST00": 2}}, "total": {"ask.n.all": 1, "pop.a.TESTTEST00": 2}}
        public, pop = askstats.split(data)
        self.assertNotIn("pop.", json.dumps(public))
        self.assertEqual(pop, {"total": {"pop.a.TESTTEST00": 2}})
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.json", Path(d) / "b.json"
            a.write_text(json.dumps(public), encoding="utf-8")
            b.write_text(json.dumps(pop), encoding="utf-8")
            with mock.patch.object(minepage, "STATS_FILE", a), mock.patch.object(minepage, "POP_FILE", b):
                self.assertEqual(minepage.load_stats()["total"], data["total"])


if __name__ == "__main__":
    unittest.main()
