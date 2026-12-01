"""楽天モーションウィジェットを、saichin の全ページ(広告を出さないページを除く)に共通で入れる(オーナー指示 2026-11-22。計画 docs/office/RAKUTEN_WIDGET_PLAN_2026-11-22.md)。
2026-12-01(オーナー指示): 部品は楽天の管理画面で取得したコードのまま(sokuhou/rakutenwidget.py)。幅や位置で型を切り替えない。
置き場所: ①リード直後 ②本文の中ほど(h2が6つ以上の長いページだけ) ③最後・関連ページの前。1ページ最大3つ。『PR』を真上に大きめに出す。ポップアップ・固定の帯なし。
商品情報はリポジトリにも出力にも保存しない。layout() が本文(body)に対して呼ぶ。
AdSense のコードと ads.txt には触らない。広告を出さないページ(NO_ADS_PATHS と運営者情報・プライバシー)にはウィジェットも出さない。CSS は assets/style.css の .rk-ad。"""
from __future__ import annotations

import re

from sokuhou.rakutenwidget import slot_box

MARK = 'class="rk-ad"'
MAX_PER_PAGE = 3
MIDDLE_MIN_H2 = 6
# 広告(AdSense・楽天)を出さないページ。build.NO_ADS_PATHS に加えて、法的な固定ページ。
EXTRA_SKIP = {"/about/", "/privacy/"}


def block(i: int = 0, n: int = 1) -> str:
    return f'<aside {MARK} aria-label="広告"><p class="rk-pr">PR</p>' + slot_box(i, n) + '</aside>\n'


def _slots(t: str) -> list[int]:
    """Character offsets in body t where a widget goes, in page order (at most MAX_PER_PAGE)."""
    h1 = t.find("</h1>")
    start = h1 if h1 >= 0 else 0
    m = re.search(r'<p class="lead">.*?</p>', t[start:], re.S)
    if m:
        first = start + m.end()
        if t[first:first + 1] == "\n":
            first += 1
    elif h1 >= 0:
        first = h1 + len("</h1>")
    else:
        return []
    h2s = [first + x.start() for x in re.finditer(r"<h2[^>]*>", t[first:])]
    related = next((p for p in h2s if t.startswith("<h2>関連ページ</h2>", p)), None)
    last = related if related is not None else len(t)
    body_h2 = [p for p in h2s if p < last]
    pos = [first]
    if len(body_h2) >= MIDDLE_MIN_H2:
        pos.append(body_h2[len(body_h2) // 2])
    pos.append(last)
    return sorted(set(pos))[:MAX_PER_PAGE]


def applies(path: str, no_ads: set[str]) -> bool:
    return path not in no_ads and path not in EXTRA_SKIP


def add(path: str, body: str, no_ads: set[str]) -> str:
    """body with the widgets put in; unchanged if the page shows no ads or already has them."""
    if not applies(path, no_ads) or MARK in body:
        return body
    slots = _slots(body)
    for i in range(len(slots) - 1, -1, -1):           # from the back, so earlier offsets stay valid
        body = body[:slots[i]] + block(i, len(slots)) + body[slots[i]:]
    return body
