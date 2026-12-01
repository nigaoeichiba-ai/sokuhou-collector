"""The Rakuten widget is published only in the form the tool gave it (owner 2026-12-01): the code in sokuhou/rakutenwidget.py must stay the obtained one, character for
character (compared by hash with the private record of 2026-11-22), and a page must carry it whole."""
from __future__ import annotations

import hashlib
import unittest

from sokuhou import rakutenwidget as rw

OBTAINED_SHA256 = "ea29880647c816e2f461ba1d9cbf5ee1f904985d4de59a4a5f972012f89fbfcb"


def code_problems(html: str) -> list[str]:
    """Every trace of the widget in a page lies inside a verbatim copy of the obtained code."""
    rest = html.replace(rw.CODE, "")
    return [mark for mark in ("rakuten_widget.js", "rakuten_design", "rakuten_affiliateId", "rakuten_size") if mark in rest]


class Original(unittest.TestCase):
    def test_the_code_is_the_obtained_one(self):
        self.assertEqual(hashlib.sha256(rw.CODE.encode("utf-8")).hexdigest(), OBTAINED_SHA256)
        self.assertEqual(code_problems("<div>" + rw.CODE + "</div>"), [])

    def test_a_changed_wrapped_or_resized_code_is_found(self):
        for bad in (rw.CODE.replace("300x250", "728x200"), rw.CODE.replace('"ctsmatch"', '"ranking"'), rw.CODE.replace('type="text/javascript" src', "async src"),
                    "<script>document.write('" + rw.CODE.replace("script", "scr'+'ipt") + "');</script>", rw.CODE.replace("</script><script", "</script> <script")):
            self.assertTrue(code_problems(bad), bad[:60])

    def test_the_box_neither_clips_nor_scales(self):
        self.assertNotRegex(rw.BOX_CSS, r"overflow|transform|scale|zoom")


if __name__ == "__main__":
    unittest.main()
