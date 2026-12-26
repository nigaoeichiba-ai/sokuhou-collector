"""sitemap.xml の <lastmod> を、ビルドした日ではなく「そのページの中身が変わった日」にする(2026-12-18。minna・yorokobu と同じ考え方)。

日付の決め方:
  県のページ   … 型(表や節)を最後に直した日。そのあとに新しい額の発効日が来ていれば、発効日(状態の表示が変わる)
  解説         … 内容の確認日(verified)。確認日のあとに直したページは CHANGED
  地方・年度別 … 型を最後に直した日(CHANGED)
  一覧・トップ … 本文から張っている、上の日付を持つページのうち、いちばん新しい日
  どれにも当たらないページ … <lastmod> を書かない(分からない日付は出さない)

県・地方・年度別・解説の型を直したら、CHANGED の日付も直す。
"""
from __future__ import annotations

import re

from sites.saichin import content

# 型を最後に直した日(git の記録から)。
CHANGED = {
    "pref": "2026-12-26",      # パート・アルバイトの時給の節
    "pref_before_gap_line": "2026-12-14",   # 隣県の表
    "area": "2026-12-09",      # 1,500円に届く年度の表
    "year": "2026-12-07",      # /history/<年度>/
    "/guide/what-is/": "2026-12-17",
    "/guide/below/": "2026-12-07",
    "/guide/wall/": "2026-12-21",   # 出典の団体名を本文から外した
    "/guide/raise/": "2026-12-21",
    "/saitama/": "2026-12-26",   # パート・アルバイトの時給の節
    "/hyogo/": "2026-12-26",     # テスト: test_saichin_lastmod
}
DATA_FY = 2026   # CHANGED の日付を決めたときの、最新の年度

_URL = re.compile(r"<url><loc>([^<]+)</loc>(?:<lastmod>[^<]*</lastmod>)?</url>")
_MAIN = re.compile(r"<main[^>]*>(.*?)</main>", re.S)
_HREF = re.compile(r'href="(?:https://saichin-sokuho\.com)?(/[^"#?]*/)"')


def own_dates(d: dict) -> dict[str, str]:
    """{URL の道: 日付} 自分の日付を持つページ。"""
    today = d["fetched_date"]
    out: dict[str, str] = {}
    for r in d["rows"]:
        eff = r["effective_date"]
        held = r["slug"] in ("saitama", "hyogo") and today < "2026-12-27"   # 男女差の1行がまだ出ていない(build.GAP_LINE_HELD)
        base = CHANGED["pref_before_gap_line"] if held else CHANGED["pref"]
        day = max(base, eff) if eff <= today else base
        if r["history"][-1]["fy"] > DATA_FY:   # 新しい年度の額が入った: 取得日がいちばん確かな日
            day = today
        out[f"/{r['slug']}/"] = max(day, CHANGED.get(f"/{r['slug']}/", ""))
        out[f"/area/{r['region_slug']}/"] = CHANGED["area"]
    for h in d["rows"][0]["history"]:
        out[f"/history/{h['fy']}/"] = CHANGED["year"]
    for g in content.GUIDES:
        path = f"/guide/{g['slug']}/"
        out[path] = max(g.get("verified", content.VERIFIED_AT), CHANGED.get(path, ""))
    out["/check/"] = content.CHECK_VERIFIED_AT
    return out


def page_date(path: str, html: str, own: dict[str, str]) -> str | None:
    if path in own:
        return own[path]
    m = _MAIN.search(html)
    days = [own[h] for h in _HREF.findall(m.group(1) if m else "") if h in own]
    return max(days) if days else None


def apply(sitemap: str, pages: dict, base: str, own: dict[str, str]) -> str:
    """作った sitemap.xml の日付を、ページごとの日付に置き換える。"""
    base = base.rstrip("/")

    def one(m: re.Match) -> str:
        loc = m.group(1)
        path = loc[len(base):]
        html = pages.get(path.lstrip("/") + "index.html", "")
        day = page_date(path, html if isinstance(html, str) else "", own)
        return f"<url><loc>{loc}</loc>" + (f"<lastmod>{day}</lastmod>" if day else "") + "</url>"

    return _URL.sub(one, sitemap)


def same_day_problem(sitemap: str, least: int = 20) -> str | None:
    """全ページが同じ日付のサイトマップ(ビルド日をそのまま書いた形)なら、その説明。"""
    days = re.findall(r"<lastmod>([^<]+)</lastmod>", sitemap)
    if len(days) >= least and len(set(days)) == 1:
        return f"サイトマップの {len(days)} ページの lastmod が、すべて {days[0]} です(ページごとの日付になっていません)"
    return None
