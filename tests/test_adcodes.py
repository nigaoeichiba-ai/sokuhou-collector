"""An A8 / AccessTrade / ValueCommerce ad is the obtained code, character for character (sokuhou/adcodes.py; owner 2026-12-01).  The codes here are made-up ones."""
from __future__ import annotations

import unittest

from sokuhou import adcodes, linkage

A8 = '<a href="https://px.a8.net/svt/ejp?a8mat=TEST01+AAAA" rel="nofollow">公式を見る</a><img border="0" width="1" height="1" src="https://www10.a8.net/0.gif?a8mat=TEST01+AAAA" alt="">'
VC = ('<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=2" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=1&pid=2" '
      'height="1" width="0" border="0">宿を探す</a>')
ROWS = [adcodes.entry_of(A8, "t-1", "acme"), adcodes.entry_of(VC, "t-2")]


class Original(unittest.TestCase):
    def test_the_obtained_codes_pass_with_a_pr_mark_outside(self):
        self.assertEqual(adcodes.problems(f"<p>{A8}（PR）</p><p>PR {VC}</p>", ROWS, held=()), [])

    def test_every_kind_of_change_is_found(self):
        for bad in (A8.replace('rel="nofollow"', 'rel="nofollow sponsored noopener"'), A8.replace('rel="nofollow"', 'rel="nofollow" target="_blank"'),
                    A8.replace("<a ", '<a class="btn" '), A8.replace("公式を見る", "公式ショップを見る"), A8[: A8.index("<img")],
                    A8.replace("</a><img", "</a>（PR）<img"), VC.replace("&", "&amp;"), VC.replace('width="0"', 'width="1"'),
                    '<a href="https://px.a8.net/svt/ejp?a8mat=NOORIG+BBBB" rel="nofollow">x</a>',
                    '<a href="https://h.accesstrade.net/sp/cc?rk=abc">x</a>',
                    "<script>var u='https://px.a8.net/svt/ejp?a8mat=NOORIG+BBBB'</script>",
                    '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=9&vc_url=https%3A%2F%2Fwww.nta.co.jp%2F">x</a>'):
            self.assertTrue(adcodes.problems(bad, ROWS, held=()), bad[:80])

    def test_yahoo_formula_links_are_not_judged(self):
        for ok in ('<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&amp;pid=9&amp;vc_url=https%3A%2F%2Fstore.shopping.yahoo.co.jp%2Fx%2F">x</a>',
                   '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=892757587">x</a>'):
            self.assertEqual(adcodes.problems(ok, ROWS, held=()), [], ok)

    def test_value_commerce_is_held_for_now(self):
        other = VC.replace("pid=2", "pid=9")                                          # an ad space with no registered original
        self.assertEqual(adcodes.problems(other, ROWS), [])
        self.assertTrue(adcodes.problems(VC.replace('width="0"', 'width="1"'), ROWS))   # one with an original is judged
        self.assertTrue(adcodes.problems(A8.replace("公式を見る", "x"), ROWS))

    def test_the_register_holds_hashes_only(self):
        for r in adcodes.load():
            self.assertEqual(sorted(set(r) - {"space_sha256", "sites", "added", "programme"}), ["advertiser", "id", "lead", "len", "sha256"])       # added / programme: written by sokuhou.adregister (a date and a name)
            self.assertTrue(set(r) <= {"id", "advertiser", "len", "lead", "sha256", "space_sha256", "sites", "added", "programme"}, "no key may hold a code or an address")
            self.assertRegex(r.get("added", "2000-01-01"), r"^\d{4}-\d{2}-\d{2}$")
            self.assertIn(r.get("programme", "valuecommerce"), ("valuecommerce", "accesstrade", "a8"))

    def test_a_link_is_asked_for_only_where_one_may_be_placed(self):
        self.assertTrue(linkage.link_wanted({"id": "rakuten", "via": "mall"}))
        self.assertTrue(linkage.link_wanted({"id": "his"}))                        # an obtained code is registered
        self.assertFalse(linkage.link_wanted({"id": "no-such-advertiser"}))
        self.assertTrue(linkage.link_wanted({"id": "nengajo-square"}, "minna"))     # the obtained code is for that site's medium only
        self.assertFalse(linkage.link_wanted({"id": "nengajo-square"}, "atomou"))


if __name__ == "__main__":
    unittest.main()
