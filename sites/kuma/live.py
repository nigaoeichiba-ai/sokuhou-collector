"""The "latest sightings" section of kuma-sokuho.com: one record list built from every published municipal source, and the pages made from it.

    /live/                       national feed (newest first), the sources, links to every prefecture
    /live/<pref>/                one prefecture: municipalities, newest records, monthly counts
    /live/<pref>/m-xxxxxx/       one municipality (only when it has MIN_CITY_ROWS records this fiscal year)
    /live/feed.xml               Atom feed of the newest records
    /map/ , /map/points.json     map of the last MAP_DAYS days (coordinates only where the source publishes them)

Every number on these pages is counted from the stored rows, so a page cannot disagree with its table.  What each source counts
(sightings only, or traces too) differs, so counts are never added up or compared across sources without saying so.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from urllib.parse import urlparse

from sites.kuma import charts
from sites.kuma.fmt import day_text, fy_label, jp_date, md, n, table
from sokuhou import prefectures as pf
from sokuhou.sitekit import crumbs, esc

MIN_CITY_ROWS = 3        # a municipality with fewer records is listed on its prefecture page but has no page of its own
KEEP_BY_RECORDS = 100    # a municipality page exists only for a municipality with this many records, or one that readers reached from a search (keep_cities.json); the others are listed on the prefecture page
PAGE_RULE = None         # set by sites.kuma.indexing: (slug, city, rows) -> True when the municipality has a page of its own
INDEX_CITY_ROWS = 5      # a municipality page with fewer records stays for readers but asks search engines not to index it (noindex, left out of the sitemap): too thin, and Search Console listed such pages as "crawled - not indexed"
RECENT_ROWS = 100        # rows listed on a prefecture page
CITY_ROWS = 20           # rows listed on a municipality page (the rest is counted by month and kind; the prefecture page lists the newest 100)
FEED_ROWS = 60
HUB_ROWS = 50
MAP_DAYS = 90
FY_MONTHS = (4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3)

# One entry per published source.  key = the data file (data/<key>_kuma.json); "pref" = the prefecture's short name.
LIVE_SOURCES = {
    "miyagi": {"pref": "宮城", "license": "宮城県の規約(出典を明記することを条件に自由に二次利用可)", "name": "宮城県", "label": "宮城県・県の公式", "monthly_label": "目撃のほか、痕跡などを含む",
               "as_of_text": "データは{d}時点です"},
    "yamaguchi": {"pref": "山口", "license": "CC BY", "name": "山口県", "label": "山口県・県警の公式", "monthly_label": "山口県警察が認知した目撃のほか、痕跡などを含む",
                  "as_of_text": "データは{d}の分までです"},
    "okayama": {"pref": "岡山", "license": "公共データ利用規約(第1.0版)", "name": "岡山県", "label": "岡山県・県の公式。更新は不定期", "monthly_label": "種別の区別がなく、すべてを目撃として集計しています",
                "as_of_text": "最新の記録は{d}の分までです(県の更新は不定期で、遅れて載ります)"},
    "yamanashi": {"pref": "山梨", "license": "山梨県オープンデータ利用規約(商用利用可・出典明記)", "name": "山梨県", "label": "山梨県・県の公式。ほぼ毎週更新", "monthly_label": "目撃の記録のみ",
                  "as_of_text": "最新の記録は{d}の分までです"},
    "sorachi": {"pref": "北海道", "scope": "空知管内の24市町のみ", "license": "CC-BY(北海道のサイトポリシー)", "name": "北海道空知総合振興局", "label": "北海道・空知総合振興局の公式(空知管内の24市町)", "monthly_label": "目撃のほか、痕跡などを含む(ヒグマの記録)",
                "as_of_text": "データは{d}時点です"},
    "ishikari": {"pref": "北海道", "scope": "石狩市のみ", "license": "CC BY 4.0(石狩市オープンデータ利用規約・承諾不要)", "name": "北海道石狩市", "label": "石狩市・市の公式(オープンデータ)",
                 "monthly_label": "目撃のほか、痕跡などを含む(ヒグマの記録)", "as_of_text": "最新の記録は{d}の分までです"},
    "toyama": {"pref": "富山", "license": "富山県自然保護課の許可(2026年10月・出典表記は不要)", "name": "富山県", "label": "富山県・県の公式(クマっぷ。位置は載せていません)", "coords": False, "monthly_label": "目撃のほか、痕跡や人身被害の報告を含む",
               "as_of_text": "最新の記録は{d}の分までです"},
    "niigata": {"pref": "新潟", "license": "新潟県環境対策課の許可(2026年10月・出典表記が必要)", "name": "新潟県", "label": "新潟県・県の公式(にいがたクマ出没マップ)",
               "monthly_label": "目撃のほか、痕跡や人身被害の報告を含む", "as_of_text": "最新の記録は{d}の分までです"},
    "akita": {"pref": "秋田", "license": "CC BY 4.0", "name": "秋田県", "label": "秋田県・県の公式。オープンデータは月1回ほど更新", "monthly_label": "目撃のほか、痕跡などを含む(クマの記録のみ)",
              "as_of_text": "最新の記録は{d}の分までです"},
}
# Sources without an explicit licence: counts only (mode "counts" in the stored file); no "license" key, so they never reach the CSV.
LIVE_SOURCES.update({
    "yamagata": {"pref": "山形", "name": "山形県", "label": "山形県・県の公式データを集計(件数のみ)", "monthly_label": "クマ目撃マップの報告(人身被害を含む)",
                 "as_of_text": "最新の記録は{d}の分までです"},
    "aomori": {"pref": "青森", "name": "青森県", "label": "青森県「くまログあおもり」を集計(件数のみ)", "monthly_label": "県が確認した報告のみ(目撃のほか、痕跡などを含む)",
               "as_of_text": "最新の記録は{d}の分までです"},
    "nara": {"pref": "奈良", "name": "奈良県", "label": "奈良県・県の公式データを集計(件数のみ)", "monthly_label": "「クマ」と「クマらしき」の報告を合わせた件数",
             "as_of_text": "最新の記録は{d}の分までです"},
    "saitama": {"pref": "埼玉", "name": "埼玉県", "label": "埼玉県・県の公式データを集計(件数のみ)", "monthly_label": "市町村が県に報告した出没の件数",
                "as_of_text": "最新の記録は{d}の分までです"},
    "gunma": {"pref": "群馬", "name": "群馬県", "label": "群馬県・県の公式データを集計(件数。場所は確認できた目撃だけ)", "monthly_label": "目撃のほか、痕跡の報告を含む",
              "as_of_text": "最新の記録は{d}の分までです"},
    "shizuoka": {"pref": "静岡", "name": "静岡県", "label": "静岡県・県の公式データを集計(件数。場所は確認できた目撃だけ)", "monthly_label": "クマの目撃の報告",
               "as_of_text": "最新の記録は{d}の分までです"},
    "kanagawa": {"pref": "神奈川", "name": "神奈川県", "label": "神奈川県・県の公式データを集計(件数。場所は確認できた目撃だけ)", "monthly_label": "目撃のほか、痕跡や捕獲の報告を含む",
               "as_of_text": "最新の記録は{d}の分までです"},
    "ishikawa": {"pref": "石川", "name": "石川県", "label": "石川県・県の公式データを集計(件数。場所は確認できた目撃だけ)", "monthly_label": "目撃の報告(クマらしき動物を含む)",
               "as_of_text": "最新の記録は{d}の分までです"},
    "fukuchiyama": {"pref": "京都", "scope": "福知山市のみ", "name": "京都府福知山市", "label": "福知山市・市の公式データを集計(件数。場所は確認できた目撃だけ)",
                    "monthly_label": "クマの目撃の場所のお知らせ", "as_of_text": "最新の記録は{d}の分までです"},
    "nagano": {"pref": "長野", "scope": "長野市のみ", "name": "長野県長野市", "label": "長野市・市の公式データを集計(件数。場所は確認できた目撃だけ)",
               "monthly_label": "目撃のほか、痕跡(出没)の報告を含む", "as_of_text": "最新の記録は{d}の分までです(市の更新は月1回)"},
    "higumap": {"pref": "北海道", "scope": "道内の一部の市町村のみ", "no_source": True, "name": "北海道の市町村", "label": "複数の公開情報で一致を確認できた市町村の件数",
                "monthly_label": "目撃のほか、痕跡や捕獲などの報告を含む", "as_of_text": "最新の記録は{d}の分までです"},
    "fukushima_media": {"pref": "福島", "scope": "福島県内の一部の市町村のみ", "no_source": True, "confirmed_only": True, "name": "福島県内の市町村", "label": "複数の公開情報で一致を確認できた目撃",
                        "monthly_label": "目撃のほか、痕跡の報告を含む", "as_of_text": "最新の記録は{d}の分までです"},
    "otsu": {"pref": "滋賀", "scope": "大津市のみ", "name": "滋賀県大津市", "label": "大津市・市の公式(件数のみ)", "monthly_label": "目撃のほか、痕跡や錯誤捕獲の報告を含む",
             "as_of_text": "最新の記録は{d}の分までです"},
})


# Prefectures whose data is NOT published, by the prefecture's own answer: the prefecture's page says so instead of showing counts.
# Fukushima: the prefecture answered (2026-11) that its bear sightings may not be used on a site with advertising.
WITHHELD = {
    "福島": {"name": "福島県", "note": "福島県は、県の許可が得られていないため、県が公表しているクマの目撃情報(市町村別の件数など)を載せていません。"
                                          "福島県の出没・人身被害・捕獲などの数字は、環境省の資料によるものです。県の目撃情報は使わず、"
                                          "別々の2つの公開情報が一致した目撃だけを載せています(福島県内の市町村の件数)。目撃の最新の情報は、福島県の公式ページでご確認ください。",
            "note_none": "福島県は、県の許可が得られていないため、県が公表しているクマの目撃情報(市町村別の件数など)を載せていません。"
                         "福島県の出没・人身被害・捕獲などの数字は、環境省の資料によるものです。目撃の最新の情報は、福島県の公式ページでご確認ください。"},
}


def fy_of(day: str) -> str:
    y, m = int(day[:4]), int(day[5:7])
    return f"R{(y if m >= 4 else y - 1) - 2018:02d}"


def city_slug(pref_slug: str, city: str) -> str:
    """A stable ASCII URL name (the same prefecture and municipality always give the same address, with no list to maintain)."""
    return "m-" + hashlib.sha1(f"{pref_slug}/{city}".encode("utf-8")).hexdigest()[:6]


def norm_city(city: str) -> str:
    """'阿武郡阿武町' and '阿武町' are one municipality: the county prefix is dropped."""
    return re.sub(r"^[^市区町村]{1,5}郡(?=[^市区町村郡]+[町村]$)", "", city.strip())


def place_text(city: str, place: str) -> str:
    return place if city in place else f"{city}{place}"


# ---------------------------------------------------------------- records

def build_records(d: dict) -> list[dict]:
    """Every stored row of the current fiscal year, one dict each, newest first.  d = build.prepare() + live + live_prefs."""
    out: list[dict] = []
    for src in d["live_prefs"]:
        pref = LIVE_SOURCES[src["key"]]["pref"]
        for x in src["items"]:
            out.append({"src": src["key"], "pref": pref, "slug": pf.SLUG[pref], "city": norm_city(x["city"]), "place": x["place"],
                        "at": x["observed_at"], "kind": x["kind"], "count": x.get("count"), "lat": x.get("lat"), "lon": x.get("lon")})
    cur = d["cur"]
    out = [r for r in out if fy_of(r["at"]) == cur]
    out.sort(key=lambda r: (r["at"], r["place"]), reverse=True)
    return out


def sources_info(d: dict) -> dict[str, dict]:
    """Per source: name, prefecture, as-of date, credit, source page, update note (what a reader needs to judge the numbers)."""
    out: dict[str, dict] = {}
    for src in d["live_prefs"]:
        out[src["key"]] = {"name": src["name"], "pref": LIVE_SOURCES[src["key"]]["pref"], "as_of": src["as_of"], "credit": src["credit"],
                           "page": src["page"], "note": src["update_note"], "monthly": src["monthly"], "monthly_label": src["monthly_label"],
                           "label": src["label"], "fetched": src["fetched_date"], "as_of_text": src["as_of_text"], "after": src["after"]}
    return out


def ago_text(day: str, today: date) -> str:
    k = (today - date.fromisoformat(day[:10])).days
    return "きょう" if k <= 0 else ("きのう" if k == 1 else f"{k}日前")


def group(records: list[dict]) -> dict[str, dict[str, list[dict]]]:
    out: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for r in records:
        out[r["slug"]][r["city"]].append(r)
    return out


def prepare_live(d: dict, today: date) -> dict:
    """today = the day the site is built (JST): "2 days ago" and "last 30 days" count from it, so a page never claims a stale 'today'."""
    records = build_records(d)
    infos = sources_info(d)
    return {"records": records, "infos": infos, "today": today, "by_pref": group(records), "counts": d.get("live_counts", [])}


def last30(rows: list[dict], today: date) -> int:
    lo = (today - timedelta(days=29)).isoformat()
    return sum(1 for r in rows if lo <= r["at"][:10] <= today.isoformat())


def hot_cities(lv: dict, limit: int = 10) -> list[dict]:
    """The municipalities with the most records in the last 30 days (only those that have a page of their own): for the home page's links."""
    out = []
    for slug, cities in lv["by_pref"].items():
        for city, rows in cities.items():
            k = last30(rows, lv["today"])
            if k and city_has_page(rows, slug, city):
                out.append({"slug": slug, "city": city, "pref": pref_name(slug), "last30": k, "latest": rows[0]["at"][:10]})
    out.sort(key=lambda x: (-x["last30"], x["latest"], x["city"]))
    return out[:limit]


