#!/usr/bin/env python3
"""2026-12-02: the A8 text link of Yukimura Soba (Mihou, material 007 'お試しセット') on the toshikoshi soba page, as issued
(docs/office/A8_PROGRAMS.md, 2026-12-02 12:5x): nothing added to or removed from the code.  Safe to run twice."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "content", "trend-toshikoshi-soba-2026.json")
LINK = ('<p><a href="https://px.a8.net/svt/ejp?a8mat=4BIH3B+4CL6A2+25GM+5ZU2A" rel="nofollow">お試しセット</a>'
        '<img border="0" width="1" height="1" src="https://www10.a8.net/0.gif?a8mat=4BIH3B+4CL6A2+25GM+5ZU2A" alt="">（PR）</p>')
LEAD = ("買う量や種類がまだ決まらない人は、少量のお試しで味と量の感覚を確かめる手もあります。"
        "雪村そばのお試しセット（6食）は、はじめての注文向けです。内容と条件は、リンク先の案内で確認してください。")


def main():
    with open(PATH, encoding="utf-8") as fh:
        d = json.load(fh)
    secs = d["sections"]
    if any(s.get("html") == LINK for s in secs):
        print("skip (already)")
        return
    i = next(k for k, s in enumerate(secs) if s.get("h2") == "ここは誤解しないで")
    secs[i:i] = [{"h2": "量が分からない人は、お試しから"}, {"paras": [LEAD]}, {"html": LINK}]
    d["updated"] = "2026-12-02"
    with open(PATH, "w", encoding="utf-8", newline="") as fh:
        fh.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("added")


if __name__ == "__main__":
    main()
