"""Rakuten text links exactly as the Rakuten Affiliate screen issued them (owner 2026-12-01: "the same code that can be obtained from the Rakuten affiliate site;
do not change the code on your own judgement").

Obtained per destination on the screen 「URLからリンクを作成」 (link type テキストのみ, no measurement ID).  The ONLY part a site may change is the text between ">" and
"</a>" (guideline 2025/6/26), and it must say what the destination is.  So a page prints: the opening tag as issued + the site's words + "</a>".  Nothing is added to
or removed from the tag; looks come from the surrounding element (CSS).  No address is ever put together here or in a site: a destination without an issued code is an
error (NoCode) and the build fails.

data/rakuten_link_codes.json   what the sites print: {destination: [opening tag, when obtained]}, and "enforced": the sites that are fully moved to these codes.
The full codes as generated (with the screen's default text) are kept privately: sokuhou-sites/data/ad_originals/rakuten_links.json.

  python -m sokuhou.rakutenlinks save BATCH.json     record codes obtained on the screen (checked against the hash of the screen's codes)
  python -m sokuhou.rakutenlinks check FOLDER_OR_FILE ...                            every Rakuten link of a build is an issued code
  python -m sokuhou.rakutenlinks live --base URL                                     the same on the published pages (home + sitemap)
"""
from __future__ import annotations

import argparse
import hashlib
import html as _html
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, unquote, urljoin

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data" / "rakuten_link_codes.json"
PRIVATE = ROOT.parent / "sokuhou-sites" / "data" / "ad_originals" / "rakuten_links.json"
SEARCH = "https://search.rakuten.co.jp/search/mall/"
UT = "eyJwYWdlIjoidXJsIiwidHlwZSI6InRleHQiLCJjb2wiOjF9"      # what the screen writes for page "url", type "text"; checked by hash when a batch is saved
TRACE = re.compile(r"hb\.afl\.rakuten\.co\.jp(?:/|%2F)(?:hgc|ichiba|hsc)")
_URLISH = re.compile(r"^(https?://|www\.)\S*$|^[A-Za-z0-9.-]+\.(co\.jp|com|jp|net)(/\S*)?$", re.I)
_PRICE = re.compile(r"[0-9０-９][0-9０-９,，]*\s*円|[¥￥]")


class NoCode(KeyError):
    """No code obtained from the Rakuten screen is on record for this destination: obtain it, never build the address."""


_cache: dict[Path, tuple[float, dict]] = {}


def load(path: Path | None = None) -> dict:
    path = path or REGISTER
    stamp = path.stat().st_mtime
    if path not in _cache or _cache[path][0] != stamp:
        _cache[path] = (stamp, json.loads(path.read_text(encoding="utf-8")))
    return _cache[path][1]


def search_url(keyword: str) -> str:
    """The search-result page of a word: the DESTINATION a code is obtained for (not an affiliate link)."""
    return SEARCH + quote(keyword, safe="") + "/"


def keyword_of(target: str) -> str:
    """The word of a search-result destination ("" for another page)."""
    m = re.match(r"https://search\.rakuten\.co\.jp/search/mall/([^/?#]+)/?", target)
    return unquote(m.group(1)).replace("+", " ") if m else ""


def has(target: str) -> bool:
    return target in load()["links"]


def open_tag(target: str) -> str:
    row = load()["links"].get(target)
    if not row:
        raise NoCode(f"no issued Rakuten code is on record for {target} (obtain it on the screen URLからリンクを作成, then: python -m sokuhou.rakutenlinks save)")
    return row[0]


def search_text(keyword: str) -> str:
    return f"楽天市場の「{keyword}」の検索結果"


def text_problem(text: str, target: str) -> str:
    """Why these words may not be the text of a link to this destination ("" when they may)."""
    words = _html.unescape(text).strip()
    if not words:
        return "the link has no words"
    if "<" in words or ">" in words:
        return "markup inside the link (only the words may change)"
    if _URLISH.match(words):
        return "the link text is an address"
    kw = keyword_of(target)
    if kw:
        if "楽天" not in words or "検索" not in words or kw not in words:
            return f"a search link must say the word searched ({kw}) and that it is a Rakuten search result"
        words = words.replace(kw, "")
    if _PRICE.search(words):
        return "a price in the link text"
    if re.fullmatch(r"楽天(市場)?の?(ページ|サイト)?(で|を)?(チェック|見る|探す|はこちら)する?", words):
        return "the link text does not say what the destination is"
    return ""


