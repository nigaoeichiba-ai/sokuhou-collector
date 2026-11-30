#!/usr/bin/env python3
"""2026-12-01, desk requests after the morning run: the mayonnaise price change has started, and the Yodobashi draw
page still spoke as if applications were open.  Safe to run twice."""
import json
import os

CONTENT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content")
TODAY = "2026-12-01"


def edit(slug, texts, fields=None):
    """texts: (old, new) fragments, each found in exactly the strings of the page; fields: values to set."""
    path = os.path.join(CONTENT, slug + ".json")
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    before = json.dumps(d, ensure_ascii=False)
    for old, new in texts:
        hits = []

        def walk(node):
            if isinstance(node, dict):
                return {k: walk(v) for k, v in node.items()}
            if isinstance(node, list):
                return [walk(v) for v in node]
            if isinstance(node, str):
                if new in node:
                    hits.append(1)
                    return node
                if old in node:
                    hits.append(1)
                    return node.replace(old, new)
            return node

        d = walk(d)
        assert hits, (slug, old)
    d.update(fields or {})
    if json.dumps(d, ensure_ascii=False) == before:
        print("skip (already):", slug)
        return
    d["updated"] = TODAY
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("changed", slug)


MAYO_TITLE = "マヨネーズ値上げは12月1日納品分から開始！買い置きは何本がちょうどいい？"
MAYO_LEAD = "味の素の家庭用マヨネーズ6品種を含むマヨネーズ類は、2026年12月1日の納品分から出荷価格が約6〜10%上がりました。"


def mayonnaise():
    edit("trend-ajinomoto-mayonnaise-nesage", [
        ("味の素が、家庭用マヨネーズ6品種を含むマヨネーズ類の出荷価格を、2026年12月1日納品分から約6〜10%引き上げます。発表は9月9日でした。結論から言うと",
         MAYO_LEAD + "発表は9月9日でした。結論から言うと"),
        ("12月1日は、味の素が出荷する「納品分」の日付です。店の値札がその日に変わるとは限りません。",
         "12月1日は、味の素から店などへ届く「納品分」の日付です。店の値札がきょう一斉に変わるとは限りません。"),
        ("値上げ前の駆け込みで、損をしやすいのは", "値上げと聞いてのまとめ買いで、損をしやすいのは"),
        ("だから「11月中に買えば必ず安い」とも、「12月1日になった途端に高くなる」とも言い切れません。",
         "だから「どの店でもきょうから高くなる」とは言い切れません。"),
    ], {"title": MAYO_TITLE, "h1": MAYO_TITLE, "top_lead": MAYO_LEAD, "answer": MAYO_LEAD,
        "description": MAYO_LEAD + "発表は9月9日でした。"})


def yodobashi():
    edit("trend-yodobashi-fukubukuro-chusen-2027", [
        ("帰省で家を空ける方は、受け取れるかどうかを考えてから申し込むと慌てずに済みます。",
         "帰省で家を空ける当選者は、受け取れる日がありそうかを考えてから注文すると慌てずに済みます。"),
        ("<li><strong>会員ログインを試す。</strong> パスワードが分からないと、注文の期限前に時間を取られます。</li>",
         "<li><strong>結果を見る前にログインできるかチェック。</strong> パスワードが分からないと、注文の期限前に時間を取られます。</li>"),
        # the card was redrawn for the closed draw (assets/img/eye-…webp replaced the same day)
        ("「福袋の抽選！締切まぢか！」の文字と、時計を見上げて慌ててスマホを操作する男性のイラスト",
         "「福袋の抽選、結果は？当選したら注文を忘れずに」の文字と、福袋に囲まれてスマホをのぞき込む男性のイラスト"),
    ])


if __name__ == "__main__":
    mayonnaise()
    yodobashi()
