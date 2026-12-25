"""Shared helpers of the generator of sites/kurashi/content/*.json.

Dates, weekdays and "N days later" are computed here, never typed by hand (the deadlines change every year).
The pages are written in gen/pages_*.py; gen/__init__ writes them to ../content/ and the sources to ../site.json.
"""
from __future__ import annotations

from datetime import date, timedelta

from . import checks

TODAY = date(2026, 11, 3)          # the day the facts were checked against the primary sources
CHECKED = "2026年11月3日"
FIRST_UPDATED = "2026-11-03"   # the day the dates were checked
# the pages whose text changed after that day (the day of the change; the dates in the tables were not re-checked, so data_basis keeps CHECKED).
# site.json "updated" is the newest of these: it is computed, never typed (tests/test_kurashi_affiliate.py)
# 2026-11-13: the pages went into the new design and the checked guides were merged into eleven of them; these pages only changed their frame, so their day stays
UNCHANGED = ("/method/", "/kakutei-shinkoku/hitsuyo/", "/kakutei-shinkoku/kanpu/", "/moving/menkyo-sha/", "/life/", "/month/3/")
REDESIGN_DAY = "2026-11-13"
SEO_DAY = "2026-11-17"   # the style sheets were joined and the end of every <title> was shortened: every page changed that day (the sitemap lastmod follows the page's own day)
# the pages whose title, description or lead answer were rewritten after that (the day of the change)
CHANGED_LATER = {"/": "2026-12-24", "/nenmatsu-nenshi/": "2026-12-24", "/nenmatsu-chosei/": "2026-12-21", "/moving/tenshutsu/": "2026-12-24", "/nengajo/": "2026-12-16", "/furusato/deadline/": "2026-11-28", "/kakutei-shinkoku/": "2026-12-01", "/kakutei-shinkoku/kanpu/": "2026-12-13", "/month/12/": "2026-12-22", "/month/1/": "2026-12-23", "/furusato/one-stop/": "2026-11-28", "/shin-seikatsu/": "2026-11-27", "/life/birth/": "2026-12-16", "/iryouhi-koujo/": "2026-11-28", "/kafun/": "2026-11-27", "/kakutei-shinkoku/furusato/": "2026-11-27", "/kakutei-shinkoku/hitsuyo/": "2026-11-27", "/kakutei-shinkoku/junbi/": "2026-12-13", "/life/": "2026-11-27", "/life/kaigo/": "2026-11-27", "/life/kekkon/": "2026-11-27", "/life/shibo/": "2026-11-27", "/life/taishoku/": "2026-12-18", "/method/": "2026-12-25", "/month/11/": "2026-12-01", "/month/2/": "2026-12-01", "/month/3/": "2026-12-08", "/month/": "2026-11-29", "/moving/": "2026-12-24", "/moving/menkyo-sha/": "2026-11-27"}
EDITED = {}          # kept for readers of the old name: a page's day is FIRST_UPDATED if it is in UNCHANGED, else REDESIGN_DAY (page() below)
SITE_UPDATED = max([SEO_DAY, *CHANGED_LATER.values()])
WD = "月火水木金土日"


def d(y: int, m: int, day: int) -> date:
    return date(y, m, day)


def wd(x: date) -> str:
    return WD[x.weekday()]


def jp(x: date, year: bool = True) -> str:
    """2027年2月16日(火)"""
    return f"{x.year}年{x.month}月{x.day}日({wd(x)})" if year else f"{x.month}月{x.day}日({wd(x)})"


def md(x: date) -> str:
    return f"{x.month}月{x.day}日({wd(x)})"


def plus(x: date, n: int) -> date:
    return x + timedelta(days=n)


# The day counts are never typed or computed here: the page says WHICH deadline (a date), and the build (hooks.py) turns the marker into the number of days from the
# build day (07:00 JST every day), and assets/tools.js corrects it in the reader's browser.  The facts were checked on TODAY / CHECKED; the counts start from the day of the page.
TODAY_MD = "{today}"          # M月D日 of the day the page is built / opened
TODAY_YMD = "{todayy}"        # YYYY年M月D日


def days(x: date) -> str:
    """the number of days from today to x (marker, resolved at build time)"""
    return "{days:%s}" % x.isoformat()


def rel(x: date, past: str = "") -> str:
    """'N日後' (or 'today' / the text for a day that has passed)"""
    return "{rel:%s}" % x.isoformat() if not past else "{rel:%s|%s}" % (x.isoformat(), past)


def weeks(x: date) -> str:
    """whole weeks from today to x"""
    return "{weeks:%s}" % x.isoformat()


def last_day_inclusive(start: date, n: int) -> date:
    """The last day when the first day counts as day 1 (the Family Register Act, art. 43)."""
    return start + timedelta(days=n - 1)


def last_day_exclusive(start: date, n: int) -> date:
    """The last day when the first day is not counted (Civil Code art. 140)."""
    return start + timedelta(days=n)


def a(path: str, text: str) -> str:
    return f'<a href="{path}">{text}</a>'


def para_html(*parts: str) -> str:
    return "<p>" + "".join(parts) + "</p>"


def row_link(text: str, path: str) -> dict:
    return {"text": text, "href": path}


def page(path, kind, parent, title, h1, kw, intent, desc, answer, sections, related, sources, *, secondary=(), basis=None, updated=None, noindex=False):
    updated = updated or (SITE_UPDATED if path == "/" else CHANGED_LATER.get(path, SEO_DAY))
    p = {
        "updated": updated,
        "data_basis": basis or f"{checks.label(checks.checked_day(path))}確認",
        "sources": list(sources),
        "path": path,
        "kind": kind,
        "parent": parent,
        "title": title,
        "h1": h1,
        "primary_kw": kw,
        "secondary_kw": list(secondary),
        "intent": intent,
        "description": desc,
        "answer": answer,
        "sections": sections,
        "related": [{"path": r[0], "text": r[1]} for r in related],
    }
    if noindex:
        p["noindex"] = True
    return p


# The ids of the information sources a page names. Who each one is, its title, its address and its base day are NOT in this public repository (owner 2026-12-01,
# D42): they are in the private folder beside the work folder (gen/checks.py private_dir(), sources.json "site"). A new source: its id here, its record there.
SOURCES = (
    "nta_nencho", "nta_2665", "nta_2675", "nta_2020", "nta_1900", "nta_2030",
    "nta_1120", "nta_1155", "nta_2022", "nta_4205", "nta_tokushu", "soumu_onestop",
    "soumu_deduction", "post_nenga", "egov_koseki", "egov_juki", "egov_jidou", "cfa_jidou",
    "egov_kenpo", "egov_kokuho", "egov_sharyo", "egov_minpo", "egov_toki", "egov_kyujitsu",
    "egov_ginko", "egov_kaigo", "mhlw_ideco", "etax_hours", "nenkin_kojo", "nenkin_r8",
    "nenkin_kanyu", "nenkin_ikuji", "nenkin_hokenryo", "dnc_r9", "kaigokensaku", "digital_moving", "env_kafun",
    "env_kafun2", "post_tenkyo", "npa_onestop",
)


def sources_json() -> dict:
    return {k: {"fetched": "2026-11-03"} for k in SOURCES}
