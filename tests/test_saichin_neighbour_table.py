"""The table under 「隣の都道府県と比べると」 on each prefecture page."""
import re
import unittest
from pathlib import Path

from sites.saichin import adjacency, build, pref_story
from tests.test_saichin_pages import SiteFixture


class NeighbourTableTest(SiteFixture):
    def table(self, slug):
        m = re.search(r'<table class="neighbour">.*?</table>', self.read(f"{slug}/index.html"), re.S)
        return m.group(0) if m else ""

    def test_every_neighbour_is_listed_with_its_amount_and_difference(self):
        by_short = {r["short"]: r for r in self.d["rows"]}
        for r in self.d["rows"]:
            html = self.table(r["slug"])
            near = [by_short[n] for n in adjacency.NEIGHBOURS[r["short"]]]
            if not near:
                self.assertEqual(html, "", r["name"])
                continue
            self.assertEqual(html.count("<tr><td>"), len(near) + 1, r["name"])
            self.assertIn(f"<b>{r['name']}</b></td><td>{build.yen(r['amount'])}</td><td>-</td>", html, r["name"])
            for x in near:
                self.assertIn(f'<a href="/{x["slug"]}/">{x["name"]}</a></td><td>{build.yen(x["amount"])}</td>'
                              f'<td>{build.raise_gap_text(x["amount"] - r["amount"])}</td><td>{build.jp_date(x["effective_date"])}</td>', html, r["name"])

    def test_the_rows_are_ordered_from_the_highest_amount(self):
        r = next(x for x in self.d["rows"] if x["short"] == "長野")
        amounts = [int(a.replace(",", "")) for a in re.findall(r"</td><td>([\d,]+)円</td>", pref_story.neighbour_table(self.d, r, build))]
        self.assertEqual(len(amounts), 9)
        self.assertEqual(amounts, sorted(amounts, reverse=True))

    def test_the_table_is_not_forced_wider_than_a_phone(self):
        css = (Path(build.__file__).parent / "assets" / "style.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"table\.neighbour\s*\{\s*min-width:0;")


if __name__ == "__main__":
    unittest.main()
