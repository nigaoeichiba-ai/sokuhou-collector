"""/nenmatsu-nenshi/ answers "when do the offices open again" from 2026-12-29 to 2027-01-04, and is the closing-days page before and after (sites/kurashi/newyear.py).

The page is built at the days that matter: the last day before the switch, the first day of it, and the days of the 2027 version after it.
"""
from __future__ import annotations

import os
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from sokuhou import newsite
from sites.kurashi import newyear

SITE = Path(__file__).resolve().parents[1] / "sites" / "kurashi"


def build(day: str) -> tuple[str, str]:
    with mock.patch.dict(os.environ, {"KURASHI_TODAY": day}):
        pages, _ = newsite.build_pages(SITE, release=True, strict_seo=True)
    return pages["nenmatsu-nenshi/index.html"], pages["sitemap.xml"]


def title(html: str) -> str:
    return re.search(r"<title>([^<]*)", html).group(1)


class Window(unittest.TestCase):
    def test_the_edges(self):
        self.assertFalse(newyear.active(date(2026, 12, 28)))
        self.assertTrue(newyear.active(date(2026, 12, 29)))
        self.assertTrue(newyear.active(date(2027, 1, 4)))
        self.assertFalse(newyear.active(date(2027, 1, 5)))

    def test_outside_the_window_nothing_is_touched(self):
        pages = [{"path": "/nenmatsu-nenshi/", "title": "x", "sections": []}]
        self.assertEqual(newyear.apply(pages, date(2026, 12, 28)), [{"path": "/nenmatsu-nenshi/", "title": "x", "sections": []}])


class Built(unittest.TestCase):
    def test_12_28_is_still_the_closing_days_page(self):
        html, _ = build("2026-12-28")
        self.assertIn("年末年始休み", title(html))
        self.assertNotIn("年明けいつから", title(html))
        self.assertIn("12月28日までに済ませること", html)
        self.assertIn("px.a8.net", html)
        self.assertNotIn(newyear.SECTION["h2"], html)

    def test_12_29_answers_when_they_open(self):
        html, sitemap = build("2026-12-29")
        self.assertTrue(title(html).startswith(newyear.TITLE))
        # people kept searching "市役所 年末年始" after the switch (Search Console 12/22-28), so the title keeps those words
        self.assertIn("年末年始休み", title(html))
        self.assertIn(newyear.SECTION["h2"], html)
        self.assertIn(newyear.ANSWER, html)
        for gone in newyear.ENDED:
            self.assertNotIn(gone, html)
        self.assertNotIn("px.a8.net", html)
        self.assertIn("還付申告と確定申告の準備を始めるなら", html)
        self.assertIn("hb.afl.rakuten.co.jp", html)
        self.assertRegex(sitemap, r"nenmatsu-nenshi/</loc>\s*<lastmod>2026-12-29")

    def test_1_5_is_the_page_for_the_end_of_2027(self):
        for day in ("2027-01-05", "2027-11-30"):
            html, sitemap = build(day)
            self.assertTrue(title(html).startswith(newyear.NEXT_TITLE), day)
            self.assertNotIn(newyear.SECTION["h2"], html)
            for gone in ("2026年末", "年内は12月28日(月)まで、年明けは1月4日(月)", "12月28日までに済ませること", "マイナポータル(電子申請)", "px.a8.net", "2026年12月29日"):
                self.assertNotIn(gone, html.split("<main", 1)[1].split('class="article-sidebar"')[0], (day, gone))
            for there in ("年末の窓口とサービスの一覧(2027年末)", "年明けは1月4日(火)からです", "12月29日(水)", "1月3日(月)", "hb.afl.rakuten.co.jp"):
                self.assertIn(there, html, (day, there))
            self.assertNotIn("2026年は、年内の窓口", html)          # the FAQ and its structured data
            self.assertIn("2027年は、年内の窓口が12月28日(火)まで", html)
            self.assertRegex(sitemap, r"nenmatsu-nenshi/</loc>\s*<lastmod>2027-01-05")

    def test_the_top_page_links_to_it_after_its_dated_rows_are_gone(self):
        # found by postcheck 2026-12-31: the only link of the top page was the 12/29 row of the nearest-deadlines table
        for day in ("2026-12-31", "2027-01-05"):
            with mock.patch.dict(os.environ, {"KURASHI_TODAY": day}):
                pages, _ = newsite.build_pages(SITE, release=True, strict_seo=True)
            self.assertIn('href="/nenmatsu-nenshi/"', pages["index.html"], day)

    def test_the_computed_days(self):
        self.assertEqual(newyear.md(newyear.NEXT_OPEN), "1月4日(火)")
        self.assertEqual(sum(not newyear._closed(x, 29) for x in newyear._days(date(2027, 12, 1), newyear.NEXT_LAST)), 20)


if __name__ == "__main__":
    unittest.main()
