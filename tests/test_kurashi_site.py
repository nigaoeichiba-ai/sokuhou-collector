"""kurashi-calendar.com (sites/kurashi): the generated content is the generator's output, the dates are computed, and the site passes the release checks.

Past failures this guards against: a deadline typed by hand and left wrong (the 5-year refund period was first written as ending in 2032 instead of 2031), a page below
the thin-page bar published as indexable, a main search term missing from the title, and mall product data / secrets in the public repository.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

from sokuhou import newsite, seokit, sitecheck
from sites.kurashi import gen, newyear
from sites.kurashi.hooks import today_jst as hooks_today
from sites.kurashi.gen import common
from sites.kurashi.gen.pages_life import add_months

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "sites" / "kurashi"
BASE = "https://kurashi-calendar.com"


def lastmod_problems(sitemap: str, updated: dict[str, str]) -> list[str]:
    """The <lastmod> of every URL must be the page's own `updated` (a page changed on 11/16-17 kept 11/13 for days: the search engine was not told about the change)."""
    got = dict(re.findall(r"<loc>https://kurashi-calendar\.com([^<]*)</loc>\s*<lastmod>([^<]*)</lastmod>", sitemap))
    out = [f"{path}: sitemap {got.get(path)!r}, page {day!r}" for path, day in updated.items() if got.get(path) != day]
    return out


class Dates(unittest.TestCase):
    def test_weekdays_of_the_deadlines(self):
        self.assertEqual(common.wd(date(2027, 2, 16)), "火")          # the first day of the filing for reiwa 8
        self.assertEqual(common.wd(date(2027, 3, 15)), "月")
        self.assertEqual(common.wd(date(2026, 3, 15)), "日")          # reiwa 7: the 15th was a Sunday, so the NTA showed 3/16 (Mon)
        self.assertEqual(common.wd(date(2026, 12, 20)), "日")         # the new start of the New Year cards

    def test_counting_rules(self):
        self.assertEqual(common.last_day_inclusive(date(2026, 12, 1), 14), date(2026, 12, 14))      # the Family Register Act art. 43: the birth day is day 1
        self.assertEqual(common.last_day_exclusive(date(2027, 3, 27), 14), date(2027, 4, 10))       # Civil Code art. 140: the first day is not counted
        self.assertEqual(add_months(date(2026, 1, 6), 10), date(2026, 11, 6))                         # the NTA's own example of the 10-month inheritance tax deadline

    def test_refund_period_is_five_years(self):
        text = (SITE / "content" / "kakutei-shinkoku-kanpu.json").read_text(encoding="utf-8")
        self.assertIn("2031年12月31日", text)
        self.assertNotIn("2032年12月31日", text)


