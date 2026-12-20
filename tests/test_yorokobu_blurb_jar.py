"""汁ものの容器の一言 (sites/yorokobu/blurb.py): 名前に「スープボトル」もある商品を、ただの「ボトル」と呼ばない (2026-12-20 の記事の画像の代替テキスト)。題は作った例。"""
import unittest

from sites.yorokobu import blurb


class JarWordTest(unittest.TestCase):
    def test_a_soup_jar_is_not_called_a_bottle(self):
        title = "テスト社 スープジャー フードポット 300ml 保温 弁当箱 洗いやすい スープボトル ランチジャー"
        self.assertEqual(blurb.blurb(title), "スープジャー(300ml)")

    def test_each_word_for_the_jar_is_known(self):
        for word in ("スープジャー", "フードポット", "フードジャー", "ランチジャー", "スープボトル"):
            self.assertEqual(blurb.find_kind(f"テスト社 {word} 400ml"), word)

    def test_a_bottle_stays_a_bottle(self):
        self.assertEqual(blurb.find_kind("テスト社 ステンレス ボトル 500ml"), "ボトル")

    def test_a_bag_that_holds_a_jar_is_still_a_bag(self):
        self.assertEqual(blurb.find_kind("テスト社 ランチバッグ 保冷 スープジャーも入る"), "バッグ")

    def test_a_pouch_for_a_jar_is_not_the_jar(self):
        self.assertEqual(blurb.find_kind("テスト社 スープジャーポーチ 保温"), "ポーチ")


if __name__ == "__main__":
    unittest.main()
