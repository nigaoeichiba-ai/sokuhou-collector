"""trend: the A8 advertiser 年賀状スクエア named in a category table cell (the 3-line summary of the 年賀状早割 article) gets its ad there - the obtained code as it is
(2026-12-01: the name is no longer wrapped in a link of our own words), after the cell's text with the PR mark, once per page."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

from sokuhou import adcodes

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "sites" / "trend"
sys.path.insert(0, str(SITE))
spec = importlib.util.spec_from_file_location("trend_hooks_nengajo", SITE / "hooks.py")
hooks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hooks)


class CatNengajoLink(unittest.TestCase):
    def test_the_first_named_cell_gets_the_obtained_code_once(self):
        html = "<table><tr><td>年賀状スクエアの49％OFF</td><td>年賀状スクエアの別の話</td></tr></table>"
        out = hooks.link_nengajo_in_cells(html)
        self.assertEqual(out.count(hooks.NENGAJO_CODE), 1)
        self.assertIn(f"<td>年賀状スクエアの49％OFF<br>（PR）{hooks.NENGAJO_CODE}</td>", out)
        self.assertEqual(adcodes.problems(out), [])
        self.assertTrue(adcodes.problems(out.replace('rel="nofollow"', 'rel="nofollow sponsored"')))      # negative

    def test_other_cells_and_linked_names_are_left_alone(self):
        self.assertEqual(hooks.link_nengajo_in_cells("<td>別の話</td>"), "<td>別の話</td>")
        linked = '<td><a href="/x/">年賀状スクエア</a>の話</td>'
        self.assertEqual(hooks.link_nengajo_in_cells(linked), linked)
        self.assertIn("px.a8.net", hooks.link_nengajo_in_cells('<p class="card-sum">年賀状スクエアの49％OFF</p>'))     # the card summary is covered too
        self.assertNotIn("px.a8.net", hooks.link_nengajo_in_cells("<p>年賀状スクエアの本文の段落には付けない</p>"))

    def test_the_built_category_page_has_it(self):
        from sokuhou import newsite
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            newsite.main_build(SITE, ["--out", str(Path(d) / "out")])
            t = (Path(d) / "out" / "cat" / "kurashi" / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertEqual(t.count(hooks.NENGAJO_CODE), 1)


if __name__ == "__main__":
    unittest.main()
