"""/research/ (sites/kuma/research.py): the notes are checked before they are published, and every published note is consistent with its own numbers."""
import copy
import json
import re
import tempfile
import unittest
from pathlib import Path

from sites.kuma import build, research
from sokuhou import sitecheck
from sokuhou.sitekit import BuildError
from sokuhou.sources import env_kuma
from tests.test_kuma_build import CFG, FIX, HAVE_PYPDF, raw_data
from sokuhou import adcodes

ROOT = Path(__file__).resolve().parents[1]
DOCS = research.load()


def sample():
    return {
        "slug": "sample-note", "date": "2026-10-15", "data_as_of": "2026-10-13", "title": "見本の研究ノート(件数を数えた)", "h1": "見本の研究ノート",
        "description": "見本の説明です。", "lead": "これは見本の研究ノートです。数えたのは見本の記録の件数で、四十字を超える長さにしてあります。",
        "findings": ["一つ目のわかったこと。", "二つ目のわかったこと。"],
        "sections": [{"h2": "一つ目", "paragraphs": ["本文です。[[ランキング|/ranking/sightings/]]をご覧ください。"], "chart": {"kind": "bars", "labels": ["a", "b"], "values": [1, 2], "title": "t", "desc": "d"}},
                     {"h2": "二つ目", "table": {"head": ["x", "y"], "rows": [["1", "2"]]}}],
        "method": ["数え方。"], "caveats": ["言えないこと。"], "credits": ["出典:見本のデータ(CC BY 4.0)を加工して作成"],
        "script": "sites/kuma/research/scripts/common.py",
    }


class ValidationTest(unittest.TestCase):
    def test_a_good_note_has_no_problems(self):
        self.assertEqual(research.problems(sample(), ROOT), [])

    def test_each_rule_is_caught(self):
        def bad(mutate):
            d = sample()
            mutate(d)
            return research.problems(d, ROOT)
        self.assertTrue(any("missing" in p for p in bad(lambda d: d.pop("method"))))
        self.assertTrue(any("claim not allowed" in p for p in bad(lambda d: d["findings"].__setitem__(0, "この県は安全です。"))))
        self.assertTrue(any("claim not allowed" in p for p in bad(lambda d: d["sections"][0]["paragraphs"].append("必ず出会います。"))))
        self.assertTrue(any("table rows" in p for p in bad(lambda d: d["sections"][1]["table"]["rows"].append(["1"]))))
        self.assertTrue(any("bar chart" in p for p in bad(lambda d: d["sections"][0]["chart"]["values"].append(3))))
        self.assertTrue(any("slug" in p for p in bad(lambda d: d.__setitem__("slug", "Bad Slug"))))
        self.assertTrue(any("ISO date" in p for p in bad(lambda d: d.__setitem__("date", "15 Oct"))))
        self.assertTrue(any("description" in p for p in bad(lambda d: d.__setitem__("description", "あ" * 161))))
        self.assertTrue(any("script not found" in p for p in bad(lambda d: d.__setitem__("script", "sites/kuma/research/scripts/nothing.py"))))
        self.assertTrue(any("internal link" in p for p in bad(lambda d: d["sections"][0]["paragraphs"].append("[[x|/live/akita]]"))))
        self.assertTrue(any("credits" in p for p in bad(lambda d: d.__setitem__("credits", ["どこかのデータ"]))))
        self.assertTrue(any("findings" in p for p in bad(lambda d: d.__setitem__("findings", ["一つだけ。"]))))

    def test_an_agency_name_on_screen_is_caught_but_the_licence_credit_may_name_it(self):
        """Owner 2026-11-15/17: no source name on screen; only the credit line (the licence) may carry it."""
        def bad(mutate):
            d = sample()
            mutate(d)
            return [p for p in research.problems(d, ROOT) if "source name" in p]
        self.assertTrue(bad(lambda d: d["sections"][0]["paragraphs"].append("環境省の表で数えました。")))
        self.assertTrue(bad(lambda d: d["method"].append("環境省は、件数を公表しています。")))
        self.assertTrue(bad(lambda d: d["sections"][1]["table"]["rows"][0].__setitem__(0, "環境省148件")))
        self.assertTrue(bad(lambda d: d["sections"][1]["table"].__setitem__("note", "環境省の表の数字です。")))
        self.assertTrue(bad(lambda d: d["sections"][0]["chart"].__setitem__("title", "環境省の表(件)")))
        self.assertTrue(bad(lambda d: d.__setitem__("related", [{"label": "出没の減り方(環境省の表)", "href": "/research/x/"}])))
        self.assertTrue(bad(lambda d: d.__setitem__("title", "環境省の表と合うか")))
        self.assertEqual(bad(lambda d: d.__setitem__("credits", ["出典:環境省「クマに関する各種情報・取組」を加工して作成。環境省が作成したものではありません"])), [])

    def test_no_published_note_names_an_agency_outside_its_credits(self):
        for d in DOCS:
            self.assertEqual([p for p in research.problems(d, ROOT) if "source name" in p], [], d["slug"])

    def test_the_hub_page_does_not_name_an_agency(self):
        src = Path(research.__file__).read_text(encoding="utf-8")
        hub = src[src.index("def hub_page"):src.index("def home_block")]
        self.assertNotIn("環境省", hub)

    def test_a_duplicate_slug_stops_the_build(self):
        with self.assertRaises(BuildError):
            research.check([sample(), sample()], ROOT)

    def test_text_is_escaped_and_only_site_links_are_made(self):
        html = research.inline("<b>x</b> [[秋田県|/live/akita/]] [[外|https://evil.example/]]")
        self.assertNotIn("<b>", html)
        self.assertIn('<a href="/live/akita/">秋田県</a>', html)
        self.assertNotIn('href="https://evil', html)


