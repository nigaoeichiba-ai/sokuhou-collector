"""The Rakuten motion widget: the code exactly as the Rakuten Affiliate tool gave it (copied 2026-11-22, page match, 300x250).
Owner 2026-12-01: an affiliate code is used only in the form it was obtained - nothing is added, removed, wrapped in a script or switched by screen width.
A site puts CODE, as it is, inside a box of its own (the PR label sits outside the code).  The box is 300px wide and centres itself, so a 300px screen holds it without
clipping or scaling: BOX_CSS.  No product data is stored here: the widget draws its own (the affiliate ID is a public tag).
Other sizes or the ranking type need their own code from the tool; until one is obtained they are not used."""
from __future__ import annotations

CODE = ('''<script type="text/javascript">rakuten_design="slide";rakuten_affiliateId="0fbf5187.c5400194.0fbf5188.09a2b95f";rakuten_items="ctsmatch";rakuten_genreId="0";rakuten_size="300x250";rakuten_target="_blank";rakuten_theme="gray";rakuten_border="off";rakuten_auto_mode="on";rakuten_genre_title="off";rakuten_recommend="on";rakuten_ts="1795331642284";</script>'''
        '''<script type="text/javascript" src="https://xml.affiliate.rakuten.co.jp/widget/js/rakuten_widget.js?20230106"></script>''')

BOX_CSS = ".rk-box{width:300px;min-height:250px;margin-left:calc(50% - 150px)}"
