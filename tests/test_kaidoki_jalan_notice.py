"""A page with a じゃらんnet ad says at its top that it carries advertising (the programme's condition, 2026-12-01)."""
from __future__ import annotations

import unittest

from sites.kaidoki import hooks
from sites.kaidoki.redesign import affiliate


class JalanNotice(unittest.TestCase):
    def page(self, body: str) -> str:
        return f'<html><body><main id="main"><h1>x</h1>{body}</main></body></html>'

    def test_no_top_line_any_more(self):      # owner 2026-12-04: deleted; the one notice is at the foot of every page
        pid = affiliate.VC_PID["jalan"]
        t = self.page(f'<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&amp;pid={pid}">a</a>')
        self.assertEqual(hooks.add_jalan_notice({"a/index.html": t})["a/index.html"], t)

    def test_a_page_without_the_ad_is_left_alone(self):
        t = self.page("<p>じゃらんの話</p>")
        self.assertEqual(hooks.add_jalan_notice({"a/index.html": t})["a/index.html"], t)


if __name__ == "__main__":
    unittest.main()
