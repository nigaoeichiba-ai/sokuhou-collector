"""The bear site: built from the ministry's PDFs (the test fixtures), checked against numbers from outside the code."""
import csv
import io
import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

try:
    import pypdf  # noqa: F401
    HAVE_PYPDF = True
except ImportError:
    HAVE_PYPDF = False

from sites.kuma import build, charts, content, indexing
from sites.kuma import live as live_mod
from sokuhou import rakutenlinks, sitecheck
from sokuhou.sitekit import BuildError
from sokuhou.sources import env_kuma
from sokuhou import adcodes

FIX = Path(__file__).parent / "fixtures"
CFG = {"site_url": "https://kuma-sokuho.com", "site_name": "クマ出没速報", "operator_name": "テスト運営",
       "contact_form_url": "https://forms.example.com/x", "contact_email": None, "adsense_pub_id": None,
       "bluesky_handle": "info-s.bsky.social", "x_handle": "infosokuho"}
LINKS = {"秋田": [{"label": "テスト", "url": "https://www.pref.akita.lg.jp/x", "source": "pref"}]}


def raw_data():
    page = ('<a href="r08jiko-gaiyo.pdf">a</a><a href="r08kinkyu-jishi.pdf">b</a>'
            '<a href="r07jiko-gaiyo.pdf">c</a><a href="r07kinkyu-jishi.pdf">d</a>').encode()
    files = {"syutubotu.pdf": "env_kuma_syutubotu.pdf", "injury-qe.pdf": "env_kuma_injury.pdf",
             "r08jiko-gaiyo.pdf": "env_kuma_r08_fatal.pdf", "r08kinkyu-jishi.pdf": "env_kuma_r08_emergency.pdf",
             "r07jiko-gaiyo.pdf": "env_kuma_r07_fatal.pdf", "r07kinkyu-jishi.pdf": "env_kuma_r07_emergency.pdf"}

    def fake(url):
        name = url.rsplit("/", 1)[1]
        return SimpleNamespace(body=page if name == "effort12.html" else (FIX / files[name]).read_bytes())
    with mock.patch.object(env_kuma, "fetch", fake):
        return env_kuma.collect()


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class KumaSiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = raw_data()
        cls.raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        cls.files = build.render_site(cls.raw, CFG, cls.out, release=True, links=LINKS)
        cls.d = build.prepare(cls.raw)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    # ---- the numbers
    def test_home_shows_the_national_figures(self):
        html = self.read("index.html")
        for text in ("50,801件", "20,513", "約2.5倍", "216件・238人(うち死亡13人)", "17,362件"):
            self.assertIn(text, html)

    def test_deaths_ranking_adds_up_from_the_injury_table(self):
        """The deaths page is a second reading of the same table: its totals are recomputed here, year by year, straight from the raw ministry data."""
        html = self.read("ranking/deaths/index.html")
        years = [y for y in self.raw["injuries"]["years"] if y != self.d["cur"]]
        tot = {p["name"]: sum(p["by_year"][y][2] for y in years) for p in self.raw["injuries"]["prefectures"]}
        top = max(tot.values())
        self.assertGreater(top, 0)
        nat = sum(v[2] for y, v in self.raw["injuries"]["national"].items() if y in years)
        self.assertEqual(sum(tot.values()), nat)               # the 39 rows add up to the national row
        self.assertIn(f"{nat}人", html)
        self.assertIn(f"<td>{top}</td>", html.replace("<td class=\"num\">", "<td>"))
        self.assertIn("速報値", html)
        self.assertIn("/ranking/deaths/", self.read("ranking/injuries/index.html"))

    def test_the_two_pictograms_on_the_home_page_have_a_visible_caption_and_link_to_their_guide(self):
        html = self.read("index.html")
        figs = re.findall(r'<figure><a href="(/guide/[a-z]+/)"><img [^>]*pictogram[^>]*></a><figcaption>(.*?)</figcaption></figure>', html, re.S)
        self.assertEqual([f[0] for f in figs], ["/guide/prepare/", "/guide/encounter/"])
        self.assertIn("鈴など", figs[0][1])
        self.assertIn("走って逃げない", figs[1][1])
        for href, _ in figs:
            self.assertIn(href.strip("/") + "/index.html", self.files)
        self.assertEqual(len(re.findall(r"<img [^>]*pictogram", html)), len(figs))      # no picture without its caption

    def test_ranking_matches_the_press_top_five(self):
        html = self.read("ranking/sightings/index.html")
        rows = re.findall(r'<tr><td>(\d+)</td><td><a href="/([a-z]+)/">', html.split("</table>")[0])      # the full-year table comes first
        self.assertEqual([slug for _, slug in rows[:5]], ["akita", "iwate", "miyagi", "niigata", "aomori"])
        self.assertEqual(rows[0][0], "1")
        self.assertEqual(len(rows), 37)  # 39 listed; Hokkaido and Chiba have "-" instead of figures

    def test_akita_page_matches_the_prefecture_own_figures(self):
        html = self.read("akita/index.html")
        self.assertIn("13,592件", html)
        self.assertIn("39道府県中1位", html)
        self.assertIn("59件・67人(うち死亡4人)", html)  # Akita Prefecture itself reports 59 cases, 67 people for FY R07
        self.assertNotIn("https://www.pref.akita.lg.jp/x", html)       # no outbound source link (owner 2026-11-15)

    def test_months_not_yet_published_are_gaps_not_zeros(self):
        nat = self.d["national"]["monthly"]["R08"]
        self.assertEqual(nat[4:], [None] * 8)
        self.assertEqual(self.d["latest_month"], 7)
        self.assertEqual(self.d["nat_ytd"]["R08"], 17362)

    def test_year_on_year_ranking_excludes_small_bases(self):
        html = self.read("ranking/change/index.html")
        slugs = [x for x in re.findall(r'<a href="/([a-z]+)/">', html.split("<tbody>")[1]) if x in self.d["by_slug"]]
        self.assertTrue(slugs)
        for slug in slugs:
            self.assertGreaterEqual(self.d["by_slug"][slug]["ytd"]["R07"], 30)

    def test_prefectures_without_figures_are_named_where_the_text_says_so(self):
        nodata = [r["name"] for r in self.d["rows"] if not r["has"]]
        self.assertEqual(nodata, ["北海道", "千葉県"])
        self.assertIn("北海道と千葉県は、公的な表に数値がありません", self.read("ranking/sightings/index.html"))
        self.assertIn("北海道と千葉県は、出没件数の欄が", self.read("guide/data/index.html"))
        self.assertIn("数値がありません(「-」)", self.read("chiba/index.html"))

    def test_text_comes_from_the_data(self):
        self.assertEqual(self.d["peak_month"], 10)
        self.assertIn("10月が最も多く(15,998件)", self.read("index.html"))

    # ---- cautions and honesty
    def test_every_comparison_page_carries_the_ministry_caution(self):
        for rel in ("ranking/sightings/index.html", "ranking/change/index.html", "ranking/injuries/index.html",
                    "trend/index.html", "akita/index.html"):
            html = self.read(rel)
            self.assertIn("速報値", html, rel)
            self.assertIn("都道府県ごとに異なる方法", html, rel)

    def test_freshness_statement_names_the_months_and_dates(self):
        html = self.read("index.html")
        self.assertIn("出没件数は7月分まで(2026年9月9日更新)", html)
        self.assertIn("令和8年8月末", html)
        self.assertIn("緊急銃猟は9月30日分まで(2026年10月1日更新)", html)

    def test_standing_bear_is_not_described_as_a_threat(self):
        """2026-12-14: the guide said a standing bear is threatening (and fleeing); the Hokkaido guidance says it is looking around or for a way out."""
        html = self.read("guide/encounter/index.html")
        self.assertIn("威嚇の姿勢ではない", html)
        self.assertNotIn("威嚇してくるのは", html)
        self.assertNotIn("機関の名前をつけて", html)

    def test_home_does_not_put_deaths_inside_the_emergency_shooting_figure(self):
        html = self.read("index.html")
        self.assertNotRegex(html, r"の緊急銃猟</span><b>[^<]*死亡")
        self.assertIn("の死亡事故</span>", html)

    def test_fatal_list_says_what_the_dates_mean(self):
        html = self.read("emergency/index.html")
        self.assertIn("被害者発見日", html)
        self.assertIn("2026年7月10日現在", html)
        self.assertIn("緊急銃猟(実施)", html)

    def test_deaths_list_counts_match_the_raw_ministry_lists(self):
        """/deaths/ merges the two fiscal years' lists: the rows, the month table and the prefecture table are recounted here from the raw data."""
        html = self.read("deaths/index.html")
        inc = [i for y in self.raw["fatal"].values() for i in y["incidents"]]
        self.assertGreater(len(inc), 5)
        body = html.split("<h2>死亡事故の一覧", 1)[1].split("<h2>何月に", 1)[0]
        self.assertEqual(len(re.findall(r"<tr><td>", body)), len(inc))
        self.assertIn(f"合わせて{len(inc)}件({sum(i['victims'] for i in inc)}人)", html)
        months = html.split("<h2>何月に起きたか", 1)[1].split("<h2>どの道府県", 1)[0]
        cells = [int(x) for x in re.findall(r"<td[^>]*>(\d+)</td>", months)]
        self.assertEqual(sum(cells), len(inc))
        prefs = html.split("<h2>どの道府県で起きたか", 1)[1].split("</table>", 1)[0]
        totals = [int(x) for x in re.findall(r"<td[^>]*>(\d+)</td></tr>", prefs)]
        self.assertEqual(sum(totals), len(inc))
        self.assertIn("被害者発見日", html)
        self.assertIn("/deaths/", self.read("emergency/index.html"))

    # ---- structure
    def test_pages(self):
        for rel in ("index.html", "trend/index.html", "emergency/index.html", "notify/index.html", "guide/index.html",
                    "about/index.html", "privacy/index.html", "contact/index.html", "404.html", "feed.xml", "sitemap.xml"):
            self.assertIn(rel, self.files)
        prefs = [f for f in self.files if re.fullmatch(r"[a-z]+/index\.html", f) and f.split("/")[0] in self.d["by_slug"]]
        self.assertEqual(len(prefs), 39)
        for g in content.GUIDES:
            self.assertIn(f"guide/{g['slug']}/index.html", self.files)

    def test_internal_links_resolve(self):
        known = set(self.files)
        for rel in self.files:
            if not rel.endswith("index.html"):
                continue
            for href in re.findall(r'href="(/[^"#?]*)', self.read(rel)):
                target = href.lstrip("/")
                ok = target == "" or target in known or (target.rstrip("/") + "/index.html") in known
                self.assertTrue(ok, f"{rel} links to {href}")

    def test_no_template_leftovers(self):
        for rel in self.files:
            if rel.endswith(".html"):
                html = self.read(rel)
                self.assertNotIn("{source}", html, rel)
                self.assertNotRegex(html, r"\{[a-z_]+\}", rel)
                self.assertNotIn("None", re.sub(r"<[^>]+>", " ", html), rel)

    def test_sitemap_matches_the_pages(self):
        locs = re.findall(r"<loc>([^<]+)</loc>", self.read("sitemap.xml"))
        noindex = [f for f in self.files if f.endswith("index.html") and 'content="noindex' in self.read(f)]       # a page that asks not to be indexed is left out of the sitemap
        self.assertEqual(len(locs), len([f for f in self.files if f.endswith("index.html")]) - len(noindex))
        self.assertIn("https://kuma-sokuho.com/akita/", locs)

    def test_feed_is_valid_and_dated_by_the_ministry(self):
        root = ET.fromstring(self.read("feed.xml"))
        ns = "{http://www.w3.org/2005/Atom}"
        entries = root.findall(f"{ns}entry")
        self.assertEqual(len(entries), 6)  # three data updates and the three newest ministry notices
        self.assertEqual(len({e.findtext(f"{ns}id") for e in entries}), 6)
        days = [e.findtext(f"{ns}updated")[:10] for e in entries]
        self.assertEqual(days, ["2026-10-02", "2026-10-01", "2026-09-09", "2026-08-28", "2026-08-05", "2026-07-03"])  # the ministry's dates, not the build date
        links = [e.find(f"{ns}link").get("href") for e in entries]
        self.assertEqual(len(set(links)), 6)  # the Bluesky poster tells entries apart by link
        self.assertTrue(all(link.startswith("https://kuma-sokuho.com/") and link.count("#") == 1 for link in links))

    def test_news_page_lists_the_ministry_notices_with_their_links(self):
        html = self.read("news/index.html")
        self.assertIn("クマ被害対策等関係情報のお知らせ(令和8年8月28日追加)", html)
        self.assertNotIn("https://www.env.go.jp/nature/choju/effort/effort12/kuma-oshirase-r080828.pdf", html)        # titles and dates only: no outbound link (owner 2026-11-15)
        self.assertEqual(html.count('rel="noopener" target="_blank">'), 0)
        self.assertIn("国の最近のお知らせ", self.read("index.html"))
        self.assertLess(html.index("2026年8月28日"), html.index("2026年7月3日"))  # newest first

    def test_release_is_indexable_and_preview_is_not(self):
        self.assertNotIn("noindex", self.read("index.html"))
        self.assertIn("Allow: /", self.read("robots.txt"))
        with tempfile.TemporaryDirectory() as tmp:
            build.render_site(self.raw, {**CFG, "operator_name": None}, Path(tmp) / "p")
            self.assertIn("noindex", (Path(tmp) / "p" / "index.html").read_text(encoding="utf-8"))
            self.assertIn("Disallow: /", (Path(tmp) / "p" / "robots.txt").read_text(encoding="utf-8"))

    def test_release_without_operator_info_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(BuildError):
            build.render_site(self.raw, {**CFG, "operator_name": None}, Path(tmp) / "x", release=True)

    def test_guides_have_sources_and_a_check_date(self):
        for g in content.GUIDES:
            self.assertTrue(g["sources"], g["slug"])
            self.assertTrue(all(u.startswith("https://") for _, u in g["sources"]))
        self.assertRegex(content.VERIFIED_AT, r"\d{4}-\d{2}-\d{2}")

    def test_guides_do_not_promise_effects(self):
        for g in content.GUIDES:
            self.assertNotRegex(g["body"], r"必ず(助か|守れ|撃退)|絶対に安全|100%")


