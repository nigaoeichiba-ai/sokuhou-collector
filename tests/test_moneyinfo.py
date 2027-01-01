"""moneyinfo (kurashi-no-money.com, 暮らしのマネー情報): the release folder the deploy publishes, and the review folder that must stay out of search.

The site is a static output made by sites/moneyinfo/build.py (generate.py -> release_build.py).  These tests build it once and check what the
owner's rules and the deploy gates need: indexable only in a release, a sitemap/canonical/og/JSON-LD on every page, the site's own contact form
(the receiver is the shared sokuhou/contactform.py code), no ad link before a partnership exists, no heavy PNG, no source name shown on a page.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sokuhou import contactform, sitecheck

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "sites" / "moneyinfo"
BASE = "https://kurashi-no-money.com"


def load_release_build():
    spec = importlib.util.spec_from_file_location("moneyinfo_release_build", SITE / "release_build.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(SITE))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(SITE))
    return mod


AD_PREFIX = "https://ck.jp.ap.valuecommerce.com/servlet/referral?sid=3788870&pid="


AT_PREFIX = "https://h.accesstrade.net/sp/cc?rk="


A8_PREFIX = "https://px.a8.net/svt/ejp?a8mat="


def promises(text: str) -> list[str]:
    """Wording that reads as a promised income or saving."""
    return [w for w in ("必ず稼げ", "誰でも稼げ", "確実に増え", "必ずもうか", "元本保証で高", "全自動で稼") if w in text]


def rakuten_issued() -> set[str]:
    """The addresses of the Rakuten codes as the affiliate screen issued them: nothing else of Rakuten may be on a page."""
    from sokuhou import rakutenlinks
    return {re.search(r'href="([^"]+)"', tag).group(1) for tag, _ in rakutenlinks.load()["links"].values()}


def external_links(folder: Path) -> list[str]:
    """Outside links that are not an approved advertisement of this site."""
    found = []
    for page in folder.rglob("*.html"):
        for href in re.findall(r'<a [^>]*href="(https?://[^"]+)"', page.read_text(encoding="utf-8")):
            if not href.startswith(BASE) and not href.startswith((AD_PREFIX, AT_PREFIX, A8_PREFIX)) and href not in rakuten_issued():
                found.append(f"{page.name}: {href}")
    return found


def ad_links(folder: Path) -> list[str]:
    """Every advertisement anchor: [page: tag]."""
    found = []
    for page in folder.rglob("*.html"):
        for tag in re.findall(r'<a [^>]*href="' + re.escape(AD_PREFIX) + r'[^"]*"[^>]*>[^<]*</a>', page.read_text(encoding="utf-8")):
            found.append(f"{page.name}: {tag}")
    return found


class MoneyinfoBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="moneyinfo_"))
        cls.rb = load_release_build()
        cls.rb.build(cls.tmp / "release", None, review=False, own_contact=True)
        cls.rb.build(cls.tmp / "review", None, review=True, own_contact=False)
        cls.rel, cls.rev = cls.tmp / "release", cls.tmp / "review"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_the_release_passes_the_site_check(self):
        self.assertEqual(sitecheck.check_dir(self.rel, BASE), [])

    def test_the_release_is_indexable_and_the_review_is_not(self):
        for page in self.rel.glob("*.html"):
            self.assertNotIn("noindex", page.read_text(encoding="utf-8"), page.name)
        for page in self.rev.glob("*.html"):
            self.assertIn("noindex,nofollow", page.read_text(encoding="utf-8"), page.name)
        self.assertIn("Disallow: /\n", (self.rev / "robots.txt").read_text(encoding="utf-8"))
        robots = (self.rel / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Allow: /", robots)
        self.assertIn(f"Sitemap: {BASE}/sitemap.xml", robots)

    def test_every_page_has_canonical_og_and_structured_data_and_is_in_the_sitemap(self):
        sitemap = (self.rel / "sitemap.xml").read_text(encoding="utf-8")
        for page in self.rel.glob("*.html"):
            if re.fullmatch(r"google[0-9a-f]{16}\.html", page.name):
                continue
            html = page.read_text(encoding="utf-8")
            url = BASE + "/" if page.name == "index.html" else f"{BASE}/{page.name}"
            self.assertIn(f'<link rel="canonical" href="{url}">', html, page.name)
            self.assertIn('property="og:image"', html, page.name)
            self.assertIn("application/ld+json", html, page.name)
            self.assertIn(f"<loc>{url}</loc>", sitemap, page.name)
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
                json.loads(block)
        for jpg in re.findall(r'og:image" content="[^"]*/assets/shares/([^"]+)"', "".join(p.read_text(encoding="utf-8") for p in self.rel.glob("*.html"))):
            self.assertTrue((self.rel / "assets" / "shares" / jpg).exists(), jpg)

    def test_ownership_file_is_published_only_in_release_and_not_in_sitemap(self):
        proofs = [p for p in SITE.glob("google*.html")
                  if re.fullmatch(r"google[0-9a-f]{16}\.html", p.name)]
        self.assertTrue(proofs)
        sitemap = (self.rel / "sitemap.xml").read_text(encoding="utf-8")
        for proof in proofs:
            self.assertEqual((self.rel / proof.name).read_bytes().replace(b"\r\n", b"\n"),    # a Windows checkout writes CRLF; the content is what counts
                             f"google-site-verification: {proof.name}\n".encode("utf-8"))
            self.assertFalse((self.rev / proof.name).exists())
            self.assertNotIn(proof.name, sitemap)

    def test_no_ad_link_and_no_outside_link_before_a_partnership_exists(self):
        self.assertEqual(external_links(self.rel), [])

    def test_the_only_advertisement_is_the_approved_one_with_pr_rel_target_and_a_word_as_text(self):
        ads = ad_links(self.rel)
        ads = [a for a in ads if "pid=892757587" not in a]      # the shop link of the year-end page has its own test
        self.assertEqual(len(ads), 6, ads)
        wanted = [(p, i) for p in ("case-family-trip.html", "travel-cost-average.html") for i in ("892753631", "892753632", "892753633")]
        for ad, (name, pid) in zip(sorted(ads), wanted):
            page, tag = ad.split(": ", 1)
            self.assertEqual(page, name)
            self.assertIn('rel="nofollow sponsored noopener"', tag)
            self.assertIn('target="_blank"', tag)
            self.assertIn("pid=" + pid, tag)
            text = re.sub(r"<[^>]+>", "", tag)
            self.assertNotIn("http", text)
            self.assertNotIn("JTB", text)                # the advertiser's condition: no JTB wording of our own
        self.assertIn("PR（広告）", (self.rel / "case-family-trip.html").read_text(encoding="utf-8"))

    def test_the_money_worry_articles_have_their_ads_the_top_page_links_and_no_promise(self):
        from sokuhou import rakutenlinks
        home = (self.rel / "index.html").read_text(encoding="utf-8")
        for slug, boxes in (("case-hobby-side-income", 2), ("case-income-plus-1million", 2), ("case-passive-income-500k", 2), ("case-side-job-tax-return", 2)):
            page = (self.rel / f"{slug}.html").read_text(encoding="utf-8")
            self.assertEqual(page.count("PR（広告）"), boxes, slug)
            self.assertIn(f'href="{slug}.html"', home)
            self.assertIn('href="kakei-shindan.html"', page)
            self.assertEqual(promises(page), [], slug)
            self.assertEqual(rakutenlinks.problems(page), [], slug)
        self.assertTrue(promises("このやり方なら必ず稼げます"))          # negative: the check finds a planted promise
        planted = self.tmp / "planted-rakuten"
        planted.mkdir(exist_ok=True)
        (planted / "x.html").write_text('<a href="https://hb.afl.rakuten.co.jp/hgc/self-made/?pc=x">本</a>', encoding="utf-8")
        self.assertEqual(len(external_links(planted)), 1)          # negative: a home-made Rakuten address is not accepted

    def test_the_household_diagnosis_is_linked_and_its_arithmetic_holds(self):
        self.assertIn("hb.afl.rakuten.co.jp", (self.rel / "kakei-shindan.html").read_text(encoding="utf-8"))
        page = (self.rel / "kakei-shindan.html").read_text(encoding="utf-8")
        self.assertIn('id="shindan-form"', page)
        self.assertRegex(page, r'src="shindan\.js\?v=[0-9a-f]{12}"')
        for name in ("index.html", "tools-category.html"):
            self.assertIn('href="kakei-shindan.html"', (self.rel / name).read_text(encoding="utf-8"), name)
        script = (self.rel / "shindan.js").read_text(encoding="utf-8")
        for href in re.findall(r"\['([a-z0-9-]+\.html)", script):          # every page the result can point to exists
            self.assertTrue((self.rel / href).exists(), href)
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not here")
        module = (ROOT / "sites" / "moneyinfo" / "site" / "shindan.js").as_uri()
        code = (f"import('{module}').then(m=>console.log(JSON.stringify([m.diagnose({{income:300000,fixed:150000,variable:100000,yearly:250000,savings:1000000,goal:50000}}),"
                "m.diagnose({income:200000,fixed:150000,variable:80000,savings:0})])))")
        first, second = json.loads(subprocess.run([node, "-e", code], capture_output=True, text=True, check=True).stdout)
        self.assertEqual((first["spending"], first["left"], first["months"], first["gap"], first["yearlyGap"]), (270834, 29166, 3, 20834, 250008))
        self.assertEqual(first["next"], ["reserve", "side", "tax"])
        self.assertEqual((second["left"], second["months"], second["next"]), (-30000, 0, ["household", "reserve"]))

    def test_the_a8_and_accesstrade_ads_are_the_obtained_codes_as_they_are(self):
        from sokuhou import adcodes
        import case_articles
        soft = ("case-year-end-expenses", "case-hobby-side-income", "case-side-job-tax-return", "case-side-job-employer-notice")
        where = {"4BGSTF+247PXE+4JGQ+BZ8OY": soft, "4BGSTF+201OOY+35XE+5YJRM": soft,
                 "0100q8vc00p3as": ("case-takehome-270k-living", "case-takehome-120k-living", "case-takehome-260k-living", "case-saving-2million-two-years", "case-saving-5million-three-years", "case-takehome-280k-living", "case-takehome-210k-living", "case-takehome-240k-living", "case-saving-3million-one-year", "case-takehome-230k-living", "case-takehome-130k-living", "case-first-living", "case-marriage-new-life", "case-university-living-cost", "case-moving-cost-saving", "case-cohabitation-cost-split", "case-rent-ratio-takehome", "case-takehome-250k-living", "case-two-person-living-cost", "case-takehome-300k-living", "case-takehome-180k-living", "case-takehome-220k-living", "case-temporary-appliances", "case-takehome-170k-living", "case-takehome-160k-living", "case-takehome-190k-living", "case-takehome-140k-living"),
                 "0100q7ix00p3as": ("case-takehome-270k-living", "case-saving-800k-one-year", "case-saving-70k-monthly", "case-takehome-120k-living", "case-saving-1million-three-years", "case-saving-500k-half-year", "case-takehome-260k-living", "case-saving-60k-monthly", "case-saving-2million-two-years", "case-saving-5million-three-years", "case-saving-40k-monthly", "case-takehome-280k-living", "case-takehome-210k-living", "case-saving-300k-one-year", "case-takehome-240k-living", "case-saving-1million-half-year", "case-saving-3million-one-year", "case-saving-1500k-one-year", "case-takehome-230k-living", "case-takehome-130k-living", "case-takehome-140k-living", "case-saving-500k-one-year", "case-takehome-190k-living", "case-takehome-160k-living", "case-takehome-170k-living", "case-saving-2million-one-year", "case-first-living", "case-income-plus-1million", "case-household-check-50s",
                                   "case-family4-saving", "case-single-living-saving", "case-saving-1million-yearly", "case-fixed-cost-review", "case-moving-cost-saving", "case-takehome-200k-living", "case-cohabitation-cost-split", "case-takehome-150k-living", "case-saving-without-bonus", "case-takehome-250k-living", "case-two-person-living-cost", "case-takehome-300k-living", "case-takehome-180k-living", "case-takehome-220k-living")}
        self.assertEqual(set(case_articles.ISSUED), set(where))
        for key, slug in where.items():
            for p in self.rel.rglob("*.html"):
                self.assertEqual(p.read_text(encoding="utf-8").count(case_articles.ISSUED[key]), 1 if p.stem in (slug if isinstance(slug, tuple) else (slug,)) else 0, (key, p.name))
        for p in self.rel.rglob("*.html"):
            self.assertEqual(adcodes.problems(p.read_text(encoding="utf-8")), [], p.name)
        page = (self.rel / "case-year-end-expenses.html").read_text(encoding="utf-8")
        self.assertTrue(adcodes.problems(page.replace('rel="nofollow"', 'rel="nofollow sponsored"')))
        self.assertEqual((self.rel / "case-first-living.html").read_text(encoding="utf-8").count("PR（広告）"), 2)
        self.assertNotIn("0100q8ny00p3as", page)                  # CFOne is suspended from 2026-12-11 17:00: no link may come back
        for forbidden in ("気づいたら終わってる", "丸投げでOK", "全自動", "承認するだけ"):          # words that read as "no work of yours" stay off the page
            self.assertNotIn(forbidden, page)

    def test_the_year_end_page_has_the_table_the_schedule_the_boundaries_and_no_editing_mark_or_forbidden_claim(self):
        page = (self.rel / "case-year-end-expenses.html").read_text(encoding="utf-8")
        for needle in ('<th scope="col">取得価額</th>', "10万円未満", "10万円以上20万円未満", "20万円以上40万円未満", "40万円以上",
                       "2026年4月1日", "300万円", "timeline-year-end-expenses.webp", "hero-year-end-expenses.webp", "12月21日", "2026年11月25日"):
            self.assertIn(needle, page)
        for banned in ("〔アフィリ", "国税庁", "丸投げ", "全自動", "必ず節税", "承認するだけ"):
            self.assertNotIn(banned, page)
        self.assertIn('href="case-year-end-expenses.html"', (self.rel / "index.html").read_text(encoding="utf-8"))
        self.assertIn('href="case-year-end-expenses.html"', (self.rel / "cases.html").read_text(encoding="utf-8"))

    def test_the_year_end_page_carries_the_shop_link_and_the_pr_labels(self):
        page = (self.rel / "case-year-end-expenses.html").read_text(encoding="utf-8")
        href = "//ck.jp.ap.valuecommerce.com/servlet/referral?sid=3788870&pid=892757587"          # the Yahoo! link the site puts together: unchanged
        tags = re.findall(r'<a href="' + re.escape(href) + r'"[^>]*>', page)
        self.assertEqual(len(tags), 1)
        self.assertIn('rel="nofollow sponsored noopener"', tags[0])
        self.assertEqual(page.count("PR（広告）"), 2)
        others = [p.name for p in self.rel.rglob("*.html") if p.name not in ("case-year-end-expenses.html", "case-hobby-side-income.html", "case-side-job-tax-return.html", "case-side-job-employer-notice.html") and "a8mat=" in p.read_text(encoding="utf-8")]
        self.assertEqual(others, [])

    def test_the_outside_link_check_finds_a_planted_link(self):
        copy = self.tmp / "planted"
        shutil.copytree(self.rel, copy)
        page = copy / "index.html"
        page.write_text(page.read_text(encoding="utf-8").replace("</body>", '<a href="https://example.com/x">x</a></body>'), encoding="utf-8")
        self.assertEqual(external_links(copy), ["index.html: https://example.com/x"])

    def test_the_site_check_finds_a_broken_internal_link(self):
        copy = self.tmp / "broken"
        shutil.copytree(self.rel, copy)
        page = copy / "cases.html"
        page.write_text(page.read_text(encoding="utf-8").replace("</body>", '<a href="no-such-page.html">missing page</a></body>'), encoding="utf-8")
        self.assertTrue(any("no-such-page" in p for p in sitecheck.check_dir(copy, BASE)))

    def test_no_heavy_png_and_no_preview_wording_in_the_release(self):
        self.assertEqual([p.name for p in self.rel.rglob("*.png") if p.stat().st_size > 100_000], [])
        for page in self.rel.rglob("*.html"):
            text = page.read_text(encoding="utf-8")
            self.assertNotIn("プレビュー", text, page.name)
            self.assertNotIn("確認画面", text, page.name)
        self.assertFalse((self.rel / "preview").exists())

    def test_the_contact_page_links_to_the_own_form_and_the_receiver_comes_along(self):
        contact = (self.rel / "contact.html").read_text(encoding="utf-8")
        self.assertIn(f'href="{BASE}/contact/"', contact)
        form = (self.rel / "contact" / "index.html").read_text(encoding="utf-8")
        self.assertIn('action="/contact/send.php"', form)
        self.assertIn('name="website"', form)     # the hidden honeypot
        self.assertIn("noindex", form)
        self.assertIn("Disallow: /contact/", (self.rel / "robots.txt").read_text(encoding="utf-8"))
        self.assertNotIn("/contact/", (self.rel / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertTrue((self.rel / "contact" / "thanks.html").exists())

    def test_the_receiver_is_the_shared_code_with_this_sites_choices(self):
        cfg = {"contact_kinds": self.rb.CONTACT_KINDS, "site_name": self.rb.SITE_NAME}
        self.assertEqual((self.rel / "contact" / "send.php").read_text(encoding="utf-8"), contactform.send_php(cfg))
        php = (self.rel / "contact" / "send.php").read_text(encoding="utf-8")
        for needle in ("website", "preg_match_all('~https?://~i'", "LOCK_EX", "info@"):
            self.assertIn(needle, php)
        for kind in self.rb.CONTACT_KINDS:
            self.assertEqual(kind, contactform._php_text(kind))   # nothing in a choice can end or alter the PHP string
        self.assertNotRegex(php, r"info@[a-z0-9-]+\.[a-z]")        # the address is built at run time, never printed

    def test_the_sitemap_has_one_loc_per_line_and_the_home_page_carries_the_marker(self):
        """deploy.yml's Verify step counts `grep -c '<loc>'` (lines, not tags) and greps the home page for the marker: a one-line sitemap counted 1 and rolled the first deploy back."""
        lines = [l for l in (self.rel / "sitemap.xml").read_text(encoding="utf-8").splitlines() if "<loc>" in l]
        entry = next(e for e in json.loads((ROOT / "data" / "sites.json").read_text(encoding="utf-8"))["sites"] if e["name"] == "moneyinfo")
        self.assertEqual(len(lines), (self.rel / "sitemap.xml").read_text(encoding="utf-8").count("<loc>"))   # one <loc> per line
        self.assertGreaterEqual(len(lines), entry["min_pages"] - 5)
        self.assertIn(entry["marker"], (self.rel / "index.html").read_text(encoding="utf-8"))

    def test_the_release_has_what_the_deploy_step_demands(self):
        """deploy.yml's Build step fails without index.html and .htaccess, and with fewer pages than data/sites.json asks for (the first deploy failed on .htaccess)."""
        htaccess = (self.rel / ".htaccess").read_text(encoding="utf-8")
        self.assertIn("RewriteRule ^(.*)$ https://%{HTTP_HOST}%{REQUEST_URI} [R=301,L]", htaccess)
        reg = json.loads((ROOT / "data" / "sites.json").read_text(encoding="utf-8"))
        entry = next(e for e in reg["sites"] if e["name"] == "moneyinfo")
        self.assertGreaterEqual(len(list(self.rel.rglob("*.html"))), entry["min_pages"])
        self.assertTrue((self.rel / "index.html").exists())

    def test_a_release_without_a_way_to_be_contacted_is_refused(self):
        with self.assertRaises(SystemExit):
            self.rb.build(self.tmp / "refused", None, review=False, own_contact=False)

    def test_the_build_does_not_overwrite_the_sources(self):
        with self.assertRaises(SystemExit):
            self.rb.build(SITE / "inside", None, review=True)


