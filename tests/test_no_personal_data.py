"""Owner order 2026-11-30: no personal data in the repository. This test fails the build (and so the deploy) when a tracked file holds it.
It is the server-side layer; the same rules also run before commit, before push and in the publish script on the owner's PC."""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "personal mail address": r"(?i)[a-z0-9._%+\-]{2,}@(?:gmail|googlemail|yahoo|ymail|icloud|outlook|hotmail|docomo|ezweb|softbank)(?:\.ne|\.co)?(?:\.[a-z]{2,3})",
    "windows user folder": r"(?i)[A-Z]:[\\/]{1,2}Users[\\/]{1,2}(?!USER\b|Public\b|<)[A-Za-z0-9_.\-]+",
    "rental server name": r"\bsv\d{3,5}\.xserver\.jp\b",
    "mobile phone number": r"(?<![0-9\-])0[789]0-(?!0000|1234|1111|XXXX)\d{4}-(?!0000|5678|1111|XXXX)\d{4}(?![0-9\-])",
    "private key": r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----\s*(?:\\n)?[A-Za-z0-9+/=]{20,}",
    "access token": r"\b(?:ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{30,}|\bAKIA[0-9A-Z]{16}\b|\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{32,}",
}
RX = {k: re.compile(v) for k, v in PATTERNS.items()}
BAD_PATH = re.compile(r"(?i)(^|/)(\.env(\.[^/]*)?|id_rsa[^/]*|[^/]*\.(p7m|pfx|p12|ppk|kdbx|bundle)|[^/]*\.key)$|^data/inbox/(?!state\.json$)|(^|/)private/")
BINARY = (".png", ".webp", ".jpg", ".jpeg", ".gif", ".ico", ".zip", ".woff", ".woff2", ".pdf", ".mp4", ".ttf", ".otf")


def tracked():
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True).stdout.decode("utf-8", "replace")
    return [p for p in out.split("\0") if p]


def hits(path, text):
    found = [k for k, rx in RX.items() if rx.search(text)]
    if BAD_PATH.search(path):
        found.append("forbidden file")
    return found


class NoPersonalData(unittest.TestCase):
    def test_tracked_files_hold_no_personal_data(self):
        bad = {}
        for p in tracked():
            if p == "tests/test_no_personal_data.py" or "node_modules/" in p:
                continue
            text = ""
            if not p.lower().endswith(BINARY):
                try:
                    text = (ROOT / p).read_bytes().decode("utf-8", "replace")
                except OSError:
                    continue
            found = hits(p, text)
            if found:
                bad[p] = found
        self.assertEqual(bad, {}, "personal data would be in the repository (owner order 2026-11-30): " + str(bad))

    def test_the_check_detects_each_kind(self):
        sample = {
            "personal mail address": "someone.real" + "@" + "gmail.com",
            "windows user folder": "C:/" + "Users/abcdef/x",
            "rental server name": "sv1234" + ".xserver.jp",
            "mobile phone number": "080-4821" + "-9357",
            "private key": "-----BEGIN OPENSSH " + "PRIVATE KEY-----\n" + "QUJD" * 10,
            "access token": "ghp_" + "a1B2" * 9,
        }
        for kind, value in sample.items():
            self.assertIn(kind, hits("a.txt", value))
        for path in (".env", "data/inbox/a.p7m", "sites/x/private/a.md"):
            self.assertIn("forbidden file", hits(path, ""))
        self.assertEqual(hits("a.txt", "090-1234-5678 a@example.com C:/Users/USER/x"), [])


if __name__ == "__main__":
    unittest.main()