class ChartTest(unittest.TestCase):
    def test_nice_max_and_gaps(self):
        self.assertEqual(charts.nice_max(216), 250)
        self.assertEqual(charts.nice_max(50801), 100000)
        svg = charts.lines([{"label": "a", "values": [1, None, 3], "cls": "c0"}], ["x", "y", "z"], title="t", desc="d")
        self.assertEqual(svg.count("<polyline"), 0)  # two isolated points: dots, no line
        self.assertEqual(svg.count("<circle"), 2)

    def test_axis_starts_at_zero_and_text_is_escaped(self):
        svg = charts.bars(["a<b"], [5], title="t&t", desc="d")
        self.assertIn("a&lt;b", svg)
        self.assertIn("t&amp;t", svg)
        self.assertIn(">0<", svg)


MIYAGI = {
    "source": "miyagi", "source_page": "https://www.pref.miyagi.jp/x.html", "as_of": "2026-10-05", "fy_current": "R08",
    "credit": "出典:宮城県「令和8年度クマ目撃等情報」を加工して作成", "update_note": "宮城県が更新します", "fetched_at": "2026-10-06T06:20:00+09:00",
    "dates_after_as_of": 1,
    "sightings": [
        {"observed_at": "2026-10-29T15:20:00+09:00", "city": "大衡村", "place": "駒場字上五仏", "count": 1, "kind": "目撃", "species": "クマ"},
        {"observed_at": "2026-10-05T07:40:00+09:00", "city": "大和町", "place": "松坂字銅山", "count": 1, "kind": "目撃", "species": "クマ"},
        {"observed_at": "2026-10-04T08:45:00+09:00", "city": "富谷市", "place": "石積字森", "count": 1, "kind": "痕跡", "species": "クマ"},
    ],
    "monthly": {"R08": {"9": 2, "10": 2}},
}
AKITA = {
    "source": "akita", "source_page": "https://ckan.pref.akita.lg.jp/dataset/x", "as_of": "2026-08-31", "fy_current": "R08",
    "credit": "出典:秋田県「クマダス」(秋田県オープンデータ、CC BY 4.0)を加工して作成", "update_note": "更新は月に1回ほどです",
    "fetched_at": "2026-10-06T06:20:00+09:00",
    "sightings": [
        {"observed_at": "2026-08-31T14:53:00+09:00", "city": "秋田市", "place": "秋田県秋田市寺内児桜２丁目１５", "count": 1, "kind": "痕跡(その他)", "species": "ツキノワグマ"},
        {"observed_at": "2026-08-31T13:30:00+09:00", "city": "鹿角市", "place": "秋田県鹿角市十和田大湯下川原", "count": 1, "kind": "目撃", "species": "ツキノワグマ"},
    ],
    "monthly": {"R08": {"7": 882, "8": 235}},
}


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class PrefLiveTest(unittest.TestCase):
    """Miyagi's and Akita's own published lists: credited, dated, and nothing after the prefecture's as-of date."""

    @classmethod
    def setUpClass(cls):
        cls.raw = raw_data()
        cls.raw["notices"] = []
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        build.render_site(cls.raw, CFG, cls.out, release=True, prefs={"miyagi": MIYAGI, "akita": AKITA}, today=date(2026, 10, 6))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_live_page_exists_without_otsu_and_lists_both_prefectures(self):
        html = self.read("live/index.html")
        self.assertIn("いまは、2か所(宮城県・秋田県)です", html)
        self.assertIn('href="/live/miyagi/"', html)
        self.assertIn('href="/live/akita/"', html)
        self.assertIn('href="/live/"', self.read("index.html"))

    def test_a_row_dated_after_the_as_of_date_is_not_listed_or_counted(self):
        for rel in ("live/index.html", "live/miyagi/index.html"):
            self.assertNotIn("駒場字上五仏", self.read(rel))
        html = self.read("live/miyagi/index.html")
        self.assertIn("日付が公表時点より後になっている記録が1件あります", html)
        self.assertIn("宮城県の令和8年度の目撃記録は、2件です", html)
        self.assertLess(html.index("松坂字銅山"), html.index("石積字森"))

    def test_credits_as_of_and_links(self):
        html = self.read("live/miyagi/index.html")
        self.assertIn("出典:宮城県「令和8年度クマ目撃等情報」を加工して作成。位置の座標は", html)
        self.assertIn("データは2026年10月5日時点です", html)
        self.assertNotIn("https://www.pref.miyagi.jp/x.html", html)
        akita = self.read("live/akita/index.html")
        self.assertIn("CC BY 4.0", akita)
        self.assertIn("最新の記録は2026年8月31日の分までです", akita)

    def test_akita_address_is_not_doubled_and_no_coordinates_are_printed(self):
        html = self.read("live/akita/index.html")
        self.assertIn("秋田県の令和8年度の目撃記録は、2件です", html)
        self.assertNotIn("秋田市秋田県秋田市", html)
        self.assertNotIn("lat", re.sub(r'<style>.rk-ad.*?</style>|<aside class="rk-ad".*?</aside>', '', html, flags=re.S).lower().split("<main")[1].split("</main>")[0])      # without the ad boxes

    def test_home_alert_uses_the_latest_sighting_not_a_trace(self):
        home = self.read("index.html")
        self.assertIn("<li>10月5日 宮城県大和町松坂字銅山<b>目撃</b></li>", home)
        self.assertNotIn("石積字森", home)  # a trace is not a sighting
        self.assertNotIn("寺内児桜", home)  # Akita's newest row is a trace

    def test_prefecture_pages_carry_their_block(self):
        self.assertIn("宮城県の最新の目撃情報", self.read("miyagi/index.html"))
        self.assertIn('href="/live/akita/"', self.read("akita/index.html"))
        self.assertNotIn("の最新の目撃情報</h2>", self.read("iwate/index.html"))


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class DateOnlyTest(unittest.TestCase):
    """Okayama publishes dates without a time of day: the list must show the date alone."""

    def test_day_text_without_a_time(self):
        self.assertEqual(build.day_text("2026-09-06"), "9月6日")
        self.assertEqual(build.day_text("2026-09-06", year=True), "2026年9月6日")
        self.assertEqual(build.day_text("2026-09-06T07:05:00+09:00"), "9月6日 7時05分ごろ")

    def test_okayama_section_renders(self):
        okayama = {"source": "okayama", "source_page": "https://www.pref.okayama.jp/page/1006862.html", "as_of": "2026-09-06",
                   "fy_current": "R08", "credit": "出典:岡山県「岡山県ツキノワグマ出没情報」を加工して作成", "update_note": "岡山県が適宜更新します",
                   "fetched_at": "2026-10-06T06:20:00+09:00",
                   "sightings": [{"observed_at": "2026-09-06", "city": "新見市", "place": "哲西町大野部", "count": None, "kind": "目撃", "species": "ツキノワグマ"}],
                   "monthly": {"R08": {"9": 3}}}
        raw = raw_data()
        raw["notices"] = []
        with tempfile.TemporaryDirectory() as tmp:
            build.render_site(raw, CFG, Path(tmp) / "s", release=True, prefs={"okayama": okayama}, today=date(2026, 10, 6))
            html = (Path(tmp) / "s" / "live" / "okayama" / "index.html").read_text(encoding="utf-8")
            self.assertIn("<td>2026年9月6日</td><td>新見市哲西町大野部</td><td>目撃</td>", html)
            self.assertIn("岡山県の令和8年度の目撃記録は、1件です", html)
            home = (Path(tmp) / "s" / "index.html").read_text(encoding="utf-8")
            self.assertIn("<li>9月6日 岡山県新見市哲西町大野部<b>目撃</b></li>", home)


