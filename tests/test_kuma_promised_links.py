"""kuma: no sentence may promise a link to an official page (the links were removed on the owner's order of 2026-11-15), and a real change is never shown
as 0% (weekly review 2026-11-30)."""
import re
import tempfile
import unittest
from pathlib import Path

from sites.kuma.fmt import ratio_text

PROMISE = re.compile(r"公式の出没情報(へ|への案内)|公式のページは<a [^>]*>リンク集|(記録は、公式のページへ)|<a href=\"/official/\">公式のページ</a>")


class Ratio(unittest.TestCase):
    def test_a_small_change_is_not_zero(self):
        self.assertEqual(ratio_text(21599, 21551), "0.2%増")
        self.assertEqual(ratio_text(21551, 21599), "0.2%減")
        self.assertEqual(ratio_text(100001, 100000), "0.1%未満の増")

    def test_the_other_forms_are_unchanged(self):
        self.assertEqual(ratio_text(5, 5), "同じ")
        self.assertEqual(ratio_text(62, 100), "38%減")
        self.assertEqual(ratio_text(250, 100), "約2.5倍")
        self.assertEqual(ratio_text(3, 0), "比べられません")


class PromisedLinks(unittest.TestCase):
    def test_negative_the_old_sentences_are_detected(self):
        for old in ("各道府県のページから、公式の出没情報へ案内します。", "各都道府県の公式のページは<a href=\"/official/\">リンク集</a>から開けます。",
                    "(詳しい記録は、公式のページへ)", "いま近くで出ているかは、<a href=\"/official/\">公式のページ</a>で、確認してください。"):
            self.assertTrue(PROMISE.search(old), old)

    def test_no_page_of_the_built_site_promises_an_official_link(self):
        from sites.kuma import build
        from tests.test_kuma_build import CFG, HAVE_PYPDF, LINKS, raw_data
        if not HAVE_PYPDF:
            self.skipTest("pypdf is not installed")
        with tempfile.TemporaryDirectory() as d:
            build.render_site(raw_data(), CFG, Path(d), release=True, links=LINKS)
            pages = list(Path(d).rglob("*.html"))
            for f in pages:
                m = PROMISE.search(f.read_text(encoding="utf-8"))
                self.assertIsNone(m, f"{f.relative_to(d).as_posix()}: {m.group(0) if m else ''}")
            self.assertGreater(len(pages), 20)

    def test_the_source_holds_none_of_them(self):
        # the built fixture has no live data, so the live pages are read from the source
        for f in (Path(__file__).resolve().parent.parent / "sites" / "kuma").glob("*.py"):
            src = f.read_text(encoding="utf-8")
            for old in ("公式の出没情報へ", "公式の出没情報への案内", "記録は、公式のページへ", ">公式のページ</a>"):
                self.assertNotIn(old, src, f"{f.name}: {old}")


if __name__ == "__main__":
    unittest.main()