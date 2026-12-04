"""Stage 2 of the ideal form: an article names an obtained code by its id, and the trusted side puts the code in at the end of the build.

An article (or any content of a builder) writes     {{ad:valuecommerce-jtb-tds}}     where the ad goes.  It never holds the code.
At the end of the build - sokuhou.sitekit.write_pages, adgate.guard_folder - every such mark is replaced by the code registered under that id in data/ad_code_texts.json,
character for character.  Then the same judge (adgate.judge) still checks the result against the hashes of data/ad_code_hashes.json, so a text that was altered, or a code
made for another site (the "sites" of its row), is refused: an id that is unknown, or registered for another site, is a build error; a mark that is left over is a gate problem.

    python -m sokuhou.adinject swap FILE... --site NAME [--write]    source files: verbatim registered codes -> marks (refuses a file where expand(swap(x)) != x: no visible change)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = re.compile(r"\{\{ad:([a-z0-9][a-z0-9-]{2,60})\}\}")
ANY_MARK = re.compile(r"\{\{\s*ad\s*:")


class InjectError(RuntimeError):
    pass


def registry(root: Path = ROOT) -> dict[str, dict]:
    """{id: {"code": text, "sites": [...], "sha256": ...}} - only ids that have BOTH a text and a hash row; a text without a registered hash is not usable."""
    import hashlib
    rows = {r["id"]: r for r in json.loads((root / "data" / "ad_code_hashes.json").read_text(encoding="utf-8"))["originals"]}
    tf = root / "data" / "ad_code_texts.json"
    texts = json.loads(tf.read_text(encoding="utf-8")).get("codes", {}) if tf.exists() else {}
    out = {}
    for ident, code in texts.items():
        r = rows.get(ident)
        if r and hashlib.sha256(code.encode("utf-8")).hexdigest() == r["sha256"]:
            out[ident] = {"code": code, "sites": r.get("sites"), "sha256": r["sha256"]}
    return out


def expand(text: str, site: str, reg: dict[str, dict] | None = None, page: str = "") -> str:
    if not ANY_MARK.search(text):
        return text
    reg = registry() if reg is None else reg

    def sub(m: re.Match) -> str:
        e = reg.get(m.group(1))
        if not e:
            raise InjectError(f"{page}: {{{{ad:{m.group(1)}}}}} - no registered code with this id (register it with sokuhou.adregister first)")
        if e["sites"] and site and site not in e["sites"]:
            raise InjectError(f"{page}: {{{{ad:{m.group(1)}}}}} is registered for {', '.join(e['sites'])}, not for {site}")
        return e["code"]
    return MARK.sub(sub, text)


def expand_pages(pages: dict, site: str, reg: dict | None = None) -> dict:
    """The build stage: {path: str | bytes} -> the same with every mark replaced.  A file with no mark is returned as it is (the same object)."""
    out = {}
    for path, body in pages.items():
        if isinstance(body, (bytes, bytearray)):
            if b"{{" not in body or Path(str(path)).suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".pdf", ".zip", ".woff", ".woff2"}:
                out[path] = body
                continue
            text = bytes(body).decode("utf-8", "replace")
            new = expand(text, site, reg, str(path))
            out[path] = body if new == text else new.encode("utf-8")
        else:
            out[path] = expand(body, site, reg, str(path))
    return out


def expand_folder(root: Path, site: str, reg: dict | None = None) -> int:
    """The end of a builder that writes its own files: replace the marks in the written folder.  Returns the number of files changed."""
    reg = registry() if reg is None else reg
    n = 0
    for f in sorted(Path(root).rglob("*")):
        if not f.is_file() or f.suffix.lower() not in {".html", ".htm", ".json", ".js", ".xml", ".txt", ".php"}:
            continue
        raw = f.read_bytes()
        if b"{{" not in raw:
            continue
        text = raw.decode("utf-8", "replace")
        new = expand(text, site, reg, f.relative_to(root).as_posix())
        if new != text:
            f.write_bytes(new.encode("utf-8"))
            n += 1
    return n


def leftovers(text: str) -> list[int]:
    """The places of a mark that was not replaced (a typo such as {{ ad:x }} too): they would be shown to readers as they are."""
    return [m.start() for m in ANY_MARK.finditer(text)]


def swap(text: str, site: str, reg: dict | None = None) -> str:
    """Source -> marks, for the codes that are in the register character for character.  Refuses unless expanding the result gives the source back."""
    reg = registry() if reg is None else reg
    new = text
    for ident, e in sorted(reg.items(), key=lambda kv: -len(kv[1]["code"])):
        if e["code"] in new and (not e["sites"] or site in e["sites"]):
            new = new.replace(e["code"], "{{ad:%s}}" % ident)
    if expand(new, site, reg) != text:
        raise InjectError("the swap would change the page: refused")
    return new


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sokuhou.adinject")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("swap")
    p.add_argument("files", nargs="+")
    p.add_argument("--site", required=True)
    p.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    changed = 0
    for f in map(Path, a.files):
        text = f.read_bytes().decode("utf-8")
        new = swap(text, a.site)
        if new != text:
            changed += 1
            print(f"{f}: {text.count('{{ad:') and 'has marks and ' or ''}{len(MARK.findall(new))} mark(s)")
            if a.write:
                f.write_bytes(new.encode("utf-8"))
    print(f"{changed} file(s) {'rewritten' if a.write else 'would change (dry run; --write to apply)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
