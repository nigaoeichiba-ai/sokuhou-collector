"""Captures (kuma-sokuho.com, 2026-12-12, Search Console: 「熊 駆除 数 県別」「秋田県熊捕獲数」): the ranking page carries a per-prefecture
history, the searched word 駆除 with the number actually killed, and each prefecture page has an anchored block with its own record year.

The record years are counted a second way here, straight from the parsed rows.  Negative cases: a prefecture whose latest year is not its
highest is not counted, and one with no captures at all never counts as a record."""
import copy
import tempfile
import unittest
from pathlib import Path

from sites.kuma import build, captures
from sokuhou.sources import env_kuma
from tests.test_kuma_build import CFG, FIX, HAVE_PYPDF, raw_data


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class CapturesHistoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sokuhou.sources import env_capture_kuma
        raw = raw_data()
        raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        cls.caps = env_capture_kuma.parse_captures((FIX / "env_kuma_capture.pdf").read_bytes())
        cls.caps["source_page"] = "https://www.env.go.jp/nature/choju/effort/effort12/effort12.html"
        cls.tmp = tempfile.TemporaryDirectory()
        build.render_site(raw, CFG, Path(cls.tmp.name), release=True, captures=cls.caps)
        cls.page = (Path(cls.tmp.name) / "ranking" / "captures" / "index.html").read_text(encoding="utf-8")
        cls.akita = (Path(cls.tmp.name) / "akita" / "index.html").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_record_prefectures_match_a_second_count(self):
        done = self.caps["years"][-2]
        finished = self.caps["years"][:-1]
        want = [p["name"] for p in self.caps["prefectures"]
                if p["by_year"][done][0] and p["by_year"][done][0] == max(p["by_year"][y][0] for y in finished)]
        got = captures.records_now(captures.prepare(self.caps))
        self.assertEqual(sorted(got), sorted(want))
        self.assertIn(f"道府県のうち{len(want)}道府県は", self.page)

    def test_a_lower_or_empty_year_is_not_a_record(self):
        raw = copy.deepcopy(self.caps)
        done = raw["years"][-2]
        for p in raw["prefectures"]:
            if p["name"] == "秋田":
                p["by_year"]["H20"] = [99999, 99999, 0]
            if p["name"] == "岩手":
                p["by_year"] = {y: [0, 0, 0] for y in raw["years"]}
        c = captures.prepare(raw)
        self.assertNotIn("秋田", captures.records_now(c))
        self.assertNotIn("岩手", captures.records_now(c))
        self.assertEqual(captures.record_year(c, "秋田"), ("H20", 99999))
        self.assertNotEqual(done, "H20")

    def test_history_table_killed_number_and_links(self):
        done = self.caps["years"][-2]
        killed = self.caps["national"][done][1]
        self.assertIn(f"このうち駆除(捕殺)された頭数は{killed:,}頭です", self.page)
        self.assertIn("道府県別の捕獲数の推移(令和2年度から)", self.page)
        akita = next(p for p in self.caps["prefectures"] if p["name"] == "秋田")["by_year"]
        row = self.page.split("道府県別の捕獲数の推移")[1].split('href="/akita/#captures">秋田県</a></td>')[1].split("</tr>")[0]
        years = self.caps["years"][-7:]
        self.assertEqual(row, "".join(f"<td>{akita[y][0]:,}</td>" for y in years))
        self.assertIn('<h2 id="captures">秋田県の熊の捕獲数(駆除数)</h2>', self.akita)
        self.assertIn("平成20年度以降で最も多かったのは、", self.akita)


if __name__ == "__main__":
    unittest.main()
