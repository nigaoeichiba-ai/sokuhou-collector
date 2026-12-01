"""Asked with the affiliate ID, the API's `itemUrl` is the same redirect as its `affiliateUrl`.  No page, data file of api/items.php or ♡ may wrap that redirect in a second one
(owner, 2026-12-01).  Made-up IDs and products only; the records go through the real sokuhou.rakuten.normalize and the whole site is built from them."""
import copy
import html
import json
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import quote

from sites.yorokobu import build, compare_fetch, content, ranking
from sokuhou import rakuten
from tests.yorokobu_data import live_daily, with_musts

FIX = Path(__file__).parent / "fixtures" / "yorokobu"
CFG = {"site_url": "https://yorokobu-present.com", "site_name": "よろこぶプレゼント", "operator_name": "テスト運営", "contact_form_url": "https://example.com/form",
       "rakuten_affiliate_id": "aaaa1111.bbbb2222.cccc3333.dddd4444", "rakuten_tracking_id": "yorokobu", "amazon_tracking_id": "test-22", "adsense_pub_id": None}
DOUBLED = re.compile(r"(?:pc|m)(?:=|%3D)https?(?:%3A|%253A)(?:%2F|%252F){2}hb\.afl", re.I)      # a redirect given as the target of a redirect


def redirect(page: str, n: int) -> str:
    """The two shapes seen from the API: search (with m= and rafcid) and ranking (without m=)."""
    u = f"https://hb.afl.rakuten.co.jp/hgc/g00aaaa1.bbbb2222.g00aaaa1.cccc3333/?pc={quote(page + '?rafcid=wsc_i_is_APP', safe='')}"
    return u + (f"&m={quote(page, safe='')}&rafcid=wsc_i_is_APP" if n % 2 else "&rafcid=wsc_i_ra_APP")


def as_fetched(data, given: dict):
    """Every product record of `data` as the fetch keeps it when the API answers itemUrl == affiliateUrl; `given` collects {page: affiliateUrl}."""
    if isinstance(data, list):
        return [as_fetched(x, given) for x in data]
    if not isinstance(data, dict):
        return data
    out = {k: as_fetched(v, given) for k, v in data.items()}
    url = out.get("url")
    if isinstance(url, str) and url.startswith("https://item.rakuten.co.jp/") and out.get("image") and out.get("code"):
        link = given.setdefault(url, redirect(url, len(given)))
        n = rakuten.normalize({"itemName": out["name"], "itemCode": out["code"], "itemPrice": out["price"], "itemUrl": link, "affiliateUrl": link,
                               "mediumImageUrls": [out["image"]]})
        out["url"] = n["url"]
        if "aff" in n:
            out["aff"] = n["aff"]
    return out


def doubled(text: str) -> list[str]:
    return DOUBLED.findall(text)


def strings(x) -> list[str]:
    if isinstance(x, str):
        return [x]
    return [s for v in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else []) for s in strings(v)]


class RedirectItemUrlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = content.load()
        cls.given: dict = {}
        items = with_musts(json.loads((FIX / "items.json").read_text(encoding="utf-8")), cls.c)
        items["daily"] = live_daily(cls.c)
        from tests.test_yorokobu_ranking import codes, day
        segs = {k: day(codes(16, k)) for k in ("f20", "m20", "f30", "m30")}
        store = ranking.update(ranking.update(None, copy.deepcopy(segs), date(2026, 10, 12)), segs, date(2026, 10, 13))
        group = compare_fetch.groups()[0]
        rows = [{"code": f"c:{i}", "name": f"{group['words'][0]} ステンレス ギフト {i}", "price": 1000 + 150 * i, "url": f"https://item.rakuten.co.jp/c/{i}/",
                 "image": f"https://thumbnail.image.rakuten.co.jp/c{i}.jpg", "shop": f"s{i}", "shop_code": f"s{i}", "reviews": 20 + i, "rating": 4.5, "available": True,
                 "free_shipping": True, "gift": True, "appoint": False} for i in range(1, 16)]
        cmp_data = {"version": 1, "fetched_at": "2026-10-13T05:40:00+09:00", "groups": {group["slug"]: rows}}
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        build.render_site(cls.c, as_fetched(items, cls.given), CFG, cls.root, release=True, today=date(2026, 10, 13),
                          ranking=as_fetched(store, cls.given), compare_data=as_fetched(cmp_data, cls.given))
        cls.texts = {str(p.relative_to(cls.root)): p.read_text(encoding="utf-8") for p in cls.root.rglob("*") if p.suffix in (".html", ".json", ".js")}
        cls.texts.update(build.PRIVATE)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_there_is_something_to_check(self):
        self.assertGreater(len(self.given), 20)
        self.assertTrue(build.SEEN)
        self.assertGreater(sum("hb.afl.rakuten.co.jp" in t for t in self.texts.values()), 5)

    def test_no_page_and_no_data_file_wraps_a_redirect_in_a_redirect(self):
        self.assertEqual([name for name, t in self.texts.items() if doubled(t)], [])

    def test_the_heart_keeps_the_products_page(self):
        urls = [u for t in self.texts.values() for u in re.findall(r'data-url="(https://[^"]*)"', t) if "rakuten" in u]
        self.assertTrue(urls)
        self.assertEqual([u for u in urls if u.startswith("https://hb.afl.")], [])

    def test_every_product_link_of_the_whole_site_is_an_affiliate_url_the_api_gave(self):
        links = {}
        for name, t in self.texts.items():
            found = [html.unescape(u) for u in re.findall(r'href="(https://hb\.afl\.[^"]*)"', t)]
            if name.endswith(".json"):
                found += strings(json.loads(t))
            for u in found:
                if u.startswith("https://hb.afl.") and "item.rakuten.co.jp" in u:
                    links.setdefault(u, name)
        self.assertGreater(len(links), 20)
        self.assertEqual(sorted({name for u, name in links.items() if u not in set(self.given.values())}), [])
        self.assertTrue(set(build.LINKS.values()) == {True}, build.link_report())

    def test_a_doubled_link_is_found(self):
        link = redirect("https://item.rakuten.co.jp/a/1/", 1)
        self.assertTrue(doubled(build.rakuten_link(CFG, link)))                       # what would happen if the fetch kept the redirect as the page
        self.assertTrue(doubled(json.dumps({"u": build.rakuten_link(CFG, link)})))
        self.assertFalse(doubled(build.rakuten_link(CFG, "https://item.rakuten.co.jp/a/1/")))
        self.assertFalse(doubled(link))


if __name__ == "__main__":
    unittest.main()
