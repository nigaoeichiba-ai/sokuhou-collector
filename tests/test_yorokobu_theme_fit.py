"""Weekly review 2026-10-26: a page of shoe CARE showed shoes (the idea's word 「靴」 / 「シューズ」 lets the shoes in), a page titled 'tools' for making matcha showed a sweet
(the idea is a matcha sweet; the title now says 道具と茶菓子)."""
import unittest

from sites.yorokobu import content, relevance


class ThemeFitTest(unittest.TestCase):
    themes = {t["slug"]: t for t in content.load()["themes"]}

    def test_the_shoe_care_page_lets_in_care_goods_and_not_shoes(self):
        must = [w for i in self.themes["shoe-first-week"]["ideas"] for w in i["must"]]
        self.assertNotIn("靴", must)
        self.assertNotIn("シューズ", must)
        brush = next(i for i in self.themes["shoe-first-week"]["ideas"] if i["label"] == "靴ブラシ")
        self.assertFalse(relevance.fits_idea("レディース スニーカー 靴 2色 通勤 シューズ", brush["must"]))
        self.assertTrue(relevance.fits_idea("馬毛 靴ブラシ 3点セット シューケア", brush["must"]))
        dry = next(i for i in self.themes["shoe-first-week"]["ideas"] if i["label"] == "乾燥材")
        self.assertFalse(relevance.fits_idea("ランニング シューズ 軽量", dry["must"]))
        self.assertTrue(relevance.fits_idea("靴用 乾燥剤 脱臭 繰り返し使える", dry["must"]))

    def test_the_matcha_page_names_the_sweet_in_its_title(self):
        t = self.themes["matcha-at-home-tools"]
        self.assertIn("茶菓子", t["title"])
        self.assertTrue(any("琥珀糖" in i["label"] or "琥珀糖" in i["must"] for i in t["ideas"]))

class MakingThemesTest(unittest.TestCase):
    """2026-11-02 (weekly review): a page about the TOOLS for making candles showed finished candles - the idea's words held the bare 「キャンドル」.  The same shape in the pizza,
    dumpling, cheese and soap-carving pages (frozen pizza, frozen dumplings, cheese itself, liquid soap, rhinestones as 「ストーン」)."""
    themes = {t["slug"]: t for t in content.load()["themes"]}

    def ideas(self, slug):
        return {i["label"]: i for i in self.themes[slug]["ideas"]}

    def fits(self, slug, label, title):
        i = self.ideas(slug)[label]
        return relevance.fits_idea(title, i["must"], i.get("not"))

    def test_no_candle_idea_takes_a_finished_candle(self):
        for label in self.ideas("candle-making-workspace"):
            self.assertNotIn("キャンドル", self.ideas("candle-making-workspace")[label]["must"], label)
            self.assertFalse(self.fits("candle-making-workspace", label, "ウッドウィック キャンドル アロマ 3個 ギフト 完成品"), label)
        self.assertTrue(self.fits("candle-making-workspace", "芯固定ホルダー", "キャンドル用 芯ホルダー 5.6mm"))
        self.assertTrue(self.fits("candle-making-workspace", "植物性ワックス", "ソイワックス 500g キャンドル作り"))
        self.assertFalse(self.fits("candle-making-workspace", "植物性ワックス", "ヘアワックス 80g スタイリング"))
        self.assertTrue(self.fits("candle-making-workspace", "シリコンモールド", "キャンドルモールド シリコン 6連"))

    def test_the_making_pages_take_the_tools_and_not_the_finished_food_or_goods(self):
        self.assertFalse(self.fits("home-pizza-table", "ピザ用粉", "冷凍ピザ 5枚 マルゲリータ 宅配"))
        self.assertTrue(self.fits("home-pizza-table", "ピザ用粉", "ピザ用粉 強力粉 1kg"))
        self.assertFalse(self.fits("home-pizza-table", "ピザストーン", "スワロフスキー ストーン 10mm ラインストーン"))
        self.assertTrue(self.fits("home-pizza-table", "ピザストーン", "ピザストーン 33cm 石窯プレート"))
        self.assertFalse(self.fits("dumpling-making-table", "皮の型抜き", "冷凍 餃子 20個 ギョーザ お取り寄せ"))
        self.assertTrue(self.fits("dumpling-making-table", "皮の型抜き", "餃子の皮 型抜き 9cm ステンレス"))
        self.assertFalse(self.fits("cheese-board-at-home", "チーズナイフ", "チーズ 詰め合わせ ギフトセット 5種"))
        self.assertTrue(self.fits("cheese-board-at-home", "チーズナイフ", "チーズナイフ 3本セット チーズカッター"))
        self.assertFalse(self.fits("soap-carving-table", "彫刻用石けん", "ハンドソープ 詰め替え 1600ml"))
        self.assertTrue(self.fits("soap-carving-table", "彫刻用石けん", "彫刻用石けん ソープカービング 6個"))


