"""みんなのイラスト: 楽天モーションウィジェット(2026-11-22)。全ページに共通の位置で入り、絵・ダウンロード・埋め込みの邪魔をしない。"""
import re
import unittest
from pathlib import Path

from sites.minna import rakutenwidget as rw
from sokuhou.rakutenwidget import CODES, TALL, WIDE
from tests.test_rakutenwidget import code_problems

ILLUST = """<nav class="crumbs">x</nav>
<div class="illust"><div class="pic"><img src="a.webp" alt="a"></div><div class="info"><h1>T</h1><p class="lead">L</p>
<p class="dl"><a class="btn" href="/files/a.png" download>PNG</a></p>
<details class="embed"><textarea>&lt;a&gt;</textarea></details>
<aside class="licence-box">free</aside></div></div>
<nav class="prevnext">p</nav>
<section><h2>1</h2></section><section><h2>2</h2></section><section><h2>3</h2></section><section><h2>4</h2></section>
<section><h2>5</h2></section><section><h2>6</h2></section><section><h2>related</h2></section>
<div class="share">s</div>
<script type="application/ld+json">{"a":1}</script>"""


def page(inner):
    return f'<!doctype html><html><body><main class="wrap">{inner}</main><footer>f</footer></body></html>'


class Widget(unittest.TestCase):
    def test_three_widgets_outside_every_block(self):
        out = rw.add_widgets(page(ILLUST))
        self.assertEqual(out.count('class="rk-ad"'), 3)
        self.assertEqual(out.count("rakuten_widget.js"), 3)
        self.assertEqual(out.count(WIDE) + out.count(TALL), 3)
        self.assertEqual(code_problems(out), [])
        self.assertEqual(out.count("<b>PR</b>"), 3)
        illust = re.search(r'<div class="illust">.*?</div></div>\n', out, re.S).group(0)
        self.assertNotIn("rk-ad", illust)                                  # not between the picture, the download button and the embed code
        self.assertLess(out.index("rk-ad"), out.index('class="prevnext"'))   # first one right after the answer
        self.assertLess(out.rindex("rk-ad"), out.index("<h2>related</h2>"))  # last one before the related section
        self.assertLess(out.rindex("rk-ad"), out.index('class="share"'))

    def test_short_page_gets_only_what_fits(self):
        out = rw.add_widgets(page('<h1>t</h1><p class="lead">l</p><ul><li>a</li></ul>'))
        self.assertEqual(out.count('class="rk-ad"'), 1)
        self.assertLess(out.index("rk-ad"), out.index("<ul>"))

    def test_idempotent_and_skips_pages_without_main(self):
        once = rw.add_widgets(page(ILLUST))
        self.assertEqual(rw.add_widgets(once), once)
        self.assertEqual(rw.add_widgets("<html><body>x</body></html>"), "<html><body>x</body></html>")

    def test_the_code_is_the_one_given_and_nothing_else_is_stored(self):
        b = rw.widget_block(0)
        self.assertEqual(sum(b.count(c) for c in CODES), 1)
        self.assertEqual(b.count("<script"), 2)
        self.assertNotIn("<a ", b)                                                  # no text link of ours in the part
        self.assertTrue(code_problems(b.replace("728x200", "468x160")))             # a resized code is found

    def test_the_box_is_not_clipped_or_scaled(self):
        css = (Path(__file__).resolve().parents[1] / "sites/minna/assets/style.css").read_text(encoding="utf-8")
        self.assertIn(".rk-box { width: 300px; min-height: 250px; margin-left: calc(50% - 150px); }", css)

    def test_add_to_pages_skips_404_and_non_html(self):
        pages = {"index.html": page(ILLUST), "404.html": page(ILLUST), "a.png": b"x", "sitemap.xml": "<x/>"}
        self.assertEqual(rw.add_to_pages(pages), 1)
        self.assertNotIn("rk-ad", pages["404.html"])

    def test_inline_script_text_does_not_confuse_the_block_finder(self):
        out = rw.add_widgets(page('<h1>t</h1><script>var a="</div><section>";</script><section><h2>x</h2></section><section><h2>y</h2></section>'))
        self.assertGreaterEqual(out.count('class="rk-ad"'), 1)


if __name__ == "__main__":
    unittest.main()
