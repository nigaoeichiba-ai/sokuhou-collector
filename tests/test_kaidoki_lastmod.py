"""sitemap.xml の lastmod が、ビルドした日ではなくページの確認日になること(2026-12-19)。"""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sites.kaidoki import lastmod  # noqa: E402

BASE = "https://sale-calendar.com"
TODAY = date(2026, 12, 19)


def _page(body: str) -> str:
    return f"<html><body><main>{body}</main><footer>確認日 2026/12/19</footer></body></html>"


def _map(paths, day="2026-12-19") -> str:
    return "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{day}</lastmod></url>\n" for p in paths)


class LastmodTest(unittest.TestCase):
    def test_latest_checked_date_of_the_main_text(self):
        html = _page("<td>確認日 2026/11/12</td><p>確認日：<b>2026年12月13日</b></p>")
        self.assertEqual(lastmod.page_date(html, TODAY), "2026-12-13")

    def test_future_and_broken_dates_are_ignored(self):
        self.assertIsNone(lastmod.page_date(_page("確認日 2027/1/1 確認日 2026/13/40"), TODAY))

    def test_page_without_a_checked_date_gets_no_lastmod(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            for name, body in (("a", "確認日 2026/12/10"), ("b", "計算するツールです。")):
                (out / name).mkdir()
                (out / name / "index.html").write_text(_page(body), encoding="utf-8")
            got = lastmod.apply(_map(["/a/", "/b/"]), out, BASE, TODAY)
        self.assertIn(f"<loc>{BASE}/a/</loc><lastmod>2026-12-10</lastmod>", got)
        self.assertIn(f"<loc>{BASE}/b/</loc></url>", got)

    def test_the_build_day_on_every_page_is_reported(self):
        self.assertIsNotNone(lastmod.same_day_problem(_map([f"/p{i}/" for i in range(25)])))


if __name__ == "__main__":
    unittest.main()
