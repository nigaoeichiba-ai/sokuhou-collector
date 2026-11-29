"""Weekly digest of municipal sightings: counts come from the lists, truncated lists are left out, nothing after as-of."""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from sites.kuma import build, digest


def row(day, kind="目撃"):
    return {"observed_at": f"{day}T08:00:00+09:00", "city": "A市", "place": "x", "count": 1, "kind": kind, "species": "クマ"}


def pref(rows, monthly, as_of, **kw):
    return {"as_of": as_of, "fy_current": "R08", "fetched_at": "2026-10-06T06:00:00+09:00", "monthly": {"R08": monthly},
            "sightings": rows, **kw}


# 2026-09-21 (Mon) .. 09-27 (Sun) = W39; 09-28 .. 10-04 = W40
GOOD = pref([row("2026-09-14"), row("2026-09-22"), row("2026-09-22"), row("2026-09-27", "痕跡"), row("2026-09-30")],
            {"9": 5, "10": 0}, "2026-10-04")
TRUNC = pref([row("2026-09-22")], {"9": 400}, "2026-10-04")  # the list is far shorter than the prefecture's own month


class DigestTest(unittest.TestCase):
    def test_week_keys_are_monday_to_sunday(self):
        self.assertEqual(digest.week_key(date(2026, 9, 27)), "2026-W39")
        self.assertEqual(digest.week_key(date(2026, 9, 28)), "2026-W40")
        self.assertEqual(digest.week_start("2026-W40"), date(2026, 9, 28))
        self.assertEqual(digest.prev_key("2026-W01"), "2025-W52")

    def test_fiscal_year_label(self):
        self.assertEqual(digest.fy_key(date(2026, 3, 31)), "R07")
        self.assertEqual(digest.fy_key(date(2026, 4, 1)), "R08")

    def test_counts_per_week_all_kinds_and_only_when_month_adds_up(self):
        src = digest.pref_source("miyagi", "宮城県", GOOD)
        dig = digest.build([src], first_day=date(2026, 9, 7))
        self.assertEqual(dig["by_week"]["2026-W39"], {"miyagi": 3})
        self.assertEqual(dig["by_week"]["2026-W38"], {"miyagi": 1})
        self.assertEqual(dig["by_week"]["2026-W37"], {"miyagi": 0})

    def test_the_week_includes_a_month_without_a_monthly_figure_only_if_it_matches(self):
        # October has no row and monthly 0 -> counts as consistent; a week touching a month that disagrees is dropped.
        bad = pref(GOOD["sightings"], {"9": 6, "10": 0}, "2026-10-04")
        dig = digest.build([digest.pref_source("miyagi", "宮城県", bad)], first_day=date(2026, 9, 7))
        self.assertEqual(dig["weeks"], [])

    def test_truncated_list_is_excluded_not_miscounted(self):
        dig = digest.build([digest.pref_source("akita", "秋田県", TRUNC), digest.pref_source("miyagi", "宮城県", GOOD)],
                           first_day=date(2026, 9, 7))
        for k in dig["weeks"]:
            self.assertNotIn("akita", dig["by_week"][k])

    def test_nothing_after_the_as_of_date_and_only_complete_weeks(self):
        late = pref(GOOD["sightings"] + [row("2026-10-06")], {"9": 5, "10": 1}, "2026-10-04")
        dig = digest.build([digest.pref_source("miyagi", "宮城県", late)], first_day=date(2026, 9, 7))
        self.assertNotIn("2026-W41", dig["weeks"])
        self.assertEqual(dig["by_week"]["2026-W40"], {"miyagi": 1})

    def test_common_total_uses_only_sources_in_both_weeks(self):
        a = digest.pref_source("miyagi", "宮城県", GOOD)
        dig = {"by_week": {"2026-W39": {"miyagi": 3}, "2026-W40": {"miyagi": 1, "yamaguchi": 9}}, "weeks": [], "sources": {"miyagi": a}}
        self.assertEqual(digest.common_total(dig, "2026-W40"), (1, 3, ["miyagi"]))


class DigestPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_kuma_build import CFG, HAVE_PYPDF, raw_data
        if not HAVE_PYPDF:
            raise unittest.SkipTest("pypdf is not installed")
        raw = raw_data()
        raw["notices"] = []
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        full = {**GOOD, "source": "miyagi", "source_page": "https://example.jp/m", "credit": "出典:テスト", "update_note": "更新します"}
        build.render_site(raw, CFG, cls.out, release=True, prefs={"miyagi": full})

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_week_page_states_the_count_and_the_comparison_from_the_data(self):
        t = self.read("digest/2026-W39/index.html")
        self.assertIn("2026年9月21日から9月27日", t)
        self.assertIn("合計3件", t)
        self.assertIn("前の週", t)

    def test_hub_and_sitemap_list_the_weeks_and_caution_is_shown(self):
        hub = self.read("digest/index.html")
        self.assertIn("/digest/2026-W39/", hub)
        self.assertIn("そのまま比べられません", hub)
        sitemap = self.read("sitemap.xml")
        self.assertIn("/digest/</loc>", sitemap)                                    # the hub is indexed
        self.assertNotIn("/digest/2026-W39/", sitemap)                              # every week page is noindex and left out (2026-11-09)
        self.assertIn('content="noindex', self.read("digest/2026-W39/index.html"))
        self.assertIn("/digest/", self.read("index.html"))  # the header link

    def test_no_digest_without_any_list(self):
        from tests.test_kuma_build import CFG, raw_data
        raw = raw_data()
        raw["notices"] = []
        with tempfile.TemporaryDirectory() as tmp:
            files = build.render_site(raw, CFG, Path(tmp), release=True, prefs=None)
        self.assertFalse([f for f in files if f.startswith("digest/")])


class TopCityTest(unittest.TestCase):
    def test_most_rows_city_and_ties(self):
        rows = [dict(row("2026-09-22"), city="B市"), dict(row("2026-09-23"), city="B市"), dict(row("2026-09-24"), city="C町"),
                dict(row("2026-09-14"), city="A市")]
        src = digest.pref_source("miyagi", "宮城県", pref(rows, {"9": 4}, "2026-10-04"))
        self.assertEqual(digest.top_cities(src, "2026-W39"), (["B市"], 2, 3))
        rows2 = [dict(row("2026-09-22"), city="B市"), dict(row("2026-09-23"), city="C町")]
        src2 = digest.pref_source("miyagi", "宮城県", pref(rows2, {"9": 2}, "2026-10-04"))
        self.assertEqual(digest.top_cities(src2, "2026-W39"), (["B市", "C町"], 1, 2))
        self.assertEqual(digest.top_cities(src, "2026-W41"), ([], 0, 0))

    def test_rows_after_as_of_are_not_counted(self):
        rows = [dict(row("2026-09-22"), city="B市"), dict(row("2026-10-06"), city="Z市"), dict(row("2026-10-07"), city="Z市")]
        src = digest.pref_source("miyagi", "宮城県", pref(rows, {"9": 1, "10": 2}, "2026-10-04"))
        self.assertEqual(digest.top_cities(src, "2026-W41"), ([], 0, 0))


