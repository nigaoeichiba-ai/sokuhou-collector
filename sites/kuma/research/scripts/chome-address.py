"""Research note: in which months do bear reports carry a 丁目 address?  Akita and Miyagi records of this fiscal year.

A 丁目 in the address is a plain, checkable mark of an address area that is divided into numbered blocks.  It is not a definition of a residential area.

python sites/kuma/research/scripts/chome-address.py
"""
from __future__ import annotations

import collections
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

MARK = "丁目"
PREFS = [("akita", "秋田県"), ("miyagi", "宮城県")]
LATE = (10, 11, 12)          # the months compared with April-September
TRIALS, SEED = 10000, 20261228
HOURS = [("朝(4〜8時台)", range(4, 9)), ("日中(9〜15時台)", range(9, 16)), ("夕方(16〜18時台)", range(16, 19)), ("夜(19〜3時台)", [19, 20, 21, 22, 23, 0, 1, 2, 3])]
SKIP_HOURS = (0, 12)         # Miyagi's 0 o'clock holds what was probably typed as noon (see the hour-of-day note): both hours are left out


def f(n: int) -> str:
    return f"{n:,}"


def p(a: int, b: int) -> str:
    return f"{common.pct(a, b, 1):.1f}%"


def load(key: str) -> dict:
    raw = json.loads((common.DATA / f"{key}_kuma.json").read_text(encoding="utf-8"))
    rows = [(x["observed_at"], x.get("city", ""), MARK in x.get("place", "")) for x in raw["sightings"]
            if x["observed_at"][:10] >= common.FY_START.isoformat()]
    return {"credit": raw["credit"], "rows": rows, "last": max(r[0][:10] for r in rows)}


def month(r) -> int:
    return int(r[0][5:7])


