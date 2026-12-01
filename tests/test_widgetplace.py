"""The common places of the Rakuten widgets for the sites whose HTML is made elsewhere (sokuhou/widgetplace.py; kurashi, shiken, moneyinfo; owner 2026-12-02):
the tall and the wide code of the widget screen, as they are, BETWEEN the blocks of the page's content (never inside a heading wrapper, a table of contents or a block that a
script draws again), at most 3, never hidden, PR above each."""
from __future__ import annotations

import re
import unittest

from sokuhou import widgetplace as wp
from sokuhou.rakutenwidget import CODES, TALL, WIDE
from tests.test_rakutenwidget import code_problems

SECTIONS = "".join(f'<section id="s{i}"><header class="h"><h2>節{i}</h2></header><p>本文{i}</p></section>' for i in range(8))
ARTICLE = ('<html><body><main><nav class="crumbs"><a href="/">top</a></nav><article><h1>題</h1><p class="lead">答え</p><nav class="toc"><h2>目次</h2><ol><li>a</li></ol></nav>'
           + SECTIONS + '<section class="related"><h2>関連するページ</h2><ul></ul></section></article></main></body></html>')
SCRIPT_PAGE = ('<html><body><main><div hidden id="home-page"></div><section hidden id="guide-page"></section>'
               '<article id="exam-page"><h1>題</h1><section><h2>日程</h2></section></article></main></body></html>')


def parent_of_widgets(t: str) -> set[str]:
    """The tags of the elements the widgets sit directly in."""
    out = set()
    for m in re.finditer(r'<aside class="rk-ad"', t):
        stack = []
        for tag in re.finditer(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>", re.sub(r"<(script|style).*?</\1>", "", t[:m.start()], flags=re.S)):
            if tag.group(3) or tag.group(2).lower() in ("br", "img", "meta", "link", "hr", "input"):
                continue
            if tag.group(1):
                if stack:
                    stack.pop()
            else:
                stack.append(tag.group(2).lower())
        out.add(stack[-1] if stack else "")
    return out


class Places(unittest.TestCase):
    def test_a_long_page_gets_wide_tall_wide_between_blocks(self):
        t = wp.add_widgets(ARTICLE)
        self.assertEqual((t.count(WIDE), t.count(TALL)), (2, 1))
        self.assertLess(t.index(WIDE), t.index(TALL))
        self.assertLess(t.index('class="rk-ad"'), t.index('<section id="s0">') + 1)               # in the first answer's place (after the lead and the toc)
        self.assertEqual(code_problems(t), [])                                                    # every trace is an obtained code, whole
        self.assertEqual(len(re.findall(r'<p class="rk-pr"[^>]*>PR</p>', t)), 3)

    def test_a_widget_is_never_inside_a_heading_wrapper_or_a_table_of_contents(self):
        t = wp.add_widgets(ARTICLE)
        self.assertEqual(parent_of_widgets(t), {"article"})                                       # siblings of the page's blocks, nothing deeper
        self.assertNotIn("<header class=\"h\"><aside", t)
        self.assertNotRegex(t, r"<nav class=\"toc\"><aside")

    def test_nothing_is_hidden_and_a_page_is_done_once(self):
        t = wp.add_widgets(ARTICLE)
        self.assertNotRegex(t, r"display:\s*none|visibility|position:\s*(fixed|sticky)|popup")
        self.assertEqual(wp.add_widgets(t), t)

    def test_a_block_that_a_script_draws_again_is_never_entered(self):
        t = wp.add_widgets(SCRIPT_PAGE)
        self.assertEqual((t.count(WIDE), t.count(TALL)), (1, 1))
        self.assertGreater(t.index('class="rk-ad"'), t.index("</article>"))                       # beside the article, after it: the script cannot wipe them
        self.assertEqual(parent_of_widgets(t), {"main"})

    def test_self_closing_tags_do_not_break_the_blocks(self):
        page = ARTICLE.replace("<h1>題</h1>", '<h1>題</h1><svg><path d="M0 0"/></svg>')
        self.assertEqual(wp.add_widgets(page).count('class="rk-ad"'), 3)

    def test_a_page_without_main_gets_none_and_legal_pages_none(self):
        self.assertEqual(wp.add_widgets("<html><body><p>x</p></body></html>"), "<html><body><p>x</p></body></html>")
        pages = {"about/index.html": ARTICLE, "privacy/index.html": ARTICLE, "contact/index.html": ARTICLE, "404.html": ARTICLE, "exams/a/index.html": ARTICLE}
        self.assertEqual(wp.add_to_pages(pages), 1)
        self.assertEqual([k for k, v in pages.items() if "rk-ad" in v], ["exams/a/index.html"])

    def test_the_ranking_codes_are_used_where_asked_and_only_there(self):
        import tempfile
        from pathlib import Path
        from sokuhou.rakutenwidget import TALL_RANKING, WIDE_RANKING
        with tempfile.TemporaryDirectory() as td:
            for rel in ("exams/a/index.html", "guides/b/index.html"):
                f = Path(td) / rel
                f.parent.mkdir(parents=True)
                f.write_text(ARTICLE, encoding="utf-8")
            self.assertEqual(wp.add_to_folder(td, ranking_under=("exams/",)), 2)
            exam = (Path(td) / "exams/a/index.html").read_text(encoding="utf-8")
            guide = (Path(td) / "guides/b/index.html").read_text(encoding="utf-8")
        self.assertEqual((exam.count(WIDE_RANKING), exam.count(TALL_RANKING), exam.count(WIDE), exam.count(TALL)), (2, 1, 0, 0))
        self.assertEqual((guide.count(WIDE), guide.count(TALL), guide.count(WIDE_RANKING)), (2, 1, 0))
        self.assertEqual(code_problems(exam) + code_problems(guide), [])

    def test_a_resized_code_is_caught(self):
        t = wp.add_widgets(ARTICLE)
        self.assertTrue(code_problems(t.replace("728x200", "468x160")))
        self.assertEqual(sum(t.count(c) for c in CODES), 3)


if __name__ == "__main__":
    unittest.main()