FORBIDDEN = ("ファイナンシャルプランナー", "FP", "厚生労働省", "金利一覧", "試作", "サンプル", "〔アフィリ")   # 記事制作ルール 2026-11-20 and D26: no qualification, no source name, no production note
DECEMBER_SLUGS = ("case-marriage-new-life", "case-university-living-cost", "case-car-household-budget")
CONSULT_SLUGS = ("case-marriage-new-life", "case-university-living-cost", "case-car-household-budget", "case-first-living", "case-childbirth-leave", "case-parent-care", "case-deposit-types")


def forbidden_in(text):
    return [w for w in FORBIDDEN if w in text]


def visible_text(html):
    html = re.sub(r"<(script|style).*?</>", "", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", html)


class ConsultArticlesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="moneyinfo_consult_"))
        cls.rb = load_release_build()
        cls.rb.build(cls.tmp / "release", None, review=False, own_contact=True)
        cls.rel = cls.tmp / "release"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def page(self, slug):
        return (self.rel / f"{slug}.html").read_text(encoding="utf-8")

    def test_the_four_articles_are_published_with_their_schedule_picture_and_lists(self):
        for slug in CONSULT_SLUGS:
            html = self.page(slug)
            self.assertIn("schedule-figure", html, slug)
            self.assertRegex(html, r'<img src="assets/timeline-[a-z-]+\.webp" alt="[^"]{10,}"', slug)   # the picture has a real alt text
            self.assertIn("<ul>", html, slug)
            self.assertIn("この記事の要点", html, slug)
            self.assertIn(f"{BASE}/{slug}.html", (self.rel / "sitemap.xml").read_text(encoding="utf-8"), slug)
            name = re.search(r'assets/(timeline-[a-z-]+\.webp)', html)
            self.assertTrue(name and (self.rel / "assets" / name[1]).exists(), slug)
            self.assertTrue((self.rel / "assets" / f"hero-{slug[5:]}-card.webp").exists(), slug)

    def test_the_consultation_type_shows_a_budget_as_lists_not_as_a_run_of_numbers(self):
        for slug in ("case-first-living", "case-childbirth-leave", "case-parent-care"):
            html = self.page(slug)
            for heading in ("収入", "支出", "残りと資産"):
                self.assertRegex(html, rf'<h3>[^<]*{heading}[^<]*</h3>\s*<ul class="budget-list"', (slug, heading))
            self.assertIn('class="budget-amount"', html, slug)
            self.assertIn('class="budget-summary"', html, slug)
            self.assertIn('class="budget-note"', html, slug)

    def test_no_forbidden_word_no_source_name_no_decimal_yen_and_no_hidden_ad_marker(self):
        for slug in CONSULT_SLUGS:
            text = visible_text(self.page(slug))
            self.assertEqual(forbidden_in(text), [], slug)
            self.assertIsNone(re.search(r"\d+\.\d+円", text), slug)
            self.assertIn("2026年12月8日" if slug in DECEMBER_SLUGS else "2026年11月20日", text, slug)       # the date the amounts were checked
        self.assertNotIn("〔アフィリ", "".join(p.read_text(encoding="utf-8") for p in self.rel.rglob("*.html")))
        self.assertEqual(external_links(self.rel), [])      # no ad before the partnership of this site is approved

    def test_the_forbidden_word_check_finds_a_planted_word(self):
        self.assertEqual(forbidden_in("ファイナンシャルプランナーが提案します。厚生労働省の案内で確認"), ["ファイナンシャルプランナー", "厚生労働省"])
        self.assertEqual(forbidden_in("このご家庭の結論"), [])

    def test_the_home_the_list_and_the_planned_cases_know_the_new_articles(self):
        index, cases = self.page("index"), self.page("cases")
        for slug in CONSULT_SLUGS:
            self.assertIn(f'href="{slug}.html"', index, slug)
            self.assertIn(f'href="{slug}.html"', cases, slug)
            for page in (index, cases):
                self.assertIn(f'src="assets/hero-{slug[5:]}-card.webp"', page, slug)
        planned = cases.split("これから加えるモデルケース")[1]
        for published in ("初任給までの一人暮らしの準備", "育休から復職までの家計", "親と自分の家計を分けた準備"):
            self.assertNotIn(published, planned)       # a case that is published is not announced as "coming"

    def test_a_consult_card_shows_one_amount_and_one_condition_and_the_coming_cases_are_a_list(self):
        cases = self.page("cases")
        for slug in ("case-first-living", "case-childbirth-leave", "case-parent-care"):
            card = re.search(rf'<a class="case-index-card"[^>]*href="{slug}.html">(.*?)</a>', cases, re.S)[1]
            amount = re.search(r'case-card-amount">([^<]*)<', card)[1]
            self.assertEqual(len(re.findall(r"円", amount)), 1, amount)       # one amount, whole yen
            self.assertEqual(card.count("case-card-condition"), 1, slug)       # one condition line
        coming = cases.split("これから加えるモデルケース")[1]
        self.assertNotIn("進学（制作予定）", coming)                      # published 2026-12-08
        self.assertIn("退職前後（制作予定）", coming)
        self.assertNotIn("planned-case\"", coming)                              # not cards any more

    def test_every_model_case_is_linked_from_the_top_page(self):
        index = self.page("index")
        cases = self.page("cases")
        for slug in sorted(set(re.findall(r'class="case-index-card"[^>]*href="([^"]+)\.html"', cases))):
            self.assertIn(f'href="{slug}.html"', index, slug)       # the top page shows every case the list shows
        self.assertIn('href="case-temporary-appliances.html"', index)

    def test_the_childbirth_case_links_preparation_goods_after_the_first_proposal(self):
        import case_articles
        link = case_articles.rakuten_search("出産準備 セット")
        page = self.page("case-childbirth-leave")
        self.assertEqual(page.count(link), 1)
        self.assertEqual(page.count('class="ad-box"'), 1)
        self.assertIn("PR（広告）", page)
        self.assertLess(page.index("<h2>ご提案1"), page.index(link))
        self.assertLess(page.index(link), page.index("<h2>ご提案2"))

    def test_the_childbirth_gap_is_the_rounded_real_difference(self):
        text = visible_text(self.page("case-childbirth-leave"))
        self.assertIn("差は月12万6千円ほど", text)                       # 460,900 - 335,000 = 125,900
        self.assertNotIn("12万5千円ほど", text)

    def test_the_saving_comparison_page_has_both_tables_the_dates_and_no_source_or_editing_mark(self):
        page = self.page("case-saving-accounts-comparison")
        self.assertEqual(page.count("<table>"), 2)
        for needle in ("326万5,305円", "398万1,590円", "月6万2千円", "2026年12月8日", "hero-saving-accounts-comparison.webp"):
            self.assertIn(needle, page)
        for banned in ("〔アフィリ", "金融庁", "厚生労働省", "国税庁"):
            self.assertNotIn(banned, visible_text(page))
        self.assertEqual(page.count("PR（広告）"), 2)      # the two designed boxes (2026-12-21), each with the PR mark
        for name in ("index", "cases"):
            self.assertIn('href="case-saving-accounts-comparison.html"', self.page(name))

    def test_the_closing_date_line_of_every_december_case_is_the_footnote_not_a_paragraph(self):
        for slug in DECEMBER_SLUGS:
            self.assertRegex(self.page(slug), r'<p class="consult-footnote">[^<]*確認日　2026年12月8日</p>', slug)

    def test_the_kind_label_of_an_article_never_repeats_a_word(self):
        for page in self.rel.glob("case-*.html"):
            for tag in re.findall(r'<header class="guide-article-header"><span class="entry-tag">([^<]*)</span>', page.read_text(encoding="utf-8")):
                parts = tag.split(" · ")
                self.assertEqual(len(parts), len(set(parts)), (page.name, tag))
                self.assertFalse("比較" in parts, (page.name, tag))      # the short word beside the full one reads as a repeat

    def test_the_relay_articles_show_the_confirmed_text_without_a_picture_and_with_the_designed_ads(self):
        wanted = {"case-household-check-50s": ("家計診断は3つの数字", 3), "case-retirement-30million": ("毎月の不足額で決まります", 1),
                  "case-hobby-cost-compare": ("年間費用＝道具代÷使う年数", 1),
                  "case-savings-30million-years": ("12年6か月", 1), "case-fixed-cost-review": ("固定費の確認表", 2),
                  "case-monthly-30000-accumulation": ("4,192,243円", 2), "case-side-job-employer-notice": ("特別徴収", 2),
                  "case-saving-1million-yearly": ("83,334円", 2), "case-moving-cost-saving": ("約26,667円", 2),
                  "case-family4-saving": ("35,000円", 2), "case-food-cost-saving": ("5,400円", 1), "case-single-living-saving": ("38,500円", 2),
                  "case-bonus-saving-ratio": ("120,000円", 2), "case-takehome-200k-living": ("175,000円", 2),
                  "case-household-book-how-to": ("約23,000円", 1),
                  "case-advance-saving-how-to": ("30,000円", 2), "case-emergency-fund-amount": ("900,000円", 2),
                  "case-365day-saving": ("66,795円", 1),
                  "case-rent-ratio-takehome": ("246,000円", 2), "case-envelope-budget-how-to": ("87,000円", 2),
                  "case-saving-without-bonus": ("100か月", 2),
                  "case-tsumori-saving": ("204,000円", 2), "case-takehome-250k-living": ("140,000円", 3),
                  "case-two-person-living-cost": ("285,000円", 3),
                  "case-takehome-300k-living": ("768,000円", 3), "case-takehome-180k-living": ("120,000円", 3),
                  "case-savings-10million-years": ("10,080,000円", 2),
                  "case-takehome-270k-living": ("219,000円", 3), "case-saving-800k-one-year": ("66,667円", 2), "case-saving-70k-monthly": ("8,400,000円", 3), "case-takehome-120k-living": ("112,000円", 3), "case-saving-1million-three-years": ("27,778円", 2), "case-saving-500k-half-year": ("83,334円", 2), "case-takehome-260k-living": ("210,000円", 3), "case-saving-60k-monthly": ("9,200,000円", 2), "case-saving-2million-two-years": ("83,334円", 3), "case-takehome-280k-living": ("232,000円", 3), "case-saving-40k-monthly": ("6,800,000円", 2), "case-saving-5million-three-years": ("138,889円", 3), "case-takehome-210k-living": ("174,000円", 3), "case-saving-300k-one-year": ("12,200円", 2), "case-takehome-240k-living": ("198,000円", 3), "case-saving-1million-half-year": ("1,002,000円", 3), "case-saving-3million-one-year": ("3,004,000円", 4), "case-subscription-review": ("111,360円", 2), "case-allowance-ratio-takehome": ("61,000円", 2), "case-special-expense-annual": ("35,834円", 2), "case-food-1000yen-per-day": ("30,000円", 2), "case-takehome-220k-living": ("129,000円", 3), "case-savings-5million-years": ("33か月", 2), "case-saving-50k-monthly": ("3,000,000円", 2), "case-short-before-payday": ("2,000円", 1), "case-saving-2million-one-year": ("166,667円", 2), "case-saving-100k-monthly": ("12,000,000円", 2), "case-takehome-170k-living": ("100,000円", 3), "case-weekly-food-budget": ("12,857円", 2), "case-takehome-160k-living": ("94,000円", 3), "case-cooking-vs-eating-out": ("27,000円", 1), "case-homecoming-cost": ("86,000円", 1), "case-takehome-190k-living": ("106,000円", 3), "case-saving-3million-three-years": ("83,334円", 2), "case-saving-20k-monthly": ("1,200,000円", 2), "case-takehome-140k-living": ("122,000円", 3), "case-saving-80k-monthly": ("9,600,000円", 2), "case-saving-500k-one-year": ("504,000円", 2), "case-takehome-130k-living": ("110,000円", 3), "case-takehome-230k-living": ("190,000円", 3), "case-saving-1500k-one-year": ("1,504,000円", 3)}
        for slug, (needle, boxes) in wanted.items():
            page = self.page(slug)
            self.assertIn(needle, page, slug)
            self.assertNotIn("直した点", page, slug)                   # the checker's notes are not part of the article
            self.assertNotIn("説明文:", visible_text(page), slug)
            self.assertNotIn('class="consult-hero"', page, slug)
            self.assertEqual(page.count("PR（広告）"), boxes, slug)
            if slug not in ("case-fixed-cost-review", "case-food-cost-saving", "case-single-living-saving"):
                self.assertIn('href="kakei-shindan.html"', page, slug)
            for name in ("index", "cases"):
                self.assertIn(f'href="{slug}.html"', self.page(name), slug)
        for name in ("index", "cases"):
            self.assertNotIn('src="assets/None.webp"', self.page(name))

    def test_the_manuscript_check_never_leaves_a_planned_ad_place_on_the_screen(self):
        import consult_articles  # the module sits next to release_build.py (put on sys.path by load_release_build)
        slots = consult_articles.affiliate_slots()
        self.assertGreaterEqual(len(slots), 4)
        for _, text in slots:
            if text:                      # a bare mark (〔アフィリ設置箇所〕) carries no wording of its own
                self.assertNotIn(text[:12], "".join(self.page(s) for s in CONSULT_SLUGS))


if __name__ == "__main__":
    unittest.main()
