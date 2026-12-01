"""Rakuten text links are the codes the affiliate screen issued, as they are (owner 2026-12-01).  The negative cases show that each kind of change is detected."""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

from sokuhou import linkage, rakutenlinks as R


class RegisterTest(unittest.TestCase):
    def test_every_registered_opening_tag_is_the_screen_form_for_its_destination(self):
        ident = R.screen_affiliate_id()
        for target, (tag, when) in R.load()["links"].items():
            code = R.issued_code(ident, target)
            self.assertEqual(tag, code[:code.index(">") + 1], target)
            self.assertTrue(when.startswith("20"), target)


class AnchorTest(unittest.TestCase):
    def setUp(self):
        self.target = next(t for t in R.load()["links"] if R.keyword_of(t))
        self.word = R.keyword_of(self.target)
        self.good = R.search_anchor(self.word)

    def test_the_tag_is_untouched_and_only_the_words_are_ours(self):
        self.assertEqual(self.good, R.open_tag(self.target) + f"楽天市場の「{self.word}」の検索結果</a>")
        self.assertEqual(R.problems(f"<p><span>PR</span>{self.good}</p>"), [])

    def test_a_destination_without_an_issued_code_stops_the_build(self):
        with self.assertRaises(R.NoCode):
            R.search_anchor("この語のコードは発行していない")

    def test_every_change_to_the_tag_is_detected(self):
        changed = {
            "attribute added": self.good.replace("<a ", '<a class="btn" ', 1),
            "attribute after": self.good.replace('style="word-wrap:break-word;">', 'style="word-wrap:break-word;" data-x="1">'),
            "attribute removed": self.good.replace(' style="word-wrap:break-word;"', ""),
            "rel changed": self.good.replace("nofollow sponsored noopener", "nofollow sponsored"),
            "address changed": self.good.replace("&link_type=text", "&link_type=text&m=x"),
            "entity written": self.good.replace("&link_type", "&amp;link_type"),
            "tracking id added": self.good.replace("/?pc=", "/kuma?pc="),
            "built by formula": f'<a href="https://hb.afl.rakuten.co.jp/hgc/{R.screen_affiliate_id()}/?pc=x&m=x" rel="nofollow">楽天市場の検索結果</a>',
            "in a script": 'const u = "https://hb.afl.rakuten.co.jp/hgc/" + id;',
        }
        for name, html in changed.items():
            self.assertTrue(R.problems(html), name)

    def test_the_words_must_say_the_destination(self):
        tag = R.open_tag(self.target)
        for words in ("楽天をチェック", f"{self.word}を探す", "楽天市場の検索結果", f"楽天市場の「{self.word}」の検索結果 1,000円",
                      self.target, f'<img src="x">楽天市場の「{self.word}」の検索結果', ""):
            self.assertTrue(R.problems(tag + words + "</a>"), words)
            if words:
                with self.assertRaises(ValueError):
                    R.anchor(self.target, words)


class SaveTest(unittest.TestCase):
    def test_a_batch_is_saved_only_when_it_matches_what_the_screen_showed(self):
        targets = [R.search_url("テスト"), R.search_url("テスト 二")]
        ident = "aaaaaaaa.bbbbbbbb.cccccccc.dddddddd"
        joined = "".join(hashlib.sha256(R.issued_code(ident, t).encode()).hexdigest() for t in targets)
        batch = {"targets": targets, "hash": hashlib.sha256(joined.encode()).hexdigest(), "t0": "2026-12-01T12:00:00.000Z", "off": "0 3"}
        with tempfile.TemporaryDirectory() as tmp:
            pub, own = Path(tmp) / "pub.json", Path(tmp) / "own.json"
            with self.assertRaises(ValueError):
                R.save({**batch, "hash": "0" * 64}, ident, pub, own)
            self.assertFalse(pub.exists() or own.exists())
            self.assertEqual(R.save(batch, ident, pub, own), 2)
            kept = json.loads(own.read_text(encoding="utf-8"))["originals"]
            self.assertEqual({r["code"] for r in kept}, {R.issued_code(ident, t) for t in targets})
            self.assertEqual(sorted(json.loads(pub.read_text(encoding="utf-8"))["links"]), sorted(targets))


class LinkageTest(unittest.TestCase):
    class Page:
        def __init__(self, html):
            self.html = html

    def test_the_deploy_gate_stops_an_enforced_site_only(self):
        bad = {"/x/": self.Page('<a href="https://hb.afl.rakuten.co.jp/hgc/x/?pc=y">楽天市場の検索結果</a>')}
        for site in R.load()["enforced"]:
            self.assertTrue(linkage._rakuten(bad, site), site)
        self.assertEqual(linkage._rakuten(bad, "yorokobu"), [])



# A Rakuten address put together by code: the host followed by a placeholder / a closing quote (string joining), or a call of one of the old formula helpers.
BUILDS = re.compile(r"""hb\.afl\.rakuten\.co\.jp/(?:hgc|ichiba|hsc)/(?:\{|\$\{|__|%s|["'`]\s*[+)])|\baffiliate_(?:link|href)\(""")
# yorokobu prints the address the API returns (owner 2026-12-01, its own rule); sokuhou/rakuten.py holds its helper and rakutenlinks.py the comparison with the screen's codes.
# atomou is not published (owner 2026-11-21) and was not moved: it must be moved before it is published again.
NOT_SCANNED = ("sites/yorokobu/", "sites/atomou/", "sokuhou/rakuten.py", "sokuhou/rakutenlinks.py")
ROOT = Path(__file__).resolve().parents[1]


def builders(files: dict[str, str]) -> list[str]:
    return sorted(name for name, text in files.items() if not name.startswith(NOT_SCANNED) and BUILDS.search(text))


class NoFormulaTest(unittest.TestCase):
    """Owner 2026-12-01: on a site that is not registered for the API, only the codes the affiliate screen issued.  No code puts a Rakuten address together
    (the template of new sites, sokuhou/newsite.py, included)."""

    def test_no_code_builds_a_rakuten_address(self):
        files = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8", errors="replace")
                 for top in ("sites", "sokuhou") for p in (ROOT / top).rglob("*")
                 if p.suffix in (".py", ".js", ".mjs", ".php", ".tpl") and "node_modules" not in p.parts and p.name != "rakuten-codes.js"}
        self.assertIn("sokuhou/newsite.py", files)
        self.assertEqual(builders(files), [])

    def test_each_way_of_building_one_is_detected(self):
        for name, text in {
            "sites/x/a.py": 'u = f"https://hb.afl.rakuten.co.jp/hgc/{ID}/?pc={enc}"',
            "sites/x/b.js": "const u=`https://hb.afl.rakuten.co.jp/hgc/${ID}/?pc=`+enc;",
            "sokuhou/c.php.tpl": "'https://hb.afl.rakuten.co.jp/hgc/__AFF__/?pc=' . rawurlencode($u)",
            "sites/x/d.py": "u = 'https://hb.afl.rakuten.co.jp/ichiba/' + ident",
            "sites/x/e.py": "href = rakuten.affiliate_link(ident, None, target)",
            "sites/x/f.py": "href = affiliate_href(ident, url)",
        }.items():
            self.assertEqual(builders({name: text}), [name], name)


if __name__ == "__main__":
    unittest.main()
