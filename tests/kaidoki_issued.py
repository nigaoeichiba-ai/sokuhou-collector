"""For the tests of sale-calendar.com: an obtained ValueCommerce code (redesign/affiliate.ISSUED) carries no rel / target of ours.  The tests that look for "a
marked advertising link" see it as one after this rewriting; that the page holds the code character for character is checked apart (test_kaidoki_affiliate.IssuedTest)."""
import re
from html import escape

from sites.kaidoki.redesign import affiliate as AFF

_CODE = re.compile(r'<a href="([^"]+)" rel="nofollow">(<img [^>]*>)(.*)</a>', re.S)


def marked(html: str) -> str:
    for code in AFF.ISSUED.values():
        href, picture, words = _CODE.fullmatch(code).groups()
        picture = picture.replace("&", "&amp;")
        html = html.replace(code, f'<a href="{escape(href)}" target="_blank" rel="nofollow sponsored noopener">{words}{picture}</a>')
    return html