def city_has_page(rows: list[dict], slug: str | None = None, city: str | None = None) -> bool:
    if len(rows) < MIN_CITY_ROWS:
        return False
    return PAGE_RULE(slug, city, rows) if (PAGE_RULE and slug and city) else True


def city_url(slug: str, city: str) -> str:
    return f"/live/{slug}/{city_slug(slug, city)}/"


def pref_name(slug: str) -> str:
    short = next(k for k, v in pf.SLUG.items() if v == slug)
    return pf.full(short)


def kind_note(infos: dict, slug: str) -> str:
    names = [i["monthly_label"] for k, i in infos.items() if pf.SLUG[i["pref"]] == slug and i["monthly_label"]]
    return names[0] if names else ""


# ---------------------------------------------------------------- html pieces

def record_rows(rows: list[dict], with_pref: bool = False, with_city_link: bool = False, by_slug_cities: dict | None = None) -> str:
    lines = []
    for r in rows:
        place = esc(place_text(r["city"], r["place"]))
        if with_city_link and by_slug_cities is not None and city_has_page(by_slug_cities.get(r["slug"], {}).get(r["city"], []), r["slug"], r["city"]):
            place = f'<a href="{city_url(r["slug"], r["city"])}">{esc(r["city"])}</a>' + esc(r["place"][len(r["city"]):] if r["place"].startswith(r["city"]) else r["place"])
        cells = [day_text(r["at"], year=True), (esc(pf.full(r["pref"])) + " " if with_pref else "") + place, esc(r["kind"])]
        lines.append(cells)
    return table(["日時", "場所", "種別"], lines)


def stat(label: str, big: str, sub: str, strong: bool = False) -> str:
    return f'<div class="stat{" strong" if strong else ""}"><span>{label}</span><b>{big}</b><span>{sub}</span></div>'


def stats_html(cur_rows: int, recent: int, latest: dict | None, today: date, fy: str, what: str = "記録") -> str:
    s = stat(f"{fy_label(fy)}の{what}", f"{n(cur_rows)}件", "公表された、すべての記録", True)
    s += stat("直近30日", f"{n(recent)}件", f"{md((today - timedelta(days=29)).isoformat())}から{md(today.isoformat())}まで")
    if latest:
        s += stat("最新の記録", md(latest["at"][:10]), ago_text(latest["at"], today))
    return f'<div class="stats">{s}</div>'