def _yamaguchi():
    """Rows with coordinates in three municipalities (a county prefix on one), one of them with fewer than MIN_CITY_ROWS rows."""
    def row(day, city, place, kind="目撃", lat=34.2, lon=131.6):
        return {"observed_at": day, "city": city, "place": place, "count": 1, "kind": kind, "species": "クマ", "lat": lat, "lon": lon}
    rows = [
        row("2026-10-06T09:30:00+09:00", "萩市", "大井 門前橋", lat=34.4, lon=131.4),
        row("2026-10-03T06:15:00+09:00", "岩国市", "美川町根笠", lat=34.2, lon=132.0),
        row("2026-09-30T09:07:00+09:00", "岩国市", "錦町広瀬", "痕跡", lat=34.3, lon=132.0),
        row("2026-09-20T17:40:00+09:00", "岩国市", "柱野", lat=34.1, lon=132.2),
        row("2026-09-15T18:00:00+09:00", "阿武郡阿武町", "大字奈古"),
        row("2026-06-01T08:00:00+09:00", "岩国市", "日付が古い(90日より前)"),
        row("2026-02-01T08:00:00+09:00", "岩国市", "前の年度の1月(別の年度)"),
    ]
    return {"source": "yamaguchi", "source_page": "https://yamaguchi-opendata.jp/x", "as_of": "2026-10-06", "fy_current": "R08",
            "credit": "出典:山口県警察のオープンデータ(CC BY)を加工して作成", "update_note": "県警が更新します",
            "fetched_at": "2026-10-07T06:20:00+09:00", "sightings": rows, "monthly": {"R08": {"6": 1, "9": 3, "10": 2}}}


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class LiveSectionTest(unittest.TestCase):
    """Prefecture and municipality pages, the feed and the map, built from one record list."""

    @classmethod
    def setUpClass(cls):
        cls.raw = raw_data()
        cls.raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        cls.keep = mock.patch.object(indexing, "_KEEP", {"cities": []})        # the real keep list names this real city: start from none kept
        cls.keep.start()
        cls.keep_rows = mock.patch.object(indexing, "KEEP_BY_RECORDS", live_mod.MIN_CITY_ROWS)       # every municipality with 3 records has a page here (the keep rule itself: tests/test_kuma_retired_and_keep.py)
        cls.keep_rows.start()
        cls.files = build.render_site(cls.raw, CFG, cls.out, release=True, prefs={"yamaguchi": _yamaguchi()}, today=date(2026, 10, 7))
        cls.iwakuni = f"live/yamaguchi/{live_mod.city_slug('yamaguchi', '岩国市')}/index.html"

    @classmethod
    def tearDownClass(cls):
        cls.keep_rows.stop()
        cls.keep.stop()
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_sitemap_lastmod_follows_the_data_of_each_page_and_newer_municipal_sightings_are_not_hidden_behind_the_ministrys_date(self):
        """Once the ministry's date was every page's lastmod, so newer municipal sightings left the pages days old (weekly review 2026-10-12); now each page
        carries its own data date (see tests/test_kuma_lastmod.py)."""
        with tempfile.TemporaryDirectory() as tmp:
            build.render_site(self.raw, CFG, Path(tmp) / "s", release=True, prefs={"yamaguchi": _yamaguchi()}, today=date(2026, 10, 7))
            sm = (Path(tmp) / "s" / "sitemap.xml").read_text(encoding="utf-8")
        got = dict(re.findall(r"<loc>https://kuma-sokuho.com([^<]*)</loc><lastmod>([^<]+)</lastmod>", sm))
        self.assertEqual(got["/live/yamaguchi/"], "2026-10-06")                       # the newest Yamaguchi row of the fixture
        self.assertEqual(got["/"], max(got["/live/yamaguchi/"], got["/season/"], got["/ranking/injuries/"]))
        self.assertGreater(got["/live/yamaguchi/"], got["/season/"])                  # newer than the ministry's sightings date

    def test_city_slug_is_stable_ascii_and_never_collides_within_a_prefecture(self):
        self.assertEqual(live_mod.city_slug("yamaguchi", "岩国市"), live_mod.city_slug("yamaguchi", "岩国市"))
        self.assertRegex(live_mod.city_slug("yamaguchi", "岩国市"), r"^m-[0-9a-f]{6}$")
        self.assertNotEqual(live_mod.city_slug("yamaguchi", "岩国市"), live_mod.city_slug("yamaguchi", "萩市"))
        self.assertNotEqual(live_mod.city_slug("yamaguchi", "岩国市"), live_mod.city_slug("okayama", "岩国市"))
        self.assertEqual(live_mod.city_slug("yamaguchi", "岩国市"), "m-" + __import__("hashlib").sha1("yamaguchi/岩国市".encode()).hexdigest()[:6])  # fixed: URLs must not change

    def test_only_cities_with_enough_rows_get_a_page_and_the_county_prefix_is_dropped(self):
        self.assertIn(self.iwakuni, self.files)
        self.assertNotIn(f"live/yamaguchi/{live_mod.city_slug('yamaguchi', '萩市')}/index.html", self.files)  # 1 row
        self.assertEqual(live_mod.norm_city("阿武郡阿武町"), "阿武町")
        pref = self.read("live/yamaguchi/index.html")
        self.assertIn("<td>阿武町</td>", pref)
        self.assertNotIn("阿武郡阿武町</td>", pref)
        self.assertNotIn(f'href="{live_mod.city_url("yamaguchi", "萩市")}"', pref)
        self.assertIn(f'href="{live_mod.city_url("yamaguchi", "岩国市")}"', pref)

    def test_city_page_counts_only_this_fiscal_year_and_lists_newest_first(self):
        html = self.read(self.iwakuni)
        self.assertIn("令和8年度の記録は4件で", html)  # the January row of the previous fiscal year is not counted
        self.assertNotIn("前の年度の1月", html)
        self.assertLess(html.index("美川町根笠"), html.index("錦町広瀬"))
        self.assertLess(html.index("錦町広瀬"), html.index("柱野"))
        self.assertIn("<h1>岩国市の熊(クマ)出没・目撃情報(山口県・令和8年度)</h1>", html)
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        self.assertRegex(title, r"^岩国市の熊\(クマ\)出没・目撃情報【最新\d+月\d+日】山口県・令和8年度・4件")      # the searcher's word 熊, and the newest record's own date

    def test_city_page_has_a_trend_section_counted_from_its_own_records(self):
        text = re.sub(r"<[^>]+>", " ", self.read(self.iwakuni))
        self.assertIn("岩国市の傾向(令和8年度)", text)
        for part in ("直近30日は", "その前の30日(", "種別の内訳は、", "記録のあった日は", "記録を載せている"):
            self.assertIn(part, text)

    def test_the_home_page_links_the_municipalities_with_the_most_records_in_the_last_30_days(self):
        home = self.read("index.html")
        self.assertIn("直近30日で記録が多い市町村", home)
        section = home[home.index("直近30日で記録が多い市町村"):]
        section = section[:section.index("</ul>")]
        links = re.findall(r'<a href="(/live/[^"]+/)">[^<]+</a><b>直近30日 (\d+)件</b>', section)
        self.assertTrue(links)
        for href, k in links:
            self.assertIn(href.strip("/") + "/index.html", self.files)       # every link goes to a page that exists
            self.assertGreaterEqual(int(k), 1)
        counts = [int(k) for _, k in links]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertIn("そのまま比べられません", home[home.index("直近30日で記録が多い市町村"):])

    def test_the_maps_parameter_urls_are_kept_out_of_crawling_and_linked_with_nofollow(self):
        self.assertIn("Allow: /\nDisallow: /map/?\n", self.read("robots.txt"))
        for m in re.finditer(r'<a href="(/map/\?[^"]*)"([^>]*)>', self.read(self.iwakuni) + self.read("live/yamaguchi/index.html")):
            self.assertIn('rel="nofollow"', m.group(2), m.group(1))

    def test_pages_state_what_the_numbers_are_not(self):
        html = self.read(self.iwakuni)
        self.assertIn("そのまま比べられません", html)
        self.assertIn("出典:山口県警察のオープンデータ(CC BY)を加工して作成", html)

    def test_feed_has_one_entry_per_row_newest_first_with_stable_ids(self):
        feed = ET.fromstring(self.read("live/feed.xml"))
        ns = {"a": "http://www.w3.org/2005/Atom"}
        entries = feed.findall("a:entry", ns)
        self.assertEqual(len(entries), 6)  # this fiscal year only
        self.assertIn("萩市大井 門前橋", entries[0].find("a:title", ns).text)
        ids = [e.find("a:id", ns).text for e in entries]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(feed.find("a:updated", ns).text, "2026-10-06T00:00:00+09:00")  # the newest record, so a rebuild does not re-announce

    def test_map_points_are_the_last_90_days_with_coordinates_and_prefectures_are_named(self):
        data = json.loads(self.read("map/points.json"))
        self.assertEqual(data["prefs"], {"yamaguchi": "山口県"})
        days = [p[2] for p in data["points"]]
        self.assertEqual(days, sorted(days, reverse=True))
        self.assertNotIn("2026-06-01", days)  # older than 90 days from the fetch date
        self.assertEqual(len(data["points"]), 5)
        lat, lon = data["points"][0][:2]
        self.assertEqual((lat, lon), (34.4, 131.4))
        self.assertIn("/assets/map.js", self.read("map/index.html"))

    def test_the_csv_holds_the_licensed_rows_with_their_terms_and_the_data_page_describes_it(self):
        raw = self.read("data/kuma-sightings.csv")
        self.assertTrue(raw.startswith(chr(0xFEFF) + "取得元,ライセンス・利用条件,都道府県,市町村,場所,日時,種別,頭数,緯度,経度"))
        rows = list(csv.reader(io.StringIO(raw.lstrip(chr(0xFEFF)))))
        self.assertEqual(len(rows), 1 + 6)  # the six rows of this fiscal year; the previous January is not in it
        self.assertEqual(rows[1][:7], ["山口県", "CC BY", "山口県", "萩市", "大井 門前橋", "2026-10-06T09:30:00+09:00", "目撃"])
        self.assertIn("阿武町", {r[3] for r in rows[1:]})  # the county prefix is dropped
        page = self.read("data/index.html")
        self.assertIn("6件", page)
        self.assertIn(">CSVをダウンロード(6件)<", page)
        self.assertIn('href="/data/kuma-sightings.csv"', page)
        ld = next(x for x in (json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)) if x["@type"] == "Dataset")   # beside the breadcrumb data
        self.assertEqual(ld["@type"], "Dataset")
        self.assertEqual(ld["distribution"][0]["contentUrl"], "https://kuma-sokuho.com/data/kuma-sightings.csv")
        self.assertGreaterEqual(len(ld["description"]), 50)  # Dataset Search wants a description of at least 50 characters
        self.assertRegex(ld["dateModified"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertTrue(ld["creator"]["name"] and ld["keywords"])
        self.assertIn('href="/map/"', self.read("index.html"))  # the map is in the main navigation

    def test_a_source_without_stated_terms_is_not_offered_for_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(live_mod.LIVE_SOURCES, {"fukushima": COUNTS_META}):
                files = build.render_site(self.raw, CFG, Path(tmp) / "o", release=True, prefs={"fukushima": _counts_raw()}, today=date(2026, 10, 5))
            self.assertNotIn("data/index.html", files)
            self.assertNotIn("data/kuma-sightings.csv", files)
        self.assertEqual(live_mod.LIVE_SOURCES["yamaguchi"]["license"], "CC BY")

    def test_the_built_site_passes_the_site_checker(self):
        self.assertEqual(sitecheck.check_dir(self.out, CFG["site_url"]), [])


class LiveHelpersTest(unittest.TestCase):
    def test_fiscal_year_boundaries(self):
        self.assertEqual(live_mod.fy_of("2026-04-01"), "R08")
        self.assertEqual(live_mod.fy_of("2026-03-31T23:00:00+09:00"), "R07")
        self.assertEqual(live_mod.fy_of("2027-01-15"), "R08")

    def test_county_prefix_is_dropped_only_for_towns_and_villages(self):
        self.assertEqual(live_mod.norm_city("上北郡七戸町"), "七戸町")
        self.assertEqual(live_mod.norm_city("郡山市"), "郡山市")
        self.assertEqual(live_mod.norm_city("仙台市青葉区"), "仙台市青葉区")
        self.assertEqual(live_mod.norm_city("北秋田市"), "北秋田市")


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class GoodsTest(unittest.TestCase):
    """Affiliate goods page: PR-labelled, sponsored links, the disclosure sentences, absent without IDs."""

    @classmethod
    def setUpClass(cls):
        cls.raw = raw_data()
        cls.raw["notices"] = []
        cls.tmp = tempfile.TemporaryDirectory()
        cfg = {**CFG, "rakuten_affiliate_id": "aaaa1111.bbbb2222.cccc3333.dddd4444",
               "amazon_tracking_id": "amazonmacs-22"}
        cls.out = Path(cls.tmp.name) / "site"
        build.render_site(cls.raw, cfg, cls.out, release=True)
        cls.cfg = cfg

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_links_carry_the_ids_and_are_marked_sponsored(self):
        html = self.read("goods/index.html")
        self.assertEqual(rakutenlinks.problems(html), [])          # every Rakuten link is a code the affiliate screen issued, character for character
        for g in build.GOODS:
            self.assertIn(rakutenlinks.search_anchor(g["query"]), html)
        self.assertIn("https://www.amazon.co.jp/s?k=%E3%82%AF%E3%83%9E%E9%88%B4&amp;tag=amazonmacs-22", html)
        self.assertEqual(html.count('target="_blank" rel="nofollow sponsored noopener">'), 8)  # the Amazon links (the ones the site puts together)
        self.assertEqual(html.count("の検索結果</a>"), 8)
        self.assertEqual(html.count("Amazonで探す"), 8)

    def test_the_a8_outdoor_programmes_are_linked_with_a_reason_before_each_link(self):
        """2026-11-22: WAQ・hinata・安心米・ゼビオ・アルペン (media 005). PR and a reason sentence right before the ad; the ad is the obtained code (2026-12-01); on /goods/ and /guide/prepare/."""
        guide = next(x for x in __import__("sites.kuma.content", fromlist=["x"]).GUIDES if x["slug"] == "prepare")
        pages = {"goods": self.read("goods/index.html"), "prepare": build.guide_page(guide, self.cfg, False)}
        self.assertEqual(len(build.A8_OUTDOOR), 5)
        for name, html in pages.items():
            for a in build.A8_OUTDOOR:
                self.assertEqual(html.count(a["code"]), 1, (name, a["program"]))
                self.assertIn(f'<span class="a8-note">{a["why"]}</span><br><span class="pr-note">PR</span>{a["code"]}', html, (name, a["program"]))
            self.assertEqual(adcodes.problems(html), [], name)
            self.assertEqual(re.findall(r">(https?://[^<]+)</a>", html), [], name)
        code = build.A8_OUTDOOR[0]["code"]
        self.assertTrue(adcodes.problems(pages["goods"].replace(code, code.replace('rel="nofollow"', 'rel="nofollow sponsored" target="_blank"'))))   # negative

    def test_the_approved_a8_programmes_are_linked_on_the_goods_page_and_the_prepare_guide(self):
        """2026-11-13: あかまる防災 and スツーレ (media 005) - the obtained code as it is, with PR; a forgotten or changed code fails."""
        guide = next(x for x in __import__("sites.kuma.content", fromlist=["x"]).GUIDES if x["slug"] == "prepare")
        pages = {"goods": self.read("goods/index.html"), "prepare": build.guide_page(guide, self.cfg, False)}
        for name, html in pages.items():
            for a in build.A8_BOUSAI:
                self.assertEqual(html.count(f'<span class="pr-note">PR</span>{a["code"]}'), 1, (name, a["program"]))
        self.assertEqual({a["program"] for a in build.A8_BOUSAI}, {"あかまる防災", "スツーレ"})
        self.assertIn("A8.net", json.loads(Path("sites/kuma/config.json").read_text(encoding="utf-8"))["privacy_affiliate_note_html"])
        code = build.A8_BOUSAI[0]["code"]
        self.assertTrue(adcodes.problems(code.replace("44点", "45点")))       # negative: changed words are found
        self.assertEqual(adcodes.problems(code), [])

    def test_disclosures(self):
        self.assertIn("Amazonのアソシエイトとして、クマ出没速報は適格販売により収入を得ています。", self.read("goods/index.html"))
        self.assertIn("Amazonのアソシエイトとして、クマ出没速報は適格販売により収入を得ています。", self.read("privacy/index.html"))
        self.assertIn("効果も保証しません", self.read("goods/index.html"))

    def test_nav_has_the_goods_link_and_a_site_without_ids_has_no_goods_page(self):
        self.assertIn('href="/goods/"', self.read("index.html"))
        with tempfile.TemporaryDirectory() as tmp:
            files = build.render_site(self.raw, CFG, Path(tmp) / "n", release=True)
            self.assertNotIn("goods/index.html", files)
            self.assertNotIn("Amazonのアソシエイト", (Path(tmp) / "n" / "privacy" / "index.html").read_text(encoding="utf-8"))


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class SourceKeyIsNotThePrefectureTest(unittest.TestCase):
    """A source named after its region (the Sorachi bureau) shows up under its prefecture (Hokkaido) everywhere."""

    @classmethod
    def setUpClass(cls):
        from sokuhou.sources import sorachi_kuma
        cls.tmp = tempfile.TemporaryDirectory()
        raw = raw_data()
        raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        sorachi = sorachi_kuma.parse_page((FIX / "sorachi_kuma.html").read_bytes())
        cls.out = Path(cls.tmp.name) / "site"
        cls.files = build.render_site(raw, CFG, cls.out, release=True, prefs={"sorachi": sorachi}, today=date(2026, 10, 7))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_pages_are_under_the_prefecture_slug(self):
        self.assertIn("live/hokkaido/index.html", self.files)
        self.assertNotIn("live/sorachi/index.html", self.files)
        self.assertIn("live/hokkaido/feed.xml", self.files)

    def test_the_prefecture_page_of_the_ministry_links_to_it(self):
        html = self.read("hokkaido/index.html")
        self.assertIn('href="/live/hokkaido/"', html)
        self.assertIn("北海道空知総合振興局の最新の目撃情報", html)

    def test_the_municipality_pages_exist_and_the_site_checker_passes(self):
        self.assertIn(f"live/hokkaido/{live_mod.city_slug('hokkaido', '砂川市')}/index.html", self.files)
        self.assertEqual(sitecheck.check_dir(self.out, CFG["site_url"]), [])
        self.assertIn("空知総合振興局", self.read("live/hokkaido/index.html"))
        self.assertIn("<h1>北海道(空知管内の24市町のみ)の熊(クマ)出没・目撃情報", self.read("live/hokkaido/index.html"))  # the page does not claim to cover all of Hokkaido


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class CapturesPagesTest(unittest.TestCase):
    """The ministry's permitted-captures table: a ranking page, a block on each prefecture page, the feed, and nothing when there is no data."""

    @classmethod
    def setUpClass(cls):
        from sokuhou.sources import env_capture_kuma
        cls.tmp = tempfile.TemporaryDirectory()
        cls.raw = raw_data()
        cls.raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        cls.caps = env_capture_kuma.parse_captures((FIX / "env_kuma_capture.pdf").read_bytes())
        cls.caps["source_page"] = "https://www.env.go.jp/nature/choju/effort/effort12/effort12.html"
        cls.out = Path(cls.tmp.name) / "site"
        cls.files = build.render_site(cls.raw, CFG, cls.out, release=True, captures=cls.caps)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_ranking_page_numbers_and_year_names(self):
        html = self.read("ranking/captures/index.html")
        self.assertIn("令和7年度の全国のクマ類の許可捕獲数は14,741頭で、秋田県が2,691頭で最も多く", html)
        self.assertRegex(html, "令和8年度は、令和8年7月末までの速報値で全国[0-9,]+頭、秋田県は[0-9,]+頭です。")  # the lead answers for this year too
        self.assertIn("<tr><td>平成20年度</td><td>1,492</td>", html)  # a Heisei year is not called Reiwa 20
        self.assertNotIn("令和20年度", html)
        self.assertIn("令和8年度(暫定)", html)
        self.assertIn("令和8年7月末まで", html)
        first = html.split("道府県別(令和7年度の多い順)")[1].split("</tr>")[1]
        self.assertIn("秋田県", first)

    def test_ranking_page_has_the_next_action_box(self):
        pages = {"ranking/captures/index.html": "<main></main>"}
        build.add_next_action(pages, {**CFG, "rakuten_affiliate_id": "aaaa1111.bbbb2222.cccc3333.dddd4444", "amazon_tracking_id": "amazonmacs-22"})
        self.assertIn('class="pr-guide-box next-action"', pages["ranking/captures/index.html"])

    def test_ties_share_a_rank(self):
        html = self.read("ranking/captures/index.html")
        self.assertEqual(html.count("<tr><td>28</td>"), 3)  # Nara, Okayama and Shiga all have 2

    def test_tab_and_home_link_exist_only_with_data(self):
        self.assertIn('href="/ranking/captures/"', self.read("ranking/sightings/index.html"))
        self.assertIn('href="/ranking/captures/"', self.read("index.html"))
        with tempfile.TemporaryDirectory() as tmp:
            files = build.render_site(self.raw, CFG, Path(tmp) / "n", release=True)
            self.assertNotIn("ranking/captures/index.html", files)
            self.assertNotIn("ranking/captures", (Path(tmp) / "n" / "ranking" / "sightings" / "index.html").read_text(encoding="utf-8"))
            self.assertNotIn("許可捕獲数", (Path(tmp) / "n" / "akita" / "index.html").read_text(encoding="utf-8"))

    def test_prefecture_block_with_its_rank_and_an_unlisted_prefecture(self):
        akita = self.read("akita/index.html")
        self.assertIn("令和7年度の許可捕獲数は、2,691頭(捕殺2,691頭・非捕殺0頭)で、36道府県中1位でした", akita)
        self.assertIn("令和8年度は、令和8年7月末までで252頭です", akita)
        kochi = self.read("kochi/index.html")
        self.assertIn("公的な許可捕獲数の表には、高知県は載っていません", kochi)
        self.assertIn("公的な許可捕獲数の表には、愛媛県は載っていません", self.read("ehime/index.html"))

    def test_feed_announces_the_update_by_the_ministrys_date(self):
        feed = self.read("feed.xml")
        self.assertIn("クマの許可捕獲数を、令和8年7月末まで更新しました", feed)
        self.assertIn("<updated>2026-09-09T00:00:00+09:00</updated>", feed)

    def test_the_site_checker_passes(self):
        self.assertEqual(sitecheck.check_dir(self.out, CFG["site_url"]), [])


COUNTS_META = {"pref": "福島", "name": "福島県", "label": "福島県の公開ページ(件数のみ)", "monthly_label": "", "as_of_text": "データは{d}時点です"}


def _counts_raw():
    from sokuhou.sources import kumalib
    rows = [{"observed_at": "2026-10-03T08:00:00+09:00", "city": "福島市", "place": "ひみつの場所1丁目", "lat": 37.7, "lon": 140.4},
            {"observed_at": "2026-09-20", "city": "福島市", "place": "ひみつの場所2丁目"},
            {"observed_at": "2026-09-02", "city": "会津若松市", "place": "ひみつの場所3丁目"},
            {"observed_at": "2026-08-15", "city": "福島市", "place": "ひみつの場所4丁目"}]
    return kumalib.package_counts(source="fukushima", credit="出典:福島県の公開ページ", update_note="県が更新します", as_of=date(2026, 10, 5), rows=rows,
                                  page="https://www.pref.fukushima.lg.jp/x.html", files=["https://www.pref.fukushima.lg.jp/x.html"])


@unittest.skipUnless(HAVE_PYPDF, "pypdf is not installed")
class CountsOnlyTest(unittest.TestCase):
    """A source without an explicit licence shows counts and the latest date only, and appears nowhere else (not in the list, map, feed or CSV)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = raw_data()
        raw["notices"] = env_kuma.parse_notices((FIX / "env_kuma_effort12.html").read_text(encoding="utf-8"))
        cls.raw = raw
        cls.counts = _counts_raw()
        with mock.patch.dict(live_mod.LIVE_SOURCES, {"fukushima": COUNTS_META}):
            cls.out = Path(cls.tmp.name) / "site"
            cls.files = build.render_site(raw, CFG, cls.out, release=True, prefs={"fukushima": cls.counts, "yamaguchi": _yamaguchi()}, today=date(2026, 10, 7))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_the_stored_data_holds_counts_and_dates_and_nothing_else(self):
        text = json.dumps(self.counts, ensure_ascii=False)
        for secret in ("ひみつの場所", "37.7", "140.4"):
            self.assertNotIn(secret, text)
        keys = set()

        def walk(x):
            if isinstance(x, dict):
                keys.update(x)
                for v in x.values():
                    walk(v)
        walk(self.counts)
        self.assertEqual(keys & {"lat", "lon", "place", "sightings", "address"}, set())
        self.assertEqual(self.counts["total_fy"], 4)
        self.assertEqual(self.counts["municipalities"]["福島市"], {"monthly": {"R08": {"10": 1, "9": 1, "8": 1}}, "latest": "2026-10-03"})
        from sokuhou import run
        run.check_counts_bear(None, self.counts)
        for bad in ({**self.counts, "sightings": []}, {**self.counts, "mode": "rows"}):
            with self.assertRaises(run.SanityError):
                run.check_counts_bear(None, bad)
        with self.assertRaises(run.SanityError):
            run.check_counts_bear(self.counts, {**self.counts, "total_fy": 2})  # 4 -> 2 is a drop of more than 30 %

    def test_the_page_shows_counts_latest_date_and_the_link_but_no_place(self):
        html = self.read("live/fukushima/index.html")
        self.assertIn("福島県の令和8年度の記録は4件で、最新は", html)
        self.assertIn("最新は10月3日(4日前)の分です", html)
        self.assertIn("<tr><td>福島市</td><td>3</td><td>10月3日</td></tr>", html)
        self.assertNotIn("https://www.pref.fukushima.lg.jp/x.html", html)
        self.assertIn("福島県が作成・保証したものではありません", html)
        self.assertIn('href="/contact/"', html)
        self.assertNotIn("ひみつの場所", html)
        self.assertNotIn('href="/live/fukushima/m-', html)  # no municipality pages (those would list rows)

    def test_it_is_not_in_the_list_the_map_the_feed_the_csv_or_the_digest(self):
        self.assertNotIn("福島", self.read("live/feed.xml"))
        self.assertNotIn("fukushima", self.read("map/points.json"))
        self.assertNotIn("福島", self.read("data/kuma-sightings.csv"))
        self.assertNotIn("福島県", self.read("live/index.html").split("新しい順の記録(全国)")[1].split("</table>")[0])
        self.assertNotIn("live/fukushima/feed.xml", self.files)
        self.assertNotIn("福島", self.read("index.html").split("最新の目撃情報(自治体の公式)")[1].split("お住まいの地域")[0])

    def test_the_hub_and_the_prefecture_page_mention_it(self):
        self.assertIn("件数だけを載せている取得元", self.read("live/index.html"))
        self.assertIn('<a href="/live/fukushima/">福島県</a>', self.read("live/index.html"))
        self.assertIn("福島県の目撃件数", self.read("fukushima/index.html"))

    def test_a_stopped_source_is_neither_collected_nor_shown(self):
        from sokuhou.sources import kumalib
        with mock.patch.dict(live_mod.LIVE_SOURCES, {"fukushima": COUNTS_META}), mock.patch.object(kumalib, "STOPPED", {"fukushima"}):
            with tempfile.TemporaryDirectory() as tmp:
                files = build.render_site(self.raw, CFG, Path(tmp) / "s", release=True, prefs={"fukushima": self.counts, "yamaguchi": _yamaguchi()}, today=date(2026, 10, 7))
            self.assertNotIn("live/fukushima/index.html", files)
            from sokuhou import run
            seen = []
            src = run.Source("fukushima", lambda: seen.append(1) or self.counts)
            with tempfile.TemporaryDirectory() as tmp:
                changed, errors = run.run_group([src], Path(tmp))
            self.assertEqual((seen, changed, errors), ([], [], {}))

    def test_about_and_contact_name_the_counts_only_sources_and_offer_a_way_to_ask_for_removal(self):
        about = self.read("about/index.html")
        self.assertIn("福島県は、再利用の許可が明示されていないため、公開されている情報から件数と最新の日付だけを集計して載せています", about)
        self.assertIn("山口県", about)  # the sources with details are named too
        self.assertIn("掲載の中止のご依頼", about)
        self.assertIn('href="/contact/"', about)
        real = json.loads((Path(build.__file__).parent / "config.json").read_text(encoding="utf-8"))   # the site's own contact form, as configured
        self.assertIn("掲載内容に関するご連絡(掲載の中止のご依頼など)", real["contact_kinds"])
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(live_mod.LIVE_SOURCES, {"fukushima": COUNTS_META}):
            build.render_site(self.raw, {**CFG, "contact_own": True, "contact_kinds": real["contact_kinds"]}, Path(tmp) / "c", release=True,
                              prefs={"fukushima": self.counts, "yamaguchi": _yamaguchi()}, today=date(2026, 10, 7))
            self.assertIn("掲載内容に関するご連絡(掲載の中止のご依頼など)", (Path(tmp) / "c" / "contact" / "index.html").read_text(encoding="utf-8"))
            self.assertIn("掲載内容に関するご連絡(掲載の中止のご依頼など)", (Path(tmp) / "c" / "contact" / "send.php").read_text(encoding="utf-8"))  # the receiver accepts that kind

    def test_the_site_checker_passes(self):
        self.assertEqual(sitecheck.check_dir(self.out, CFG["site_url"]), [])


if __name__ == "__main__":
    unittest.main()
