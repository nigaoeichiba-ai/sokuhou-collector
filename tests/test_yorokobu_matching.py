"""A product shown for an idea has to be that kind of thing (weekly review 2026-11-30: a supplement under coin capsules, a hair remover under goggles, masks and udon under seeds)."""
import unittest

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


if __name__ == "__main__":
    unittest.main()
