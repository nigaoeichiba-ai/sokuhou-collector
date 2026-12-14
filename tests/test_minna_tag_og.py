"""Share images for the most used keyword pages."""
import re
import unittest

from sites.minna import build
from tests.test_minna_sitecache import shared_site


class TagShareImage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out, cls.files = shared_site()

    def test_one_picture_per_set(self):
        its = [{"series": "a", "id": 1}, {"series": "a", "id": 2}, {"series": "b", "id": 3}, {"series": "c", "id": 4}, {"series": "d", "id": 5}, {"series": "e", "id": 6}]
        self.assertEqual([i["id"] for i in build.tag_og_items(its)], [1, 3, 4, 5])

    def test_the_top_keywords_point_at_their_own_image_and_the_image_is_there(self):
        items, _ = build.load_data()
        tags = build.tag_list(items)
        for tag in (tags[0], tags[build.TAG_OG_TOP - 1]):
            html = (self.out / build.tag_url(tag).strip("/") / "index.html").read_text(encoding="utf-8")
            self.assertRegex(html, rf'<meta property="og:image" content="[^"]*/{re.escape(build.tag_og_path(tag))}"')
            self.assertEqual((self.out / build.tag_og_path(tag)).read_bytes()[8:12], b"WEBP")

    def test_the_breadcrumb_goes_back_to_the_keyword_list(self):
        items, _ = build.load_data()
        html = (self.out / build.tag_url(build.tag_list(items)[0]).strip("/") / "index.html").read_text(encoding="utf-8")
        crumbs = re.search(r'<nav class="crumbs".*?</nav>', html, re.S)
        self.assertIn('href="/tag/"', crumbs.group(0) if crumbs else "")

    def test_the_other_keywords_keep_the_site_image(self):
        items, _ = build.load_data()
        tag = build.tag_list(items)[build.TAG_OG_TOP]
        html = (self.out / build.tag_url(tag).strip("/") / "index.html").read_text(encoding="utf-8")
        self.assertIn("/assets/img/og.webp", html)
        self.assertFalse((self.out / build.tag_og_path(tag)).exists())


if __name__ == "__main__":
    unittest.main()
