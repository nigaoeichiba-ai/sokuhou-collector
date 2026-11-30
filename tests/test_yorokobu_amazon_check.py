"""The fixes of the Amazon link check of 2026-11-30 (P2 to P5 and U3 of docs/office/AMAZON_LINK_CHECK_2026-11-30.md): each rule finds the shape it was written for."""
import json
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

from sites.yorokobu import amazonrank, build, content, dailypicks as dp, picksite
from tests.test_yorokobu_dataroom import inflated

FIX = Path(__file__).parent / "fixtures" / "yorokobu"
SITE = Path(__file__).resolve().parents[1] / "sites" / "yorokobu"
REAL = json.loads((SITE / "config.json").read_text(encoding="utf-8"))


def entry(care: str) -> dict:
    """A made-up Amazon entry: no real product."""
    return {"asin": "B000000000", "name": "テスト商品", "maker": "テスト社", "kind": "実用品", "headline": "テスト用の見出しを十二字より長く書きます",
            "summary": "テスト用の紹介文です。" * 7, "for": ["試験をする人", "確認をする人"], "good": "テスト用のよいところを書いた文です。" * 3,
            "care": care, "check": ["大きさ: 約10cm"], "scene": "試験の場面に", "mood": "practical-1", "verified": "2026-11-30"}


def stock_hits(care: str) -> list[str]:
    return [p for p in dp._entry_problems("2026-11-30", "amazon", "a1", entry(care), "") if "how the stock is" in p]


def review_voice_outside_rakuten(text: str) -> list[str]:
    """Sentences that speak of buyers' voices or ratings without saying they are Rakuten's."""
    plain = re.sub(r"<[^>]+>", "。", text)
    return [s for s in plain.split("。") if re.search("購入者の(声|評価)の|購入者の(声に|評価が)", s) and "楽天" not in s]


def price_named_amazon_buttons(html: str) -> list[str]:
    """Amazon search buttons whose words name a price although the search is not limited by price and the button does not say so."""
    links = re.findall(r'<a href="https://www\.amazon\.co\.jp/s\?[^"]*"[^>]*>([^<]*)</a>', html)
    return [t for t in links if "円" in t and "価格は絞り込まれません" not in t]


class StockTest(unittest.TestCase):
    def test_a_sentence_about_how_the_stock_is_is_refused(self):
        for text in ("在庫が少なめの表示なら早めに注文します。", "限定の品なので在庫が残る店は多くありません。", "在庫は日によって変わるので早めに確認します。",
                     "在庫: 少なくなっていることがあります。", "季節の品なので売り切れになることがあります。", "公式の案内では品薄とされています。", "残りわずかと表示されることがあります。"):
            self.assertTrue(stock_hits(text), text)

    def test_the_neutral_wording_passes(self):
        for text in ("在庫はAmazonのページで確認します。", "価格・在庫: 販売ページで確認します。", "注文の前に販売元と在庫を調べてから決めます。",
                     "残りの日数が長い品を選ぶと渡しやすくなります。", "商品薄型の箱なので持ち歩きやすい形です。"):
            self.assertEqual(stock_hits(text), [], text)


class ReviewVoiceTest(unittest.TestCase):
    def test_the_check_finds_the_old_sentence(self):
        self.assertTrue(review_voice_outside_rakuten("文章は商品ページの仕様、メーカーなどの公開情報、購入者の声の傾向を読んで、まとめたものです。"))
        self.assertTrue(review_voice_outside_rakuten("<li>購入者の評価が、一定の水準を満たしていること。</li>"))

    def test_the_selection_texts_name_rakuten_wherever_they_use_buyers_voices(self):
        self.assertEqual(review_voice_outside_rakuten(picksite.POLICY), [])
        self.assertIn("Amazonの商品の文章は商品ページの仕様とメーカーの公開情報がもとです", picksite.POLICY)


class PriceButtonTest(unittest.TestCase):
    def test_the_check_finds_the_old_button(self):
        old = '<a href="https://www.amazon.co.jp/s?k=a&amp;tag=b" target="_blank">3,000円以内の贈り物をAmazonで探す</a>'
        self.assertEqual(len(price_named_amazon_buttons(old)), 1)
        self.assertEqual(price_named_amazon_buttons(old.replace("3,000円以内の贈り物をAmazonで探す", "Amazonで贈り物を探す(価格は絞り込まれません)")), [])


class ImageNoteTest(unittest.TestCase):
    def test_a_ranking_row_says_on_the_picture_that_it_leads_to_amazon(self):
        e = {**entry("在庫はAmazonのページで確認します。"), "total": 80, "marks": [4]}
        html = amazonrank._row(REAL, [{"label": "項目", "note": "説明"}], e, 1)
        link = re.search(r'<div class="imgbox cmp-img">(<a .*?</a>)', html).group(1)
        self.assertIn(">イメージ画像・Amazonで見る</span>", link)
        self.assertIn("商品写真ではなく、贈る場面を表したイメージ。Amazonで見る", link)


class SitePagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        items = inflated()                                                   # enough products for the pages by price
        cfg = {**REAL, "contact_own": False, "contact_form_url": "https://example.com/form"}
        build.render_site(content.load(FIX), items, cfg, cls.out, release=True, today=date(2026, 10, 7))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        build.RANKING_ON = build.DATA_ON = build.PICKS_ON = False

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_the_privacy_page_explains_third_party_cookies_and_how_to_turn_them_off(self):
        html = self.read("privacy/index.html")
        part = html[html.index("<h2>アフィリエイトについて</h2>"):html.index("<h2>免責事項・著作権</h2>")]
        for words in ("Amazon", "第三者", "直接取得", "Cookie", "ブラウザの設定", "無効"):
            self.assertIn(words, part, words)

    def test_no_page_loads_adsense_the_privacy_page_names_no_service_it_does_not_use_and_ads_txt_stays(self):
        """Owner 2026-11-30: the AdSense tag comes off yorokobu, the same way as saichin, kuma and minna (D36)."""
        self.assertFalse(REAL["adsense_tag"])
        pages = list(self.out.rglob("*.html"))
        self.assertGreater(len(pages), 20)
        for p in pages:
            html = p.read_text(encoding="utf-8")
            self.assertNotIn("adsbygoogle", html, p)
            self.assertNotIn("pagead2", html, p)
        self.assertNotIn("AdSense", self.read("privacy/index.html"))
        self.assertIn("pub-2036800018741459", (self.out / "ads.txt").read_text(encoding="utf-8"))

    def test_no_amazon_button_names_a_price_it_does_not_filter_by(self):
        pages = list(self.out.glob("budget/*/index.html")) + list(self.out.glob("data/*/index.html"))
        self.assertTrue(list(self.out.glob("budget/*/index.html")))
        for p in pages:
            self.assertEqual(price_named_amazon_buttons(p.read_text(encoding="utf-8")), [], p.parent.name)
        budget = "".join(p.read_text(encoding="utf-8") for p in self.out.glob("budget/*/index.html"))
        self.assertIn(">Amazonで贈り物を探す(価格は絞り込まれません)</a>", budget)

    def test_the_policy_page_names_rakuten_wherever_it_uses_buyers_voices(self):
        self.assertEqual(review_voice_outside_rakuten(self.read("policy/index.html")), [])


if __name__ == "__main__":
    unittest.main()
