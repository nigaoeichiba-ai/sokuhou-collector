#!/usr/bin/env python3
"""2026-12-17: add the day's articles from their final drafts (Drive).  Same page shape and link markers as
apply_batch_20261130, plus the Recochoku text link.  The per-article data is in batch_20261217.json next to this
file.  Safe to run twice.  Usage: apply_batch_20261217.py slug [slug ...]"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_batch_20261129 as day29  # noqa: E402
import apply_a8_batch2_20261128 as a8b2  # noqa: E402
from sokuhou import rakutenlinks  # noqa: E402
from apply_batch_20261128 import a8  # noqa: E402

day27, day26, prev = day29.day27, day29.day26, day29.prev
TODAY = "2026-12-17"
DATA_BASIS = "2026年12月17日現在"

with open(os.path.join(HERE, "batch_20261217.json"), encoding="utf-8") as fh:
    DATA = json.load(fh)


def link_html(label):
    # the Rakuten Furusato page link, same code as in the published /trend-furusato-nozei-nenmatsu/ (as issued)
    if label == "楽天ふるさと納税":
        p = os.path.join(prev.CONTENT, "trend-furusato-nozei-nenmatsu.json")
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        return next(s["html"] for s in d["sections"] if "event.rakuten.co.jp%2Ffurusato" in s.get("html", ""))
    if label == "アルペン":
        # the A8 text as issued (docs/office/A8_PROGRAMS.md); nothing added to it
        # copied from the published page that already carries the issued code (the a8() helper adds attributes)
        with open(os.path.join(prev.CONTENT, "trend-logos-fukubukuro-2027.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        return next(s["html"] for s in d["sections"] if "4BGJFW+4V1M16+3OSK+5ZMCI" in s.get("html", ""))
    if label == "漫画全巻ドットコム（PR）":
        # the A8 text as issued, in the form the gate registered (the same as the published /trend-konomanga-2027/)
        return ('<p><a href="https://px.a8.net/svt/ejp?a8mat=4BGVY1+AKG5QI+1892+631SY" rel="nofollow">漫画全巻ドットコム</a>'
                '<img border="0" width="1" height="1" src="https://www14.a8.net/0.gif?a8mat=4BGVY1+AKG5QI+1892+631SY" alt="">（PR）</p>')
    if label == "エクスペディアで宿を探す（PR）":
        # copied from the published /trend-korea-keta-menjo-2027/, which carries the code as issued
        with open(os.path.join(prev.CONTENT, "trend-korea-keta-menjo-2027.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        return next(s["html"] for s in d["sections"] if "pid=892757568" in s.get("html", ""))
    mm = re.match(r"楽天(?:市場|ブックス)で(.+?)を探す（PR）", label)
    if mm:
        # the Rakuten code exactly as the affiliate screen issued it (sokuhou/rakutenlinks.py); only the words are ours
        return "<p>" + rakutenlinks.search_anchor(mm.group(1)) + "（PR）</p>"
    return day29.link_html(label)


def build(slug):
    articles = {k: ("記事最終稿_%s_2026-12-17.md" % v["name"], "card_%s.webp" % v["name"], v["crumb"], v["kw"],
                    v["related"], v["catfrom"]) for k, v in DATA.items()}
    # day27.build reads these module globals and hands them to day26
    day27.ARTICLES, day27.TODAY, day27.DATA_BASIS = articles, TODAY, DATA_BASIS
    day27.ALT = {k: v.get("alt", "") for k, v in DATA.items()}
    day27.TODO = {k: tuple(v["todo"]) for k, v in DATA.items() if v.get("todo")}
    day26.link_html = link_html
    day27.build(slug)


if __name__ == "__main__":
    for slug in sys.argv[1:]:
        name = DATA[slug]["name"]
        if os.path.exists(os.path.join(prev.CONTENT, slug + ".json")):
            print("skip (already added):", slug)
        elif not os.path.exists(prev.base.DRIVE + "card_%s.webp" % name):
            print("skip (image not back):", slug)
        elif not DATA[slug].get("alt"):
            print("skip (alt not written):", slug)
        else:
            build(slug)
            print("built", slug)
