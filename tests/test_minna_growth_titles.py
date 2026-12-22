"""みんなのイラスト: titles and links added from Search Console (2026-12-23)."""
import unittest

from tests.test_minna_sitecache import shared_site


class GrowthTitles(unittest.TestCase):
    def read(self, *parts):
        out, _ = shared_site()
        return out.joinpath(*parts, "index.html").read_text(encoding="utf-8")

    def test_sheep_side_view_page_title_holds_the_searched_words(self):
        html = self.read("illust", "cool-sheep-pop-head")
        self.assertIn("<title>羊の横顔イラスト(右向き・ポップ) 無料・商用OK | ", html)
        self.assertIn("<h1>羊の横顔</h1>", html)

    def test_other_pictures_keep_the_usual_title(self):
        self.assertIn(" 無料・商用OKのイラスト | ", self.read("illust", "sheep-loose-bow"))

    def test_oseibo_set_leads_to_the_next_season(self):
        html = self.read("series", "oseibo-reijo-wa")
        for path in ("/special/nenga-2027/", "/guide/kantyu-mimai/"):
            self.assertIn(f'href="{path}"', html)


if __name__ == "__main__":
    unittest.main()
