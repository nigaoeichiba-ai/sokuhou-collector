"""kurashi-calendar.com: pages whose topic has something to buy carry Rakuten / Amazon search links with PR, rel and target; no URL as link text."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from sites.kurashi.gen.shop_links import A8_SECTIONS, AT_SECTIONS, SHOP_PAGES
from tests.test_trend_affiliate import problems

from sokuhou import adcodes

CONTENT = Path(__file__).resolve().parents[1] / "sites" / "kurashi" / "content"


def html_of(path: str) -> str:
    name = "home" if path == "/" else path.strip("/").replace("/", "-")
    d = json.loads((CONTENT / f"{name}.json").read_text(encoding="utf-8"))
    return " ".join(s.get("html", "") for s in d["sections"])


class KurashiAffiliate(unittest.TestCase):
    def test_topic_pages_have_links(self):
        for path, (_h2, _intro, rk, am) in SHOP_PAGES.items():
            h = html_of(path)
            self.assertIn("hb.afl.rakuten.co.jp/hgc/", h, path)
            if am:
                self.assertIn("amazon.co.jp/s?k=", h, path)
            self.assertEqual(problems(h), [], path)

    def test_nengajo_pages_carry_the_obtained_a8_code(self):
        # A8.net 年賀状スクウェア (しまうまプリント): the code obtained for this site's own medium (010) on 2026-12-01, as it is, after the PR note
        for path, (_h2, _intro, code) in A8_SECTIONS.items():
            h = html_of(path)
            self.assertEqual(h.count(code), 1, path)
            self.assertIn("【PR】", h, path)
            self.assertEqual(adcodes.problems(h), [], path)
        self.assertIn("a8mat=4BGH3G+CRMUQI+33J0+", html_of("/nengajo/"))

    def test_no_ad_that_is_not_an_obtained_code(self):
        for file in CONTENT.glob("*.json"):
            self.assertEqual(adcodes.problems(" ".join(s.get("html", "") for s in json.loads(file.read_text(encoding="utf-8")).get("sections", []))), [], file.name)
        code = next(iter(A8_SECTIONS.values()))[2]
        self.assertEqual(adcodes.problems(code), [])
        self.assertTrue(adcodes.problems(code.replace('rel="nofollow"', 'rel="nofollow sponsored noopener" target="_blank"')))

    def test_missing_link_is_caught(self):
        self.assertNotIn("hb.afl.rakuten.co.jp/hgc/", "<p>年賀状</p>")
        self.assertTrue(problems('<a href="https://hb.afl.rakuten.co.jp/hgc/I/?pc=x">https://hb.afl.rakuten.co.jp/</a>（PR）'))


class KurashiAccessTrade(unittest.TestCase):
    def test_moving_pages_carry_both_programmes(self):
        for path, ads in AT_SECTIONS.items():
            h = html_of(path)
            for _h2, _intro, code in ads:
                self.assertEqual(h.count(code), 1, path)
            self.assertIn("【PR】", h, path)
            self.assertEqual(adcodes.problems(h), [], path)

    def test_a_changed_code_is_caught(self):
        code = next(iter(AT_SECTIONS.values()))[0][2]
        self.assertTrue(adcodes.problems(code.replace('rel="nofollow"', 'rel="nofollow" target="_blank"')))


def stale_dates(site_updated: str, pages: dict) -> list[str]:
    """The update day on the top and in site.json must be the newest day of the pages (no typed-in value left behind)."""
    newest = max(v for k, v in pages.items() if k != "/")
    out = [f"site.json says {site_updated}, the newest page says {newest}"] if site_updated != newest else []
    if pages.get("/") != newest:
        out.append(f"the top page says {pages.get('/')}, the newest is {newest}")
    return out


class KurashiUpdateDay(unittest.TestCase):
    def test_site_and_top_show_the_newest_update_day(self):
        pages = {}
        for f in CONTENT.glob("*.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            pages[d["path"]] = d["updated"]
        site = json.loads((CONTENT.parent / "site.json").read_text(encoding="utf-8"))["updated"]
        self.assertEqual(stale_dates(site, pages), [])

    def test_a_stale_day_is_caught(self):
        self.assertTrue(stale_dates("2026-11-03", {"/": "2026-11-13", "/a/": "2026-11-13"}))
        self.assertTrue(stale_dates("2026-11-13", {"/": "2026-11-03", "/a/": "2026-11-13"}))
        self.assertEqual(stale_dates("2026-11-13", {"/": "2026-11-13", "/a/": "2026-11-13", "/b/": "2026-11-03"}), [])


if __name__ == "__main__":
    unittest.main()
