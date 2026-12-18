"""sokuhou/postcheck.py: the live check after a deploy, on a fake site (no network).  Each failure that really happened is reproduced: the category lacks the page, a related
page does not link back, the page is not in the sitemap, an ad that is not the obtained code, a link worded as a URL, an advertiser named without its link."""
from __future__ import annotations

import json
import unittest
from datetime import datetime

from sokuhou import linkage, postcheck

BASE = "https://example.test"
AD = '<a href="https://px.a8.net/x" rel="nofollow">公式を見る</a>'


def crumb(parent, me):
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "t", "item": BASE + "/"}, {"@type": "ListItem", "position": 2, "name": "c", "item": BASE + parent},
                                                           {"@type": "ListItem", "position": 3, "name": "m", "item": BASE + me}]}


def html(body, ld=()):
    return "<html><head><title>t</title>" + "".join('<script type="application/ld+json">' + json.dumps(d) + "</script>" for d in ld) + f"</head><body><h1>h</h1>{body}</body></html>"


def rel(*p):
    return '<h2>関連するページ</h2><ul class="links">' + "".join(f'<li><a href="{x}">{x}</a></li>' for x in p) + "</ul>"


def site(**over):
    pages = {
        "/sitemap.xml": "<urlset><url><loc>%s/a/</loc></url><url><loc>%s/b/</loc></url></urlset>" % (BASE, BASE),
        "/": html('<a href="/cat/">c</a><a href="/a/">a</a>'),
        "/cat/": html('<a href="/a/">a</a><a href="/b/">b</a>'),
        "/a/": html('<p>PR</p>' + AD + '' + rel("/b/"), [crumb("/cat/", "/a/"), {"@type": "Article", "datePublished": "2026-11-15"}]),
        "/b/": html(rel("/a/"), [crumb("/cat/", "/b/"), {"@type": "Article", "datePublished": "2026-11-14"}]),
    }
    pages.update(over)
    return lambda path: (200, pages[path]) if path in pages else (404, "")


