"""Writes renewal/template/dist/rakuten-codes.js: the Rakuten links the template prints (in the browser and in the static pages), one for each search word of
affiliate.js.  Each link is the code the Rakuten Affiliate screen issued, as it is; only the words are ours (sokuhou/rakutenlinks.py).  A word without an issued code
stops this script (obtain the code first).  The test tests/test_shiken_renewal.py compares the file with what this script makes.

    python sites/shiken/tools/rakuten_codes.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
ROOT = SITE.parents[1]
sys.path.insert(0, str(ROOT))
from sokuhou import rakutenlinks  # noqa: E402

DIST = SITE / "renewal" / "template" / "dist"
OUT = DIST / "rakuten-codes.js"


# words whose code the screen issued for the address with "+" between the words (the form the desk typed), not the %20 form
PLUS = {"応用情報技術者 参考書", "数学検定 問題集"}


def link(word: str) -> str:
    if word in PLUS:
        return rakutenlinks.anchor(rakutenlinks.SEARCH + word.replace(" ", "+") + "/", rakutenlinks.search_text(word))
    return rakutenlinks.search_anchor(word)


def words() -> list[str]:
    source = (DIST / "affiliate.js").read_text(encoding="utf-8")
    return list(dict.fromkeys(re.findall(r"(?:word|also):'([^']+)'", source)))


def quoted(text: str) -> str:
    """A JavaScript string that holds the text as it is (no escape), so the published script shows the code character for character."""
    if any(c in text for c in ("'", "\\", "\n", "\r")):
        raise ValueError(f"this text cannot be written without escaping: {text!r}")
    return f"'{text}'"


def module() -> str:
    rows = ",\n".join(f" {quoted(w)}:{quoted(link(w))}" for w in words())
    return ("// Made by sites/shiken/tools/rakuten_codes.py from data/rakuten_link_codes.json: the codes as the Rakuten Affiliate screen issued them.  Never edit by hand.\n"
            f"export const RAKUTEN_LINKS={{\n{rows}\n}};\n")


if __name__ == "__main__":
    OUT.write_text(module(), encoding="utf-8", newline="\n")
    print(f"{len(words())} links written to {OUT}")