class PublishedNotesTest(unittest.TestCase):
    def test_there_is_at_least_one_note_and_every_one_passes(self):
        self.assertTrue(DOCS)
        research.check(DOCS, ROOT)
        self.assertEqual(len({d["slug"] for d in DOCS}), len(DOCS))

    def test_the_credits_are_the_ones_the_data_files_carry(self):
        credits = {json.loads(p.read_text(encoding="utf-8")).get("credit") for p in (ROOT / "data").glob("*_kuma.json")}
        credits.add("出典:環境省「クマに関する各種情報・取組」の公表資料(速報値)を加工して作成。環境省が作成したものではありません")      # the Ministry's tables (data/env_kuma.json has no credit field: this is the site's own footer text, see build.SOURCE_HTML)
        credits |= {"出典:" + c for c in list(credits) if c}      # a data file whose credit has no leading 出典 (higumap_kuma.json) is credited with the prefix the note check asks for
        self.assertIn("環境省「クマに関する各種情報・取組」", re.sub(r"<[^>]+>", "", build.SOURCE_HTML))
        for d in DOCS:
            for c in d["credits"]:
                self.assertIn(c, credits, f"{d['slug']}: credit differs from every data file: {c[:40]}")

    def test_hour_of_day_note_agrees_with_itself(self):
        d = next(x for x in DOCS if x["slug"] == "hour-of-day")
        hours, table = d["sections"][0]["chart"], d["sections"][1]["table"]
        self.assertEqual(len(hours["values"]), 24)
        self.assertAlmostEqual(sum(hours["values"]), 100, delta=1.2)                        # shares of one total (rounded to 0.1)
        total = sum(int(r[1].replace(",", "")) for r in table["rows"])
        self.assertIn(f"{total:,}件", d["lead"])                                              # the lead's total is the table's total
        for r in table["rows"]:
            self.assertAlmostEqual(sum(int(c.rstrip("%")) for c in r[2:]), 100, delta=2)      # four bands of one prefecture
        for r in d["sections"][3]["table"]["rows"]:
            wk, we, ratio = float(r[1]), float(r[2]), int(r[3].rstrip("%"))
            self.assertAlmostEqual(we / wk * 100, ratio, delta=4)                              # the ratio is of the shown (rounded) averages


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class RenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        cls.docs = [sample(), {**copy.deepcopy(sample()), "slug": "second-note", "date": "2026-10-14", "h1": "二つ目の見本"}]
        raw = raw_data()
        raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        cls.files = build.render_site(raw, CFG, cls.out, release=True, research=cls.docs)
        cls.empty = build.render_site(raw, CFG, Path(cls.tmp.name) / "e", release=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_the_hub_and_each_note_are_pages_linked_from_the_home_page_and_the_checker_passes(self):
        for rel in ("research/index.html", "research/sample-note/index.html", "research/second-note/index.html"):
            self.assertIn(rel, self.files)
        home = self.read("index.html")
        self.assertIn('href="/research/sample-note/"', home)
        self.assertIn('href="/research/"', home)
        self.assertLess(home.index("sample-note"), home.index("second-note"))                  # newest first
        self.assertEqual(sitecheck.check_dir(self.out, CFG["site_url"]), [])

    def test_a_note_shows_what_was_found_how_it_was_counted_and_what_it_cannot_say(self):
        html = re.sub(r"<[^>]+>", " ", self.read("research/sample-note/index.html"))
        for part in ("わかったこと", "数え方", "この分析で言えないこと", "出典:見本のデータ", "sites/kuma/research/scripts/common.py", "2026年10月13日までのもの"):
            self.assertIn(part, html)

    def test_the_sitemap_date_of_a_note_is_the_day_it_was_written_and_the_hub_takes_the_newest(self):
        sm = dict(re.findall(r"<loc>https://kuma-sokuho.com([^<]*)</loc><lastmod>([^<]+)</lastmod>", self.read("sitemap.xml")))
        self.assertEqual(sm["/research/second-note/"], "2026-10-14")
        self.assertEqual(sm["/research/sample-note/"], "2026-10-15")
        self.assertEqual(sm["/research/"], "2026-10-15")

    def test_without_notes_there_is_no_page_and_no_link(self):
        self.assertNotIn("research/index.html", self.empty)
        self.assertNotIn('href="/research/"', (Path(self.tmp.name) / "e" / "index.html").read_text(encoding="utf-8"))


MIN_NOTES, MIN_NOTE_CHARS = 15, 2000


def note_chars(html: str) -> int:
    """The characters of one note page without spaces, leaving out the navigation and the list of the other notes."""
    main = html.split("<main", 1)[1].split("</main>", 1)[0]
    main = re.sub(r"<h2>ほかの研究ノート</h2>.*?</ul>", "", main, flags=re.S)
    main = re.sub(r"<(nav|script|style|svg).*?</>", "", main, flags=re.S)
    return len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", main)))


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class NoteDepthTest(unittest.TestCase):
    """The notes that are in the repository: how many there are and how long each page is (AdSense review, 2026-10-20: depth is what the site needs more of)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = raw_data()
        raw["notices"] = []
        cls.out = Path(cls.tmp.name) / "site"
        build.render_site(raw, CFG, cls.out, release=True, research=DOCS)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_there_are_at_least_fifteen_notes(self):
        self.assertGreaterEqual(len(DOCS), MIN_NOTES)

    def test_every_note_page_has_at_least_2000_characters(self):
        for d in DOCS:
            html = (self.out / "research" / d["slug"] / "index.html").read_text(encoding="utf-8")
            self.assertGreaterEqual(note_chars(html), MIN_NOTE_CHARS, d["slug"])

    def test_the_length_check_fails_for_a_short_note(self):
        short = {**sample(), "slug": "short-note"}
        with tempfile.TemporaryDirectory() as tmp:
            build.render_site(raw_data(), CFG, Path(tmp) / "s", release=True, research=[short])
            self.assertLess(note_chars((Path(tmp) / "s" / "research" / "short-note" / "index.html").read_text(encoding="utf-8")), MIN_NOTE_CHARS)

    def test_every_note_says_how_it_was_counted_and_what_it_cannot_say_and_names_its_script(self):
        for d in DOCS:
            self.assertTrue(d["method"] and d["caveats"] and d["script"].startswith("sites/kuma/research/scripts/"), d["slug"])
            self.assertTrue((ROOT / d["script"]).is_file(), d["slug"])


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class NextActionOnNotesTest(unittest.TestCase):
    """2026-11-30: the winter note was planned with its 「次の行動」 box (PR links to the gear); other notes get none."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        raw = raw_data()
        raw["notices"] = []
        build.render_site(raw, {**CFG, "rakuten_affiliate_id": "aaa.bbb.ccc.ddd", "amazon_tracking_id": "amazonmacs-22"}, cls.out, release=True, research=DOCS)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_research_page_named_for_a_box_exists_and_has_one_with_marked_links(self):
        named = [rel for rel in build.NEXT_ACTION_PAGES if rel.startswith("research/")]
        self.assertIn("research/winter-months/index.html", named)
        for rel in named:
            html = (self.out / rel).read_text(encoding="utf-8")                      # a mistyped slug has no page and fails here
            box = re.search(r'<aside class="pr-guide-box next-action">.*?</aside>', html, re.S).group(0)
            self.assertEqual(adcodes.problems(box), [], rel)      # an A8 ad is the obtained code: no rel / target of ours is asked of it (2026-12-01)
            ext = [a for h, a in re.findall(r"<a href=\"([^\"]+)\"([^>]*)>", box) if h.startswith("http") and not h.startswith("https://px.a8.net/")]
            self.assertGreaterEqual(len(ext), 4)
            self.assertTrue(all('rel="nofollow sponsored noopener"' in a and 'target="_blank"' in a for a in ext))
            self.assertIn("PR", box)

    def test_a_note_that_is_not_named_gets_no_box(self):
        self.assertNotIn("next-action", (self.out / "research" / "hour-of-day" / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
