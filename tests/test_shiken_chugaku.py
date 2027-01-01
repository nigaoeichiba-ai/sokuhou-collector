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

    def test_the_top_page_lists_the_schools_that_close_soonest_and_no_closed_one(self):
        js = r"""
import {pathToFileURL} from 'node:url';
const m=await import(pathToFileURL(process.argv[1]));
const s=(slug,v,label='出願期間')=>({slug,pref:'x',h1:slug,checked:'2026-12-20',facts:[[label,v]]});
const all={a:s('later','2027年1月5日(火)まで'),b:s('closed','2026年12月1日(火)〜12月19日(土)'),c:s('soon','2026年12月1日(火)10時〜12月22日(火)17時'),
 d:s('two','前期は2026年11月30日(月)正午〜12月18日(金)、後期は2027年1月25日(月)〜1月28日(木)'),e:s('oneday','2027年1月8日(金)9時から16時','出願の締切')};
const html=m.homeSection(all,'2026-12-20');
console.log(JSON.stringify([[...html.matchAll(/href="\/chugaku\/([a-z]+)\/"/g)].map(x=>x[1]),m.nextClosing(all.d,'2026-12-20'),m.nextClosing(all.b,'2026-12-20'),m.nextClosing(all.b,'2026-12-19')]));
"""
        r = subprocess.run(["node", "--input-type=module", "-e", js, str(TEMPLATE / "scripts" / "chugaku-pages.mjs")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        order, two, closed, last_day = json.loads(r.stdout)
        self.assertEqual(order, ["soon", "later", "oneday", "two"])
        self.assertNotIn("closed", order)          # the negative case: a school that takes no more applications is left out
        self.assertEqual(two, "2027-01-28")        # the day 1月25日 opens the second period and is not a closing day
        self.assertIsNone(closed)
        self.assertEqual(last_day, "2026-12-19")   # still open on its last day

    def test_a_title_without_a_year_gets_2027_only_for_a_2027_page(self):
        js = r"""
import {pathToFileURL} from 'node:url';
const m=await import(pathToFileURL(process.argv[1]));
const t='A中学校の入試日程｜出願期間・試験日・受験料';
console.log(JSON.stringify([m.searchTitle({title:t,answer:'試験日は2027年1月19日です'}),
 m.searchTitle({title:'A中学校の入試日程2027｜出願期間',answer:'2027年1月'}),m.searchTitle({title:t,answer:'試験日は2026年12月5日です'})]));
"""
        r = subprocess.run(["node", "--input-type=module", "-e", js, str(TEMPLATE / "scripts" / "chugaku-pages.mjs")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        added, kept, other_year = json.loads(r.stdout)
        self.assertEqual(added, "A中学校の入試日程2027｜出願期間・試験日・受験料")
        self.assertEqual(kept, "A中学校の入試日程2027｜出願期間")
        self.assertNotIn("2027", other_year)   # the negative case: a page about another year keeps its title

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
