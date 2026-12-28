"""/history/<年度>/: one page per fiscal year of the workbook; every number on it is checked against the raw workbook."""
import re

from sites.saichin import year_pages
from tests.test_saichin_pages import SiteFixture, _raw


class YearPagesTest(SiteFixture):
    def test_every_workbook_year_has_a_page_and_is_linked_from_history(self):
        hist = self.read("history/index.html")
        ys = year_pages.years(self.d)
        self.assertEqual(ys, list(range(2002, 2027)))
        for y in ys:
            self.read(f"history/{y}/index.html")
            self.assertIn(f'href="/history/{y}/"', hist)

    def test_the_table_matches_the_raw_workbook(self):
        raw = _raw()
        for y in (2002, 2015, 2026):
            page = self.read(f"history/{y}/index.html")
            rows = re.findall(r"<tr><td>(\d+)(?:<br><small>[^<]*</small>)?</td><td><a href=\"/[^/]+/\">([^<]+)</a></td><td>([\d,.]+)円</td>", page)
            self.assertEqual(len(rows), 47)
            by = {p["name"] + {"北海道": "", "東京": "都", "大阪": "府", "京都": "府"}.get(p["name"], "県"): p["history"][str(y)]["amount"] for p in raw["prefectures"]}
            for rank, name, amt in rows:
                self.assertEqual(float(amt.replace(",", "")), by[name], name)
                self.assertEqual(int(rank), 1 + sum(1 for a in by.values() if a > by[name]), name)

    def test_summary_numbers_and_unique_titles(self):
        titles = set()
        for y in year_pages.years(self.d):
            page = self.read(f"history/{y}/index.html")
            t = re.search(r"<title>(.*?)</title>", page).group(1)
            titles.add(t)
            hi = max(year_pages.entry(r, y)["amount"] for r in self.d["rows"])
            self.assertIn(f"{hi:,.0f}円" if hi == int(hi) else f"{hi:,}円", page)
            self.assertIn("/history/", page)
        self.assertEqual(len(titles), len(year_pages.years(self.d)))

    def test_rank_moves_match_the_previous_year(self):
        for y in (2015, 2026):
            page = self.read(f"history/{y}/index.html")
            cells = re.findall(r"<tr><td>\d+<br><small>([^<]+)</small></td><td><a href=\"/[^/]+/\">([^<]+)</a>", page)
            self.assertEqual(len(cells), 47)
            by = {r["name"]: r for r in self.d["rows"]}
            for label, name in cells:
                m = year_pages.entry(by[name], y - 1)["rank"] - year_pages.entry(by[name], y)["rank"]
                self.assertEqual(label, year_pages.move_label(m), name)

    def test_no_move_is_claimed_without_an_earlier_year(self):
        r = {"name": "x", "history": [{"fy": 2002, "rank": 3}]}
        self.assertIsNone(year_pages.rank_move(r, 2002))
        self.assertEqual(year_pages.move_label(0), "変わらず")
        self.assertEqual(year_pages.move_label(-2), "2つ下")

    def test_neighbouring_years_link_each_other(self):
        self.assertNotIn('href="/history/2001/"', self.read("history/2002/index.html"))
        self.assertIn('href="/history/2003/"', self.read("history/2002/index.html"))
        self.assertIn('href="/history/2025/"', self.read("history/2026/index.html"))
        self.assertNotIn('href="/history/2027/"', self.read("history/2026/index.html"))

    def test_year_pages_are_in_the_sitemap(self):
        sm = self.read("sitemap.xml")
        self.assertIn("/history/2026/", sm)
        self.assertIn("/history/2002/", sm)
