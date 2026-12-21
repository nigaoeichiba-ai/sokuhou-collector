"""Research note: is the autumn large in the years the spring was large?  Ministry of the Environment's monthly sightings (data/env_kuma.json), April-June and September-October, R04-R08.

python sites/kuma/research/scripts/spring-autumn.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

MOE_OPENED = "2026-12-21"      # the day the Ministry's page was opened and the sighting table (dated 2026-12-04) was seen to be the newest one
YEARS = ["R04", "R05", "R06", "R07", "R08"]
SPRING, AUTUMN = [4, 5, 6], [9, 10]     # October is the last month published for this fiscal year, so every year is cut there
MIN_SPRING = 50                         # a prefecture is counted when its five springs average this many reports


def main() -> None:
    env = common.load_env()["sightings"]
    months = env["months"]
    assert env["years"] == YEARS and env["latest_month"] == 10 and env["updated"] == "2026-12-04"
    f = lambda x: f"{x:,}"

    def total(src: dict, y: str, ms: list[int]) -> int | None:
        v = src["monthly"].get(y)
        if not v:
            return None
        picked = [v[months.index(m)] for m in ms]
        return None if any(a is None for a in picked) else sum(picked)

    nat = {y: (total(env["national"], y, SPRING), total(env["national"], y, AUTUMN)) for y in YEARS}
    ratio = {y: a / s for y, (s, a) in nat.items()}

    prefs: dict[str, list[tuple[int, int]]] = {}
    for p in env["prefectures"]:
        rows = [(total(p, y, SPRING), total(p, y, AUTUMN)) for y in YEARS]
        if any(s is None or a is None for s, a in rows) or sum(s for s, _ in rows) / 5 < MIN_SPRING:
            continue
        prefs[p["name"]] = rows

    cells = {(u, v): 0 for u in (True, False) for v in (True, False)}
    for rows in prefs.values():
        for (s0, a0), (s1, a1) in zip(rows, rows[1:]):
            assert s1 != s0 and a1 != a0
            cells[(s1 > s0, a1 > a0)] += 1
    pairs = sum(cells.values())
    same = cells[(True, True)] + cells[(False, False)]
    up = cells[(True, True)] + cells[(True, False)]
    down = pairs - up

    i07, i08 = 3, 4
    spring_up = [k for k, r in prefs.items() if r[i08][0] > r[i07][0]]
    up_down = [k for k in spring_up if prefs[k][i08][1] < prefs[k][i07][1]]
    up_up = [k for k in spring_up if k not in up_down]
    assert len(spring_up) == len(prefs) and same * 2 == pairs      # the sentences below say "all" and "half"
    full = common.full_name

    s07, a07 = nat["R07"]
    s08, a08 = nat["R08"]
    s06, a06 = nat["R06"]
    assert s08 == max(s for s, _ in nat.values()) and a07 == max(a for _, a in nat.values())
    assert abs(s07 - s06) / s06 < 0.02 and a07 > a06 * 4
    assert a08 < a07 and a08 < nat["R05"][1] and abs(same / pairs - 0.5) < 0.1
    hi = max(ratio, key=ratio.get)
    lo = min(ratio, key=ratio.get)

    year_rows = [[common.fy(y), f"{f(nat[y][0])}件", f"{f(nat[y][1])}件", f"{ratio[y]:.2f}"] for y in YEARS]
    pref_rows = [[full(k), f"{f(r[i07][0])}件", f"{f(r[i08][0])}件", f"{f(r[i07][1])}件", f"{f(r[i08][1])}件"]
                 for k, r in sorted(prefs.items(), key=lambda kv: -kv[1][i08][0])]
    pair_rows = [["春が前の年より多い", f"{cells[(True, True)]}組", f"{cells[(True, False)]}組", f"{up}組"],
                 ["春が前の年より少ない", f"{cells[(False, True)]}組", f"{cells[(False, False)]}組", f"{down}組"]]

    doc = {
        "slug": "spring-autumn", "date": common.today().isoformat(), "data_as_of": env["updated"],
        "title": "春に熊(クマ)の出没が多い年は、秋も多いのか。県ごとに5年分を比べた",
        "h1": "春のクマ出没が多い年は、秋も多いのか。4〜6月と9〜10月の件数を5年分比べた",
        "description": (f"クマの出没が春に増えた年でも、秋も増えたとは限りません。{len(prefs)}道府県の{pairs}組で、春と秋の増減がそろったのは{same}組でした。"
                        "今年と去年の県ごとの件数も表にしました。"),
        "lead": (f"春のクマ出没が多い年でも、秋が多くなるとは限りません。令和4年度から8年度までの出没件数を、春(4〜6月)と秋(9〜10月)に分けて調べました。"
                 f"{len(prefs)}道府県の{pairs}組のうち、春と秋が同じ向きに増減したのは{same}組です。今年の春は{f(s08)}件と5年で最も多く、秋は{f(a08)}件で、去年の秋の{f(a07)}件を大きく下回っています。"),
        "findings": [
            f"前の年と比べて、春と秋が同じ向きに増減したのは{pairs}組のうち{same}組でした。半分しかそろっていないので、春の増減からは秋の増減の向きが読み取れません。",
            f"全国の合計では、令和6年度と7年度の春が{f(s06)}件と{f(s07)}件でほぼ同じでした。秋は{f(a06)}件と{f(a07)}件で、大きく違いました。",
            f"今年の春は{len(prefs)}道府県すべてで去年より多く、そのうち{len(up_down)}道府県は秋が去年より少なくなりました。",
        ],
        "sections": [
            {"h2": "全国の春と秋を、年度ごとに並べる",
             "paragraphs": [
                 "ここでは4〜6月を春、9〜10月を秋と呼びます。今年度は10月分までが公表されているので、どの年も秋は10月で区切りました。11月以降の出没は、この比較に入っていません。",
                 f"秋の件数を春の件数で割ると、最も大きいのは{common.fy(hi)}の{ratio[hi]:.2f}、最も小さいのは{common.fy(lo)}の{ratio[lo]:.2f}でした。秋が春の何倍にもなる年もあれば、春の半分に届かない年もあります。",
                 f"令和7年度と8年度を比べると、春は{f(s07)}件から{f(s08)}件に増え、秋は{f(a07)}件から{f(a08)}件に減りました。春が多かったことは、秋の件数の多さにはつながっていません。",
             ],
             "chart": {"kind": "lines", "x_labels": [common.fy(y) for y in YEARS],
                       "series": [{"label": "春(4〜6月)", "values": [nat[y][0] for y in YEARS]}, {"label": "秋(9〜10月)", "values": [nat[y][1] for y in YEARS]}],
                       "title": "全国の春と秋の出没件数(件)",
                       "desc": f"令和4年度から8年度までの春と秋の出没件数の折れ線グラフ。春は年々増え、令和8年度は{f(s08)}件。秋は令和7年度の{f(a07)}件が突出し、令和8年度は{f(a08)}件。"},
             "table": {"head": ["年度", "春(4〜6月)", "秋(9〜10月)", "秋÷春"], "rows": year_rows,
                       "note": "全国の合計です。速報値で、県によって件数の集め方が違います。"}},
            {"h2": "県ごとに見ても、春と秋の向きはそろわない",
             "paragraphs": [
                 f"全国の合計は、件数の多い県の動きに左右されます。そこで、春の件数が5年の平均で{MIN_SPRING}件以上ある{len(prefs)}道府県を選び、県ごとに前の年との増減を調べました。1つの県につき4組、全部で{pairs}組です。",
                 f"春が前の年より多かった{up}組では、秋も増えたのが{cells[(True, True)]}組、秋は減ったのが{cells[(True, False)]}組でした。春が前の年より少なかった{down}組では、秋も減ったのが{cells[(False, False)]}組、秋は増えたのが{cells[(False, True)]}組です。",
                 "春が増えた場合も減った場合も、秋はどちらの向きにも動いています。春の件数を見て、その秋が多いか少ないかを決めることはできません。",
             ],
             "table": {"head": ["春の動き", "秋は増えた", "秋は減った", "合計"], "rows": pair_rows,
                       "note": f"{len(prefs)}道府県の、令和4〜8年度の隣り合う年度を比べた組の数です。"}},
            {"h2": "今年と去年の県ごとの件数",
             "paragraphs": [
                 f"今年の春は、{len(prefs)}道府県すべてで去年より多くなりました。このうち秋が去年より少なかったのは{len(up_down)}道府県でした。秋も去年より多かったのは、{'、'.join(full(k) for k in up_up) if up_up else 'ありません'}です。",
                 f"たとえば{full('秋田')}は、春が{f(prefs['秋田'][i07][0])}件から{f(prefs['秋田'][i08][0])}件に増えた一方、秋は{f(prefs['秋田'][i07][1])}件から{f(prefs['秋田'][i08][1])}件に減りました。"
                 f"{full('岩手')}も、春は{f(prefs['岩手'][i07][0])}件から{f(prefs['岩手'][i08][0])}件、秋は{f(prefs['岩手'][i07][1])}件から{f(prefs['岩手'][i08][1])}件です。",
                 "表は、今年の春の件数が多い順に並べています。お住まいの県の行で、春と秋を左右に見比べてください。",
             ],
             "table": {"head": ["道府県", "春(令和7年度)", "春(令和8年度)", "秋(令和7年度)", "秋(令和8年度)"], "rows": pref_rows,
                       "note": f"春の件数の5年平均が{MIN_SPRING}件未満の都府県と、月ごとの件数がない道県は入れていません。"}},
            {"h2": "次の行動: 春の件数にかかわらず、秋は秋の情報を確かめる",
             "paragraphs": [
                 "春が少なかった年でも秋に増えることがあるので、秋の山歩きや野外の作業の前には、その時期の出没を見ておくと安心です。市町村ごとの最近の記録は[[出没マップと市町村の記録|/live/]]にあります。",
                 "山や野外に出る日の持ち物は[[出かける前の備えと持ち物|/guide/prepare/]]に、家の周りでできることは[[クマを寄せつけない工夫|/guide/home/]]にまとめています。出会ったときの動き方は[[クマに出会ったときの対処|/guide/encounter/]]を読んでおくと役に立ちます。",
             ]},
        ],
        "method": [
            f"国が公表している「クマ類の出没情報」の速報値(令和8年12月4日更新、令和8年10月分まで)を使いました。公表元のページは、{common.jp(MOE_OPENED)}に開いて、この表が最新であることを確認しました。",
            "春は4〜6月、秋は9〜10月の件数の合計です。7月と8月は、どちらにも入れていません。",
            f"県の比較は、令和4〜8年度のすべての年度に月ごとの件数があり、春の5年平均が{MIN_SPRING}件以上の道府県に限りました。件数が少ない県は、数件の違いで増減の向きが変わるためです。",
            "「同じ向き」は、前の年度より春も秋も増えた組と、春も秋も減った組の合計です。件数の差の大きさは問わず、増えたか減ったかだけで分けています。",
            "計算のスクリプトは公開しています。数字はすべてスクリプトが出しています。",
        ],
        "caveats": [
            "出没の件数は、県ごとに集め方が違います。県どうしの多い少ないを比べる数字ではありません。",
            "比べたのは5年分で、1つの県では4組しかありません。もっと長い期間で数えると、結果が変わる可能性があります。",
            "春と秋の増減がそろわない理由は、この表からは言えません。木の実の実り方などは、今回の計算に入れていません。",
            "今年の秋が去年より少ないことは、山や市街地でクマに出会わないという意味ではありません。冬に入ってからの出没もあります。",
            "速報値なので、後から変わることがあります。",
        ],
        "credits": [common.MOE_CREDIT],
        "script": "sites/kuma/research/scripts/spring-autumn.py",
        "related": [
            {"label": "今年度の4〜9月は過去4年度より多いのか", "href": "/research/same-months-lastyears/"},
            {"label": "大量出没の次の年は、出没が減るのか", "href": "/research/big-year/"},
            {"label": "冬の間もクマの出没はあるのか", "href": "/research/winter-months/"},
            {"label": "クマ対策のグッズの選び方", "href": "/goods/"},
        ],
    }
    print({"nat": nat, "ratio": {k: round(v, 2) for k, v in ratio.items()}, "prefs": len(prefs), "cells": cells, "spring_up": len(spring_up), "up_down": len(up_down), "up_up": up_up})
    common.write_note(doc)


if __name__ == "__main__":
    main()
