"""Rakuten motion widget (owner's order 2026-11-22, plan docs/office/RAKUTEN_WIDGET_PLAN_2026-11-22.md): one common block put into every page by build.page().

The widget draws its own products (names, prices, images) inside Rakuten's iframe: nothing of it is stored in this repository or in the output.
The affiliate ID is a public tag.  Each widget is a block of its own (no other mall's link inside it), headed by a visible "PR" chip.  No pop-up, no fixed bar.
At most MAX_WIDGETS per page: after the lead, in the middle of a long page, and at the end (before the related links when the page has such a section).
"""
import re

from sokuhou.rakutenwidget import slot_box

MAX_WIDGETS = 3
# 2026-12-01 (owner): the code is the one the tool gave, as it is (sokuhou/rakutenwidget.py); no switching by screen width or position.
POSITIONS = ("lead", "mid", "end")

# pages with a form or a visitor's own list, and the error page: no widget
SKIP_PATHS = frozenset({"/404.html", "/contact/", "/contact/thanks.html", "/ask/", "/dock/", "/memo/", "/history/", "/favorites/", "/list/"})
SKIP_PREFIXES = ("/ask/",)
MID_MIN_CHARS = 14000          # a page shorter than this gets no middle widget
RELATED_H2 = re.compile(r"関連|ほかの|あわせて|こちらも|次に")
SECTION = re.compile(r"<section\b")


def block(position: str, i: int = 0, n: int = 1) -> str:
    return ('<aside class="rk-widget" data-pos="' + position + '" aria-label="広告"><p class="rk-pr"><span class="pr-chip">PR</span>'
            '<span class="rk-pr-text">楽天市場のおすすめ</span></p>' + slot_box(i, n) + '</aside>')


def eligible(path: str) -> bool:
    return path not in SKIP_PATHS and not path.startswith(SKIP_PREFIXES)


def insert(body: str, path: str) -> str:
    """The page body with up to MAX_WIDGETS widgets in it (unchanged for the pages that take none, and when it already has one)."""
    if not eligible(path) or "rk-widget" in body:
        return body
    h1 = body.find("</h1>")
    secs = [m.start() for m in SECTION.finditer(body) if m.start() > h1] if h1 >= 0 else []
    spots: list[tuple[int, str]] = []
    if secs:
        spots.append((secs[0], "lead"))                                      # right after the lead: before the first section that follows the heading
    else:
        lead = re.search(r'<p class="lead">.*?</p>', body, re.S)
        spots.append(((lead.end() if lead else (h1 + 5 if h1 >= 0 else 0)), "lead"))
    if len(body) >= MID_MIN_CHARS and len(secs) >= 5:
        spots.append((secs[len(secs) // 2], "mid"))
    last = len(body)
    if len(secs) >= 3:
        tail = body[secs[-1]:]
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>", tail, re.S)
        if h2 and RELATED_H2.search(re.sub(r"<[^>]+>", "", h2.group(1))) and secs[-1] > spots[-1][0]:
            last = secs[-1]                                                   # before the related links
    spots.append((last, "end"))
    placed = sorted(spots[:MAX_WIDGETS], key=lambda s: s[0])
    for i in range(len(placed) - 1, -1, -1):
        body = body[:placed[i][0]] + block(placed[i][1], i, len(placed)) + body[placed[i][0]:]
    return body
