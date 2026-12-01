"""The Rakuten widget is published only in the form the tool gave it (owner 2026-12-01): the code in sokuhou/rakutenwidget.py must stay the obtained one, character for
character (compared by hash with the private record of 2026-11-22), and a page must carry it whole."""
from __future__ import annotations

import hashlib
import unittest

from sokuhou import rakutenwidget as rw

OBTAINED_SHA256 = "ea29880647c816e2f461ba1d9cbf5ee1f904985d4de59a4a5f972012f89fbfcb"
OBTAINED_TALL = "100d3e06d3711540be64d4b588156736ba0f36383531476183fc10b294ee056b"      # 200x600, obtained 2026-12-02 on the widget screen
OBTAINED_WIDE = "a97f144a752211d561167cfaecb2dfe2342fab789bb7b210e7a08369c72359a1"      # 728x200
OBTAINED_TALL_RANKING = "88cee8eab52f359e475d0ed7ede010213d97cc179dba0bc49195773654db7057"      # ranking type, obtained 2026-12-02
OBTAINED_WIDE_RANKING = "77e9bc426a7ca46990810f9b226d7f2a364ceee5f35c80aa3840d7a8ca0a4808"


def code_problems(html: str) -> list[str]:
    """Every trace of the widget in a page lies inside a verbatim copy of the obtained code."""
    rest = html
    for code in rw.CODES:
        rest = rest.replace(code, "")
    return [mark for mark in ("rakuten_widget.js", "rakuten_design", "rakuten_affiliateId", "rakuten_size") if mark in rest]


class Original(unittest.TestCase):
    def test_the_code_is_the_obtained_one(self):
        self.assertEqual(hashlib.sha256(rw.CODE.encode("utf-8")).hexdigest(), OBTAINED_SHA256)
        self.assertEqual(code_problems("<div>" + rw.CODE + "</div>"), [])

    def test_the_tall_and_the_wide_codes_are_the_obtained_ones(self):
        self.assertEqual(hashlib.sha256(rw.TALL.encode("utf-8")).hexdigest(), OBTAINED_TALL)
        self.assertEqual(hashlib.sha256(rw.WIDE.encode("utf-8")).hexdigest(), OBTAINED_WIDE)
        self.assertEqual(hashlib.sha256(rw.TALL_RANKING.encode("utf-8")).hexdigest(), OBTAINED_TALL_RANKING)
        self.assertEqual(hashlib.sha256(rw.WIDE_RANKING.encode("utf-8")).hexdigest(), OBTAINED_WIDE_RANKING)
        self.assertIn('rakuten_recommend="off"', rw.TALL + rw.WIDE)      # the user-tailored display is off (owner 2026-12-02)

    def test_a_box_carries_the_code_whole_and_shows_it(self):
        for n in (1, 2, 3):
            for i in range(n):
                html = rw.slot_box(i, n)
                self.assertEqual(code_problems(html), [], (i, n))
                self.assertNotRegex(html, r"display:\s*none|hidden|visibility")      # never hidden by CSS
        self.assertIn(rw.WIDE_RANKING, rw.slot_box(0, 1, ranking=True))
        self.assertIn(rw.TALL_RANKING, rw.slot_box(1, 2, ranking=True))
        self.assertIn(rw.WIDE, rw.slot_box(0, 1))
        self.assertIn(rw.TALL, rw.slot_box(1, 2))
        self.assertIn(rw.WIDE, rw.slot_box(2, 3))

    def test_a_changed_wrapped_or_resized_code_is_found(self):
        for bad in (rw.CODE.replace("300x250", "728x200"), rw.CODE.replace('"ctsmatch"', '"ranking"'), rw.CODE.replace('type="text/javascript" src', "async src"),
                    "<script>document.write('" + rw.CODE.replace("script", "scr'+'ipt") + "');</script>", rw.CODE.replace("</script><script", "</script> <script")):
            self.assertTrue(code_problems(bad), bad[:60])

    def test_the_box_neither_clips_nor_scales(self):
        self.assertNotRegex(rw.BOX_CSS, r"overflow|transform|scale|zoom")


if __name__ == "__main__":
    unittest.main()
