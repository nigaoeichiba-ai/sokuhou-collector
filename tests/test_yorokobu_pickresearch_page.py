"""pickresearch page: the values of a shop's table must come out with their labels (2026-12-12: they were dropped, and an assortment was written up as a single item)."""
import unittest

from sites.yorokobu import pickresearch as pr

# the shape that lost the values: label and value end up on different lines (cells with <p>, <br>, a table inside a cell)
PAGE = """<table>
<tr><th><p>内容量</p></th><td><p>・バームクーヘン 1個<br>・焼き菓子 6個<br>・紅茶 2袋</p></td></tr>
<tr><th><div>賞味期限</div></th><td><div>製造日より120日</div></td></tr>
<tr><th><p>アレルギー</p></th><td><table><tr><td>えび</td></tr><tr><td>小麦</td></tr></table></td></tr>
<tr><th>セット内容</th><td>タオル2枚</td></tr>
<tr><th><p>商品説明</p></th><td><p>毎日の暮らしに。</p></td></tr>
</table>"""


class KeyLines(unittest.TestCase):
    def setUp(self):
        self.text = pr.visible_text(PAGE)
        self.out = "\n".join(pr.key_lines(self.text))

    def test_the_shape_that_failed_is_reproduced(self):
        old = "\n".join(l for l in self.text.splitlines() if pr.KEY_LINES.search(l))     # the old filter: only the lines with a key word
        self.assertIn("内容量", old)
        for value in ("バームクーヘン", "120日", "小麦"):
            self.assertNotIn(value, old)

    def test_values_come_with_their_labels(self):
        for value in ("バームクーヘン 1個", "焼き菓子 6個", "紅茶 2袋", "製造日より120日", "えび", "小麦", "タオル2枚"):
            self.assertIn(value, self.out)

    def test_a_value_stops_at_the_next_label(self):
        line = next(l for l in pr.key_lines(self.text) if l.startswith("内容量"))
        self.assertNotIn("120日", line)
        allergy = next(l for l in pr.key_lines(self.text) if l.startswith("アレルギー"))
        self.assertNotIn("タオル", allergy)

    def test_list_lines_under_a_label_with_a_value(self):
        out = pr.key_lines("内容量 クッキー 10枚\nマドレーヌ 4個\n当店は創業以来の店です")
        self.assertEqual(out, ["内容量 クッキー 10枚 / マドレーヌ 4個"])

    def test_clip_says_that_there_is_more(self):
        self.assertIn("続きは保存した本文", pr.clip("a" * 20, limit=10))
        self.assertEqual(pr.clip("abc"), "abc")


if __name__ == "__main__":
    unittest.main()
