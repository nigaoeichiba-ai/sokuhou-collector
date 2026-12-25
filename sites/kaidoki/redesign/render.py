"""The redesign of sale-calendar.com ("SALEカレンダー"): Muse's template kit (2026-11-12) fed with the site's own confirmed data.

Switched on by the environment variable KAIDOKI_REDESIGN=1 (hooks.py calls prepare() and apply()) or by "redesign": true in config.json; without it nothing here runs and the site is built exactly as before.
The pipeline of sokuhou/newsite.py is kept (content pages, legal pages, JSON-LD, measure tag, sitemap, SEO and thin-page checks).  apply() takes the pages it has rendered and
re-wraps each one in the kit's layout: the kit-native pages (top, calendar, malls, category, product, ...) get the kit's templates filled from sites/kaidoki/gen/facts.py; every other
page (the explanation pages, method, about, privacy, contact) keeps its confirmed text and gets the kit's header, banner and reading column.

Data: the sales are facts.EVENTS (organisers' own announcements; the checked day is gen.common.CHECKED), the unannounced ones facts.UNANNOUNCED.  No product price, no ranking of
shops.  The product pages come from sites/kaidoki/redesign/products/*.json (tracked: official campaign facts of makers and carriers only, no mall product page address; see tools/extract_product.py): no file, no page.
The hero's headline frame comes from hero.json (the picture is permanent).  Going public: site.json (demo, publication_reviewed), see the result file of 2026-11-12.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
from sites.kaidoki.redesign import affiliate, genres, rakuten_widget, schedule  # noqa: E402
SITE_DIR = HERE.parent
JST = timezone(timedelta(hours=9))
WD = "月火水木金土日"


def enabled(cfg: dict | None = None) -> bool:
    """On when KAIDOKI_REDESIGN=1 (a side build for checking) or when config.json says "redesign": true (the switch of the real site).  KAIDOKI_REDESIGN=0 forces it off."""
    v = os.environ.get("KAIDOKI_REDESIGN")
    if v in ("0", "1"):
        return v == "1"
    return bool(cfg and cfg.get("redesign"))


def e(v) -> str:
    return escape(str(v), quote=True)


def _json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def settings() -> dict:
    """site.json.  KAIDOKI_REDESIGN_DEMO=0 builds as the public site (no noindex) WITHOUT changing the file: for the gates (sitecheck / layoutcheck / text gate) and screenshots
    before the switch.  It still wants a reviewed flag in the file when the file itself says demo=false."""
    s = _json(HERE / "site.json")
    if os.environ.get("KAIDOKI_REDESIGN_DEMO") == "0":
        s = dict(s, demo=False, publication_reviewed=True)
    if os.environ.get("KAIDOKI_REDESIGN_DEMO") == "1":
        s = dict(s, demo=True)
    return s


def now() -> datetime:
    v = os.environ.get("KAIDOKI_NOW")
    if v:
        return datetime.fromisoformat(v).replace(tzinfo=JST)
    t = os.environ.get("KAIDOKI_TODAY")
    if t:
        return datetime.fromisoformat(t + "T12:00").replace(tzinfo=JST)
    return datetime.now(JST)


# ------------------------------------------------------------------ prepare: the name
OLD_NAME = "買い時カレンダー"


def _rename(x, new: str):
    if isinstance(x, str):
        return x.replace(OLD_NAME, new)
    if isinstance(x, list):
        return [_rename(i, new) for i in x]
    if isinstance(x, dict):
        return {k: _rename(v, new) for k, v in x.items()}
    return x


def prepare(cfg: dict, spec: dict, content: list, site_dir) -> list:
    """The site name and the operator name of the redesign (config.json stays as it is for the current site)."""
    s = settings()
    cfg["site_name"] = s["name"]
    cfg["operator_name"] = s["operator_name"]
    cfg["title_suffix_once"] = True      # a title that already has the site name (the home page) is not given it a second time
    for k in list(spec):
        spec[k] = _rename(spec[k], s["name"])
    return [_rename(p, s["name"]) for p in content]


# ------------------------------------------------------------------ sales (the kit's sales.json, from facts.py)
MALL_ID = {"楽天": "rakuten", "Amazon": "amazon", "Yahoo!ショッピング": "yahoo"}
MALL_TITLE = {"rakuten": "楽天市場", "amazon": "Amazon", "yahoo": "Yahoo!ショッピング"}
MALL_PATH = {"rakuten": "/rakuten/", "amazon": "/amazon/sale-calendar/", "yahoo": "/yahoo/"}
GROUP_PAGE = {"rthanks": "/rakuten/", "rsup": "/rakuten/super-sale/", "rmar": "/rakuten/marathon/", "rbf": "/rakuten/black-friday/", "rhat": "/rakuten/hatsuuri/",
              "apd": "/amazon/prime-day/", "apde": "/amazon/prime-day-early/", "akan": "/amazon/prime-appreciation/", "akane": "/amazon/prime-appreciation/",
              "abf": "/amazon/black-friday/", "abfe": "/amazon/black-friday/", "ashin": "/amazon/sale-calendar/", "ahat": "/amazon/sale-calendar/",
              "ypp": "/yahoo/", "ybaku": "/yahoo/", "ybf": "/yahoo/"}
UNANNOUNCED_PAGE = [("楽天スーパーSALE", "/rakuten/super-sale/"), ("Amazon ブラックフライデー", "/amazon/black-friday/"), ("Rakuten初売り", "/rakuten/hatsuuri/"),
                    ("楽天ブラックフライデー", "/rakuten/black-friday/"), ("Amazon 初売り", "/amazon/sale-calendar/"), ("プライムデー", "/amazon/prime-day/")]
SHOW_FROM = "2026-01-01"          # sales that ended before this are not listed (the explanation pages keep the history)


def _iso(day: str, t: str, default: str) -> str:
    return f"{day}T{(t or default)}:00+09:00"


def sales_list() -> list[dict]:
    from sites.kaidoki.gen import facts
    from sites.kaidoki.gen.common import REVERIFIED
    out = []
    for ev in facts.EVENTS:
        if ev["end"] < SHOW_FROM:
            continue
        mall_id = MALL_ID[ev["mall"]]
        out.append({"id": ev["id"], "mall_id": mall_id, "mall": MALL_TITLE[mall_id], "title": ev["name"],
                    "start": _iso(ev["start"], ev.get("start_t", ""), "00:00"), "end": _iso(ev["end"], ev.get("end_t", ""), "23:59"),
                    "start_t": bool(ev.get("start_t")), "end_t": bool(ev.get("end_t")), "href": GROUP_PAGE[ev["group"]],
                    "summary": ev.get("note") or ("主催者の公式ページで確認した日程です。" if ev.get("read") != "summary" else "公式ページの表示で確認した日程です。"),
                    "tags": [f"確認日 {ev.get('checked', REVERIFIED).replace('-', '/')}"], "categories": ["electronics"]})
    from sites.kaidoki.redesign.schedule import EXPECTED
    checked = {x["title"]: x["checked"] for x in EXPECTED}          # one check day for the tile and for the slide of the same sale
    for name, mall, why in facts.UNANNOUNCED:
        mall_id = MALL_ID[mall]
        href = next(p for k, p in UNANNOUNCED_PAGE if name.startswith(k))
        out.append({"id": "un-" + hashlib.sha1(name.encode()).hexdigest()[:6], "mall_id": mall_id, "mall": MALL_TITLE[mall_id], "title": name, "start": None, "end": None,
                    "start_t": False, "end_t": False, "href": href, "summary": why, "tags": [f"確認日 {checked.get(name, REVERIFIED).replace('-', '/')}"], "categories": ["electronics"]})
    return out


def state(s: dict, at: datetime) -> str:
    if not s.get("start"):
        return "日程未発表"
    if at < datetime.fromisoformat(s["start"]):
        return "開催予定"
    if at >= datetime.fromisoformat(s["end"]) + timedelta(minutes=1):          # "1:59" is until 2:00
        return "終了"
    return "開催中"


def order(sales: list[dict], at: datetime) -> list[dict]:
    rank = {"開催中": 0, "開催予定": 1, "日程未発表": 2, "終了": 3}
    def key(s):
        st = state(s, at)
        if st == "終了":
            return (rank[st], "", [-ord(c) for c in s["end"]])
        return (rank[st], s["start"] or "9999", [])
    return sorted(sales, key=key)


def fmt(iso: str, has_time: bool) -> str:
    d = datetime.fromisoformat(iso)
    base = f"{d.year}/{d.month:02d}/{d.day:02d}({WD[d.weekday()]})"
    return f"{base} {d.hour:02d}:{d.minute:02d}" if has_time else base


def sale_card(s: dict, at: datetime) -> str:
    st = state(s, at)
    period = fmt(s["start"], s["start_t"]) + " 〜 " + fmt(s["end"], s["end_t"]) if s.get("start") else "日程未発表"
    return (f'<article class="sale-tile" data-mall="{e(s["mall_id"])}" data-status="{e(st)}" data-start="{e(s.get("start") or "")}" data-end="{e(s.get("end") or "")}">'
            f'<div class="tile-top"><span class="status {"upcoming" if st != "開催中" else ""}">{e(st)}</span><span>{e(s["mall"])}</span></div>'
            f'<h3><a href="{e(s["href"])}">{e(s["title"])}</a></h3><p class="tile-date">{e(period)}</p><p>{e(s["summary"])}</p>'
            f'<div class="mini-tags">' + "".join(f"<span>{e(x)}</span>" for x in s["tags"]) + f'</div>{link(s["href"], "対象・条件を見る")}</article>')


def fmt_jp(iso: str, has_time: bool, at: datetime) -> str:
    """'11月19日（木）20:00' as in the prototype (the year only when it is not this year's)."""
    d = datetime.fromisoformat(iso)
    year = f"{d.year}年" if d.year != at.year else ""
    base = f"{year}{d.month}月{d.day}日（{WD[d.weekday()]}）"
    return f"{base}{d.hour}:{d.minute:02d}" if has_time else base


def sale_block(s: dict, at: datetime) -> str:
    """The sale-date block of the prototype (2026-11-14): a ribbon (開催中 gold / 開催予定 beige), the sale's name, its dates, its one sentence, its tags, the check day.  Same data attributes as the tile."""
    st = state(s, at)
    period = fmt_jp(s["start"], s["start_t"], at) + "〜" + fmt_jp(s["end"], s["end_t"], at) if s.get("start") else "日程未発表"
    ribbon = "開催中" if st == "開催中" else ("開催予定" if st == "開催予定" else st)
    soon = "" if st == "開催中" else " soon"
    return (f'<article class="sale-block" data-mall="{e(s["mall_id"])}" data-status="{e(st)}" data-start="{e(s.get("start") or "")}" data-end="{e(s.get("end") or "")}">'
            f'<span class="ribbon{soon}">{e(ribbon)}</span>'
            f'<h3 class="sale-name"><a href="{e(s["href"])}">{e(s["title"])}</a></h3><p class="sale-date">{e(period)}</p><p class="sale-note">{e(s["summary"])}</p>'
            + f'<span class="tag">{e(s["mall"])}</span>' + "".join(f'<span class="tag">{e(x)}</span>' for x in s["tags"]) + f'<br>{link(s["href"], "対象・条件を見る")}</article>')


def sales_grid(items: list[dict], at: datetime, block: bool = False) -> str:
    if not items:
        return notice("この条件に合う掲載情報はありません。未発表の予定は推測しません。")
    if block:
        return '<div class="sale-blocks">' + "".join(sale_block(x, at) for x in items) + "</div>"
    return '<div class="sales-grid">' + "".join(sale_card(x, at) for x in items) + "</div>"


# ------------------------------------------------------------------ small html helpers (the kit's build.py)
def link(href: str, label: str, cls: str = "text-link") -> str:
    return f'<a class="{cls}" href="{e(href)}">{e(label)} →</a>'


def paragraphs(items) -> str:
    return "".join("<p>" + e(x) + "</p>" for x in items)


def notice(text: str) -> str:
    return '<div class="notice">' + e(text) + "</div>"


def checks(items) -> str:
    return '<ul class="checklist">' + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>"


def facts_dl(rows) -> str:
    return '<dl class="facts">' + "".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in rows) + "</dl>"


