"""/history/<西暦年度>/ : one page per fiscal year of the Ministry's workbook (Heisei 14 on): the 47 prefectures' amounts, raises and effective dates.

Everything is computed from the prefecture rows (`history` entries: fy, label, amount, raise, rank, effective_date); `k` is the build module (esc, yen, jp_date, crumbs).
"""
from __future__ import annotations

from sites.saichin.long_history import yen_text


def years(d: dict) -> list[int]:
    """The fiscal years every prefecture has an entry for, oldest first."""
    sets = [{h["fy"] for h in r["history"]} for r in d["rows"]]
    return sorted(set.intersection(*sets))


def path(fy: int) -> str:
    return f"/history/{fy}/"


def entry(r: dict, fy: int) -> dict:
    return next(h for h in r["history"] if h["fy"] == fy)


def rank_move(r: dict, fy: int) -> int | None:
    """Places gained since the year before (3 = three places up, -2 = two down); None when there is no earlier year."""
    prev = next((h for h in r["history"] if h["fy"] == fy - 1), None)
    return None if prev is None else prev["rank"] - entry(r, fy)["rank"]


def move_label(m: int) -> str:
    return "変わらず" if m == 0 else f"{abs(m)}つ{'上' if m > 0 else '下'}"


def move_sentence(s: dict, fy: int, k) -> str:
    """Who climbed and who fell the most; empty when there is no earlier year or nobody moved."""
    moves = [(rank_move(r, fy), r["name"]) for _, r in s["rows"]]
    if any(m is None for m, _ in moves):
        return ""
    names = lambda ns: k.esc("・".join(ns[:3]) + ("ほか" if len(ns) > 3 else ""))  # noqa: E731
    parts = []
    for best, word in ((max(m for m, _ in moves), "上げた"), (min(m for m, _ in moves), "下げた")):
        if (best > 0 and word == "上げた") or (best < 0 and word == "下げた"):
            parts.append(f"順位を最も{word}のは{names([n for m, n in moves if m == best])}({abs(best)}つ)")
    return f"<p>前の年度と比べると、{'、'.join(parts)}です。</p>" if parts else ""


def summary(d: dict, fy: int, k) -> dict:
    rows = sorted(((entry(r, fy), r) for r in d["rows"]), key=lambda t: (t[0]["rank"], t[1]["name"]))
    amounts = [e["amount"] for e, _ in rows]
    raises = [e["raise"] for e, _ in rows if e["raise"] is not None]
    dates = sorted(e["effective_date"] for e, _ in rows if e["effective_date"])
    yinfo = next(y for y in d["years"] if y["fy"] == fy)
    return {"rows": rows, "hi": max(amounts), "lo": min(amounts), "raises": raises, "dates": dates, "label": rows[0][0]["label"], "avg": yinfo["avg"]}


def sentences(d: dict, fy: int, s: dict, k) -> str:
    rows = s["rows"]
    top = [r["name"] for e, r in rows if e["amount"] == s["hi"]]
    low = [r["name"] for e, r in rows if e["amount"] == s["lo"]]
    names = lambda ns: k.esc("・".join(ns[:3]) + ("ほか" if len(ns) > 3 else ""))  # noqa: E731
    out = [f"{k.esc(s['label'])}({fy}年度)の最低賃金は、最も高い{names(top)}が{yen_text(s['hi'])}、最も低い{names(low)}が{yen_text(s['lo'])}で、差は{yen_text(s['hi'] - s['lo'])}でした。"
           f"全国加重平均は{round(s['avg']):,}円です。"]
    if s["raises"]:
        mx = max(s["raises"])
        big = [r["name"] for e, r in rows if e["raise"] == mx]
        mn = min(s["raises"])
        up_n = sum(1 for v in s["raises"] if v > 0)
        out.append(f"前の年度から上がったのは{up_n}都道府県で、引上げ額が最も大きかったのは{names(big)}の+{yen_text(mx)}"
                   + (f"、最も小さかったのは+{yen_text(mn)}です。" if mn != mx else "です。"))
    if s["dates"]:
        out.append(f"発効日は{k.jp_date(s['dates'][0])}から{k.jp_date(s['dates'][-1])}までにばらけ、同じ年度でも、新しい額が使われ始める日は都道府県で違います。" if s["dates"][0] != s["dates"][-1]
                   else f"発効日は、すべて{k.jp_date(s['dates'][0])}です。")
    return "".join(out)


