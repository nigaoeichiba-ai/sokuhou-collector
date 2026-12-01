#!/usr/bin/env python3
"""2026-12-01: A8 text links issued today (docs/office/A8_PROGRAMS.md) on three of the day's pages.  Codes and the
issued wording are used as they are; only rel / target / https and the PR mark.  Safe to run twice."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from apply_batch_20261128 import a8  # noqa: E402

CONTENT = os.path.join(HERE, "content")


def fujisan():
    # the issued material has a sentence around the anchor: kept whole (its discount figure is the advertiser's own)
    html = a8("4BIGB1+2D55OQ+13X8+5ZMCI", "www13", "雑誌のオンライン書店Fujisan．co．jp")
    html = html.replace('<p><a ', '<p>掲載数2800誌以上の取り扱いを誇る『<a ', 1)
    return html.replace("</a>（PR）", "</a>』！多くは送料無料、さらに最大70％割引と大変お得です！（PR）", 1)


# (page, text found in the link paragraph to follow, lead sentence, link paragraph)
ADD = [
    ("trend-kuzefuku-fukubukuro-2027", "予約特典のだしは福袋1点につき1個",
     "オンラインで注文する場合は、公式の通販ページで在庫と送料を見てから手続きに進みましょう。",
     a8("4BIGB1+20N1ZE+4J0C+5YJRM", "www19", "ギフトはおまかせ！【サンクゼール&amp;久世福商店オンラインショップ】")),
    ("trend-gp-final-2026", "pid=892755274",
     "雑誌を専門の通販で探す方法もあります。取り扱いの号と、割引や送料の条件は雑誌ごとに違うので、注文画面で確かめましょう。",
     fujisan()),
    ("trend-logos-fukubukuro-2027", "pid=892755274",
     "アウトドア用品店の公式通販にもロゴスの取り扱いがあります。福袋があるかは確認していないので、キャンプ道具の品ぞろえを見比べる先にどうぞ。",
     a8("4BGJFW+4V1M16+3OSK+5ZMCI", "www12", "【サイズ交換1回無料】アルペン公式オンラインストア")),
]


def main():
    for slug, after, lead, link in ADD:
        path = os.path.join(CONTENT, slug + ".json")
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        secs = d["sections"]
        if any(s.get("html") == link for s in secs):
            print("skip (already):", slug)
            continue
        hits = [i for i, s in enumerate(secs) if after in json.dumps(s, ensure_ascii=False)]
        assert hits, (slug, after)
        i = hits[-1] + 1
        secs[i:i] = [{"paras": [lead]}, {"html": link}]
        d["updated"] = "2026-12-01"
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        print("added", slug)


if __name__ == "__main__":
    main()
