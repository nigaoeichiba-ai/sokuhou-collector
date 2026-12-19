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


def same_day_problem(sitemap: str, least: int = 20) -> str | None:
    """全ページが同じ日付のサイトマップ(ビルド日をそのまま書いた形)なら、その説明。"""
    days = re.findall(r"<lastmod>([^<]+)</lastmod>", sitemap)
    if len(days) >= least and len(set(days)) == 1:
        return f"サイトマップの {len(days)} ページの lastmod が、すべて {days[0]} です(ページごとの日付になっていません)"
    return None
