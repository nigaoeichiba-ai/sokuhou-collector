"""minna の sitemap.xml の日付(sites/minna/lastmod.py)。"""
from __future__ import annotations

import re
import unittest

from sites.minna import lastmod
from tests.test_minna_sitecache import SHARED_DAY, shared_site

BASE = "https://minna-no-illust.com"


class RulesTest(unittest.TestCase):
    own = lastmod.own_dates([{"id": "a", "added": "2026-10-05"}, {"id": "b", "added": "2026-11-09"}],
                            [{"url": "/series/s/", "added": "2026-11-09"}],
                            [{"slug": "g", "date": "2026-10-07", "modified": "2026-12-01"}])

    def test_a_page_with_its_own_date_ignores_the_links_it_carries(self):
        self.assertEqual(lastmod.page_date("/illust/a/", '<main><a href="/illust/b/">b</a></main>', self.own), "2026-10-05")

    def test_a_list_takes_the_newest_thing_its_body_links(self):
        body = '<header><a href="/guide/g/">g</a></header><main><a href="/illust/a/">a</a><a href="/series/s/">s</a></main>'
        self.assertEqual(lastmod.page_date("/genre/x/", body, self.own), "2026-11-09")

    def test_an_unknown_page_gets_no_date_instead_of_today(self):
        sitemap = f"<urlset><url><loc>{BASE}/about/</loc><lastmod>2026-12-13</lastmod></url></urlset>"
        out = lastmod.apply(sitemap, {"about/index.html": "<main><p>text</p></main>"}, BASE, self.own)
        self.assertEqual(out, f"<urlset><url><loc>{BASE}/about/</loc></url></urlset>")


class BuiltSitemapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out, _files = shared_site()
        cls.sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")

    def test_the_built_sitemap_carries_several_dates_and_not_the_build_day(self):
        self.assertIsNone(lastmod.same_day_problem(self.sitemap))
        days = set(re.findall(r"<lastmod>([^<]+)</lastmod>", self.sitemap))
        self.assertGreater(len(days), 5)
        self.assertRegex(self.sitemap, r"/illust/[^<]+</loc><lastmod>2026-")

    def test_the_old_form_is_detected(self):
        old = "".join(f"<url><loc>{BASE}/p{i}/</loc><lastmod>{SHARED_DAY.isoformat()}</lastmod></url>" for i in range(30))
        self.assertIn("30 ページ", lastmod.same_day_problem(old))


if __name__ == "__main__":
    unittest.main()