def category_card(c: dict, anchor: bool = True) -> str:
    i = c["image_index"]
    inner = (f'<span class="category-photo" aria-hidden="true"><svg viewBox="0 0 512 512"><defs><clipPath id="clip-{e(c["id"])}"><rect width="512" height="512"/></clipPath></defs>'
             f'<g clip-path="url(#clip-{e(c["id"])})"><image href="assets/flyer-categories.webp" width="2048" height="1024" x="{-(i % 4) * 512}" y="{-(i // 4) * 512}"/></g></svg></span>'
             f'<span class="category-content"><h3>{e(c["title"])}</h3><p>{e(c["description"])}</p>' + ('<span class="category-go">このジャンルを見る →</span>' if anchor else "") + "</span>")
    return f'<a class="category" href="{e(c["href"])}">{inner}</a>' if anchor else f'<div class="category">{inner}</div>'


def category_cards(items: list[dict]) -> str:
    return '<div class="categories kit-categories">' + "".join(category_card(c) for c in items) + "</div>"


def article_cards(items: list[dict]) -> str:
    return '<div class="article-links">' + "".join(
        f'<article><span class="num">{e(a["label"])}</span><h3>{link(a["href"], a["title"], "")}</h3>' + (f'<p>{e(a["description"])}</p>' if a["description"] else "") + '</article>' for a in items) + "</div>"


def filters(malls: list[str]) -> str:
    return ('<form class="listing-filters" id="listing-filter"><label>開催状況<select name="status"><option value="">すべて</option>'
            + "".join(f"<option>{x}</option>" for x in ["開催中", "開催予定", "日程未発表", "終了"])
            + '</select></label><label>モール<select name="mall"><option value="">すべて</option>'
            + "".join(f'<option value="{e(m)}">{e(MALL_TITLE[m])}</option>' for m in malls)
            + '</select></label><label>買う期限<input type="date" name="deadline"></label><button class="small-btn" type="reset">リセット</button>'
              '<span id="filter-count" role="status" aria-live="polite"></span></form><p id="filter-empty" class="notice" hidden>条件に合う掲載情報はありません。</p>')


def crumbs_html(items: list[tuple[str, str | None]]) -> str:
    out = []
    for i, (label, href) in enumerate(items):
        out.append(f'<li><a href="{e(href)}">{e(label)}</a></li>' if href and i < len(items) - 1 else f'<li aria-current="page">{e(label)}</li>')
    return '<nav class="breadcrumbs" aria-label="パンくず"><ol>' + "".join(out) + "</ol></nav>"


def banner(label: str, h1_html: str, text: str) -> str:
    return f'<section class="page-banner"><div class="wrap"><span class="banner-label">{e(label)}</span><h1>{h1_html}</h1><p>{e(text)}</p></div></section>'


def template(name: str, **slots) -> str:
    text = (HERE / "tmpl" / f"{name}.html").read_text(encoding="utf-8")
    for k, v in slots.items():
        text = text.replace("{{" + k + "}}", str(v))
    left = re.findall(r"\{\{[a-z_]+\}\}", text)
    if left:
        raise ValueError(f"{name}: unresolved slots {left}")
    return text


# ------------------------------------------------------------------ urls: the kit writes relative file names, the site uses folders
KIT_URLS = {"index.html": "/", "calendar.html": "/calendar/", "categories.html": "/buytime/", "malls.html": "/malls/", "calculator.html": "/calc/",
            "articles.html": "/articles/", "method.html": "/method/", "about.html": "/about/", "history.html": "/corrections/", "privacy.html": "/privacy/",
            "contact.html": "/contact/"}
_ATTR = re.compile(r'(href|src)="((?!https?:|/|#|mailto:)[^"]+)"')


def absolutize(html: str) -> str:
    def sub(m):
        attr, v = m.group(1), m.group(2)
        if v.startswith("assets/"):
            return f'{attr}="/assets/kit/{v}"'
        if v in KIT_URLS:
            return f'{attr}="{KIT_URLS[v]}"'
        raise ValueError(f"redesign: relative link without a place: {v}")
    return _ATTR.sub(sub, html)