if __name__ == "__main__":
    unittest.main()


class CardPurposeMismatchTest(unittest.TestCase):
    """2026-12-04 (report desk): the coin page showed winter gloves, a photo mount and a photo album under 'gloves' and 'album', and the seed page showed a
    seasoning oil pot as the storage jar.  The cause was a bare 「手袋」「アルバム」「保存瓶」 in the idea's words.  Names below are made up for the check."""
    themes = {t["slug"]: t for t in content.load()["themes"]}

    def fits(self, slug, label, title):
        i = next(i for i in self.themes[slug]["ideas"] if i["label"] == label)
        return relevance.fits_idea(title, i["must"], i.get("not"))

    def test_the_coin_page_takes_handling_gloves_and_not_winter_or_sun_gloves(self):
        for bad in ["ファー付き 防寒 手袋 レディース 5本", "指なし UV 手袋 日焼け防止", "ボア ミトン 手袋 防寒", "ゴルフ 手袋 左手用"]:
            self.assertFalse(self.fits("coin-collecting-care", "収集用手袋", bad), bad)
        self.assertTrue(self.fits("coin-collecting-care", "収集用手袋", "コットン手袋 薄手 コイン 取り扱い用 10双"))

    def test_the_coin_page_takes_coin_albums_and_not_photo_albums_or_keyholders(self):
        for bad in ["L判 はがき フォトアルバム 200枚", "貼る 写真 台紙 アルバム", "2L 写真台紙 アルバム", "写真入り アクリル キーホルダー コイン型"]:
            self.assertFalse(self.fits("coin-collecting-care", "コインアルバム", bad), bad)
        self.assertTrue(self.fits("coin-collecting-care", "コインアルバム", "コインアルバム ポケット式 記念硬貨 収集"))

    def test_the_coin_page_takes_small_precise_scales_and_not_kitchen_or_coffee_scales(self):
        """2026-12-14: coffee drip scales and analog kitchen scales stood under 「精密はかり」; neither can weigh one coin."""
        for bad in ["コーヒースケール ドリップ タイマー付き 3kg", "アナログ キッチンスケール 500g レトロ はかり", "デジタルスケール キッチン 3kg 料理用", "体重計 はかり"]:
            self.assertFalse(self.fits("coin-collecting-care", "精密はかり", bad), bad)
        self.assertTrue(self.fits("coin-collecting-care", "精密はかり", "ポケットスケール 0.01g単位 200g 携帯型"))

    def test_the_seed_page_takes_light_blocking_jars_and_not_a_seasoning_pot(self):
        for bad in ["調味料 保存瓶 オイルポット 注ぎ口", "ガラス 保存瓶 密閉 醤油差し", "ガラス瓶 ドレッシング ボトル"]:
            self.assertFalse(self.fits("seed-saving-garden", "遮光保存瓶", bad), bad)
        self.assertTrue(self.fits("seed-saving-garden", "遮光保存瓶", "遮光瓶 茶色 ガラス 蓋付き 種子 保存"))

    def test_the_seed_page_takes_sieves_and_not_a_noodle_shop_or_a_flour_tin(self):
        for bad in ["倉敷名物 ぶっかけうどん お土産セット ふるいち 半生麺", "楽天限定 倉敷 ふるいちの本格冷凍生麺 うどん", "粉もの缶 小麦粉 パウダー缶 メッシュ フタ付き ふるい 粉振り"]:
            self.assertFalse(self.fits("seed-saving-garden", "種ふるい", bad), bad)
        self.assertTrue(self.fits("seed-saving-garden", "種ふるい", "栗原はるみ 粉ふるい兼用ストレーナー 17cm こし網"))
