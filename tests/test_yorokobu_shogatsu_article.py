"""Reading pieces about a visit lead to the New Year pages, in the season only."""
import unittest
from datetime import date

from sites.yorokobu import shogatsu

VISIT = {"title": "手土産を渡す時間", "lead": "訪問の段取りを紹介します。"}


class ArticleHookTest(unittest.TestCase):
    def test_a_piece_about_a_visit_links_to_the_new_year_visit_pages_in_season(self):
        for day in (date(2026, 10, 1), date(2026, 12, 20), date(2027, 1, 15)):
            self.assertIn('href="/shogatsu/giri-jikka/"', shogatsu.article_hook(VISIT, day), day)

    def test_nothing_out_of_season(self):
        for day in (date(2026, 9, 30), date(2027, 1, 16), date(2027, 6, 1)):
            self.assertEqual(shogatsu.article_hook(VISIT, day), "", day)

    def test_nothing_for_another_subject_or_for_a_household_in_mourning(self):
        day = date(2026, 12, 20)
        self.assertEqual(shogatsu.article_hook({"title": "包装紙の再利用", "lead": "結び方を紹介します。"}, day), "")
        self.assertEqual(shogatsu.article_hook({"title": "喪中の相手への手土産", "lead": "表書き。"}, day), "")


if __name__ == "__main__":
    unittest.main()
