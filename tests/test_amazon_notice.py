"""The Amazon Associates sentence is shown on every page that carries an Amazon link (not only on the privacy page; 2026-12-01)."""
from __future__ import annotations

import unittest

from sokuhou import sitekit

CFG = {"site_name": "テスト", "amazon_tracking_id": "example-22"}
LINK = '<p><a href="https://www.amazon.co.jp/s?k=x&amp;tag=example-22">Amazonで探す</a></p>'
SENTENCE = "Amazonのアソシエイトとして、テストは適格販売により収入を得ています。"


def page(body: str) -> str:
    return f"<html><body><main><h1>見出し</h1>{body}</main><footer></footer></body></html>"


class Notice(unittest.TestCase):
    def test_a_page_with_an_amazon_link_says_it_once_at_the_foot(self):
        out = sitekit.add_amazon_notice({"a/index.html": page(LINK)}, CFG)["a/index.html"]
        self.assertEqual(out.count(SENTENCE), 1)
        self.assertLess(out.index("amazon.co.jp"), out.index(SENTENCE))
        self.assertLess(out.index(SENTENCE), out.index("<footer"))

    def test_a_site_that_puts_it_itself_gets_none_added(self):
        out = sitekit.add_amazon_notice({"a/index.html": page(LINK)}, dict(CFG, amazon_notice="site"))["a/index.html"]
        self.assertNotIn(SENTENCE, out)

    def test_a_page_without_one_is_left_alone_and_a_second_run_adds_nothing(self):
        pages = {"a/index.html": page("<p>Amazonの話</p>"), "b/index.html": page(LINK)}
        once = dict(sitekit.add_amazon_notice(pages, CFG))
        self.assertNotIn(SENTENCE, once["a/index.html"])
        self.assertEqual(sitekit.add_amazon_notice(dict(once), CFG), once)

    def test_nowhere_to_put_it_stops_the_build(self):
        with self.assertRaises(sitekit.BuildError):
            sitekit.add_amazon_notice({"a.html": LINK}, CFG)


class Shiken(unittest.TestCase):
    def test_the_affiliate_section_carries_the_sentence(self):
        from pathlib import Path
        js = (Path(__file__).resolve().parents[1] / "sites/shiken/renewal/template/dist/affiliate.js").read_text(encoding="utf-8")
        self.assertIn("Amazonのアソシエイトとして、資格・試験への道は適格販売により収入を得ています。", js)


if __name__ == "__main__":
    unittest.main()