def source_notes(infos: dict, keys: list[str]) -> str:
    out = ""
    for k in keys:
        i = infos[k]
        where = "位置の座標は、地図にだけ使っています。" if LIVE_SOURCES.get(k, {}).get("coords", True) else "位置の座標は、載せていません。"
        out += (f'<p class="notice credit">{esc(i["credit"])}。{where}{esc(i["note"])}。取得日: {jp_date(i["fetched"])}。'
                f'</p>\n')
    return out


CAUTION = ("通報から掲載まで日がかかること、同じ出没が重ねて通報されること、クマ以外の動物の見間違いが"
           "含まれます。自治体ごとに、数える対象(目撃のみか、痕跡などを含むか)と更新の時期が違うため、<strong>自治体どうしの件数の大小は、"
           "そのまま比べられません</strong>。")


CITY_CAUTION = "自治体ごとに数え方と更新の時期が違うため、<strong>自治体どうしの件数の大小は、そのまま比べられません</strong>。"


# ---------------------------------------------------------------- pages

def hub_page(page, d: dict, lv: dict) -> str:
    recs, infos, today = lv["records"], lv["infos"], lv["today"]
    cur = d["cur"]
    by_pref = lv["by_pref"]
    latest = recs[0] if recs else None
    src_rows = []
    for k, i in sorted(infos.items(), key=lambda kv: kv[1]["as_of"], reverse=True):
        slug = pf.SLUG[i["pref"]]
        rows = [r for r in recs if r["src"] == k]
        src_rows.append([f'<a href="/live/{slug}/">{esc(i["name"])}</a>', n(len(rows)), md(i["as_of"]) + "の分まで", esc(i["note"])])
    pref_links = "".join(
        f'<li><a href="/live/{slug}/">{esc(pref_name(slug))}</a><span>{n(sum(len(v) for v in cities.values()))}件</span></li>'
        for slug, cities in sorted(by_pref.items(), key=lambda kv: -sum(len(v) for v in kv[1].values())))
    body = f"""{crumbs([("全国", "/"), ("最新の目撃情報", None)])}
<h1>最新のクマの目撃情報(自治体の公式)</h1>
<p class="lead">環境省の数字は、公表まで1〜2か月かかります。ここでは、自治体が公式に公表している目撃情報を、取得できるところから順に載せています。いまは、{len(infos)}か所({'・'.join(i['name'] for i in infos.values())})です。</p>
{stats_html(len(recs), last30(recs, today), latest, today, cur)}
<p><a class="btn" href="/map/">地図を開く(現在地の近くを探す)</a>{' <a href="/data/">データ(CSV)をダウンロード</a>' if licensed_sources(lv) else ''}</p>
<h2>新しい順の記録(全国)</h2>
{record_rows(recs[:HUB_ROWS], with_pref=True, with_city_link=True, by_slug_cities=by_pref)}
<p class="notice">直近{HUB_ROWS}件です。道府県ごとの全件と、月別・市町村別は、下の道府県のページに載せています。{CAUTION}</p>
<h2>道府県別(取得できたところ)</h2>
<ul class="mini-list">{pref_links}</ul>
<h2>取得元と、更新の状況</h2>
{table(["取得元", f"{fy_label(cur)}の記録", "最新", "更新について"], src_rows)}
{counts_section(lv)}<p class="notice">再利用の許可が明示されている取得元は、詳しい記録を載せています。明示されていない取得元は、件数と最新の日付だけです{'(複数の公開情報で一致を確認できた目撃は、場所も載せています)' if any(c.get('records') for c in lv.get('counts') or []) else '(場所などの詳しい記録は載せていません)'}。載っていない地域は、<a href="/ranking/sightings/">各道府県のページ</a>で件数を確認し、いまの情報は都道府県・市町村の発表をご覧ください。取得は、週1回です。取得元は<a href="/cite/">データの数え方・利用条件・引用のしかた</a>にまとめています。都道府県ごとの状況は<a href="/official/">都道府県別の最新の情報と環境省の件数</a>にまとめています。<a href="/search/">市町村名から探す</a>こともできます。</p>"""
    return page(path="/live/", title=f"クマの最新の目撃情報(自治体の公式・{len(infos)}か所・{fy_label(cur)})",
                description=f"{'・'.join(i['name'] for i in infos.values())}が公表しているクマの目撃情報を新しい順に一覧にしています。{fy_label(cur)}の記録は{n(len(recs))}件です。",
                body=body, alternates=(("最新の目撃", "/live/feed.xml"),))


def counts_section(lv: dict) -> str:
    """The hub's block for the sources shown as counts only."""
    cs = lv.get("counts") or []
    if not cs:
        return ""
    cur = cs[0]["fy"]
    if any(c.get("records") for c in cs):
        rows = [[f'<a href="/live/{c["slug"]}/">{esc(c["name"])}</a>', n(c["total"]), md(c["latest"]) + "の分まで", (n(len(c["records"])) + "件") if c.get("records") else "-"] for c in cs]
        return ("<h2>件数を載せている取得元</h2>\n<p>次の取得元は、件数と最新の日付を載せています。複数の公開情報で一致を確認できた目撃は、場所も載せています(それ以外の詳しい記録は載せていません)。</p>\n"
                + table(["取得元", f"{fy_label(cur)}の件数", "最新", "場所を確認できた目撃"], rows) + "\n")
    rows = [[f'<a href="/live/{c["slug"]}/">{esc(c["name"])}</a>', n(c["total"]), md(c["latest"]) + "の分まで"] for c in cs]
    return ("<h2>件数だけを載せている取得元</h2>\n<p>次の取得元は、件数と最新の日付だけを載せています(詳しい記録は載せていません)。</p>\n"
            + table(["取得元", f"{fy_label(cur)}の件数", "最新"], rows) + "\n")


def month_counts(rows: list[dict]) -> dict[int, int]:
    c = Counter(int(r["at"][5:7]) for r in rows)
    return {m: c[m] for m in FY_MONTHS if c.get(m)}


def month_table(rows: list[dict]) -> str:
    mc = month_counts(rows)
    return table(["月", "記録"], [[f"{m}月", n(v)] for m, v in mc.items()])