def anchor(target: str, text: str) -> str:
    """The issued code of `target` with the site's words in it."""
    shown = _html.escape(text, quote=False)
    bad = text_problem(shown, target)
    if bad:
        raise ValueError(f"{bad}: {text!r} -> {target}")
    return open_tag(target) + shown + "</a>"


def search_anchor(keyword: str, text: str | None = None) -> str:
    return anchor(search_url(keyword), text or search_text(keyword))


def problems(page: str, links: dict | None = None) -> list[str]:
    """The Rakuten affiliate addresses of a page that are not an issued code with proper words (an empty list: all are)."""
    links = load()["links"] if links is None else links
    tags = {row[0]: target for target, row in links.items()}
    text = page.replace("\r\n", "\n")
    out: list[str] = []
    good: list[tuple[int, int]] = []
    for m in re.finditer(r'<a href="https://hb\.afl\.rakuten\.co\.jp/[^>]*>', text):
        target = tags.get(m.group(0))
        if target is None:
            continue
        end = text.find("</a>", m.end())
        if end < 0:
            continue
        bad = text_problem(text[m.end():end], target)
        good.append((m.start(), m.end()))
        if bad:
            out.append(f"{bad}: {target}")
    for m in TRACE.finditer(text):
        if not any(a <= m.start() < b for a, b in good):
            around = re.sub(r"[0-9a-f]{8}(\.[0-9a-f]{8}){3}", "<ID>", text[max(0, m.start() - 10):m.start() + 120])
            out.append(f"not an issued code: ...{around}")
    return out


# ------------------------------------------------------------------ recording what the screen issued
def issued_code(affiliate_id: str, target: str, ut: str = UT) -> str:
    """The code the screen shows for a destination, rebuilt ONLY to be compared with the hash of what the screen showed (never printed on a page from here)."""
    enc = quote(target, safe="!*'()")
    return (f'<a href="https://hb.afl.rakuten.co.jp/hgc/{affiliate_id}/?pc={enc}&link_type=text&ut={ut}" target="_blank" rel="nofollow sponsored noopener" '
            f'style="word-wrap:break-word;">{target}</a>')


def screen_affiliate_id() -> str:
    """The ID the affiliate screen writes into its codes: the same one as in the motion widget code the screen's tool issued (sokuhou/rakutenwidget.py)."""
    from sokuhou.rakutenwidget import CODE
    return re.search(r'rakuten_affiliateId="([0-9a-f.]+)"', CODE).group(1)


