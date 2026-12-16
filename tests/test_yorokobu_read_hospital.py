"""2026-12-16 (weekly-competitor-research): /read/hospital-visit-gift-rules/ had 100 impressions and no click in 28 days; it answered none of the questions people searched
(how much, when, pajamas, going empty-handed, a friend's family in hospital).  Reading articles can now carry a table in a section and an 「更新」 date."""
import json
import re
import unittest
from pathlib import Path

from sites.yorokobu import build

ARTICLES = json.loads((Path(build.HERE) / "content" / "articles.json").read_text(encoding="utf-8"))["articles"]
ART = next(a for a in ARTICLES if a["slug"] == "hospital-visit-gift-rules")


def section(word):
    return next(s for s in ART["sections"] if word in s["h"])


class ArticleTableTest(unittest.TestCase):
    def test_a_section_without_a_table_gets_none(self):
        self.assertEqual(build.article_table(None), "")

    def test_the_cells_are_escaped(self):
        html = build.article_table({"head": ["品", "理由"], "rows": [["<b>本</b>", "読める"]]})
        self.assertIn("<th>品</th><th>理由</th>", html)
        self.assertIn("<td>&lt;b&gt;本&lt;/b&gt;</td><td>読める</td>", html)

    def test_a_row_with_a_missing_cell_stops_the_build(self):
        with self.assertRaises(build.BuildError):
            build.article_table({"head": ["品", "理由"], "rows": [["本"]]})

    def test_a_table_without_rows_stops_the_build(self):
        with self.assertRaises(build.BuildError):
            build.article_table({"head": ["品", "理由"], "rows": []})

    def test_every_table_of_every_article_renders(self):
        for a in ARTICLES:
            for s in a["sections"]:
                build.article_table(s.get("table"))


class HospitalArticleTest(unittest.TestCase):
    def test_the_money_table_has_one_range_per_relation_and_the_low_end_is_below_the_high_end(self):
        rows = section("いくら包むか")["table"]["rows"]
        self.assertEqual(len(rows), 5)
        for who, cell in rows:
            lo, hi = (int(x.replace(",", "")) for x in re.match(r"([\d,]+)〜([\d,]+)円", cell).groups())
            self.assertLess(lo, hi, who)

    def test_the_lead_and_the_body_say_the_same_amount_for_a_friend_as_the_table(self):
        friend = dict(section("いくら包むか")["table"]["rows"])["友人・知人"]
        self.assertIn(friend.rstrip("円"), ART["lead"])
        self.assertIn(friend, section("いくら包むか")["body"])

    def test_the_searched_questions_are_answered(self):
        qs = " ".join(f["q"] for f in ART["faq"])
        for word in ("パジャマ", "手ぶら", "家族が入院"):
            self.assertIn(word, qs)

    def test_no_source_is_named_on_the_page(self):
        text = json.dumps(ART, ensure_ascii=False)
        for name in ("高島屋", "松坂屋", "三越", "伊勢丹", "http"):
            self.assertNotIn(name, text)

    def test_the_update_day_is_not_before_the_day_it_was_published(self):
        self.assertGreaterEqual(ART["updated"], ART["date"])


if __name__ == "__main__":
    unittest.main()