def pref_live_page(page, d: dict, lv: dict, slug: str, links: dict) -> str:
    recs, infos, today = lv["records"], lv["infos"], lv["today"]
    cur = d["cur"]
    cities = lv["by_pref"][slug]
    rows = [r for r in recs if r["slug"] == slug]
    pname = pref_name(slug)
    keys = sorted({r["src"] for r in rows})
    names = "・".join(infos[k]["name"] for k in keys)
    note = kind_note(infos, slug)
    extras = [c for c in lv["counts"] if c["slug"] == slug]          # counts-only sources of the same prefecture: a section below the records
    scopes = [LIVE_SOURCES[k]["scope"] for k in keys + [c["key"] for c in extras] if LIVE_SOURCES.get(k, {}).get("scope")]
    # a prefecture page that covers only part of the prefecture says so (every source scoped: all the scopes, e.g. "空知管内の24市町、石狩市のみ")
    scope = "、".join(s.removesuffix("のみ") for s in scopes) + "のみ" if scopes and len(scopes) == len(keys) + len(extras) else ""
    pname_s = f"{pname}({scope})" if scope else pname
    city_rows = []
    for city, cr in sorted(cities.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        label = f'<a href="{city_url(slug, city)}">{esc(city)}</a>' if city_has_page(cr, slug, city) else esc(city)
        city_rows.append([label, n(len(cr)), n(last30(cr, today)), md(cr[0]["at"][:10])])
    after = "".join(f'<p class="notice">{esc(infos[k]["name"])}の表には、日付が公表時点より後になっている記録が{infos[k]["after"]}件あります(入力の誤りの可能性があります)。一覧と件数からは除いています。</p>\n'
                    for k in keys if infos[k]["after"])
    published = "".join(f'<p>{esc(i["label"])}。{esc(i["as_of_text"].format(d=jp_date(i["as_of"])))}。</p>\n' for k, i in infos.items() if k in keys)
    official = links.get(next(k for k, v in pf.SLUG.items() if v == slug)) or []
    off_html = ""      # the prefecture's own pages are not linked (owner 2026-11-15)
    month_blocks = ""
    for k in keys:
        i = infos[k]
        mine = [r for r in rows if r["src"] == k]
        mc = month_counts(mine)
        chart = charts.bars([f"{m}月" for m in mc], list(mc.values()), title=f"{i['name']}の月別の記録", desc=f"{i['name']}が公表した{fy_label(cur)}の記録の月別の件数", uid=f"m{k}") if len(mc) >= 2 else ""
        month_blocks += f"<h3>{esc(i['name'])}</h3>\n{chart}{month_table(mine)}\n"
    body = f"""{crumbs([("全国", "/"), ("最新の目撃情報", "/live/"), (pname, None)])}
<h1>{esc(pname_s)}の熊(クマ)出没・目撃情報({fy_label(cur)}・{esc(names)}の公式)</h1>
<p class="lead">{esc(names)}が公表している{fy_label(cur)}の記録は、{n(len(rows))}件です{('(' + esc(note) + ')') if note else ''}。市町村ごとの件数と新しい順の記録を載せています。</p>
{stats_html(len(rows), last30(rows, today), rows[0], today, cur)}
{published}{after}<h2>市町村別の記録({fy_label(cur)})</h2>
{table(["市町村", "記録", "直近30日", "最新"], city_rows)}
<p class="notice">市町村名にリンクがあるのは、その市町村のページがある市町村です(記録が{KEEP_BY_RECORDS}件以上、または検索でよく見られているページ)。ほかの市町村も、件数と最新の日付は、この表に載っています。</p>
<h2>新しい順の記録</h2>
{record_rows(rows[:RECENT_ROWS], with_city_link=True, by_slug_cities=lv["by_pref"])}
<p class="notice">直近{min(RECENT_ROWS, len(rows))}件です。{CAUTION}</p>
<h2>月別の記録</h2>
{month_blocks}{extra_counts_html(extras, today)}<p><a href="/map/?pref={slug}" rel="nofollow">{esc(pname)}の目撃を地図で確認</a> ・ <a href="/{slug}/">{esc(pname)}の出没件数・人身被害(環境省)</a></p>
{('<h2>' + esc(pname) + 'の公式の出没情報</h2>' + off_html) if off_html else ''}
<p><a href="/live/{slug}/feed.xml">{esc(pname)}の最新の目撃(フィード)</a>を、フィードリーダーに登録すると、新しい記録が公表されるたびに届きます。</p>
{source_notes(infos, keys)}"""
    return page(path=f"/live/{slug}/", title=f"{pname_s}の熊(クマ)出没・目撃情報【最新{md(rows[0]['at'][:10])}】{fy_label(cur)}・{n(len(rows))}件・市町村別",
                description=f"{pname_s}の熊(クマ)の目撃情報を、新しい順・市町村別に一覧にしています。最新は{md(rows[0]['at'][:10])}の{place_text(rows[0]['city'], rows[0]['place'])}。{fy_label(cur)}は{n(len(rows))}件です。",
                body=body, alternates=((f"{pname}の最新の目撃", f"/live/{slug}/feed.xml"),))


NO_SOURCE_NOTE = ("複数の公開情報で一致を確認できた市町村の分だけを載せています。公開されている情報から、このサイトが項目を抽出し、市町村別・月別に集計したもので、各市町村が作成・保証したものではありません。"
                  "日付や市町村が読めない行の割合の検査など、集計の検算は、このサイトで行っています。掲載の中止をご希望の場合は、<a href=\"/contact/\">お問い合わせ</a>からご連絡ください。")


def extra_counts_note(c: dict) -> str:
    if LIVE_SOURCES.get(c["key"], {}).get("no_source"):          # published as a widely known fact: no source, no link (owner, 2026-10-13)
        return f'<p class="notice">{NO_SOURCE_NOTE}取得日: {jp_date(c["fetched"])}。{esc(c["note"])}。</p>'
    return (f'<p class="notice">{COUNTS_NOTE.format(name=esc(c["name"]))}'
            f'取得日: {jp_date(c["fetched"])}。{esc(c["note"])}。</p>')


def extra_counts_html(extras: list[dict], today: date) -> str:
    """Counts-only sources of a prefecture that also has a record page: municipality table and month table, each with its source and note."""
    out = ""
    for c in extras:
        cur = c["fy"]
        mc = {m: c["monthly"][str(m)] for m in FY_MONTHS if c["monthly"].get(str(m))}
        rows = [[esc(city), n(k), md(latest)] for city, k, latest in c["munis"]]
        out += f"""<h2>{esc(c['name'])}の件数({fy_label(cur)})</h2>
<p>{esc(c['name'])}が公開している{fy_label(cur)}の記録は、{n(c['total'])}件(上の記録とは別の市町村の分)です。最新は{md(c['latest'])}({ago_text(c['latest'], today)})の分です。件数と最新の日付だけを載せています。</p>
{table(["市町村", "件数", "最新の日付"], rows)}
{table(["月", "件数"], [[f"{m}月", n(v)] for m, v in mc.items()])}
{extra_counts_note(c)}
"""
    return out


def longest_gap(rows: list[dict]) -> tuple[int, date, date] | None:
    """The longest run of days without a record between the first and the last record of the year: (days, first empty day, last empty day)."""
    days = sorted({date.fromisoformat(r["at"][:10]) for r in rows})
    best = None
    for a, b in zip(days, days[1:]):
        k = (b - a).days - 1
        if k > 0 and (best is None or k > best[0]):
            best = (k, a + timedelta(days=1), b - timedelta(days=1))
    return best


def city_facts(slug: str, city: str, rows: list[dict], lv: dict, today: date) -> dict:
    """What is true of this municipality's records, as sentences (each only when it applies, so pages differ in which sentences they carry and in the names they mention):
    'lead' (three sentences, the most notable first) and 'items' (the other facts, for the list under the heading)."""
    pname = pref_name(slug)
    N = len(rows)
    recent = last30(rows, today)
    lo, hi = (today - timedelta(days=59)).isoformat(), (today - timedelta(days=30)).isoformat()
    prev = sum(1 for r in rows if lo <= r["at"][:10] <= hi)
    ranked = sorted(lv["by_pref"][slug].items(), key=lambda kv: (-len(kv[1]), kv[0]))
    rank = next(i for i, (c, _) in enumerate(ranked, 1) if c == city)
    total = sum(len(v) for v in lv["by_pref"][slug].values())
    share = round(N / total * 100)
    first_city, first_n = ranked[0][0], len(ranked[0][1])
    kinds = Counter(r["kind"] for r in rows)
    days = len({r["at"][:10] for r in rows})
    peak = peak_week(rows)
    gap = longest_gap(rows)
    first_day = min(r["at"][:10] for r in rows)
    # 1. the last 30 days
    if recent == 0 and prev == 0:
        cmp = f"直近60日(その前の30日を含む)には、記録がありません。最後の記録は{md(rows[0]['at'][:10])}です"
        trend = cmp
    elif recent == 0:
        trend = f"直近30日の記録はなく、その前の30日には{n(prev)}件ありました"
    else:
        word = "増えています" if recent > prev else ("減っています" if recent < prev else "同じです")
        trend = f"直近30日は{n(recent)}件で、その前の30日({n(prev)}件)より{word}" if recent != prev else f"直近30日は{n(recent)}件で、その前の30日({n(prev)}件)と同じです"
    # 2. where it stands in the prefecture
    if rank == 1:
        where = f"{esc(pname)}で記録を載せている{n(len(ranked))}市町村のうち、最も記録の多い市町村です" + (f"(2位は{esc(ranked[1][0])}の{n(len(ranked[1][1]))}件)" if len(ranked) > 1 else "")
    elif rank <= 3:
        where = f"{esc(pname)}で記録を載せている{n(len(ranked))}市町村のうち、記録の数は{n(rank)}位で、1位は{esc(first_city)}({n(first_n)}件)です"
    elif rank > len(ranked) / 2:
        where = f"{esc(pname)}で記録を載せている{n(len(ranked))}市町村のうち、記録の数は{n(rank)}位と、少ない側です。1位の{esc(first_city)}は{n(first_n)}件です"
    else:
        where = f"{esc(pname)}で記録を載せている{n(len(ranked))}市町村のうち、記録の数は{n(rank)}位です"
    where += f"。県内の記録{n(total)}件のうち、この市町村は{n(share)}%を占めます" if share >= 5 else ""
    # 3. the busiest week, when it holds a large part of the year
    if peak and peak[2] / N >= 0.3:
        conc = f"記録の{n(round(peak[2] / N * 100))}%({n(peak[2])}件)は、{md(peak[0].isoformat())}から{md(peak[1].isoformat())}の7日間に集まっています"
    elif peak:
        conc = f"記録が最も集まったのは、{md(peak[0].isoformat())}から{md(peak[1].isoformat())}の7日間で、{n(peak[2])}件です"
    else:
        conc = ""
    # 4. kinds
    if len(kinds) == 1:
        kind_s = f"記録は、すべて「{esc(next(iter(kinds)))}」です"
    else:
        kind_s = "種別の内訳は、" + esc("、".join(f"{k}{n(v)}件" for k, v in kinds.most_common(4))) + "です"
    # 5. days and the gap
    day_s = f"記録のあった日は{n(days)}日です(最新は{md(rows[0]['at'][:10])})"
    if gap and gap[0] >= 14:
        day_s += f"。記録のない日が最も長く続いたのは、{md(gap[1].isoformat())}から{md(gap[2].isoformat())}の{n(gap[0])}日間です"
    first_s = f"年度の最初の記録は{md(first_day)}で、4月ではありません" if first_day[5:7] != "04" else ""
    lead = [trend + "。", where + "。"] + ([conc + "。"] if conc else [])
    items = [kind_s + "。", day_s + "。"] + ([first_s + "。"] if first_s else [])
    return {"lead": lead, "items": items}


def trend_html(slug: str, city: str, rows: list[dict], lv: dict, today: date) -> str:
    """The list under the heading: the facts that are not in the lead (the last 30 days and the rank are in the lead)."""
    f = city_facts(slug, city, rows, lv, today)
    items = list(f["items"])
    return "<ul>\n" + "\n".join(f"<li>{x}</li>" for x in items) + "\n</ul>"


def peak_week(rows: list[dict]) -> tuple[date, date, int] | None:
    """The 7-day window (starting on a record's day) with the most records, only when it is the single such window and holds at least 3 records."""
    days = sorted(date.fromisoformat(r["at"][:10]) for r in rows)
    best, starts = 0, []
    for i, a in enumerate(days):
        k = sum(1 for b in days[i:] if (b - a).days <= 6)
        if k > best:
            best, starts = k, [a]
        elif k == best and a not in starts:
            starts.append(a)
    if best < 3 or len(starts) != 1:
        return None
    return starts[0], starts[0] + timedelta(days=6), best


def season_sentence(d: dict, slug: str, peak_m: int) -> str:
    """This municipality's peak month so far, next to the month in which the Ministry's table has the prefecture's sightings highest in the last full year.
    Only for prefectures that have a Ministry row; the two are counted differently, which the sentence says."""
    r = d["by_slug"].get(slug)
    if not r or not r["has"]:
        return ""
    done = d["done"]
    vals = r["monthly"][done]
    pm = d["months"][max(range(12), key=lambda i: vals[i] or 0)]
    if peak_m == pm:
        return ""
    return (f"<p>環境省の表では、{esc(pref_name(slug))}全体の出没が{fy_label(done)}に最も多かったのは{pm}月です。この市町村の{fy_label(d['cur'])}の記録は、これまでのところ{peak_m}月が最多です。"
            "環境省の表は、都道府県が数える対象で集計した数字で、自治体の記録とは数え方が違います。</p>")


def reading_notes(infos: dict, keys: list[str], rows: list[dict]) -> str:
    """How this municipality's records are counted (its source's own wording), what kinds its rows hold, and how far its source is updated."""
    kinds = Counter(r["kind"] for r in rows)
    parts = []
    for k in keys:
        i = infos[k]
        if i["monthly_label"]:
            parts.append(f"{esc(i['name'])}の件数の数え方は、「{esc(i['monthly_label'])}」です。")
        parts.append(f"{esc(i['as_of_text'].format(d=jp_date(i['as_of'])))}。")
    trace = [k for k in kinds if "目撃" not in k]
    if trace and any("目撃" in k for k in kinds):
        sight = sum(v for k, v in kinds.items() if "目撃" in k)
        parts.append(f"このページの記録のうち、目撃は{n(sight)}件で、残り{n(len(rows) - sight)}件は{esc('・'.join(trace))}です。" + ("痕跡は、クマがいた形跡で、姿を見た件数とは別に考えます。" if any("痕跡" in k for k in trace) else ""))
    return "<p>" + "".join(parts) + "</p>"


def short_place(city: str, place: str) -> str:
    """The place text without the prefecture, county and municipality in front of it and without a trailing 地内/付近."""
    i = place.find(city)
    x = place[i + len(city):] if i >= 0 else place
    return re.sub(r"[\s　]*(地内|付近|周辺)$", "", x.strip()).strip()


def places_html(city: str, rows: list[dict]) -> str:
    """Where this municipality's records fall, from the place text of its own rows: places that repeat, and the newest places (two short lists)."""
    c = Counter(short_place(city, r["place"]) for r in rows)
    again = [(k, v) for k, v in c.most_common(8) if v >= 2 and k]
    out = ""
    if again:
        out += "<p>同じ場所で、記録が重なっています。</p>\n<ul>" + "".join(f"<li>{esc(k)}: {n(v)}件</li>" for k, v in again) + "</ul>\n"
    newest = []
    for r in rows:
        k = short_place(city, r["place"])
        if k and k not in newest:
            newest.append(k)
        if len(newest) == 5:
            break
    if newest:
        out += "<p>新しい記録の場所は、次のとおりです。</p>\n<ul>" + "".join(f"<li>{esc(k)}</li>" for k in newest) + "</ul>\n"
    return out


def city_page(page, d: dict, lv: dict, slug: str, city: str, links: dict) -> str:
    infos, today = lv["infos"], lv["today"]
    cur = d["cur"]
    pname = pref_name(slug)
    rows = lv["by_pref"][slug][city]
    keys = sorted({r["src"] for r in rows})
    last = rows[0]
    recent = last30(rows, today)
    mc = month_counts(rows)
    peak_m = max(mc, key=lambda m: mc[m])
    others = [(c, cr) for c, cr in sorted(lv["by_pref"][slug].items(), key=lambda kv: (-len(kv[1]), kv[0])) if c != city and city_has_page(cr, slug, c)][:12]
    other_html = ("<ul class='pref-nav'>" + "".join(f'<li><a href="{city_url(slug, c)}">{esc(c)}<span>{n(len(cr))}件</span></a></li>' for c, cr in others) + "</ul>") if others else ""
    chart = charts.bars([f"{m}月" for m in mc], list(mc.values()), title=f"{city}の月別の記録", desc=f"{city}の{fy_label(cur)}の記録の月別の件数", uid="cm") if len(mc) >= 2 else ""
    note = kind_note(infos, slug)
    with_count = [r for r in rows if r["count"]]
    season = season_sentence(d, slug, peak_m)
    facts = city_facts(slug, city, rows, lv, today)
    body = f"""{crumbs([("全国", "/"), ("最新の目撃情報", "/live/"), (pname, f"/live/{slug}/"), (city, None)])}
<h1>{esc(city)}の熊(クマ)出没・目撃情報({esc(pname)}・{fy_label(cur)})</h1>
<p class="lead">{esc(pname)}{esc(city)}で、{esc('・'.join(infos[k]['name'] for k in keys))}が公表した{fy_label(cur)}の記録は{n(len(rows))}件です。{"".join(facts["lead"])}最新は{md(last['at'][:10])}({ago_text(last['at'], today)})の「{esc(last['place'])}」です。</p>
{stats_html(len(rows), recent, last, today, cur)}
<p class="alert">最新の記録: {md(last['at'][:10])}({ago_text(last['at'], today)}) {esc(place_text(city, last['place']))}({esc(last['kind'])})</p>
<h2>{esc(city)}の傾向({fy_label(cur)})</h2>
{trend_html(slug, city, rows, lv, today)}
<h2>{esc(city)}の月別の記録</h2>
<p>{fy_label(cur)}は、{peak_m}月が最も多く({n(mc[peak_m])}件)でした{('(' + esc(note) + ')') if note else ''}。</p>
{season}{chart}{month_table(rows)}
<h2>数え方と、読むときの注意</h2>
{reading_notes(infos, keys, rows)}
<h2>新しい順の記録{('(直近' + str(CITY_ROWS) + '件)') if len(rows) > CITY_ROWS else ''}</h2>
{places_html(city, rows)}{record_rows(rows[:CITY_ROWS])}
<p class="notice">{CITY_CAUTION}</p>
<p><a href="/map/?pref={slug}&amp;city={esc(city)}" rel="nofollow">{esc(city)}の目撃を地図で確認</a> ・ <a href="/live/{slug}/">{esc(pname)}の目撃情報</a> ・ <a href="/{slug}/">{esc(pname)}の出没件数・人身被害(環境省)</a></p>
{('<h2>' + esc(pname) + 'のほかの市町村</h2>' + other_html) if other_html else ''}
{source_notes(infos, keys)}"""
    return page(path=city_url(slug, city), title=f"{city}の熊(クマ)出没・目撃情報【最新{md(last['at'][:10])}】{pname}・{fy_label(cur)}・{n(len(rows))}件",
                description=f"{pname}{city}の熊(クマ)の目撃情報を新しい順に一覧にしています。最新は{md(last['at'][:10])}。{fy_label(cur)}は{n(len(rows))}件(直近30日は{n(recent)}件)です。",
                body=body, alternates=(("最新の目撃", "/live/feed.xml"),))


# ---------------------------------------------------------------- feed and map

def feed_xml(lv: dict, cfg: dict, slug: str | None = None) -> str:
    """The newest records as an Atom feed: every prefecture (slug=None) or one prefecture."""
    recs = [r for r in lv["records"] if slug is None or r["slug"] == slug][:FEED_ROWS]
    base = cfg["site_url"].rstrip("/")
    path = "/live/feed.xml" if slug is None else f"/live/{slug}/feed.xml"
    what = "最新の目撃情報(自治体の公式)" if slug is None else f"{pref_name(slug)}の最新の目撃情報(自治体の公式)"
    host = urlparse(base).hostname or "localhost"
    entries = ""
    for r in recs:
        eid = hashlib.sha1(f"{r['src']}|{r['at']}|{r['city']}|{r['place']}".encode("utf-8")).hexdigest()[:12]
        link = base + (city_url(r["slug"], r["city"]) if city_has_page(lv["by_pref"][r["slug"]][r["city"]], r["slug"], r["city"]) else f"/live/{r['slug']}/")
        where = place_text(r["city"], r["place"])
        entries += (f"<entry><id>tag:{host},{r['at'][:10]}:{eid}</id><title>{esc(pf.full(r['pref']))}: {esc(where)}({esc(r['kind'])})</title>"
                    f'<link href="{esc(link)}"/><updated>{r["at"][:10]}T00:00:00+09:00</updated>'
                    f"<summary>{esc(day_text(r['at'], year=True))}、{esc(pf.full(r['pref']))}{esc(where)}で、{esc(r['kind'])}の記録が公表されています。</summary></entry>\n")
    updated = recs[0]["at"][:10] if recs else "2026-01-01"
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="ja">\n'
            f"<id>tag:{host},2026:live{'' if slug is None else ':' + slug}</id><title>{esc(cfg['site_name'])} {esc(what)}</title>"
            f'<link href="{esc(base + path)}" rel="self"/><link href="{esc(base)}/live/{"" if slug is None else slug + "/"}"/>'
            f"<updated>{updated}T00:00:00+09:00</updated>\n{entries}</feed>\n")


