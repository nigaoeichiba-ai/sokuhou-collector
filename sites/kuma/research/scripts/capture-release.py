"""Research note: what share of captured bears was not killed?  Ministry of the Environment's permitted captures (data/env_capture_kuma.json), H20 to the current year.

python sites/kuma/research/scripts/capture-release.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

MOE_OPENED = "2026-12-14"      # the day the Ministry's page and the capture table (dated 2026-12-04) were opened
RECENT = ["R03", "R04", "R05", "R06", "R07"]
MIN_CAPTURES = 100             # a prefecture's share is listed only when this many bears were captured in the five years


def main() -> None:
    cap = common.load_capture()
    years, nat = cap["years"], cap["national"]
    by = {p["name"]: p["by_year"] for p in cap["prefectures"]}
    cur = years[-1]
    done = years[:-1]
    assert done[-5:] == RECENT and cur == "R08"
    full = common.full_name
    f = lambda x: f"{x:,}"
    total = lambda src, ys: [sum(src[y][i] for y in ys) for i in range(3)]
    share = lambda t: t[2] / t[0] * 100 if t[0] else 0.0
    for y in years:
        assert nat[y][0] == nat[y][1] + nat[y][2] == sum(by[p][y][0] for p in by)

    periods = [done[:6], done[6:13], done[13:]]
    assert [len(p) for p in periods] == [6, 7, 5]
    pt = [total(nat, p) for p in periods]
    per_year = [round(t[2] / len(p)) for t, p in zip(pt, periods)]
    cap_year = [round(t[0] / len(p)) for t, p in zip(pt, periods)]
    a, b, c = pt
    assert share(a) > share(b) > share(c)
    lo_y = min(done, key=lambda y: nat[y][2])
    hi_y = max(done, key=lambda y: nat[y][2])
    one_in = round(c[0] / c[2])

    rec = {k: total(v, RECENT) for k, v in by.items()}
    old = {k: total(v, done[:13]) for k, v in by.items()}
    top3 = sorted(rec, key=lambda k: -rec[k][2])[:3]
    top3_n = sum(rec[k][2] for k in top3)
    top3_share = top3_n / c[2] * 100
    assert top3 == ["長野", "島根", "兵庫"] and 55 < top3_share < 68
    listed = sorted((k for k in rec if rec[k][0] >= MIN_CAPTURES), key=lambda k: -share(rec[k]))
    under1 = [k for k in listed if share(rec[k]) < 1]
    zero = [k for k in listed if rec[k][2] == 0]
    zero_big = zero
    sp = cap["species"]
    higuma = total(sp["ヒグマ"], RECENT)
    black = total(sp["ツキノワグマ"], RECENT)
    assert higuma[2] == 0 and higuma[0] + black[0] == c[0]
    hig_old = total(sp["ヒグマ"], done[:13])
    now = nat[cur]
    now_top = sorted((k for k in by if by[k][cur][2]), key=lambda k: -by[k][cur][2])[:1]
    nk = now_top[0]
    r07, r06 = nat["R07"], nat["R06"]
    as_of = cap["as_of"].replace("R08年", "令和8年")

    year_rows = [[common.fy(y) + ("(10月末まで)" if y == cur else ""), f"{f(nat[y][0])}頭", f"{f(nat[y][1])}頭", f"{f(nat[y][2])}頭", f"{share(nat[y]):.1f}%"] for y in reversed(years)]
    pref_rows = [[full(k), f"{f(rec[k][0])}頭", f"{f(rec[k][2])}頭", f"{share(rec[k]):.1f}%", (f"{share(old[k]):.1f}%" if old[k][0] >= MIN_CAPTURES else "―")] for k in listed]
    plabel = ["平成20〜25年度(6年)", "平成26〜令和2年度(7年)", "令和3〜7年度(5年)"]
    period_rows = [[lb, f"{f(cy)}頭", f"{f(py)}頭", f"{share(t):.1f}%"] for lb, cy, py, t in zip(plabel, cap_year, per_year, pt)]

    doc = {
        "slug": "capture-release", "date": common.today().isoformat(), "data_as_of": cap["updated"],
        "title": "熊(クマ)は捕獲されたその後どうなる?殺処分されなかった割合を県ごとに調べた",
        "h1": "捕獲されたクマは、その後どうなるのか。放獣などで殺処分されなかった割合を調べた",
        "description": (f"捕獲されたクマの大半は殺処分されます。令和3〜7年度の許可捕獲{f(c[0])}頭のうち、放獣などの非捕殺は{f(c[2])}頭({share(c):.1f}%)。"
                        "年度別と県ごとの割合を表にしました。"),
        "lead": (f"捕獲されたクマの大半は、殺処分(捕殺)されています。令和3〜7年度の5年間に許可を受けて捕獲されたクマ{f(c[0])}頭のうち、放獣などで殺処分されなかったのは{f(c[2])}頭で、"
                 f"およそ{one_in}頭に1頭でした。この割合は年度と県でどれだけ違うのか、国が公表している捕獲数の表を、平成20年度から数え直しました。"),
        "findings": [
            f"殺処分されなかったクマの割合は、平成20〜25年度が{share(a):.1f}%、平成26〜令和2年度が{share(b):.1f}%、令和3〜7年度が{share(c):.1f}%と下がっています。",
            f"1年あたりの捕獲は{f(cap_year[0])}頭から{f(cap_year[2])}頭に増えた一方、殺処分されなかった頭数は{per_year[0]}頭、{per_year[1]}頭、{per_year[2]}頭で、増えていません。",
            f"令和3〜7年度の非捕殺{f(c[2])}頭のうち、{top3_n}頭({top3_share:.0f}%)は{'・'.join(full(k) for k in top3)}の3県でした。北海道のヒグマは、{f(higuma[0])}頭の捕獲がすべて捕殺です。",
        ],
        "sections": [
            {"h2": "捕獲されたクマの大半は捕殺される",
             "paragraphs": [
                 "ここでいう捕獲は、許可を受けた捕獲です。人や農作物への被害を防ぐための捕獲と、県の計画にもとづいて数を調整するための捕獲が入ります。表では、捕獲した頭数が「捕殺」と「非捕殺」に分かれています。捕殺は殺処分した頭数、非捕殺は捕獲したあと放獣などをして殺さなかった頭数です。",
                 f"期間を3つに分けると、非捕殺の割合は{share(a):.1f}%、{share(b):.1f}%、{share(c):.1f}%と、後の期間ほど低くなっています。1年あたりの平均は、捕獲の数が{f(cap_year[0])}頭、{f(cap_year[1])}頭、{f(cap_year[2])}頭と増えました。非捕殺の頭数は{per_year[0]}頭、{per_year[1]}頭、{per_year[2]}頭で、増えていません。分母の捕獲数だけが大きくなったので、割合は下がりました。",
                 f"捕獲が多かった令和7年度は{f(r07[0])}頭で、そのうち非捕殺は{r07[2]}頭({share(r07):.1f}%)でした。前の年度は{f(r06[0])}頭のうち{r06[2]}頭です。捕獲は大きく増え、殺処分されなかった頭数は減りました。",
             ],
             "table": {"head": ["期間", "1年あたりの捕獲", "1年あたりの非捕殺", "非捕殺の割合"], "rows": period_rows,
                       "note": "捕獲数の表(速報値)の全国の合計を、期間ごとに足して計算しました。令和8年度は途中なので、この表には入れていません。"}},
            {"h2": "年度ごとの非捕殺の割合",
             "paragraphs": [
                 f"年度ごとの数字は、ばらつきがあります。非捕殺の頭数は、{common.fy(lo_y)}の{nat[lo_y][2]}頭から{common.fy(hi_y)}の{nat[hi_y][2]}頭まで開きがあります。令和8年度は{as_of}までで{f(now[0])}頭が捕獲され、非捕殺は{now[2]}頭({share(now):.1f}%)です。そのうち{by[nk][cur][2]}頭は{full(nk)}でした。年度の途中の数字なので、終わった年度とは分けて扱います。",
             ],
             "chart": {"kind": "bars", "labels": [y.replace("H", "平").replace("R0", "令").replace("R", "令") for y in done], "values": [round(share(nat[y]), 1) for y in done],
                       "title": "捕獲されたクマのうち、殺処分されなかった割合(%)",
                       "desc": f"平成20年度から令和7年度までの非捕殺の割合を年度ごとに示した棒グラフ。平成22年度が高く、令和7年度は{share(r07):.1f}%。"},
             "table": {"head": ["年度", "捕獲", "捕殺", "非捕殺", "非捕殺の割合"], "rows": year_rows,
                       "note": "全国の合計です。ツキノワグマとヒグマを合わせた頭数です。"}},
            {"h2": "県ごとの違い",
             "paragraphs": [
                 f"令和3〜7年度に{MIN_CAPTURES}頭以上を捕獲した{len(listed)}道府県を、非捕殺の割合が高い順に並べました。高いのは{'、'.join(full(k) + f'の{share(rec[k]):.1f}%' for k in listed[:3])}です。一方、{len(under1)}の道県は1%未満です。{'・'.join(full(k) for k in zero_big)}は、5年間の非捕殺が0頭でした。",
                 f"非捕殺の頭数は、{full(top3[0])}の{rec[top3[0]][2]}頭に、{full(top3[1])}の{rec[top3[1]][2]}頭、{full(top3[2])}の{rec[top3[2]][2]}頭が続きます。右端の列は、その前の13年間(平成20〜令和2年度)の割合です。{full('兵庫')}のように割合が上がった県も、{full('京都')}や{full('福井')}のように下がった県もあります。",
                 "なぜ県によって違うのかは、この表からは分かりません。表には、捕獲の目的や場所、放した先といった項目がありません。",
             ],
             "table": {"head": ["道府県", "捕獲(令和3〜7年度)", "非捕殺", "非捕殺の割合", "前の13年間の割合"], "rows": pref_rows,
                       "note": f"令和3〜7年度の捕獲が{MIN_CAPTURES}頭未満の都府県は、割合が数頭で大きく変わるので載せていません。前の13年間の捕獲が{MIN_CAPTURES}頭未満の県は「―」です。"}},
            {"h2": "北海道のヒグマとツキノワグマ",
             "paragraphs": [
                 f"令和3〜7年度の捕獲を種類で分けると、ヒグマは{f(higuma[0])}頭で、非捕殺は0頭でした。ツキノワグマは{f(black[0])}頭のうち{f(black[2])}頭({share(black):.1f}%)が非捕殺です。ヒグマは、その前の13年間でも{f(hig_old[0])}頭のうち非捕殺は{hig_old[2]}頭でした。",
             ]},
            {"h2": "次の行動: 住んでいる県の数字を確かめ、寄せつけない対策をする",
             "paragraphs": [
                 "県ごとの年度別の捕獲数は、[[クマの許可捕獲数ランキング|/ranking/captures/]]と各県のページに表があります。家の周りでは、生ごみや落ちた果実を片づけると、クマを引き寄せるものが減ります。くわしくは[[クマを寄せつけない工夫|/guide/home/]]にまとめています。",
                 "山や野外に出る予定がある日は、[[出かける前の備えと持ち物|/guide/prepare/]]で持ち物を確かめられます。出会ったときの動き方は、[[クマに出会ったときの対処|/guide/encounter/]]にまとめています。",
             ]},
        ],
        "method": [
            f"国が公表している「クマ類の捕獲数(許可捕獲数)」の速報値(令和8年12月4日付、{as_of}まで)を使いました。公表元のページと表は、{common.jp(MOE_OPENED)}に開いて確認しました。",
            "非捕殺の割合は、非捕殺の頭数を捕獲の頭数(捕殺と非捕殺の合計)で割っています。期間の割合は、各年度の割合の平均ではなく、期間の頭数を足してから割りました。",
            f"期間は、表の最初の平成20年度から令和7年度までを、6年・7年・5年の3つに分けました。県の比較は、終わった直近の5年度(令和3〜7年度)で、捕獲が{MIN_CAPTURES}頭以上の道府県に限っています。",
            "計算のスクリプトは公開しています。数字はすべてスクリプトが出しています。",
        ],
        "caveats": [
            "表にあるのは許可を受けた捕獲の頭数です。狩猟で捕れた頭数は入っていません。緊急銃猟や、ほかの獣のわなにかかったクマの扱いがどう数えられているかは、表の注記からは分かりません。",
            "非捕殺の内訳(どこへ放したか、放したあとどうなったか)は、表にありません。",
            "割合の差や変化の理由は、この表からは言えません。県の方針が良い、悪いという判断もしていません。",
            "速報値なので、後から変わることがあります。",
        ],
        "credits": [common.MOE_CREDIT],
        "script": "sites/kuma/research/scripts/capture-release.py",
        "related": [
            {"label": "クマの許可捕獲数の都道府県ランキング", "href": "/ranking/captures/"},
            {"label": "出没100件あたりの捕獲数は、年度でどう変わるか", "href": "/research/capture-vs-sightings/"},
            {"label": "緊急銃猟は、出没の多い県で多いのか", "href": "/research/emergency-vs-sightings/"},
            {"label": "クマ対策のグッズの選び方", "href": "/goods/"},
        ],
    }
    print({"periods": [(t, round(share(t), 2)) for t in pt], "top3": [(k, rec[k]) for k in top3], "listed": len(listed), "under1": len(under1), "zero": zero, "now": now, "lo": (lo_y, nat[lo_y]), "hi": (hi_y, nat[hi_y])})
    common.write_note(doc)


if __name__ == "__main__":
    main()
