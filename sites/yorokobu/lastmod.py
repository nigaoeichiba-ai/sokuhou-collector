"""sitemap.xml の <lastmod> を、ビルドした日ではなく「そのページの中身が変わった日」にする(2026-12-16。minna と同じ考え方)。

日付の決め方:
  記事の構造化データを持つページ(読みもの・深掘り・きょうの品・お正月など) … そのページの dateModified(なければ datePublished)
  トップと、1階層の一覧(/read/ など) … 本文から張っている日付つきページのうち、いちばん新しい日
  どれにも当たらないページ … <lastmod> を書かない(分からない日付は出さない)
"""
from __future__ import annotations

import re

_URL = re.compile(r"<url><loc>([^<]+)</loc>(?:<lastmod>[^<]*</lastmod>)?</url>")
_MAIN = re.compile(r"<main[^>]*>(.*?)</main>", re.S)
_HREF = re.compile(r'href="(?:https://yorokobu-present\.com)?(/[^"#?]*/)"')
_MODIFIED = re.compile(r'"dateModified":\s*"(\d{4}-\d{2}-\d{2})')
_PUBLISHED = re.compile(r'"datePublished":\s*"(\d{4}-\d{2}-\d{2})')
_LIST = re.compile(r"^/(?:[^/]+/)?$")


def own_date(html: str) -> str | None:
    m = _MODIFIED.search(html) or _PUBLISHED.search(html)
    return m.group(1) if m else None


def _html(pages: dict, path: str) -> str:
    html = pages.get(path.lstrip("/") + "index.html", "")
    return html if isinstance(html, str) else ""


def page_date(path: str, pages: dict) -> str | None:
    html = _html(pages, path)
    day = own_date(html)
    if day or not _LIST.match(path):
        return day
    m = _MAIN.search(html)
    days = [own_date(_html(pages, h)) for h in set(_HREF.findall(m.group(1) if m else ""))]
    days = [d for d in days if d]
    return max(days) if days else None


def apply(sitemap: str, pages: dict, base: str) -> str:
    """standard_files が作った sitemap.xml の日付を、ページごとの日付に置き換える。"""
    base = base.rstrip("/")

    def one(m: re.Match) -> str:
        loc = m.group(1)
        day = page_date(loc[len(base):], pages)
        return f"<url><loc>{loc}</loc>" + (f"<lastmod>{day}</lastmod>" if day else "") + "</url>"

    return _URL.sub(one, sitemap)


def same_day_problem(sitemap: str, least: int = 20) -> str | None:
    """全ページが同じ日付のサイトマップ(ビルド日をそのまま書いた形)なら、その説明。"""
    days = re.findall(r"<lastmod>([^<]+)</lastmod>", sitemap)
    if len(days) >= least and len(set(days)) == 1:
        return f"サイトマップの {len(days)} ページの lastmod が、すべて {days[0]} です(ページごとの日付になっていません)"
    return None