class Post(unittest.TestCase):
    def setUp(self):
        self.cfg, self.ads, self.rows = linkage.load_config, linkage.load_advertisers, postcheck.adcodes.load
        postcheck.adcodes.load = lambda path=None: [postcheck.adcodes.entry_of(AD, "t-1", "acme")]
        linkage.load_config = lambda: {"s": {"home_newest": 1}}
        linkage.load_advertisers = lambda site: [{"id": "acme", "names": ["アクメ"], "sites": ["s"]}]

    def tearDown(self):
        linkage.load_config, linkage.load_advertisers = self.cfg, self.ads
        postcheck.adcodes.load = self.rows

    def bad(self, fetch):
        return sorted({(r["page"], r["check"]) for r in postcheck.verify("s", BASE, ["/a/"], fetch) if r["ok"] is False})

    def test_good_site_passes(self):
        self.assertEqual(self.bad(site()), [])

    def test_an_expected_ad_that_is_not_on_the_live_page_fails(self):
        """2026-12-02: the A8 link was added in a commit that had not been deployed, and the check said OK because it only judged the links that were there."""
        rows = postcheck.verify("s", BASE, ["/a/"], site(), expect_hosts=["px.a8.net"])
        self.assertEqual([r["ok"] for r in rows if r["check"] == "expected-ad"], [True])
        rows = postcheck.verify("s", BASE, ["/b/"], site(), expect_hosts=["px.a8.net"])
        self.assertEqual([r["ok"] for r in rows if r["check"] == "expected-ad"], [False])

    def test_an_expected_text_that_is_not_on_the_live_page_fails(self):
        """2026-12-02: the new section was in the commit, the live page still had the old text, and the check said OK."""
        rows = postcheck.verify("s", BASE, ["/a/"], site(), expect_texts=["公式を見る"])
        self.assertEqual([r["ok"] for r in rows if r["check"] == "expected-text"], [True])
        rows = postcheck.verify("s", BASE, ["/a/"], site(), expect_texts=["新しい節の見出し"])
        self.assertEqual([r["ok"] for r in rows if r["check"] == "expected-text"], [False])

    def test_an_expected_text_in_a_heading_counts(self):
        """2026-12-18: the change was a new h2; the page was live and the check said it was not deployed."""
        page = "<html><head><title>題</title></head><body><h1>大見出し</h1><h2>新しい節の見出し</h2><p>本文</p></body></html>"
        base = site()
        fetch = lambda path: (200, page) if path == "/a/" else base(path)
        rows = postcheck.verify("s", BASE, ["/a/"], fetch, expect_texts=["新しい節の見出し", "無い見出し"])
        self.assertEqual([r["ok"] for r in rows if r["check"] == "expected-text"], [True, False])

    def test_category_lacking_the_page(self):
        self.assertIn(("/a/", "parent"), self.bad(site(**{"/cat/": html('<a href="/b/">b</a>')})))

    def test_related_does_not_link_back(self):
        self.assertIn(("/a/", "related"), self.bad(site(**{"/b/": html("<p>x</p>", [crumb("/cat/", "/b/")])})))

    def test_page_missing_from_sitemap(self):
        self.assertIn(("/a/", "sitemap"), self.bad(site(**{"/sitemap.xml": "<urlset><url><loc>%s/b/</loc></url></urlset>" % BASE})))

    def test_newest_article_missing_on_home(self):
        self.assertIn(("/a/", "home"), self.bad(site(**{"/": html('<a href="/cat/">c</a>')})))

    def test_an_attribute_added_to_the_code(self):
        a = html('<p>PR</p>' + AD.replace('rel="nofollow"', 'rel="nofollow sponsored"') + rel("/b/"), [crumb("/cat/", "/a/"), {"@type": "Article", "datePublished": "2026-11-15"}])
        self.assertIn(("/a/", "affiliate"), self.bad(site(**{"/a/": a})))

    def test_changed_code_and_url_text_and_missing_advertiser(self):
        a = html('<p>アクメのセール</p><a href="https://px.a8.net/x">https://www.acme.example/</a>' + rel("/b/"), [crumb("/cat/", "/a/"), {"@type": "Article", "datePublished": "2026-11-15"}])
        got = self.bad(site(**{"/a/": a}))
        self.assertIn(("/a/", "affiliate"), got)
        self.assertIn(("/a/", "link-text"), got)

    def test_the_judge_is_given_the_site_it_judges(self):
        """The live check judges a page with the rule of its own site (yorokobu may carry the API's affiliateUrl as it is), as the build, upload and live gate stages do; without the site a good yorokobu page failed."""
        from unittest import mock

        from sokuhou import adgate
        seen = []
        real = adgate.judge

        def spy(text, page, ctx=None):
            seen.append(ctx.site if ctx else None)
            return real(text, page, ctx)
        with mock.patch.object(adgate, "judge", spy):
            postcheck.verify("yorokobu", BASE, ["/a/"], fetch=site())
        self.assertTrue(seen and set(seen) == {"yorokobu"})

    def test_advertiser_named_without_link(self):
        a = html("<p>アクメのセール</p>" + rel("/b/"), [crumb("/cat/", "/a/"), {"@type": "Article", "datePublished": "2026-11-15"}])
        self.assertIn(("/a/", "advertiser"), self.bad(site(**{"/a/": a})))

    def test_hub_page_naming_an_advertiser_in_passing_is_not_a_failure(self):
        hub = html("<p>アクメのセールの一覧</p>", [crumb("/", "/cat/")])
        rows = postcheck.verify("s", BASE, ["/cat/"], site(**{"/cat/": hub}))
        self.assertFalse([r for r in rows if r["check"] == "advertiser"])

    def test_draft_says_fix_needed(self):
        rows = postcheck.verify("s", BASE, ["/a/"], site(**{"/cat/": html("<p>none</p>")}))
        text, ok = postcheck.render("s", BASE, rows, "t", "", "abc", datetime(2026, 11, 15, 12, 0))
        self.assertFalse(ok)
        self.assertIn("要修正", text)
        rows = postcheck.verify("s", BASE, ["/a/"], site())
        text, ok = postcheck.render("s", BASE, rows, "t", "", "abc", datetime(2026, 11, 15, 12, 0))
        self.assertTrue(ok)
        self.assertIn("自動確認: **OK**", text)


if __name__ == "__main__":
    unittest.main()
