"""2026-12-21: /rakuten/hatsuuri/ answers the 2027 question (not yet announced) and /randoseru/ answers 'when' with months.  Negative: the old 2026-only title and the 'month not confirmed' sentence are gone."""
from __future__ import annotations

import json
import unittest

from sites.kaidoki import gen


class SeasonAnswerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p["path"]: p for p in gen.all_pages()}

    def test_hatsuuri_answers_2027_first(self):
        p = self.pages["/rakuten/hatsuuri/"]
        self.assertIn("2027", p["title"])
        self.assertTrue(p["answer"].startswith("2027年の楽天の初売りは、1月1日(金)0時から"), p["answer"])
        self.assertNotIn("楽天初売りいつ?2026年は", p["title"])
        self.assertIn("1月1日から15日", p["title"])
        self.assertNotIn("2026年は", p["title"])

    def test_rakuten_lead_names_new_year_sale_until_it_ends(self):
        from sites.kaidoki.gen.common import TODAY, d
        from sites.kaidoki.gen.pages_rakuten import new_year_sentence
        self.assertIn("1月1日", new_year_sentence(d("2027-01-15")))
        self.assertEqual(new_year_sentence(d("2027-01-16")), "")
        if TODAY <= d("2027-01-15"):
            self.assertTrue(self.pages["/rakuten/"]["answer"].startswith("Rakuten初売りは"))

    def test_randoseru_answers_with_months(self):
        p = self.pages["/randoseru/"]
        self.assertIn("5月と夏休み", p["title"])
        self.assertIn("5月と夏休み", p["answer"])
        self.assertNotIn("月ごとの数字は今回確認できません", json.dumps(p, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
