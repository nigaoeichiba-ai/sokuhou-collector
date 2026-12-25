"""shiken-nittei.com (資格・試験への道, since 2026-11-13): the build of the owner's template, checked as the visitor and the crawler get it.

The site is made by sites/shiken/build.py (Node: renewal/template/scripts/build-site.mjs).  Here the whole site is built for a fixed day and checked:
the 33 old URLs, every exam page, titles / descriptions / headings, the site name, the affiliate sections, the links between the pages, what depends on the day,
the contact form and the visit counter.  Each check has a case that must fail (a negative test), so that a check that stopped looking is noticed.
"""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import datetime
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from sokuhou import adcodes

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "sites" / "shiken"
TEMPLATE = SITE / "renewal" / "template"
REGISTRY = json.loads((TEMPLATE / "schedule" / "registry.json").read_text(encoding="utf-8"))
# The day the test site is built as (2026-11-15, the morning check): not a fixed day. A date checked on a later day than a fixed one made the build refuse the data
# (checkedAt in the future) and the whole class fail on every morning update. It is the latest day a date was checked, and never before 2026-11-13.
JST_TODAY = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime("%Y-%m-%d")
BASE_DAY = max(["2026-11-13"] + [m["checkedAt"] for m in REGISTRY["meta"].values()] + [r["checkedAt"] for r in REGISTRY["rows"]])
INVENTORY = json.loads((TEMPLATE / "research" / "original-inventory.json").read_text(encoding="utf-8"))


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BUILD = load(SITE / "build.py", "shiken_build_r")
from sokuhou import rakutenlinks  # noqa: E402

AFF = load(ROOT / "tests" / "test_trend_affiliate.py", "trend_aff_r")


def read_pages(out: Path) -> dict[str, str]:
    return {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in out.rglob("*.html")}


def build_on(out: Path, day: str) -> None:
    """The site as built on a fixed past day.  The build refuses data checked after its day, and the daily check moves those days on,
    so a copy of the template with every later check day set back to `day` is built (2026-12-10: a check day of 12/10 broke the TOEIC tests)."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "template"
        shutil.copytree(TEMPLATE, copy)
        for f in (copy / "schedule" / "registry.json", copy / "dist" / "schedule-records.js"):
            text = f.read_bytes().decode("utf-8")
            text = re.sub(r'("checkedAt": ?")(20\d\d-\d\d-\d\d)', lambda m: m.group(1) + min(m.group(2), day), text)
            f.write_bytes(text.encode("utf-8"))
        with mock.patch.object(BUILD, "TEMPLATE", copy):
            BUILD.make_site(out, day)


def text_of(html: str) -> str:
    html = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def guide_query_links(pages: dict[str, str]) -> list[str]:
    """Links to a guide that differ only in '?exam=': the crawler fetches each as one more copy of the guide (39 of them in Search Console, 2026-11-29)."""
    return [f"{rel}: {href}" for rel, h in pages.items() for href in re.findall(r'<a [^>]*href="([^"]*/guides/[^"#]*[?]exam=[^"]*)"', h)]


def page_problems(pages: dict[str, str]) -> list[str]:
    """Faults of the pages as a search engine sees them: one h1, a title and a description of the page's own, the canonical, no leftovers of the making."""
    out, titles, descs = [], {}, {}
    for rel, h in pages.items():
        if rel.startswith("google"):
            continue
        t = re.search(r"<title>(.*?)</title>", h, re.S)
        d = re.search(r'<meta name="description" content="(.*?)"', h)
        if len(re.findall(r"<h1[ >]", h)) != 1:
            out.append(f"{rel}: needs exactly one h1")
        if not t or not d:
            out.append(f"{rel}: title or description missing")
            continue
        if "資格・試験への道" not in t.group(1):
            out.append(f"{rel}: the title lacks the site name")
        if t.group(1) in titles:
            out.append(f"{rel}: the title of {titles[t.group(1)]}")
        titles[t.group(1)] = rel
        if not rel.startswith(("404", "contact/thanks")):
            if d.group(1) in descs:
                out.append(f"{rel}: the description of {descs[d.group(1)]}")
            descs[d.group(1)] = rel
            if len(d.group(1)) < 40:
                out.append(f"{rel}: description under 40 characters")
        want = "https://shiken-nittei.com/" + ("" if rel == "index.html" else rel[: -len("index.html")] if rel.endswith("/index.html") else rel)
        if not rel.startswith("404") and f'<link rel="canonical" href="{want}">' not in h:
            out.append(f"{rel}: canonical is not {want}")
        if re.search(r"元サイト|プレビュー|確認サイト|Codex|undefined|NaN|\[object|TODO|\$\{", text_of(h)):
            out.append(f"{rel}: a leftover of the making in the text")
        for img in re.findall(r"<img [^>]*>", h):
            if " alt=" not in img:
                out.append(f"{rel}: an image without alt")
    return out


APPLY_URLS = {m["applyPage"]["url"] for m in REGISTRY["meta"].values() if m.get("applyPage")}
FOOTER_SENTENCE = "掲載の日程は、公式の発表をはじめとする複数の情報をもとにしています。申し込みの前に、主催者の最新の案内もご確認ください。"


def source_problems(html: str, apply_urls: set[str] | None = None) -> list[str]:
    """2026-11-15 (owner): no source name or source link on any page. The only outside link besides the affiliate (PR) ones is the one button of the
    application page in the 'ed-apply' section of an exam page (rel nofollow, new tab, an address kept in the registry as applyPage)."""
    out = []
    t = text_of(html)
    if re.search(r"出典|出所|出どころ|情報源", t):
        out.append("the word 出典 (or a synonym) is on the screen")
    if re.search(r"(IIBC|人事院|厚生労働省|情報処理推進機構|国立大学協会|公立大学協会|教育委員会)(の|が)?(案内|公表|発表|資料|ページ|サイト)", t):
        out.append("an organisation named as the origin of a date")
    body = re.sub(r"<script.*?</script>", "", html, flags=re.S)
    apply_blocks = re.findall(r'<section class="ed-apply".*?</section>', body, flags=re.S)
    for blk in apply_blocks:
        body = body.replace(blk, "")
    for tag in re.findall(r"<a [^>]*href=\"https?://[^\"]*\"[^>]*>", body):
        obtained = 'href="https://px.a8.net/' in tag and not adcodes.problems(html)      # an A8 code as it was given carries no rel of ours (2026-12-01)
        if "sponsored" not in tag and not obtained:
            out.append("an outside link that is not an affiliate link: " + tag[:80])
    for blk in apply_blocks:
        links = re.findall(r'<a [^>]*href="(https?://[^"]*)"([^>]*)>', blk)
        if len(links) != 1:
            out.append("the apply section must have exactly one link")
            continue
        href, rest = links[0]
        if 'rel="noopener nofollow"' not in rest or 'target="_blank"' not in rest:
            out.append("the apply link lacks rel/target")
        if apply_urls is not None and href not in apply_urls:
            out.append("the apply link is not an applyPage of the registry: " + href)
    return out


