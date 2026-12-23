"""adgate: a plain link to Yahoo! Shopping / LOHACO / PayPay Mall (not through ValueCommerce) is found.  SHADOW at first: counted, never refused (adgate.YAHOO_DIRECT_STOPS)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokuhou import adgate  # noqa: E402

CTX = lambda: adgate.Ctx(amazon_ids=frozenset({"test-22"}))
# the 2026-12-22 case (yorokobu /compare/baked-sweets/, the LOHACO card): the picture and the "Yahoo!ショッピングで見る" link were plain lohaco.yahoo.co.jp links
BAD = ('<div class="card"><a href="https://lohaco.yahoo.co.jp/store/h-lohaco/item/abc/"><img src="/i/x.jpg" alt="焼き菓子"></a>'
       '<a class="btn" href="https://lohaco.yahoo.co.jp/store/h-lohaco/item/abc/?x=1&amp;y=2" rel="nofollow sponsored">Yahoo!ショッピングで見る</a></div>')
VIA_VC = ('<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&amp;pid=9&amp;vc_url=https%3A%2F%2Flohaco.yahoo.co.jp%2Fstore%2Fh-lohaco%2Fitem%2Fabc%2F" rel="nofollow sponsored">LOHACO</a>'
          '<a href="https://ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=9&vc_url=https://shopping.yahoo.co.jp/search?p=x">Yahoo!</a>')


def page(body):
    return f"<!doctype html>\n<html><body>\n{body}\n</body></html>\n"


class YahooDirect(unittest.TestCase):
    def test_2026_12_22_case_is_found(self):
        self.assertEqual(adgate.yahoo_direct_links(page(BAD)), [3, 3])

    def test_via_valuecommerce_is_not_found(self):
        self.assertEqual(adgate.yahoo_direct_links(page(VIA_VC)), [])

    def test_hosts(self):
        for url, n in (("https://shopping.yahoo.co.jp/search?p=a", 1), ("https://store.shopping.yahoo.co.jp/s/", 1), ("https://paypaymall.yahoo.co.jp/x", 1),
                       ("https://www.yahoo.co.jp/", 0), ("https://news.yahoo.co.jp/", 0), ("https://example.com/?u=https://lohaco.yahoo.co.jp/", 0)):
            self.assertEqual(len(adgate.yahoo_direct_links(f'<a href="{url}">x</a>')), n, url)
        self.assertEqual(adgate.yahoo_direct_links('<img src="https://lohaco.yahoo.co.jp/a.jpg"><p>https://lohaco.yahoo.co.jp/</p>'), [])

    def test_shadow_counts_but_does_not_refuse(self):
        ctx = CTX()
        problems, _ = adgate.judge(page(BAD), "compare/baked-sweets/index.html", ctx)
        self.assertEqual(problems, [])
        self.assertEqual(ctx.yahoo_direct, ["compare/baked-sweets/index.html:3"] * 2)
        ok = CTX()
        adgate.judge(page(VIA_VC), "p.html", ok)
        self.assertEqual(ok.yahoo_direct, [])

    def test_report_shows_shadow(self):
        out = adgate.report("x", [], {"files": 1, "originals": 0, "yahoo_direct": ["a.html:4"]})
        self.assertIn("SHADOW", out)
        self.assertIn("a.html:4", out)

    def test_switch_makes_it_refuse(self):
        with mock.patch.object(adgate, "YAHOO_DIRECT_STOPS", True):
            problems, _ = adgate.judge(page(BAD), "p.html", CTX())
        self.assertEqual([p.kind for p in problems], ["yahoo-direct"] * 2)
        with mock.patch.object(adgate, "YAHOO_DIRECT_STOPS", True):
            self.assertEqual(adgate.judge(page(VIA_VC), "p.html", CTX())[0], [])


if __name__ == "__main__":
    unittest.main()
