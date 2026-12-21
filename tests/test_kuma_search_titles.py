"""kuma-sokuho.com (2026-11-30, Search Console): the captures ranking is named with the searched words 「熊の捕獲数」, and a counts page whose
source covers one municipality is named after that municipality instead of the prefecture.

Negative cases: a source that covers many municipalities, a one-municipality source that suddenly lists two, and a many-municipality source that
happens to list one this year all keep the prefecture's name."""
import tempfile
import unittest
from datetime import date
from pathlib import Path

from sites.kuma import build
from sites.kuma import live as live_mod
from sokuhou.sources import env_kuma
from tests.test_kuma_build import CFG, FIX, HAVE_PYPDF, raw_data

TODAY = date(2026, 11, 30)


def counts(key: str, cities: list[str], total: int = 114) -> dict:
    return {"key": key, "fy": "R08", "total": total, "latest": "2026-10-27", "name": "長野県長野市", "records": [],
            "munis": [(city, total, "2026-10-27") for city in cities]}


class CountsHeadingsTest(unittest.TestCase):
    def test_a_one_municipality_page_is_named_after_the_municipality(self):
        got = live_mod.counts_headings(counts("nagano", ["長野市"]), "長野県", TODAY)
        self.assertEqual(got["title"], "長野市の熊(クマ)出没・目撃情報【最新10月27日】長野県・令和8年度・114件")
        self.assertTrue(got["h1"].startswith("長野市の熊(クマ)出没・目撃情報"))
        self.assertIn("長野県全体ではなく、長野市だけの件数です", got["lead"])
        self.assertTrue(got["description"].startswith("長野市の令和8年度の"))
        self.assertNotIn("場所を確認できた目撃", got["description"])  # nothing is promised that the page does not show

    def test_confirmed_places_are_mentioned_only_when_there_are_some(self):
        c = {**counts("nagano", ["長野市"]), "records": [{"city": "長野市"}]}
        self.assertIn("場所を確認できた目撃", live_mod.counts_headings(c, "長野県", TODAY)["description"])

    def test_other_pages_keep_the_prefectures_name(self):
        for c in (counts("nagano", ["長野市", "松本市"]),          # a second municipality appeared
                  counts("yamagata", ["山形市"]),                  # a prefecture-wide source with one municipality this year
                  counts("nagano", ["松本市"])):                   # the name does not match the source's scope
            got = live_mod.counts_headings(c, "長野県", TODAY)
            self.assertTrue(got["title"].startswith("長野県のクマの目撃・出没の件数"), got["title"])
            self.assertNotIn("だけの件数", got["lead"])

    def test_the_publisher_is_not_the_subject_of_the_opening_sentence(self):
        c = {**counts("yamagata", ["山形市", "米沢市"]), "name": "山形県"}
        got = live_mod.counts_headings(c, "山形県", TODAY)
        self.assertTrue(got["lead"].startswith("山形県の令和8年度の記録は114件で、最新は10月27日"), got["lead"])
        self.assertTrue(got["description"].startswith("山形県の令和8年度の"), got["description"])
        for key in ("lead", "description"):
            self.assertNotIn("公表", got[key])


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class CapturesTitleTest(unittest.TestCase):
    def test_the_page_is_named_with_the_searched_words_and_says_which_count_it_is(self):
        from sokuhou.sources import env_capture_kuma
        raw = raw_data()
        raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        caps = env_capture_kuma.parse_captures((FIX / "env_kuma_capture.pdf").read_bytes())
        caps["source_page"] = "https://www.env.go.jp/nature/choju/effort/effort12/effort12.html"
        with tempfile.TemporaryDirectory() as tmp:
            build.render_site(raw, CFG, Path(tmp), release=True, captures=caps)
            html = (Path(tmp) / "ranking" / "captures" / "index.html").read_text(encoding="utf-8")
        title = html.split("<title>")[1].split("</title>")[0]
        self.assertTrue(title.startswith("熊の捕獲数ランキング"), title)
        self.assertIn("許可捕獲数", title)
        self.assertNotIn("環境省", title)
        self.assertIn("<h1>熊の捕獲数ランキング(令和7年度の都道府県別・速報値)</h1>", html)
        self.assertIn('content="熊の捕獲数(許可捕獲数)は、令和7年度が全国で14,741頭で、秋田県が2,691頭と最も多く', html)


class PrefTitleYearsTest(unittest.TestCase):
    def test_the_prefecture_title_and_h1_name_both_years_the_page_shows(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = raw_data()
            raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
            build.render_site(raw, CFG, Path(tmp), release=True)
            html = (Path(tmp) / "akita" / "index.html").read_text(encoding="utf-8")
        for tag in ("title", "h1"):
            text = html.split(f"<{tag}>")[1].split(f"</{tag}>")[0]
            self.assertIn("令和7・8年度の速報値", text)
            self.assertNotIn("(令和7年度の速報値)", text)     # negative: the old one-year form


    def test_the_span_follows_the_data_years(self):
        self.assertEqual(build.fy_span("R08", "R09"), "令和8・9年度")


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class PrefTitleCapturesTest(unittest.TestCase):
    def test_capture_count_is_named_only_on_pages_that_show_it(self):
        from sokuhou.sources import env_capture_kuma
        raw = raw_data()
        raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        caps = env_capture_kuma.parse_captures((FIX / "env_kuma_capture.pdf").read_bytes())
        for captures, shown in ((caps, True), (None, False)):     # negative: no capture table, no promise in the title
            with tempfile.TemporaryDirectory() as tmp:
                build.render_site(raw, CFG, Path(tmp), release=True, captures=captures)
                html = (Path(tmp) / "akita" / "index.html").read_text(encoding="utf-8")
            title = html.split("<title>")[1].split("</title>")[0]
            description = html.split('<meta name="description" content="')[1].split('"')[0]
            self.assertEqual("捕獲数" in title, shown, title)
            self.assertEqual("捕獲数(駆除数)" in description, shown, description)


class DeathsDescriptionTest(unittest.TestCase):
    def data(self, stat):
        return {"cur": "R08", "done": "R07", "inj_as_of": "R08年11月末", "inj": {"national": {"R08": [0, 0, stat]}}}

    def test_same_number_in_the_later_statistics_is_said_with_their_date(self):
        from sites.kuma import rankfacts
        text = rankfacts.deaths_description(self.data(6), {"R08": 6, "R07": 13}, 6, "7月10日")
        self.assertIn("2026年度が6件です(2026年度の死亡者は2026年11月末の統計でも6人)", text)
        self.assertNotIn("7月10日時点", text)

    def test_a_different_number_keeps_the_date_of_the_list(self):
        from sites.kuma import rankfacts
        text = rankfacts.deaths_description(self.data(8), {"R08": 6, "R07": 13}, 6, "7月10日")
        self.assertIn("2026年度は7月10日時点で6件です", text)
        self.assertNotIn("統計でも", text)


if __name__ == "__main__":
    unittest.main()