def points_json(lv: dict) -> str:
    """[lat, lon, 'YYYY-MM-DD', kind, pref slug, city, place]: the last MAP_DAYS days that have coordinates, newest first."""
    lo = (lv["today"] - timedelta(days=MAP_DAYS)).isoformat()
    pts = [[r["lat"], r["lon"], r["at"][:10], r["kind"], r["slug"], r["city"], r["place"]]
           for r in lv["records"] if r["lat"] is not None and r["at"][:10] >= lo]
    prefs = {slug: pref_name(slug) for slug in sorted({p[4] for p in pts})}
    return json.dumps({"today": lv["today"].isoformat(), "days": MAP_DAYS, "prefs": prefs, "points": pts}, ensure_ascii=False, separators=(",", ":"))


def map_page(page, d: dict, lv: dict) -> str:
    infos = lv["infos"]
    pts = json.loads(points_json(lv))["points"]
    have = sorted({infos[k]["name"] for k in infos if any(r["lat"] is not None and r["src"] == k for r in lv["records"])})
    body = f"""{crumbs([("全国", "/"), ("最新の目撃情報", "/live/"), ("地図", None)])}
<h1>クマの目撃マップ(自治体の公式・直近{MAP_DAYS}日)</h1>
<p class="lead">自治体が公表している目撃の位置を、地図に載せています。いまは、{esc('・'.join(have))}の{n(len(pts))}か所です。位置を公表していない自治体の記録は、地図に出ません。</p>
<div class="map-tools">
<button class="btn" type="button" id="near-btn" hidden>現在地の近くを探す</button>
<label>道府県 <select id="map-pref"><option value="">すべて</option></select></label>
<span id="near-msg" class="muted" role="status"></span>
</div>
<div id="kuma-map" class="map-box" role="region" aria-label="クマの目撃マップ"><p class="map-fallback">地図には JavaScript が必要です。下の一覧と、<a href="/live/">最新の目撃情報</a>をご覧ください。</p></div>
<div class="map-legend"><span><i class="m7"></i>7日以内</span><span><i class="m30"></i>8〜30日前</span><span><i class="m90"></i>31日より前</span></div>
<div id="near-list" hidden><h2>現在地の近くの記録</h2><div class="near-slot"></div><p class="notice">現在地は、この端末の中だけで使います。サイトのサーバーには届きません。直線距離です。</p></div>
<p class="notice credit">地図の背景は、国土地理院の地理院タイルです。位置は、自治体が公表した座標(小数点以下4桁に丸めたもの)で、実際の場所と、数十メートルほど違うことがあります。{CAUTION}</p>
{source_notes(infos, [k for k in infos if any(r["lat"] is not None and r["src"] == k for r in lv["records"])])}
<script src="/assets/leaflet.js"></script>
<script src="/assets/map.js" defer></script>"""
    return page(path="/map/", title=f"クマの目撃マップ(自治体の公式・直近{MAP_DAYS}日・{n(len(pts))}か所)",
                description=f"自治体が公表したクマの目撃の位置を、地図に載せています。現在地の近くの記録も探せます(位置は端末の中だけで使います)。", body=body,
                scripts=True, head_extra='<link rel="stylesheet" href="/assets/leaflet.css">\n')