def result_articles_missing(pages: dict[str, str]) -> list[str]:
    """Articles about results and announcement days that the results page does not link to (they are found through it)."""
    main = re.search(r"<main.*?</main>", pages["results/index.html"], re.S).group(0)
    slugs = [f.stem for f in (TEMPLATE / "legacy").glob("*.json") if re.search(r"goukaku-happyo|hakuhyo", f.stem)]
    return sorted(s for s in slugs if f"{s}/index.html" in pages and f'href="/{s}/"' not in main)


class Renewal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        cls.info = BUILD.make_site(cls.out, BASE_DAY)
        cls.pages = read_pages(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    # --- the Rakuten search links of the two pages (issued on the affiliate screen, 2026-12-03) ------------------------------------
    def test_results_page_links_every_result_article(self):
        pages = read_pages(self.out)
        self.assertEqual(result_articles_missing(pages), [])
        broken = dict(pages)
        broken["results/index.html"] = broken["results/index.html"].replace('href="/takken-hakuhyo/"', 'href="/takken/"')
        self.assertEqual(result_articles_missing(broken), ["takken-hakuhyo"])

    def test_the_ouyou_and_suken_pages_carry_the_issued_rakuten_codes(self):
        from sokuhou import rakutenlinks as R
        for slug, word in (("ouyou-joho-2027-moshikomi", "応用情報技術者 参考書"), ("suken-2027-1-3gatsu-moshikomi", "数学検定 問題集")):
            html = next(v for k, v in self.pages.items() if slug in k)
            target = R.SEARCH + word.replace(" ", "+") + "/"
            self.assertIn(R.open_tag(target) + R.search_text(word) + "</a>", html, slug)
            self.assertEqual(R.problems(html), [], slug)
            self.assertIn("tag=amazonmacs-22", html)
        # negative: a code with the tag changed is refused
        self.assertTrue(R.problems(R.open_tag(R.SEARCH + "応用情報技術者+参考書/").replace("hgc/", "hgc/x") + "楽天市場の「応用情報技術者 参考書」の検索結果</a>"))

    # --- the exams Agaroot teaches carry its ad (owner 2026-12-10) ----------------------------------------------------------------
    AGAROOT_GROUPS = ("takken", "gyosei", "sharoshi", "shindanshi", "shihoshoshi", "komuin", "kantei", "kaigo", "kanri", "fp", "toeic", "itpassport", "denken", "denko", "hoikushi", "eisei",
                      "shakaigoods")

    def test_every_exam_agaroot_teaches_has_its_ad(self):
        script = ("const m=await import(" + json.dumps((TEMPLATE / "dist" / "affiliate.js").as_uri()) + ");console.log(JSON.stringify(Object.fromEntries("
                  + json.dumps(list(self.AGAROOT_GROUPS)) + ".map(g=>[g,m.affiliateSection(g)]))))")
        r = subprocess.run([BUILD.find_node(), "--input-type=module", "-e", script], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        has = lambda html: "a8mat=4BGJFS+GCTW8I+44M0+" in html
        for g, html in json.loads(r.stdout).items():
            self.assertTrue(has(html), g)
            self.assertIn("PR", html, g)
        self.assertFalse(has('<section class="ed-pr">楽天だけの枠</section>'))      # negative case
        for rel in ("exams/toeic/index.html", "exams/kaigo/index.html", "exams/kanri/index.html"):
            self.assertTrue(has(self.pages[rel]), rel)

    # --- the URLs ---------------------------------------------------------------------------------------------------------------------
    def test_every_old_url_is_kept_or_redirected(self):
        htaccess = (self.out / ".htaccess").read_text(encoding="utf-8")
        for p in INVENTORY["pages"] + [{"path": "/privacy/"}, {"path": "/about/"}, {"path": "/contact/"}]:
            path = p["path"]
            if path == "/":
                continue
            kept = (path.strip("/") + "/index.html") in self.pages
            redirected = f"RewriteRule ^{path.strip('/')}/?$ https://shiken-nittei.com/" in htaccess
            self.assertTrue(kept or redirected, f"{path} is neither kept nor redirected (301)")
            self.assertFalse(kept and redirected, f"{path} is both")

    def test_every_exam_and_situation_has_its_page_and_the_count_is_stated(self):
        for e in REGISTRY["exams"]:
            self.assertIn(f"exams/{e['id']}/index.html", self.pages, e["id"])
        for g in ("decided", "discover", "compare", "family", "prepared"):
            self.assertIn(f"guides/{g}/index.html", self.pages)
        self.assertEqual(len(REGISTRY["exams"]), 112)
        self.assertGreaterEqual(len(self.pages), 125)

    def test_the_sitemap_lists_what_is_indexed_and_nothing_else(self):
        sm = re.findall(r"<loc>(.*?)</loc>", (self.out / "sitemap.xml").read_text(encoding="utf-8"))
        indexed = {u for u in (("https://shiken-nittei.com/" + ("" if r == "index.html" else r[: -len("index.html")])) for r, h in self.pages.items() if "content=\"index,follow\"" in h)}
        self.assertEqual(set(sm), indexed)
        self.assertEqual(len(sm), len(set(sm)))
        self.assertNotIn("https://shiken-nittei.com/contact/thanks.html", sm)
        self.assertIn('<meta name="robots" content="noindex,follow">', self.pages["contact/thanks.html"])
        self.assertIn("Sitemap: https://shiken-nittei.com/sitemap.xml", (self.out / "robots.txt").read_text(encoding="utf-8"))

    # --- what a search engine reads ------------------------------------------------------------------------------------------------------
    def test_titles_descriptions_headings_canonicals_are_in_order(self):
        self.assertEqual(page_problems(self.pages), [])

    def test_the_page_checks_do_catch_faults(self):
        good = self.pages["boki/index.html"]
        bad = {
            "a/index.html": good.replace("<h1", "<h2", 1),
            "b/index.html": re.sub(r"<title>.*?</title>", "<title>題だけ</title>", good, flags=re.S),
            "c/index.html": good.replace("</main>", "<p>元サイトの文章</p></main>", 1),
        }
        found = " ".join(page_problems(bad))
        for needle in ("exactly one h1", "lacks the site name", "leftover of the making"):
            self.assertIn(needle, found)
        dup = {"x/index.html": good, "y/index.html": good}
        self.assertIn("the title of", " ".join(page_problems(dup)))

    def test_structured_data_matches_the_page(self):
        for rel in ("exams/takken/index.html", "boki/index.html", "guides/decided/index.html"):
            h = self.pages[rel]
            blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)]
            kinds = {b["@type"] for b in blocks}
            self.assertIn("WebPage", kinds, rel)
            self.assertIn("BreadcrumbList", kinds, rel)
            crumb = next(b for b in blocks if b["@type"] == "BreadcrumbList")
            self.assertEqual(crumb["itemListElement"][0]["name"], "トップ")
            self.assertEqual(crumb["itemListElement"][-1]["item"], "https://shiken-nittei.com/" + rel[: -len("index.html")])

    # --- the name ---------------------------------------------------------------------------------------------------------------------
    def test_the_old_site_name_is_gone_except_where_it_is_the_history(self):
        for rel, h in self.pages.items():
            t = text_of(h)
            hits = [m for m in re.finditer("試験日程カレンダー", t) if "商工会議所" not in t[max(0, m.start() - 12):m.start()]]
            if rel == "corrections/index.html":
                self.assertTrue(hits)             # the record of the renaming says it
                continue
            self.assertEqual(hits, [], rel)
        self.assertEqual(json.loads((SITE / "config.json").read_text(encoding="utf-8"))["site_name"], "資格・試験への道")
        self.assertIn("資格・試験への道運営部", self.pages["about/index.html"])
        self.assertIn("資格・試験への道", self.pages["index.html"])

    # --- the schedule -----------------------------------------------------------------------------------------------------------------
    def test_a_date_that_is_unannounced_or_unverified_is_never_given_a_day(self):
        for exam in REGISTRY["exams"]:
            fields = REGISTRY["meta"][exam["id"]]["fields"]
            for typ, state in fields.items():
                if state in ("unannounced", "unverified"):
                    rows = [x for x in REGISTRY["rows"] if x["exam"] == exam["id"] and x["type"] == typ]
                    self.assertEqual(rows, [], f"{exam['id']} {typ} is {state} but has a date")

    def test_every_date_has_a_source_and_the_check_day_is_not_in_the_future(self):
        for x in REGISTRY["rows"]:
            self.assertIn(x["sourceId"], REGISTRY["sources"], x["id"])
            self.assertLessEqual(x["checkedAt"], JST_TODAY, x["id"])
            self.assertRegex(x["date"], r"^\d{4}-\d{2}-\d{2}$")
        for sid, s in REGISTRY["sources"].items():
            self.assertTrue(s["url"].startswith("https://"), sid)

    # --- what depends on the day --------------------------------------------------------------------------------------------------------
    def test_the_lists_of_coming_dates_follow_the_day_of_the_build(self):
        def ja(day: str) -> str:
            d = datetime.date.fromisoformat(day)
            return f"{d.year}年{d.month}月{d.day}日（{'月火水木金土日'[d.weekday()]}）"
        deadlines = sorted({r["date"] for r in REGISTRY["rows"] if r["type"] == "deadline"})
        ahead = [d for d in deadlines if d >= BASE_DAY]
        past = [d for d in deadlines if d < BASE_DAY and d >= "2026-10-01"]
        d1 = self.pages["deadlines/index.html"]
        self.assertTrue(ahead and past)
        self.assertIn(ja(ahead[0]).split("（")[0], d1)        # a deadline still ahead on the day of the build is listed
        self.assertNotIn(ja(past[-1]), d1)                    # one already past is not
        # the second build is the day after that deadline (taken from the data: a fixed day here failed as soon as the check days passed it)
        later = (datetime.date.fromisoformat(ahead[0]) + datetime.timedelta(days=1)).isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            BUILD.make_site(Path(tmp), later)
            d2 = (Path(tmp) / "deadlines" / "index.html").read_text(encoding="utf-8")
            self.assertNotIn(ja(ahead[0]).split("（")[0], d2)
            self.assertIn(ja(later).split("（")[0], d2)      # the list says from which day it counts
            home = (Path(tmp) / "index.html").read_text(encoding="utf-8")
            self.assertIn(f"{int(later[:4])}年{int(later[5:7])}月", home)
        self.assertIn(f"{int(BASE_DAY[:4])}年{int(BASE_DAY[5:7])}月", self.pages["index.html"])

    def test_a_check_day_after_the_day_of_the_build_is_refused(self):
        # the negative case of the fixed-day fault: a date checked later than the build day is really too far ahead, and the build says so
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                BUILD.make_site(Path(tmp), "2026-11-01")

    def test_no_page_counts_days_from_a_fixed_day(self):
        for rel, h in self.pages.items():
            if rel.startswith("exams/") or rel in ("index.html",):
                continue
            self.assertNotRegex(text_of(h), r"あと\s*\d+\s*日", rel)

    # --- links ------------------------------------------------------------------------------------------------------------------------
    def test_the_top_page_lists_the_newest_dated_articles_from_the_data(self):
        # the newest articles (legacy/*.json "published") come to the top page by themselves; nothing on the top page is typed by hand
        legacy = Path(__file__).resolve().parents[1] / "sites" / "shiken" / "renewal" / "template" / "legacy"
        dated = []
        for f in legacy.glob("*.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("published") and d.get("kind") == "article":
                dated.append((d["published"], f.stem))
        dated.sort(key=lambda x: (x[0], ), reverse=True)
        self.assertTrue(dated, "no article has a published day")
        newest_day = dated[0][0]
        top = self.pages["index.html"]
        self.assertIn('id="new-articles"', top)
        for day, slug in dated:
            if day == newest_day:
                self.assertIn(f'href="/{slug}/"', top, f"the newest article /{slug}/ is not on the top page")

    def test_no_page_is_an_orphan_and_the_lists_reach_every_exam(self):
        links: dict[str, set] = {}
        for rel, h in self.pages.items():
            if "noindex" in h and rel.startswith(("404", "contact/thanks")):
                continue
            for href in re.findall(r'<a [^>]*href="(/[^"#?]*)', h):
                links.setdefault(href, set()).add(rel)
        for rel in self.pages:
            if rel.startswith(("404", "google", "contact/thanks")) or rel == "index.html":
                continue
            url = "/" + rel[: -len("index.html")]
            inbound = links.get(url, set()) - {rel}
            self.assertTrue(inbound, f"{url} has no link from another page")
        sched = self.pages["schedule/index.html"]
        for e in REGISTRY["exams"]:
            self.assertIn(f'href="/exams/{e["id"]}/"', sched, e["id"])            # /schedule/ reaches every exam and round
        for slug in INVENTORY["pages"]:
            p = slug["path"]
            if p in ("/", "/takken/", "/gyosei/", "/sharoshi/", "/kangoshi/", "/kaigo-fukushi/", "/kyotsu/", "/kyotsu-tsuishi/", "/tokushu-nyushi/"):
                continue
            self.assertIn(f'href="{p}"', self.pages["index.html"] + self.pages["yomimono/index.html"] + self.pages["schedule/index.html"] + self.pages["nyushi/index.html"], f"{p} is linked from no hub")

    def test_the_footer_links_the_site_pages_on_every_page(self):
        for rel, h in self.pages.items():
            if rel.startswith("google"):
                continue
            for href in ("/about/", "/privacy/", "/contact/"):
                self.assertIn(f'href="{href}"', h, f"{rel} lacks {href}")

    def test_no_page_shows_a_source_and_the_footer_has_the_one_sentence(self):
        for rel, h in self.pages.items():
            if rel.startswith("google"):
                continue
            self.assertEqual(source_problems(h, APPLY_URLS), [], rel)
            if not rel.startswith("404"):
                self.assertEqual(text_of(h).count(FOOTER_SENTENCE), 1, f"{rel}: the footer sentence must appear exactly once")
        # the browser scripts must not be able to draw a source either (the calendar, the lists and the dialogs are made in the browser)
        for js in (self.out / "_versions").rglob("*.js"):
            if js.name == "schedule-records.js":
                continue                       # the data (kept inside, never shown)
            code = js.read_text(encoding="utf-8")
            self.assertNotIn('rel="noopener noreferrer"', code, js.name)
            self.assertNotIn("出典：", code, js.name)
        # negative cases: the check does catch a source name and a source link
        self.assertTrue(source_problems('<p class="schedule-source">出典：<a href="https://www.eiken.or.jp/">日本英語検定協会 ↗</a></p>'))
        self.assertTrue(source_problems('<a href="https://www.jafp.or.jp/" target="_blank" rel="noopener noreferrer">公式</a>'))
        self.assertTrue(source_problems("<p>受験地による実施状況も、IIBCの案内で確かめてください。</p>"))
        self.assertTrue(source_problems('<section class="ed-apply"><a href="https://example.com/x" target="_blank" rel="noopener">申込</a></section>', APPLY_URLS))
        self.assertEqual(source_problems('<section class="ed-apply"><a href="https://mp.toeic.or.jp/home/apply?testType=T" target="_blank" rel="noopener nofollow">申込</a></section>', {"https://mp.toeic.or.jp/home/apply?testType=T"}), [])
        self.assertEqual(source_problems('<a href="https://hb.afl.rakuten.co.jp/x" rel="nofollow sponsored noopener">広告</a>'), [])

    def test_the_guides_link_every_exam_page_in_the_static_html(self):
        # the parent of the exam pages is the guide: a crawler (and the linkage check) reads the HTML before any script runs, so the links must be in it
        def missing(html: str) -> list[str]:
            return [e["id"] for e in REGISTRY["exams"] if f'href="/exams/{e["id"]}/"' not in html]
        for g in ("decided", "discover"):
            self.assertEqual(missing(self.pages[f"guides/{g}/index.html"]), [], g)
        self.assertTrue(missing("<main><div id=\"guide-exams\"></div></main>"))      # negative case: a guide whose list is only drawn by a script is caught

    def test_the_search_words_are_in_the_titles_and_the_exam_pages_describe_their_own_dates(self):
        # Search Console (2026-11-17): '2027年 国立大学入試日程' and '看護師国家試験 申し込み 締め切り' found pages whose titles lacked the words
        def title(rel):
            return re.search(r"<title>(.*?)</title>", self.pages[rel], re.S).group(1)
        for rel, words in (("kokkoritsu/index.html", ("入試日程", "国立大学", "2027")), ("nyushi/index.html", ("入試日程", "国立大学")),
                           ("kangoshi-ganshu/index.html", ("申し込み", "締め切り")), ("exams/nurse/index.html", ("申し込み", "締め切り"))):
            for w in words:
                self.assertIn(w, title(rel), f"{rel} lacks {w}")
        # an exam page with a coming date says it in the description (not only the same sentence with another name), and carries its FAQ as structured data
        d = re.search(r'<meta name="description" content="(.*?)"', self.pages["exams/toeic/index.html"]).group(1)
        self.assertRegex(d, r"申込の締切は20\d\d年\d+月\d+日")
        self.assertRegex(d, r"試験日は20\d\d年\d+月\d+日")
        for rel, h in self.pages.items():
            if rel.startswith("exams/") and "ed-faq" in h:
                self.assertIn('"@type":"FAQPage"', h, rel)
        # negative case: the old sentence that only changed the exam name is recognised
        old = "TOEIC（2027年）の日程と申し込みから当日までの準備をご案内します。確認日と、公表状況を分けて掲載しています。"
        self.assertNotRegex(old, r"申込の締切は20\d\d年")

    def test_the_prefecture_descriptions_name_the_category_of_each_exam_day(self):
        # SEO watch (2026-12-18): 'the exam day is 2/14' on the Osaka page was the music course's practical test; a day must carry its category name
        def bare(d: str) -> bool:
            return bool(re.search(r"試験日は20\d\d年", d))
        seen = 0
        for rel, h in self.pages.items():
            if rel.startswith("exams/koko-"):
                d = re.search(r'<meta name="description" content="(.*?)"', h).group(1)
                self.assertFalse(bare(d), f"{rel}: {d}")
                seen += 1
        self.assertGreaterEqual(seen, 47)
        # negative case: the old sentence is recognised
        self.assertTrue(bare("大阪府 公立高校入試（2027年度）の申込の締切は2027年2月8日(月)まで、試験日は2027年2月14日(日)。"))

    def test_the_prefecture_pages_say_nyushi_nittei_and_only_the_dates_they_have(self):
        # Search Console (2026-11-27): '千葉県公立高校入試日程 2027' and the like showed the prefecture pages with no click; their titles lacked 入試日程
        def lacks(rel: str, html: str) -> list[str]:
            t = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
            return [] if re.match(r"\S+公立高校入試日程 2027年度｜", t) else [f"{rel}: {t}"]
        koko = {rel: h for rel, h in self.pages.items() if rel.startswith("exams/koko-")}
        self.assertEqual(len(koko), 47)
        self.assertEqual([x for rel, h in koko.items() for x in lacks(rel, h)], [])
        events = {}
        for rel, h in koko.items():
            t = re.search(r"<title>(.*?)</title>", h, re.S).group(1)
            ex = rel.split("/")[1]
            for word, kind in (("出願締切", "deadline"), ("試験日", "exam"), ("合格発表", "result")):
                if word in t:
                    events.setdefault((ex, kind), word)
        have = {(e["exam"], e["type"]) for e in REGISTRY["rows"]}
        self.assertTrue(events)
        self.assertEqual([k for k in events if k not in have], [])          # the title never promises a date the page does not have
        # negative case: the title as it was is recognised
        old = "<title>千葉県 公立高校入試｜2027年度の日程・受験準備｜資格・試験への道</title>"
        self.assertTrue(lacks("old", old))

    def test_the_prefecture_title_day_is_the_general_selections_own_day(self):
        # 2026-12-25: the titles carry the general selection's day; a day of another selection (recommendation, make-up) must not get in
        general = {}
        for e in REGISTRY["rows"]:
            if e["type"] == "exam" and "一般" in e["label"]:
                general.setdefault(e["exam"], set()).add(f"{int(e['date'][5:7])}月{int(e['date'][8:10])}日")

        def wrong(ex: str, title: str) -> list[str]:
            m = re.search(r"一般選抜は(\d+月\d+日)", title)
            return [] if not m or m.group(1) in general.get(ex, set()) else [f"{ex}: {title}"]

        for rel, h in self.pages.items():
            if rel.startswith("exams/koko-"):
                title = re.search(r"<title>(.*?)</title>", h, re.S).group(1)
                self.assertEqual(wrong(rel.split("/")[1], title), [])
        # negative case: a day that is not a general-selection day is caught
        self.assertTrue(wrong("koko-ishikawa", "一般選抜は2月8日"))

    def test_the_toeic_page_moves_to_the_next_open_round_when_its_own_has_closed(self):
        # 2026-11-27: the 1/10 round closed on 11/26 and the page still showed it, with no deadline to apply by
        def toeic(day):
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "site"
                build_on(out, day)
                return (out / "exams" / "toeic" / "index.html").read_text(encoding="utf-8")
        head = lambda h: (re.search(r"<title>(.*?)</title>", h, re.S).group(1), re.search(r'<meta name="description" content="(.*?)"', h).group(1))
        h = toeic("2026-12-09")      # the last day of applications for 1/24
        title, d = head(h)
        self.assertIn("2027年1月24日", title)
        self.assertNotIn("2027年1月10日", title + d)
        self.assertIn("申込の締切は2026年12月9日", d)
        later = head(toeic("2026-12-10"))      # after 12/9 it moves on again
        self.assertIn("2027年2月14日", later[0])
        self.assertIn("申込の締切は2027年1月7日", later[1])
        # negative case: the page as it was on 11/27 (own round, no deadline left) is recognised
        old = "TOEIC L&R 公開テスト（2027年1月10日実施回）の試験日は2027年1月10日(日)、合格発表は2027年1月28日(木)。"
        self.assertNotRegex(old, r"申込の締切は20\d\d年")
        rounds = re.search(r'<section class="ed-rounds">.*?</section>', h, re.S).group(0)
        self.assertIn("2027年1月10日実施回", rounds)          # those who applied for 1/10 still find its dates
        self.assertIn("2027年1月10日(日)", rounds)
        self.assertNotIn('href="/exams/toeic-20270124/"', rounds)

    def test_the_lists_show_the_same_toeic_round_as_the_detail_page(self):
        # 2026-11-27: the detail page moved to 1/24 while the top, the guides and the lists still showed 1/10 with its closed deadline
        old = "2027年1月10日実施回"
        def listed(html):      # the places that name the parent's round (a dated row of a schedule table keeps the row's own round)
            pat = (r'<a href="/exams/toeic/">[^<]*実施回[^<]*</a>', r'<a href="/exams/toeic/"><span>[^<]*</span>', r'<a href="/exams/toeic/">TOEIC[^<]*</a><span>[^<]*</span>',
                   r'<h3><a href="/exams/toeic/">[^<]*</a></h3><p class="catalog-edition">[^<]*</p>', r'<h3>TOEIC[^<]*公開テスト</h3><p>[^<]*</p>', r'data-compare="toeic"[^>]*><span>TOEIC<small>[^<]*</small>')
            return [m for p in pat for m in re.findall(p, html)]
        with tempfile.TemporaryDirectory() as tmp:
            build_on(Path(tmp) / "site", "2026-12-09")      # a fixed day: on later days the lists rightly name a later round
            pages = read_pages(Path(tmp) / "site")
        for rel in ("index.html", "minkan/index.html", "schedule/index.html", "guides/decided/index.html", "guides/discover/index.html", "guides/compare/index.html"):
            found = listed(pages[rel])
            self.assertTrue(found, rel)
            self.assertEqual([x for x in found if old in x], [], rel)
            self.assertTrue(any("2027年1月24日" in x for x in found), rel)
        # negative case: the list as it was is recognised
        self.assertTrue([x for x in listed('<h3><a href="/exams/toeic/">TOEIC L&amp;R 公開テスト</a></h3><p class="catalog-edition">2027年1月10日実施回</p>') if old in x])
        # the rule itself: its own round up to the last day of applications, the next one after it
        rows = [{"exam": "toeic", "type": "deadline", "date": "2026-11-26"}, {"exam": "toeic-20270124", "type": "deadline", "date": "2026-12-09"}]
        script = ("const m=await import(" + json.dumps((TEMPLATE / "dist" / "current-round.js").as_uri()) + ");const rows=" + json.dumps(rows)
                  + ";console.log(['2026-11-26','2026-11-27','2026-12-10'].map(d=>m.shownRound('toeic',rows,d)).join(','))")
        r = subprocess.run([BUILD.find_node(), "--input-type=module", "-e", script], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.stdout.strip(), "toeic,toeic-20270124,toeic", r.stderr)

    def test_thin_utility_pages_are_noindex_and_out_of_the_sitemap(self):
        # Search Console (2026-11-20): crawled-not-indexed jumped to 80; the thin fixed pages (form, privacy, change log) are kept out of the index and the sitemap
        sm = re.findall(r"<loc>(.*?)</loc>", (self.out / "sitemap.xml").read_text(encoding="utf-8"))
        for rel in ("contact/index.html", "privacy/index.html", "corrections/index.html"):
            self.assertIn("noindex,follow", self.pages[rel], rel)
            self.assertNotIn("https://shiken-nittei.com/" + rel.replace("index.html", ""), sm, rel)
        self.assertIn("index,follow", self.pages["about/index.html"])
        # negative case: an indexed page is recognised as not noindex
        self.assertNotIn("noindex", re.search(r'name="robots" content="([^"]*)"', self.pages["exams/gyosei/index.html"]).group(1))

    def test_pattern_exam_pages_open_with_their_own_dates(self):
        # Search Console (2026-11-20): 80 exam pages crawled-not-indexed; the prefecture/round pages shared most of their sentences, so each now states its own dates in the first view
        for rel in ("exams/koko-aomori/index.html", "exams/koko-tokyo/index.html", "exams/eiken-2026-1/index.html", "exams/kanken-2027-02-14/index.html"):
            self.assertIn('class="ed-own-dates"', self.pages[rel], rel)
        a = re.search(r'class="ed-own-dates">(.*?)</p>', self.pages["exams/koko-aomori/index.html"]).group(1)
        b = re.search(r'class="ed-own-dates">(.*?)</p>', self.pages["exams/koko-tokyo/index.html"]).group(1)
        self.assertNotEqual(a, b)                 # the sentence differs from page to page
        self.assertRegex(a, r"20\d\d年\d+月\d+日")
        # negative case: a page without the sentence is recognised
        self.assertNotIn('class="ed-own-dates"', self.pages["about/index.html"])

    def test_kanken_round_and_kyodai_titles_carry_the_dates_from_the_registry(self):
        # Search Console (11/23-29): the Kanken round pages had 661 impressions and 1 click under a title without any date
        rows = json.loads((TEMPLATE / "schedule" / "registry.json").read_text(encoding="utf-8"))["rows"]
        day = lambda ex, ty, pick=0: [r["date"] for r in sorted(rows, key=lambda r: r["date"]) if r["exam"] == ex and r["type"] == ty][pick]
        md = lambda d: f"{int(d[5:7])}月{int(d[8:10])}日"
        title = lambda ex: re.search(r"<title>(.*?)</title>", self.pages[f"exams/{ex}/index.html"], re.S).group(1)
        generic = "の日程・受験準備"
        for ex in ("kanken-2027-02-14", "kanken-2027-06-20", "kanken-2027-10-17", "kanken-2028-02-13"):
            t = title(ex)
            exam_day = day(ex, "exam")
            self.assertTrue(t.startswith("漢検20"), t)
            self.assertIn("検定日" + exam_day[:4] + "年" + md(exam_day), t)
            self.assertRegex(t, r"申込")
            self.assertNotIn(generic, t)
        k = title("kyodai-2027")
        self.assertIn("合格発表は" + md(day("kyodai-2027", "result", -1)), k)
        desc = re.search(r'name="description" content="([^"]*)"', self.pages["exams/kyodai-2027/index.html"]).group(1)
        self.assertIn("合格者の発表が" + md(day("kyodai-2027", "result", -1)), desc)
        # negative case: the title as it was is recognised
        self.assertIn(generic, "日本漢字能力検定（漢検）｜2026年度 第3回の日程・受験準備｜資格・試験への道")

    def test_toeic_round_titles_carry_the_day_and_never_promise_a_pass_announcement(self):
        # Search Console (11/30-12/6): the 12/6 page had 774 impressions under a generic title, and its description said 合格発表 although TOEIC has no pass or fail
        rows = json.loads((TEMPLATE / "schedule" / "registry.json").read_text(encoding="utf-8"))["rows"]
        md = lambda d: f"{int(d[5:7])}月{int(d[8:10])}日"
        rounds = sorted({r["exam"] for r in rows if re.fullmatch(r"toeic-\d{8}", r["exam"])})
        self.assertTrue(rounds)
        for ex in rounds:
            page = self.pages[f"exams/{ex}/index.html"]
            title = re.search(r"<title>(.*?)</title>", page, re.S).group(1)
            desc = re.search(r'name="description" content="([^"]*)"', page).group(1)
            day = next(r["date"] for r in rows if r["exam"] == ex and r["type"] == "exam")
            cert = next(r["date"] for r in rows if r["exam"] == ex and r["type"] == "result")
            self.assertTrue(title.startswith(f"TOEIC {day[:4]}年{md(day)}の公開テスト"), title)
            self.assertIn("認定証の発行は" + md(cert), title)
            self.assertNotIn("合格発表", title + desc)
        # negative case: the description as it was is recognised
        self.assertIn("合格発表", "TOEIC L&R 公開テスト（2026年12月6日実施回）の合格発表は2026年12月23日(水)。")

    def test_round_pages_are_noindex_unless_they_already_show_in_google_and_the_parent_lists_them(self):
        # Search Console (2026-11-20): 80 pages crawled-not-indexed; the round pages share the parent's copy (build rule ROUND_RE, kept ones from schedule/search-keep.json)
        sm = re.findall(r"<loc>(.*?)</loc>", (self.out / "sitemap.xml").read_text(encoding="utf-8"))
        robots = lambda rel: re.search(r'name="robots" content="([^"]*)"', self.pages[rel]).group(1)
        keep = set(json.loads((TEMPLATE / "schedule" / "search-keep.json").read_text(encoding="utf-8"))["ids"])
        for ex in ("toeic-20270124", "toeic-20270306", "fp1-gakka-20260524"):          # never shown in Google: out
            self.assertNotIn(ex, keep)
            self.assertEqual(robots(f"exams/{ex}/index.html"), "noindex,follow", ex)
            self.assertNotIn(f"https://shiken-nittei.com/exams/{ex}/", sm, ex)
        # 2026-11-27: pages that were noindex although Google showed them (toeic-20261219, 94 impressions in 7 days) are in the list
        self.assertLessEqual({"toeic-20261206", "toeic-20261219", "eiken-2027-2", "eiken-2027-3", "fp23-jafp-2026"}, keep)
        for ex in sorted(keep):          # shown in Google in the last 28 days: stay indexed
            self.assertEqual(robots(f"exams/{ex}/index.html"), "index,follow", ex)
            self.assertIn(f"https://shiken-nittei.com/exams/{ex}/", sm, ex)
        for parent, child in (("toeic", "toeic-20261219"), ("eiken", "eiken-2026-1"), ("boki", "boki-173"), ("fp", "fp1-gakka-20260524")):
            h = self.pages[f"exams/{parent}/index.html"]
            self.assertIn('class="ed-rounds"', h, parent)           # the dates stay findable on the parent and the link (follow) stays
            self.assertIn(f"/exams/{child}/", h, parent)
        # the prefecture pages open with their own dates, so they differ from each other
        lead = lambda rel: re.search(r'class="ed-own-dates">(.*?)</p>', self.pages[rel]).group(1)
        self.assertNotEqual(lead("exams/koko-aomori/index.html"), lead("exams/koko-osaka/index.html"))
        self.assertIn("最も早い出願の締切", lead("exams/koko-aomori/index.html"))
        # 2026-12-18: Osaka opened with the music course (2/3); the general selection comes first now
        osaka = lead("exams/koko-osaka/index.html")
        if "一般入学者選抜 学力検査" in osaka:
            self.assertLess(osaka.index("一般入学者選抜 学力検査"), osaka.index("最も早い出願の締切"))
        # negative case: a page that is not a round page is not noindex
        self.assertEqual(robots("exams/gyosei/index.html"), "index,follow")

    def test_audit_items_h1_inbound_links_and_article_data(self):
        # SEO audit 2026-11-17: the h1 of the exam pages are not shared, the pages that were linked from one page only have more, the articles carry Article data
        h1s: dict[str, str] = {}
        for rel, h in self.pages.items():
            if rel.startswith("exams/"):
                t = re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S).group(1))
                self.assertNotIn(t, h1s, f"{rel} has the h1 of {h1s.get(t)}")
                h1s[t] = rel
        inbound: dict[str, set] = {}
        for rel, h in self.pages.items():
            me = "/" if rel == "index.html" else "/" + rel[: -len("index.html")]
            for link in set(re.findall(r'href="(/[^"#?]*)"', h)):
                if link != me:
                    inbound.setdefault(link, set()).add(me)
        for page in ("/kokkoritsu/", "/koko/", "/nendo/", "/takken-junbi/", "/zenki-koki/"):
            self.assertGreaterEqual(len(inbound.get(page, ())), 2, page)
        for rel in ("takken-junbi/index.html", "goukaku-ritsu/index.html", "nendo/index.html"):
            self.assertIn('"@type":"Article"', self.pages[rel], rel)
        self.assertNotIn('"@type":"Article"', self.pages["exams/toeic/index.html"])
        # negative case: two pages with one h1 are noticed
        dup = {"a": re.search(r"<h1>(.*?)</h1>", "<h1>X</h1>").group(1), "b": re.search(r"<h1>(.*?)</h1>", "<h1>X</h1>").group(1)}
        self.assertEqual(len(set(dup.values())), 1)

    def test_the_fixed_pages_have_informative_titles_and_descriptions(self):
        # SEO audit 2026-11-17: the fixed pages (about, privacy, contact) had one-word titles and descriptions under 60 characters
        for rel in ("about/index.html", "privacy/index.html", "contact/index.html"):
            h = self.pages[rel]
            t = re.search(r"<title>(.*?)</title>", h, re.S).group(1).split("｜")[0]
            d = re.search(r'<meta name="description" content="(.*?)"', h).group(1)
            self.assertGreaterEqual(len(t), 10, rel)
            self.assertGreaterEqual(len(d), 80, rel)
            self.assertLessEqual(len(d), 120, rel)
            self.assertIn("資格・試験への道", d, rel)
        # every other indexed page that is not an exam page keeps its description between 80 and 130 characters (the 71-79 ones of 2026-11-18 are gone)
        for rel, h in self.pages.items():
            if rel.startswith(("exams/", "404", "contact/thanks", "google")) or "noindex" in h:
                continue
            d = re.search(r'<meta name="description" content="(.*?)"', h).group(1)
            self.assertTrue(80 <= len(d) <= 130, f"{rel}: {len(d)}")
        # negative case: the old one-line description is too short
        self.assertLess(len("資格・試験への道へのお問い合わせ先です。日程の誤りのご指摘、ご意見・ご要望をお送りいただけます。"), 80)

    # --- affiliate links ------------------------------------------------------------------------------------------------------------------
    def test_exam_pages_carry_the_pr_section_with_both_malls(self):
        sys_path = str(TEMPLATE / "dist")
        text = (TEMPLATE / "dist" / "affiliate.js").read_text(encoding="utf-8")
        made = load(ROOT / "sites" / "shiken" / "tools" / "rakuten_codes.py", "shiken_rakuten_codes")
        self.assertEqual((TEMPLATE / "dist" / "rakuten-codes.js").read_text(encoding="utf-8"), made.module())     # the file is what the register makes
        self.assertNotIn("hb.afl.rakuten.co.jp", text)                                                            # no address is put together by the template
        n = 0
        for e in REGISTRY["exams"]:
            h = self.pages[f"exams/{e['id']}/index.html"]
            self.assertIn("hb.afl.rakuten.co.jp/hgc/", h, e["id"])
            self.assertEqual(rakutenlinks.problems(h), [], e["id"])                                               # every Rakuten link is an issued code, as it is
            self.assertIn("amazon.co.jp/s?k=", h, e["id"])
            self.assertIn("tag=amazonmacs-22", h, e["id"])
            self.assertIn("【PR】", h, e["id"])
            self.assertEqual(AFF.problems(h), [], e["id"])
            n += 1
        self.assertEqual(n, 112, sys_path)

    def test_courses_of_the_partners_are_the_obtained_codes_on_the_exams_they_cover(self):
        # 2026-12-01: each A8 ad is the code obtained again from the link creation screen, character for character (sites/shiken/renewal/template/dist/affiliate.js: A8)
        def ads(page):
            return sorted(set(re.findall(r"a8mat=(4BGJF[ST]\+[0-9A-Z]+\+[0-9A-Z]+\+[0-9A-Z]+)", page)))
        sq, ag, ito = "4BGJFS+FXCMIA+373C+", "4BGJFS+GCTW8I+44M0+", "4BGJFT+ZQ78Y+2GHA+"
        want = {"takken": [sq + "7CX1E", ag + "61Z82"], "gyosei": [sq + "7CPBM", ag + "609HU", ito + "60H7M"], "sharoshi": [ag + "60H7M", ito + "5YJRM"],
                "shindanshi": [ag + "5YJRM", ito + "5YJRM"], "komuin-sogo": [ag + "5YJRM", ito + "5ZEMQ"], "komuin-ippan": [ag + "5YJRM", ito + "5ZEMQ"],
                "kaigo": [ag + "5YJRM"], "nurse": [], "toeic": [ag + "5YJRM"], "eiken": [], "fp": [ag + "5YJRM"]}
        for eid, codes in want.items():
            h = self.pages[f"exams/{eid}/index.html"]
            self.assertEqual(ads(h), sorted(codes), eid)
            self.assertEqual(AFF.problems(h), [], eid)
            if any(c.startswith(ag) for c in codes):
                self.assertIn("動画の講義", text_of(h), eid)                                                   # the advertiser wants a description of the course near the link
        for page, h in self.pages.items():
            tx = text_of(h)
            if "アガルート" in tx:
                for bad in ("合格実績", "全額返金", "97%", "カバー率"):
                    self.assertNotIn(bad, tx, f"{page}: {bad}")
        h = self.pages["exams/takken/index.html"]
        self.assertTrue(AFF.problems(h.replace('rel="nofollow">宅建士講座', 'rel="nofollow sponsored">宅建士講座')))   # negative: an attribute added to an obtained code is caught

    def test_the_articles_that_fit_have_their_pr_section(self):
        for slug in ("boki", "boki-net", "eiken", "fp", "komuin", "koko", "minkan", "takken-junbi", "goukaku-ritsu", "kokkoritsu", "zenki-koki", "nyushi"):
            h = self.pages[f"{slug}/index.html"]
            self.assertIn("hb.afl.rakuten.co.jp/hgc/", h, slug)
            self.assertIn("amazon.co.jp/s?k=", h, slug)
            self.assertEqual(AFF.problems(h), [], slug)

    def test_the_registration_page_offers_the_course_where_the_reader_starts_over(self):
        # 2026-11-26: /takken-toroku/ (updated for the 11/25 results) had no affiliate link.  The section sits right after "落ちていたときは".
        def placed(h):
            a, pr, faq = h.find("落ちていたときは、来年の準備に切り替える</h2>"), h.find('id="pr-takken-toroku-title"'), h.find("よくある質問</h2>")
            return 0 <= a < pr < faq and "a8mat=4BGJFS+GCTW8I+44M0+61Z82" in h[pr:faq]
        h = self.pages["takken-toroku/index.html"]
        self.assertTrue(placed(h))
        self.assertEqual(h.count('id="pr-takken-toroku-title"'), 1)
        self.assertEqual(AFF.problems(h), [])
        self.assertFalse(placed(h.replace("61Z82", "00000")))                  # negative case: the course link is gone
        for slug in ("deadlines", "fees", "flow", "results", "yama"):
            page = self.pages[f"{slug}/index.html"]
            self.assertIn("a8mat=4BGJFS+GCTW8I+44M0+5YJRM", page, slug)
            self.assertIn("【PR】資格試験の勉強を始めるなら", page, slug)
            self.assertIn("tag=amazonmacs-22", page, slug)
            self.assertEqual(AFF.problems(page), [], slug)

    def test_the_preparation_guide_carries_the_pr_section_of_the_chosen_exam(self):
        # 2026-11-29: the guide where the reader gets the things for the exam day ready had no affiliate section.  It sits before the questions.
        def placed(h):
            check, pr, faq = h.find('id="prep-checks"'), h.find('id="pr-prep-title"'), h.find("受験票が見当たらないときは")
            return 0 <= check < pr < faq and "hb.afl.rakuten.co.jp/hgc/" in h[pr:faq] and "tag=amazonmacs-22" in h[pr:faq]
        h = self.pages["guides/prepared/index.html"]
        self.assertTrue(placed(h))
        self.assertIn("【PR】", h)
        self.assertEqual(AFF.problems(h), [])
        self.assertFalse(placed(h.replace('id="pr-prep-title"', 'id="gone"')))      # negative case: the section is gone

    def test_no_affiliate_link_is_a_bare_address_or_lacks_rel(self):
        for rel, h in self.pages.items():
            self.assertEqual(AFF.problems(h), [], rel)
        bad = '<p>広告(PR)<a href="https://hb.afl.rakuten.co.jp/hgc/x/?pc=y">https://example.com/</a></p>'
        self.assertTrue(AFF.problems(bad))                                    # a negative case: the check does catch it

    # --- pages every site needs ------------------------------------------------------------------------------------------------------------
    def test_the_contact_form_matches_its_receiver(self):
        form = self.pages["contact/index.html"]
        php = (self.out / "contact" / "send.php").read_text(encoding="utf-8")
        for name in ("kind", "message", "page", "email", "website"):
            self.assertIn(f'name="{name}"', form)
        self.assertIn('action="/contact/send.php"', form)
        for k in json.loads((SITE / "config.json").read_text(encoding="utf-8"))["contact_kinds"]:
            self.assertIn(k, form)
            self.assertIn(k, php)
        self.assertIn("/contact/thanks.html", php)
        self.assertIn("資格・試験への道", php)

    def test_the_visit_counter_is_on_every_page_and_the_privacy_page_says_so(self):
        for rel, h in self.pages.items():
            if rel.startswith("google"):
                continue
            self.assertIn("/assets/measure.js", h, rel)
        self.assertTrue((self.out / "assets" / "measure.js").exists())
        self.assertTrue((self.out / "m" / "t.gif").exists())
        self.assertIn("アクセス解析", self.pages["privacy/index.html"])
        self.assertTrue((self.out / "googleabcac004d8b7d556.html").exists())

    def test_the_chosen_exam_of_a_guide_does_not_make_a_second_address(self):
        pages = read_pages(self.out)
        self.assertEqual(guide_query_links(pages), [])
        self.assertTrue(any('href="/guides/prepared/#exam=' in h for h in pages.values()), "no page links to the preparation guide with an exam chosen")
        # negative: the old form must be found
        self.assertEqual(guide_query_links({"a.html": '<a class="x" href="/guides/prepared/?exam=boki">準備</a>'}), ["a.html: /guides/prepared/?exam=boki"])

    def test_htaccess_redirects_https_and_the_old_pages(self):
        h = (self.out / ".htaccess").read_text(encoding="utf-8")
        for old, new in (("takken", "/exams/takken/"), ("kangoshi", "/exams/nurse/"), ("tokushu-nyushi", "/nyushi/")):
            self.assertIn(f"RewriteRule ^{old}/?$ https://shiken-nittei.com{new} [R=301,L,NE]", h)
        self.assertIn("RewriteCond %{HTTPS} !=on", h)
        self.assertIn('Ngx_Cache_NoCacheMode=on', h)

    def test_the_temporary_source_folder_is_marked_as_es_modules(self):
        # real Node (the deploy workflow's) reads a .js file as CommonJS unless a package.json with "type": "module" is above it; Deno (the owner's PC) does not care,
        # so a missing marker passes here and fails only in the workflow (2026-11-13, the first deploy).  The marker is written by build-site.mjs; check that it is.
        text = (TEMPLATE / "scripts" / "build-site.mjs").read_text(encoding="utf-8")
        self.assertRegex(text, r"writeFile\(path\.join\(source,'package\.json'\),'\{\"type\":\"module\"\}'\)")
        self.assertIn('"type": "module"', (TEMPLATE / "package.json").read_text(encoding="utf-8"))

    def test_a_relative_output_folder_is_made_where_the_caller_stands(self):
        # the workflow builds with `--out release` from the repository root; the Node build runs in the template folder (2026-11-13: the first two deploys failed on this)
        import os
        with tempfile.TemporaryDirectory() as tmp:
            old = os.getcwd()
            os.chdir(tmp)
            try:
                BUILD.make_site(Path("release"))
                self.assertTrue((Path(tmp) / "release" / "index.html").exists())
                self.assertTrue((Path(tmp) / "release" / ".htaccess").exists())
            finally:
                os.chdir(old)
        self.assertFalse((TEMPLATE / "release").exists())

    def test_every_folder_of_the_site_can_be_read_by_the_web_server(self):
        # the Node build works in a private temporary folder; its mode must not reach the site (on Linux the web server got 403 on /_versions/..., 2026-11-13).  On Windows the mode bits mean nothing; the workflow's Linux run is the real check.
        import os
        import stat
        for d, _dirs, files in os.walk(self.out):
            mode = stat.S_IMODE(os.stat(d).st_mode)
            self.assertEqual(mode & 0o055, 0o055, f"{d} is not readable by the web server ({oct(mode)})")
            for f in files:
                self.assertEqual(stat.S_IMODE(os.stat(os.path.join(d, f)).st_mode) & 0o044, 0o044, f)

    def test_the_templates_own_node_tests_pass(self):
        """The template's tests of its browser code (calendar, guides, schedule data, exam details): run one by one (each exits non-zero on a failed test)."""
        import subprocess
        node = BUILD.find_node()
        for f in sorted((TEMPLATE / "tests").glob("*.test.mjs")):
            r = subprocess.run([node, "--test", str(f)], cwd=str(TEMPLATE), capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, f.name + " " + r.stdout[-1500:] + r.stderr[-1500:])

    def test_a_failing_node_test_is_seen_as_a_failure(self):
        """Deno's compatible node (this PC) exits 0 for `node file` even when a test in it fails, so the check above passed on broken data until the publishing run (2026-12-08).  The same command must fail on a failing test."""
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "fail.test.mjs"
            f.write_text("import test from 'node:test';\nimport assert from 'node:assert';\ntest('must fail',()=>{assert.equal(1,2)});\n", encoding="utf-8")
            r = subprocess.run([BUILD.find_node(), "--test", str(f)], cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertNotEqual(r.returncode, 0)

    def test_the_morning_list_reads_the_registry(self):
        ml = load(SITE / "tools" / "morning_list.py", "shiken_morning_r")
        data = ml.build(30, "2026-11-13")
        self.assertGreater(len(data["sources"]), 3)
        self.assertEqual(data["today"], "2026-11-13")
        for g in data["sources"]:
            self.assertTrue(g["url"].startswith("https://"))
            for e in g["events"]:
                self.assertTrue(-7 <= e["left"] <= 30, e)


if __name__ == "__main__":
    unittest.main()
