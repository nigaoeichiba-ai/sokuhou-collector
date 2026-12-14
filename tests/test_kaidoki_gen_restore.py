"""gen.write() rewrites the tracked content/*.json and site.json for today's date; a test or a local build puts them back when the process ends (2026-11-15: a full test run left 15+ tracked
files changed in the working folder and stopped publish.ps1).  Pinned here on a temporary copy: the write changes the files, restore() brings them back byte for byte."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sites.kaidoki import gen


class GenRestoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "content").mkdir()
        (self.root / "content" / "old.json").write_text('{"old": 1}\n', encoding="utf-8")
        (self.root / "content" / "home.json").write_text('{"path": "/", "updated": "2026-11-03"}\n', encoding="utf-8")
        (self.root / "site.json").write_text(json.dumps({"updated": "2026-11-03", "name": "x"}) + "\n", encoding="utf-8")
        self.before = {f.name: f.read_bytes() for f in [*(self.root / "content").glob("*.json"), self.root / "site.json"]}
        self.patches = [mock.patch.object(gen, "SITE", self.root), mock.patch.object(gen, "_ORIGINAL", {}), mock.patch.object(gen, "_WRITTEN", {}), mock.patch.object(gen, "BACKUPS", self.root / "backups"),
                        mock.patch.object(gen, "all_pages", return_value=[{"path": "/", "updated": "2026-11-15"}]),
                        mock.patch.object(gen.atexit, "register")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def _now(self):
        return {f.name: f.read_bytes() for f in [*(self.root / "content").glob("*.json"), self.root / "site.json"]}

    def test_write_changes_the_files_and_restore_puts_them_back(self):
        with mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "", "KAIDOKI_KEEP_GEN": ""}):
            gen.write()
        self.assertNotEqual(self._now(), self.before)                  # the write did change them (a test run would have left this behind)
        self.assertGreater(gen.restore(), 0)
        self.assertEqual(self._now(), self.before)                     # back, byte for byte: the file removed by the write (old.json) too

    def test_a_page_file_that_did_not_exist_is_removed_again(self):
        pages = [{"path": "/", "updated": "2026-11-15"}, {"path": "/new/page/", "updated": "2026-11-15"}]
        with mock.patch.object(gen, "all_pages", return_value=pages), mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "", "KAIDOKI_KEEP_GEN": ""}):
            gen.write()
            self.assertIn("new-page.json", self._now())                # the write made it
            gen.write()                                                # a second write must not turn it into a file to keep
        gen.restore()
        self.assertEqual(self._now(), self.before)

    def test_negative_without_restore_the_change_stays(self):
        with mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "", "KAIDOKI_KEEP_GEN": ""}):
            gen.write()
        self.assertNotIn("old.json", self._now())                      # this is the state restore() has to undo: it is detected by comparing with the first copy

    def test_in_ci_or_with_the_keep_switch_nothing_is_remembered(self):
        with mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "true"}):
            gen.write()
        self.assertEqual(gen._ORIGINAL, {})
        self.assertEqual(gen.restore(), 0)

    def _killed_run(self):
        """A real process writes and dies without atexit, as on a time-out or a crash."""
        code = ("import os, sys; from pathlib import Path; from sites.kaidoki import gen; "
                "gen.SITE = Path(sys.argv[1]); gen.BACKUPS = gen.SITE / 'backups'; gen.all_pages = lambda: [{'path': '/', 'updated': '2026-11-15'}, {'path': '/new/', 'updated': '2026-11-15'}]; "
                "gen.write(); os._exit(1)")
        env = {**os.environ, "GITHUB_ACTIONS": "", "KAIDOKI_KEEP_GEN": ""}
        done = subprocess.run([sys.executable, "-c", code, str(self.root)], cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 1, done.stderr)

    def test_a_killed_run_is_put_back_by_the_next_one(self):
        self._killed_run()
        self.assertNotEqual(self._now(), self.before)                  # negative: atexit did not run, the change is there
        self.assertGreater(gen.heal(), 0)
        self.assertEqual(self._now(), self.before)
        self.assertEqual(gen.heal(), 0)                                # the backup is used once

    def test_a_file_edited_after_the_killed_run_is_left_alone(self):
        self._killed_run()
        edited = self.root / "content" / "home.json"
        edited.write_text('{"edited": true}\n', encoding="utf-8")
        gen.heal()
        self.assertEqual(edited.read_text(encoding="utf-8"), '{"edited": true}\n')
        self.assertEqual((self.root / "site.json").read_bytes(), self.before["site.json"])

    def test_the_backup_of_a_running_process_is_not_touched(self):
        with mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "", "KAIDOKI_KEEP_GEN": ""}):
            gen.write()
        changed = self._now()
        with mock.patch.object(gen.os, "getpid", return_value=0), mock.patch.object(gen, "_alive", return_value=True):
            self.assertEqual(gen.heal(), 0)
        self.assertEqual(self._now(), changed)
        gen.restore()
        self.assertEqual(list((self.root / "backups").rglob("*.json")), [])


if __name__ == "__main__":
    unittest.main()
