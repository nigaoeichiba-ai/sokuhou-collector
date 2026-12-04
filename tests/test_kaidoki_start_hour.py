"""sale-calendar.com: a sale is 'before' until its start hour on the start day (found 2026-12-04: 楽天スーパーSALE starts 20:00 but /rakuten/super-sale/, /rakuten/ and /calendar/ said 開催中 from 0:00 because the phase used the day only).
Negative: the old day-only rule would call 14:30 'now'.  Also: /yahoo/ lists the confirmed 超PayPay祭 instead of the empty-state sentence."""
from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CODE = "from sites.kaidoki.gen import common as c, facts;e=facts.BY_ID['rsup-2026-12'];print(c.phase(e), c.state(e))"


def run(today, now=None):
    env = {**os.environ, "KAIDOKI_TODAY": today, "PYTHONIOENCODING": "utf-8"}
    env.pop("KAIDOKI_NOW", None)
    if now:
        env["KAIDOKI_NOW"] = f"{today}T{now}"
    return subprocess.run(["python", "-c", CODE], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env).stdout.strip()


class StartHourTest(unittest.TestCase):
    def test_before_the_start_hour_it_is_upcoming(self):
        self.assertEqual(run("2026-12-04", "00:05"), "before 本日20時から")
        self.assertEqual(run("2026-12-04", "14:30"), "before 本日20時から")
        self.assertEqual(run("2026-12-04", "19:59"), "before 本日20時から")

    def test_from_the_start_hour_it_is_on(self):
        self.assertEqual(run("2026-12-04", "20:00"), "now 開催中")
        self.assertEqual(run("2026-12-04", "23:30"), "now 開催中")

    def test_other_days_and_day_only(self):
        self.assertEqual(run("2026-12-03", "23:00"), "before 開始まであと1日")
        self.assertEqual(run("2026-12-05", "00:30"), "now 開催中")
        self.assertEqual(run("2026-12-04"), "now 開催中")      # tests with only the day: unknown hour, the day decides


PAGES = """
import json
from tests.test_kaidoki_redesign import build
p = build({"KAIDOKI_REDESIGN": "1", "KAIDOKI_REDESIGN_DEMO": "0"}, products=[])
print("JSON:" + json.dumps({k: p[k] for k in ("rakuten/super-sale/index.html", "rakuten/index.html", "calendar/index.html", "yahoo/index.html")}))
"""


class PagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = {**os.environ, "KAIDOKI_TODAY": "2026-12-04", "KAIDOKI_NOW": "2026-12-04T14:30", "PYTHONIOENCODING": "utf-8"}
        r = subprocess.run(["python", "-c", PAGES], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env)
        line = [x for x in r.stdout.splitlines() if x.startswith("JSON:")]
        assert line, (r.stdout + r.stderr)[-600:]
        cls.pages = json.loads(line[0][5:])

    def test_the_three_pages_read_upcoming_before_20(self):
        for rel in ("rakuten/super-sale/index.html", "rakuten/index.html"):
            h = self.pages[rel]
            self.assertNotIn("楽天スーパーSALEは開催中で", h, rel)
            self.assertIn("本日20時に始まります", h, rel)
        self.assertNotIn("いま開催中のセールは2件です", self.pages["calendar/index.html"])

    def test_yahoo_lists_its_confirmed_schedule_not_the_empty_sentence(self):
        h = self.pages["yahoo/index.html"]
        self.assertIn("超PayPay祭 2026年12月", h)
        self.assertNotIn("この条件に合う掲載情報はありません", h)


class VisitorClockTest(unittest.TestCase):
    """The top page's ribbons and rows are written by the visitor's clock (calendar.js): on the start day, before the start hour, 'not running yet'."""

    def test_start_hour_is_read_from_the_words_and_given_to_the_script(self):
        from sites.kaidoki.gen import facts
        from sites.kaidoki.redesign import schedule as S
        its = {i["id"]: i for i in S.all_items()}
        self.assertEqual(S.start_hm(its["rsup-2026-12"]), "20:00")
        self.assertEqual(S.start_hm(its["c-ypp-2026-12"]), "00:00")
        self.assertEqual(S.start_hm(its["c-dospara-ssd"]), "")             # only the end day is known
        self.assertEqual(S.start_hm(its["x-rsup-2027-12"]), "")            # an expectation
        self.assertIn('data-st="20:00"', S.hero_card(its["rsup-2026-12"], 1, 1))

    def test_the_script_checks_the_start_hour(self):
        src = (ROOT / "sites/kaidoki/redesign/static/scripts/calendar.js").read_text(encoding="utf-8")
        self.assertIn("function notYet(", src)
        self.assertIn("hm < st", src)
        self.assertIn("notYet(s, td.dataset.st)", src)


if __name__ == "__main__":
    unittest.main()
