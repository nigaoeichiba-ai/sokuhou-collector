"""The affiliate-link gate (owner 2026-12-01 / 12-02): an affiliate link is published only in the form the programme's own tool gave.  Nothing is added, removed, reordered
or reworded.  It is ONE judge (judge()) used at three stages, so that what stops a build is exactly what stops an upload and what is looked for on the live site:

  build      the builders call assert_build() before a page is written                                                       (a link that is not allowed cannot be made)
  upload     publish.ps1 (precheck) and deploy.yml (release), for every site, before anything is sent to the server              (a push or a deploy is refused)
  after      deploy.yml (live: a difference puts the previous version back), postcheck (per page) and ad-patrol.yml (every site every day)

What is a verbatim original is decided by the registers of the modules that hold the obtained codes - nothing is written twice:
  sokuhou/adcodes.py       A8 / AccessTrade / ValueCommerce codes  (data/ad_code_hashes.json: hashes only)
  sokuhou/rakutenlinks.py  Rakuten text links as the affiliate screen issued them, with only their words free  (data/rakuten_link_codes.json)
  sokuhou/rakutenwidget.py the Rakuten widget codes
and by what the programmes' own records allow: a ValueCommerce MyLink of Yahoo! Shopping, and an Amazon product address in the form of Amazon's help
(/dp/<ASIN>/ref=nosim?tag=<id>, the id being a site's own configured one).
Two kinds are UNDECIDED and only COUNTED, never stopped, until the owner decides: an Amazon search address (/s?k=<words>&tag=<id>) or an Amazon page address with only
the tag added (a campaign or service page) - the help names no such form (owner decision D45); and a ValueCommerce ad space with no obtained original (D46).
Anything else that traces back to an affiliate programme (an address, a tracking id, a widget, a script that builds one) is a problem: a code that is not an original,
a link with one attribute more or less, another order, other words, no counting picture, an address a site built itself, a kind nobody registered.

Which sites it stops.  Every site of data/sites.json - a new site is covered by being added there - except the names in data/ad_gate_sites.json "pending", a list that can only
SHRINK (no name may appear in it that some earlier version of the file did not have).  A pending site is never stopped; its violations are counted at every deploy.

  python -m sokuhou.adgate release FOLDER --site NAME     deploy.yml: the built folder
  python -m sokuhou.adgate live --base URL --site NAME    the real pages (after a deploy: --enforced-only; the daily patrol: all)
  python -m sokuhou.adgate precheck [--site NAME]         publish.ps1: build the enforced sites these commits touch, and check them
  python -m sokuhou.adgate post FILE_OR_FOLDER --site N   the texts of social-media posts
  python -m sokuhou.adgate seal [--expect HASH --site N]  the hash of the gate's own files against the repository variable ADGATE_SEAL
Exit codes: 0 ok / 11 problems / 2 the gate could not check (also a stop).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from fnmatch import fnmatch
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parents[1]
LIST = "data/ad_gate_sites.json"
STOP, BROKEN = 11, 2
# the files of the gate itself and of its registers: their combined hash must equal the repository variable ADGATE_SEAL once the owner has set it
PROTECTED = ("sokuhou/adgate.py", LIST, "sokuhou/adcodes.py", "data/ad_code_hashes.json", "sokuhou/rakutenlinks.py", "data/rakuten_link_codes.json", "sokuhou/rakutenwidget.py", "sokuhou/adregister.py", "sokuhou/adinject.py",
             "tests/test_adgate.py", ".github/workflows/deploy.yml", ".github/workflows/ad-patrol.yml", ".github/workflows/atomou-social.yml")
BINARY = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".ico", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".pdf", ".zip", ".gz", ".mp4", ".webm", ".mp3", ".wav"}

TRACES: tuple[tuple[str, re.Pattern], ...] = tuple((k, re.compile(p, re.I)) for k, p in (
    ("a8", r"px\.a8\.net|rpx\.a8\.net|www\d*\.a8\.net|a8mat="),
    ("accesstrade", r"h\.accesstrade\.net|accesstrade\.net/sp/"),
    ("valuecommerce", r"(?:ck|ad)\.jp\.ap\.valuecommerce\.com|(?:aml|dalb|dalc)\.valuecommerce\.com|vc_url="),
    ("rakuten", r"hbb?\.afl\.rakuten\.co\.jp|xml\.affiliate\.rakuten\.co\.jp|a\.r10\.to|rakuten_affiliate|rafcid=|(?<![0-9a-z.])[0-9a-f]{8}\.[0-9a-f]{8}\.[0-9a-f]{8}\.[0-9a-f]{8}(?![0-9a-z])"),
    ("amazon", r"amazonmacs-\d+|amzn\.(?:to|asia)/|[?&;]tag=[a-z0-9_-]+-22(?![0-9])"),
    ("other", r"(?:af|i)\.moshimo\.com|t\.afi-b\.com|(?:click|ad)\.linksynergy\.com|t\.felmat\.net|rentracks\.jp/adx|link-a\.net/|ad2\.trafficgate\.net"),
))
TAG_RE = re.compile(r"<([a-zA-Z][a-zA-Z0-9]*)\b((?:[^<>\"']|\"[^\"]*\"|'[^']*')*)>")
AMAZON_DP = re.compile(r"^https://www\.amazon\.co\.jp/dp/[A-Z0-9]{10}/ref=nosim\?tag=(?P<tag>[a-z0-9-]+)$")
AMAZON_PAGE = re.compile(r"^https://www\.amazon\.co\.jp/(?!dp/|gp/product/)[A-Za-z0-9/_.-]*\?tag=(?P<tag>[a-z0-9-]+)$")      # a page of Amazon with only the tag added (D45: undecided)
AMAZON_SEARCH = re.compile(r"^https://www\.amazon\.co\.jp/s\?k=[A-Za-z0-9%._~+/-]+&tag=(?P<tag>[a-z0-9-]+)$")


def traces(text: str) -> list[tuple[int, str]]:
    return sorted({(m.start(), kind) for kind, rx in TRACES for m in rx.finditer(text)})


def _lf(text: str) -> str:
    return text.replace("\r\n", "\n")


@dataclass
class Ctx:
    """What the judge compares with.  Ctx.load() reads the real registers; a test passes made-up ones."""
    ads: list[dict] = field(default_factory=list)            # sokuhou.adcodes rows
    tags: dict[str, str] = field(default_factory=dict)        # a Rakuten opening tag as issued -> its destination
    widgets: tuple[str, ...] = ()
    amazon_ids: frozenset[str] = frozenset()
    undecided: list[str] = field(default_factory=list)      # Amazon search / page addresses with the tag: counted, not stopped (owner decision D45)
    held: list[str] = field(default_factory=list)            # ValueCommerce ads whose ad space has no obtained original: held, not judged (owner decision D46; sokuhou/adcodes.py HELD)
    yahoo_direct: list[str] = field(default_factory=list)   # <a href> straight to Yahoo! Shopping / LOHACO / PayPay Mall, not through a ValueCommerce address: SHADOW, counted only (owner decision 2026-12-23)
    spaces: frozenset[str] = frozenset()
    site: str = ""                                            # the site being judged (only yorokobu may carry a link the Rakuten API gave)
    api: frozenset[str] = frozenset()                         # yorokobu only: the affiliateUrl values of its private data, as the API gave them

    def with_site(self, site: str) -> "Ctx":
        """The same register, for one site.  yorokobu (owner 2026-12-01: "use the URL the API gives as it is"; the other sites are not registered for the API) also accepts a Rakuten
        link that is, character for character, an affiliateUrl of its private data; the gate refuses all of them when that data cannot be read."""
        if site != "yorokobu":
            return replace(self, site=site, api=frozenset())
        return replace(self, site=site, api=self.api or api_urls())

    def __post_init__(self):
        if not self.spaces:                 # the ad spaces that have an obtained original (only the other ValueCommerce ad spaces are held)
            self.spaces = frozenset(r["space_sha256"] for r in self.ads if r.get("space_sha256"))

    @classmethod
    def load(cls) -> "Ctx":
        from sokuhou import adcodes, rakutenlinks, rakutenwidget
        ids = set()
        for f in (ROOT / "sites").glob("*/config.json"):
            try:
                v = json.loads(f.read_text(encoding="utf-8")).get("amazon_tracking_id")
            except (OSError, ValueError):
                continue
            if v:
                ids.add(v)
        rows = adcodes.load()
        return cls(rows, {row[0]: target for target, row in rakutenlinks.load()["links"].items()}, tuple(rakutenwidget.CODES), frozenset(ids), [])


API_SITE = "yorokobu"
API_FILES = ("data/yorokobu_*.json", "out/yorokobu_items.json")       # the private data of the site (taken from the server's private folder; never in the repository)
API_HOST = "https://hb.afl.rakuten.co.jp/"
API_REQUIRED = ("data/yorokobu_items.json", "data/yorokobu_compare.json", "data/yorokobu_items_db.json")     # the private files whose affiliateUrl values yorokobu's pages are made from


def private_data_missing(root: Path = ROOT) -> list[str]:
    """The private yorokobu files that are not here.  Only the message depends on this (a stop for lack of data says so, instead of thousands of refused places); what is allowed is decided by judge() alone."""
    return [rel for rel in API_REQUIRED if not (root / rel).exists()]


def api_urls(root: Path = ROOT) -> frozenset[str]:
    """Every affiliateUrl the Rakuten API gave that yorokobu's private data holds (the keys "aff" / "affiliateUrl", any depth)."""
    found: set[str] = set()

    def walk(x) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("aff", "affiliateUrl") and isinstance(v, str) and v.startswith(API_HOST):
                    found.add(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for pattern in API_FILES:
        for f in root.glob(pattern):
            try:
                walk(json.loads(f.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
    return frozenset(found)


@dataclass(frozen=True)
class Problem:
    page: str
    line: int
    kind: str
    why: str


def _element(text: str, pos: int) -> tuple[int, int] | None:
    """The <a>...</a> (or the single tag) a trace sits in, as (start, end).  None: not inside markup (a script, data, a template)."""
    start = text.rfind("<", max(0, pos - 2000), pos)
    if start < 0:
        return None
    m = TAG_RE.match(text, start)
    if not m or m.end() <= pos:
        return None
    if m.group(1).lower() == "a":
        close = text.find("</a>", m.end())
        if 0 <= close - m.end() < 2000:
            return start, close + 4
    return start, m.end()


def _literal(text: str, pos: int) -> tuple[tuple[int, int], str] | None:
    """The whole quoted string (a script's or a data file's string literal, on one line) a trace sits in: ((start, end), its text).  None when there is none."""
    line_start = text.rfind("\n", 0, pos) + 1
    best = None
    for q in ('"', "'", "`"):
        left = text.rfind(q, line_start, pos)
        right = text.find(q, pos)
        if left >= 0 and right > left and "\n" not in text[pos:right] and (best is None or left > best[0]):
            best = (left, right)
    return ((best[0], best[1] + 1), text[best[0] + 1:best[1]]) if best else None


def _href(text: str, span: tuple[int, int]) -> str:
    seg = text[span[0]:span[1]].replace('\\"', '"').replace('\\/', "/")      # a link written inside a JSON string has escaped quotes
    m = re.search(r'href="([^"]+)"', seg)
    return m.group(1).replace("&amp;", "&") if m else ""


YAHOO_DIRECT_HOSTS = ("shopping.yahoo.co.jp", "lohaco.yahoo.co.jp", "paypaymall.yahoo.co.jp")
YAHOO_DIRECT_STOPS = False      # SHADOW (owner 2026-12-23): False = only counted and printed.  To stop a build on a direct link, set this to True (one place); do it only when every site counts 0.


def yahoo_direct_links(text: str) -> list[int]:
    """Line numbers of <a href> that go straight to Yahoo! Shopping / LOHACO / PayPay Mall (a link the programme cannot count).  A ValueCommerce address (ck./ad.jp.ap.valuecommerce.com)
    is not one, even when the shop address is inside it (vc_url=...): only the host of the href itself is looked at."""
    out = []
    for m in TAG_RE.finditer(text):
        if m.group(1).lower() != "a":
            continue
        h = re.search(r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)')""", m.group(2), re.I)
        if not h:
            continue
        href = (h.group(1) or h.group(2) or "").replace("&amp;", "&").strip()
        host = urlparse(("https:" + href) if href.startswith("//") else href).hostname or ""
        if any(host == d or host.endswith("." + d) for d in YAHOO_DIRECT_HOSTS):
            out.append(text.count("\n", 0, m.start()) + 1)
    return out


def judge(text: str, page: str, ctx: Ctx | None = None) -> tuple[list[Problem], int]:
    """(problems, number of accepted places) of one file."""
    from sokuhou import adcodes, rakutenlinks
    ctx = ctx or Ctx.load()
    text = _lf(text)
    direct = [Problem(page, n, "yahoo-direct", "a link straight to Yahoo! Shopping / LOHACO / PayPay Mall, not through the ValueCommerce address: no sale is counted") for n in yahoo_direct_links(text)]
    ctx.yahoo_direct += [f"{page}:{p.line}" for p in direct]
    from sokuhou import adinject
    marks = (direct if YAHOO_DIRECT_STOPS else []) + [Problem(page, text.count(chr(10), 0, i) + 1, "mark", "a {{ad:ID}} mark was not replaced by its registered code (a typo in the id, or the build did not insert it)") for i in adinject.leftovers(text)]
    found = traces(text)
    if not found:
        return marks, 0
    spans: list[tuple[int, int]] = []
    out: list[Problem] = []
    done: set = set()
    widget_lead = {w: min((p for p, _ in traces(w)), default=0) for w in ctx.widgets}

    def line(pos: int) -> int:
        return text.count("\n", 0, pos) + 1

    for pos, kind in found:
        if any(a <= pos < b for a, b in spans):
            continue
        # 1 an A8 / AccessTrade / ValueCommerce code that is an obtained original, character for character
        hit = next((r for r in ctx.ads if pos - r["lead"] >= 0 and pos - r["lead"] + r["len"] <= len(text)
                    and hashlib.sha256(text[pos - r["lead"]:pos - r["lead"] + r["len"]].encode("utf-8")).hexdigest() == r["sha256"]), None)
        if hit:
            spans.append((pos - hit["lead"], pos - hit["lead"] + hit["len"]))
            continue
        # 2 a Rakuten widget as the tool gave it
        w = next((w for w in ctx.widgets if pos - widget_lead[w] >= 0 and text.startswith(w, pos - widget_lead[w])), None)
        if w:
            spans.append((pos - widget_lead[w], pos - widget_lead[w] + len(w)))
            continue
        span = _element(text, pos)
        # 3 a Rakuten text link: the opening tag as the affiliate screen issued it, and only its words are the site's
        if span and kind == "rakuten":
            tag = TAG_RE.match(text, span[0])
            if tag and tag.group(0) in ctx.tags and text.startswith("</a>", span[1] - 4):
                bad = rakutenlinks.text_problem(text[tag.end():span[1] - 4], ctx.tags[tag.group(0)])
                spans.append(span)
                if bad:
                    out.append(Problem(page, line(pos), "rakuten", f"the words of an issued Rakuten link are not allowed ({bad.split(':')[0]})"))
                continue
        # 3b yorokobu only: a Rakuten link that is, character for character, an affiliateUrl the API gave (its private data)
        if span and kind == "rakuten" and ctx.site == API_SITE and text.startswith("<a", span[0]) and _href(text, span) in ctx.api:
            spans.append(span)
            continue
        # 4 a ValueCommerce MyLink of Yahoo! Shopping (the form the programme's tool makes)
        if span and kind == "valuecommerce" and adcodes.yahoo_formula(_href(text, span)):
            spans.append(span)
            continue
        # 4b its counting picture (the programme's 1x1 gifbanner of the same Yahoo! ad space), alone or after the link
        if span and kind == "valuecommerce" and text.startswith("<img", span[0]) and "gifbanner" in text[span[0]:span[1]] and adcodes.yahoo_formula(
                re.sub(r"^.*?src=[\"']([^\"']+).*$", r"\1", text[span[0]:span[1]], flags=re.S).replace("&amp;", "&")):
            spans.append(span)
            continue
        # 4c a ValueCommerce ad space with no obtained original is HELD (owner decision D46; sokuhou/adcodes.py): counted in ctx.held, not judged
        if span and kind == "valuecommerce":
            seg = text[span[0]:span[1]]
            space = adcodes._space(seg.replace("&amp;", "&"))
            if space and space not in ctx.spaces:
                ctx.held.append(f"{page}:{line(pos)}")
                spans.append(span)
                continue
        # 5b an Amazon address that is a COMPLETE string of a script or a data file, in an allowed form (a table of finished addresses; not one put together by the script)
        if kind == "amazon" and (span is None or not text.startswith("<a", span[0])):
            lit = _literal(text, pos)
            if lit:
                address = lit[1].replace("&amp;", "&").replace("\\u0026", "&").replace("\\/", "/").rstrip(chr(92))      # a string inside a JSON string ends with an escaped quote
                m = AMAZON_DP.match(address)
                u = AMAZON_SEARCH.match(address) or AMAZON_PAGE.match(address)
                if (m or u) and (m or u).group("tag") in ctx.amazon_ids:
                    spans.append(lit[0])
                    if not m:
                        ctx.undecided.append(f"{page}:{line(pos)}")
                    continue
        # 5 an Amazon address in the form of Amazon's help, with a site's own configured id
        if span and kind == "amazon":
            href = _href(text, span)
            m = AMAZON_DP.match(href)
            u = AMAZON_SEARCH.match(href) or AMAZON_PAGE.match(href)
            if (m or u) and (m or u).group("tag") in ctx.amazon_ids:
                spans.append(span)
                if not m:
                    ctx.undecided.append(f"{page}:{line(pos)}")
                continue
        unit = span[0] if span else ("line", line(pos))
        if unit in done:
            continue
        done.add(unit)
        why = {"a8": "an A8 code that is not an obtained original (an attribute, the order, the words, the counting picture or a value differs, or none was obtained)",
               "accesstrade": "an AccessTrade code that is not an obtained original",
               "valuecommerce": "a ValueCommerce code that is not an obtained original",
               "rakuten": "a Rakuten address or id that is not a code the affiliate screen issued, nor a widget code as obtained",
               "amazon": "an Amazon address that is not the product form of Amazon's help with the site's own id (/dp/<ASIN>/ref=nosim?tag=), nor a search / page address with only the tag (undecided, D45)",
               "other": "an affiliate programme nobody registered"}.get(kind, "an affiliate trace that is not allowed")
        if not span:
            why += "; it sits in a script, data or template line (a link put together by a script is refused)"
        out.append(Problem(page, line(pos), kind, why))
    return marks + out, len(spans)


def _ctx(ctx: Ctx | None, site: str | None) -> Ctx:
    ctx = ctx or Ctx.load()
    return ctx.with_site(site) if site else ctx


def check_dir(root: Path, ctx: Ctx | None = None, site: str | None = None) -> tuple[list[Problem], dict]:
    root = Path(root)
    ctx = _ctx(ctx, site)
    files = [p for p in sorted(root.rglob("*")) if p.is_file() and p.suffix.lower() not in BINARY]
    if not any(p.suffix.lower() in (".html", ".htm") for p in files):
        raise ValueError(f"no built page in {root}: nothing could be checked")
    problems: list[Problem] = []
    good = 0
    for f in files:
        p, n = judge(f.read_bytes().decode("utf-8", errors="replace"), f.relative_to(root).as_posix(), ctx)
        problems += p
        good += n
    return problems, {"files": len(files), "originals": good, "held": len(ctx.held), "undecided": len(ctx.undecided), "yahoo_direct": list(ctx.yahoo_direct)}


def check_pages(pages: dict, ctx: Ctx | None = None, site: str | None = None) -> list[Problem]:
    """The build stage: {path: str | bytes} of a site about to be written."""
    ctx = _ctx(ctx, site)
    out: list[Problem] = []
    for path, body in sorted(pages.items()):
        if Path(str(path)).suffix.lower() in BINARY:
            continue
        out += judge(body.decode("utf-8", "replace") if isinstance(body, bytes) else body, str(path), ctx)[0]
    return out


HOLD_LIMIT = 20      # more pages than this are not "a page that slipped": the whole site stops, as before


def hold_mode() -> bool:
    """ADGATE_HOLD=1 (set by deploy.yml for the build): a refused page does not abort the build; the release step then keeps that page's live version (hold_pages) or stops."""
    return os.environ.get("ADGATE_HOLD") == "1"


def assert_build(pages: dict, site: str, ctx: Ctx | None = None, enforced: list[str] | None = None) -> None:
    """Called by the builders before anything is written: a pending site passes (it is counted at the deploy), every other site stops here."""
    if site not in (enforced_sites() if enforced is None else enforced):
        return
    bad = check_pages(pages, ctx, site)
    if bad and hold_mode():
        print(f"affiliate-link gate (hold mode): {len(bad)} place(s) of {site} are not allowed; the release step keeps those pages' live versions or stops")
        return
    if bad:
        raise RuntimeError(f"affiliate-link gate: {len(bad)} place(s) of {site} are not allowed ({', '.join(sorted({p.kind for p in bad}))}); first: {bad[0].page}:{bad[0].line} {bad[0].why}")


def guard_folder(out: Path, site: str, ctx: Ctx | None = None, enforced: list[str] | None = None) -> None:
    """The end of a builder that writes its own files: the written folder must pass, or the build fails (a pending site only prints its count)."""
    from sokuhou import adinject
    adinject.expand_folder(out, site)           # {{ad:ID}} -> the registered code (stage 2) before the judge looks
    if site not in (enforced_sites() if enforced is None else enforced):
        problems, info = check_dir(out, ctx, site)
        print(f"affiliate-link gate (pending site {site}): {len(problems)} place(s) that are not allowed")
        return
    problems, info = check_dir(out, ctx, site)
    if problems:
        print(report(site, problems, info))
        if hold_mode():
            return
        raise SystemExit(f"affiliate-link gate: {len(problems)} place(s) of {site} are not allowed; the build is refused")


def hold_pages(root: Path, problems: list[Problem], base: str, site: str, ctx: Ctx | None = None, fetch=None, limit: int = HOLD_LIMIT) -> tuple[list[dict], list[str]]:
    """Stage 3: a file of the release that is refused is replaced by the LIVE version of the same file - when there is one, and it passes the judge itself.  Only that file is
    kept back; every other page and every other site goes on.  Returns (held [{page, kinds}], unholdable [reason]).  Anything unholdable, or more than `limit` pages, must stop the site."""
    if fetch is None:
        from sokuhou import sitecheck
        fetch = sitecheck._get
    ctx = _ctx(ctx, site)
    pages: dict[str, list[Problem]] = {}
    for p in problems:
        pages.setdefault(p.page, []).append(p)
    if len(pages) > limit:
        return [], [f"{len(pages)} pages are refused (more than {limit}): this is not one page that slipped, the whole site stops"]
    held, why = [], []
    todo = []
    for page, ps in sorted(pages.items()):
        if page.startswith("(") or page not in {f.relative_to(root).as_posix() for f in Path(root).rglob("*") if f.is_file()}:
            why.append(f"{page}: not a file of the release")
            continue
        code, body = fetch(base.rstrip("/") + "/" + page)
        if code != 200:
            why.append(f"{page}: no live version to keep (HTTP {code}): a new page that is refused stops the site")
            continue
        if judge(body.decode("utf-8", errors="replace"), page, ctx)[0]:
            why.append(f"{page}: its live version is refused too")
            continue
        todo.append((page, body, sorted({p.kind for p in ps})))
    if why:
        return [], why
    for page, body, kinds in todo:
        (Path(root) / page).write_bytes(body)
        held.append({"page": page, "kinds": kinds})
    return held, []


def site_of_script() -> str | None:
    """The site a `python sites/<name>/build.py` run builds (None for anything else, e.g. a test that calls a builder directly)."""
    m = re.search(r"sites[\\/]([A-Za-z0-9_-]+)[\\/]build\.py$", sys.argv[0] or "")
    return m.group(1) if m else None


def report(site: str, problems: list[Problem], info: dict, limit: int = 40, stops: bool = True) -> str:
    head = (f"ADGATE site={site} enforced={'yes' if stops else 'no'} files={info['files']} verbatim={info['originals']} held_valuecommerce={info.get('held', 0)} undecided_amazon={info.get('undecided', 0)} yahoo_direct_shadow={len(info.get('yahoo_direct', ()))} "
            f"refused={len(problems)} pages={len({p.page for p in problems})}")
    yd = info.get("yahoo_direct") or []
    if yd:
        head += f"\nSHADOW (not stopped): {len(yd)} link(s) go straight to Yahoo!/LOHACO/PayPay Mall without ValueCommerce, so no sale is counted: " + ", ".join(yd[:20])
    if not problems:
        return head + "\naffiliate-link gate: every affiliate link is an obtained original or an allowed form"
    verdict = ("STOP - {n} place(s) in {f} file(s) are not allowed. Put the obtained code back, or take the link out." if stops else
               "pending site, nothing is stopped - {n} place(s) in {f} file(s) are not allowed.")
    lines = [head, "affiliate-link gate: " + verdict.format(n=len(problems), f=len({p.page for p in problems})),
             "by kind: " + ", ".join(f"{k} {n}" for k, n in sorted(Counter(p.kind for p in problems).items()))]
    first: dict[tuple[str, str], Problem] = {}
    for p in problems:
        first.setdefault((p.kind, p.why), p)
    for (kind, why), n in Counter((p.kind, p.why) for p in problems).most_common(12):
        lines.append(f"  [{kind}] x{n} {why} - e.g. {first[(kind, why)].page} line {first[(kind, why)].line}")
    lines.append(f"places (first {min(limit, len(problems))}):")
    lines += [f"  {p.page}:{p.line} [{p.kind}]" for p in problems[:limit]]
    return "\n".join(lines)


def problems_in_post(text: str, ctx: Ctx | None = None) -> list[Problem]:
    return judge(text, "(post)", ctx)[0]


def check_posts(paths: list[str], ctx: Ctx | None = None) -> list[Problem]:
    ctx = ctx or Ctx.load()
    files = []
    for p in map(Path, paths):
        if not p.exists():
            raise ValueError(f"nothing to check at {p.name}")
        files += [f for f in sorted(p.rglob("*")) if f.is_file() and f.suffix.lower() not in BINARY] if p.is_dir() else [p]
    return [x for f in files for x in judge(f.read_bytes().decode("utf-8", errors="replace"), f.name, ctx)[0]]


# ------------------------------------------------------------------------------------------------------------------ the live site
def check_live(base: str, ctx: Ctx | None = None, fetch=None, workers: int = 8, site: str | None = None) -> tuple[list[Problem], dict]:
    """The REAL pages (every sitemap address and the home page) and the scripts of the same host they load.  A page that cannot be fetched is a problem."""
    if fetch is None:
        from sokuhou import sitecheck
        fetch = sitecheck._get
    ctx = _ctx(ctx, site)
    base = base.rstrip("/")
    host = urlparse(base).netloc
    code, body = fetch(base + "/sitemap.xml")
    urls = [u.strip() for u in re.findall(r"<loc>([^<]+)</loc>", body.decode("utf-8", "replace"))] if code == 200 else []
    if not urls:
        raise ValueError(f"the live sitemap could not be read (HTTP {code}): nothing could be checked")
    problems: list[Problem] = []
    good = files = 0
    todo = list(dict.fromkeys([base + "/"] + urls))
    seen = set(todo)
    script = re.compile(r"<script[^>]*?\ssrc=[\"']([^\"']+)")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while todo:
            batch, todo = todo, []
            for url, (code, body) in zip(batch, pool.map(fetch, batch)):
                path = urlparse(url).path
                if code != 200:
                    problems.append(Problem(path, 0, "fetch", f"the live file could not be fetched (HTTP {code}), so it could not be checked"))
                    continue
                files += 1
                text = body.decode("utf-8", errors="replace")
                p, n = judge(text, path, ctx)
                problems += p
                good += n
                for src in script.findall(text):
                    full = urljoin(url, src)
                    if urlparse(full).netloc == host and full not in seen:
                        seen.add(full)
                        todo.append(full)
    return problems, {"files": files, "originals": good, "yahoo_direct": list(ctx.yahoo_direct)}


# ------------------------------------------------------------------------------------------------------------------ which sites, and the seal
class Tampered(Exception):
    """The pending list grew, or names a site that does not exist."""


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"git {args[0]} failed: {r.stderr.strip()[:200]}")
    return r.stdout


def _pending_of(text: str) -> list[str]:
    names = json.loads(text)["pending"]
    if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
        raise ValueError("a broken list of pending sites")
    return names


def site_names(root: Path = ROOT) -> list[str]:
    return [s["name"] for s in json.loads((root / "data" / "sites.json").read_text(encoding="utf-8"))["sites"]]


def pending_sites(root: Path = ROOT, refs: tuple[str, ...] = ("HEAD",)) -> list[str]:
    """The pending sites, after proving that the list only shrank: it must be inside every earlier version of itself.  What cannot be proved stops."""
    now = _pending_of((root / LIST).read_text(encoding="utf-8"))
    if _git(root, "rev-parse", "--is-shallow-repository").strip() != "false":
        raise RuntimeError("the history is shallow: whether the pending list grew cannot be seen")
    for commit in dict.fromkeys(_git(root, "log", "--full-history", "--format=%H", *refs, "--", LIST).split()):
        if _git(root, "ls-tree", commit, "--", LIST).strip():
            added = set(now) - set(_pending_of(_git(root, "show", f"{commit}:{LIST}")))
            if added:
                raise Tampered(f"the pending list grew: {', '.join(sorted(added))} (a site that left it stays out; a new site is enforced from its first publish)")
    unknown = set(now) - set(site_names(root))
    if unknown:
        raise Tampered(f"the pending list names a site that does not exist: {', '.join(sorted(unknown))}")
    return now


def enforced_sites(root: Path = ROOT, refs: tuple[str, ...] = ("HEAD",)) -> list[str]:
    pending = set(pending_sites(root, refs))
    return [n for n in site_names(root) if n not in pending]


def seal(root: Path = ROOT) -> str:
    """One hash of the gate's own files (line ends do not count).  A missing file stops."""
    h = hashlib.sha256()
    for rel in PROTECTED:
        h.update(rel.encode() + b"\0" + (root / rel).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------------ before the push
def sites_touched(files: list[str], register: dict) -> list[str]:
    out = []
    for s in register.get("sites", []):
        n = s["name"]
        pats = [p.replace("{name}", n) for p in (s.get("own") or register.get("defaults", {}).get("own", []))] + list(s.get("owns", []))
        pats = [p for p in pats if not p.startswith("tests/")]
        if any(fnmatch(f, p) for f in files for p in pats):
            out.append(n)
    return out


def build_command(site: str, register: dict, out: Path) -> list[str]:
    entry = next(s for s in register["sites"] if s["name"] == site)
    template = entry.get("build") or register["defaults"]["build"]
    words_ = [w for w in template.replace("{name}", site).replace("{env:ATOMOU_BUILD_FLAG}", "--release").split(" ") if w]
    cmd = [sys.executable] + words_[1:]
    cmd[cmd.index("--out") + 1] = str(out)
    if "--items" in cmd:
        i = cmd.index("--items") + 1
        have = next((ROOT / p for p in (cmd[i], "data/yorokobu_items.json") if (ROOT / p).exists()), None)
        if have:
            cmd[i] = str(have)
    return cmd


def precheck(base: str = "origin/main", only: list[str] | None = None) -> int:
    enforced = enforced_sites(ROOT, ("HEAD", base) if not only else ("HEAD",))
    register = json.loads((ROOT / "data" / "sites.json").read_text(encoding="utf-8"))
    if only:
        targets = only
    else:
        touched = sites_touched(_git(ROOT, "diff", "--name-only", f"{base}...HEAD").splitlines(), register)
        targets = [s for s in touched if s in enforced]
        if set(touched) - set(enforced):
            print(f"affiliate-link gate: pending site(s) {', '.join(sorted(set(touched) - set(enforced)))}: nothing is stopped (the deploy prints their counts)")
    if not targets:
        print("affiliate-link gate: no enforced site is touched by these commits (the deploy checks every enforced site again before anything is uploaded)")
        return 0
    worst = 0
    ctx = Ctx.load()
    for site in targets:
        stops = site in enforced
        lack = private_data_missing() if site == API_SITE else []
        if lack:
            print(f"affiliate-link gate: {'STOP - ' if stops else ''}{site} cannot be checked here: PRIVATE DATA MISSING ({', '.join(lack)}). Pull all the private {site} files, then run this again.")
            worst = worst or (BROKEN if stops else 0)
            continue
        out = ROOT / "out" / "adgate" / site
        shutil.rmtree(out, ignore_errors=True)               # a builder refuses a folder that is not empty
        r = subprocess.run(build_command(site, register, out), cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode or not (out / "index.html").exists():
            print(f"affiliate-link gate: {'STOP - ' if stops else ''}{site} could not be built here, so it could not be checked: {(r.stdout + r.stderr)[-600:]}")
            worst = worst or (BROKEN if stops else 0)
            continue
        subprocess.run([sys.executable, "-m", "sokuhou.styleloop", "apply", str(out), "--site", site, "--fail-open"], cwd=ROOT, capture_output=True)
        problems, info = check_dir(out, ctx, site)
        print(report(site, problems, info, stops=stops))
        if problems and site == API_SITE and any(p.kind == "rakuten" for p in problems):
            print("affiliate-link gate: hint - yorokobu's Rakuten links are accepted only when they are, character for character, an affiliateUrl of the private files (" + ", ".join(API_REQUIRED) +
                  "). Many refused places usually mean one of them is older than the build's data: pull them all again, then run this again.")
        if problems and stops:
            worst = STOP
    return worst


def _counted(site: str, check, what: str) -> int:
    """A pending site: count and print, never stop (not even when the check itself fails)."""
    try:
        problems, info = check()
        text, count = report(site, problems, info, limit=10, stops=False), str(len(problems))
    except Exception as e:
        text, count = f"ADGATE site={site} enforced=no: the {what} could not be counted: {type(e).__name__}: {e}", "unknown"
    print(text)
    print(f"::notice title=affiliate-link gate (pending site)::{site} {what}: {count} place(s) that are not allowed")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"- affiliate-link gate, {site} ({what}, pending): **{count}** place(s) that are not allowed\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="sokuhou.adgate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("release")
    p.add_argument("root")
    p.add_argument("--site", required=True)
    p.add_argument("--hold-live", metavar="BASE_URL", help="a refused page is kept at its live version (only that page); without it, any refused page stops the site")
    p.add_argument("--hold-report", metavar="FILE", help="where the list of kept pages is written")
    p = sub.add_parser("precheck")
    p.add_argument("--base", default="origin/main")
    p.add_argument("--site", action="append")
    p = sub.add_parser("post")
    p.add_argument("paths", nargs="+")
    p.add_argument("--site", required=True)
    p = sub.add_parser("live")
    p.add_argument("--base", required=True)
    p.add_argument("--site", required=True)
    p.add_argument("--enforced-only", action="store_true", help="a pending site is not fetched (its count was printed from the build)")
    p = sub.add_parser("seal")
    p.add_argument("--expect")
    p.add_argument("--site")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "precheck":
            return precheck(a.base, a.site)
        enforced = enforced_sites()           # first, for every command that decides about a publish: a list that grew stops them all
        if a.cmd == "seal":
            now = seal()
            if a.expect is None:
                print(now)
                return 0
            if now in a.expect.split():       # the variable may hold two seals while a registration is on its way to main (sokuhou/adregister.py); more than two is refused
                if len(a.expect.split()) > 2:
                    print("::error title=affiliate-link gate seal::ADGATE_SEAL holds more than two seals")
                    return STOP
                print("affiliate-link gate: its own files are the ones the owner sealed")
                return 0
            if not a.expect.strip():
                print(f"::warning title=affiliate-link gate seal not set::the repository variable ADGATE_SEAL is not set, so a change of the gate's own files is NOT detected. Owner: set it to {now}")
                return 0
            print(f"::error title=affiliate-link gate changed::the files of the gate do not match the seal (ADGATE_SEAL): nothing is published until the owner has looked and set it to {now}")
            return STOP
        if a.cmd == "live":
            if a.site not in enforced:
                if a.enforced_only:
                    print(f"affiliate-link gate: {a.site} is pending: its live pages are not checked here (the daily patrol counts them)")
                    return 0
                return _counted(a.site, lambda: check_live(a.base, site=a.site), "live pages")
            problems, info = check_live(a.base, site=a.site)
            print(report(a.site, problems, info))
            if problems:
                print(f"::error title=affiliate-link gate (live)::{a.site}: {len(problems)} place(s) are not allowed")
            return STOP if problems else 0
        if a.cmd == "post":
            if a.site not in enforced:
                return _counted(a.site, lambda: (check_posts(a.paths), {"files": len(a.paths), "originals": 0}), "posts")
            bad = check_posts(a.paths)
            print(report(a.site, bad, {"files": len(a.paths), "originals": 0}) if bad else "affiliate-link gate: the posts carry no refused affiliate link")
            return STOP if bad else 0
        if a.site not in enforced:
            return _counted(a.site, lambda: check_dir(Path(a.root), site=a.site), "build")
        problems, info = check_dir(Path(a.root), site=a.site)
        print(report(a.site, problems, info))
        if problems and a.hold_live:
            held, why = hold_pages(Path(a.root), problems, a.hold_live, a.site)
            if not why:
                problems, info = check_dir(Path(a.root), site=a.site)
                if problems:
                    why = ["the release still has refused places after the live versions were put back"]
            if why:
                print("affiliate-link gate: cannot keep pages back, the site stops: " + "; ".join(why[:10]))
            else:
                lines = [f"{h['page']} ({', '.join(h['kinds'])})" for h in held]
                print(f"::warning title=affiliate-link gate: {len(held)} page(s) of {a.site} kept at the live version::" + "; ".join(lines))
                print("PAGES KEPT AT THE LIVE VERSION (the new version was refused):" + chr(10) + chr(10).join("  " + x for x in lines))
                if a.hold_report:
                    Path(a.hold_report).write_text(chr(10).join(lines) + chr(10), encoding="utf-8")
                summary = os.environ.get("GITHUB_STEP_SUMMARY")
                if summary:
                    with open(summary, "a", encoding="utf-8") as f:
                        f.write(f"- affiliate-link gate, {a.site}: **{len(held)} page(s) kept at the live version** (the new version was refused): " + ", ".join(h["page"] for h in held) + chr(10))
                return 0
        if problems:
            print(f"::error title=affiliate-link gate::{a.site}: {len(problems)} place(s) are not allowed (the list is in this step's log)")
        return STOP if problems else 0
    except Exception as e:      # a gate that cannot check does not let anything through
        print(f"affiliate-link gate: STOP - could not check: {type(e).__name__}: {e}")
        return BROKEN


if __name__ == "__main__":
    sys.exit(main())