# ---------------------------------------------------------------- open data download

CSV_NAME = "kuma-sightings.csv"
CSV_HEAD = ["取得元", "ライセンス・利用条件", "都道府県", "市町村", "場所", "日時", "種別", "頭数", "緯度", "経度"]


def licensed_sources(lv: dict) -> list[str]:
    """Record sources whose own terms (or the publisher's written permission) allow re-use: only these go into the CSV."""
    return [k for k in lv["infos"] if LIVE_SOURCES.get(k, {}).get("license")]


def csv_text(lv: dict) -> str:
    keys = set(licensed_sources(lv))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(CSV_HEAD)
    for r in lv["records"]:
        if r["src"] not in keys:
            continue
        i = lv["infos"][r["src"]]
        w.writerow([i["name"], LIVE_SOURCES[r["src"]]["license"], pf.full(r["pref"]), r["city"], r["place"], r["at"], r["kind"],
                    "" if r["count"] is None else r["count"], "" if r["lat"] is None else r["lat"], "" if r["lon"] is None else r["lon"]])
    return "\ufeff" + buf.getvalue()


def data_page(page, d: dict, lv: dict, base: str) -> str:
    cur = d["cur"]
    keys = licensed_sources(lv)
    rows_by = Counter(r["src"] for r in lv["records"])
    src_rows = [[esc(lv["infos"][k]["name"]), esc(LIVE_SOURCES[k]["license"]), n(rows_by[k]), esc(lv["infos"][k]["credit"])] for k in keys]
    skipped = [lv["infos"][k]["name"] for k in lv["infos"] if k not in keys]
    total = sum(rows_by[k] for k in keys)
    body = f"""{crumbs([("全国", "/"), ("最新の目撃情報", "/live/"), ("データのダウンロード", None)])}
<h1>クマの目撃情報のデータ(CSV・{fy_label(cur)})</h1>
<p class="lead">自治体が公表しているクマの目撃情報のうち、<strong>再利用の条件が明示されている{len(keys)}か所</strong>の{fy_label(cur)}の記録{n(total)}件を、1つのCSVにまとめました。取得元・ライセンス・市町村名を、そろえています。</p>
<p><a class="btn" href="/data/{CSV_NAME}" download>CSVをダウンロード({n(total)}件)</a></p>
<h2>収録している取得元</h2>
{table(["取得元", "ライセンス・利用条件", f"{fy_label(cur)}の記録", "出典の表記"], src_rows)}
{('<p class="notice">次の取得元は、再利用の条件を確認できていないため、収録していません: ' + esc("・".join(skipped)) + '。</p>') if skipped else ''}
<h2>列の意味</h2>
<ul>
<li><strong>取得元・ライセンス</strong>: 各行の出どころと、その取得元が示している利用条件です。再利用するときは、その条件(多くは出典の表示)に従ってください。</li>
<li><strong>市町村</strong>: 郡の名前を除いて、そろえています(「阿武郡阿武町」は「阿武町」)。<strong>種別</strong>: 目撃・痕跡など、取得元の区分のままです。</li>
<li><strong>日時</strong>: 取得元が公表している日付(と、あれば時刻)です。<strong>緯度・経度</strong>: 取得元が公表している場合だけです(小数点以下4桁に丸めています)。</li>
</ul>
<p class="notice">{CAUTION}このCSVは、このサイトが各自治体の公開データを加工して作成したもので、各自治体が作成したものではありません。引用するときは、「出典:各自治体の公開データを加工して作成(クマ出没速報)」のように、元の取得元と、加工したことを書いてください。ファイルは、データが更新されるたびに作り直しています(取得日: {jp_date(lv['today'].isoformat())})。</p>"""
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": f"クマの目撃情報(自治体の公式・{fy_label(cur)})",
          "description": (f"自治体が公表しているクマの目撃情報のうち、再利用の条件が明示されている{len(keys)}か所の{fy_label(cur)}の記録{total}件を、"
                          "取得元・ライセンス・市町村名・日時をそろえて1つのCSVにまとめたものです。ライセンスは行ごとに、取得元が示している条件を記載しています。"),
          "inLanguage": "ja", "keywords": ["クマ", "出没", "目撃情報", "オープンデータ"],
          "creator": {"@type": "Organization", "name": "クマ出没速報"}, "dateModified": lv["today"].isoformat(),
          "url": base + "/data/", "isAccessibleForFree": True,
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": base + "/data/" + CSV_NAME}]}
    head = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<" + chr(92) + "/") + "</script>" + chr(10)
    return page(path="/data/", head_extra=head, title=f"クマの目撃情報のデータ(CSV・{fy_label(cur)}・{len(keys)}か所・{n(total)}件)",
                description=f"自治体が公表しているクマの目撃情報(再利用の条件が明示されている{len(keys)}か所・{n(total)}件)を、取得元とライセンスつきのCSVにまとめています。", body=body)