def main() -> None:
    data = {k: load(k) for k, _ in PREFS}
    a, m = data["akita"], data["miyagi"]
    total = len(a["rows"]) + len(m["rows"])
    marked = {k: [r for r in data[k]["rows"] if r[2]] for k, _ in PREFS}
    all_marked = sum(len(v) for v in marked.values())
    months = sorted({month(r) for d in data.values() for r in d["rows"]}, key=lambda x: (x - 4) % 12)

    def cell(key: str, mm: int) -> tuple[int, int]:
        rs = [r for r in data[key]["rows"] if month(r) == mm]
        return sum(r[2] for r in rs), len(rs)

    def span(key: str, late: bool, skip_city: str = "") -> tuple[int, int]:
        rs = [r for r in data[key]["rows"] if (month(r) in LATE) == late and r[1] != skip_city]
        return sum(r[2] for r in rs), len(rs)

    m_early, m_late = span("miyagi", False), span("miyagi", True)
    a_early, a_late = span("akita", False), span("akita", True)
    # shuffle the 丁目 marks among Miyagi's records: how often does October-December get as many as it really has?
    marks = [r[2] for r in m["rows"]]
    rng = random.Random(SEED)
    sims = sorted(sum(rng.sample(marks, m_late[1])) for _ in range(TRIALS))
    low, high = sims[int(TRIALS * 0.025)], sims[int(TRIALS * 0.975) - 1]
    over = sum(1 for x in sims if x >= m_late[0])
    late_city = collections.Counter(r[1] for r in marked["miyagi"] if month(r) in LATE)
    top_city, top_n = late_city.most_common(1)[0]
    ex_early, ex_late = span("miyagi", False, top_city), span("miyagi", True, top_city)
    akita_city = collections.Counter(r[1] for r in marked["akita"])
    a_top, a_top_n = akita_city.most_common(1)[0]
    peak_m = max(months, key=lambda mm: cell("akita", mm)[0])
    peak_n, peak_all = cell("akita", peak_m)

    def hours(key: str, flag: bool) -> tuple[list[int], int]:
        hs = [int(r[0][11:13]) for r in data[key]["rows"] if r[2] == flag and "T" in r[0]]
        hs = [h for h in hs if h not in SKIP_HOURS]
        return [sum(h in band for h in hs) for _, band in HOURS], len(hs)

    hour_rows, night = [], {}
    for key, name in PREFS:
        for flag, label in ((True, "丁目あり"), (False, "丁目なし")):
            counts, n = hours(key, flag)
            night[key, flag] = (counts[3], n)
            hour_rows.append([f"{name}・{label}"] + [p(c, n) for c in counts] + [f"{f(n)}件"])
    assert all(common.pct(*night[k, True], 1) > common.pct(*night[k, False], 1) for k, _ in PREFS)   # the sentences below say so
    assert common.pct(*m_late, 1) > common.pct(*m_early, 1) and m_late[0] > high
    assert common.pct(*ex_late, 1) > common.pct(*ex_early, 1)

    city_rows = []
    for city, n in late_city.most_common():
        if n < 2:
            break
        early = sum(1 for r in marked["miyagi"] if r[1] == city and month(r) not in LATE)
        city_rows.append([city, f"{f(early)}件", f"{f(n)}件"])
    rest = m_late[0] - sum(int(row[2][:-1]) for row in city_rows)

    def md(d: str) -> str:
        return common.jp(d)[5:]

    month_rows = []
    for mm in months:
        an, at = cell("akita", mm)
        mn, mt = cell("miyagi", mm)
        month_rows.append([f"{mm}月", f"{f(an)}件/{f(at)}件", p(an, at) if at else "—", f"{f(mn)}件/{f(mt)}件", p(mn, mt) if mt else "—"])
    chart_months = [mm for mm in months if cell("akita", mm)[1] and cell("miyagi", mm)[1]]

    lead = (f"住所に「丁目」がつく場所のクマの記録は、秋や冬にも出ています。秋田県と宮城県の今年度の記録{f(total)}件のうち、丁目がつくのは{f(all_marked)}件です。"
            f"宮城県では、丁目つきの割合が4〜9月の{p(*m_early)}から、10〜12月は{p(*m_late)}に上がりました。"
            f"件数が減る季節でも、家の周りの片付けと朝晩の外出の備えは続けておくと安心です。")

    doc = {
        "slug": "chome-address",
        "date": common.today().isoformat(),
        "data_as_of": max(a["last"], m["last"]),
        "title": "丁目のつく住所で熊(クマ)の記録が出るのは何月か。秋田・宮城の今年度分",
        "h1": "丁目のつく住所で、クマの記録は何月に出ているか。秋田県と宮城県の今年度分",
        "description": f"秋田・宮城のクマの記録{f(total)}件で、住所に丁目がつくものを月ごとに調べました。宮城県の割合は4〜9月{p(*m_early)}、10〜12月{p(*m_late)}。時間帯の違いも表にしています。",
        "lead": lead,
        "findings": [
            f"丁目のつく住所の記録は、宮城県で{f(len(marked['miyagi']))}件({p(len(marked['miyagi']), len(m['rows']))})、秋田県で{f(len(marked['akita']))}件({p(len(marked['akita']), len(a['rows']))})でした。",
            f"宮城県の10〜12月は{f(m_late[1])}件のうち{f(m_late[0])}件({p(*m_late)})が丁目つきで、4〜9月の{p(*m_early)}より高い割合でした。",
            f"両県とも、丁目つきの記録は、丁目のつかない記録より夜(19〜3時台)の割合が高くなりました。",
        ],
        "sections": [
            {
                "h2": "月ごとの件数と割合",
                "paragraphs": [
                    "ここでは、住所の文字に「丁目」が入っている記録を「丁目つき」と呼びます。丁目は、町の中を番号で区切った住所につくことが多い表記です。住宅が並ぶ場所を見分けるおおまかな目印として使いました。",
                    f"秋田県で丁目つきの件数が最も多かったのは{peak_m}月で、{f(peak_all)}件のうち{f(peak_n)}件({p(peak_n, peak_all)})でした。10月以降は{f(a_late[1])}件のうち{f(a_late[0])}件({p(*a_late)})です。件数そのものが少ないので、月ごとの割合は数件で大きく変わります。",
                    f"宮城県は、件数全体が10月から減るなかで、丁目つきの割合が上がりました。秋田県の記録は{md(a['last'])}まで、宮城県は{md(m['last'])}までの分です。",
                ],
                "chart": {
                    "kind": "lines",
                    "title": "丁目つきの記録の割合(%)",
                    "desc": f"秋田県と宮城県の月ごとの丁目つきの割合の折れ線グラフ。宮城県は4〜9月が{p(*m_early)}、10〜12月が{p(*m_late)}です。",
                    "x_labels": [f"{mm}月" for mm in chart_months],
                    "series": [{"label": name, "values": [common.pct(*cell(key, mm), 1) for mm in chart_months]} for key, name in PREFS],
                },
                "table": {
                    "head": ["月", "秋田県(丁目つき/全体)", "秋田県の割合", "宮城県(丁目つき/全体)", "宮城県の割合"],
                    "rows": month_rows,
                    "note": "令和8年度の記録です。秋田県の12月分は、まだ入っていません。" if not cell("akita", 12)[1] else "令和8年度の記録です。",
                },
            },
            {
                "h2": "宮城県の秋以降の増え方は、偶然や1つの市の影響か",
                "paragraphs": [
                    f"宮城県の記録{f(len(m['rows']))}件の中で、丁目つきの印だけを無作為に入れ替える計算を{f(TRIALS)}回しました。10〜12月の{f(m_late[1])}件に丁目つきが入る数は、95%の回で{f(low)}〜{f(high)}件でした。実際は{f(m_late[0])}件で、この範囲より多い結果です。{f(m_late[0])}件以上になった回は{f(over)}回でした。",
                    f"一方、10〜12月の丁目つき{f(m_late[0])}件のうち{f(top_n)}件は{top_city}の記録でした。{top_city}を除いて比べると、4〜9月は{p(*ex_early)}、10〜12月は{p(*ex_late)}です。差は小さくなりますが、秋以降のほうが高いことは同じでした。",
                    f"下の表は、10〜12月に丁目つきの記録が2件以上あった宮城県の市町村です。ほかの市町村の分は合わせて{f(rest)}件でした。お住まいの市町村が表にあるときは、家の近くの地区名まで記録で見ておくと、通る道を選びやすくなります。表にない市町村でも、丁目のつく住所の記録が出ないという意味ではありません。",
                    f"秋田県の丁目つき{f(len(marked['akita']))}件は、{f(a_top_n)}件が{a_top}でした。秋田県の数字は、ほぼ{a_top}の町の中の動きと読むのが近いです。",
                ],
                "table": {
                    "head": ["宮城県の市町村", "4〜9月の丁目つき", "10〜12月の丁目つき"],
                    "rows": city_rows,
                    "note": "4〜9月は6か月分、10〜12月は3か月分(12月は途中まで)です。期間の長さが違うので、件数の多い少ないは左右で比べられません。",
                },
            },
            {
                "h2": "丁目つきの記録は、何時に多いか",
                "paragraphs": [
                    f"夜(19〜3時台)の割合は、秋田県では丁目つきが{p(*night['akita', True])}、丁目なしが{p(*night['akita', False])}でした。宮城県は丁目つきが{p(*night['miyagi', True])}、丁目なしが{p(*night['miyagi', False])}です。",
                    "朝の通勤や通学、ごみ出し、夜の帰り道は、暗い時間や人通りの少ない時間と重なります。丁目のある町に住んでいても、記録が出た地区の近くでは、明かりと音の出るものを持って出ると安心です。",
                ],
                "table": {
                    "head": ["区分"] + [h for h, _ in HOURS] + ["件数"],
                    "rows": hour_rows,
                    "note": "時刻のある記録だけです。0時台と12時台は、入力の偏りがあるため除きました。",
                },
            },
            {
                "h2": "次の行動: 家の周りと帰り道を見直す",
                "paragraphs": [
                    "年末年始に帰省する人も、まず実家や自宅の市町村で、最近の記録がある地区を見ておくと予定が立てやすくなります。市町村ごとの記録は[[出没マップと市町村の記録|/live/]]にあります。",
                    "庭に残った柿などの実、屋外に置いた生ごみやペットのえさは、片付けるか屋内に入れます。具体的な方法は[[クマを寄せつけない工夫|/guide/home/]]にまとめました。暗い時間に歩く日の持ち物は[[出かける前の備えと持ち物|/guide/prepare/]]にあります。",
                ],
            },
        ],
        "method": [
            "秋田県と宮城県が公開している令和8年度の目撃・痕跡などの記録を使いました。目撃のほか、足跡や食害などの記録も1件ずつに含みます。",
            "住所や場所の欄の文字に「丁目」が入っていれば丁目つきとしました。地図で建物の有無を調べたものではありません。",
            f"偶然の範囲は、宮城県の{f(len(m['rows']))}件から{f(m_late[1])}件を無作為に選ぶ計算を{f(TRIALS)}回くり返して出しました。",
            "時間帯は、記録に書かれた時刻をそのまま使いました。0時台と12時台は、昼の時刻が0時台で入力された可能性があるため、両県とも除いています。",
            "計算のスクリプトは公開しています。数字はすべてスクリプトが出しています。",
        ],
        "caveats": [
            "丁目がなくても住宅の多い地区はあります。丁目つきの割合は、住宅地に出た割合ではありません。",
            "丁目つきの場所にも、公園や川沿いの茂みなど、家から離れた所が含まれます。",
            "記録は、人が気づいて届け出たものです。人の多い場所や明るい時間ほど届け出が増える可能性があり、クマの数や動きそのものではありません。",
            "同じクマについて複数の届け出があると、件数はその分だけ増えます。",
            "割合が上がった理由は、この記録からは言えません。今年度の1年分で、ほかの年にも当てはまるかは分かっていません。",
        ],
        "credits": [a["credit"], m["credit"]],
        "script": "sites/kuma/research/scripts/chome-address.py",
        "related": [
            {"label": "熊の目撃は何時ごろに報告されているか", "href": "/research/hour-of-day/"},
            {"label": "足跡や糞の記録は何時に多いか", "href": "/research/trace-hours/"},
            {"label": "冬の間もクマの出没はあるのか", "href": "/research/winter-months/"},
            {"label": "クマ対策のグッズの選び方", "href": "/goods/"},
        ],
    }
    common.write_note(doc)


if __name__ == "__main__":
    main()
