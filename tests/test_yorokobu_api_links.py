"""yorokobu's Rakuten product links are the affiliateUrl the API gave, one character for one (owner, 2026-12-01).  Made-up URLs only."""
import html
import re
import unittest

from sites.yorokobu import build, compare, itemsserver, picksite
from sokuhou import rakuten

CFG = {"site_url": "https://yorokobu-present.com", "site_name": "x", "rakuten_affiliate_id": "OUR.ID", "amazon_tracking_id": None}
# the shapes the API answers with: with m= and rafcid (search), without m= (ranking)
SEARCH = ("https://hb.afl.rakuten.co.jp/hgc/g00aaaa1.bbbb2222.g00aaaa1.cccc3333/?pc=https%3A%2F%2Fitem.rakuten.co.jp%2Fdemo-shop%2Fdemo-item-a%2F"
          "&m=http%3A%2F%2Fm.rakuten.co.jp%2Fdemo-shop%2Fi%2F10000001%2F&rafcid=wsc_i_is_APP")
RANKING = "https://hb.afl.rakuten.co.jp/hgc/g00dddd4.eeee5555.g00dddd4.ffff6666/?pc=https%3A%2F%2Fitem.rakuten.co.jp%2Fdemo-shop%2Fdemo-item-b%2F&rafcid=wsc_i_ra_APP"


def item(aff: str | None, code: str = "demo-shop:1") -> dict:
    raw = {"itemName": "商品の名前のサンプル", "itemCode": code, "itemPrice": 2000, "itemUrl": aff or "https://item.rakuten.co.jp/demo-shop/demo-item-c/",
           "mediumImageUrls": ["https://thumbnail.image.rakuten.co.jp/@0_mall/demo-shop/a.jpg?_ex=128x128"], "availability": 1, "reviewCount": 20, "reviewAverage": "4.5",
           "shopName": "店", "shopCode": "demo-shop", "postageFlag": 0}
    if aff:
        raw["affiliateUrl"] = aff
    return rakuten.normalize(raw)


def product_hrefs(markup: str) -> list[str]:
    return [html.unescape(h) for h in re.findall(r'<a href="(https://hb\.afl\.rakuten\.co\.jp/[^"]*)"', markup)]


def changed(markup: str, given: str) -> list[str]:
    """The product links of a piece of a page that are not the URL the API gave."""
    return [h for h in product_hrefs(markup) if h != given]


class ApiLinkTest(unittest.TestCase):
    def setUp(self):
        build.SEEN.clear()
        build.LINKS.clear()

    def test_the_card_the_favourites_data_and_the_picks_use_the_url_as_given(self):
        for given in (SEARCH, RANKING):
            build.SEEN.clear()
            it = item(given)
            card = build.item_card(CFG, it)
            self.assertEqual(len(product_hrefs(card)), 2)                       # the picture and the button
            self.assertEqual(changed(card, given), [])
            self.assertEqual(build.SEEN[it["code"]]["u"], given)                # what api/items.php gives out
            self.assertEqual(build.item_href(CFG, it), given)

    def test_an_added_removed_or_rebuilt_parameter_is_found(self):
        for bad in (RANKING + "&m=x", SEARCH.replace("&rafcid=wsc_i_is_APP", ""), build.rakuten_link(CFG, "https://item.rakuten.co.jp/demo-shop/demo-item-a/")):
            self.assertTrue(changed(f'<a href="{html.escape(bad)}">x</a>', SEARCH if "demo-item-a" in bad else RANKING), bad)

    def test_the_pick_card_uses_it_too(self):
        e = {"code": "demo-shop:1", "kind": "実用品", "scene": "朝の時間に", "headline": "見出しの文", "summary": "まとめの文", "good": "よい点の文", "care": "気になる点の文",
             "check": ["確認の文"], "for": ["家族"]}
        card = picksite.rakuten_card(CFG, {"daily_items": {"demo-shop:1": item(SEARCH)}, "fetched_label": "12月1日"}, e, "r1", 1)
        self.assertEqual(len(product_hrefs(card)), 2)
        self.assertEqual(changed(card, SEARCH), [])

    def test_a_product_without_one_keeps_the_earlier_link_and_is_counted(self):
        it = item(None, "demo-shop:2")
        self.assertEqual(build.item_href(CFG, it), build.rakuten_link(CFG, it["url"]))
        build.item_href(CFG, item(SEARCH))
        build.item_href(CFG, item(SEARCH))                                      # the same product twice counts once
        self.assertEqual(build.link_report(), "rakuten product links: 1 products with the API's affiliateUrl as it is, 1 without one (the earlier link)")
        self.assertNotIn("http", build.link_report())

    def test_a_link_as_long_as_the_apis_is_taken_back_by_the_gacha(self):
        long = SEARCH + "x" * 300                                               # longer than the former limit of 400
        rows = [[0, 0, "a", 2000, "i", long, 1, 40], [0, 0, "b", 2000, "i", "other", 1, 40]]
        db = {"gacha": {"pair": {"p": {"tiers": {"t": rows}}}, "order": ["t"]}}
        for _ in range(20):
            self.assertEqual(itemsserver.answer({"pk": "p", "t": "t", "x": long}, db)[1]["rows"][0][5], "other")
        php = itemsserver.items_php(CFG)
        self.assertIn(f"strlen($x) <= {itemsserver.MAX_LINK}", php)
        self.assertNotIn("__MAX_LINK__", php)


if __name__ == "__main__":
    unittest.main()