# ---------------------------------------------------------------- sources without an explicit licence: counts and latest date only

CONFIRMED_NOTE = ("このサイトでは、件数と最新の日付を載せ、場所は、複数の公開情報で一致を確認できた目撃だけを載せています。それ以外の目撃の場所は、公式のページでご確認ください。"
                  "掲載しているのは、公開されている情報から、このサイトが項目を抽出し、集計・照合したもので、{name}が作成・保証したものではありません。"
                  "日付や市町村が読めない行の割合の検査など、検算は、このサイトで行っています。掲載の中止をご希望の場合は、<a href=\"/contact/\">お問い合わせ</a>からご連絡ください。")
# a city whose own data carries a licence that asks for a credit keeps it (owner, 2026-10-13: credits required by a licence stay)
CITY_CREDITS = {"平川市": "平川市の記録は、平川市のデータ(公共データ利用規約・第1.0版)を、当サイトが加工して作成しました。"}
COUNTS_NOTE = ("このサイトでは、件数と最新の日付だけを載せています。場所などの詳しい記録は、公式のページでご確認ください。"
               "掲載しているのは、公開されている情報から、このサイトが項目を抽出し、市町村別・月別に集計したもので、{name}が作成・保証したものではありません。"
               "日付や市町村が読めない行の割合の検査など、集計の検算は、このサイトで行っています。掲載の中止をご希望の場合は、<a href=\"/contact/\">お問い合わせ</a>からご連絡ください。")


def prepare_counts(prefs: dict | None) -> list[dict]:
    """The stored counts-only sources (mode 'counts') that are listed in LIVE_SOURCES and not stopped, newest data first."""
    from sokuhou.sources import kumalib
    out = []
    for key, meta in LIVE_SOURCES.items():
        raw = (prefs or {}).get(key)
        if not raw or raw.get("mode") != "counts" or kumalib.is_stopped(key):
            continue
        fy = raw["fy_current"]
        munis = [(city, sum(m["monthly"].get(fy, {}).values()), m["latest"]) for city, m in raw["municipalities"].items()
                 if m["monthly"].get(fy)]
        munis.sort(key=lambda x: (-x[1], x[0]))
        out.append({"key": key, "pref": meta["pref"], "slug": pf.SLUG[meta["pref"]], "name": meta["name"], "label": meta["label"], "fy": fy,
                    "total": raw["total_fy"], "monthly": raw["monthly"].get(fy, {}), "munis": munis, "as_of": raw["as_of"],
                    "credit": raw["credit"], "page": raw["source_page"], "note": raw["update_note"], "fetched": raw["fetched_at"][:10],
                    "latest": max((m[2] for m in munis), default=raw["as_of"]),
                    # sightings that more than one publication agrees on (no source is named for them): newest first, this fiscal year only
                    "records": sorted((x for x in raw.get("corroborated", []) if x["observed_at"] <= raw["as_of"]),
                                      key=lambda x: (x["observed_at"], x["place"]), reverse=True)})
    out.sort(key=lambda c: c["as_of"], reverse=True)
    return out


