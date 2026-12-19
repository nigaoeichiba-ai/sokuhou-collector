"""sitemap の lastmod がページごとの日付になっていること(全ページがビルド日、の再発を落とす)。"""
import re
import unittest

from sites.saichin import lastmod
from tests.test_saichin_pages import SiteFixture


class SitemapLastmodTest(SiteFixture):
    def dates(self):
        sitemap = self.read("sitemap.xml")
        return sitemap, dict(re.findall(r"<loc>https://saichin-sokuho\.com([^<]+)</loc><lastmod>([^<]+)</lastmod>", sitemap))

    def test_the_dates_differ_by_page(self):
        sitemap, days = self.dates()
        self.assertIsNone(lastmod.same_day_problem(sitemap))
        self.assertEqual(days["/guide/what-is/"], lastmod.CHANGED["/guide/what-is/"])
        self.assertIn("/tokyo/", days)
        self.assertIn("/", days)
        self.assertNotIn("/privacy/", days)

    def test_a_title_change_of_a_prefecture_page_shows_in_lastmod(self):
        days = self.dates()[1]
        for path in ("/saitama/", "/hyogo/"):
            self.assertGreaterEqual(days[path], "2026-12-19")

    def test_negative_one_date_for_every_page_is_reported(self):
        sitemap = "".join(f"<url><loc>https://saichin-sokuho.com/p{i}/</loc><lastmod>2026-12-18</lastmod></url>" for i in range(25))
        self.assertIn("すべて 2026-12-18", lastmod.same_day_problem(sitemap))


if __name__ == "__main__":
    unittest.main()
