"""A page with a じゃらんnet ad says at its top that it carries advertising (the programme's condition, 2026-12-01)."""
from __future__ import annotations

import unittest

from sites.kaidoki import hooks
from sites.kaidoki.redesign import affiliate


class JalanNotice(unittest.TestCase):
    def page(self, body: str) -> str:
        return f'<html><body><main id="main"><h1>x</h1>{body}</main></body></html>'

    def test_the_notice_is_first_in_main_on_a_page_with_the_ad(self):
        pid = affiliate.VC_PID["jalan"]
        for ad in (f'<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&amp;pid={pid}">a</a>',
                   '<script>x="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1' + "\\u0026" + f'pid={pid}"</script>'):
            out = hooks.add_jalan_notice({"a/index.html": self.page(ad)})["a/index.html"]
            self.assertIn('<main id="main">' + hooks.JALAN_NOTICE, out)
            self.assertEqual(hooks.add_jalan_notice({"a/index.html": out})["a/index.html"], out)

    def test_a_page_without_the_ad_is_left_alone(self):
        t = self.page("<p>じゃらんの話</p>")
        self.assertEqual(hooks.add_jalan_notice({"a/index.html": t})["a/index.html"], t)

    def test_an_ad_with_nowhere_for_the_notice_stops_the_build(self):
        with self.assertRaises(AssertionError):
            hooks.add_jalan_notice({"a.html": f"<a href='?pid={affiliate.VC_PID['jalan']}'>a</a>"})


if __name__ == "__main__":
    unittest.main()
