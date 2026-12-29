"""shiken-nittei.com: <lastmod> of the sitemap is the day a page's words last changed, never the build day (desk carry-over 2026-12-27).

Before this, every page but the exam pages carried the day of the build (660 of 768 URLs).  content-dates.mjs takes the day from the
newest commit of the page's JSON file.  Each rule has a case that must fail or give nothing.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "sites" / "shiken" / "renewal" / "template"


def node(js: str, *args: str) -> dict:
    exe = os.environ.get("NODE_BIN") or shutil.which("node") or "C:/Program Files/nodejs/node.exe"
    head = "import {pathToFileURL} from 'node:url';const m=await import(pathToFileURL(process.argv[1]));"
    r = subprocess.run([exe, "--input-type=module", "-e", head + js, str(TEMPLATE / "scripts" / "content-dates.mjs"), *args],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


DATES = r"""
const data={legacy:{a:{slug:'a',published:'2026-11-01'},n:{slug:'n'}},chugaku:{c:{slug:'c',published:'2026-12-01',checked:'2026-12-02'}},koukou:{},shikaku:{}};
console.log(JSON.stringify(m.pageDates(data,{'legacy/a.json':'2026-12-10'},'2026-12-29')));
"""


class Lastmod(unittest.TestCase):
    def test_a_page_takes_the_newest_day_of_its_own_file_and_lists_take_the_newest_of_their_pages(self):
        d = node(DATES)
        self.assertEqual(d["/a/"], "2026-12-10")  # the commit is newer than 'published'
        self.assertEqual(d["/chugaku/c/"], "2026-12-02")
        self.assertEqual(d["/chugaku/"], "2026-12-02")
        self.assertEqual(d["/"], "2026-12-10")

    def test_a_page_with_no_known_day_gets_none_and_never_the_build_day(self):
        d = node(DATES)
        self.assertNotIn("/n/", d)
        self.assertNotIn("/koukou/", d)
        self.assertNotIn("2026-12-29", d.values())

    def test_a_day_after_today_is_cut_to_today_and_a_broken_one_is_dropped(self):
        d = node("console.log(JSON.stringify({a:m.newest(['2027-01-05'],'2026-12-29'),b:m.newest(['soon',undefined],'2026-12-29')}));")
        self.assertEqual(d, {"a": "2026-12-29", "b": ""})

    def test_a_shallow_clone_gives_no_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, copy = Path(tmp) / "src", Path(tmp) / "copy"
            (src / "legacy").mkdir(parents=True)

            def git(*a: str, cwd: Path = src) -> None:
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=cwd, check=True, capture_output=True)

            git("init", "-q")
            for n in ("a", "b"):
                (src / "legacy" / f"{n}.json").write_text("{}", encoding="utf-8")
                git("add", f"legacy/{n}.json")
                git("commit", "-q", "-m", n)
            git("clone", "-q", "--depth", "1", src.resolve().as_uri(), str(copy), cwd=Path(tmp))
            ask = "console.log(JSON.stringify(await m.gitDates(process.argv[2])));"
            self.assertEqual(sorted(node(ask, str(src))), ["legacy/a.json", "legacy/b.json"])
            self.assertEqual(node(ask, str(copy)), {})


if __name__ == "__main__":
    unittest.main()
