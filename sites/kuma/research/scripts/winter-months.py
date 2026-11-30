"""Research note: are bears still reported from December to March?  The four finished winters of the monthly table (data/env_kuma.json).

python sites/kuma/research/scripts/winter-months.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

YEARS = ["R04", "R05", "R06", "R07"]                    # the fiscal years whose December-March is published
WINTER_MONTHS = [12, 1, 2, 3]
AUTUMN_MONTHS = [9, 10, 11]
DAYS = {"R04": 121, "R05": 122, "R06": 121, "R07": 121}  # 1 December - 31 March (February 2024 had 29 days)
MIN_ROW = 10                                             # prefectures shown in the table: at least this many in the newest winter
MOE_OPENED = "2026-11-30"                                # the day the Ministry's page was opened: 出没情報 listed as 速報値 up to September, updated 2026-11-10


def label(y: str) -> str:
    """The winter that ends fiscal year y: R07 -> '2025年12月〜2026年3月'."""
    start = 2018 + int(y[1:])
    return f"{start}年12月〜{start + 1}年3月"


def short(y: str) -> str:
    start = 2018 + int(y[1:])
    return f"{start}→{start + 1}年"


def main() -> None:
    s = common.load_env()["sightings"]
    months = s["months"]
    wi = [months.index(m) for m in WINTER_MONTHS]
    au = [months.index(m) for m in AUTUMN_MONTHS]
    f = lambda x: f"{x:,}"

    nat = s["national"]["monthly"]
    n_m = {y: [nat[y][i] for i in wi] for y in YEARS}
    n_w = {y: sum(n_m[y]) for y in YEARS}
    n_a = {y: sum(nat[y][i] for i in au) for y in YEARS}
    n_year = {y: sum(nat[y]) for y in YEARS}
    dec_share = {y: common.pct(n_m[y][0], n_w[y]) for y in YEARS}
    late = {y: sum(n_m[y][1:]) for y in YEARS}                       # January-March
    per_day = {y: n_w[y] / DAYS[y] for y in YEARS}
    wa = {y: common.pct(n_w[y], n_a[y]) for y in YEARS}
    year_share = {y: common.pct(n_w[y], n_year[y], 1) for y in YEARS}
    low = {y: WINTER_MONTHS[n_m[y].index(min(n_m[y]))] for y in YEARS}
    same_order = sorted(YEARS, key=lambda y: n_w[y]) == sorted(YEARS, key=lambda y: n_a[y])
    biggest = max(YEARS, key=lambda y: n_w[y])
    smallest = min(YEARS, key=lambda y: n_w[y])
    min_per_month = min(v for y in YEARS for v in n_m[y])
    assert all(sum(p["monthly"][y][i] or 0 for p in s["prefectures"]) == nat[y][i] for y in YEARS for i in wi)
    assert all(v is None for p in s["prefectures"] if p["name"] == "北海道" for y in YEARS for v in p["monthly"][y])
    assert biggest == "R07" and smallest == "R04" and same_order and min_per_month > 0

    full = [p for p in s["prefectures"] if all(p["monthly"][y][i] is not None for y in YEARS for i in wi)]
    n = len(full)
    pm = {p["name"]: {y: [p["monthly"][y][i] for i in wi] for y in YEARS} for p in full}
    any_w = {y: sum(1 for q in pm.values() if sum(q[y]) > 0) for y in YEARS}
    all4 = {y: sum(1 for q in pm.values() if all(v > 0 for v in q[y])) for y in YEARS}
    all16 = [name for name, q in pm.items() if all(v > 0 for y in YEARS for v in q[y])]
    zero = {name: sum(1 for y in YEARS for v in q[y] if v == 0) for name, q in pm.items()}
    up = sum(1 for q in pm.values() if sum(q["R07"]) > sum(q["R06"]))
    down = sum(1 for q in pm.values() if sum(q["R07"]) < sum(q["R06"]))
    same = n - up - down
    late_more = [name for name, q in pm.items() if sum(q["R07"][1:]) > q["R07"][0]]
    shown = sorted((name for name, q in pm.items() if sum(q["R07"]) >= MIN_ROW), key=lambda name: -sum(pm[name]["R07"]))
    top = shown[:3]
    shown_late = [name for name in shown if name in late_more]
    march_up = sum(1 for y in YEARS if n_m[y][3] > n_m[y][2])
    assert march_up == len(YEARS) and all(n_m[y][0] == max(n_m[y]) for y in YEARS)
    cmp_text = f"{n}都府県のうち{up}が増え、{down}が減りました" + (f"。残りの{same}は同じ件数です" if same else "")
    r07_any = "すべて" if any_w["R07"] == n else f"{any_w['R07']}"

    yrows = [[short(y), *[f"{f(v)}件" for v in n_m[y]], f"{f(n_w[y])}件", f"{f(n_a[y])}件"] for y in YEARS]
    yhead = ["冬", "12月", "1月", "2月", "3月", "4か月の合計", "直前の9〜11月"]
    prows = [[common.full_name(name), *[f"{f(v)}件" for v in pm[name]["R07"]], f"{f(sum(pm[name]['R07']))}件", f"{f(sum(pm[name]['R06']))}件", f"{zero[name]}か月"] for name in shown]
    phead = ["都道府県", "12月", "1月", "2月", "3月", "4か月の合計", "前の冬の合計", "4回の冬で0件の月"]

    lo, hi = min(n_w.values()), max(n_w.values())
    doc = {
        "slug": "winter-months", "date": common.today().isoformat(), "data_as_of": s["updated"],
        "title": "クマは冬眠の時期にも出る？12〜3月の出没件数を4回の冬で比べた",
        "h1": "クマは冬眠の時期にも出る？12〜3月の出没件数を、4回の冬で比べる",
        "description": (f"公的な月別の表で、12月から3月のクマの出没件数を比べました。2022年から2026年までの4回の冬は、どの月も0件ではありません。"
                        f"直近の冬は{f(n_w['R07'])}件で、12月が{dec_share['R07']:.0f}%を占めます。"),
        "lead": (f"冬眠の時期に入れば、クマの出没はなくなるのでしょうか。公的な月別の表では、12月から3月にも記録があります。北海道を除く全国の合計は、4回の冬で{f(lo)}件から{f(hi)}件まで開きがあり、"
                 f"どの月も0件ではありませんでした。直近の{label('R07')}は{f(n_w['R07'])}件で、1日あたりにすると約{per_day['R07']:.0f}件です。"
                 f"秋よりずっと少なくなりますが、冬のあいだも記録は続いています。"),
        "findings": [
            f"全国の12月〜3月の合計は、古い順に{'、'.join(f(n_w[y]) + '件' for y in YEARS)}です。直近の冬は、最も少なかった冬の{n_w['R07'] / n_w[smallest]:.1f}倍でした。",
            f"冬の記録の中心は12月で、4回とも冬の合計の{min(dec_share.values()):.0f}〜{max(dec_share.values()):.0f}%を占めます。1〜3月だけでも、{f(min(late.values()))}件から{f(max(late.values()))}件ありました。",
            f"月別の数字がそろう{n}都府県のうち、直近の冬は{r07_any}に記録があり、{all4['R07']}では12月から3月のどの月にも記録がありました。",
        ],
        "sections": [
            {"h2": "4回の冬を、月ごとに並べる",
             "paragraphs": [
                 f"国は、クマの出没件数を都道府県別・月別に公表しています。この表から、12月、翌年の1月、2月、3月を1つの冬としてまとめました。12月から3月までがそろっているのは、{label('R04')}から{label('R07')}までの4回です。",
                 f"月ごとに見て、全国の合計が最も少なかったのは、{short('R04')}が{low['R04']}月、{short('R05')}が{low['R05']}月、{short('R06')}が{low['R06']}月、{short('R07')}が{low['R07']}月でした。少ない月でも{f(min_per_month)}件の記録があります。",
                 f"3月は4回とも2月を上回りました。直近の冬は、2月の{f(n_m['R07'][2])}件に対して3月が{f(n_m['R07'][3])}件です。春の山歩きは、3月のうちから備えをして出かけると安心です。",
                 f"冬の合計が年度の合計に占める割合は{min(year_share.values()):.1f}〜{max(year_share.values()):.1f}%です。割合としては小さくても、直近の冬は1日あたり約{per_day['R07']:.0f}件になります。",
             ],
             "table": {"head": yhead, "rows": yrows,
                       "note": "公的な表(速報値)の全国の合計で、北海道は含みません。「2025→2026年」は、2025年12月から2026年3月までを指します。直前の9〜11月は、同じ年の秋の3か月です。"},
             "chart": {"kind": "lines", "x_labels": [f"{m}月" for m in WINTER_MONTHS],
                       "series": [{"label": short(y), "values": n_m[y]} for y in YEARS],
                       "title": "冬の月別の出没件数(全国)",
                       "desc": "4回の冬について、12月から3月までの全国の出没件数を示した折れ線グラフ。どの冬も12月が高く、1月から3月は低い水準で、2025年から2026年の冬がほかの冬より多い。"}},
            {"h2": "秋が多かった年は、冬も多い順だった",
             "paragraphs": [
                 f"直前の秋(9〜11月)の合計は、古い順に{'、'.join(f(n_a[y]) + '件' for y in YEARS)}でした。多い順に並べると、秋と冬で年の順番が同じです。冬の合計は、直前の秋の{min(wa.values()):.0f}〜{max(wa.values()):.0f}%にあたります。",
                 "ただし、比べられるのは4回だけです。秋が多ければ冬も多くなる、という決まりがあるとは、この数からは言えません。今年の冬の件数を、秋の件数から見積もることもできません。",
             ]},
            {"h2": "都府県ごとに見ると",
             "paragraphs": [
                 f"直近の冬に{MIN_ROW}件以上の記録があった{len(shown)}都府県を、合計の多い順に表にしました。多いのは{'、'.join(name + '(' + f(sum(pm[name]['R07'])) + '件)' for name in top)}です。件数の集め方は都府県ごとに違うので、この順をそのまま出没の多さの順とは言えません。",
                 f"4回の冬の16か月すべてに記録があったのは、{'・'.join(all16)}の{len(all16)}県でした。",
                 f"直近の冬を、その前の冬と比べると、{cmp_text}。",
                 (f"表の{len(shown)}都府県のうち、1〜3月の合計が12月を上回ったのは{'・'.join(shown_late)}でした。ほかは、12月の件数が1〜3月の合計以上です。" if shown_late
                  else f"表の{len(shown)}都府県は、どこも12月の件数が1〜3月の合計以上でした。"),
             ],
             "table": {"head": phead, "rows": prows,
                       "note": f"公的な表(速報値)で、4回の冬の月別の数字がそろい、{label('R07')}の合計が{MIN_ROW}件以上の都府県です。「4回の冬で0件の月」は、16か月のうち記録が0件だった月の数です。"}},
            {"h2": "冬に外へ出るときの考え方",
             "paragraphs": [
                 "お住まいの県の行が表にあり、1月や2月にも記録がある場合は、秋に使っていた鈴やラジオを、冬のあいだも手元に残しておくと安心です。表にない県でも、記録がまったくないとは限りません。",
                 "雪の中の作業や里山の散歩の前には、市町村の最新の発表を確認してください。出会わないための備えは[[山に入る前の備え|/guide/prepare/]]に、家の周りで気をつけることは[[クマを寄せつけない工夫|/guide/home/]]にまとめています。",
             ]},
        ],
        "method": [
            f"国の公表資料の都道府県別・月別の表(速報値)を使いました。表の更新日は{common.jp(s['updated'])}です。公表元のページは、{common.jp(MOE_OPENED)}に開いて、出没情報の資料が9月までの速報値として掲載されていることを確認しました。",
            "年度の表のうち、12月から翌年3月までの4か月を足して、1回の冬としました。令和4年度から令和7年度までの4回です。今年度(令和8年度)の冬は、まだ始まったばかりで表にないため、含めていません。",
            f"1日あたりの件数は、冬の合計を日数で割っています。うるう日を含む冬は{DAYS['R05']}日、ほかは{DAYS['R04']}日です。",
            f"都道府県の集計は、16か月すべてに数字がある{n}都府県が対象です。空欄のある道県は、0件と区別がつかないため除きました。全国の合計は表の合計の行を使っています。この行は都府県の合計と一致し、月別の数字がない北海道は含まれません。",
            "計算のスクリプトは公開しています。数字はすべてスクリプトが出しています。",
        ],
        "caveats": [
            "出没の件数は通報や記録の数です。同じクマが何度も記録されることがあり、頭数ではありません。都道府県ごとに、数える対象も違います。",
            "冬の記録が、冬眠していないクマなのか、冬眠の前後のクマなのかは、この表からは分かりません。件数が多い冬の理由も、言えません。",
            "公的な表は速報値で、後から改訂されることがあります。",
            f"比べた冬は4回だけです。{label('R07')}が多かったことは、次の冬も多いことを意味しません。",
        ],
        "credits": [common.MOE_CREDIT],
        "script": "sites/kuma/research/scripts/winter-months.py",
        "related": [
            {"label": "熊の出没は10月から11月にかけてどれだけ減るか", "href": "/research/month-ratio-autumn/"},
            {"label": "11月に入って、熊の記録は減り続けているか", "href": "/research/november-start/"},
            {"label": "今年の最初の記録はいつだったか(市町村別)", "href": "/research/first-sighting/"},
            {"label": "クマに出会わないために(対処法)", "href": "/guide/"},
        ],
    }
    print({"winter": n_w, "autumn": n_a, "dec_share": dec_share, "late": late, "per_day": per_day, "wa": wa, "year_share": year_share, "low": low})
    print({"n": n, "any": any_w, "all4": all4, "all16": all16, "up": up, "down": down, "same": same, "late_more": late_more, "shown": len(shown), "shown_late": shown_late})
    common.write_note(doc)


if __name__ == "__main__":
    main()
