"""/nenmatsu-nenshi/ answers "when do the offices open again" from 2026-12-29 to 2027-01-04, and is the closing-days page before and after (sites/kurashi/newyear.py).

The page is built at the three days that matter: the last day before the switch, the first day of it, and the first day after it.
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
        self.assertIn(newyear.SECTION["h2"], html)
        self.assertIn(newyear.ANSWER, html)
        for gone in newyear.ENDED:
            self.assertNotIn(gone, html)
        self.assertNotIn("px.a8.net", html)
        self.assertIn("還付申告と確定申告の準備を始めるなら", html)
        self.assertIn("hb.afl.rakuten.co.jp", html)
        self.assertRegex(sitemap, r"nenmatsu-nenshi/</loc>\s*<lastmod>2026-12-29")

    def test_1_5_is_back(self):
        html, _ = build("2027-01-05")
        self.assertNotIn("年明けいつから", title(html))
        self.assertNotIn(newyear.SECTION["h2"], html)


if __name__ == "__main__":
    unittest.main()
