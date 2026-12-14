"""After 楽天スーパーSALE 2026年12月 ended (12/11 1:59) the Rakuten pages speak of it in the past only (found 2026-12-14: title, lead and entry words still said it was ahead).  Negative: on the day before, the running words are found by the same check."""
from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNING = ("12月4日の20時からです", "4日の20時からです", "受け付けています", "先に買えます", "1時59分に終わります", "12月の日程とエントリー")
PAGES = ("rakuten", "rakuten-super-sale", "rakuten-marathon-vs-super-sale", "rakuten-black-friday-ending")
CODE = ("import json;from sites.kaidoki.gen import write;write();\n"
        "print(json.dumps({n: open(f'sites/kaidoki/content/{n}.json', encoding='utf-8').read() for n in %r}))" % (PAGES,))


def pages(day, hm):
    env = {**os.environ, "KAIDOKI_TODAY": day, "KAIDOKI_NOW": f"{day}T{hm}", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run(["python", "-c", CODE], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env)
    return json.loads(r.stdout.strip().splitlines()[-1])


def running_words(text):
    doc = json.loads(text)
    body = json.dumps({k: doc.get(k) for k in ("title", "h1", "description", "answer", "sections")}, ensure_ascii=False)
    return [w for w in RUNNING if w in body]


class SuperSaleEndedWordingTest(unittest.TestCase):
    def tearDown(self):
        env = {**os.environ}
        env.pop("KAIDOKI_NOW", None)
        subprocess.run(["python", "-c", "from sites.kaidoki.gen import write; write()"], cwd=ROOT, capture_output=True, env=env)

    def test_after_the_end_no_running_words(self):
        for name, text in pages("2026-12-11", "02:00").items():
            self.assertEqual(running_words(text), [], name)

    def test_negative_while_it_runs_the_check_finds_them(self):
        got = pages("2026-12-05", "10:00")
        self.assertIn("受け付けています", running_words(got["rakuten-super-sale"]))
        self.assertIn("4日の20時からです", running_words(got["rakuten-marathon-vs-super-sale"]))


if __name__ == "__main__":
    unittest.main()
