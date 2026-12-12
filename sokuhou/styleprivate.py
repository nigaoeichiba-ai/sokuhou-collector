"""Which style-dictionary lines quote text that exists only in yorokobu's private content files.

2026-12-12: the split between the public and the private dictionary looked only at product names and codes, so headings and descriptions
taken from the private daily / feature files went into the PUBLIC data/style/rewrites/yorokobu.json.  A line is private when its wording is
found in the private content and nowhere in the tracked (public) files.

Used by styleloop.save_rewrites (where a new line goes), `sites.yorokobu.privatecontent leaks`, and sokuhou-sites/tools/private_leak_check.py
(publish.ps1: the lines a push would add).  Values are never printed: counts only.

    python -m sokuhou.styleprivate check   # the dictionary in this work folder
    python -m sokuhou.styleprivate added   # the added lines of the dictionary on stdin (the push gate)
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

from sites.yorokobu import privatecontent as pc

DICTIONARY = "data/style/rewrites/yorokobu.json"
WHOLE_MIN = 8          # a whole line this long, found only in the private content
PART_MIN = 12          # a sentence of a line, or a private value inside a line (a template's words around it)
SPLIT = re.compile(r"[。！？!?]|\s\|\s")
SUFFIX = " | よろこぶプレゼント"
BINARY = (".png", ".webp", ".jpg", ".jpeg", ".gif", ".ico", ".zip", ".woff", ".woff2", ".p7m", ".pdf", ".mp4", ".gz")
_PUBLIC: dict = {}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)


def _file_strings(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    if path.suffix == ".json":
        try:
            return [norm(s) for s in _strings(json.loads(text))]
        except ValueError:
            pass
    return [norm(text)]


def private_values() -> list[str]:
    """Every text of the private content: the master and the drafts of this work folder."""
    bases = [pc.CONTENT] + ([pc.master_dir() / "content"] if pc.has_master() else [])
    out = set()
    for base in bases:
        for p in pc.files_in(base).values():
            out.update(s for s in _file_strings(p) if not s.startswith(("http://", "https://")))
    return sorted(out)


def public_text() -> str:
    """The text of the tracked files that are public anyway (the dictionaries and the tests do not count)."""
    key = str(pc.ROOT)
    if key not in _PUBLIC:
        parts = []
        for rel in pc.tracked():
            if rel.startswith(("data/style/", "tests/")) or rel.lower().endswith(BINARY) or pc.PRIVATE_PATH.match(rel):
                continue
            parts.extend(_file_strings(pc.ROOT / rel))
        _PUBLIC[key] = "\0".join(parts)
    return _PUBLIC[key]


class Index:
    def __init__(self, values: list[str], public: str):
        self.public = public
        self.private = "\0".join(values)
        self.values = [v for v in values if len(v) >= PART_MIN]
        self._seen: dict = {}

    def _in_public(self, s: str) -> bool:
        if s not in self._seen:                        # the public text is large: each string is searched once
            self._seen[s] = s in self.public
        return self._seen[s]

    def private_only(self, text: str) -> bool:
        t = norm(text).removesuffix(SUFFIX)
        if len(t) >= WHOLE_MIN and t in self.private and not self._in_public(t):
            return True
        if any(len(s) >= PART_MIN and s in self.private and not self._in_public(s) for s in (p.strip() for p in SPLIT.split(t))):
            return True
        return any(v in t and not self._in_public(v) for v in self.values)


def load_index() -> Index | None:
    """None where there is no private content to compare with (a test job, a machine without the master)."""
    values = private_values()
    return Index(values, public_text()) if values else None


def quoting(entries: list[dict], index: Index) -> list[dict]:
    return [e for e in entries if any(index.private_only(e[k]) for k in ("from", "to", "prev") if isinstance(e.get(k), str))]


ADDED = re.compile(r'"(?:from|to|prev)"\s*:\s*("(?:[^"\\]|\\.)*")')


def added_texts(patch_text: str) -> list[str]:
    out = []
    for m in ADDED.finditer(patch_text):
        try:
            out.append(json.loads(m.group(1)))
        except ValueError:
            continue
    return out


def main(argv: list[str] | None = None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else ""
    if cmd not in ("check", "added"):
        print(__doc__)
        return 2
    index = load_index()
    if index is None:
        print("styleprivate: cannot run: no private content to compare with")
        return 2
    if cmd == "check":
        f = pc.ROOT / DICTIONARY
        n = len(quoting(json.loads(f.read_text(encoding="utf-8")).get("entries", []), index))
    else:
        n = sum(1 for t in added_texts(sys.stdin.buffer.read().decode("utf-8", "replace")) if index.private_only(t))
    print(f"styleprivate: {n} text(s) of the public dictionary are found only in the private content")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
