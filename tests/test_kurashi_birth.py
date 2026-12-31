"""/life/birth/: the table of birth days must not show a deadline that has passed (it was fixed to December 2026 and stayed on the page in January)."""
import importlib.util
import json
import re
import unittest
from datetime import date
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "sites" / "kurashi"
_spec = importlib.util.spec_from_file_location("_kurashi_hooks_birth", SITE / "hooks.py")
hooks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hooks)


def passed(rows: list, today: date) -> list:
    out = []
    for r in rows:
        y, m, d = map(int, re.match(r"(\d+)年(\d+)月(\d+)日", r[1]).groups())
        if date(y, m, d) < today:
            out.append(r)
    return out


def page() -> dict:
    return json.loads((SITE / "content" / "life-birth.json").read_text(encoding="utf-8"))


def table(p: dict) -> list:
    return next(s["table"]["rows"] for s in p["sections"] if s.get("table", {}).get("cols", [""])[0] == "出生日")


class BirthTable(unittest.TestCase):
    def test_rows_follow_the_day(self):
        p = page()
        hooks.birth_table([p], date(2027, 1, 1))
        rows = table(p)
        self.assertEqual(len(rows), 6)
        self.assertEqual(passed(rows, date(2027, 1, 1)), [])
        self.assertEqual(rows[0], ["2026年12月20日(日)", "2027年1月2日(土)", "土曜日"])
        self.assertIn("2027年1月1日(金)", [r[0] for r in rows])
        self.assertIn("1月1日生まれなら1月14日(木)です", p["answer"])

    def test_every_day_of_a_year_has_six_open_rows(self):
        for n in range(366):
            day = date.fromordinal(date(2027, 1, 1).toordinal() + n)
            rows = hooks.birth_rows(day)
            self.assertEqual((len(rows), passed(rows, day)), (6, []), day)

    def test_the_old_fixed_table_would_be_caught(self):
        self.assertTrue(passed(table(page()), date(2027, 1, 1)))


if __name__ == "__main__":
    unittest.main()