def confirmed_page(page, d: dict, c: dict, today: date, links: dict) -> str:
    """A prefecture with no figure of its own (Fukushima: the prefecture did not allow its data): only the sightings that two other publications agree on,
    with their place, and the counts of those.  No source or link is named for them (owner, 2026-10-13); the prefecture's refusal is stated."""
    cur, slug, pname = c["fy"], c["slug"], pref_name(c["slug"])
    mc = {m: c["monthly"][str(m)] for m in FY_MONTHS if c["monthly"].get(str(m))}
    chart = charts.bars([f"{m}月" for m in mc], list(mc.values()), title=f"{pname}の月別の件数", desc=f"{pname}で、複数の公開情報で一致を確認できた{fy_label(cur)}の目撃の月別の件数",
                        uid="cc") if len(mc) >= 2 else ""
    rows = [[esc(city), n(k), md(latest)] for city, k, latest in c["munis"]]
    short = next(k for k, v in pf.SLUG.items() if v == slug)
    official = links.get(short) or []
    off_html = ""      # the prefecture's own pages are not linked (owner 2026-11-15)
    recs = c["records"]
    shown = [{"at": x["observed_at"], "city": x["city"], "place": x["place"], "kind": x["kind"]} for x in recs[:RECENT_ROWS]]
    held = WITHHELD[short]["note"]
    body = f"""{crumbs([("全国", "/"), ("最新の目撃情報", "/live/"), (pname, None)])}
<h1>{esc(pname)}のクマの目撃情報({fy_label(cur)}・複数の公開情報で一致を確認できた分)</h1>
<p class="lead">{esc(held)}{fy_label(cur)}に一致を確認できた目撃は、{n(c['total'])}件です。最新は{md(c['latest'])}({ago_text(c['latest'], today)})の分です。</p>
<div class="stats">{stat(f"{fy_label(cur)}の件数", f"{n(c['total'])}件", "一致を確認できた目撃だけ", True)}{stat("最新の日付", md(c['latest']), ago_text(c['latest'], today))}</div>
<h2>市町村別の件数({fy_label(cur)})</h2>
{table(["市町村", "件数", "最新の日付"], rows)}
<h2>月別の件数</h2>
{chart}{table(["月", "件数"], [[f"{m}月", n(v)] for m, v in mc.items()])}
<h2>場所まで確認できた最新の目撃({fy_label(cur)})</h2>
<p>複数の公開情報で一致を確認できた目撃だけを、新しい順に載せています({n(len(recs))}件)。確認できなかった目撃は、ここに載せていません。福島県内の目撃の全体の件数ではありません。</p>
{record_rows(shown)}
<h2>福島県の目撃情報は、公式のページで</h2>
<p>福島県内の目撃の全体は、福島県の公式ページでご確認ください。</p>
{off_html}<p class="notice">{NO_SOURCE_NOTE}取得日: {jp_date(c['fetched'])}。{esc(c['note'])}。{CAUTION}</p>
<p><a href="/{slug}/">{esc(pname)}の出没件数・人身被害(環境省)</a></p>"""
    return page(path=f"/live/{slug}/", title=f"{pname}のクマの目撃情報({fy_label(cur)}・一致を確認できた{n(c['total'])}件・市町村別)",
                description=f"{pname}で、複数の公開情報で一致を確認できた{fy_label(cur)}のクマの目撃({n(c['total'])}件)を、市町村別・月別・場所つきで整理しています。最新は{md(c['latest'])}の分です。", body=body)


def single_city(c: dict) -> str | None:
    """The municipality's name when a counts source covers that one municipality only (scope 「〇〇市のみ」), else None."""
    scope = LIVE_SOURCES.get(c["key"], {}).get("scope") or ""
    if len(c["munis"]) == 1 and scope == f"{c['munis'][0][0]}のみ":
        return c["munis"][0][0]
    return None


def counts_headings(c: dict, pname: str, today: date) -> dict[str, str]:
    """h1, lead, title and description of a counts page.  A one-municipality page is named after the municipality (searched as
    「長野市 熊 情報 最新」, Search Console 2026-11) and says that its count is not the whole prefecture's."""
    cur, total, latest, recs = c["fy"], n(c["total"]), md(c["latest"]), c.get("records") or []
    places = "。場所は、確認できた目撃だけ載せています" if recs else ""
    city = single_city(c)
    if city:
        return {"h1": f"{city}の熊(クマ)出没・目撃情報({pname}・{fy_label(cur)})",
                "lead": f"{city}の{fy_label(cur)}の記録は{total}件で、最新は{latest}({ago_text(c['latest'], today)})の分です。{pname}全体ではなく、{city}だけの件数です。月別の件数を載せています{places}。",
                "title": f"{city}の熊(クマ)出没・目撃情報【最新{latest}】{pname}・{fy_label(cur)}・{total}件",
                "description": f"{city}の{fy_label(cur)}のクマの目撃・出没の記録は{total}件で、最新は{latest}の分です。月別の件数{'と、場所を確認できた目撃' if recs else ''}を載せています。"}
    return {"h1": f"{pname}のクマの目撃・出没の件数({fy_label(cur)}・{c['name']})",
            # the publisher is not the subject of the sentence (owner, 2026-11-17); the credits and disclaimers further down stay
            "lead": f"{pname}の{fy_label(cur)}の記録は{total}件で、最新は{latest}({ago_text(c['latest'], today)})の分です。市町村別・月別の件数を載せています{places}。",
            "title": f"{pname}のクマの目撃・出没の件数({fy_label(cur)}・{total}件・市町村別)",
            "description": f"{pname}の{fy_label(cur)}のクマの目撃・出没の件数({total}件)を、市町村別・月別に整理しています。最新は{latest}の分です。"}


def counts_page(page, d: dict, c: dict, today: date, links: dict) -> str:
    if LIVE_SOURCES.get(c["key"], {}).get("confirmed_only"):
        return confirmed_page(page, d, c, today, links)
    cur, slug, pname = c["fy"], c["slug"], pref_name(c["slug"])
    head_text = counts_headings(c, pname, today)
    mc = {m: c["monthly"][str(m)] for m in FY_MONTHS if c["monthly"].get(str(m))}
    chart = charts.bars([f"{m}月" for m in mc], list(mc.values()), title=f"{c['name']}の月別の件数", desc=f"{c['name']}が公表した{fy_label(cur)}の件数の月別",
                        uid="cc") if len(mc) >= 2 else ""
    rows = [[esc(city), n(k), md(latest)] for city, k, latest in c["munis"]]
    short = next(k for k, v in pf.SLUG.items() if v == slug)
    official = links.get(short) or []
    off_html = ""      # the prefecture's own pages are not linked (owner 2026-11-15)
    recs = c.get("records") or []
    confirmed = ""
    if recs:
        cities = "・".join(dict.fromkeys(x["city"] for x in recs))
        shown = [{"at": x["observed_at"], "city": x["city"], "place": x["place"], "kind": x["kind"]} for x in recs[:RECENT_ROWS]]
        all_covered = {x[0] for x in c["munis"]} <= {x["city"] for x in recs}
        place_scope = ("上の市町村別の件数に出ているすべての市町村の分です。" if all_covered else
                       f"場所まで載せているのは、{esc(cities)}の分だけで、ほかの市町村の目撃は、上の件数にだけ含まれます。")
        confirmed = f"""<h2>場所まで確認できた最新の目撃({fy_label(cur)})</h2>
<p>複数の公開情報で一致を確認できた目撃だけを、新しい順に載せています({n(len(recs))}件)。{place_scope}</p>
{record_rows(shown)}
<p class="notice">直近{n(len(shown))}件です。確認できなかった目撃は、ここに載せていません(件数には含まれます)。</p>
"""
    where_html = (f"<p>ここに載せていない目撃の、いつ・どこで出たかの記録は、{esc(c['name'])}が公表しています。</p>" if recs else
                  f"<p>いつ・どこで出たかの記録は、{esc(c['name'])}が公表しています。</p>")
    note_text = (CONFIRMED_NOTE if recs else COUNTS_NOTE).format(name=esc(c['name']))
    credit_text = "".join(v for k, v in CITY_CREDITS.items() if any(x["city"] == k for x in recs))
    body = f"""{crumbs([("全国", "/"), ("最新の目撃情報", "/live/"), (pname, None)])}
<h1>{esc(head_text['h1'])}</h1>
<p class="lead">{esc(head_text['lead'])}</p>
<div class="stats">{stat(f"{fy_label(cur)}の件数", f"{n(c['total'])}件", "公表された、すべての記録", True)}{stat("最新の日付", md(c['latest']), ago_text(c['latest'], today))}</div>
<h2>市町村別の件数({fy_label(cur)})</h2>
{table(["市町村", "件数", "最新の日付"], rows)}
<h2>月別の件数</h2>
{chart}{table(["月", "件数"], [[f"{m}月", n(v)] for m, v in mc.items()])}
{confirmed}<h2>くわしい記録について</h2>
{where_html}
{off_html}{f'<p class="notice credit">{credit_text}</p>' if credit_text else ''}<p class="notice">{note_text}取得日: {jp_date(c['fetched'])}。{esc(c['note'])}。{CAUTION}</p>
<p><a href="/{slug}/">{esc(pname)}の出没件数・人身被害(環境省)</a></p>"""
    return page(path=f"/live/{slug}/", title=head_text["title"], description=head_text["description"], body=body)
