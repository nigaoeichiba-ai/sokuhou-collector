#!/usr/bin/env python3
"""2026-12-01: add the day's articles from their final drafts (Drive).  Same page shape and link markers as
apply_batch_20261130, plus the Recochoku text link.  The per-article data is in batch_20261201.json next to this
file.  Safe to run twice.  Usage: apply_batch_20261201.py slug [slug ...]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_batch_20261129 as day29  # noqa: E402
import apply_a8_batch2_20261128 as a8b2  # noqa: E402

day27, day26, prev = day29.day27, day29.day26, day29.prev
TODAY = "2026-12-01"
DATA_BASIS = "2026年12月1日現在"

with open(os.path.join(HERE, "batch_20261201.json"), encoding="utf-8") as fh:
    DATA = json.load(fh)


def link_html(label):
    # the ValueCommerce text link as issued (docs/office/A8_PROGRAMS.md); never edit the codes
    if label == "レコチョク（PR）":
        return a8b2.RECOCHOKU
    return day29.link_html(label)


def build(slug):
    articles = {k: ("記事最終稿_%s_2026-12-01.md" % v["name"], "card_%s.webp" % v["name"], v["crumb"], v["kw"],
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