NAV = [("セールカレンダー", "/calendar/", ("/calendar/",)), ("商品別の買い時", "/buytime/", ("/buytime/", "/randoseru/", "/what-to-buy/", *genres.GENRE_PREFIXES)),
       ("モール・公式ストア", "/malls/", ("/malls/", "/rakuten/", "/amazon/", "/yahoo/")), ("締切カレンダー", "/deadline/", ("/deadline/",)), ("実質価格を計算", "/calc/", ("/calc/",)),
       ("調査・検証 ↗", "/articles/", ("/articles/", "/method/"))]


def nav_html(path: str) -> str:
    out = []
    for label, href, prefixes in NAV:
        cur = any(path.startswith(p) for p in prefixes)
        out.append(f'<a href="{href}"{" aria-current=\"page\"" if cur else ""}>{label}</a>')
    return '<nav class="nav" id="main-nav" aria-label="メイン">' + "".join(out) + "</nav>"


# ------------------------------------------------------------------ the pages
MAIN = re.compile(r'<main class="wrap">\n(.*)\n</main>', re.S)
HEAD = re.compile(r"<head>\n(.*?)</head>", re.S)
CRUMBS = re.compile(r'<nav class="crumbs"[^>]*>(.*?)</nav>\n?', re.S)
CRUMB_ITEM = re.compile(r'<a href="([^"]+)">([^<]+)</a>|<span>([^<]+)</span>')
H1 = re.compile(r"<h1>(.*?)</h1>\n?", re.S)
ANSWER = re.compile(r'<p class="answer">(.*?)</p>\n?', re.S)
OLD_CSS = re.compile(r'<link rel="stylesheet" href="/assets/style\.css[^>]*>\n?')
ICONS_OLD = re.compile(r'<link rel="icon" href="/favicon\.ico"[^>]*>\n<link rel="icon" type="image/png" sizes="32x32"[^>]*>\n<link rel="apple-touch-icon"[^>]*>\n')
ICONS_NEW = ('<link rel="icon" href="/favicon.ico" sizes="any">\n<link rel="icon" type="image/png" sizes="32x32" href="/assets/fv/d-gold-bag-32.png">\n'
             '<link rel="icon" type="image/png" sizes="16x16" href="/assets/fv/d-gold-bag-16.png">\n<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">\n')

CARD_SKIP = ("カード", "分かります", "入口", "確かめて", "確かめます", "見ます", "置きます", "載せ", "並べ", "出ます", "決まります", "ご確認")
LABELS = {"/calendar/": "日程を探す", "/buytime/": "ジャンルで探す", "/malls/": "モール別", "/rakuten/": "楽天市場", "/amazon/sale-calendar/": "Amazon", "/yahoo/": "Yahoo!ショッピング",
          "/kaden/": "家電・デジタル", **{v["path"]: "ジャンル" for v in genres.GENRES.values() if v["path"] != "/kaden/"}, "/calc/": "実質価格の計算", "/deadline/": "締切カレンダー", "/method/": "調査方法", "/about/": "運営情報", "/privacy/": "プライバシー", "/contact/": "お問い合わせ",
          "/corrections/": "訂正履歴", "/articles/": "調査・検証", "/black-friday/": "ブラックフライデー", "/randoseru/": "ランドセル", "/what-to-buy/": "買う物から探す"}
PREFIX_LABELS = (("/rakuten/", "楽天市場"), ("/amazon/", "Amazon"), ("/kaden/", "家電・デジタル"), *((v["path"], v["crumb"]) for v in genres.GENRES.values() if v["path"] != "/kaden/"), ("/calc/", "実質価格の計算"), ("/yahoo/", "Yahoo!ショッピング"))


def label_of(path: str) -> str:
    if path in LABELS:
        return LABELS[path]
    return next((lb for pre, lb in PREFIX_LABELS if path.startswith(pre)), "ガイド")


def parse(html: str) -> dict:
    head = HEAD.search(html).group(1)
    main = MAIN.search(html).group(1)
    crumbs = []
    m = CRUMBS.search(main)
    if m:
        crumbs = [(a or c, href or None) for href, a, c in CRUMB_ITEM.findall(m.group(1))]
        main = main[:m.start()] + main[m.end():]
    h1 = H1.search(main)
    main = main[:h1.start()] + main[h1.end():]
    ans = ANSWER.search(main)
    answer = ""
    if ans:
        answer = ans.group(1)
        main = main[:ans.start()] + main[ans.end():]
    desc = re.search(r'<meta name="description" content="([^"]*)">', head)
    return {"head": head, "h1": h1.group(1), "answer": answer, "crumbs": crumbs, "rest": main.strip(), "desc": desc.group(1) if desc else ""}


def head_html(head: str, demo: bool, ld_extra: str = "") -> str:
    head = OLD_CSS.sub("", head)
    head = ICONS_OLD.sub(ICONS_NEW, head, count=1)
    if demo and 'name="robots"' not in head:
        head = head.replace('<meta name="viewport"', '<meta name="robots" content="noindex,nofollow">\n<meta name="viewport"', 1)
    return head + ld_extra


def doc(rest: str) -> str:
    """Fallback (no Ctx): the plain reading column.  Pages go through kit_doc()."""
    return f'<div class="wrap page-content doc"><article class="reading-column">{rest}</article></div>' if rest.strip() else ""


H2_SPLIT = re.compile(r"(<h2>.*?</h2>)", re.S)
LINKS_ONLY = re.compile(r'^<ul class="links">(.*)</ul>$', re.S)
LINK_ITEM = re.compile(r'<li><a href="([^"]+)">(.*?)</a></li>', re.S)
TAIL = re.compile(r'<p class="(credit|stamp)">.*?</p>\s*', re.S)
HISTORY_P = re.compile(r"<p>(\d{4}年\d{1,2}月\d{1,2}日\([^)]+\)): (.*?)</p>", re.S)
DL_INFO = re.compile(r'<dl class="info">(.*?)</dl>', re.S)


def _facts_from_info(m) -> str:
    pairs = [(a, b.replace("<ul>", '<ul class="plain">')) for a, b in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", m.group(1), re.S)]
    return '<dl class="facts">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in pairs) + "</dl>"


def kit_body(rest: str) -> str:
    """The kit's list and key-value pieces for the plain HTML of a page's text: a bare list is the kit's checklist, a dl.info is the kit's facts table."""
    rest = DL_INFO.sub(_facts_from_info, rest)
    rest = rest.replace("<ul>", '<ul class="checklist">')
    if HISTORY_P.search(rest):
        items = "".join(f"<li><time>{a}</time><p>{b}</p></li>" for a, b in HISTORY_P.findall(rest))
        rest = f'<ol class="history-list">{items}</ol>'
    return rest


def link_cards(ctx, inner: str) -> str:
    items = []
    for href, text in LINK_ITEM.findall(inner):
        if href in ctx.by_path:
            c = dict(ctx.card(href), title=html_unescape(re.sub(r"<[^>]+>", "", text)))
        else:
            c = {"href": href, "title": html_unescape(re.sub(r"<[^>]+>", "", text)), "description": "", "label": label_of(href)}
        items.append(c)
    return article_cards(items)


def split_sections(rest: str):
    """rest -> (intro, [(h2 html, body)], tail notice)."""
    tail = "".join(m.group(0) for m in TAIL.finditer(rest))
    rest = TAIL.sub("", rest)
    parts = H2_SPLIT.split(rest)
    return parts[0].strip(), [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)], tail.strip()


PAGE_AFFILIATE = {
    "/randoseru/": ("次の行動は、展示会のあとに売り場で比べること", "ランドセルは、専門店やメーカーの直販のページでも買えます。展示会などで候補を決めたあとに、価格や在庫を比べたいときは、モールの売り場でも探せます。モールの価格や在庫は、このページには載せていません。",
                    ("rakuten", "https://search.rakuten.co.jp/search/mall/%E3%83%A9%E3%83%B3%E3%83%89%E3%82%BB%E3%83%AB/", "楽天市場の「ランドセル」の検索結果"),
                    ("amazon_s", "ランドセル", "Amazonのランドセル売り場を見る"),
                    ("yahoo", "https://shopping.yahoo.co.jp/search?p=%E3%83%A9%E3%83%B3%E3%83%89%E3%82%BB%E3%83%AB", "Yahoo!ショッピングのランドセル売り場を見る")),
}


