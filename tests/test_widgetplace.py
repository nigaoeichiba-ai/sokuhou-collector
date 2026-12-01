"""The common places of the Rakuten widgets for the sites whose HTML is made elsewhere (sokuhou/widgetplace.py; kurashi, shiken, moneyinfo; owner 2026-12-02):
the tall and the wide code of the widget screen, as they are, at the end of the first answer, in the middle of a long page and before its end; never hidden; PR above each."""
from __future__ import annotations

import re
import unittest

from sokuhou import widgetplace as wp
from sokuhou.rakutenwidget import CODES, TALL, WIDE
from tests.test_rakutenwidget import code_problems

ARTICLE = ('<html><body><main><article><h1>題</h1><p>答え</p><h2>手順</h2><p>a</p>' + "".join(f"<h2>節{i}</h2><p>b</p>" for i in range(6))
           + "<h2>関連するページ</h2><ul></ul></article></main></body></html>")


class Places(unittest.TestCase):
    def test_a_long_page_gets_wide_tall_wide_in_order(self):
        t = wp.add_widgets(ARTICLE)
        self.assertEqual((t.count(WIDE), t.count(TALL)), (2, 1))
        self.assertLess(t.index(WIDE), t.index(TALL))
        self.assertLess(t.index('class="rk-ad"'), t.index("<h2>手順</h2>"))                      # right after the first answer
        self.assertLess(t.rindex('class="rk-ad"'), t.index("<h2>関連するページ</h2>"))            # the last one is before the related links
        self.assertEqual(code_problems(t), [])                                                  # every trace is an obtained code, whole
        self.assertEqual(len(re.findall(r'<p class="rk-pr"[^>]*>PR</p>', t)), 3)

    def test_nothing_is_hidden_and_a_page_is_done_once(self):
        t = wp.add_widgets(ARTICLE)
        self.assertNotRegex(t, r"display:\s*none|visibility|position:\s*(fixed|sticky)|popup")
        self.assertEqual(wp.add_widgets(t), t)

    def test_a_short_page_gets_the_wide_one_and_a_page_without_main_none(self):
        short = wp.add_widgets("<main><h1>題</h1><p>a</p><h2>a</h2><p>b</p></main>")
        self.assertTrue(short.count(WIDE) + short.count(TALL) >= 1)
        self.assertEqual(wp.add_widgets("<html><body><p>x</p></body></html>"), "<html><body><p>x</p></body></html>")

    def test_legal_pages_and_the_error_page_get_none(self):
        pages = {"about/index.html": ARTICLE, "privacy/index.html": ARTICLE, "contact/index.html": ARTICLE, "404.html": ARTICLE, "exams/a/index.html": ARTICLE}
        self.assertEqual(wp.add_to_pages(pages), 1)
        self.assertEqual([k for k, v in pages.items() if "rk-ad" in v], ["exams/a/index.html"])

    def test_every_code_in_a_page_is_one_of_the_three_obtained_codes(self):
        t = wp.add_widgets(ARTICLE)
        self.assertTrue(code_problems(t.replace("728x200", "468x160")))                         # a resized code is caught
        self.assertEqual(sum(t.count(c) for c in CODES), 3)


if __name__ == "__main__":
    unittest.main()
