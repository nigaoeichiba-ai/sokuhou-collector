"""sitemap.xml の <lastmod> を、ビルドした日ではなく「そのページの中身が変わった日」にする(2026-12-13)。

全ページが毎日「今日」だと、検索エンジンは日付を当てにしなくなり、IndexNow は変わっていないページを毎日送り直す。
日付の決め方:
  絵のページ・セットのページ・旧カテゴリ … その絵・セットを追加した日
  読みもの                                … guides.json の modified(なければ date)
  一覧・トップ・特集など                  … 本文から張っている絵・セット・読みもののうち、いちばん新しい日
  どれにも当たらないページ                … <lastmod> を書かない(分からない日付は出さない)
"""
from __future__ import annotations

import re

_URL = re.compile(r"<url><loc>([^<]+)</loc>(?:<lastmod>[^<]*</lastmod>)?</url>")
_MAIN = re.compile(r"<main[^>]*>(.*?)</main>", re.S)
_HREF = re.compile(r'href="(?:https://minna-no-illust\.com)?(/(?:illust|series|category|guide)/[^/"#?]+/)')


def own_dates(items: list[dict], series: list[dict], guides: list[dict]) -> dict[str, str]:
    """{URL の道: 日付} 自分の日付を持つページ。"""
    out = {f"/illust/{i['id']}/": i["added"] for i in items}
    out.update({s["url"]: s["added"] for s in series})
    for g in guides:
        day = g.get("modified") or g.get("date")
        if day:
            out[f"/guide/{g['slug']}/"] = day
    return out


def page_date(path: str, html: str, own: dict[str, str]) -> str | None:
    if path in own:
        return own[path]
    m = _MAIN.search(html)
    days = [own[h] for h in _HREF.findall(m.group(1) if m else "") if h in own]
    return max(days) if days else None


def apply(sitemap: str, pages: dict, base: str, own: dict[str, str]) -> str:
    """standard_files が作った sitemap.xml の日付を、ページごとの日付に置き換える。"""
    base = base.rstrip("/")

    def one(m: re.Match) -> str:
        loc = m.group(1)
        path = loc[len(base):]
        day = page_date(path, pages.get(path.lstrip("/") + "index.html", ""), own)
        return f"<url><loc>{loc}</loc>" + (f"<lastmod>{day}</lastmod>" if day else "") + "</url>"

    return _URL.sub(one, sitemap)


def same_day_problem(sitemap: str, least: int = 20) -> str | None:
    """全ページが同じ日付のサイトマップ(ビルド日をそのまま書いた形)なら、その説明。"""
    days = re.findall(r"<lastmod>([^<]+)</lastmod>", sitemap)
    if len(days) >= least and len(set(days)) == 1:
        return f"サイトマップの {len(days)} ページの lastmod が、すべて {days[0]} です(ページごとの日付になっていません)"
    return None