def table(s: dict, fy: int, k) -> str:
    body = []
    for e, r in s["rows"]:
        rise = "-" if e["raise"] is None else f"+{yen_text(e['raise'])}" if e["raise"] > 0 else yen_text(e["raise"])
        eff = k.jp_date(e["effective_date"]) if e["effective_date"] else "-"
        m = rank_move(r, fy)
        move = "" if m is None else f'<br><small>{move_label(m)}</small>'
        body.append(f'<tr><td>{e["rank"]}{move}</td><td><a href="/{r["slug"]}/">{k.esc(r["name"])}</a></td><td>{yen_text(e["amount"])}</td><td>{rise}</td><td>{eff}</td></tr>')
    return ('<div class="tablewrap"><table><thead><tr><th>順位</th><th>都道府県</th><th>最低賃金</th><th>前の年度から</th><th>発効日</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def page(d: dict, fy: int, cfg: dict, preview: bool, k) -> str:
    ys = years(d)
    s = summary(d, fy, k)
    i = ys.index(fy)
    nav = []
    if i > 0:
        nav.append(f'<li><a href="{path(ys[i - 1])}">前の年度({k.esc(entry(d["rows"][0], ys[i - 1])["label"])})の最低賃金</a></li>')
    if i < len(ys) - 1:
        nav.append(f'<li><a href="{path(ys[i + 1])}">次の年度({k.esc(entry(d["rows"][0], ys[i + 1])["label"])})の最低賃金</a></li>')
    nav.append('<li><a href="/history/">全国の推移(全国加重平均・最高額・最低額)</a></li>')
    nav.append('<li><a href="/analysis/">最低賃金の分析</a></li>')
    title = f"{s['label']}の最低賃金 47都道府県の一覧と引上げ額({fy}年度)"
    desc = f"{s['label']}({fy}年度)の最低賃金を、47都道府県の順位・金額・前の年度からの引上げ額・発効日で一覧にしました。最高は{yen_text(s['hi'])}、最低は{yen_text(s['lo'])}。"
    body = f"""{k.crumbs([("全国", "/"), ("全国の推移", "/history/"), (s['label'], None)])}
<h1>{k.esc(s['label'])}の最低賃金 47都道府県の一覧({fy}年度)</h1>
<p class="lead">{sentences(d, fy, s, k)}</p>
<h2>{k.esc(s['label'])}の都道府県別の最低賃金</h2>
{move_sentence(s, fy, k)}
{table(s, fy, k)}
<h2>ほかの年度を見る</h2>
<ul class="link-list">{"".join(nav)}</ul>
<p class="notice">年度は4月から翌年3月です。順位は同額の都道府県が同じ順位になります。順位の下の「上・下」は、前の年度の順位からの変化です。データの取得日: {k.jp_date(d['fetched_date'])}。</p>"""
    return k.finish(k.layout(cfg, preview, path=path(fy), title=f"{title} | {cfg['site_name']}", description=desc, body=body), d)


def link_list(d: dict, k) -> str:
    """For /history/: the links to every year page, newest first."""
    ys = years(d)
    items = "".join(f'<li><a href="{path(y)}">{k.esc(entry(d["rows"][0], y)["label"])}({y}年度)の最低賃金一覧</a></li>' for y in reversed(ys))
    return f'<h2>年度ごとの最低賃金の一覧</h2>\n<p>各年度の47都道府県の金額・順位・引上げ額・発効日を、1ページずつにまとめています。</p>\n<ul class="link-list cols2">{items}</ul>\n'
