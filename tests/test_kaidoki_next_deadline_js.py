"""The sentence '次の締切は…' moves on by itself on the visitor's clock (found 2026-12-01: the words had changed on 11/30 and the script still looked for '最も近い締切は', so the top page kept an ended deadline all night).
The script's functions are run on the very sentence the build writes.  Negative: before the deadline nothing is rewritten."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "sites" / "kaidoki" / "redesign" / "static" / "scripts" / "site.js"


def built_lead(day: str, hm: str) -> str:
    env = {**os.environ, "KAIDOKI_TODAY": day, "KAIDOKI_NOW": f"{day}T{hm}", "PYTHONIOENCODING": "utf-8"}
    code = "from sites.kaidoki.gen import pages_deadline as P;print(P.pages()[0]['answer'])"
    return subprocess.run(["python", "-c", code], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env).stdout.strip()


class NextDeadlineScriptTest(unittest.TestCase):
    def run_js(self, lead: str, items: list, times: list) -> list:
        node = shutil.which("node") or shutil.which("deno")
        self.assertTrue(node, "node or deno is needed")
        src = JS.read_text(encoding="utf-8")
        fns = "\n".join(l for l in src.splitlines() if l.startswith(("const NEAREST=", "function jstTime(", "function nearestPassed(", "function nearestSentence(")))
        code = (fns + f"\nconst lead={json.dumps(lead)},items={json.dumps(items)};console.log(JSON.stringify({json.dumps(times)}.map(t=>{{const now=Date.parse(t+'+09:00');"
                "return [nearestPassed(lead,now),lead.replace(NEAREST,nearestSentence(items,now))];})));")
        cmd = [node, "-e", code] if "node" in Path(node).stem.lower() else [node, "eval", code]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        self.assertTrue(r.stdout, r.stderr)
        return json.loads(r.stdout)

    def test_the_built_sentence_is_found_and_replaced_after_its_minute(self):
        lead = built_lead("2026-11-30", "21:10")
        self.assertIn("11月30日(月)23時59分で、本日まで", lead)
        items = [{"until": "2026-11-30T23:59", "notime": False}, {"until": "2026-12-01T09:59", "notime": False}, {"until": "2026-12-10T23:59", "notime": True}]
        got = self.run_js(lead, items, ["2026-11-30T23:59:30", "2026-12-01T00:00:00", "2026-12-01T10:00:00"])
        self.assertFalse(got[0][0], "negative: the last minute still counts")
        self.assertTrue(got[1][0])
        self.assertTrue(got[1][1].startswith("次の締切は12月1日(火)9時59分で、本日までです。"), got[1][1])
        self.assertTrue(got[2][1].startswith("次の締切は12月10日(木)で、あと9日です。"), got[2][1])
        self.assertIn("何の締切かは", got[1][1])

    def test_every_form_the_build_writes_is_matched(self):
        for day, hm in (("2026-11-24", "07:00"), ("2026-12-01", "07:00"), ("2026-12-12", "07:00"), ("2026-12-24", "07:00")):
            lead = built_lead(day, hm)
            self.assertTrue(self.run_js(lead, [], ["2027-02-01T00:00:00"])[0][0], f"{day}: {lead}")


if __name__ == "__main__":
    unittest.main()
