"""成人祝いページの「成人の日から逆算した渡す日」: 日付は giftcal の第2月曜から数え、過ぎた日は出さない。"""
import unittest
from datetime import date

from sites.yorokobu import build

C = {"pairs": [{"occasion": "coming-of-age", "recipient": "daughter", "queries": ["x"], "slug": "coming-of-age-daughter"}],
     "rec": {"daughter": {"name": "娘"}}}


class HandoverTest(unittest.TestCase):
    def test_the_dates_count_back_from_the_second_monday_of_january(self):
        html = build.handover_section(C, "coming-of-age", date(2026, 12, 1))
        self.assertIn("2027年の成人の日は1月11日(月)です。あと41日。", html)
        for text in ("12月21日(月)</td><td>贈る品を選びはじめる", "1月4日(月)</td><td>通販で頼むなら", "1月10日(日)</td><td>前の日に式がある", "1月11日(月)</td><td>成人の日"):
            self.assertIn(text, html)
        self.assertIn("娘への成人祝い", html)

    def test_past_days_are_left_out_and_the_next_year_follows(self):
        html = build.handover_section(C, "coming-of-age", date(2027, 1, 6))
        self.assertNotIn("贈る品を選びはじめる", html)
        self.assertNotIn("通販で頼むなら", html)
        self.assertIn("あと5日", html)
        self.assertIn("2028年の成人の日は1月10日(月)", build.handover_section(C, "coming-of-age", date(2027, 1, 12)))

    def test_only_the_coming_of_age_page_gets_it(self):
        self.assertEqual(build.handover_section(C, "mothers-day", date(2026, 12, 1)), "")


if __name__ == "__main__":
    unittest.main()
