"""Registration of an obtained affiliate code (sokuhou/adregister.py) and its insertion by id (sokuhou/adinject.py).  Every refusal is shown, and the 2026-12-04 12:30 accident
(the register changed, the repository variable not) is reproduced and shown to be no stop any more."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokuhou import adgate, adinject, adregister  # noqa: E402

REAL = Path(__file__).resolve().parents[1]
JTB = ('<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=2" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=1&pid=2" '
       'height="1" width="1" border="0">見本の店(R)への旅</a>')
AT = ('<a href="https://h.accesstrade.net/sp/cc?rk=0100q8vc00p3as" rel="nofollow" referrerpolicy="no-referrer-when-downgrade">見本<img src="https://h.accesstrade.net/sp/rr?rk=0100q8vc00p3as" '
      'width="1" height="1" border="0" alt=""></a>')
A8 = ('<a href="https://px.a8.net/svt/ejp?a8mat=TEST01+AAAA+BBBB+CCCC" rel="nofollow">見本</a><img border="0" width="1" height="1" src="https://www10.a8.net/0.gif?a8mat=TEST01+AAAA+BBBB+CCCC" alt="">')


def quiet(case):
    """The gate prints GitHub annotation lines (::error::); a test that provokes them must not make a green run look red in the CI summary."""
    import io
    p = mock.patch.object(sys, "stdout", io.StringIO())
    p.start()
    case.addCleanup(p.stop)


class Fake:
    """The repository variable, in memory."""
    def __init__(self, value="OLD", fail_set=False):
        self.value, self.fail_set, self.sets = value, fail_set, []

    def get(self):
        return self.value

    def set(self, v):
        self.sets.append(v)
        if self.fail_set:
            raise adregister.Unavailable("refused")
        self.value = v


def make_root() -> Path:
    d = Path(tempfile.mkdtemp())
    for rel in adgate.PROTECTED:
        if (REAL / rel).exists():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REAL / rel, d / rel)
    (d / "data" / "sites.json").write_text((REAL / "data" / "sites.json").read_text(encoding="utf-8"), encoding="utf-8")
    shutil.copy(REAL / "sokuhou" / "adinject.py", d / "sokuhou" / "adinject.py")
    return d


class Form(unittest.TestCase):
    def test_the_known_forms_are_accepted(self):
        self.assertEqual(adregister.classify(JTB)[0], "valuecommerce")
        self.assertEqual(adregister.classify(AT)[0], "accesstrade")
        self.assertEqual(adregister.classify(A8)[0], "a8")
        self.assertEqual(adregister.classify(A8.replace("</a><img", "</a>\n<img"))[0], "a8")      # the two lines as the A8 screen gives them

    def test_every_change_of_the_form_is_refused(self):
        bad = {
            "an attribute removed": JTB.replace(' rel="nofollow"', ""),
            "an attribute added": JTB.replace('border="0">', 'border="0" alt="">'),
            "another order": JTB.replace('height="1" width="1"', 'width="1" height="1"'),
            "another pid in the picture": JTB.replace("gifbanner?sid=1&pid=2", "gifbanner?sid=1&pid=3"),
            "a hand-made address": JTB.replace("//ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=2", "https://example.com/?sid=1&pid=2"),
            "an address that is escaped": JTB.replace("&pid", "&amp;pid"),
            "a line break": JTB + "\n",
            "an a8 with the break in another place": A8.replace('">見本', '">\n見本'),
            "an a8 with two breaks": A8.replace("</a><img", "</a>\n\n<img"),
            "an a8 with the break after the picture": A8.replace("</a><img", "</a>\n<img") + "\n",
            "a valuecommerce with the break between link and picture": JTB.replace("</a>", "\n</a>"),
            "a space around": " " + JTB,
            "a script inside": JTB.replace("</a>", "<script>x()</script></a>"),
            "an at with another rk": AT.replace("rr?rk=0100q8vc00p3as", "rr?rk=0100q8vc00p3zz"),
            "an a8 with another a8mat": A8.replace("0.gif?a8mat=TEST01", "0.gif?a8mat=TEST02"),
            "no trace": '<a href="https://example.com/">x</a>',
            "a programme nobody knows": '<a href="https://t.afi-b.com/visit.php?a=1">x</a>',
        }
        for why, code in bad.items():
            with self.subTest(why):
                self.assertRaises(adregister.Reject, adregister.classify, code)


class Add(unittest.TestCase):
    def setUp(self):
        quiet(self)
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.hashes = (self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8")
        self.log = mock.patch.object(adregister, "log").start()
        self.addCleanup(mock.patch.stopall)

    def add(self, code=JTB, ident="valuecommerce-test-ad", fake=None, variable="auto", **kw):
        fake = fake or Fake()
        return fake, adregister.add(code, ident, "jtb", ["trend"], variable, root=self.root, getter=fake.get, setter=fake.set, **kw)

    def test_one_step_registers_seals_and_sets_the_variable(self):
        fake, r = self.add()
        reg = json.loads((self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"))["originals"]
        row = reg[-1]
        self.assertEqual((row["id"], row["sites"], row["programme"], row["advertiser"]), ("valuecommerce-test-ad", ["trend"], "valuecommerce", "jtb"))
        self.assertTrue(row["space_sha256"])
        self.assertEqual(adregister.load_texts(self.root / "data" / "ad_code_texts.json")["valuecommerce-test-ad"], JTB)
        self.assertNotEqual(r["old_seal"], r["new_seal"])
        self.assertEqual(r["new_seal"], adgate.seal(self.root))
        self.assertEqual(fake.value, f"{r['old_seal']} {r['new_seal']}")
        self.assertEqual(len(fake.sets), 1)
        # the judge now accepts the code character for character, and not one changed
        ctx = adgate.Ctx(ads=reg)
        self.assertEqual(adgate.judge(JTB, "p.html", ctx)[0], [])
        self.assertTrue(adgate.judge(JTB.replace("旅", "ツアー"), "p.html", ctx)[0])

    def test_the_1230_accident_is_no_stop_now(self):
        """Before: the register changed and the variable did not -> the seal did not match -> every site stopped.  Now the variable holds both seals first."""
        fake, r = self.add()
        with mock.patch.object(adgate, "seal", return_value=r["new_seal"]), mock.patch.object(adgate, "enforced_sites", return_value=[]):
            self.assertEqual(adgate.main(["seal", "--expect", r["old_seal"]]), adgate.STOP)             # the old way: only the old seal in the variable
            self.assertEqual(adgate.main(["seal", "--expect", fake.value]), 0)                         # the new way: both
            self.assertEqual(adgate.main(["seal", "--expect", r["old_seal"] + " " + r["new_seal"] + " 3"]), adgate.STOP)
        with mock.patch.object(adgate, "seal", return_value=r["old_seal"]), mock.patch.object(adgate, "enforced_sites", return_value=[]):
            self.assertEqual(adgate.main(["seal", "--expect", fake.value]), 0)                         # main still has the old files: still fine

    def test_a_failure_in_the_middle_puts_everything_back(self):
        fake = Fake(fail_set=True)
        with self.assertRaises(adregister.Unavailable):
            self.add(fake=fake)
        self.assertEqual((self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"), self.hashes)
        self.assertFalse((self.root / "data" / "ad_code_texts.json").exists())
        self.assertEqual(fake.value, "OLD")

    def test_a_failed_write_of_the_second_file_undoes_the_first(self):
        real = adregister._atomic_write
        calls = []

        def flaky(path, text):
            calls.append(path.name)
            if path.name == "ad_code_texts.json" and calls.count("ad_code_texts.json") == 1:
                raise OSError("disk")
            return real(path, text)
        with mock.patch.object(adregister, "_atomic_write", flaky), self.assertRaises(OSError):
            self.add()
        self.assertEqual((self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"), self.hashes)

    def test_without_a_way_to_set_the_variable_nothing_changes(self):
        def no(*a):
            raise adregister.Unavailable("no gh")
        with self.assertRaises(adregister.Unavailable):
            adregister.add(JTB, "valuecommerce-test-ad", "jtb", ["trend"], "auto", root=self.root, getter=no, setter=no)
        self.assertEqual((self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"), self.hashes)
        self.assertFalse((self.root / "data" / "ad_code_texts.json").exists())

    def test_manual_mode_changes_the_files_and_hands_over_the_value(self):
        fake, r = self.add(variable="manual")
        self.assertEqual(fake.sets, [])
        self.assertIn(r["old_seal"], r["variable_value"])
        self.assertTrue(r["variable_value"].endswith(r["new_seal"]))

    def test_refusals_change_nothing(self):
        for kw in (dict(code=JTB.replace(' rel="nofollow"', "")), dict(ident="Bad Id"), dict(ident="a8-001")):
            with self.subTest(kw), self.assertRaises(adregister.Reject):
                self.add(**kw)
        with self.assertRaises(adregister.Reject):
            adregister.add(JTB, "valuecommerce-x-1", "jtb", ["no-such-site"], root=self.root, getter=Fake().get, setter=Fake().set)
        with self.assertRaises(adregister.Reject):
            adregister.add(JTB, "valuecommerce-x-1", "jtb", [], root=self.root, getter=Fake().get, setter=Fake().set)
        self.assertEqual((self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"), self.hashes)

    def test_the_same_code_twice_is_refused(self):
        self.add()
        with self.assertRaises(adregister.Reject):
            self.add(ident="valuecommerce-test-two")

    def test_dry_run_changes_nothing(self):
        fake, r = self.add(dry_run=True)
        self.assertTrue(r["dry_run"])
        self.assertEqual(fake.sets, [])
        self.assertEqual((self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"), self.hashes)

    def test_settle_keeps_only_the_current_seal(self):
        fake, r = self.add()
        adregister.settle("auto", self.root, setter=fake.set)
        self.assertEqual(fake.value, r["new_seal"])

    def test_the_register_keeps_its_old_rows_and_format(self):
        self.add()
        new = json.loads((self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"))["originals"]
        old = json.loads(self.hashes)["originals"]
        self.assertEqual(new[:-1], old)


class Inject(unittest.TestCase):
    def setUp(self):
        quiet(self)
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)
        mock.patch.object(adregister, "log").start()
        self.addCleanup(mock.patch.stopall)
        fake = Fake()
        adregister.add(JTB, "valuecommerce-test-ad", "jtb", ["trend"], root=self.root, getter=fake.get, setter=fake.set)
        self.reg = adinject.registry(self.root)
        self.ctx = adgate.Ctx(ads=json.loads((self.root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"))["originals"])

    def test_a_mark_becomes_the_code_character_for_character_and_the_gate_accepts_it(self):
        html = '<p>次の行動</p><p>{{ad:valuecommerce-test-ad}}</p>'
        out = adinject.expand(html, "trend", self.reg)
        self.assertEqual(out, f"<p>次の行動</p><p>{JTB}</p>")
        self.assertEqual(adgate.judge(out, "p.html", self.ctx)[0], [])

    def test_unknown_id_and_another_sites_code_are_build_errors(self):
        self.assertRaises(adinject.InjectError, adinject.expand, "{{ad:valuecommerce-nothing}}", "trend", self.reg)
        self.assertRaises(adinject.InjectError, adinject.expand, "{{ad:valuecommerce-test-ad}}", "kuma", self.reg)

    def test_a_mark_that_is_left_is_a_gate_problem(self):
        for left in ("{{ad:valuecommerce-typo}}", "{{ ad : x }}"):
            self.assertEqual([p.kind for p in adgate.judge("<p>" + left + "</p>", "p.html", self.ctx)[0]], ["mark"])

    def test_a_text_that_differs_from_its_hash_is_not_usable(self):
        tf = self.root / "data" / "ad_code_texts.json"
        t = json.loads(tf.read_text(encoding="utf-8"))
        t["codes"]["valuecommerce-test-ad"] = JTB.replace("旅", "ツアー")
        tf.write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")
        self.assertNotIn("valuecommerce-test-ad", adinject.registry(self.root))
        self.assertRaises(adinject.InjectError, adinject.expand, "{{ad:valuecommerce-test-ad}}", "trend", adinject.registry(self.root))

    def test_pages_and_folders(self):
        pages = {"a/index.html": "x {{ad:valuecommerce-test-ad}}", "b.html": "none", "c.bin": b"\x00{{ad:valuecommerce-test-ad}}", "d.html": b"y {{ad:valuecommerce-test-ad}}"}
        out = adinject.expand_pages(pages, "trend", self.reg)
        self.assertEqual(out["a/index.html"], "x " + JTB)
        self.assertIs(out["b.html"], pages["b.html"])
        self.assertEqual(out["d.html"], ("y " + JTB).encode())
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "i.html").write_text("z {{ad:valuecommerce-test-ad}}", encoding="utf-8")
        self.assertEqual(adinject.expand_folder(d, "trend", self.reg), 1)
        self.assertEqual((d / "i.html").read_text(encoding="utf-8"), "z " + JTB)

    def test_swap_is_a_round_trip_and_changes_no_output(self):
        src = f"<p>前</p>\n{JTB}\n<p>後</p>"
        new = adinject.swap(src, "trend", self.reg)
        self.assertEqual(new, "<p>前</p>\n{{ad:valuecommerce-test-ad}}\n<p>後</p>")
        self.assertEqual(adinject.expand(new, "trend", self.reg), src)
        self.assertEqual(adinject.swap(src, "kuma", self.reg), src)          # another site: left as it is

    def test_the_builders_common_writer_inserts_and_the_gate_still_judges(self):
        from sokuhou import sitekit
        with tempfile.TemporaryDirectory() as d, mock.patch.object(sys, "argv", ["sites/trend/build.py"]), mock.patch.object(adgate, "enforced_sites", return_value=["trend"]), \
                mock.patch.object(adgate.Ctx, "load", return_value=self.ctx), mock.patch.object(adinject, "registry", return_value=self.reg):
            sitekit.write_pages({"index.html": "<!doctype html><p>PR</p>{{ad:valuecommerce-test-ad}}"}, Path(d))
            self.assertIn(JTB, (Path(d) / "index.html").read_text(encoding="utf-8"))
            self.assertRaises(RuntimeError, sitekit.write_pages, {"index.html": "<p>{{ad:valuecommerce-test-ad}}</p>" + JTB.replace("旅", "x")}, Path(d))


if __name__ == "__main__":
    unittest.main()
