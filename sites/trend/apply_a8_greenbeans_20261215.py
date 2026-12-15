#!/usr/bin/env python3
"""2026-12-15: the A8 text link of Green Beans (programme s00000024601001, partnered 2026-12-15 for this site),
the code exactly as the A8 screen issued it (docs/office/A8_PROGRAMS.md, section of 2026-12-15); only the sentence before
it and the (PR) mark are ours.  Added to the Kagome price-rise page, after the paragraph about buying in bulk.  Safe to run twice."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "content", "trend-kagome-nesage-2027.json")
MARK = "4BGTLP+EWFQ8A+59TM+5YRHE"
CODE = ('<p><a href="https://px.a8.net/svt/ejp?a8mat=%s" rel="nofollow">グリーンビーンズなら毎日のお買い物がもっと便利に。'
        '自宅で完結するイオンのネット専用スーパー</a>\n<img border="0" width="1" height="1" src="https://www17.a8.net/0.gif?a8mat=%s" alt="">（PR）</p>') % (MARK, MARK)
LEAD = "ケチャップや野菜ジュースは重いので、まとめ買いは玄関まで届けてもらう手もあります。配達エリアは地域で限られるので、住所で対象かどうかを先に確かめましょう。"


def main():
    with open(PATH, encoding="utf-8") as fh:
        d = json.load(fh)
    if any(MARK in json.dumps(s, ensure_ascii=False) for s in d["sections"]):
        print("skip (already added)")
        return
    at = next(i for i, s in enumerate(d["sections"]) if "まとめ売りを選ぶと持ち帰りの手間が減ります" in json.dumps(s, ensure_ascii=False))
    d["sections"][at + 1:at + 1] = [{"paras": [LEAD]}, {"html": CODE}]
    d["updated"] = "2026-12-15"
    with open(PATH, "w", encoding="utf-8", newline="") as fh:
        fh.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("added")


if __name__ == "__main__":
    main()
