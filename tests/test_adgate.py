"""The affiliate-link gate (sokuhou/adgate.py), all three stages, with the made-up codes of a test.  Each stage is shown to REFUSE: the build, the upload (release, precheck,
the workflows), and the live site."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokuhou import adcodes, adgate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
A8 = ('<a href="https://px.a8.net/svt/ejp?a8mat=TEST01+AAAA+BBBB+CCCC" rel="nofollow">テストの広告の言葉</a>'
      '<img border="0" width="1" height="1" src="https://www10.a8.net/0.gif?a8mat=TEST01+AAAA+BBBB+CCCC" alt="">')
VC = ('<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=2" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=1&pid=2" height="1" width="1" border="0">'
      '見本の店</a>')
YAHOO = '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=9&vc_url=https%3A%2F%2Fstore.shopping.yahoo.co.jp%2Fshop%2F" rel="nofollow">店へ</a>'
WIDGET = ('<script type="text/javascript">rakuten_design="slide";rakuten_affiliateId="00000000.11111111.22222222.33333333";rakuten_size="300x250";</script>'
          '<script type="text/javascript" src="https://xml.affiliate.rakuten.co.jp/widget/js/rakuten_widget.js?1"></script>')
DEST = "https://search.rakuten.co.jp/search/mall/%E3%83%86%E3%82%B9%E3%83%88/"
RK_TAG = ('<a href="https://hb.afl.rakuten.co.jp/hgc/00000000.11111111.22222222.33333333/?pc=https%3A%2F%2Fsearch.rakuten.co.jp%2Fsearch%2Fmall%2F%25E3%2583%2586%25E3%2582%25B9%25E3%2583%2588%2F'
          '&link_type=text&ut=XYZ" target="_blank" rel="nofollow sponsored noopener" style="word-wrap:break-word;">')
RK_GOOD = RK_TAG + "楽天市場の「テスト」の検索結果</a>"
CTX = adgate.Ctx(ads=[adcodes.entry_of(A8, "a8-t"), adcodes.entry_of(VC, "vc-t")], tags={RK_TAG: DEST}, widgets=(WIDGET,), amazon_ids=frozenset({"test-22"}))
BAD_AMAZON = '<a href="https://amzn.to/abc">x</a>'


def page(body: str) -> str:
    return f"<!doctype html>\n<html><body>\n<p>PR</p>\n{body}\n</body></html>\n"


def refused(html: str) -> list[adgate.Problem]:
    return adgate.judge(page(html), "p.html", CTX)[0]


class Accepted(unittest.TestCase):
    def test_every_allowed_form_passes(self):
        body = (f'<div class="w">{A8}</div>\n<p>{VC}</p>\n<aside>{WIDGET}</aside>\n<p>{RK_GOOD}</p>\n<p>{YAHOO}</p>\n'
                '<p><a href="https://www.amazon.co.jp/dp/B000000000/ref=nosim?tag=test-22">Amazonで見る</a></p>\n'
                '<p><a href="https://www.amazon.co.jp/s?k=%E9%98%B2%E7%81%BD&amp;tag=test-22">Amazonで探す</a></p>')
        ctx = adgate.Ctx(ads=CTX.ads, tags=CTX.tags, widgets=CTX.widgets, amazon_ids=CTX.amazon_ids)
        probs, n = adgate.judge(page(body), "p.html", ctx)
        self.assertEqual(probs, [])
        self.assertEqual(n, 7)
        self.assertEqual(len(ctx.undecided), 1)             # the search address is counted, not stopped (D45)

    def test_amazon_search_and_page_addresses_are_counted_not_stopped(self):
        ctx = adgate.Ctx(ads=CTX.ads, tags=CTX.tags, widgets=CTX.widgets, amazon_ids=CTX.amazon_ids)
        for ok in ('<a href="https://www.amazon.co.jp/primeday?tag=test-22">x</a>', '<a href="https://www.amazon.co.jp/gp/goldbox?tag=test-22">x</a>',
                   '<a href="https://www.amazon.co.jp/s?k=x&amp;tag=test-22">x</a>'):
            self.assertEqual(adgate.judge(page(ok), "p.html", ctx)[0], [], ok)
        self.assertEqual(len(ctx.undecided), 3)
        info = adgate.report("x", [], {"files": 1, "originals": 0, "held": 0, "undecided": 3})
        self.assertIn("undecided_amazon=3", info)

    def test_a_page_without_ads_passes(self):
        self.assertEqual(refused('<p>A8.net と楽天アフィリエイトに参加しています。<a href="https://example.com/">公式</a></p>'), [])

    def test_windows_line_ends_do_not_matter(self):
        self.assertEqual(adgate.judge(page(A8).replace("\n", "\r\n"), "p.html", CTX)[0], [])


class Refused(unittest.TestCase):
    def stops(self, html: str, kind: str = ""):
        probs = refused(html)
        self.assertTrue(probs, html[:100])
        if kind:
            self.assertIn(kind, [p.kind for p in probs])
        for p in probs:                                    # the reason never repeats a code or an address
            self.assertNotIn("TEST01", p.why)
            self.assertNotIn("http", p.why)

    def test_one_attribute_added_removed_or_moved_in_an_a8_vc_code(self):
        self.stops(A8.replace('rel="nofollow"', 'rel="nofollow" target="_blank"'), "a8")
        self.stops(A8.replace('rel="nofollow"', 'rel="nofollow sponsored noopener"'), "a8")
        self.stops(A8.replace("<a ", '<a class="btn" '), "a8")
        self.stops(A8.replace('alt="">', 'alt="" loading="lazy">'), "a8")
        self.stops(A8.replace(' rel="nofollow"', ""), "a8")
        self.stops(A8.replace(' alt=""', ""), "a8")
        href = 'href="https://px.a8.net/svt/ejp?a8mat=TEST01+AAAA+BBBB+CCCC"'
        self.stops(A8.replace(f'{href} rel="nofollow"', f'rel="nofollow" {href}'), "a8")
        self.stops(VC.replace('border="0">', 'border="0" alt="">'), "valuecommerce")
        self.stops(VC.replace("<img", "<img data-x=1"), "valuecommerce")

    def test_words_picture_value_and_escaping(self):
        self.stops(A8.replace("テストの広告の言葉", "テストの広告を見る"), "a8")
        self.stops(VC.replace("見本の店", "見本の店で探す"), "valuecommerce")
        self.stops(A8[:A8.index("<img")], "a8")                                         # the counting picture is gone
        self.stops(A8[:A8.index("<img")] + "<span>x</span>" + A8[A8.index("<img"):], "a8")
        self.stops(A8.replace('width="1"', 'width="0"', 1), "a8")
        self.stops(VC.replace("&", "&amp;"), "valuecommerce")
        self.stops(VC.replace('pid=2" rel', 'pid=2&vc_url=https%3A%2F%2Fexample.com%2F" rel'), "valuecommerce")

    def test_a_code_nobody_obtained_and_other_programmes(self):
        self.stops('<a href="https://px.a8.net/svt/ejp?a8mat=OTHER+1+2+3" rel="nofollow">x</a>', "a8")
        self.stops('<a href="https://h.accesstrade.net/sp/cc?rk=abc" rel="nofollow">x</a>', "accesstrade")
        self.stops('<a href="//af.moshimo.com/af/c/click?a_id=1">x</a>', "other")
        self.stops('<a href="https://t.afi-b.com/visit.php?a=1">x</a>', "other")

    def test_rakuten_links_widgets_and_amazon(self):
        self.stops(RK_GOOD.replace("<a ", '<a class="btn" ', 1), "rakuten")
        self.stops(RK_GOOD.replace('style="word-wrap:break-word;"', 'style="word-wrap:break-word;" data-x="1"'), "rakuten")
        self.stops(RK_GOOD.replace("00000000.11111111", "99999999.11111111"), "rakuten")
        self.stops('<a href="https://hb.afl.rakuten.co.jp/hgc/00000000.11111111.22222222.33333333/?pc=x&m=x" rel="nofollow">楽天</a>', "rakuten")     # built by a formula
        self.stops(RK_TAG + "https://example.com/</a>", "rakuten")                                  # an address as the words
        self.stops(RK_TAG + "楽天市場の「テスト」の検索結果 1,000円</a>", "rakuten")
        self.stops(RK_TAG + "楽天をチェック</a>", "rakuten")
        self.stops(WIDGET.replace("300x250", "728x200"), "rakuten")
        self.stops(f'<script>document.write({json.dumps(WIDGET)});</script>', "rakuten")
        self.stops('<a href="https://www.amazon.co.jp/dp/B000000000/ref=nosim?tag=test-22&linkCode=ll1">x</a>', "amazon")
        self.stops('<a href="https://www.amazon.co.jp/dp/B000000000/ref=nosim?tag=other-22">x</a>', "amazon")
        self.stops('<a href="https://www.amazon.co.jp/dp/B000000000?tag=test-22">x</a>', "amazon")
        self.stops('<a href="https://www.amazon.co.jp/s?k=x&amp;low-price=1&amp;tag=test-22">x</a>', "amazon")
        self.stops('<a href="https://www.amazon.co.jp/primeday?tag=other-22">x</a>', "amazon")
        self.stops('<a href="https://www.amazon.co.jp/primeday?linkCode=ll1&amp;tag=test-22">x</a>', "amazon")
        self.stops(BAD_AMAZON, "amazon")

    def test_a_finished_address_in_a_table_passes_but_one_put_together_does_not(self):
        ok = 'const T={"防災":"https://www.amazon.co.jp/s?k=%E9%98%B2%E7%81%BD&tag=test-22"};'
        self.assertEqual(adgate.judge(ok, "a.js", CTX)[0], [])
        self.assertEqual(adgate.judge(ok.replace('"https', "`https").replace('-22"', "-22`"), "a.js", CTX)[0], [])
        escaped = '{"u":"https:\\/\\/www.amazon.co.jp\\/s?k=x\\u0026tag=test-22"}'
        self.assertEqual(adgate.judge(escaped, "a.json", CTX)[0], [])
        for bad in ('const u=`https://www.amazon.co.jp/s?k=${w}&tag=test-22`;', 'const u="https://www.amazon.co.jp/s?k="+w+"&tag=test-22";',
                    'const T={"x":"https://www.amazon.co.jp/s?k=x&tag=other-22"};', 'const T={"x":"https://www.amazon.co.jp/primeday?tag=other-22"};',
                    'const T={"x":"https://www.amazon.co.jp/s?k=x&low-price=1&tag=test-22"};'):
            self.assertTrue(adgate.judge(bad, "a.js", CTX)[0], bad)

    def test_built_by_a_script_or_a_template(self):
        self.stops('<script>var u="https://hb.afl.rakuten.co.jp/hgc/"+id+"/?pc="+x;</script>', "rakuten")
        self.stops('<div data-aff="00000000.11111111.22222222.33333333"></div>', "rakuten")
        self.stops('<script>a.href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid="+S;</script>', "valuecommerce")
        self.stops('<script>var a8 = "https://px.a8.net/svt/ejp?a8mat=" + code;</script>', "a8")


class ApiUrl(unittest.TestCase):
    """yorokobu only: a Rakuten link that is character for character an affiliateUrl of the private data (owner 2026-12-01)."""
    GIVEN = "https://hb.afl.rakuten.co.jp/hgc/g00abcde.0.g00abcde.0/?pc=https%3A%2F%2Fitem.rakuten.co.jp%2Fshop%2Fa%2F&m=https%3A%2F%2Fitem.rakuten.co.jp%2Fshop%2Fa%2F&rafcid=wsc_i_is_x"

    def ctx(self, site="yorokobu"):
        return adgate.Ctx(ads=CTX.ads, tags=CTX.tags, widgets=CTX.widgets, amazon_ids=CTX.amazon_ids, api=frozenset({self.GIVEN})).with_site(site) if site == "other" else             adgate.Ctx(ads=CTX.ads, tags=CTX.tags, widgets=CTX.widgets, amazon_ids=CTX.amazon_ids, site=site, api=frozenset({self.GIVEN}))

    def judged(self, href, site="yorokobu"):
        link = f'<a href="{href.replace("&", "&amp;")}" target="_blank" rel="nofollow sponsored noopener">商品</a>'
        return adgate.judge(page(link), "p.html", self.ctx(site))[0]

    def test_the_given_url_passes_for_yorokobu(self):
        self.assertEqual(self.judged(self.GIVEN), [])

    def test_a_url_that_differs_by_one_character_is_refused(self):
        for bad in (self.GIVEN + "x", self.GIVEN.replace("rafcid=wsc_i_is_x", "rafcid=wsc_i_is_y"), self.GIVEN.replace("&m=", "&n="), self.GIVEN[:-1], self.GIVEN.replace("g00abcde.0.g00abcde.0", "g00abcdf.0.g00abcde.0")):
            self.assertTrue(self.judged(bad), bad)

    def test_other_sites_do_not_get_it(self):
        self.assertTrue(self.judged(self.GIVEN, "kuma"))
        self.assertTrue(self.judged(self.GIVEN, ""))
        self.assertEqual(adgate.Ctx(api=frozenset({self.GIVEN})).with_site("kuma").api, frozenset())

    def test_without_the_private_data_nothing_is_allowed(self):
        c = adgate.Ctx(ads=CTX.ads, tags=CTX.tags, widgets=CTX.widgets, amazon_ids=CTX.amazon_ids, site="yorokobu")
        self.assertTrue(adgate.judge(page(f'<a href="{self.GIVEN}">x</a>'.replace("&", "&amp;")), "p.html", c)[0])

    def test_a_script_or_data_line_with_it_is_still_refused(self):
        self.assertTrue(adgate.judge(page('<script>var u = "' + self.GIVEN + '";</script>'), "p.html", self.ctx())[0])

    def test_the_patrol_takes_the_private_data_of_yorokobu_before_it_looks_at_the_live_pages(self):
        text = (ROOT / ".github" / "workflows" / "ad-patrol.yml").read_text(encoding="utf-8")
        pull = text.index("python -m sites.yorokobu.privatedata pull")
        self.assertLess(pull, text.index("python -m sokuhou.adgate live"))
        self.assertIn("matrix.site.name == 'yorokobu'", text[pull - 600:pull])

    def test_the_urls_are_read_from_the_private_files(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "data").mkdir()
            (Path(t) / "data" / "yorokobu_items.json").write_text(json.dumps({"items": [{"aff": self.GIVEN, "name": "x"}, {"aff": "https://example.com/"}]}), encoding="utf-8")
            self.assertEqual(adgate.api_urls(Path(t)), frozenset({self.GIVEN}))


class Folder(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        (self.root / "index.html").write_text(page(A8), encoding="utf-8")

    def test_scripts_data_templates_and_htaccess_are_read(self):
        self.assertEqual(adgate.check_dir(self.root, CTX)[0], [])
        for name, body in (("assets/a.js", 'u="https://px.a8.net/svt/ejp?a8mat=OTHER"'), ("api/shelf.php", "<?php $u='https://hb.afl.rakuten.co.jp/hgc/';"),
                           ("data.json", '{"u":"https:\\/\\/www.amazon.co.jp\\/dp\\/B000000000?tag=test-22"}'), (".htaccess", "Redirect 302 /go https://amzn.to/x"),
                           ("post.txt", "https://a.r10.to/abc")):
            f = self.root / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(body, encoding="utf-8")
            self.assertEqual([p.page for p in adgate.check_dir(self.root, CTX)[0]], [name], name)
            f.unlink()

    def test_nothing_to_check_is_a_stop_not_a_pass(self):
        (self.root / "index.html").unlink()
        with mock.patch.object(adgate, "enforced_sites", return_value=["x"]):
            self.assertEqual(adgate.main(["release", str(self.root), "--site", "x"]), adgate.BROKEN)

    def test_social_posts(self):
        self.assertTrue(adgate.problems_in_post("今日の話題 https://a.r10.to/abc", CTX))
        self.assertEqual(adgate.problems_in_post("今日の話題 https://example.com/page/", CTX), [])
        with tempfile.TemporaryDirectory() as d:
            ok, bad = Path(d) / "ok.md", Path(d) / "kit" / "c.txt"
            ok.write_text("あと3日 https://example.com/x/", encoding="utf-8")
            bad.parent.mkdir()
            bad.write_text("https://amzn.to/abc", encoding="utf-8")
            self.assertEqual(adgate.check_posts([str(ok)], CTX), [])
            self.assertEqual([p.page for p in adgate.check_posts([str(ok), str(bad.parent)], CTX)], ["c.txt"])
            with mock.patch.object(adgate, "enforced_sites", return_value=["x"]):
                self.assertEqual(adgate.main(["post", str(Path(d) / "none"), "--site", "x"]), adgate.BROKEN)
                self.assertEqual(adgate.main(["post", str(bad), "--site", "x"]), adgate.STOP)
            with mock.patch.object(adgate, "enforced_sites", return_value=[]):
                self.assertEqual(adgate.main(["post", str(bad), "--site", "x"]), 0)


class BuildStage(unittest.TestCase):
    """Stage 1: a page that is not allowed is never written."""

    def test_assert_build_refuses_for_an_enforced_site_and_counts_for_a_pending_one(self):
        pages = {"index.html": page(A8), "a/index.html": page(BAD_AMAZON), "logo.png": b"\x89PNG amzn.to/abc"}
        self.assertRaises(RuntimeError, adgate.assert_build, pages, "x", CTX, ["x"])
        adgate.assert_build(pages, "x", CTX, ["other"])
        adgate.assert_build({"index.html": page(A8)}, "x", CTX, ["x"])

    def test_write_pages_refuses_before_writing_a_file(self):
        from sokuhou import sitekit
        with tempfile.TemporaryDirectory() as d, mock.patch.object(sys, "argv", ["sites/zz/build.py"]), mock.patch.object(adgate, "enforced_sites", return_value=["zz"]), \
                mock.patch.object(adgate.Ctx, "load", return_value=CTX):
            self.assertRaises(RuntimeError, sitekit.write_pages, {"index.html": page(BAD_AMAZON)}, Path(d))
            self.assertEqual(list(Path(d).iterdir()), [])
            sitekit.write_pages({"index.html": page(A8)}, Path(d))
            self.assertTrue((Path(d) / "index.html").exists())

    def test_guard_folder_fails_the_build_of_an_enforced_site(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "index.html").write_text(page(BAD_AMAZON), encoding="utf-8")
            self.assertRaises(SystemExit, adgate.guard_folder, Path(d), "x", CTX, ["x"])
            adgate.guard_folder(Path(d), "x", CTX, ["other"])

    def test_the_builders_call_the_gate(self):
        for rel in ("sites/saichin/build.py", "sites/moneyinfo/build.py", "sites/shiken/build.py"):
            self.assertIn("adgate.guard_folder", (ROOT / rel).read_text(encoding="utf-8"), rel)
        self.assertIn("adgate.assert_build", (ROOT / "sokuhou" / "sitekit.py").read_text(encoding="utf-8"))
        with mock.patch.object(sys, "argv", ["C:\\x\\sites\\kuma\\build.py"]):
            self.assertEqual(adgate.site_of_script(), "kuma")
        with mock.patch.object(sys, "argv", ["tests/run_tests.py"]):
            self.assertIsNone(adgate.site_of_script())


class Live(unittest.TestCase):
    """Stage 3: the real pages."""

    def fetch(self, pages):
        return lambda url: (200, pages[url].encode()) if url in pages else (404, b"")

    def site(self, **over):
        pages = {"https://s.test/sitemap.xml": "<urlset><url><loc>https://s.test/a/</loc></url></urlset>", "https://s.test/": page('<script src="/j.js"></script>'),
                 "https://s.test/a/": page(A8), "https://s.test/j.js": "var x=1;"}
        pages.update(over)
        return pages

    def test_a_clean_live_site_passes(self):
        probs, info = adgate.check_live("https://s.test", CTX, self.fetch(self.site()))
        self.assertEqual((probs, info["originals"]), ([], 1))

    def test_a_changed_link_a_script_and_a_missing_page_stop(self):
        for over, where in (({"https://s.test/a/": page(A8.replace('rel="nofollow"', 'rel="nofollow" target="_blank"'))}, "/a/"),
                            ({"https://s.test/j.js": 'u="https://amzn.to/x"'}, "/j.js"),
                            ({"https://s.test/sitemap.xml": "<urlset><url><loc>https://s.test/gone/</loc></url></urlset>"}, "/gone/")):
            probs = adgate.check_live("https://s.test", CTX, self.fetch(self.site(**over)))[0]
            self.assertIn(where, [p.page for p in probs])

    def test_no_sitemap_is_a_stop(self):
        self.assertRaises(ValueError, adgate.check_live, "https://s.test", CTX, self.fetch({}))

    def test_postcheck_uses_the_same_judge(self):
        self.assertIn("adgate", (ROOT / "sokuhou" / "postcheck.py").read_text(encoding="utf-8"))


class Seal(unittest.TestCase):
    def test_a_changed_seal_stops_and_an_unset_one_warns(self):
        now = adgate.seal()
        with mock.patch.object(adgate, "enforced_sites", return_value=["kurashi"]):
            self.assertEqual(adgate.main(["seal", "--expect", now]), 0)
            self.assertEqual(adgate.main(["seal", "--expect", "0" * 64]), adgate.STOP)
            self.assertEqual(adgate.main(["seal", "--expect", ""]), 0)                 # not set: the owner is asked to set it (a warning), nothing is blocked

    def test_a_change_to_any_protected_file_changes_the_seal(self):
        with tempfile.TemporaryDirectory() as d:
            for rel in adgate.PROTECTED:
                f = Path(d) / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("one\n", encoding="utf-8")
            first = adgate.seal(Path(d))
            for rel in adgate.PROTECTED:
                (Path(d) / rel).write_text("two\n", encoding="utf-8")
                self.assertNotEqual(adgate.seal(Path(d)), first, rel)
                (Path(d) / rel).write_bytes(b"one\r\n")
                self.assertEqual(adgate.seal(Path(d)), first, rel)

    def test_the_registers_and_the_judges_are_sealed(self):
        for rel in ("sokuhou/adcodes.py", "data/ad_code_hashes.json", "sokuhou/rakutenlinks.py", "data/rakuten_link_codes.json", "sokuhou/rakutenwidget.py", adgate.LIST):
            self.assertIn(rel, adgate.PROTECTED)


class Pending(unittest.TestCase):
    """Every site of data/sites.json is stopped except the pending ones; the pending list only shrinks."""

    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.git("init", "-q")
        self.sites(["a", "b", "c"])
        self.put("build/index.html", page(BAD_AMAZON))
        self.pending(["a", "b"])

    def git(self, *a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false", *a], cwd=self.root, check=True, capture_output=True)

    def put(self, rel, text):
        f = self.root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8", newline="\n")

    def sites(self, names):
        self.put("data/sites.json", json.dumps({"sites": [{"name": n} for n in names]}))

    def pending(self, names, commit=True):
        self.put(adgate.LIST, json.dumps({"pending": names}))
        if commit:
            self.git("add", "-A")
            self.git("commit", "-qm", "list", "--allow-empty")

    def release(self, site):
        real = adgate.enforced_sites
        with mock.patch.object(adgate, "enforced_sites", lambda *a, **k: real(self.root)), mock.patch.object(adgate.Ctx, "load", return_value=CTX), \
                mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}):
            return adgate.main(["release", str(self.root / "build"), "--site", site])

    def test_a_pending_site_is_counted_and_never_stopped_the_others_are(self):
        self.assertEqual(self.release("a"), 0)
        self.assertEqual(self.release("c"), adgate.STOP)

    def test_a_new_site_is_enforced_by_being_added_to_the_register(self):
        self.sites(["a", "b", "c", "brand-new"])
        self.assertEqual(sorted(adgate.enforced_sites(self.root)), ["brand-new", "c"])
        self.assertEqual(self.release("brand-new"), adgate.STOP)

    def test_the_pending_list_may_shrink_and_never_grow(self):
        self.pending(["a"])
        self.assertEqual(adgate.pending_sites(self.root), ["a"])
        for names in (["a", "b"], ["a", "c"], ["c"]):               # a name that left comes back, or a new one is added
            self.pending(names, commit=False)
            self.assertRaises(adgate.Tampered, adgate.pending_sites, self.root)
            for site in ("a", "b", "c"):
                self.assertEqual(self.release(site), adgate.BROKEN, (names, site))
        self.pending(["a", "b"], commit=True)
        self.assertRaises(adgate.Tampered, adgate.pending_sites, self.root)

    def test_a_growth_hidden_behind_a_merge_is_seen(self):
        self.pending(["a"])
        self.git("branch", "-q", "side")
        tip = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()
        self.git("checkout", "-q", "side")
        self.put("note.txt", "x")
        self.git("add", "-A")
        self.git("commit", "-qm", "side")
        self.git("merge", "-q", "-s", "ours", "-m", "keep side", tip)
        self.pending(["a", "b"])
        self.assertRaises(adgate.Tampered, adgate.pending_sites, self.root)

    def test_a_missing_or_broken_list_and_an_unknown_name_stop(self):
        self.put(adgate.LIST, "{")
        self.assertEqual(self.release("c"), adgate.BROKEN)
        (self.root / adgate.LIST).unlink()
        self.assertEqual(self.release("c"), adgate.BROKEN)
        self.pending(["no-such-site"], commit=False)
        self.assertRaises(adgate.Tampered, adgate.pending_sites, self.root)

    def test_a_pending_site_that_cannot_be_checked_is_still_not_stopped(self):
        real = adgate.enforced_sites
        with mock.patch.object(adgate, "enforced_sites", lambda *a, **k: real(self.root)), mock.patch.object(adgate.Ctx, "load", return_value=CTX):
            self.assertEqual(adgate.main(["release", str(self.root / "nothing"), "--site", "a"]), 0)
            self.assertEqual(adgate.main(["release", str(self.root / "nothing"), "--site", "c"]), adgate.BROKEN)

    def test_the_real_list_names_only_sites_that_exist(self):
        self.assertTrue(set(adgate.pending_sites(ROOT)) <= set(adgate.site_names(ROOT)))


class UploadStage(unittest.TestCase):
    """Stage 2: publish.ps1 (precheck) and deploy.yml."""

    def test_deploy_runs_the_gate_before_the_server_for_every_site_and_without_a_switch(self):
        y = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        at = y.index("python -m sokuhou.adgate release release --site")
        self.assertLess(y.index("- name: Hidden demo for atomou"), at)
        self.assertLess(at, y.index("- name: Check the server"))
        self.assertLess(at, y.index("sites.yorokobu.privatedata push"))
        self.assertLess(at, y.index("sokuhou.deployupload"))
        step = y[y.rindex("- name:", 0, at):y.index("- name:", at)]
        self.assertIn("if: steps.gate.outputs.go == 'true'\n", step)
        for bad in ("continue-on-error", "||", "fast", "shadow", "ratchet"):
            self.assertNotIn(bad, step.split("run:")[1] if bad != "continue-on-error" else step)

    def test_the_live_check_puts_the_previous_version_back(self):
        y = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        verify = y[y.index("- name: Verify the live site, roll back"):y.index("- name: How long the change waited")]
        self.assertLess(verify.index('sokuhou.adgate live --base "$URL" --site "$SITE" --enforced-only || ok=0'), verify.index("rolling back"))
        self.assertIn('seal --expect "$SEAL" --site ${{ matrix.site }}', y)
        self.assertIn("fetch-depth: 0", y[y.index("  deploy:"):y.index("- name: Affiliate-link gate seal")])

    def test_the_patrol_covers_every_site_of_the_register(self):
        patrol = (ROOT / ".github" / "workflows" / "ad-patrol.yml").read_text(encoding="utf-8")
        for need in ("schedule:", "sokuhou.adgate live --base", "sokuhou.adgate seal --expect", "contents: read", "data/sites.json"):
            self.assertIn(need, patrol)

    def test_social_posts_are_checked_before_they_are_sent(self):
        y = (ROOT / ".github" / "workflows" / "atomou-social.yml").read_text(encoding="utf-8")
        self.assertLess(y.index("sokuhou.adgate post"), y.index("--out /dev/null --post"))
        from sokuhou import wadaipost
        post = {"id": "1", "body": "https://a.r10.to/abc", "reply": ""}
        with mock.patch.object(adgate, "enforced_sites", return_value=["x"]), mock.patch.object(adgate.Ctx, "load", return_value=CTX):
            self.assertEqual([f.level for f in wadaipost.check_post(post, {"site": "x"}) if f.code == "AD1"], ["error"])
            self.assertEqual([f.level for f in wadaipost.check_post(post) if f.code == "AD1"], ["warn"])

    def test_no_exception_switch_exists(self):
        code = (ROOT / "sokuhou" / "adgate.py").read_text(encoding="utf-8")
        for bad in ("--mode", "--write-baseline", "--skip", "--allow", "--warn", "baseline"):
            self.assertNotIn(bad, code)

    def test_precheck_builds_only_enforced_sites_these_commits_touch(self):
        reg = json.loads((ROOT / "data" / "sites.json").read_text(encoding="utf-8"))
        self.assertEqual(adgate.sites_touched(["sites/kuma/build.py"], reg), ["kuma"])
        self.assertEqual(adgate.sites_touched(["sokuhou/adgate.py", "tests/test_kuma_build.py"], reg), [])


if __name__ == "__main__":
    unittest.main()