def save(batch: dict, affiliate_id: str, register: Path | None = None, private: Path | None = None) -> int:
    """batch: {"targets": [...], "hash": sha256 of the concatenated sha256 of each screen code, "t0": ISO time of the first, "off": "seconds ..."}."""
    register, private = register or REGISTER, private or PRIVATE
    targets = batch["targets"]
    codes = [issued_code(affiliate_id, t) for t in targets]
    joined = "".join(hashlib.sha256(c.encode("utf-8")).hexdigest() for c in codes)
    if hashlib.sha256(joined.encode("ascii")).hexdigest() != batch["hash"].replace(" ", "").lower():
        raise ValueError("these are not the codes the screen showed (the hash differs): nothing was saved")
    offs = [int(x) for x in str(batch["off"]).split()]
    if len(offs) != len(targets):
        raise ValueError("one time is needed for each destination")
    t0 = datetime.fromisoformat(batch["t0"].replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=9)))
    pub = json.loads(register.read_text(encoding="utf-8")) if register.exists() else {"enforced": [], "links": {}}
    private.parent.mkdir(parents=True, exist_ok=True)
    own = json.loads(private.read_text(encoding="utf-8")) if private.exists() else {"_about": "PRIVATE. Rakuten codes exactly as generated on the screen (URLからリンクを作成, テキストのみ, no measurement ID). Never commit.", "originals": []}
    rows = {r["target"]: r for r in own["originals"]}
    for t, code, off in zip(targets, codes, offs):
        at = (t0 + timedelta(seconds=off)).isoformat(timespec="seconds")
        rows[t] = {"id": "rakuten-url-" + hashlib.sha256(t.encode("utf-8")).hexdigest()[:12], "asp": "rakuten", "target": t, "code": code,
                   "obtained": at, "source": "Rakuten Affiliate screen URLからリンクを作成 (type text), shown code matched by SHA-256"}
        pub["links"][t] = [code[:code.index(">") + 1], at]
    own["originals"] = sorted(rows.values(), key=lambda r: r["target"])
    private.write_text(json.dumps(own, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    write_register(pub, register)
    return len(targets)


def write_register(pub: dict, register: Path | None = None) -> None:
    register = register or REGISTER
    body = ",\n".join(f"  {json.dumps(t, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}" for t, v in sorted(pub["links"].items()))
    register.write_text('{\n "_about": "Rakuten text links as issued by the affiliate screen: destination -> [opening tag as issued, when]. Only the words after the tag may be written '
                        '(sokuhou/rakutenlinks.py). Never edit by hand.",\n'
                        f' "enforced": {json.dumps(sorted(pub["enforced"]))},\n "links": {{\n{body}\n }}\n}}\n', encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ checking a build or the published pages
def check_paths(paths: list[Path]) -> tuple[list[str], int]:
    out, found = [], 0
    for root in paths:
        files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in (".html", ".js", ".json", ".xml", ".php", ".txt", ".css"))
        for f in files:
            text = f.read_text(encoding="utf-8", errors="replace")
            found += len(TRACE.findall(text))
            out += [f"{f.name if root.is_file() else f.relative_to(root).as_posix()}: {p}" for p in problems(text)]
    return out, found


def check_live(base: str, fetch=None) -> tuple[list[str], dict]:
    from urllib.request import Request, urlopen

    def get(url: str) -> str:
        with urlopen(Request(url, headers={"User-Agent": "sokuhou-linkcheck/1.0", "Cache-Control": "no-cache"}), timeout=40) as r:
            return r.read().decode("utf-8", errors="replace")

    fetch = fetch or get
    base = base.rstrip("/") + "/"
    urls = [base] + [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", fetch(urljoin(base, "sitemap.xml"))) if u.startswith(base)]
    seen_js: set[str] = set()
    out: list[str] = []
    info = {"pages": 0, "scripts": 0, "links": 0, "pages_with_links": 0, "failed": 0, "targets": set()}
    queue = list(dict.fromkeys(urls))
    tags = {row[0]: t for t, row in load()["links"].items()}
    for url in queue:
        try:
            text = fetch(url)
        except Exception as e:  # noqa: BLE001
            info["failed"] += 1
            out.append(f"{url}: could not be read ({type(e).__name__})")
            continue
        info["scripts" if url.split("?")[0].endswith(".js") else "pages"] += 1
        hits = len(TRACE.findall(text))
        info["links"] += hits
        info["pages_with_links"] += bool(hits)
        info["targets"] |= {t for tag, t in tags.items() if tag in text}
        out += [f"{url}: {p}" for p in problems(text)]
        modules = re.findall(r"""(?:from|import)\s*\(?\s*['"](\.{1,2}/[^'"]+\.js)['"]""", text) if url.split("?")[0].endswith(".js") else []      # an ES module's own imports
        for src in re.findall(r'<script[^>]+src="([^"]+)"', text) + modules:
            full = urljoin(url, src)
            if full.startswith(base) and full not in seen_js:
                seen_js.add(full)
                queue.append(full)
    info["targets"] = len(info["targets"])
    return out, info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sokuhou.rakutenlinks")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("save")
    s.add_argument("batch")
    c = sub.add_parser("check")
    c.add_argument("paths", nargs="+")
    lv = sub.add_parser("live")
    lv.add_argument("--base", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "save":
        ident = screen_affiliate_id()
        print(f"{save(json.loads(Path(a.batch).read_text(encoding='utf-8')), ident)} code(s) saved")
        return 0
    if a.cmd == "check":
        bad, found = check_paths([Path(p) for p in a.paths])
        info = f"rakuten addresses={found}"
    else:
        bad, i = check_live(a.base)
        info = " ".join(f"{k}={v}" for k, v in i.items())
    for line in bad[:40]:
        print(line)
    print(f"RAKUTENLINKS {info} refused={len(bad)}")
    return 11 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
