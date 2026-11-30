"""Owner rule 2026-10-17: the repository is PUBLIC, so mall (Rakuten / Yahoo! / Amazon) product data and secrets must never be tracked here.
This test fails the build (and so the deploy) when a tracked data file holds mall product URLs or a tracked file holds a secret-like string.

KNOWN_PENDING lists the files that still hold mall data and are being moved to the server's private folder (the yorokobu session). The list may only shrink:
a file that is not on it must be clean, and a file on it that became clean must be taken off the list (so the list never hides new leaks)."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from sites.yorokobu import privatecontent

ROOT = Path(__file__).resolve().parents[1]

# files that still hold Rakuten product URLs and are being moved out (2026-10-17). Remove each line when the file is clean.
KNOWN_PENDING = set()   # nothing is pending any more (2026-10-17: the daily picks and the features keep only the item code; the shop's data is read from the API at build time)

MIN_HITS = 1   # one mall product URL in a data file is already mall data
MALL = re.compile(
    r"item\.rakuten\.co\.jp/[A-Za-z0-9_.-]+/[A-Za-z0-9_.%-]+|thumbnail\.image\.rakuten\.co\.jp/@0_mall/|item-shopping\.c\.yimg\.jp/"
    r"|store\.shopping\.yahoo\.co\.jp/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+|amazon\.co\.jp/(?:dp|gp/product)/B0[A-Z0-9]{8}")
SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{30,}|\bAKIA[0-9A-Z]{16}\b"
    r"|(?i:application_?id|app_?id)[\"']?\s*[:=]\s*[\"']?\d{16,20}\b")
DATA_EXT = (".json", ".jsonl", ".csv", ".tsv", ".txt")
# Owner 2026-11-30: no exception - an ASIN, a Rakuten item code or the content files that carry them never enter the public repository (sites/yorokobu/privatecontent.py)
ID = re.compile(r"""["']asin["']\s*:\s*["'][A-Z0-9]{10}["']|["']B0[A-Z0-9]{8}["']|["'][a-z0-9][a-z0-9_\-]*:\d{8}["']|pop\.a\.[A-Z0-9]{10}|pop\.r\.[a-z0-9_\-]+:\d+""")


def tracked():
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True).stdout.decode("utf-8", "replace")
    return [p for p in out.split("\0") if p]


def read(path):
    try:
        return (ROOT / path).read_bytes().decode("utf-8", "replace")
    except OSError:
        return ""


def mall_hits(files):
    bad = {}
    for p in files:
        if p.startswith("tests/") or not p.endswith(DATA_EXT):
            continue
        n = len(MALL.findall(read(p)))
        if n >= MIN_HITS:
            bad[p] = n
    return bad


def private_paths(files):
    return sorted(p for p in files if privatecontent.PRIVATE_PATH.match(p))


def id_hits(files, reader=read):
    bad = {}
    for p in files:
        if p.startswith("tests/") or not p.endswith(DATA_EXT):
            continue
        n = len(ID.findall(reader(p)))
        if n:
            bad[p] = n
    return bad


class NoMallDataInGit(unittest.TestCase):
    def test_the_private_content_files_are_not_tracked(self):
        bad = private_paths(tracked())
        self.assertEqual(bad[:10], [], f"{len(bad)} private content file(s) are tracked in the PUBLIC repository: never `git add` them; use `python -m sites.yorokobu.privatecontent publish`")

    def test_no_product_identifier_in_data_files(self):
        bad = id_hits(tracked())
        self.assertEqual(bad, {}, "an ASIN or a Rakuten item code is in a tracked data file (owner 2026-11-30, no exception): keep it in the private store: " + str(bad))

    @unittest.skipUnless(privatecontent.files_in(privatecontent.CONTENT), "the private content is not here (a run that did not pull it)")
    def test_no_tracked_file_quotes_a_product_of_the_private_content(self):
        """every file of the repository against every ASIN, item code and Amazon product name of the private content (runs where that content is: the owner's PC and the yorokobu deploy)"""
        hits = privatecontent.leak_hits(tracked(), privatecontent.identifiers())
        self.assertEqual(hits, {}, "tracked file(s) quote a product identifier or name of the private content: " + str(hits))

    def test_the_identifier_checks_detect_a_leak(self):
        """negative test: each shape of identifier and each private path is flagged; made-up values only"""
        asin, code = "B0" + "TEST0001", "testshop" + ":" + "10000001"
        for sample in ('{"asin": "%s"}' % asin, '{"scores": {"%s": [1, 2, 3, 4]}}' % asin, '{"code": "%s"}' % code, '{"backups": ["%s"]}' % code, '{"pop.a.%s": 3}' % asin, '{"pop.r.%s": 3}' % code):
            self.assertEqual(id_hits(["x.json"], lambda _: sample), {"x.json": 1}, sample)
        self.assertEqual(id_hits(["x.json"], lambda _: '{"at": "10:00", "note": "ratio 3:2", "slug": "birthday"}'), {})
        paths = ["sites/yorokobu/content/daily/2026-12-01.json", "sites/yorokobu/content/features/a-b.json", "sites/yorokobu/content/picks.json",
                 "sites/yorokobu/content/amazon_picks.json", "sites/yorokobu/content/amazon_rank.json"]
        self.assertEqual(private_paths(paths + ["sites/yorokobu/content/themes.json"]), sorted(paths))
        ids = {"asin": {asin}, "code": {code}, "name": {"テストの架空の商品の名前"}}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.py").write_text(f"# {asin} {code} テストの架空の商品の名前", encoding="utf-8")
            (Path(d) / "b.py").write_text("nothing here", encoding="utf-8")
            self.assertEqual(privatecontent.leak_hits(["a.py", "b.py"], ids, Path(d)), {"a.py": {"asin": 1, "code": 1, "name": 1}})

    def test_no_new_mall_data_files(self):
        files = tracked()
        bad = mall_hits(files)
        new = {p: n for p, n in bad.items() if p not in KNOWN_PENDING}
        self.assertEqual(new, {}, "mall product data is tracked in the PUBLIC repository (owner rule, see 副業/CLAUDE.md): keep it in the server's private folder: " + str(new))

    def test_pending_list_only_shrinks(self):
        files = set(tracked())
        bad = mall_hits(files)
        stale = sorted(p for p in KNOWN_PENDING if p not in bad)
        self.assertEqual(stale, [], "these files are clean or gone now: remove them from KNOWN_PENDING in tests/test_no_mall_data_in_git.py: " + str(stale))

    def test_no_secrets_in_tracked_files(self):
        hits = []
        for p in tracked():
            if p.startswith("tests/") or p.endswith((".png", ".webp", ".jpg", ".jpeg", ".gif", ".ico", ".zip", ".woff2", ".p7m")):
                continue
            if SECRET.search(read(p)):
                hits.append(p)
        self.assertEqual(hits, [], "secret-like text is tracked in the PUBLIC repository: " + str(hits))

    def test_the_check_detects_a_leak(self):
        """negative test: the patterns must flag what they are meant to flag"""
        sample = '{"a":"https://item.rakuten.co.jp/shopx/item1/","b":"https://item.rakuten.co.jp/shopy/item2/","c":"https://thumbnail.image.rakuten.co.jp/@0_mall/s/a.jpg"}'
        self.assertGreaterEqual(len(MALL.findall(sample)), 3)
        self.assertTrue(SECRET.search("-----BEGIN OPENSSH PRIVATE KEY-----"))
        self.assertTrue(SECRET.search('applicationId = "1012345678901234567"'))
        self.assertFalse(SECRET.search("the password is changed"))


if __name__ == "__main__":
    unittest.main()
