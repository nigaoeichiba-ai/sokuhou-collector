"""CODEOWNERS (D52): the owner's review is what keeps a branch that is not pr/data-* from changing the gate (the data guard only judges pr/data-*).
A file of adgate.PROTECTED, the deploy-deciding files, the CODEOWNERS file itself and this test must be listed; a folder rule must cover the workflows."""
import unittest
from pathlib import Path

from sokuhou import adgate

ROOT = Path(__file__).resolve().parents[1]
OWNER = "@nigaoeichiba-ai"


def rules(text):
    out = {}
    for ln in text.splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            parts = ln.split()
            out[parts[0].lstrip("/")] = parts[1:]
    return out


class CodeOwners(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
        self.rules = rules(self.text)

    def covered(self, path, rules_=None):
        rules_ = self.rules if rules_ is None else rules_
        for pat, owners in rules_.items():
            if OWNER in owners and (path == pat or (pat.endswith("/") and path.startswith(pat))):
                return True
        return False

    def test_every_protected_file_has_the_owner(self):
        for f in adgate.PROTECTED:
            self.assertTrue(self.covered(f), f)

    def test_the_codeowners_file_and_this_test_are_owned_too(self):
        for f in (".github/CODEOWNERS", "tests/test_codeowners.py", ".github/workflows/merge-and-deploy.yml", ".github/workflows/pr-check.yml"):
            self.assertTrue(self.covered(f), f)
        self.assertIn(".github/CODEOWNERS", self.rules)       # named on its own line, not only through the folder

    def test_the_files_that_decide_deploys_and_data_branches_are_owned(self):
        for f in ("sokuhou/deployonly.py", "sokuhou/deployplan.py", "tests/test_deployonly.py", "data/sites.json", "data/ad_code_texts.json", "data/linkage/baseline_x.json"):
            self.assertTrue(self.covered(f), f)

    def test_an_ordinary_site_file_is_not_owned(self):
        for f in ("sites/kuma/content/a.json", "data/kuma_x.json"):
            self.assertFalse(self.covered(f), f)

    def test_a_missing_line_is_detected(self):
        trimmed = dict(self.rules)
        trimmed.pop("sokuhou/adgate.py")
        self.assertFalse(self.covered("sokuhou/adgate.py", trimmed))
        trimmed.pop(".github/")
        self.assertFalse(self.covered(".github/workflows/daily.yml", trimmed))


if __name__ == "__main__":
    unittest.main()
