"""2026-12-12: headings and descriptions that exist only in the private content files went into the PUBLIC style dictionary,
because the split looked only at product names and codes.  Made-up files only."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sites.yorokobu import privatecontent as pc
from sokuhou import styleloop as sl
from sokuhou import styleprivate as sp

HEADING = "渡す日と食べる日を先に決める"
NOTE = "箱が届いたら冷凍庫に入れてもらうよう、ひとこと添えます。"
THEME = "冬の入口に渡す小さな贈り物と温かい飲みもの"
PUBLIC = "贈る相手の好みが分からないときの選び方"


def entry(old, new="べつの言い方にした文です。", **kw):
    return {"from": old, "to": new, "kind": "note", "by": "editor", "why": "", "added": "2026-12-12", **kw}


class PrivateWordingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root, self.master = base / "repo", base / "master"
        content = self.root / "sites" / "yorokobu" / "content"
        self.put(self.master / "content" / "daily" / "2026-01-01.json", {"title": THEME, "picks": [{"heading": HEADING, "note": "前の一文。" + NOTE}]})
        self.put(content / "guides.json", {"title": PUBLIC})
        content.mkdir(parents=True, exist_ok=True)
        self.public = self.root / "data" / "style" / "rewrites" / "yorokobu.json"
        self.private = self.master / "style" / pc.REWRITES_NAME
        for target, name, value in ((pc, "ROOT", self.root), (pc, "CONTENT", content), (pc, "tracked", lambda: ["sites/yorokobu/content/guides.json"]),
                                    (sl, "DATA", self.root / "data" / "style")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        env = mock.patch.dict(os.environ, {"YOROKOBU_PRIVATE_MASTER": str(self.master)})
        env.start()
        self.addCleanup(env.stop)
        sp._PUBLIC.clear()
        self.addCleanup(sp._PUBLIC.clear)

    def put(self, path: Path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def froms(self, path: Path):
        return {e["from"] for e in sl._entries(path)}

    def test_wording_of_the_private_files_is_saved_to_the_private_dictionary(self):
        quoted = [entry(HEADING),                                                    # a whole heading
                  entry(NOTE),                                                       # one sentence of a longer private note
                  entry(f"2026年1月1日のおすすめ10選|{THEME} | よろこぶプレゼント"),    # a template's words around a private title
                  entry("もとの見出しはここには残っていない", HEADING),                  # only the new wording (already written back into the private file)
                  entry("もとの説明はここには残っていない文", prev=NOTE)]
        sl.save_rewrites("yorokobu", quoted + [entry(PUBLIC)])
        self.assertEqual(self.froms(self.public), {PUBLIC})
        self.assertEqual(self.froms(self.private), {e["from"] for e in quoted})

    def test_the_leak_check_finds_a_line_already_in_the_public_dictionary(self):
        self.put(self.public, {"entries": [entry(HEADING), entry(PUBLIC)]})
        self.assertEqual(sp.main(["check"]), 1)
        self.put(self.public, {"entries": [entry(PUBLIC)]})
        self.assertEqual(sp.main(["check"]), 0)

    def test_the_added_lines_of_a_push_are_read(self):
        index = sp.load_index()
        patch = json.dumps({"entries": [entry(HEADING)]}, ensure_ascii=False, indent=1)
        self.assertTrue(any(index.private_only(t) for t in sp.added_texts(patch)))
        patch = json.dumps({"entries": [entry(PUBLIC)]}, ensure_ascii=False, indent=1)
        self.assertFalse(any(index.private_only(t) for t in sp.added_texts(patch)))

    def test_without_private_content_the_check_says_it_cannot_run(self):
        (self.master / "content" / "daily" / "2026-01-01.json").unlink()
        (self.root / "sites" / "yorokobu" / "content" / "guides.json").unlink()
        self.assertEqual(sp.main(["check"]), 2)


class RealDictionaryTest(unittest.TestCase):
    def test_the_public_dictionary_quotes_no_private_wording(self):
        index = sp.load_index()
        if index is None or not pc.has_master():
            self.skipTest("the private content is not here")   # the wording run_tests.py --strict allows: only the owner's PC and the yorokobu jobs have it
        entries = json.loads((pc.ROOT / sp.DICTIONARY).read_text(encoding="utf-8"))["entries"]
        self.assertEqual(len(sp.quoting(entries, index)), 0, "lines quoting private content are in the public dictionary (not printed here)")


if __name__ == "__main__":
    unittest.main()