class SnapshotTest(unittest.TestCase):
    """Weeks counted once stay after the municipality's list no longer allows counting them."""

    def live(self):
        rows = [dict(row("2026-09-22"), city="B市"), dict(row("2026-09-23"), city="B市"), dict(row("2026-09-24"), city="C町")]
        src = digest.pref_source("miyagi", "宮城県", pref(rows, {"9": 3}, "2026-10-04"))
        return digest.build([src], first_day=date(2026, 9, 21))

    def test_entry_matches_a_hand_count(self):
        dig = self.live()
        self.assertEqual(digest.entry(dig, "miyagi", "2026-W39"),
                         {"count": 3, "first": "2026-09-22", "last": "2026-09-24", "cities": {"B市": 2, "C町": 1}})

    def test_snapshot_keeps_a_week_the_list_no_longer_covers(self):
        snap = digest.updated_snapshot(None, self.live())
        self.assertEqual(snap["weeks"]["2026-W39"]["miyagi"]["count"], 3)
        # later the prefecture's list only holds one row, the month no longer adds up: the live digest has no such week
        later = digest.build([digest.pref_source("miyagi", "宮城県", pref([row("2026-10-01")], {"9": 3, "10": 1}, "2026-10-11"))],
                             first_day=date(2026, 9, 21))
        self.assertNotIn("2026-W39", later["weeks"])
        merged = digest.merge_snapshot(later, snap)
        self.assertEqual(merged["by_week"]["2026-W39"], {"miyagi": 3})
        self.assertIn("2026-W39", merged["weeks"])
        self.assertEqual(digest.entry(merged, "miyagi", "2026-W39")["cities"], {"B市": 2, "C町": 1})

    def test_a_week_counted_from_today_wins_and_replaces_the_saved_figure(self):
        snap = {"version": 1, "weeks": {"2026-W39": {"miyagi": {"count": 99, "first": None, "last": None, "cities": {}}}}}
        dig = digest.merge_snapshot(self.live(), snap)
        self.assertEqual(dig["by_week"]["2026-W39"]["miyagi"], 3)
        self.assertNotIn(("2026-W39", "miyagi"), dig["frozen"])
        self.assertEqual(digest.updated_snapshot(snap, dig)["weeks"]["2026-W39"]["miyagi"]["count"], 3)

    def test_frozen_weeks_are_not_rewritten_and_a_source_that_is_gone_stays_out(self):
        snap = {"version": 1, "weeks": {"2026-W30": {"miyagi": {"count": 4, "first": "2026-07-20", "last": "2026-07-22", "cities": {"X市": 4}},
                                                       "stopped": {"count": 7, "first": None, "last": None, "cities": {}}}}}
        dig = digest.merge_snapshot(self.live(), snap)
        self.assertEqual(dig["by_week"]["2026-W30"], {"miyagi": 4})        # "stopped" is not a source of today's build
        again = digest.updated_snapshot(snap, dig)
        self.assertEqual(again["weeks"]["2026-W30"]["miyagi"]["count"], 4)
        self.assertEqual(again["weeks"]["2026-W30"]["stopped"]["count"], 7)  # kept in the file, shown nowhere

    def test_saved_week_page_renders_with_its_note_and_older_weeks_in_the_hub(self):
        from tests.test_kuma_build import CFG, HAVE_PYPDF, raw_data
        if not HAVE_PYPDF:
            self.skipTest("pypdf is not installed")
        raw = raw_data()
        raw["notices"] = []
        snap = {"version": 1, "weeks": {"2026-W30": {"miyagi": {"count": 4, "first": "2026-07-20", "last": "2026-07-22", "cities": {"X市": 4}}}}}
        full = {**GOOD, "source": "miyagi", "source_page": "https://example.jp/m", "credit": "出典:テスト", "update_note": "更新します"}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            build.render_site(raw, CFG, out, release=True, prefs={"miyagi": full}, snapshot=snap)
            t = (out / "digest/2026-W30/index.html").read_text(encoding="utf-8")
            self.assertIn("合計4件", t)
            self.assertIn("X市の4件", t)
            self.assertIn("保存した値", t)
            self.assertIn("/digest/2026-W30/", (out / "digest/index.html").read_text(encoding="utf-8"))
            live_page = (out / "digest/2026-W39/index.html").read_text(encoding="utf-8")
            self.assertNotIn("保存した値", live_page)

    def test_update_cli_writes_only_when_something_changed(self):
        from sites.kuma import digest_snapshot
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            full = {**GOOD, "source": "miyagi", "source_page": "https://example.jp/m", "credit": "出典:テスト", "update_note": "更新します"}
            (data / "miyagi_kuma.json").write_text(__import__("json").dumps(full, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(digest_snapshot.update(data))
            self.assertFalse(digest_snapshot.update(data))
            saved = __import__("json").loads((data / "kuma_digest_snapshot.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["weeks"]["2026-W39"]["miyagi"]["count"], 3)


class MonthlyTest(unittest.TestCase):
    """Calendar months: only finished months whose rows add up to the prefecture's own figure; every number checked by hand."""

    def test_month_helpers(self):
        self.assertEqual(digest.month_end("2026-02"), date(2026, 2, 28))
        self.assertEqual(digest.month_end("2026-12"), date(2026, 12, 31))
        self.assertEqual(digest.prev_month_key("2026-01"), "2025-12")

    def test_finished_month_is_counted_by_hand(self):
        dig = digest.build_monthly([digest.pref_source("miyagi", "宮城県", GOOD)], first_day=date(2026, 9, 1))
        self.assertEqual(dig["months"], ["2026-09"])                       # October is not over at as_of 2026-10-04
        self.assertEqual(dig["by_month"]["2026-09"], {"miyagi": 5})        # 9/14, 9/22 x2, 9/27, 9/30

    def test_truncated_month_is_left_out(self):
        dig = digest.build_monthly([digest.pref_source("akita", "秋田県", TRUNC)], first_day=date(2026, 9, 1))
        self.assertEqual(dig["months"], [])

    def test_month_comparison_uses_common_sources(self):
        dig = {"by_month": {"2026-08": {"a": 2}, "2026-09": {"a": 5, "b": 9}}, "months": [], "sources": {}}
        self.assertEqual(digest.common_total_month(dig, "2026-09"), (5, 2, ["a"]))

    def test_top_city_of_a_month(self):
        rows = [dict(row("2026-09-02"), city="B市"), dict(row("2026-09-20"), city="B市"), dict(row("2026-09-21"), city="C町")]
        src = digest.pref_source("miyagi", "宮城県", pref(rows, {"9": 3}, "2026-10-04"))
        self.assertEqual(digest.top_cities_month(src, "2026-09"), (["B市"], 2, 3))


class MonthlyPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_kuma_build import CFG, HAVE_PYPDF, raw_data
        if not HAVE_PYPDF:
            raise unittest.SkipTest("pypdf is not installed")
        raw = raw_data()
        raw["notices"] = []
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        full = {**GOOD, "source": "miyagi", "source_page": "https://example.jp/m", "credit": "出典:テスト", "update_note": "更新します"}
        build.render_site(raw, CFG, cls.out, release=True, prefs={"miyagi": full})

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_month_page_states_the_count_and_links_back(self):
        t = self.read("monthly/2026-09/index.html")
        self.assertIn("2026年9月に", t)
        self.assertIn("合計5件", t)
        self.assertIn('href="/monthly/"', t)
        self.assertIn('href="/digest/"', t)

    def test_hub_is_linked_from_the_week_hub_and_listed_in_the_sitemap(self):
        self.assertIn('href="/monthly/2026-09/"', self.read("monthly/index.html"))
        self.assertIn('href="/monthly/"', self.read("digest/index.html"))
        sitemap = self.read("sitemap.xml")
        self.assertIn("/monthly/</loc>", sitemap)
        self.assertNotIn("/monthly/2026-09/", sitemap)
        self.assertIn('content="noindex', self.read("monthly/2026-09/index.html"))

    def test_every_week_page_links_to_the_month_pages_it_falls_in(self):
        import re
        weeks = sorted(f.parent.name for f in self.out.glob("digest/*-W*/index.html"))
        self.assertTrue(weeks)
        linked = 0
        for k in weeks:
            t = self.read(f"digest/{k}/index.html")
            ws = digest.week_start(k)
            want = {digest.month_key(d) for d in (ws, ws + timedelta(days=6)) if (self.out / f"monthly/{digest.month_key(d)}/index.html").exists()}
            got = set(re.findall(r'href="/monthly/(\d{4}-\d{2})/"', t))
            self.assertEqual(got, want, k)
            for mk in got:
                self.assertTrue((self.out / f"monthly/{mk}/index.html").exists())
            linked += bool(got)
        self.assertTrue(linked)                  # negative guard: the test must see at least one link, or it checks nothing

    def test_every_month_page_links_back_to_all_of_its_week_pages(self):
        import re
        weeks = sorted(f.parent.name for f in self.out.glob("digest/*-W*/index.html"))
        months = sorted(f.parent.name for f in self.out.glob("monthly/*-*/index.html"))
        self.assertTrue(months)
        for mk in months:
            t = self.read(f"monthly/{mk}/index.html")
            want = {k for k in weeks if mk in (digest.month_key(digest.week_start(k)), digest.month_key(digest.week_start(k) + timedelta(days=6)))}
            got = set(re.findall(r'href="/digest/(\d{4}-W\d{2})/"', t))
            self.assertTrue(want, mk)
            self.assertEqual(got, want, mk)

    def test_week_links_cover_both_sides_of_a_straddling_week_and_nothing_else(self):
        from sites.kuma import build as kb
        weeks = ["2026-W40", "2026-W36", "2026-W38"]                      # W36 = 8/31-9/6, W40 = 9/28-10/4
        t = kb.month_week_links("2026-09", weeks)
        self.assertLess(t.index("2026-W36"), t.index("2026-W38"))
        self.assertLess(t.index("2026-W38"), t.index("2026-W40"))
        self.assertIn("月をまたぐ週", t)
        self.assertNotIn("2026-W38", kb.month_week_links("2026-08", weeks))
        self.assertNotIn("月をまたぐ週", kb.month_week_links("2026-09", ["2026-W38"]))
        self.assertEqual(kb.month_week_links("2026-07", weeks), "")

    def test_no_monthly_without_a_finished_month(self):
        from tests.test_kuma_build import CFG, raw_data
        raw = raw_data()
        raw["notices"] = []
        short = {**GOOD, "monthly": {"R08": {"9": 5, "10": 0}}, "sightings": [row("2026-10-02")], "as_of": "2026-10-04",
                 "source": "miyagi", "source_page": "https://example.jp/m", "credit": "出典:テスト", "update_note": "更新します"}
        short["monthly"] = {"R08": {"10": 1}}
        with tempfile.TemporaryDirectory() as tmp:
            files = build.render_site(raw, CFG, Path(tmp), release=True, prefs={"miyagi": short})
        self.assertFalse([f for f in files if f.startswith("monthly/")])
        self.assertNotIn('href="/monthly/"', (Path(tmp) / "digest/index.html").read_text(encoding="utf-8") if (Path(tmp) / "digest/index.html").exists() else "")
