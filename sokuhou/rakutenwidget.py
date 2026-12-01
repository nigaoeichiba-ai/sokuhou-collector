"""The Rakuten motion widget: the code exactly as the Rakuten Affiliate tool gave it (copied 2026-11-22, page match, 300x250).
Owner 2026-12-01: an affiliate code is used only in the form it was obtained - nothing is added, removed, wrapped in a script or switched by screen width.
A site puts CODE, as it is, inside a box of its own (the PR label sits outside the code).  The box is 300px wide and centres itself, so a 300px screen holds it without
clipping or scaling: BOX_CSS.  No product data is stored here: the widget draws its own (the affiliate ID is a public tag).
Other sizes or the ranking type need their own code from the tool; until one is obtained they are not used."""
from __future__ import annotations

CODE = ('''<script type="text/javascript">rakuten_design="slide";rakuten_affiliateId="0fbf5187.c5400194.0fbf5188.09a2b95f";rakuten_items="ctsmatch";rakuten_genreId="0";rakuten_size="300x250";rakuten_target="_blank";rakuten_theme="gray";rakuten_border="off";rakuten_auto_mode="on";rakuten_genre_title="off";rakuten_recommend="on";rakuten_ts="1795331642284";</script>'''
        '''<script type="text/javascript" src="https://xml.affiliate.rakuten.co.jp/widget/js/rakuten_widget.js?20230106"></script>''')

BOX_CSS = ".rk-box{width:300px;min-height:250px;margin-left:calc(50% - 150px)}"


# 2026-12-02 (owner: "use both the tall and the wide one, wherever they fit"): the two sizes that show the most products at once, obtained on the same screen
# (page match, picture and text, the user-tailored display OFF, rotation on, no border).  Each is the code as the screen gave it; the private record is
# sokuhou-sites/data/ad_originals/rakuten_widgets.json and the SHA-256 of each is pinned in tests/test_rakutenwidget.py.
def _screen_code(size: str, ts: str, items: str = "ctsmatch") -> str:
    return ('<script type="text/javascript">rakuten_design="slide";rakuten_affiliateId="%s";rakuten_items="%s";rakuten_genreId="0";rakuten_size="%s";rakuten_target="_blank";'
            'rakuten_theme="gray";rakuten_border="off";rakuten_auto_mode="on";rakuten_genre_title="off";rakuten_recommend="off";rakuten_ts="%s";</script>'
            '<script type="text/javascript" src="https://xml.affiliate.rakuten.co.jp/widget/js/rakuten_widget.js?20230106"></script>') % (_ID, items, size, ts)


_ID = "0fbf5187.c5400194.0fbf5188.09a2b95f"
TALL = _screen_code("200x600", "1796157103952")      # four products in a column
WIDE = _screen_code("728x200", "1796157118044")      # three products in a row
# The ranking type (the popular products, genre 0): for the pages the page-match widget cannot read (2026-12-02: on shiken's exam pages, about 70 KB, the page-match widgets showed
# only a spinner, while the ranking ones drew their products at once)
TALL_RANKING = _screen_code("200x600", "1796164276349", "ranking")
WIDE_RANKING = _screen_code("728x200", "1796164278858", "ranking")
CODES = (CODE, TALL, WIDE, TALL_RANKING, WIDE_RANKING)
KINDS = ("wide", "tall", "wide")      # the kinds of the places of a page, in page order (a page with one place gets the wide one)


def slot_box(i: int, n: int, ranking: bool = False) -> str:
    """The box of place i of n on a page: the code as it is inside a plain box.  The wide one (728px) sits in a box that scrolls sideways on a phone, so it is shown (never
    hidden by CSS: whether a hidden widget may be loaded is not known) and the page does not get wider.  Looks come from this outer box only; the code is not touched.
    ranking: the ranking-type codes (for a page the page-match widget cannot read)."""
    wide, tall = (WIDE_RANKING, TALL_RANKING) if ranking else (WIDE, TALL)
    if n == 1 or KINDS[i % len(KINDS)] == "wide":
        return '<div class="rk-wide-scroll" style="max-width:100%;overflow-x:auto"><div class="rk-w" style="width:728px;min-height:200px;margin:0 auto">' + wide + '</div></div>'
    return '<div class="rk-t" style="width:200px;min-height:600px;margin:0 auto">' + tall + '</div>'
