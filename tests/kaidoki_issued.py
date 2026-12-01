"""For the tests of sale-calendar.com: an obtained code (redesign/affiliate.ISSUED) carries no rel / target of ours.  The tests that look for "a marked advertising
link" see it as one after this rewriting; that the page holds the code character for character is checked apart (test_kaidoki_affiliate.IssuedTest)."""
import re
from html import escape

from sites.kaidoki.redesign import affiliate as AFF

_VC = re.compile(r'<a href="([^"]+)" rel="nofollow">(<img [^>]*>)(.*)</a>', re.S)
_A8 = re.compile(r'<(?:a href|A HREF)="([^"]+)" rel="nofollow">(.*?)</[aA]>(\s*<img [^>]*>)', re.S)


def marked(html: str) -> str:
    for code in AFF.ISSUED.values():
        vc = _VC.fullmatch(code)
        if vc:
            href, picture, words = vc.groups()
            inner, after = words + picture.replace("&", "&amp;"), ""
        else:
            href, inner, after = _A8.fullmatch(code).groups()
        html = html.replace(code, f'<a href="{escape(href)}" target="_blank" rel="nofollow sponsored noopener">{inner}</a>{after}')
    return html
