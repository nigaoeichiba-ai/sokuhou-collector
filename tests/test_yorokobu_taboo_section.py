"""The etiquette entries listed on the pages of 長寿祝い and 新築祝い, and the amounts of the 新築祝い sheet."""
import json
import unittest
from pathlib import Path

from sites.yorokobu import build, seasonal

CONTENT = Path(__file__).resolve().parents[1] / "sites" / "yorokobu" / "content"


class TabooSectionTest(unittest.TestCase):
    def setUp(self):
        self.entries = json.loads((CONTENT / "taboo.json").read_text(encoding="utf-8"))["entries"]

    def test_the_page_lists_every_entry_of_its_occasion(self):
        for slug, (name, heading) in build.TABOO_OCCASIONS.items():
            html = build.taboo_section({"taboo": self.entries}, slug)
            want = [e for e in self.entries if name in e["avoid_for"]]
            self.assertGreaterEqual(len(want), 5, slug)
            self.assertEqual(html.count("<li>"), len(want), slug)
            self.assertIn(heading, html)
            self.assertIn('href="/tool/taboo/"', html)

    def test_nothing_for_other_occasions_or_without_entries(self):
        self.assertEqual(build.taboo_section({"taboo": self.entries}, "birthday"), "")
        self.assertEqual(build.taboo_section({"taboo": []}, "longevity"), "")


class ShinchikuAmountsTest(unittest.TestCase):
    def test_the_sheet_gives_an_amount_for_each_relationship(self):
        page = next(p for p in seasonal.load()["pages"] if p["path"] == "/oiwai/shinchiku/")
        rows = dict(next(s for s in page["sections"] if s["h"] == "金額の目安")["table"]["rows"])
        self.assertEqual(rows["両親"], "3万円から")
        self.assertEqual(rows["祖父母、兄弟・姉妹、おじ・おば"], "1万円から")
        self.assertEqual(list(rows.values()), ["3万円から", "1万円から", "5千円から"])   # a summary by amount, not a store's list row for row
        for amount in ("3万円", "1万円", "5千円"):               # the lead says the same figures as the table
            self.assertIn(amount, page["lead"])


if __name__ == "__main__":
    unittest.main()