def page_affiliate(path: str) -> str:
    """A page's own 'next action' block: the malls' sales floors for what the page is about, each link on its own line with the PR mark (never one mall's link beside another's)."""
    spec = PAGE_AFFILIATE.get(path)
    if not spec:
        return ""
    title, text, *items = spec
    links = []
    for kind, target, label in items:
        if kind == "rakuten":
            links.append(affiliate.rakuten_link(target, label))
        elif kind == "amazon_s":
            links.append(affiliate._link("amazon", affiliate.amazon_search_href(target), label))
        else:
            links.append(affiliate._link("vc", affiliate.vc_href(affiliate.VC_PID["yahoo"], target), label, "yahoo"))
    return f'<section class="content-block"><h2>{e(title)}</h2><p>{e(text)}</p>' + affiliate.lines(links) + affiliate.disclosure() + "</section>"


def kit_doc(ctx, path: str, rest: str) -> str:
    """A page's text in the kit's article layout (templates/article.html): intro, table of contents (long articles), content blocks, 'also read' cards, the source line as a notice."""
    if not rest.strip():
        return ""
    intro, secs, tail = split_sections(rest)
    blocks, related, toc_items = "", "", []
    for h2, body in secs:
        m = LINKS_ONLY.match(body)
        if m:
            related += h2 + link_cards(ctx, m.group(1))
            continue
        i = len(toc_items)
        toc_items.append(re.sub(r"</?h2>", "", h2))
        blocks += f'<section class="content-block" id="part-{i}">{h2}{kit_body(body)}</section>'
    kind = ctx.by_path.get(path, {}).get("kind")
    toc = ""
    if kind in ("analysis", "article") and len(toc_items) >= 4:
        toc = '<nav class="toc" aria-label="目次"><strong>この記事の内容</strong><ol>' + "".join(f'<li><a href="#part-{i}">{t}</a></li>' for i, t in enumerate(toc_items)) + "</ol></nav>"
    meta = f'<div class="notice source-notice">{tail}</div>' if tail else ""
    return f'<div class="wrap page-content doc"><article class="reading-column">{kit_body(intro)}{toc}{blocks}{page_affiliate(path)}{meta}</article>{related}</div>'


def home_more(ctx, answer: str, rest: str) -> tuple[str, str]:
    """The text of the top page in the kit's home sections (section-head + body), alternating the plain and the striped band.  Returns (lead notice, sections)."""
    intro, secs, tail = split_sections(rest)
    out = ""
    for n, (h2, body) in enumerate(secs):
        title = re.sub(r"</?h2>", "", h2)
        m = LINKS_ONLY.match(body)
        inner = link_cards(ctx, m.group(1)) if m else f'<div class="kit-body doc">{kit_body(body)}</div>'
        cls = "section check-section" if n % 2 else "section"
        out += f'<section class="{cls}"><div class="wrap"><div class="section-head"><div><h2>{title}</h2></div></div>{inner}</div></section>'
    if tail:
        out += f'<section class="section"><div class="wrap"><div class="notice source-notice">{tail}</div></div></section>'
    return f'<div class="notice">{answer}</div>', out


class Ctx:
    def __init__(self, pages: dict, content: list, cfg: dict, site_dir):
        self.pages, self.cfg, self.site_dir = pages, cfg, Path(site_dir)
        self.set = settings()
        self.at = now()
        self.by_path = {p["path"]: p for p in content}
        self.content = content
        self.sales = order(sales_list(), self.at)
        cats = _json(HERE / "categories.json")
        self.categories = [dict(c, href=genres.GENRE_PATH[c["id"]]) for c in cats if c["id"] in genres.GENRE_PATH]      # every genre has its page (genres.py)
        self.cat_by_id = {c["id"]: c for c in self.categories}
        self.malls = _json(HERE / "malls.json")
        self.ver = hashlib.sha1(b"".join((HERE / "static" / "styles" / n).read_bytes() for n in ("site.css", "templates.css", "extra.css"))
                                + (HERE / "static" / "scripts" / "site.js").read_bytes() + (HERE / "static" / "scripts" / "calendar.js").read_bytes()).hexdigest()[:8]
        self.products = [apply_phases(p, self.at) for p in load_products(self.site_dir)]
        self.hero = _json(HERE / "hero.json")
        self.sched = schedule.all_items()

    def card(self, path: str, label: str | None = None) -> dict:
        p = self.by_path[path]
        # a card shows a page's text a second time: a word the text gate counts must not be counted twice, so the first of description / first sentence of the lead answer
        # without such a word is used, and a plain line when both have one (a card is never empty: sitecheck reads an empty block as a defect)
        first = p.get("answer", "").split("。")[0] + "。" if p.get("answer") else ""
        desc = next((x for x in (p["description"], first) if x and not any(w in x for w in CARD_SKIP)), "日程と条件を、このページにまとめています。")
        return {"href": path, "title": p["h1"], "description": desc, "label": label or label_of(path)}

    def children(self, path: str) -> list[dict]:
        return [self.card(c["path"]) for c in self.content if c.get("parent") == path]

    def product_cards(self, category: str) -> list[dict]:
        return [{"href": f"{genres.GENRE_PATH[p['category']]}{p['slug']}/", "title": p["title"], "description": p["lead"].split("。")[0] + "。", "label": p["kicker"]} for p in self.products if p["category"] == category]


_JA_DAY = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日")


def derive_checked(pr: dict) -> dict:
    """The page's confirmation day comes from its store rows (one source): the OLDEST day of the rows, in 'checked' (ISO) and in the 確認日 of the meta line.
    A page is never newer than its oldest row: moving a day means re-reading that row."""
    days = []
    for st in pr.get("stores", []):
        m = _JA_DAY.search(st.get("checked", ""))
        if m:
            days.append(date(int(m[1]), int(m[2]), int(m[3])))
    if days:
        old = min(days)
        pr["checked"] = old.isoformat()
        pr["meta"] = re.sub(r"確認日：\d{4}年\d{1,2}月\d{1,2}日", f"確認日：{old.year}年{old.month}月{old.day}日", pr.get("meta", ""))
    return pr


def apply_phases(pr: dict, at: datetime) -> dict:
    """A product file may carry "phases": [{"from": "2026-12-07T10:00:00+09:00", "set": {"title": ..., "lead": ...}}]: from that moment the page is built with these fields
    instead (a sentence that is true only until a sale ends comes out of the data, not from a hand edit).  The last phase that has begun wins."""
    out = dict(pr)
    for ph in sorted(pr.get("phases", []), key=lambda x: x["from"]):
        if at >= datetime.fromisoformat(ph["from"]):
            out.update(ph["set"])
    return out


def load_products(site_dir: Path) -> list[dict]:
    d = Path(site_dir) / "redesign" / "products"
    return [derive_checked(_json(f)) for f in sorted(d.glob("*.json"))] if d.is_dir() else []


def hero_headline(ctx: Ctx) -> str:
    at = ctx.at
    pick = ctx.hero["default"]
    for h in ctx.hero["scheduled"]:
        if ("from" not in h or at >= datetime.fromisoformat(h["from"])) and ("until" not in h or at < datetime.fromisoformat(h["until"])):
            pick = h
            break
    return (f'<div class="eyebrow">{e(pick["eyebrow"])}</div><h1>{pick["h1"]}</h1><p>{pick["lead"]}</p><div class="hero-cta">'
            + "".join(f'<a class="btn {c[2]}" href="{e(c[1])}">{e(c[0])}</a>' for c in pick["cta"]) + "</div>")


