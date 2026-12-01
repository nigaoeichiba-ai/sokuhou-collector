"""Rakuten motion widgets for the pages of a site whose HTML is made elsewhere (kurashi, shiken, moneyinfo).

Places (at most 3 a page, in page order) are only the BREAKS BETWEEN BLOCKS of the page's own content flow, never inside a block: so a heading wrapper, a table of contents, a hero
or a form is never cut.  The flow is found by going down from <main> while it has fewer than 3 blocks and one block holds nearly all of it.  The places: after the first answer (the
block with the h1 and the lead paragraphs after it), in the middle of a long page (7 or more blocks) and before the last block.  The kinds are the wide one, the tall one and the wide one
(sokuhou/rakutenwidget.slot_box).  A block that a script of the page draws again (an id in `atomic`) is never entered: the widgets go beside it, after it.  Each box is headed by a visible
"PR"; the code is never touched; nothing is hidden.  Nothing of a product is stored: the widget draws its own."""
from __future__ import annotations

import re

from sokuhou.rakutenwidget import slot_box

MAX_PER_PAGE = 3
MARK = 'class="rk-ad"'
MIDDLE_MIN_BLOCKS = 7
SKIP = {"404.html", "contact/thanks.html", "contact/thanks/index.html"}
LEGAL = re.compile(r"(^|/)(about|privacy|contact|policy|terms|tokushoho|404|thanks)(/index)?\.html$|(^|/)google[0-9a-f]+\.html$|(^|/)_versions/")
_MAIN = re.compile(r"(<main\b[^>]*>)(.*?)(</main>)", re.S)
_TAG = re.compile(r"<!--.*?-->|<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*>", re.S)
_VOID = {"img", "br", "hr", "input", "meta", "link", "source", "wbr", "area", "col", "embed", "param", "track"}
_RAW = {"script", "style", "textarea"}
_CONTAINERS = {"div", "section", "article", "main"}
_TAIL = re.compile(r"\b(pager|prevnext|share|breadcrumbs?|crumbs|site-footer|credit)\b")
# the page's own scripts draw these again (shiken): the widgets go beside them, not into them
DEFAULT_ATOMIC = ("exam-page", "guide-page", "guide-content", "home-page", "page-shells")


def widget_block(n: int, total: int, label: str = "広告", ranking: bool = False) -> str:
    """n = position on the page (0 first), total = the number of places."""
    return (f'<aside class="rk-ad" aria-label="{label}" style="margin:28px auto;max-width:760px;text-align:center"><p class="rk-pr" style="margin:0 0 6px;font-size:1.05rem;'
            f'font-weight:700;letter-spacing:.12em">PR</p>{slot_box(n, total, ranking)}</aside>' + chr(10))


def top_blocks(inner: str) -> list[tuple[int, int, str, str]]:
    """The elements that sit directly in `inner`: (start, end, tag, opening tag text)."""
    out, depth, start, tag0, open0, pos = [], 0, 0, "", "", 0
    while True:
        m = _TAG.search(inner, pos)
        if not m:
            break
        pos = m.end()
        if m.group(2) is None:
            continue
        closing, tag = m.group(1) == "/", m.group(2).lower()
        if not closing and tag in _RAW:
            end = re.compile(rf"</{tag}\s*>", re.I).search(inner, pos)
            pos = end.end() if end else len(inner)
            if depth == 0:
                out.append((m.start(), pos, tag, m.group(0)))
            continue
        if tag in _VOID or m.group(0).rstrip().endswith("/>"):
            if depth == 0 and not closing:
                out.append((m.start(), m.end(), tag, m.group(0)))
            continue
        if closing:
            depth = max(0, depth - 1)
            if depth == 0:
                out.append((start, m.end(), tag0, open0))
        else:
            if depth == 0:
                start, tag0, open0 = m.start(), tag, m.group(0)
            depth += 1
    return out


def _is_atomic(open_tag: str, atomic) -> bool:
    return any(f'id="{a}"' in open_tag for a in atomic)


