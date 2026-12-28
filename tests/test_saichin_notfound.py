import unittest

from sites.saichin import build


class NotFoundPageTest(unittest.TestCase):
    def test_htaccess_points_unknown_urls_at_the_sites_own_page(self):
        self.assertIn("ErrorDocument 404 /404.html\n", build.HTACCESS)

    def test_the_line_is_the_one_apache_reads(self):
        self.assertNotIn("ErrorDocument 404 https://", build.HTACCESS)   # a full URL would answer 302, not 404


if __name__ == "__main__":
    unittest.main()