def native_body(ctx: Ctx, path: str, pg: dict) -> str | None:
    """The kit-template part of the pages that have one (None: the page keeps the plain reading column)."""
    at = ctx.at
    live = [s for s in ctx.sales if state(s, at) in ("開催中", "開催予定")]
    if path == "/":
        arts = [ctx.card("/rakuten/marathon/", "楽天"), ctx.card("/rakuten/marathon-vs-super-sale/", "楽天"), ctx.card("/calc/points/", "計算")]
        rest = re.sub(r'(<h2>いま分かっている日程</h2>\s*<p>[^<]*</p>\s*)<div class="tablewrap"><table>.*?</table></div>', lambda m: m.group(1) + schedule.home_table(ctx.sched, at.date()), pg["rest"], flags=re.S)
        lead, more = home_more(ctx, pg["answer"], rest)
        return template("home", headline=hero_headline(ctx), featured=schedule.hero_html(ctx.sched, at.date()) + f'<script defer src="/assets/kit/scripts/calendar.js?v={ctx.ver}"></script>', schedule=lead + schedule.home_block(ctx.sched, at.date()) + sales_grid(ctx.sales[:3], at) + f'<p class="cal-homelink">{link("/calendar/", "全ショップの月間カレンダーを見る")}</p>',
                        categories=category_cards(ctx.categories), articles=article_cards(arts), more=more)
    if path == "/calendar/":
        stamp = f"表示時点：{fmt(at.isoformat(timespec='seconds'), True)}（日本時間）。未発表・終了を含めて確認できます。日程は、各セールの欄に書いた確認日に、主催者の発表や信頼できる報道で確かめたものです。"
        return calendar_page_body(ctx) + template("calendar", notes=notice(stamp), filters=filters(["rakuten", "amazon", "yahoo"]), sales=sales_grid(ctx.sales, at))
    mall = next((m for m, pth in MALL_PATH.items() if pth == path), None)
    if mall:
        info = next(m for m in ctx.malls if m["id"] == mall)
        kids = [ctx.card(c["path"]) for c in ctx.content if c.get("parent") == path]
        mall_sales = [s for s in ctx.sales if s["mall_id"] == mall and state(s, at) != "終了"]
        # a mall's confirmed sale that only the schedule knows (e.g. 超PayPay祭 on /yahoo/) fills the section instead of "該当なし"
        mall_items = [it for it in ctx.sched if it["kind"] == "confirmed" and it["mall"] == mall and not schedule.over(it, at.date())]
        mall_items.sort(key=lambda it: (it["s"], it["title"]))
        sales_html = sales_grid(mall_sales, at, block=True) if mall_sales or not mall_items else '<div class="sale-blocks">' + "".join(brand_block(it, at) for it in mall_items) + "</div>"
        return template("mall", intro="", sales=sales_html,
                        checks=checks(info["checks"]), links=article_cards(kids or [ctx.card("/calc/points/", "計算")]) + mall_calendar_teaser(ctx, mall))
    if path == "/kaden/":
        return genre_body(ctx, "electronics")
    if path == "/buytime/":
        return template("category-index", intro=notice("金額や商品の価格帯で対象を限定しません。情報を用意できたジャンルから掲載します。"), categories=category_cards(ctx.categories))
    return None


def brand_block(it: dict, at: datetime) -> str:
    """A shop's own sale (a schedule.py entry) in the sale-date block: ribbon, name, the dates as the shop's page gives them, the one-line note, the check day, the affiliate links of the shop."""
    st = "終了" if schedule.over(it, at.date()) else ("開催中" if schedule.covers(it, at.date()) or schedule.end_only(it) else ("開催予定" if schedule.d(it["s"]) > at.date() else "終了"))
    soon = "" if st == "開催中" else " soon"
    name = schedule.ENT[it["mall"]][0]
    checked = it["checked"].replace("-", "/") if it.get("checked") else ""
    title = f'<a href="{e(it["href"])}">{e(it["title"])}</a>' if it.get("href") else e(it["title"])
    note = f'<p class="sale-note">{e(it["note"])}</p>' if it.get("note") else ""
    more = (link(it["href"], "対象・条件を見る") if it.get("href") else "")
    # a LOHACO sale sits under Yahoo!ショッピング, but the page names LOHACO, so it links to LOHACO itself
    links = affiliate.product_links({"slug": "", "crumb": ""}, {"name": "", "aff": [LOHACO_LINK]}) if it["title"].startswith("LOHACO") else affiliate.links_for(it)
    return (f'<article class="sale-block" data-mall="{e(it["mall"])}" data-status="{e(st)}" data-start="{e(it["s"])}" data-end="{e(it["e"])}"><span class="ribbon{soon}">{e(st)}</span>'
            f'<h3 class="sale-name">{title}</h3><p class="sale-date">{e(it["when"])}</p>{note}<span class="tag">{e(name)}</span>' + (f'<span class="tag">確認日 {e(checked)}</span>' if checked else "")
            + f'<br>{more}{affiliate.lines(links)}</article>')


def genre_sale_items(ctx: "Ctx", gid: str) -> tuple[list[dict], list[dict]]:
    """(the malls' sales that are open or coming, the genre's shops' own sales that are open or coming): the malls' sales belong to every genre."""
    at = ctx.at
    malls = [s for s in ctx.sales if state(s, at) != "終了"][:4]
    brands = [it for it in ctx.sched if it["kind"] == "confirmed" and it["mall"] in genres.GENRES[gid]["brands"] and not schedule.over(it, at.date())]
    brands.sort(key=lambda it: (it["s"], it["title"]))
    return malls, brands


def genre_affiliate(gid: str, nxt: str) -> str:
    """The malls' own pages for the genre, each on its own line with the PR mark (a mall's link never shares a line with another mall's).  The shops' programmes sit on their own rows."""
    g = genres.GENRES[gid]
    links = [affiliate.rakuten_link(affiliate.RAKUTEN_DEFAULT, "楽天市場のイベント一覧のページを見る")]
    if g["amazon"]:
        links.append(affiliate._link("amazon", affiliate.amazon_search_href(g["amazon"]), f"Amazonで{g['amazon']}を探す"))
    else:
        links.append(affiliate._link("amazon", affiliate.amazon_href(affiliate.AMAZON_DEFAULT), "Amazonのセール会場のページを見る"))
    links.append(affiliate._link("vc", affiliate.vc_href(affiliate.VC_PID["yahoo"], affiliate.YAHOO_GUIDE), "Yahoo!ショッピングのキャンペーン案内を見る", "yahoo"))
    return ('<section class="content-block"><h2>次に、モールで探す</h2><p>' + e(nxt) + '</p><p>3つのモールの企画のページです。商品の価格は、このページには出していません。</p>'
            + affiliate.lines(links) + affiliate.disclosure() + "</section>")


def genre_body(ctx: "Ctx", gid: str) -> str:
    """The body of a genre page (the kit's 'category' template): intro, the sales that belong to it, the shop / product pages under it, what to check, the malls' pages."""
    at = ctx.at
    c = ctx.cat_by_id[gid]
    malls, brands = genre_sale_items(ctx, gid)
    blocks = "".join(brand_block(it, at) for it in brands) + "".join(sale_block(s, at) for s in malls)
    sales = '<div class="sale-blocks">' + blocks + "</div>" if blocks else notice("このジャンルの日程を、確認できたものから載せます。未発表の予定は推測しません。")
    kids = (ctx.children("/kaden/") if gid == "electronics" else []) + ctx.product_cards(gid)
    articles = article_cards(kids) if kids else notice("このジャンルのショップ・商品ごとのページは、公式ページで確認できたものから順に足します。")
    tail = f'<div class="wrap page-content"><p class="cal-homelink">{link("/calendar/", "セールの日付は、月間カレンダーにあります")}</p></div>'
    return genre_lead_links(gid) + template("category", intro=paragraphs(c["intro"]), image=category_card(c, anchor=False), sales=sales, checks=checks(c["checks"]), articles=articles) + genre_extra(ctx, gid) + tail


def genre_partners(gid: str) -> str:
    items = [x for x in genres.PARTNERS.get(gid, []) if affiliate.publishable({"kind": "vc" if x[0].startswith("vc") else x[0], "key": x[1]})]
    if not items:
        return ""
    links = [affiliate._link("a8", affiliate.a8_href(key), label, key) if kind == "a8" else affiliate._link("vc", affiliate.vc_text_href(affiliate.VC_PID[key]), label, key) for kind, key, label in items]
    return ('<section class="content-block"><h2>各社のサイトで探す</h2><p>日程と数字は、上の表のとおりです。ここは、各社のサイトへの入り口です。</p>' + affiliate.lines(links) + "</section>")