class Content(unittest.TestCase):
    def test_content_is_what_the_generator_writes(self):
        """A date edited by hand in content/*.json would be lost at the next generation: it has to match."""
        for p in gen.all_pages():
            f = SITE / "content" / gen.file_name(p["path"])
            self.assertTrue(f.exists(), f.name)
            self.assertEqual(json.loads(f.read_text(encoding="utf-8")), json.loads(json.dumps(p, ensure_ascii=False)), f"{f.name} differs from the generator")

    def test_thirty_pages_and_the_mix(self):
        pages = gen.all_pages()
        self.assertEqual(len(pages), 30)
        same_type = [p for p in pages if p["kind"] in ("hub", "list")]
        deep = [p for p in pages if p["kind"] in ("article", "analysis")]
        self.assertLessEqual(len(same_type), len(pages) // 2)
        self.assertGreaterEqual(len(deep), 10)

    def test_every_page_names_its_sources_with_a_checked_date(self):
        spec = json.loads((SITE / "site.json").read_text(encoding="utf-8"))
        for p in gen.all_pages():
            self.assertTrue(p["sources"], p["path"])
            for sid in p["sources"]:
                self.assertEqual(spec["sources"][sid]["fetched"], "2026-11-03", sid)       # the address is checked by SourceRecords (private folder)

    def test_no_mall_data_or_secrets_in_the_public_repository(self):
        blob = "".join(f.read_text(encoding="utf-8") for f in list((SITE / "content").glob("*.json")) + [SITE / "site.json"])
        # 2026-11-13: the search-page links (Rakuten hb.afl ... search.rakuten.co.jp, Amazon s?k=...&tag=...) are allowed; they carry no product data
        blob = remove_search_links(blob)
        for bad in ("rakuten", "affiliate", "amazon.co.jp", "a8.net", "shopping.yahoo", "applicationId"):
            self.assertNotIn(bad, blob.lower(), bad)

    def test_only_search_page_links_pass_the_mall_check(self):
        ok = '<a href="https://hb.afl.rakuten.co.jp/hgc/ID/?pc=https%3A%2F%2Fsearch.rakuten.co.jp%2Fsearch%2Fmall%2Fx%2F" rel="nofollow">x</a>'
        self.assertNotIn("rakuten", remove_search_links(ok))
        item = '<a href="https://hb.afl.rakuten.co.jp/hgc/ID/?pc=https%3A%2F%2Fitem.rakuten.co.jp%2Fshop%2Fitem%2F" rel="nofollow">x</a>'
        self.assertIn("rakuten", remove_search_links(item))
        self.assertIn("amazon.co.jp", remove_search_links('<a href="https://www.amazon.co.jp/dp/B000000000?tag=t">x</a>'))
        self.assertNotIn("a8.net", remove_search_links('<a href="https://px.a8.net/svt/ejp?a8mat=4BGH3G+CRMSF6+33J0+15UCEA">x</a><img src="https://www11.a8.net/0.gif?a8mat=4BGH3G+CRMSF6+33J0+15UCEA">'))
        self.assertIn("a8.net", remove_search_links('<a href="https://px.a8.net/svt/rd?x=1">x</a>'))


def remove_search_links(blob: str) -> str:
    import re
    stop = r'[^\s"\\]*'
    blob = re.sub(r"https://hb\.afl\.rakuten\.co\.jp/hgc/" + stop + r"\?pc=https%3A%2F%2Fsearch\.rakuten\.co\.jp%2Fsearch%2Fmall%2F" + stop, "", blob)
    blob = re.sub(r"https://www\.amazon\.co\.jp/s\?k=" + stop, "", blob)
    # 2026-11-13: the A8.net text link and its 1x1 pixel, in the form A8 gave them (a8mat only), are allowed
    blob = re.sub(r"https://px\.a8\.net/svt/ejp\?a8mat=[0-9A-Z+]+", "", blob)
    return re.sub(r"https://www\d+\.a8\.net/0\.gif\?a8mat=[0-9A-Z+]+", "", blob)


def _plain(text: str) -> str:
    """the answer as the build writes it (the day counts are markers in the generated content, numbers in the page)"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_kurashi_hooks_site_test", SITE / "hooks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.plain(text, date(2026, 11, 10))


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "out"
        newsite.main_build(SITE, ["--out", str(cls.out), "--release", "--strict-seo"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_release_checks_pass_with_no_thin_page(self):
        pages = {str(p.relative_to(self.out)).replace("\\", "/"): p.read_text(encoding="utf-8") for p in self.out.rglob("*.html")}
        self.assertEqual(sitecheck.check_dir(self.out, BASE), [])
        for rel, html in pages.items():
            if rel.startswith(("about", "contact", "privacy", "policy", "search", "saved")) or rel in ("index.html",):
                continue
            self.assertNotIn("noindex", html[:3000], rel)

    def test_search_console_verification_file_is_written(self):
        f = self.out / "googleabcac004d8b7d556.html"
        self.assertEqual(f.read_text(encoding="utf-8"), "google-site-verification: googleabcac004d8b7d556.html\n")

    def test_sitemap_lastmod_is_the_pages_own_day(self):
        updated = {p["path"]: p["updated"] for p in gen.all_pages()}
        today = hooks_today()                      # the holidays page says another thing from 12/29 on, and its day is that of the switch
        switched = newyear.NEXT_FROM if today >= newyear.NEXT_FROM else newyear.START if newyear.active(today) else None
        if switched:
            updated[newyear.PATH] = switched.isoformat()
            updated["/"] = max(updated["/"], switched.isoformat())
        self.assertEqual(lastmod_problems((self.out / "sitemap.xml").read_text(encoding="utf-8"), updated), [])
        self.assertEqual(updated["/"], max(updated.values()))
        self.assertGreaterEqual(min(updated.values()), "2026-11-17")      # every page changed on 11/17 (style sheet, title)

    def test_a_stale_lastmod_is_caught(self):
        sm = '<urlset><url><loc>https://kurashi-calendar.com/a/</loc><lastmod>2026-11-13</lastmod></url></urlset>'
        self.assertTrue(lastmod_problems(sm, {"/a/": "2026-11-17"}))
        self.assertTrue(lastmod_problems(sm, {"/b/": "2026-11-17"}))
        self.assertEqual(lastmod_problems(sm, {"/a/": "2026-11-13"}), [])

    def test_the_date_calculator_and_the_situation_table_are_built(self):
        method = (self.out / "method" / "index.html").read_text(encoding="utf-8")
        for need in ('id="calc-kind"', 'id="calc-date"', 'id="calc-out"', "assets/tools.js", "【PR】"):
            self.assertIn(need, method, need)
        self.assertIn('getElementById("calc-kind")', (self.out / "assets" / "tools.js").read_text(encoding="utf-8"))
        chosei = (self.out / "nenmatsu-chosei" / "index.html").read_text(encoding="utf-8")
        self.assertIn("状況別の対応", chosei)
        self.assertIn("2031年12月31日", chosei)          # a refund return for reiwa 8 runs five years from 2027-01-01
        self.assertNotIn("2032年12月31日", chosei)
        self.assertIn("転出届はいつから出せるか", (self.out / "moving" / "tenshutsu" / "index.html").read_text(encoding="utf-8"))

    def test_a_thin_page_would_be_caught(self):
        """The bar is real: a page with a table but a few lines is reported by the same function the build uses."""
        thin = "<main><h1>x</h1><p>短い。</p><table><tr><td>1</td></tr></table></main>"
        self.assertTrue(seokit.thin_reasons({"x/index.html": thin}, {"x/index.html": "article"}))

    def test_main_search_term_is_in_title_and_h1(self):
        metas = [{"path": p["path"], "kind": p["kind"], "primary_kw": p["primary_kw"], "secondary_kw": p.get("secondary_kw", []), "intent": p["intent"], "title": p["title"],
                  "h1": p["h1"], "description": p["description"], "answer": _plain(p["answer"])} for p in gen.all_pages()]
        errors, warnings = seokit.keyword_problems(metas)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])



class MynaportalStop(unittest.TestCase):
    """While the notice is on, every page that sends a reader to Mynaportal also carries what it was written for (added 2026-12-26)."""

    WORDS = {"home.json": "8時30分", "moving.json": "8時30分", "moving-tenshutsu.json": "8時30分", "nenmatsu-nenshi.json": "8時30分",
             "life-taishoku.json": "窓口か郵送で手続き", "kakutei-shinkoku-junbi.json": "マイナポータル連携で取り込めない"}

    @staticmethod
    def missing(texts):
        return sorted(name for name, word in MynaportalStop.WORDS.items() if word not in texts.get(name, ""))

    def test_notice_pages(self):
        from sites.kurashi.gen import outage
        if not outage.SEEN:
            self.skipTest("the notice was removed")
        self.assertEqual(self.missing({n: (SITE / "content" / n).read_text(encoding="utf-8") for n in self.WORDS}), [])

    def test_negative_a_page_without_the_words_is_caught(self):
        self.assertEqual(self.missing({}), sorted(self.WORDS))

if __name__ == "__main__":
    unittest.main()


class CheckLedger(unittest.TestCase):
    """The check day of a page comes from gen/checks.py (never typed), and a failed fetch is never counted as 'no change'."""

    def test_page_check_day_is_the_ledger_day(self):
        from sites.kurashi.gen import checks
        for f in (SITE / "content").glob("*.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            self.assertEqual(d["data_basis"], checks.label(checks.checked_day(d["path"])) + "確認", d["path"])

    def test_ledger_paths_are_pages(self):
        from sites.kurashi.gen import checks
        paths = {json.loads(f.read_text(encoding="utf-8"))["path"] for f in (SITE / "content").glob("*.json")}
        for day, ps in checks.CHECKED_ON.items():
            self.assertTrue(set(ps) <= paths, (day, set(ps) - paths))

    def test_open_failures_are_found(self):
        from sites.kurashi.gen import checks
        old = checks.FETCH_LOG
        try:
            checks.FETCH_LOG = [("2026-11-15", "A", "x", "failed", "n")]
            self.assertEqual(len(checks.open_failures()), 1)           # the negative case: an unfetched source stays open
            checks.FETCH_LOG = [("2026-11-15", "A", "x", "failed", "n"), ("2026-11-16", "A", "y", "ok", "n")]
            self.assertEqual(checks.open_failures(), [])
            checks.FETCH_LOG = [("2026-11-15", "A", "x", "failed", "n"), ("2026-11-16", "A", "y", "top", "n")]
            self.assertEqual(len(checks.open_failures()), 1)           # the negative case: reading only the top page does not close it
        finally:
            checks.FETCH_LOG = old


class TokushuPublished(unittest.TestCase):
    """The special page for the 令和8年分 return is out: no page may still say it is not, and the day it was confirmed comes from the ledger."""

    @staticmethod
    def problem(page_text, day):
        from sites.kurashi.gen import checks
        if "特集ページは、まだ" in page_text or "時点で未掲載" in page_text:
            return "the page still says the special page is not published"
        return "" if f"{checks.label(day)}確認" in page_text else "the page does not show the ledger day"

    def test_pages_follow_the_ledger(self):
        from sites.kurashi.gen import checks
        for name in ("kakutei-shinkoku.json", "home.json"):
            text = (SITE / "content" / name).read_text(encoding="utf-8")
            self.assertEqual(self.problem(text, checks.TOKUSHU_SEEN), "", name)

    def test_negative_the_old_note_is_caught(self):
        self.assertTrue(self.problem("2026年11月28日時点で未掲載(2026年12月1日確認)", "2026-12-01"))
        self.assertTrue(self.problem("特集ページは、まだ出ていません。2026年12月1日確認", "2026-12-01"))
        self.assertTrue(self.problem("2026年11月3日確認", "2026-12-01"))


class HeadingBreaks(unittest.TestCase):
    """Every article heading lists where it may break on a phone (shell.H1_BREAKS); a new or changed heading without it would be cut inside a word."""

    @staticmethod
    def load():
        spec = importlib.util.spec_from_file_location("_kurashi_shell_test", SITE / "shell.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m

    def missing(self, headings):
        known = self.load().H1_BREAKS
        return [h for h in headings if h not in known or any(len(x.strip()) > 13 for x in known[h])]

    def test_every_heading_is_listed(self):
        pages = [json.loads(f.read_text(encoding="utf-8")) for f in (SITE / "content").glob("*.json")]
        self.assertEqual(self.missing([p["h1"] for p in pages if p["path"] != "/"]), [])

    def test_negative_a_new_heading_is_found(self):
        self.assertEqual(self.missing(["まだ区切りのない新しい見出し"]), ["まだ区切りのない新しい見出し"])

    def test_the_space_stays_outside_the_box(self):
        got = self.load().phrases("確定申告 いつまで。令和8年分の期間は2027年2月16日から3月15日")
        self.assertIn('<span class="heading-phrase">確定申告</span> <span class="heading-phrase">いつまで。</span>', got)
        self.assertIn('<span class="heading-phrase">2月16日から</span>', got)


class DeathReportStartDay(unittest.TestCase):
    """The death report counts from the day the death became known; the holiday page must not lump it with 'the day it happened'."""

    @staticmethod
    def problem(text):
        return "死亡届" in text and ("事件が起きた日から" in text or "死亡の事実を知った日" not in text)

    def test_holiday_page(self):
        self.assertFalse(self.problem((SITE / "content" / "nenmatsu-nenshi.json").read_text(encoding="utf-8")))

    def test_negative_the_old_sentence_is_caught(self):
        self.assertTrue(self.problem("死亡届は7日。戸籍の届出は、届出期間を事件が起きた日から数えます。"))


class StaleFailures(unittest.TestCase):
    """A source that failed on 3 different days and was never read since is flagged (negative cases included)."""

    def test_stale_failures(self):
        from sites.kurashi.gen import checks
        old = checks.FETCH_LOG
        try:
            f = lambda d: (d, "A", "x", "failed", "n")
            checks.FETCH_LOG = [f("2026-11-15"), f("2026-11-16"), f("2026-11-17")]
            self.assertEqual([w for w, _ in checks.stale_failures()], ["A"])      # 3 days
            checks.FETCH_LOG = [f("2026-11-15"), f("2026-11-16")]
            self.assertEqual(checks.stale_failures(), [])                         # 2 days: not yet
            checks.FETCH_LOG = [f("2026-11-15"), f("2026-11-16"), ("2026-11-17", "A", "y", "ok", "n"), f("2026-11-18")]
            self.assertEqual(checks.stale_failures(), [])                         # a later read closes the count
            checks.FETCH_LOG = [f("2026-11-15"), f("2026-11-16"), ("2026-11-17", "A", "y", "top", "n"), f("2026-11-18")]
            self.assertEqual(len(checks.stale_failures()), 1)                     # reading only the top page does not
        finally:
            checks.FETCH_LOG = old

    def test_real_log_warns_not_fails(self):
        import warnings
        from sites.kurashi.gen import checks
        for what, days in checks.stale_failures():
            warnings.warn(f"kurashi: {what} は {len(days)}日取得できていない({', '.join(days)}):別の経路で読む", stacklevel=1)


class RecordsStayPrivate(unittest.TestCase):
    """Owner 2026-12-01 (D41): the log of the fetches and the notes of what was read are not in the public repository, and no new source address is added to it.
    Owner D42: a public source record is an id and the day it was read; who it is, its title and its address are private."""

    ADDRESS = re.compile(r"https?://")

    @classmethod
    def ledger_problems(cls, source: str) -> list:
        out = []
        if cls.ADDRESS.search(source):
            out.append("an address")
        if re.search(r"""\(\s*["']\d{4}-\d\d-\d\d["']\s*,""", source):
            out.append("a fetch log row")
        block = re.search(r"CHECKED_ON = \{.*?\n\}", source, re.S)
        if block and "#" in block.group(0):
            out.append("a note beside a checked page")
        return out

    PUBLIC_KEYS = {"site.json": {"fetched"}, "guides/_site.json": {"checkedAt"}}

    @classmethod
    def record_problems(cls, records: dict, allowed: set) -> list:
        return [f"{k}: {sorted(set(v) - allowed)}" for k, v in records.items() if set(v) - allowed or cls.ADDRESS.search(json.dumps(v))]

    def test_the_ledger_file_holds_no_record(self):
        self.assertEqual(self.ledger_problems((SITE / "gen" / "checks.py").read_text(encoding="utf-8")), [])

    def test_public_source_records_hold_only_the_id_and_the_day(self):
        for rel, allowed in self.PUBLIC_KEYS.items():
            records = json.loads((SITE / rel).read_text(encoding="utf-8"))["sources"]
            self.assertTrue(records, rel)
            self.assertEqual(self.record_problems(records, allowed), [], rel)

    def test_the_generator_holds_ids_only(self):
        self.assertTrue(all(re.fullmatch(r"[a-z0-9_]+", x) for x in common.SOURCES))
        self.assertIsNone(self.ADDRESS.search((SITE / "gen" / "common.py").read_text(encoding="utf-8")))

    def test_negative_a_record_put_back_is_found(self):
        self.assertEqual(self.ledger_problems('FETCH_LOG = [\n    ("2026-12-02", "x", "y", "ok", "z"),\n]'), ["a fetch log row"])
        self.assertEqual(self.ledger_problems('x = "https://example.test/a"'), ["an address"])
        self.assertEqual(self.ledger_problems('CHECKED_ON = {\n    "2026-12-02": ["/x/",  # read\n    ],\n}'), ["a note beside a checked page"])
        self.assertTrue(self.record_problems({"a": {"fetched": "2026-11-03", "url": "https://example.test/a"}}, {"fetched"}))
        self.assertTrue(self.record_problems({"a": {"checkedAt": "2026-11-13", "name": "x"}}, {"checkedAt"}))
        self.assertTrue(self.record_problems({"a": {"fetched": "http://example.test/b"}}, {"fetched"}))
        self.assertEqual(self.record_problems({"a": {"fetched": "2026-11-03"}}, {"fetched"}), [])

    def test_the_log_is_read_from_the_private_folder_and_is_empty_without_it(self):
        from sites.kurashi.gen import checks
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(checks.load_fetch_log(Path(d)), [])
            (Path(d) / "fetch_log.json").write_text('[["2026-12-02", "A", "x", "failed", "n"]]', encoding="utf-8")
            self.assertEqual(checks.load_fetch_log(Path(d)), [("2026-12-02", "A", "x", "failed", "n")])


class SourceRecords(unittest.TestCase):
    """The address of every source is checked where the private records are (owner D42): on this PC, before a publish. GitHub has no private folder and skips it."""

    ON_GITHUB = "kurashi source addresses are checked on the owner's PC"   # listed in tests/run_tests.py ALLOWED_SKIPS (owner D43)

    def test_the_skip_on_github_is_the_one_the_gate_allows(self):
        from tests import run_tests
        self.assertIn(self.ON_GITHUB, run_tests.ALLOWED_SKIPS)
        self.assertFalse(any(k in "the private records are not on GitHub" for k in run_tests.ALLOWED_SKIPS))

    @staticmethod
    def problems(public_ids, records: dict) -> list:
        return [i for i in public_ids if not str(records.get(i, {}).get("url", "")).startswith("https://")]

    def test_every_source_has_an_https_address(self):
        from sites.kurashi.gen import checks
        f = checks.private_dir() / "sources.json"
        if not f.is_file():
            if os.environ.get("GITHUB_ACTIONS") == "true":
                self.skipTest(self.ON_GITHUB)
            self.fail(f"the private source records were not found: {f}")
        private = json.loads(f.read_text(encoding="utf-8"))
        for rel, key in (("site.json", "site"), ("guides/_site.json", "guides")):
            ids = list(json.loads((SITE / rel).read_text(encoding="utf-8"))["sources"])
            self.assertEqual(self.problems(ids, private[key]), [], rel)

    def test_negative_a_missing_or_plain_address_is_found(self):
        records = {"a": {"url": "https://example.test/a"}, "b": {"url": "http://example.test/b"}, "c": {}}
        self.assertEqual(self.problems(["a", "b", "c", "d"], records), ["b", "c", "d"])


class CheckDayInBuiltPages(unittest.TestCase):
    """Every page of the ledger shows the ledger's day in the built HTML (the content pages and the guide pages differ in where they show it)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "out"
        newsite.main_build(SITE, ["--out", str(cls.out), "--release", "--strict-seo"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @staticmethod
    def shown_days(html: str) -> set[str]:
        """the check days a page shows: '確認日：2026-11-15' / 'に公式情報と照合' / '2026年11月15日確認' / '確認日 2026年11月15日'"""
        iso = set(re.findall(r"確認日：(\d{4}-\d{2}-\d{2})", html)) | set(re.findall(r"このガイドは(\d{4}-\d{2}-\d{2})に公式情報と照合", html))
        for m in re.finditer(r"(?:(\d{4})年(\d{1,2})月(\d{1,2})日確認)|(?:確認日[ ：](\d{4})年(\d{1,2})月(\d{1,2})日)", html):
            g = [x for x in m.groups() if x]
            iso.add(f"{int(g[0]):04d}-{int(g[1]):02d}-{int(g[2]):02d}")
        return iso

    def page_html(self, path: str) -> str:
        return (self.out / path.strip("/") / "index.html").read_text(encoding="utf-8") if path != "/" else (self.out / "index.html").read_text(encoding="utf-8")

    def test_ledger_pages_show_the_ledger_day_and_no_older_day(self):
        from sites.kurashi.gen import checks
        for day, paths in checks.CHECKED_ON.items():
            for path in paths:
                if path == "/":
                    continue          # the home page shows the holiday check day, which is a different check
                shown = self.shown_days(self.page_html(path))
                want = checks.checked_day(path)
                self.assertIn(want, shown, f"{path}: the ledger day {want} is not shown (shown: {shown})")
                self.assertFalse({s for s in shown if s < want}, f"{path}: an older check day is shown next to {want}: {shown}")

    def test_negative_an_old_day_is_detected(self):
        self.assertEqual(self.shown_days("<span>確認日：2026-11-13</span>"), {"2026-11-13"})
        self.assertEqual(self.shown_days("2026年11月3日確認"), {"2026-11-03"})
        self.assertEqual(self.shown_days("<span>確認日：2026年11月15日</span>"), {"2026-11-15"})


class AnswerFirst(unittest.TestCase):
    """A page searched for a date shows its own tables before the general preparation blocks."""

    @staticmethod
    def article_comes_first(html: str) -> bool:
        a, b = html.find('<section id="s0"'), html.find('<section id="preparation"')
        return 0 <= a < b

    def test_year_end_page_answers_before_the_general_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            newsite.main_build(SITE, ["--out", str(out), "--release", "--strict-seo"])
            self.assertTrue(self.article_comes_first((out / "nenmatsu-nenshi" / "index.html").read_text(encoding="utf-8")))

    def test_negative_the_old_order_is_detected(self):
        self.assertFalse(self.article_comes_first('<section id="preparation"></section><section id="s0"></section>'))
        self.assertFalse(self.article_comes_first('<section id="preparation"></section>'))
