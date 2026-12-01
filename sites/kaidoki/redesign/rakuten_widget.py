"""Rakuten motion widget (owner 2026-11-22, 2026-11-23; docs/office/RAKUTEN_WIDGET_PLAN_2026-11-22.md): at most three blocks per page, put in by wrap() for every page but the 404.

2026-12-01 (owner): the code is the one the tool gave, as it is (sokuhou/rakutenwidget.py); no switching by screen width or position.
Places: after the lead (before the 2nd content block), in the middle of a long page, and before the related-article list (or at the end).
Each block is alone (no other mall's link inside), with a large 'PR' above it. No product data is stored here: the widget draws its own."""
from __future__ import annotations

import re

from sokuhou.rakutenwidget import slot_box


def block(i: int = 0, n: int = 1) -> str:
    return ('<aside class="rk-widget" aria-label="広告(楽天市場)"><p class="rk-pr"><span class="pr-chip">PR</span>楽天市場のおすすめ(広告)</p>'
            + slot_box(i, n) + '</aside>')


CANDIDATE = re.compile(r'<section class="(?:content-block|section)[ "]')
RELATED = re.compile(r'<h2[^>]*>[^<]*</h2>\s*<div class="article-links"')
CREDIT = re.compile(r'<p class="credit">')
MIN_FOR_MIDDLE = 7


def inject(body: str) -> str:
    cands = [m.start() for m in CANDIDATE.finditer(body)]
    credit = CREDIT.search(body)
    tail = credit.start() if credit else len(body)
    pos: list[int] = []
    pos.append(cands[1] if len(cands) >= 2 else tail)
    if len(cands) >= MIN_FOR_MIDDLE:
        pos.append(cands[len(cands) // 2])
    rel = RELATED.search(body)
    if rel:
        end = rel.start()
    elif len(cands) >= MIN_FOR_MIDDLE and 'class="section' in body[cands[0]:cands[0] + 40]:
        end = cands[-2]                       # the home page: before its second-last section
    else:
        end = tail
    if end <= pos[-1]:                     # the credit line sits above the places already used: put the last block at the very end
        end = len(body)
    pos.append(end)
    keep: list[int] = []
    for p in pos:                             # in order, one block per place
        if not keep or p > keep[-1]:
            keep.append(p)
    for i in range(len(keep) - 1, -1, -1):
        body = body[:keep[i]] + block(i, len(keep)) + body[keep[i]:]
    return body