LOHACO_LINK = {"k": "yahoo", "url": "https://lohaco.yahoo.co.jp/", "label": "Yahoo!ショッピングのLOHACOのページを見る"}
GENRE_LEAD_LINKS = {      # the shop named in the genre page's lead -> its link (the same form as the rows of its product page)
    "daily": [("LOHACO", LOHACO_LINK)], "food": [("LOHACO", LOHACO_LINK)],
    "fashion": [("DHCファッション", {"k": "vc", "key": "dhc", "url": "https://www.dhc.co.jp/contents/fashion/page_lp_fashion_web_sale.html", "label": "DHCファッションのセールのページを見る"})],
    "beauty": [("DHC", {"k": "vc", "key": "dhc", "url": "https://www.dhc.co.jp/goods/campaign.jsp", "label": "DHCのキャンペーンのページを見る"})],
}


def genre_lead_links(gid: str) -> str:
    specs = [spec for _, spec in GENRE_LEAD_LINKS.get(gid, [])]
    if not specs:
        return ""
    links = affiliate.product_links({"slug": "", "crumb": ""}, {"name": "", "aff": specs})
    return '<div class="wrap page-content">' + affiliate.disclosure() + affiliate.lines(links) + "</div>"


def genre_extra(ctx: "Ctx", gid: str) -> str:
    return '<div class="wrap page-content">' + genre_partners(gid) + genre_affiliate(gid, ctx.cat_by_id[gid]["next"]) + "</div>"


# ------------------------------------------------------------------ the calendars (schedule.py has the data and the month grid)
MALL_CAL_TEXT = {
    "rakuten": ("楽天市場のセールカレンダー|お買い物マラソン・スーパーSALEの日程", "楽天市場の確定したセール日程と、スーパーSALE・ブラックフライデー・初売りの例年の時期の予想、5と0のつく日・ワンダフルデーの定例を、月ごとに見られます。",
                "スーパーSALE、お買い物マラソン、ブラックフライデー、初売りと、5と0のつく日、ワンダフルデー。楽天市場の日程だけを並べています。"),
    "amazon": ("Amazonのセールカレンダー|プライムデー・ブラックフライデーの日程", "Amazonのプライムデー・プライム感謝祭・ブラックフライデー・初売りなどの確定した日程と、例年の時期の予想を、月ごとに見られます。",
               "プライムデー、プライム感謝祭、ブラックフライデー、新生活セール、初売り。Amazonの日程だけを並べています。"),
    "yahoo": ("Yahoo!ショッピングのセールカレンダー|超PayPay祭・5のつく日の日程", "Yahoo!ショッピングの超PayPay祭・ブラックフライデーなどの確定した日程と、5のつく日・ファーストデイ・感謝デーなどの定例を、月ごとに見られます。",
              "超PayPay祭、ブラックフライデー、5のつく日、ファーストデイ、ヤフショ感謝デー。Yahoo!ショッピングの日程だけを並べています。"),
}


def cal_block(ctx: "Ctx", mall: str | None) -> str:
    return schedule.calendar_block(ctx.sched, mall, ctx.at.date()) + f'<script defer src="/assets/kit/scripts/calendar.js?v={ctx.ver}"></script>'


def cal_howto() -> str:
    return ('<section class="content-block"><h2>カレンダーの見方</h2><ul class="checklist">'
            '<li>● 確定は、主催者が日程を発表したものです。発表の内容と、各社のページの表示で確かめています。</li>'
            '<li>◇ 例年の予想は、まだ発表がないものです。毎年開かれているので、過去の日付をもとに「ごろ」で置いています。決まった日程ではありません。</li>'
            '<li>↻ 毎月の定例は、5と0のつく日のように、毎月同じ日に開かれる企画です。</li>'
            '<li>▲ 発表予定日は、主催者が詳細を公表すると案内した日です。</li></ul>'
            '<p>予想の根拠は、下の表に過去の日付で書いています。過去の日付が確かめられなかったセールは、予想として載せていません。</p></section>')


def calendar_page_body(ctx: "Ctx") -> str:
    cards = article_cards([{"href": schedule.CAL_PATH[m], "title": MALL_CAL_TEXT[m][0].split("|")[0], "description": MALL_CAL_TEXT[m][2], "label": "モール別"} for m in schedule.MALLS])
    return ('<div class="wrap page-content cal-wrap">' + notice("日付ごとに、楽天・Amazon・Yahoo!ショッピングと、そのほかの大手EC・ブランド直販EC・WEBサービスのセールを、1つのカレンダーに並べています。赤い●は確定、破線の◇は例年の予想です。") + cal_howto()
            + '<section class="content-block"><h2>これから開かれる企画</h2>' + schedule.upcoming_table(ctx.sched, None, ctx.at.date()) + "</section>"
            + '<section class="content-block"><h2>全ショップの月間カレンダー</h2>' + cal_block(ctx, None) + "</section>"
            + '<section class="content-block"><h2>モールごとのカレンダー</h2>' + cards + "</section>"
            + '<section class="content-block"><h2>毎月の定例</h2>' + schedule.regular_table(ctx.sched, None)
            + '</section><section class="content-block"><h2>例年の予想と、その根拠</h2>' + schedule.basis_table(ctx.sched, None) + "</section></div>")


def mall_calendar_body(ctx: "Ctx", mall: str) -> str:
    title = schedule.MALLS[mall][0]
    regular = schedule.regular_table(ctx.sched, mall)
    reg_html = (f'<section class="content-block"><h2>{e(title)}の毎月の定例</h2>{regular}</section>' if regular
                else f'<section class="content-block"><h2>{e(title)}の毎月の定例</h2>{notice(title + "で、毎月同じ日に開かれる定例の企画は、確認できていません。")}</section>')
    return ('<div class="wrap page-content cal-wrap">' + notice(f"{title}の予定だけを並べたカレンダーです。赤い●は確定、破線の◇は例年の予想です。") + cal_howto()
            + f'<section class="content-block"><h2>{e(title)}のこれから開かれる企画</h2>{schedule.upcoming_table(ctx.sched, mall, ctx.at.date())}</section>'
            + f'<section class="content-block"><h2>{e(title)}の月間カレンダー</h2>' + cal_block(ctx, mall) + "</section>" + reg_html
            + f'<section class="content-block"><h2>{e(title)}の例年の予想と、その根拠</h2>{schedule.basis_table(ctx.sched, mall)}</section>'
            + '<section class="content-block"><h2>関連するページ</h2>' + article_cards([
                {"href": schedule.MALL_PAGE[mall], "title": f"{title}のセールの解説", "description": "セールごとの条件と、確かめたいことをまとめています。", "label": "解説"},
                {"href": "/calendar/", "title": "全モールの月間カレンダー", "description": "3つのモールの予定を、日付ごとに並べて見られます。", "label": "全モール"}]) + "</section></div>")


def mall_calendar_teaser(ctx: "Ctx", mall: str) -> str:
    title = schedule.MALLS[mall][0]
    return (f'<div class="wrap page-content"><div class="section-head"><h2>{e(title)}のセールカレンダー</h2></div>'
            f'<p>{e(title)}の確定した日程、例年の予想、毎月の定例を、月ごとのカレンダーにまとめています。</p>{link(schedule.CAL_PATH[mall], title + "の月間カレンダーを見る")}</div>')


def mall_index_body(ctx: Ctx) -> str:
    cards = "".join(f'<article><span class="num">モール・公式ストア</span><h2>{e(MALL_TITLE[m["id"]])}</h2>{paragraphs([ctx.by_path[MALL_PATH[m["id"]]]["answer"]])}'
                    f'{link(MALL_PATH[m["id"]], "日程と条件を見る")} {link(schedule.CAL_PATH[m["id"]], "月間カレンダーを見る")}</article>' for m in ctx.malls if m["id"] in MALL_PATH)
    return template("mall-index", malls=f'<div class="template-grid">{cards}</div>')


def articles_body(ctx: Ctx) -> str:
    items = [ctx.card(p["path"]) for p in ctx.content if p.get("kind") in ("analysis", "article") and p["path"] != "/corrections/"]
    return template("article-index", intro=paragraphs(["数字の大きさだけで決めないための確認メモです。"]), articles=article_cards(items))


