"""kurashi: the year-end e-Tax days, the home lead and the comparison of the live pages with the build.

Past failures this guards against: the year-end table said a return can be sent with e-Tax while the offices are closed (e-Tax is closed 12/29 to 1/3);
the home page called the first day new-year cards are accepted 'the nearest deadline'.
"""
from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from sites.kurashi import gen, livecompare

ETAX_OPEN_DURING_HOLIDAY = ("閉庁中も、時間外収受箱への投函、郵便や信書便での送付、e-Tax", "e-Taxなら閉庁中も出せる")


def page_text(path: str) -> str:
    p = next(x for x in gen.all_pages() if x["path"] == path)
    return repr(p)


def says_etax_is_open(text: str) -> bool:
    return any(s in text for s in ETAX_OPEN_DURING_HOLIDAY)


class YearEndEtax(unittest.TestCase):
    def test_no_page_says_etax_works_during_the_year_end_holiday(self):
        for p in gen.all_pages():
            self.assertFalse(says_etax_is_open(repr(p)), p["path"])

    def test_the_old_sentences_are_detected(self):
        self.assertTrue(says_etax_is_open("税務署は、郵送やe-Taxなら閉庁中も出せる"))
        self.assertTrue(says_etax_is_open("閉庁中も、時間外収受箱への投函、郵便や信書便での送付、e-Taxで提出できる"))

    def test_the_pages_that_send_a_reader_to_etax_give_the_closed_days(self):
        self.assertIn("12月29日から1月3日は休止の予定", page_text("/nenmatsu-nenshi/"))
        self.assertIn("e-Taxは12月29日から31日まで休止する予定", page_text("/month/12/"))
        self.assertIn("e-Taxは12月29日から31日まで休止の予定", page_text("/kakutei-shinkoku/kanpu/"))
        self.assertIn("1月4日は8時30分から", page_text("/month/1/"))


class HomeLead(unittest.TestCase):
    def test_a_start_date_is_not_called_a_deadline(self):
        answer = next(x for x in gen.all_pages() if x["path"] == "/")["answer"]
        self.assertIn("次に来る日程は", answer)
        self.assertNotIn("最も近い期限", answer)


def expiring_counts(text: str) -> list[str]:
    """'あとN日' counts that turn into 0 before the end of the year: after that day the sentence is wrong (use rel(), which says the day has passed)"""
    return [x for x in re.findall(r"\{(?:days|weeks):(\d{4}-\d\d-\d\d)\}", text) if x < "2026-12-31"]


class ExpiringCounts(unittest.TestCase):
    def test_no_day_count_expires_before_the_year_ends(self):
        for p in gen.all_pages():
            self.assertEqual(expiring_counts(repr(p)), [], p["path"])

    def test_the_old_month_index_sentence_is_detected(self):
        self.assertEqual(expiring_counts("11月が終わるまで{days:2026-11-30}日、年末まで{days:2026-12-31}日"), ["2026-11-30"])


PAGE = "<html><body><header>11月1日</header><main><h1>12月</h1><p>2026年12月28日(月)まで。<span>1月4日</span>から。</p></main></body></html>"


class LiveCompare(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.built = Path(self.tmp.name)
        (self.built / "month" / "12").mkdir(parents=True)
        (self.built / "month" / "12" / "index.html").write_text(PAGE, encoding="utf-8")
        (self.built / "sitemap.xml").write_text("<urlset><url><loc>https://kurashi-calendar.com/month/12/</loc></url></urlset>", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_with(self, live):
        def get(url):
            if isinstance(live, Exception):
                raise live
            return live
        return livecompare.compare(self.built, "https://example.test", livecompare.paths_of(self.built), get)

    def test_the_same_dates_pass_and_the_header_is_not_read(self):
        self.assertEqual(self.run_with(PAGE.replace("11月1日", "11月2日")), [])

    def test_a_different_date_is_reported(self):
        got = self.run_with(PAGE.replace("12月28日", "12月29日"))
        self.assertEqual(len(got), 1)
        self.assertIn("2026年12月28日", got[0])

    def test_a_missing_date_is_reported(self):
        self.assertEqual(len(self.run_with(PAGE.replace("<span>1月4日</span>から。", ""))), 1)

    def test_a_page_that_cannot_be_read_is_not_a_pass(self):
        self.assertIn("could not be read", self.run_with(OSError("503"))[0])
        self.assertIn("no <main>", self.run_with("<html><body>maintenance</body></html>")[0])

    def test_nothing_to_compare_is_not_a_pass(self):
        self.assertTrue(livecompare.compare(self.built, "https://example.test", []))


if __name__ == "__main__":
    unittest.main()
