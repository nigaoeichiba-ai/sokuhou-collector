#!/usr/bin/env python3
"""2026-11-29: add the day's articles from their final drafts (Drive).  Same page shape and link markers as the
earlier batches, plus the programme markers used today.  An article is built only when its card image is back and
its alt text (what is lettered on the card, written after looking at it) is filled in.
The per-article data is in batch_20261129.json next to this file.  Safe to run twice.
Usage: apply_batch_20261129.py slug [slug ...]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_batch_20261128 as day28  # noqa: E402

day27 = day28.day27
day26 = day28.day26
prev = day28.prev
a8 = day28.a8
vc = day26.vc
TODAY = "2026-11-29"
DATA_BASIS = "2026年11月29日現在"

# text links as issued by the ASP (docs/office/A8_PROGRAMS.md); never edit the codes
PROGRAMS = {
    "漫画全巻ドットコム（PR）": a8("4BGVY1+AKG5QI+1892+631SY", "www14", "漫画全巻ドットコム"),
    "audiobook.jp（PR）": a8("4BGVY1+AM8GJU+3CJQ+5YJRM", "www12", "忙しいあなたも、耳は意外とヒマしてる - audiobook.jp"),
    # the registered Nippon Travel material points at JR set plans; the Korea article goes to the overseas page of the same domain
    "日本旅行（PR）": vc("892749522", "https%3A%2F%2Fwww.nta.co.jp%2Fkaigai%2F", "日本旅行の海外旅行ページを見る"),
    "知育玩具名品館（PR）": a8("4BGVY1+ANFBRE+5TXI+BX3J6", "www14", "【知育玩具名品館】"),
    "Amazonの読み放題の案内ページ（PR）": (
        '<p><a href="https://www.amazon.co.jp/kindle-dbs/hz/signup?tag=amazonmacs-22" rel="nofollow sponsored noopener" '
        'target="_blank">Amazonの読み放題の案内ページを見る</a>（PR）</p>'),
}


def link_html(label):
    return PROGRAMS[label] if label in PROGRAMS else day28.link_html(label)


with open(os.path.join(HERE, "batch_20261129.json"), encoding="utf-8") as fh:
    DATA = json.load(fh)


def build(slug):
    articles = {k: ("記事最終稿_%s_2026-11-29.md" % v["name"], "card_%s.webp" % v["name"], v["crumb"], v["kw"],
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
