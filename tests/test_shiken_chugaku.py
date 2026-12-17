"""shiken-nittei.com: the page of each junior high school exam (/chugaku/<slug>/, desk 2026-12-17).

Every file renewal/template/chugaku/<slug>.json becomes a page; the list, the top page and the links between pages are made from the files.
Only dates read in the school's own announcement are written.  Each check has a case that must fail.
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "sites" / "shiken" / "renewal" / "template"
REAL = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((TEMPLATE / "chugaku").glob("*.json"))}
KEYS = ["schedule", "eligibility", "cost", "flow", "action"]


def problems(slug: str, d: dict) -> list[str]:
    out = []
    for k in ["slug", "name", "region", "pref", "kind", "published", "checked", "title", "h1", "description", "answer", "facts", "faq"]:
        if not d.get(k):
            out.append(f"{slug}: {k} missing")
    out += [f"{slug}: section {k} missing" for k in KEYS if not d.get("sections", {}).get(k, {}).get("html")]
    if len(d.get("faq", [])) < 3:
        out.append(f"{slug}: fewer than 3 questions")
    if d.get("slug") != slug:
        out.append(f"{slug}: slug differs")
    return out


class Chugaku(unittest.TestCase):
    def test_there_are_pages_and_each_is_complete(self):
        self.assertGreaterEqual(len(REAL), 8)
        for slug, d in REAL.items():
            self.assertEqual(problems(slug, d), [], slug)

    def test_a_file_that_lacks_a_section_is_caught(self):
        d = json.loads(json.dumps(next(iter(REAL.values()))))
        del d["sections"]["cost"]
        self.assertTrue(problems(d["slug"], d))

    def test_every_date_is_a_checked_one_and_no_source_is_shown(self):
        for slug, d in REAL.items():
            self.assertTrue(re.fullmatch(r"\d{4}-\d\d-\d\d", d["checked"]), slug)
            text = json.dumps(d, ensure_ascii=False)
            self.assertNotIn("http", text, slug)
            for w in ("確かめ", "分かります", "見ます"):
                self.assertNotIn(w, text, slug)

    def test_the_built_site_has_pages_list_home_link_and_back_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run(["python", str(ROOT / "sites" / "shiken" / "build.py"), "--release", "--out", tmp], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr[-500:])
            hub = (Path(tmp) / "chugaku" / "index.html").read_text(encoding="utf-8")
            home = (Path(tmp) / "index.html").read_text(encoding="utf-8")
            sitemap = (Path(tmp) / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn('href="/chugaku/"', home)
            for slug in REAL:
                page = (Path(tmp) / "chugaku" / slug / "index.html").read_text(encoding="utf-8")
                self.assertIn(f'href="/chugaku/{slug}/"', hub, slug)
                self.assertIn('href="/chugaku/"', page, slug)
                self.assertIn("に確認した内容です", page, slug)
                self.assertIn("【PR】", page, slug)
                self.assertIn("rakuten.co.jp", page, slug)
                self.assertIn(f"/chugaku/{slug}/", sitemap, slug)


if __name__ == "__main__":
    unittest.main()