def store_row(pr: dict, st: dict) -> str:
    """One store of a product page, in the prototype's row (2026-11-14): icon, name, the one headline figure (a rate, an amount off or a perk; never a price), the check day, the official button.
    The detailed conditions stay under 'details'.  The order is the data's (fixed: official store, Rakuten, Yahoo!, Amazon); nothing here sorts or ranks."""
    hl = st.get("headline") or {}
    if hl.get("big"):
        disc = f'<p class="discount">{"<small>" + e(hl["pre"]) + "</small>" if hl.get("pre") else ""}{e(hl["big"])}{"<small>" + e(hl["post"]) + "</small>" if hl.get("post") else ""}</p>'
    elif hl.get("text"):
        disc = f'<p class="discount none">{e(hl["text"])}</p>'
    else:
        disc = ""
    note = f'<p class="discount-note">{e(hl["note"])}</p>' if hl.get("note") else ""
    aff = affiliate.lines(affiliate.product_links(pr, st))
    return (f'<article class="store-row"><div class="store-row-top"><div class="icon" aria-hidden="true">{e(st.get("icon") or "🏬")}</div>'
            f'<div class="main"><p class="store-name">{e(st["name"])}<span class="tag">{e(st["tag"])}</span></p>{disc}{note}<p class="checked">確認日 {e(st["checked"])}</p></div></div>'
            f'<details><summary>条件の詳しい内容</summary>{facts_dl(st["rows"])}</details>{aff}</article>')


def fit_box(fit: dict | None) -> str:
    """'向き・不向き' of the prototype: who each way of buying suits and who it does not.  Written from the rows of the stores; no store is called the best."""
    if not fit:
        return ""
    def ul(items):
        return "<ul>" + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>"
    out = f'<section class="fit-box"><h2>{e(fit["h2"])}</h2>'
    if fit.get("suits"):
        out += "<h3>向いている人</h3>" + ul(fit["suits"])
    if fit.get("not_suits"):
        out += "<h3>向かない場合</h3>" + ul(fit["not_suits"])
    return out + "</section>"


def product_title(pr: dict) -> str:
    """The product page's own name for a link: its h1 without the line break."""
    return re.sub(r"<br\s*/?>", "", pr["h1_html"])


def related_text(pr: dict) -> str:
    """The words of a link to a product page from another product page: its own 'related_text' (it names no advertiser: a page that names an affiliated advertiser must carry that advertiser's affiliate link)."""
    return pr.get("related_text") or product_title(pr)


def related_products(ctx: Ctx, pr: dict) -> str:
    """'関連するページ' of a product page, made from the data: the other product pages of its genre and of the neighbouring genres (genres.NEIGHBOURS).
    The relation is symmetric, so every listed page lists this one back (the linkage gate's 'related-oneway' stays empty)."""
    near = genres.related_genres(pr["category"])
    rel = [o for o in ctx.products if o["slug"] != pr["slug"] and o["category"] in near]
    rel.sort(key=lambda o: (o["category"] != pr["category"], o["category"], o["slug"]))
    if not rel:
        return ""
    return ('<h2>関連するページ</h2>\n<ul class="links">' + "".join(
        f'<li><a href="{e(genres.GENRE_PATH[o["category"]] + o["slug"] + "/")}">{e(related_text(o))}</a></li>' for o in rel) + "</ul>")


