"""Once a 2026 Black Friday sale has ended, no page announces it as coming or running (found 2026-11-30: /yahoo/, /black-friday/ and /amazon/sale-calendar/ still said so).  Negative: before the sales the same check finds the words."""
from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ("home", "sale-list", "yahoo", "yahoo-black-friday", "black-friday", "amazon-sale-calendar", "amazon-black-friday")
CODE = ("import json;from sites.kaidoki.gen import write;write();from pathlib import Path\n"
        "print(json.dumps({n: Path(f'sites/kaidoki/content/{n}.json').read_text(encoding='utf-8') for n in %r if Path(f'sites/kaidoki/content/{n}.json').exists()}))" % (PAGES,))
STALE = ("次の大型セールは、2026年11月22日", "ブラックフライデーは11月22日からです", "11月27日の先行セールから始まります", "11月27日の先行セールからです", "3モールとも日程が出ています")


def stale(day: str) -> list[str]:
    env = {**os.environ, "KAIDOKI_TODAY": day, "KAIDOKI_NOW": f"{day}T06:30", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run(["python", "-c", CODE], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env)
    docs = json.loads(r.stdout.strip().splitlines()[-1])
    return [f"{n}: {w}" for n, t in docs.items() for w in STALE if w in t]


class AfterEndTest(unittest.TestCase):
    def tearDown(self):
        env = {**os.environ}
        env.pop("KAIDOKI_NOW", None)
        subprocess.run(["python", "-c", "from sites.kaidoki.gen import write; write()"], cwd=ROOT, capture_output=True, env=env)

    def test_after_the_ends_nothing_is_announced_as_coming(self):
        self.assertEqual(stale("2026-11-30"), [])
        self.assertEqual(stale("2026-12-08"), [])

    def test_negative_before_the_sales_the_words_are_found(self):
        self.assertTrue(stale("2026-11-20"))


if __name__ == "__main__":
    unittest.main()
