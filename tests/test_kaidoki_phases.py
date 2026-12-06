"""A product page's sentence that is true only until a sale ends comes from the data ("phases"), not from a hand edit (2026-12-06, AOKI Black Friday)."""
from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sites.kaidoki.redesign import render

JST = timezone(timedelta(hours=9))
SITE = Path(__file__).resolve().parents[1] / "sites" / "kaidoki"


class PhasesTest(unittest.TestCase):
    def test_switches_at_the_given_moment(self):
        pr = {"title": "T0", "lead": "L0", "phases": [{"from": "2026-12-07T10:00:00+09:00", "set": {"title": "T1", "lead": "L1"}}]}
        before = render.apply_phases(pr, datetime(2026, 12, 7, 9, 59, tzinfo=JST))
        after = render.apply_phases(pr, datetime(2026, 12, 7, 10, 0, tzinfo=JST))
        self.assertEqual((before["title"], before["lead"]), ("T0", "L0"))
        self.assertEqual((after["title"], after["lead"]), ("T1", "L1"))
        self.assertEqual(pr["title"], "T0")                   # the file's own data is not changed

    def test_aoki_page_says_ended_only_after_it_ended(self):
        pr = next(p for p in render.load_products(SITE) if p["slug"] == "store-black-friday")
        before = render.apply_phases(pr, datetime(2026, 12, 7, 9, 0, tzinfo=JST))
        after = render.apply_phases(pr, datetime(2026, 12, 7, 10, 0, tzinfo=JST))
        self.assertIn("終わります", before["lead"])
        self.assertNotIn("終わりました", before["lead"].split("ABC-MART")[0])
        self.assertIn("終わりました", after["lead"].split("ABC-MART")[0])
        self.assertNotIn("終わります", after["lead"])
        self.assertNotEqual(before["title"], after["title"])


if __name__ == "__main__":
    unittest.main()