def product_pages(ctx: Ctx, base_head: str) -> dict:
    out = {}
    for pr in ctx.products:
        gid = pr["category"]
        path = f"{genres.GENRE_PATH[gid]}{pr['slug']}/"
        stores = ""
        for st in pr["stores"]:
            stores += store_row(pr, st)
        stores = f'<div class="store-rows">{stores}</div>'
        fit = fit_box(pr.get("fit"))
        body = template("product", intro=paragraphs([pr["lead"]]), meta=f'<p class="meta-line">{e(pr["meta"])}</p>',
                        stores_h2=e(pr["stores_h2"]), stores=stores, note=fit + notice(pr["note"]) + related_products(ctx, pr) + (affiliate.lines(affiliate.product_links(pr, {"aff": pr["note_aff"], "name": ""})) if pr.get("note_aff") else "") + (affiliate.disclosure() if (pr.get("note_aff") or any(st.get("aff") or st["name"].startswith("Amazon") for st in pr["stores"])) else ""),
                        calc_big=e(pr.get("calc_big", "価格の比べ方")), calc_text=e(pr.get("calc_text", "割引率・ポイント・特典は、条件を満たしたときの数字です。実質価格は、計算のページで確かめられます。")),
                        howto_h2=e(pr.get("howto_h2", "確認のしかた")), howto="".join(f"<p>{e(x)}</p>" for x in pr.get("howto", ["各行の確認日と公式ページで、いまも同じか見てから買います。終わった企画は、更新のときに外します。"])),
                        related="<h2>関連するセール</h2>" + sales_grid([s for s in ctx.sales if state(s, ctx.at) != "終了"][:4], ctx.at, block=True))
        title = f'{pr["title"]} | {ctx.cfg["site_name"]}'
        desc = pr["lead"].split("。")[0] + "。" + pr["lead"].split("。")[1] + "。"
        head = base_head
        head = re.sub(r"<title>.*?</title>", lambda m: f"<title>{e(title)}</title>", head, flags=re.S)
        head = re.sub(r'(<meta name="description" content=")[^"]*(">)', lambda m: m.group(1) + e(desc) + m.group(2), head)
        head = re.sub(r'(<meta property="og:title" content=")[^"]*(">)', lambda m: m.group(1) + e(title) + m.group(2), head)
        head = re.sub(r'(<meta property="og:description" content=")[^"]*(">)', lambda m: m.group(1) + e(desc) + m.group(2), head)
        url = ctx.cfg["site_url"].rstrip("/") + path
        head = re.sub(r'(<link rel="canonical" href=")[^"]*(">)', lambda m: m.group(1) + e(url) + m.group(2), head)
        head = re.sub(r'(<meta property="og:url" content=")[^"]*(">)', lambda m: m.group(1) + e(url) + m.group(2), head)
        head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", head, flags=re.S)
        trail = [("トップ", "/"), ("商品別の買い時", "/buytime/"), (genres.GENRES[gid]["crumb"], genres.GENRE_PATH[gid]), (pr["crumb"], None)]
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, **({"item": ctx.cfg["site_url"].rstrip("/") + h} if h else {})} for i, (n, h) in enumerate(trail)]}
        head += '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
        site_org = {"@type": "Organization", "name": ctx.cfg["site_name"], "url": ctx.cfg["site_url"].rstrip("/") + "/"}
        art = {"@context": "https://schema.org", "@type": "Article", "headline": product_title(pr), "inLanguage": "ja", "mainEntityOfPage": url,
               "dateModified": pr.get("checked", ""), "author": site_org, "publisher": site_org}      # the page's own words only; no date of first publication is kept, so none is claimed
        head += '<script type="application/ld+json">' + json.dumps(art, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
        out[path.strip("/") + "/index.html"] = wrap(ctx, path, head, crumbs_html(trail), banner(pr["kicker"], pr["h1_html"], pr["sub"]), body, pr.get("checked", ""), "product")
    return out


def wrap(ctx: Ctx, path: str, head: str, breadcrumb: str, heading: str, body: str, updated: str, page_type: str) -> str:
    GENERAL = "公式の発表をはじめとする複数の情報をもとにしています。"
    if page_type != "404":          # owner 2026-11-15 (D26): no named source on a page; one general sentence instead
        body = re.sub(r'<p class="credit">出典:.*?</p>', f'<p class="credit">{GENERAL}</p>', body, flags=re.S)
        if GENERAL not in body and ('class="cal-' in body or page_type in ("home", "mall", "genre", "product")):
            body += f'<p class="credit">{GENERAL}</p>'
    if page_type != "404":          # owner 2026-11-22: Rakuten motion widget on every page (rakuten_widget.py)
        body = rakuten_widget.inject(body)
        body += affiliate.foot_note()      # owner 2026-12-04: the one advertising notice of a page, at its foot
    demo = ctx.set["demo"]
    bar = ""
    if demo:
        bar = '<div class="demo-bar"><strong>公開前の確認用ページ</strong> 検索エンジンには登録されません ／ ' + e(fmt(ctx.at.isoformat(timespec="seconds"), True)) + " 日本時間を基準に表示</div>"
    html = template("base", head=head_html(head, demo), ver=ctx.ver, nav=nav_html(path), site_name=e(ctx.cfg["site_name"]), demo_banner=bar,
                    breadcrumb=f'<div class="wrap">{breadcrumb}</div>' if breadcrumb else "", heading=heading, body=body, updated=e(updated), page_type=e(page_type))
    return absolutize(html)


def apply(pages: dict, content: list, cfg: dict, spec: dict, site_dir) -> dict:
    ctx = Ctx(pages, content, cfg, site_dir)
    s = ctx.set
    if not s["demo"]:
        if not s["base_url"].startswith("https://") or not s.get("publication_reviewed"):
            raise ValueError("redesign: demo=false needs base_url (https) and publication_reviewed=true in sites/kaidoki/redesign/site.json")
        if s["base_url"].rstrip("/") != cfg["site_url"].rstrip("/"):
            raise ValueError("redesign: base_url differs from config.json site_url")
    out = dict(pages)
    base_head = None
    path_of = {("index.html" if p["path"] == "/" else p["path"].strip("/") + "/index.html"): p["path"] for p in content}
    path_of.update({"about/index.html": "/about/", "privacy/index.html": "/privacy/", "contact/index.html": "/contact/", "404.html": "/404.html"})
    for rel, html in pages.items():       # any other page of the pipeline (the contact form's thanks page, ...) is wrapped the same way, by its address
        if rel not in path_of and isinstance(html, str) and rel.endswith(".html") and html.startswith("<!doctype") and '<main class="wrap">' in html:
            path_of[rel] = "/" + rel
    for rel, path in path_of.items():
        html = pages.get(rel)
        if html is None:
            raise ValueError(f"redesign: {rel} was not built")
        pg = parse(html)
        if path == "/kaden/":
            base_head = pg["head"]
        if path == "/404.html":
            body = template("404", links=link("/", "トップへ戻る", "btn btn-red") + link("/calendar/", "セール日程を見る", "btn btn-light"))
            out[rel] = wrap(ctx, path, pg["head"], "", banner("404", pg["h1"], "ページが移動・削除されたときの案内です。" if not pg["desc"] else pg["desc"]), body, cfg.get("updated", ""), "404")
            continue
        body = native_body(ctx, path, pg)
        if path == "/":
            full = body
            out[rel] = wrap(ctx, path, pg["head"], "", "", full, ctx.by_path["/"]["updated"], "home")
            continue
        text = pg["answer"] or pg["desc"]
        trail = [("トップ", "/")] + (pg["crumbs"][1:] if pg["crumbs"] and pg["crumbs"][0][1] == "/" else pg["crumbs"]) if pg["crumbs"] else [("トップ", "/"), (re.sub(r"<[^>]+>", "", pg["h1"]), None)]
        page_type = "doc"
        if path in MALL_PATH.values():
            page_type = "mall"
        elif path == "/kaden/":
            page_type = "genre"
        if body is None:
            full = kit_doc(ctx, path, pg["rest"])
        else:
            full = body + kit_doc(ctx, path, pg["rest"])
            page_type = page_type if page_type in ("mall", "genre") else "kit"
        upd = ctx.by_path[path]["updated"] if path in ctx.by_path else (cfg.get("updated") or spec.get("updated", ""))
        out[rel] = wrap(ctx, path, pg["head"], crumbs_html([(a, b) for a, b in trail]), banner(label_of(path), pg["h1"], html_unescape(text)), full, upd, page_type)
    # pages the kit adds
    if base_head is None:
        raise ValueError("redesign: the /kaden/ page is missing")
    for rel, body_fn, path, title, desc, label in (
            ("malls/index.html", mall_index_body, "/malls/", "モール・公式ストアから探す", "楽天市場・Amazon・Yahoo!ショッピングのセール日程と参加条件を、モールごとに見られます。各モールの開催中と次の予定、解説、全モールの月間カレンダーへ進めます。", "モール別"),
            *[(f"calendar/{m}/index.html", lambda c, m=m: mall_calendar_body(c, m), schedule.CAL_PATH[m], MALL_CAL_TEXT[m][0], MALL_CAL_TEXT[m][1], "モール別カレンダー") for m in schedule.MALLS],
            ("articles/index.html", articles_body, "/articles/", "買う前の確認メモ", "セールの日程の読み方と、ポイント・上限・条件の確かめ方をまとめた解説ページの一覧です。買う前に見ておきたい点を、ページごとに確認日つきで読めます。", "調査・検証")):
        head = base_head
        head = re.sub(r"<title>.*?</title>", lambda m, t=title: f"<title>{e(t)} | {e(cfg['site_name'])}</title>", head, flags=re.S)
        head = re.sub(r'(<meta name="description" content=")[^"]*(">)', lambda m, d=desc: m.group(1) + e(d) + m.group(2), head)
        head = re.sub(r'(<meta property="og:title" content=")[^"]*(">)', lambda m, t=title: m.group(1) + e(t) + m.group(2), head)
        head = re.sub(r'(<meta property="og:description" content=")[^"]*(">)', lambda m, d=desc: m.group(1) + e(d) + m.group(2), head)
        url = cfg["site_url"].rstrip("/") + path
        head = re.sub(r'(<link rel="canonical" href=")[^"]*(">)', lambda m, u=url: m.group(1) + e(u) + m.group(2), head)
        head = re.sub(r'(<meta property="og:url" content=")[^"]*(">)', lambda m, u=url: m.group(1) + e(u) + m.group(2), head)
        head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", head, flags=re.S)
        trail = [("トップ", "/"), ("セールカレンダー", "/calendar/"), (title.split("|")[0], None)] if path.startswith("/calendar/") else [("トップ", "/"), (title.split("|")[0], None)]
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, **({"item": cfg["site_url"].rstrip("/") + h} if h else {})} for i, (n, h) in enumerate(trail)]}
        head += '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
        out[rel] = wrap(ctx, path, head, crumbs_html(trail), banner(label, e(title.split("|")[0]), desc), body_fn(ctx), spec.get("updated", ""), "kit")
    for gid, g in genres.GENRES.items():
        if gid == "electronics":
            continue
        c = ctx.cat_by_id[gid]
        path, title, desc = g["path"], c["page_title"], c["page_desc"]
        head = base_head
        head = re.sub(r"<title>.*?</title>", lambda m, t=title: f"<title>{e(t)} | {e(cfg['site_name'])}</title>", head, flags=re.S)
        head = re.sub(r'(<meta name="description" content=")[^"]*(">)', lambda m, d=desc: m.group(1) + e(d) + m.group(2), head)
        head = re.sub(r'(<meta property="og:title" content=")[^"]*(">)', lambda m, t=title: m.group(1) + e(t) + m.group(2), head)
        head = re.sub(r'(<meta property="og:description" content=")[^"]*(">)', lambda m, d=desc: m.group(1) + e(d) + m.group(2), head)
        url = cfg["site_url"].rstrip("/") + path
        head = re.sub(r'(<link rel="canonical" href=")[^"]*(">)', lambda m, u=url: m.group(1) + e(u) + m.group(2), head)
        head = re.sub(r'(<meta property="og:url" content=")[^"]*(">)', lambda m, u=url: m.group(1) + e(u) + m.group(2), head)
        head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", head, flags=re.S)
        trail = [("トップ", "/"), ("商品別の買い時", "/buytime/"), (g["crumb"], None)]
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, **({"item": cfg["site_url"].rstrip("/") + h} if h else {})} for i, (n, h) in enumerate(trail)]}
        head += '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
        out[path.strip("/") + "/index.html"] = wrap(ctx, path, head, crumbs_html(trail), banner("ジャンル", c["page_h1"], c["page_desc"]), genre_body(ctx, gid), spec.get("updated", ""), "genre")
    out.update(product_pages(ctx, base_head))
    for name in [n for n in out if n.endswith(".html")]:
        out[name] = schedule.link_tables(out[name], ctx.sched)
    # the kit's own files
    for sub in ("styles", "scripts", "assets"):
        for f in sorted((HERE / "static" / sub).iterdir()):
            out[f"assets/kit/{sub}/{f.name}"] = f.read_bytes() if f.suffix == ".webp" else f.read_text(encoding="utf-8")
    return out


def html_unescape(s: str) -> str:
    import html
    return html.unescape(s)
