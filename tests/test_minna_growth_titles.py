"""みんなのイラスト: titles and links added from Search Console (2026-12-23)."""
import unittest

from sites.minna import build
from sokuhou import rakutenlinks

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

    def test_sheep_side_view_page_offers_the_new_year_printing_box(self):
        cfg = {"site_url": "https://minna-no-illust.com", "rakuten_affiliate_id": "aaaa.bbbb.cccc.dddd", "rakuten_tracking_id": "minna"}   # the shared build has no ids
        html = build.series_pr_box(cfg, "cool-sheep-pop")
        self.assertIn("年賀状を自分で刷る", html)
        self.assertEqual(rakutenlinks.problems(html), [])

    def test_oseibo_set_leads_to_the_next_season(self):
        html = self.read("series", "oseibo-reijo-wa")
        for path in ("/special/nenga-2027/", "/guide/kantyu-mimai/"):
            self.assertIn(f'href="{path}"', html)

    def test_lineart_page_holds_the_searched_words(self):
        html = self.read("touch", "lineart")
        self.assertIn("<title>フリー線画・ぬりえのイラスト 無料・商用OK | ", html)
        self.assertIn("<h1>フリー線画・ぬりえのイラスト</h1>", html)
        self.assertIn("<h1>和風・和柄のイラスト</h1>", self.read("touch", "wa"))

    def test_izakaya_set_holds_the_word_menu(self):
        html = self.read("series", "izakaya-retro-menu")
        self.assertIn("<title>居酒屋メニューの料理イラスト 無料・商用OKの12点", html)
        self.assertIn("<h1>居酒屋メニューの料理イラスト(定番12点)</h1>", html)

    def test_coming_of_age_frame_and_card_guide_link_each_other(self):
        self.assertIn('href="/guide/seijin-iwai-message-card/"', self.read("illust", "frames-newyear-school-wa-seijin"))
        self.assertIn('href="/illust/frames-newyear-school-wa-seijin/"', self.read("guide", "seijin-iwai-message-card"))
        self.assertNotIn("成人式のメッセージカード例文</a>にまとめて", self.read("illust", "frames-newyear-school-wa-shogatsu"))


if __name__ == "__main__":
    unittest.main()
