"""Rakuten motion widgets for the pages of a site whose HTML is made elsewhere (kurashi, shiken, moneyinfo).

Places (at most 3 a page, in page order): right after the first answer (before the first h2 that follows the h1), in the middle of a long page (6 or more h2), and at the
end (before a closing "related" h2, else before the end of the page's own article or main).  The kinds are the wide one, the tall one and the wide one
(sokuhou/rakutenwidget.slot_box).  Each box is headed by a visible "PR"; the code is never touched; nothing is hidden.  Nothing of a product is stored: the widget draws its own."""
from __future__ import annotations

import re

from sokuhou.rakutenwidget import slot_box

MAX_PER_PAGE = 3
MARK = 'class="rk-ad"'
MIDDLE_MIN_H2 = 6
SKIP = {"404.html", "contact/thanks.html", "contact/thanks/index.html"}
RELATED = re.compile(r"関連|ほかの|他の|あわせて|こちらも|次に読む")
_MAIN = re.compile(r"(<main\b[^>]*>)(.*?)(</main>)", re.S)
LEGAL = re.compile(r"(^|/)(about|privacy|contact|policy|terms|tokushoho|404|thanks)(/index)?\.html$|(^|/)google[0-9a-f]+\.html$|(^|/)_versions/")


def widget_block(n: int, total: int, label: str = "広告") -> str:
    """n = position on the page (0 first), total = the number of places."""
    return (f'<aside class="rk-ad" aria-label="{label}" style="margin:28px auto;max-width:760px;text-align:center"><p class="rk-pr" style="margin:0 0 6px;font-size:1.05rem;'
            f'font-weight:700;letter-spacing:.12em">PR</p>{slot_box(n, total)}</aside>' + chr(10))


def places(inner: str) -> list[int]:
    """Offsets in the text of <main> where a widget goes (0 to 3, ascending)."""
    h1 = inner.find("</h1>")
    if h1 < 0:
        return []
    h2s = [h1 + m.start() for m in re.finditer(r"<h2[\s>]", inner[h1:])]
    article_end = inner.rfind("</article>")
    end = article_end if article_end > h1 else len(inner)
    if not h2s:
        return [end]
    last = end
    tail = re.sub(r"<[^>]+>", "", inner[h2s[-1]:h2s[-1] + 200]).strip()[:20]
    if len(h2s) >= 2 and RELATED.search(tail):
        last = h2s[-1]
    body = [p for p in h2s if p < last]
    pts = [h2s[0]] if h2s[0] < last else []
    if len(body) >= MIDDLE_MIN_H2:
        pts.append(body[len(body) // 2])
    pts.append(last)
    return sorted(set(pts))[:MAX_PER_PAGE]


def add_widgets(html: str) -> str:
    if MARK in html:
        return html
    m = _MAIN.search(html)
    if not m:
        return html
    inner = m.group(2)
    pts = places(inner)
    if not pts:
        return html
    out, last = [], 0
    for n, p in enumerate(pts):
        out.append(inner[last:p])
        out.append(widget_block(n, len(pts)))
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


def add_to_folder(root) -> int:
    """The same for the HTML files of a built folder (a site whose files are written by another program).  Returns the number of files changed."""
    from pathlib import Path
    n = 0
    for f in sorted(Path(root).rglob("*.html")):
        rel = f.relative_to(root).as_posix()
        if rel in SKIP or LEGAL.search(rel):
            continue
        text = f.read_text(encoding="utf-8")
        new = add_widgets(text)
        if new != text:
            f.write_text(new, encoding="utf-8", newline=chr(10))
            n += 1
    return n
