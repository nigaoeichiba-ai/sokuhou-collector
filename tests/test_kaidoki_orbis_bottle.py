"""オルビス ユーの1か月ボトルは12/31で廃止(進捗台帳 PRG-38)。サイトのどのページも、その容器をうたわない。Negative: the check finds the words."""
from __future__ import annotations

import re
import unittest

from tests.test_kaidoki_redesign import build

OLD = re.compile(r"1\s*(?:か|ヶ|カ|ケ|ヵ)月(?:分)?(?:の)?ボトル")


class OrbisBottleTest(unittest.TestCase):
    def test_no_page_promotes_the_ended_bottle(self):
        pages = build({"KAIDOKI_REDESIGN": "1", "KAIDOKI_NOW": "2026-11-30T17:00"})
        self.assertEqual([r for r, h in pages.items() if isinstance(h, str) and OLD.search(h)], [])

    def test_negative_the_words_are_found(self):
        for t in ("オルビス ユーの1か月ボトル", "1ヶ月分のボトル"):
            self.assertRegex(t, OLD)


if __name__ == "__main__":
    unittest.main()
