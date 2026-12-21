"""While 楽天大感謝祭 2026 is announced or running (to 12/24 1:59), the lead of /rakuten/ names it; after the end it does not (found 2026-12-21: the lead said only "未発表").  Negative: the same check finds nothing after the end."""
from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = ("import json;from sites.kaidoki.gen import write;write();\n"
        "print(open('sites/kaidoki/content/rakuten.json', encoding='utf-8').read().replace(chr(10), ' '))")


def doc(day, hm):
    env = {**os.environ, "KAIDOKI_TODAY": day, "KAIDOKI_NOW": f"{day}T{hm}", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run(["python", "-c", CODE], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env)
    return json.loads(r.stdout.strip().splitlines()[-1])


def names_it(d):
    return "楽天大感謝祭" in d["answer"] and any("大感謝祭" in s["h2"] for s in d["sections"])


class ThanksLeadTest(unittest.TestCase):
    def tearDown(self):
        env = {**os.environ}
        env.pop("KAIDOKI_NOW", None)
        subprocess.run(["python", "-c", "from sites.kaidoki.gen import write; write()"], cwd=ROOT, capture_output=True, env=env)

    def test_running_lead_names_it(self):
        d = doc("2026-12-21", "12:00")
        self.assertTrue(names_it(d), d["answer"])
        self.assertIn("開催中", d["answer"])

    def test_before_start_lead_names_it(self):
        self.assertTrue(names_it(doc("2026-12-18", "12:00")))

    def test_negative_after_end_it_is_gone(self):
        d = doc("2026-12-24", "02:00")
        self.assertFalse(names_it(d), d["answer"])


if __name__ == "__main__":
    unittest.main()
