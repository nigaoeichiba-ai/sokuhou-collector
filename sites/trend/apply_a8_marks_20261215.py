#!/usr/bin/env python3
"""2026-12-15 evening: the five A8 programmes that were registered for the trend site today (data/ad_code_hashes.json / ad_code_texts.json).
An article holds only the mark {{ad:ID}}; the code itself is put in by the build, character for character (sokuhou/adinject.py).
Only the sentence before each mark and the (PR) mark are ours.  Safe to run twice."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "content")

JOBS = [
    ("trend-kagome-nesage-2027", "まとめ売りを選ぶと持ち帰りの手間が減ります", "a8-aeon-greenbeans-trend",
     "ケチャップや野菜ジュースは重いので、まとめ買いは玄関まで届けてもらう手もあります。ネットスーパーは配達できる地域が限られるので、住所で対象かどうかを先に確かめましょう。"),
    ("trend-toraya-eto-yokan-2027", "予算や好みで迷ったら、干支のお菓子を横に並べて比べる", "a8-kogetsu-trend",
     "とらや以外の和菓子店も見ておきたい人は、京都の鼓月の公式オンラインショップものぞいてみてください。"),
    ("trend-pokemongo-oshogatsu-2027", "指先の冷えには、手袋をしたまま画面を触れるタイプ", "a8-tamas-trend",
     "歩きながら使うスマホまわりの小物は、多摩電子工業の公式ショップでも探せます。"),
    ("trend-duskbloods-han-chigai-2027", "microSD Express", "a8-geo-online-trend",
     "予約先の候補には、ゲオオンラインストアもあります。受付の状況と条件は、予約する前にページで確かめてください。"),
    ("trend-password-tsukaimawashi-2026", "パスワードの使い回しを見直すときは、各サービスで異なる", "a8-trendmicro-virusbuster-trend",
     "パスワードの見直しに合わせて、スマホやパソコンを守るセキュリティソフトを入れるのも一つの方法です。"),
]


def main():
    for slug, anchor, ident, lead in JOBS:
        path = os.path.join(C, slug + ".json")
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        mark = "{{ad:%s}}" % ident
        if any(mark in json.dumps(s, ensure_ascii=False) for s in d["sections"]):
            print("skip (already):", slug)
            continue
        hits = [i for i, s in enumerate(d["sections"]) if anchor in json.dumps(s, ensure_ascii=False)]
        assert hits, (slug, anchor)
        at = hits[-1] if slug in ("trend-duskbloods-han-chigai-2027",) else hits[0]
        if slug == "trend-password-tsukaimawashi-2026":
            at = hits[0] - 1          # before the closing paragraph
        d["sections"][at + 1:at + 1] = [{"paras": [lead]}, {"html": "<p>%s（PR）</p>" % mark}]
        d["updated"] = "2026-12-15"
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        print("added", ident, "->", slug)


if __name__ == "__main__":
    main()