def flow(inner: str, atomic=DEFAULT_ATOMIC) -> tuple[int, str, list]:
    """(offset of the flow in `inner`, the flow's text, its blocks): the level, going down through the container that holds nearly all of the page (60% or more, not one the page's
    script draws again), that has the most blocks (the shallowest of equals)."""
    base, text = 0, inner
    blocks = top_blocks(text)
    best = (base, text, blocks)
    for _ in range(8):
        if not blocks:
            break
        big = max(blocks, key=lambda b: b[1] - b[0])
        if big[2] not in _CONTAINERS or _is_atomic(big[3], atomic) or (big[1] - big[0]) < 0.6 * len(text):
            break
        open_end = big[0] + len(big[3])
        close = text.rfind("</" + big[2], big[0], big[1])
        if close <= open_end:
            break
        base, text = base + open_end, text[open_end:close]
        blocks = top_blocks(text)
        if len(blocks) > len(best[2]):
            best = (base, text, blocks)
    return best


def places(inner: str, atomic=DEFAULT_ATOMIC) -> list[int]:
    """Offsets in the text of <main> where a widget goes (0 to 3, ascending; the same offset twice when two boxes go side by side)."""
    base, text, blocks = flow(inner, atomic)
    if not blocks:
        return []
    body = list(blocks)
    while body and (body[-1][2] in ("script", "style") or _TAIL.search(body[-1][3])):
        body.pop()                       # trailing data, page links, the share strip and the credit line are not content
    if not body:
        return []
    if len(body) == 1 and _is_atomic(body[0][3], atomic):
        return [base + body[0][1]] * 2   # one block the page's script draws again: two boxes beside it, after it
    h1 = next((i for i, b in enumerate(body) if "<h1" in text[b[0]:b[1]]), None)
    j = h1 if h1 is not None else 0
    for _ in range(2):                   # the lead paragraph and a short note after the h1 belong to the first answer
        if j + 1 < len(body) and body[j + 1][2] == "p":
            j += 1
    pts = [base + body[j][1]]
    rest = body[j + 1:]
    if len(rest) >= 2:
        last = rest[-1]
        pts.append(base + (last[0] if last[2] in ("section", "aside", "div") else last[1]))
    if len(body) >= MIDDLE_MIN_BLOCKS:
        mid = body[len(body) // 2]
        if pts[0] < base + mid[0] < pts[-1]:
            pts.insert(1, base + mid[0])
    pts = sorted(set(pts))[:MAX_PER_PAGE]
    if len(pts) == 1 and any(_is_atomic(b[3], atomic) for b in body):
        pts = pts * 2                    # the page's own content is drawn by its script: two boxes (wide, tall) after it, side by side
    return pts


def add_widgets(html: str, atomic=DEFAULT_ATOMIC, ranking: bool = False) -> str:
    if MARK in html:
        return html
    m = _MAIN.search(html)
    if not m:
        return html
    inner = m.group(2)
    pts = places(inner, atomic)
    if not pts:
        return html
    out, last = [], 0
    for n, p in enumerate(pts):
        out.append(inner[last:p])
        out.append(("\n" if inner[p - 1:p] != "\n" else "") + widget_block(n, len(pts), ranking=ranking))
        last = p
    out.append(inner[last:])
    return html[:m.start(2)] + "".join(out) + html[m.end(2):]


def add_to_pages(pages: dict, skip: frozenset | set = frozenset()) -> int:
    """Put the widgets into every built HTML page.  Returns the number of pages changed."""
    n = 0
    for rel, text in list(pages.items()):
        if isinstance(text, str) and rel.endswith(".html") and rel not in SKIP and rel not in skip and not LEGAL.search(rel):
            new = add_widgets(text)
            if new != text:
                pages[rel] = new
                n += 1
    return n


def add_to_folder(root, ranking_under: tuple = ()) -> int:
    """The same for the HTML files of a built folder (a site whose files are written by another program).  Returns the number of files changed."""
    from pathlib import Path
    n = 0
    for f in sorted(Path(root).rglob("*.html")):
        rel = f.relative_to(root).as_posix()
        if rel in SKIP or LEGAL.search(rel):
            continue
        text = f.read_text(encoding="utf-8")
        new = add_widgets(text, ranking=rel.startswith(ranking_under) if ranking_under else False)
        if new != text:
            f.write_text(new, encoding="utf-8", newline=chr(10))
            n += 1
    return n
