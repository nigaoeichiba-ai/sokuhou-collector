"""Stage 3: a page the gate refuses is kept at its LIVE version - only that page; a new page, a live version that is refused too, or a mass of pages stops the site as before."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokuhou import adcodes, adgate  # noqa: E402

GOOD = ('<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=2" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=1&pid=2" height="1" width="1" border="0">'
        '見本の店</a>')
BAD = GOOD.replace(' rel="nofollow"', "")
CTX = adgate.Ctx(ads=[adcodes.entry_of(GOOD, "vc-t")])


def page(body):
    return f"<!doctype html><html><body><p>PR</p>{body}</body></html>"


def quiet(case):
    """The gate prints GitHub annotation lines (::error::); a test that provokes them must not make a green run look red in the CI summary."""
    import io
    p = mock.patch.object(sys, "stdout", io.StringIO())
    p.start()
    case.addCleanup(p.stop)


class Hold(unittest.TestCase):
    def setUp(self):
        quiet(self)
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.release = {"index.html": page(GOOD), "a/index.html": page("old"), "b/index.html": page(BAD), "c/index.html": page("c")}
        self.live = {"https://x.test/" + k: v for k, v in {"index.html": page(GOOD), "a/index.html": page("old"), "b/index.html": page("live b " + GOOD), "c/index.html": page("c")}.items()}
        for k, v in self.release.items():
            (self.d / k).parent.mkdir(parents=True, exist_ok=True)
            (self.d / k).write_text(v, encoding="utf-8")

    def fetch(self, url):
        return (200, self.live[url].encode()) if url in self.live else (404, b"")

    def problems(self):
        return adgate.check_dir(self.d, CTX, "x")[0]

    def test_only_the_refused_page_goes_back_to_its_live_version(self):
        before = {k: (self.d / k).read_text(encoding="utf-8") for k in self.release}
        held, why = adgate.hold_pages(self.d, self.problems(), "https://x.test", "x", CTX, self.fetch)
        self.assertEqual((held, why), ([{"page": "b/index.html", "kinds": ["valuecommerce"]}], []))
        self.assertEqual((self.d / "b/index.html").read_text(encoding="utf-8"), self.live["https://x.test/b/index.html"])
        for k in ("index.html", "a/index.html", "c/index.html"):
            self.assertEqual((self.d / k).read_text(encoding="utf-8"), before[k])
        self.assertEqual(self.problems(), [])

    def test_a_new_page_has_no_live_version_so_the_site_stops(self):
        del self.live["https://x.test/b/index.html"]
        held, why = adgate.hold_pages(self.d, self.problems(), "https://x.test", "x", CTX, self.fetch)
        self.assertEqual(held, [])
        self.assertIn("b/index.html", why[0])
        self.assertIn(BAD, (self.d / "b/index.html").read_text(encoding="utf-8"))           # nothing was put back

    def test_a_live_version_that_is_refused_too_stops_the_site(self):
        self.live["https://x.test/b/index.html"] = page(BAD)
        self.assertTrue(adgate.hold_pages(self.d, self.problems(), "https://x.test", "x", CTX, self.fetch)[1])

    def test_a_mass_of_pages_is_not_one_page_that_slipped(self):
        for i in range(25):
            (self.d / f"m{i}.html").write_text(page(BAD), encoding="utf-8")
        held, why = adgate.hold_pages(self.d, self.problems(), "https://x.test", "x", CTX, self.fetch)
        self.assertEqual(held, [])
        self.assertIn("more than", why[0])

    def test_one_unholdable_page_holds_back_none(self):
        (self.d / "n.html").write_text(page(BAD), encoding="utf-8")          # new: no live version
        before = (self.d / "b/index.html").read_text(encoding="utf-8")
        held, why = adgate.hold_pages(self.d, self.problems(), "https://x.test", "x", CTX, self.fetch)
        self.assertTrue(why)
        self.assertEqual((self.d / "b/index.html").read_text(encoding="utf-8"), before)

    def test_the_release_command(self):
        """The command the workflow runs: 0 and a list when pages could be kept; 11 without --hold-live (as before) and when they cannot."""
        with mock.patch.object(adgate, "enforced_sites", return_value=["x"]), mock.patch.object(adgate.Ctx, "load", return_value=CTX), \
                mock.patch("sokuhou.sitecheck._get", self.fetch):
            rep = self.d.parent / "held.txt"
            self.assertEqual(adgate.main(["release", str(self.d), "--site", "x"]), adgate.STOP)
            self.assertEqual(adgate.main(["release", str(self.d), "--site", "x", "--hold-live", "https://x.test", "--hold-report", str(rep)]), 0)
            self.assertEqual(rep.read_text(encoding="utf-8").strip(), "b/index.html (valuecommerce)")
            rep.unlink()
            (self.d / "b/index.html").write_text(page(BAD), encoding="utf-8")
            self.live.pop("https://x.test/b/index.html")
            self.assertEqual(adgate.main(["release", str(self.d), "--site", "x", "--hold-live", "https://x.test"]), adgate.STOP)

    def test_the_build_does_not_abort_in_hold_mode_and_aborts_otherwise(self):
        pages = {"index.html": page(BAD)}
        with mock.patch.dict("os.environ", {"ADGATE_HOLD": "1"}):
            adgate.assert_build(pages, "x", CTX, ["x"])
        with mock.patch.dict("os.environ", {"ADGATE_HOLD": ""}):
            self.assertRaises(RuntimeError, adgate.assert_build, pages, "x", CTX, ["x"])

    def test_the_workflow_uses_it_only_for_the_build_and_the_release_gate(self):
        w = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        self.assertEqual(w.count("ADGATE_HOLD: "), 1)       # only the build step sets it
        self.assertIn('--hold-live "$URL"', w)


class PrivateData(unittest.TestCase):
    """yorokobu's Rakuten links are judged against the private files; a stop for lack of them says so (the judgment itself is unchanged)."""

    def setUp(self):
        quiet(self)

    def test_the_missing_files_are_named(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.assertEqual(adgate.private_data_missing(d), list(adgate.API_REQUIRED))
        (d / "data").mkdir()
        for rel in adgate.API_REQUIRED:
            (d / rel).write_text("{}", encoding="utf-8")
        self.assertEqual(adgate.private_data_missing(d), [])

    def run_precheck(self, missing, built_html=None):
        import io
        buf = io.StringIO()

        def fake_run(cmd, **kw):
            if built_html is not None and "build.py" in " ".join(map(str, cmd)):
                out = Path(cmd[cmd.index("--out") + 1])
                out.mkdir(parents=True, exist_ok=True)
                (out / "index.html").write_text(built_html, encoding="utf-8")
            elif built_html is None:
                raise AssertionError("the site must not be built when private data is missing")
            return mock.Mock(returncode=0, stdout="", stderr="")
        with mock.patch.object(adgate, "enforced_sites", return_value=["yorokobu"]), mock.patch.object(adgate, "private_data_missing", return_value=missing),                 mock.patch.object(adgate.subprocess, "run", fake_run), mock.patch.object(adgate.Ctx, "load", return_value=CTX), mock.patch.object(sys, "stdout", buf):
            rc = adgate.precheck(only=["yorokobu"])
        return rc, buf.getvalue()

    def test_missing_data_is_a_clear_stop_and_nothing_is_built(self):
        rc, out = self.run_precheck(["data/yorokobu_compare.json"])
        self.assertEqual(rc, adgate.BROKEN)
        self.assertIn("PRIVATE DATA MISSING (data/yorokobu_compare.json)", out)

    def test_a_refused_rakuten_link_with_all_data_present_is_still_a_stop_with_a_hint(self):
        bad = page('<a href="https://hb.afl.rakuten.co.jp/hgc/00000000.11111111.22222222.33333333/?pc=https%3A%2F%2Fitem.rakuten.co.jp%2Fx%2Fy%2F">x</a>')
        with mock.patch.object(adgate, "api_urls", return_value=frozenset()):
            rc, out = self.run_precheck([], bad)
        self.assertEqual(rc, adgate.STOP)
        self.assertIn("hint - yorokobu's Rakuten links", out)


if __name__ == "__main__":
    unittest.main()
