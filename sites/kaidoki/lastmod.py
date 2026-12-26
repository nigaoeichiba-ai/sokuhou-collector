"""sitemap.xml の <lastmod> を、ビルドした日ではなく、ページに出している確認日にする(2026-12-19。yorokobu・saichin と同じ考え方)。

生成するページは updated がビルドした日になるので、そのままだと全ページが同じ日付になる。
本文に「確認日」があるページは、いちばん新しい確認日。確認日のないページは <lastmod> を書かない(分からない日付は出さない)。
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

_URL = re.compile(r"<url><loc>([^<]+)</loc>(?:<lastmod>[^<]*</lastmod>)?</url>")
_MAIN = re.compile(r"<main[^>]*>(.*?)</main>", re.S)
_TAG = re.compile(r"<[^>]+>")
_CHECKED = re.compile(r"確認日[\s:：]*(\d{4})(?:/|年)(\d{1,2})(?:/|月)(\d{1,2})")


def page_date(html: str, today: date) -> str | None:
    m = _MAIN.search(html)
    if not m:
        return None
    days = []
    for y, mo, dd in _CHECKED.findall(_TAG.sub(" ", m.group(1))):
        try:
            day = date(int(y), int(mo), int(dd))
        except ValueError:
            continue
        if day <= today:
            days.append(day)
    return max(days).isoformat() if days else None


def apply(sitemap: str, out: Path, base: str, today: date) -> str:
    """書き出したフォルダのページを読んで、sitemap.xml の日付を置き換える。"""
    base = base.rstrip("/")

    def one(m: re.Match) -> str:
        loc = m.group(1)
        f = out / loc[len(base):].lstrip("/") / "index.html"
        day = page_date(f.read_text(encoding="utf-8"), today) if f.is_file() else None
        return f"<url><loc>{loc}</loc>" + (f"<lastmod>{day}</lastmod>" if day else "") + "</url>"

    return _URL.sub(one, sitemap)


_STAMP = re.compile(r"((?:最終更新日|内容更新日)[:：]\s*)\d{4}-\d{2}-\d{2}")
_LD = re.compile(r'("dateModified":\s*")[^"]*(")')
_PUBLISHED = re.compile(r',\s*"datePublished":\s*"([^"]*)"|"datePublished":\s*"([^"]*)",\s*')
_MODIFIED = re.compile(r',\s*"dateModified":\s*"[^"]*"|"dateModified":\s*"[^"]*",\s*')


def stamp_page(html: str, today: date) -> str:
    """ページの更新日の表示と dateModified を、サイトマップと同じ確認日にそろえる(2026-12-26)。

    生成するページの updated はビルドした日なので、直さないと毎日「今日更新した」と出る。
    確認日のないページは、dateModified を書かない(表示の更新日は、そのまま)。
    datePublished は、更新日より後になるもの・ビルドした日のもの(生成の日付)を書かない。
    """
    day = page_date(html, today)
    limit = day or today.isoformat()

    def published(m: re.Match) -> str:
        value = (m.group(1) or m.group(2))[:10]
        return "" if value > limit or (not day and value == limit) else m.group(0)

    html = _PUBLISHED.sub(published, html)
    if day:
        return _LD.sub(rf"\g<1>{day}\g<2>", _STAMP.sub(rf"\g<1>{day}", html))
    return _MODIFIED.sub("", html)


def apply_pages(out: Path, today: date) -> int:
    """書き出したフォルダの全ページに stamp_page をかける。変えた数を返す。"""
    changed = 0
    for f in out.rglob("index.html"):
        old = f.read_text(encoding="utf-8")
        new = stamp_page(old, today)
        if new != old:
            f.write_bytes(new.encode("utf-8"))
            changed += 1
    return changed


def same_day_problem(sitemap: str, least: int = 20) -> str | None:
    """全ページが同じ日付のサイトマップ(ビルド日をそのまま書いた形)なら、その説明。"""
    days = re.findall(r"<lastmod>([^<]+)</lastmod>", sitemap)
    if len(days) >= least and len(set(days)) == 1:
        return f"サイトマップの {len(days)} ページの lastmod が、すべて {days[0]} です(ページごとの日付になっていません)"
    return None
