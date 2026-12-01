"""saichin: an A8 link is published only as the code obtained from A8, with nothing added or taken away (owner 2026-12-01).  Checked on the built site."""
import unittest

from sokuhou import adcodes
from tests.test_saichin_pages import SiteFixture


class AffiliateLinksTest(SiteFixture):
    def test_every_ad_is_an_obtained_code(self):
        bad = {r: b for r in self.files if r.endswith(".html") for b in [adcodes.problems(self.read(r))] if b}
        self.assertEqual(bad, {})

    def test_a_changed_code_on_a_page_is_found(self):
        page = self.read("index.html") + '<a href="https://px.a8.net/svt/ejp?a8mat=X" rel="nofollow sponsored noopener" target="_blank">x</a>'
        self.assertTrue(adcodes.problems(page))


if __name__ == "__main__":
    unittest.main()
