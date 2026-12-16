"""yorokobu の sitemap.xml の日付(sites/yorokobu/lastmod.py)。"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sites.yorokobu import build, content, lastmod
from tests.test_yorokobu_build import CFG, TODAY

BASE = "https://yorokobu-present.com"


def article(published: str, modified: str | None = None) -> str:
    extra = f', "dateModified": "{modified}"' if modified else ""
    return '<script type="application/ld+json">{"@type": "Article", "datePublished": "' + published + '"' + extra + "}</script><main><p>本文</p></main>"


class PageDates(unittest.TestCase):
    pages = {
        "read/a/index.html": article("2026-11-16"),
        "read/b/index.html": article("2026-10-10", "2026-12-09"),
        "read/index.html": '<main><a href="/read/a/">a</a><a href="/read/b/">b</a></main>',
        "theme/x/index.html": '<main><a href="/read/b/">b</a></main>',
        "about/index.html": '<header><a href="/read/b/">b</a></header><main><p>text</p></main>',
    }

    def test_an_article_takes_its_publication_day(self):
        self.assertEqual(lastmod.page_date("/read/a/", self.pages), "2026-11-16")

    def test_an_updated_article_takes_its_update_day(self):
        self.assertEqual(lastmod.page_date("/read/b/", self.pages), "2026-12-09")

    def test_a_list_takes_the_newest_thing_its_body_links(self):
        self.assertEqual(lastmod.page_date("/read/", self.pages), "2026-12-09")

    def test_a_deeper_page_does_not_borrow_the_day_of_an_article_it_links(self):
        self.assertIsNone(lastmod.page_date("/theme/x/", self.pages))

    def test_a_link_outside_the_body_does_not_count(self):
        self.assertIsNone(lastmod.page_date("/about/", self.pages))

    def test_an_unknown_page_gets_no_date_instead_of_today(self):
        sitemap = f"<urlset><url><loc>{BASE}/about/</loc><lastmod>2026-12-16</lastmod></url></urlset>"
        self.assertEqual(lastmod.apply(sitemap, self.pages, BASE), f"<urlset><url><loc>{BASE}/about/</loc></url></urlset>")

    def test_the_old_form_is_detected(self):
        old = "".join(f"<url><loc>{BASE}/p{i}/</loc><lastmod>2026-12-16</lastmod></url>" for i in range(30))
        self.assertIn("30 ページ", lastmod.same_day_problem(old))


class BuiltSitemap(unittest.TestCase):
    def test_the_build_does_not_stamp_pages_with_the_fetch_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            build.render_site(content.load(), None, CFG, Path(tmp), release=False, today=TODAY)
            sitemap = (Path(tmp) / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"<url><loc>{BASE}/about/</loc></url>", sitemap)
        self.assertIsNone(lastmod.same_day_problem(sitemap))


if __name__ == "__main__":
    unittest.main()
