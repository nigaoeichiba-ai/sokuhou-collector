"""A product shown for an idea has to be that kind of thing (weekly review 2026-11-30: a supplement under coin capsules, a hair remover under goggles, masks and udon under seeds)."""
import unittest
from pathlib import Path

from sites.yorokobu import relevance as R

SEEDS = ["種", "採種", "保存袋", "封筒"]


class WeakWordTest(unittest.TestCase):
    def test_a_generic_word_next_to_a_naming_word_does_not_match_alone(self):
        self.assertFalse(R.fits_idea("ビタミン サプリ ソフトカプセル 30日分", ["カプセル", "コインケース"]))
        self.assertFalse(R.fits_idea("木製 まな板", ["木製", "書類ボックス"]))
        self.assertTrue(R.fits_idea("コインカプセル 40mm コインケース", ["カプセル", "コインケース"]))
        self.assertTrue(R.fits_idea("木製 書類ボックス A4", ["木製", "書類ボックス"]))
        self.assertTrue(R.fits_idea("木製 置物", ["木製"]))                    # a list made only of such words keeps them

    def test_something_that_only_comes_with_the_product_is_not_the_product(self):
        goggles = ["保護眼鏡", "ゴーグル", "側面保護"]
        self.assertFalse(R.fits_idea("家庭用脱毛器 光美容器 保護ゴーグル付き", goggles))
        self.assertFalse(R.fits_idea("光美容器 ゴーグル付属", goggles))
        self.assertTrue(R.fits_idea("側面保護 ゴーグル 曇り止め", goggles))

    def test_a_one_letter_word_inside_a_longer_word_does_not_match(self):
        self.assertFalse(R.fits_idea("使い捨てマスク 3種 アソート", SEEDS))
        self.assertFalse(R.fits_idea("讃岐うどん 選べる2種 お試し", SEEDS))
        self.assertFalse(R.fits_idea("サバ缶詰 詰め合わせ", ["缶"]))
        self.assertFalse(R.fits_idea("肉厚タオル", ["肉"]))
        self.assertFalse(R.fits_idea("花柄ハンカチ", ["花"]))
        self.assertTrue(R.fits_idea("ハーブの種 バジル", SEEDS))
        self.assertTrue(R.fits_idea("種子 保存袋 クラフト", SEEDS))

    def test_a_name_of_the_thing_that_contains_the_letter_still_matches(self):
        for name, word in (("山梨県産 白桃 2kg", "桃"), ("有田焼 小皿 5枚", "皿"), ("夫婦箸 名入れ", "箸"), ("信楽焼 花瓶", "瓶"), ("日傘 晴雨兼用", "傘")):
            self.assertTrue(R.fits_idea(name, [word]), name)


class ThemeStrictTest(unittest.TestCase):
    """Theme pages (2026-11-30): a one-letter word or a general word ALONE is not a match; made-up titles shaped like the wrong products that were shown."""

    def strict(self, title, must):
        return R.fits_idea(title, must, strict=True)

    def test_a_general_word_alone_takes_nothing(self):
        for title, must in (("マネークリップ チタン 財布", ["クリップ"]), ("豚毛 パドルブラシ ヘアブラシ", ["ブラシ"]), ("美容クリーム 乾燥 保湿", ["乾燥", "除湿"]),
                            ("特大むきえび 楽天カードでポイント", ["レシピカード", "カード", "料理"]), ("収納棚 シンク下 伸縮", ["仕切り", "伸縮"]), ("iPad ケース 11インチ", ["ケース", "収納"])):
            self.assertTrue(R.fits_idea(title, must), title)                      # the rule of the other pages lets it in
            self.assertFalse(self.strict(title, must), title)

    def test_a_one_letter_word_alone_takes_nothing(self):
        for title, must in (("国産 焼き 鳥 20本", ["鳥", "小鳥"]), ("クッキー 缶 詰め合わせ", ["缶", "缶切り"]), ("二つ折り財布 本革", ["革", "カードケース"]), ("名入れ 箸置き 桐 収納", ["桐", "小物箱"])):
            self.assertFalse(self.strict(title, must), title)

    def test_a_naming_word_still_matches_beside_general_ones(self):
        self.assertTrue(self.strict("和装 着物クリップ 4本", ["クリップ", "着物クリップ"]))
        self.assertTrue(self.strict("靴ブラシ 馬毛", ["靴ブラシ", "ブラシ"]))
        self.assertTrue(self.strict("缶切り ステンレス", ["缶", "缶切り"]))
        self.assertTrue(self.strict("山梨県産 白桃 2kg", ["桃"]))                      # a known longer name of the one-letter word
        self.assertFalse(self.strict("牛革 本革 キーホルダー", ["革"]))                  # but a material's name is not a thing

    def test_words_of_a_theme_list_that_say_nothing_by_themselves(self):
        for w in ("缶", "革", "クリップ", "ケース", "スタンド", "木製", "収納"):
            self.assertTrue(R.is_weak_theme_word(w), w)
        for w in ("靴ブラシ", "着物クリップ", "万年筆"):
            self.assertFalse(R.is_weak_theme_word(w), w)

    def test_the_build_uses_the_strict_rule_on_theme_pages_only(self):
        from sites.yorokobu import build, content as ct
        c = ct.load(Path(__file__).parent / "fixtures" / "yorokobu")
        item = {"code": "s:1", "name": "マネークリップ チタン", "available": True, "reviews": 500, "rating": 4.6, "price": 3000, "shop_code": "s"}
        pair = ct.pair_key(c["pairs"][0])
        c = {**c, "themes": [{"slug": "t", "key": "theme-t", "ideas": [{"label": "留め具", "must": ["クリップ"]}]}]}
        data = {"ideas": [{"label": "留め具", "type": "実用品", "must": ["クリップ"], "items": [item]}], "tiers": {}}
        pairs = {pair: {**data, "ideas": [{**data["ideas"][0], "label": "別の名", "must": ["クリップ"]}]}, ct.pair_key(c["themes"][0]): data}
        c["pairs"] = [{**c["pairs"][0], "ideas": [{"label": "別の名", "must": ["クリップ"]}]}] + c["pairs"][1:]
        d = build.prepare(c, {"pairs": pairs, "fetched_at": None}, {"site_name": "x", "site_url": "https://example.com"})
        self.assertEqual(d["pairs"]["theme-t"]["ideas"][0]["items"], [])
        self.assertEqual(len(d["pairs"][pair]["ideas"][0]["items"]), 1)

    def test_a_theme_page_the_rule_empties_is_searched_again(self):
        from sites.yorokobu import items_fresh
        page = {"ideas": [{"must": ["クリップ", "着物クリップ"]}]}
        wrong = [{"code": f"s:{n}", "name": "マネークリップ"} for n in range(4)]
        right = [{"code": f"r:{n}", "name": "着物クリップ"} for n in range(3)]
        self.assertTrue(items_fresh.thin_by_rule(page, {"ideas": [{"items": wrong}]}))
        self.assertFalse(items_fresh.thin_by_rule(page, {"ideas": [{"items": wrong + right}]}))


if __name__ == "__main__":
    unittest.main()
