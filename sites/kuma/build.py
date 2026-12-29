"""クマ出没速報 (kuma-sokuho.com): a static site built from data/env_kuma.json (Ministry of the Environment).

    python sites/kuma/build.py [--release] [--out DIR]

Every number and every sentence about numbers is generated from the data, so a page cannot disagree with the table
it comes from.  The ministry's own cautions (provisional values; each prefecture counts sightings differently; which
months are in) are printed on every page that shows a comparison.
"""
from __future__ import annotations

import argparse
from urllib.parse import quote
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from sites.kuma import charts, content, digest  # noqa: E402
from sites.kuma import about as about_mod  # noqa: E402
from sites.kuma import captures as captures_mod  # noqa: E402
from sites.kuma import cite as cite_mod  # noqa: E402
from sites.kuma import finder as finder_mod  # noqa: E402
from sites.kuma import indexing as indexing_mod  # noqa: E402
from sites.kuma import lastmod as lastmod_mod  # noqa: E402
from sites.kuma import notices as notices_mod  # noqa: E402
from sites.kuma import official as official_mod  # noqa: E402
from sites.kuma import preffacts as preffacts_mod  # noqa: E402
from sites.kuma import rankfacts as rankfacts_mod  # noqa: E402
from sites.kuma import originnames as originnames_mod  # noqa: E402
from sites.kuma import sourcetext as sourcetext_mod  # noqa: E402
from sites.kuma import rakuten_widget as rakuten_widget_mod  # noqa: E402
from sokuhou import rakutenlinks  # noqa: E402
from sites.kuma import research as research_mod  # noqa: E402
from sites.kuma import retired as retired_mod  # noqa: E402
from sites.kuma import season as season_mod  # noqa: E402
from sites.kuma import live as live_mod  # noqa: E402
from sites.kuma.fmt import day_text, fy_label, fy_start, jp_date, md, n, ratio_text, table  # noqa: E402
from sokuhou import prefectures as pf  # noqa: E402
from sokuhou.sitekit import BuildError, amazon_disclosure, asset_pages, crumbs, esc, layout, legal_pages, missing_config, standard_files, write_pages, drop_ads_from_noindex  # noqa: E402

JST = timezone(timedelta(hours=9))
MINISTRY_PAGE = "https://www.env.go.jp/nature/choju/effort/effort12/effort12.html"
SOURCE_HTML = ("出典: 環境省「クマに関する各種情報・取組」の公表資料(速報値)を加工して作成。環境省が作成したものではありません。"      # the processing notice the Government Standard Terms of Use ask for: kept, without a link (owner 2026-11-15)
               "公式の発表をはじめとする複数の情報をもとにしています。")
BASE_NAV = [("全国", "/", "/"), ("最新の目撃", "/live/", "/live/"), ("ランキング", "/ranking/sightings/", "/ranking/"),
            ("推移", "/trend/", "/trend/"), ("緊急銃猟", "/emergency/", "/emergency/"), ("お知らせ", "/news/", "/news/"),
            ("対処法", "/guide/", "/guide/")]
SITE = {
    "nav": BASE_NAV,
    "glyph": "&#128059;",
    "assets": HERE / "assets",
    "source_html": SOURCE_HTML,
    # forms, the search, the notification page, the 404 and lists of links have nothing of their own to read: AdSense keeps Google-served ads off "screens without publisher content"
    "no_ads_paths": frozenset({"/contact/", "/contact/thanks.html", "/404.html", "/search/", "/notify/", "/live/", "/official/", "/notices/", "/map/"}),
}
WEEKDAY_SKIP = None
CAUTION = ("環境省が都道府県から聞き取った<strong>速報値</strong>で、後から修正されることがあります。"
           "出没数は、<strong>都道府県ごとに異なる方法</strong>で取りまとめられているため、都道府県どうしの数の大小は、そのまま比べられません。")


# Prefectures whose row in the ministry's table is "-": why (checked against the sources named in the text, 2026-10-13)
NO_COUNT_WHY = {
    "千葉": '<p>千葉県には、野生のツキノワグマが生息していないとされています。環境省の資料は、ツキノワグマの生息地を「千葉県を除く本州と四国の一部地域」と書いています'
          '(環境省「クマ類の生態と現状」)。'
          'そのため、出没件数の表に数値がありません。</p>',
    "北海道": '<p>北海道は、道全体の出没件数をまとめた表を、道のサイトに載せていません。道のサイトには、市町村ごとの出没情報のリンク集を公開しています'
            '(北海道「市町村ヒグマ関連情報リンク集」)。'
            '注意書きは「市町村で提供しているヒグマの出没に関する情報は、すべての出没を網羅するものではありません」です。'
            'そのため、環境省の表でも「-」になっています。このサイトでは、市町村が公開している情報が読めた分だけを、下に載せています。</p>',
}

def rank_of(values: dict) -> dict:
    """1 = largest; ties share a rank; None is left out."""
    have = {k: v for k, v in values.items() if v is not None}
    return {k: 1 + sum(1 for x in have.values() if x > v) for k, v in have.items()}


# ---------------------------------------------------------------- data

def prepare(raw: dict) -> dict:
    s, inj = raw["sightings"], raw["injuries"]
    years = s["years"]
    cur, done = years[-1], years[-2]
    li = s["months"].index(s["latest_month"])
    months = s["months"]
    rows = []
    for p in s["prefectures"]:
        name = p["name"]
        has = any(v is not None for v in p["total"].values())
        i_by = next(x for x in inj["prefectures"] if x["name"] == name)["by_year"]
        row = {
            "short": name, "name": pf.full(name), "slug": pf.SLUG[name], "region": pf.region_of(name)[1],
            "region_slug": pf.region_of(name)[0], "has": has, "monthly": p["monthly"], "total": p["total"],
            "inj": i_by,
            "ytd": {y: (sum(v or 0 for v in p["monthly"][y][: li + 1]) if has else None) for y in years},
        }
        rows.append(row)
    ranks = {
        "done": rank_of({r["short"]: r["total"][done] for r in rows if r["has"]}),
        "ytd": rank_of({r["short"]: r["ytd"][cur] for r in rows if r["has"]}),
        "injured": rank_of({r["short"]: r["inj"][done][1] for r in rows}),
        "injured7": rank_of({r["short"]: sum(r["inj"][y][1] for y in inj["years"] if y.startswith("R0") and y != cur and int(y[1:]) >= 1) for r in rows}),
    }
    base_floor = 30
    ranks["change"] = rank_of({r["short"]: round(r["ytd"][cur] / r["ytd"][done] * 100, 1)
                               for r in rows if r["has"] and r["ytd"][done] >= base_floor})
    for r in rows:
        k = r["short"]
        r["rank"] = {key: ranks[key].get(k) for key in ranks}
        r["injured7"] = sum(r["inj"][y][1] for y in inj["years"] if y.startswith("R0") and y != cur)
    # The national row shows 0 for months that are not published yet; those are "no data", not zero sightings.
    nat = {**s["national"], "monthly": {y: [None if (y == cur and i > li) else v for i, v in enumerate(vals)]
                                        for y, vals in s["national"]["monthly"].items()}}
    nat_ytd = {y: sum(v or 0 for v in nat["monthly"][y][: li + 1]) for y in years}
    peak = max(range(12), key=lambda i: nat["monthly"][done][i] or 0)
    return {
        "raw": raw, "years": years, "cur": cur, "done": done, "months": months, "li": li, "latest_month": s["latest_month"],
        "rows": rows, "by_slug": {r["slug"]: r for r in rows}, "national": nat, "nat_ytd": nat_ytd,
        "peak_month": months[peak], "base_floor": base_floor,
        "inj": inj, "fatal": raw["fatal"], "emergency": raw["emergency"], "notices": raw.get("notices", []),
        "sight_updated": s["updated"], "inj_updated": inj["updated"], "inj_as_of": inj["as_of"],
        "fetched_date": raw["fetched_at"][:10], "fetched_at": raw["fetched_at"],
        "unlisted": [pf.full(x) for x in pf.SHORT[39:]],
    }


def month_range(d: dict) -> str:
    """'4月から7月'."""
    return f"{d['months'][0]}月から{d['latest_month']}月"


def freshness(d: dict) -> str:
    emg = d["emergency"][d["cur"]]
    return (f"最新の公表: 出没件数は{d['latest_month']}月分まで({jp_date(d['sight_updated'])}更新)。"
            f"人身被害は{d['inj_as_of'].replace('R08年', '令和8年')}({jp_date(d['inj_updated'])}更新)。"
            f"緊急銃猟は{md(emg['cases'][-1]['date'])}分まで({jp_date(emg['updated'])}更新)。"
            "環境省は、出没件数を翌月末ごろ、人身被害を翌月の第1週に掲載します。")


# ---------------------------------------------------------------- small html helpers

def pref_link(r: dict) -> str:
    return f'<a href="/{r["slug"]}/">{esc(r["name"])}</a>'


def caution_box() -> str:
    return f'<p class="notice">{CAUTION}</p>'


def icon(name: str) -> str:
    return f'<svg class="icon" aria-hidden="true"><use href="/assets/icons.svg#{name}"/></svg>'


GUIDE_ICONS = {"prepare": "guide", "encounter": "paw", "spray": "emergency", "home": "location", "data": "chart"}
TILE_COLORS = ("#e5ede7", "#d9f99d", "#86efac", "#22c55e", "#f97316", "#dc2626")


def guide_card(g: dict) -> str:
    return (f'<a class="guide-card" href="/guide/{g["slug"]}/"><img class="gc-img" src="/assets/img/guide-{g["slug"]}.webp" alt="" '
            f'width="800" height="450" loading="lazy"><div class="gc-body"><b>{esc(g["title"])}</b><span>{esc(g["lead"])}</span></div></a>')


def stat(label: str, big: str, sub: str, strong: bool = False, ico: str = "") -> str:
    return (f'<div class="stat{" strong" if strong else ""}">{icon(ico) if ico else ""}<span>{label}</span><b>{big}</b>'
            f'<span>{sub}</span></div>')


def tile_map(d: dict) -> str:
    """47 square tiles (a Japan tile-grid map); shade = the latest full year's sightings, in five quantile steps."""
    from sokuhou import tilegrid
    done = d["done"]
    by_short = {r["slug"]: r for r in d["rows"]}
    values = sorted(r["total"][done] for r in d["rows"] if r["has"])
    cell, pad = 46, 2
    parts = []
    for slug, col, row in tilegrid.tiles():
        short = next(k for k, v in pf.SLUG.items() if v == slug)
        x, y = pad + col * cell, pad + row * cell
        label = short[:2]
        r = by_short.get(slug)
        if r and r["has"]:
            v = r["total"][done]
            below = sum(1 for x_ in values if x_ < v)
            cls = "t0" if v == 0 else f"t{1 + min(4, int(5 * below / len(values)))}"
            line = f"{fy_label(done)}の出没 {n(v)}件(39道府県中{r['rank']['done']}位)"
            parts.append(f'<a href="/{slug}/" data-slug="{slug}" data-name="{esc(r["name"])}" data-line="{esc(line)}" '
                         f'aria-label="{esc(r["name"])} {n(v)}件"><rect class="tile {cls}" x="{x}" y="{y}" width="{cell - 4}" height="{cell - 4}" rx="7"/>'
                         f'<text x="{x + (cell - 4) / 2}" y="{y + (cell - 4) / 2}">{esc(label)}</text></a>')
        else:
            parts.append(f'<g><title>{esc(pf.full(short))}: 環境省の表に数値がありません</title><rect class="tile na" x="{x}" y="{y}" width="{cell - 4}" height="{cell - 4}" rx="7"/>'
                         f'<text x="{x + (cell - 4) / 2}" y="{y + (cell - 4) / 2}">{esc(label)}</text></g>')
    w, h = tilegrid.GRID_COLS * cell + pad * 2, tilegrid.GRID_ROWS * cell + pad * 2
    legend = "".join(f'<i style="background:{c}"></i>' for c in TILE_COLORS)
    return (f'<div class="tilemap-box"><svg class="tilemap" viewBox="0 0 {w} {h}" role="group" aria-label="都道府県別の出没件数({fy_label(done)})">'
            f'{"".join(parts)}</svg><div class="tile-legend"><b>{fy_label(done)}の出没件数</b><span class="lg">少ない {legend} 多い</span><span>(破線の枠は、環境省の表に数値がない県)</span></div></div>')


def bar_list(rows: list[tuple[str, str, int]], top: int) -> str:
    """rows: (link html, value text, value); bars are relative to the largest."""
    mx = max(v for _, _, v in rows) or 1
    return '<ol class="bar-list">' + "".join(f'<li style="--v:{round(v / mx * 100)}">{a}<b>{t}</b><i></i></li>' for a, t, v in rows[:top]) + "</ol>"


def page(cfg, preview, **kw):
    kw.setdefault("og_image", "/assets/img/og-kuma-alert.webp")
    alternates = (("更新のお知らせ", "/feed.xml"),) + tuple(kw.pop("alternates", ()))
    return layout(SITE, cfg, preview, alternates=alternates, **kw)


# ---------------------------------------------------------------- pages

def add_research_links(pages: dict, d: dict) -> None:
    """Links from the pages to the research notes of the same subject (research_links.json), and from each prefecture page to the notes that have a row for it.
    The block goes at the end of the page's main text; a note the page already links is not repeated."""
    docs = d.get("research") or []
    if not docs:
        return

    def put(rel: str, block: str) -> None:
        if block and rel in pages and "</main>" in pages[rel]:
            pages[rel] = pages[rel].replace("</main>", block + "</main>", 1)
    for path, slugs in research_mod.LINKS.items():
        rel = path.strip("/") + "/index.html"
        if rel in pages:
            put(rel, research_mod.related_html(docs, slugs, pages[rel]))
    for r in d["rows"]:
        rel = f"{r['slug']}/index.html"
        slugs = research_mod.notes_with_row(docs, {r["name"]}, research_mod.PREF_NOTES)
        if rel in pages and slugs and not build_is_short(d, r):
            put(rel, research_mod.related_html(docs, slugs, pages[rel], heading=f"{r['name']}が載っている研究ノート"))
    lv = d.get("lv")
    for slug in (lv["by_pref"] if lv else {}):
        rel = f"live/{slug}/index.html"
        name = pf.full(next(k for k, v in pf.SLUG.items() if v == slug))
        slugs = research_mod.notes_with_row(docs, {name}, research_mod.LIVE_NOTES)
        if rel in pages and slugs:
            put(rel, research_mod.related_html(docs, slugs, pages[rel], heading=f"{name}の記録を数えた研究ノート"))


def build_is_short(d: dict, r: dict) -> bool:
    return has_no_bears(d, r)


def apply_index_policy(pages: dict, thin: set[str], preview: bool) -> None:
    """What Search Console showed on 2026-10-15 (54 'alternate page' URLs were /map/?pref=...&city=..., and the 'crawled - not indexed' ones were mostly small
    municipality pages): the map's parameter URLs are kept out of crawling; municipality pages with too few records are noindex and left out of the sitemap."""
    if not preview and "robots.txt" in pages:
        pages["robots.txt"] = pages["robots.txt"].replace("Allow: /\n", "Allow: /\nDisallow: /map/?\n", 1)      # the longer rule wins for these URLs
    for rel in thin:
        if '<meta name="robots"' not in pages[rel]:
            pages[rel] = pages[rel].replace("<head>", '<head>\n<meta name="robots" content="noindex,follow">', 1)
    if thin and "sitemap.xml" in pages:
        for rel in thin:
            loc = "/" + rel[: -len("index.html")]
            pages["sitemap.xml"] = re.sub(r"<url><loc>[^<]*" + re.escape(loc) + r"</loc>[^\n]*</url>\n", "", pages["sitemap.xml"])


def hot_home(lv: dict) -> str:
    """Home page: the municipalities with the most records in the last 30 days, each linked to its own page (counted from the stored records)."""
    hot = live_mod.hot_cities(lv)
    if not hot:
        return ""
    items = "".join(f'<li><a href="{live_mod.city_url(x["slug"], x["city"])}">{esc(x["pref"])}{esc(x["city"])}</a><b>直近30日 {n(x["last30"])}件</b></li>' for x in hot)
    return (f'<h3>直近30日で記録が多い市町村</h3>\n<ul class="mini-list wide">{items}</ul>\n'
            '<p class="notice">自治体ごとに、数える対象と更新の時期が違うため、件数の大小は、そのまま比べられません。</p>\n')


def index_page(d: dict, cfg: dict, preview: bool) -> str:
    done, cur = d["done"], d["cur"]
    nat, inj = d["national"], d["inj"]["national"]
    total_done, total_prev = nat["total"][done], nat["total"][d["years"][-3]]
    i_done = inj[done]
    inj_max = max(inj, key=lambda y: inj[y][1])
    top = sorted((r for r in d["rows"] if r["has"]), key=lambda r: (-r["total"][done], r["name"]))[:5]
    emg = d["emergency"][cur]
    latest = emg["cases"][-3:][::-1]
    fatal = d["fatal"][cur]
    ytd_cur, ytd_prev = d["nat_ytd"][cur], d["nat_ytd"][done]
    top_rows = bar_list([(pref_link(r), f'{n(r["total"][done])}件', r["total"][done]) for r in top], 5)
    emg_rows = "".join(f'<li>{md(c["date"])} {esc(c["prefecture"])}{esc(c["place"])}<b>{esc(c["species"])}</b></li>' for c in latest)
    guides = "".join(guide_card(g)
                     for g in content.GUIDES)
    live_home = ""
    lv = d.get("lv")
    if lv and lv["records"]:
        sights = [x for x in lv["records"] if x["kind"].startswith("目撃")][:8] or lv["records"][:8]
        items = "".join(f'<li>{md(x["at"][:10])} {esc(pf.full(x["pref"]))}{esc(live_mod.place_text(x["city"], x["place"]))}<b>{esc(x["kind"])}</b></li>' for x in sights)
        live_home = (f'<h2>最新の目撃情報(自治体の公式)</h2>\n'
                     f'<p class="alert">{fy_label(d["cur"])}は、自治体が公表した記録が{n(len(lv["records"]))}件(直近30日は{n(live_mod.last30(lv["records"], lv["today"]))}件)。'
                     f'最新は{md(lv["records"][0]["at"][:10])}({live_mod.ago_text(lv["records"][0]["at"], lv["today"])})です。</p>\n'
                     f'<ul class="mini-list wide">{items}</ul>\n'
                     f'{hot_home(lv)}'
                     f'<p><a href="/live/">自治体の目撃情報の一覧</a> / <a href="/map/">地図を開く(現在地の近く)</a>{' / <a href="/digest/">週ごとのまとめ</a>' if d.get("has_digest") else ''}{' / <a href="/data/">データ(CSV)</a>' if live_mod.licensed_sources(lv) else ''} / <a href="/search/">市町村名から探す</a> / <a href="/official/">都道府県別の最新の情報と環境省の件数</a> / <a href="/cite/">数え方・利用条件・引用のしかた</a></p>\n')
    news_block = ""
    if d["notices"]:
        items = "".join(f'<li>{esc(x["title"])}<b>{md(x["date"])}</b></li>' for x in d["notices"][:4])
        news_block = (f'<h2>環境省の最近のお知らせ</h2>\n<ul class="link-list">{items}</ul>\n'
                      '<p><a href="/news/">お知らせの一覧</a></p>\n')
    if d.get("muni_notices"):
        mi = "".join(f'<li>{esc(x["title"])}<b>{md(x["date"])}・{esc(x["publisher"])}</b></li>' for x in d["muni_notices"][:4])
        news_block += (f'<h2>自治体の最近のクマ関連のお知らせ</h2>\n<ul class="link-list">{mi}</ul>\n'
                       '<p><a href="/notices/">自治体のお知らせの一覧</a></p>\n')
    news_block = research_mod.home_block(d.get("research") or []) + news_block
    body = f"""<section class="hero hero--kuma">
<div class="hero-copy">
<p class="eyebrow">環境省の速報値(都道府県からの聞き取り)</p>
<h1>クマ出没速報</h1>
<div class="hero-main"><div><span class="hero-sub">{fy_label(done)}の出没件数(全国)</span><b class="big">{n(total_done)}件</b></div>
<span class="hero-sub"><em>{fy_label(d['years'][-3])}({n(total_prev)}件)の{ratio_text(total_done, total_prev)}</em></span></div>
</div>
<ul class="hero-facts">
<li><span>{icon("injury")}{fy_label(done)}の人身被害</span><b>{n(i_done[0])}件・{n(i_done[1])}人(うち死亡{n(i_done[2])}人)</b></li>
<li><span>{icon("sightings")}{fy_label(cur)}の出没({month_range(d)})</span><b>{n(ytd_cur)}件(前年度の同じ期間は{n(ytd_prev)}件・{ratio_text(ytd_cur, ytd_prev)})</b></li>
<li><span>{icon("emergency")}{fy_label(cur)}の緊急銃猟</span><b>{n(len(emg['cases']))}件({md(emg['cases'][-1]['date'])}分まで)</b></li>
<li><span>{icon("injury")}{fy_label(cur)}の死亡事故</span><b>{n(fatal['deaths'])}人({jp_date(fatal['as_of'])}現在)</b></li>
</ul>
<a class="btn" href="/ranking/sightings/">都道府県別のランキングを見る</a>
</section>
<p class="notice" style="margin-top:12px">{freshness(d)}</p>
{live_home}<h2>お住まいの地域の、最新の出没情報は</h2>
<p>環境省の数字は、公表までに時間がかかります。<strong>いま近くで出ているかどうかは、お住まいの都道府県・市町村の公式ページで確認してください。</strong>このサイトの<a href="/ranking/sightings/">各道府県のページ</a>では、公表された件数を見られます。</p>
<section id="mypref" class="mypref" hidden><h3>{icon("location")}マイ都道府県</h3><div class="mp-body"></div><label>都道府県を選ぶ <select><option value="">選んでください</option></select></label></section>
{tile_map(d)}
<h2>{fy_label(done)}に出没が多かった道府県</h2>
{top_rows}
<p><a href="/ranking/sightings/">全国のランキング</a> / <a href="/ranking/change/">前年度の同じ期間との比較</a> / <a href="/ranking/injuries/">人身被害のランキング</a> / <a href="/ranking/deaths/">死亡者数のランキング</a> / <a href="/deaths/">死亡事故の一覧(日付と場所)</a> / <a href="/season/">何月に多いか(都道府県別)</a>{' / <a href="/ranking/captures/">許可捕獲数のランキング</a>' if d.get('captures') else ''}</p>
<h2>{fy_label(done)}は、出没が秋に集中しました</h2>
<p>全国の月別では、{d['peak_month']}月が最も多く({n(nat['monthly'][done][d['months'].index(d['peak_month'])])}件)でした。{fy_label(cur)}の月別も、公表が進み次第、追加します。</p>
{charts.lines([{"label": fy_label(y), "values": nat["monthly"][y], "cls": c, "strong": y == cur} for y, c in zip(d["years"], ("c0", "c1", "c2", "c3", "c4"))], [f"{m}月" for m in d["months"]], title="全国の月別の出没件数", desc="令和4年度から令和8年度までの、全国の月別の出没件数(件)", uid="home")}
<h2>最近の緊急銃猟({fy_label(cur)})</h2>
<ul class="mini-list">{emg_rows}</ul>
<p><a href="/emergency/">緊急銃猟と死亡事故の一覧</a></p>
{news_block}<h2>クマに出会わないために</h2>
<div class="card-grid" style="grid-template-columns:repeat(auto-fill,minmax(240px,1fr))">{guides}</div>
<div class="pictos"><figure><a href="/guide/prepare/"><img src="/assets/img/pictogram-bell-radio-spray.webp" alt="音の出るもの、ラジオ、クマ撃退スプレーを携帯する、という対策のイラスト" width="800" height="450" loading="lazy"></a><figcaption><strong>出会わないための備え</strong>: 音の出るもの(鈴など)とラジオで、人の存在を知らせ、クマ撃退スプレーを持つ。<a href="/guide/prepare/">備えのガイド</a></figcaption></figure><figure><a href="/guide/encounter/"><img src="/assets/img/pictogram-slow-retreat.webp" alt="クマに出会ったときは、慌てず、ゆっくり後退する、というイラスト" width="800" height="450" loading="lazy"></a><figcaption><strong>出会ってしまったら</strong>: 背を向けず、あわてず、クマから目を離さずに、ゆっくり後退する。走って逃げない。<a href="/guide/encounter/">出会ったときの行動</a></figcaption></figure></div>
<p><a href="/notify/">更新を通知で受け取る方法</a></p>
<p class="notice">人身被害は、{fy_label(inj_max)}が、{n(inj[inj_max][1])}人で、表にある平成20年度以降で最も多くなっています。{CAUTION}</p>"""
    return page(cfg, preview, scripts=True, path="/", title=f"クマ出没速報 | 都道府県別の出没件数・人身被害・緊急銃猟(環境省の速報値)",
                description=f"{fy_label(done)}の全国のクマ出没は{n(total_done)}件。都道府県別のランキング、月別の推移、人身被害、緊急銃猟の一覧を、環境省の速報値からまとめています。",
                body=body)


def ranking_tabs(kind: str, captures: bool = False) -> str:
    tabs = [("sightings", "出没件数"), ("change", "前年度との比較"), ("injuries", "人身被害"), ("deaths", "死亡者数")] + ([("captures", "許可捕獲数")] if captures else [])
    return '<div class="tabs" role="tablist">' + "".join(
        f'<a href="/ranking/{k}/"{" class=\"on\"" if k == kind else ""}>{label}</a>' for k, label in tabs) + "</div>"


def ranking_page(d: dict, kind: str, cfg: dict, preview: bool) -> str:
    done, cur, prev = d["done"], d["cur"], d["years"][-3]
    note = f'<p class="notice">環境省の表には、北海道から高知県までの39道府県が載っています({"・".join(d["unlisted"][:3])}など、福岡県から沖縄県までは載っていません)。{CAUTION}</p>'
    if kind == "sightings":
        rows = sorted((r for r in d["rows"] if r["has"]), key=lambda r: (-r["total"][done], r["name"]))
        lines = [[str(r["rank"]["done"]), pref_link(r), n(r["total"][done]), n(r["total"][prev]), ratio_text(r["total"][done], r["total"][prev]),
                  f'{n(r["ytd"][cur])}', " / ".join(rankfacts_mod.directions(d, r))] for r in rows]
        head = ["順位", "道府県", f"{fy_label(done)}", f"{fy_label(prev)}", "前年度との比", f"{fy_label(cur)}({month_range(d)})", rankfacts_mod.sightings_head(d)]
        after = rankfacts_mod.sightings_after(d, rows) + rankfacts_mod.sightings_now(d)
        extra = bar_list([(pref_link(r), f'{n(r["total"][done])}件', r["total"][done]) for r in rows], 10)
        top3 = "、".join(f"{r['name']}({n(r['total'][done])}件)" for r in rows[:3])
        h1 = "熊(クマ)が多い県のランキング 出没件数の多い順"        # the searched words are 「熊が多い県 ランキング」 (Search Console, 2026-10)
        first = f"{fy_label(done)}に熊(クマ)の出没が最も多かったのは、{top3}の順です。"
        lead = (f"{first}{rankfacts_mod.sightings_now_lead(d)}下の大きな表は、{fy_label(done)}の出没件数が多い順です。"
                f"{'と'.join(r['name'] for r in d['rows'] if not r['has'])}は、環境省の表に数値がありません(「-」)ので、載せていません。")
    elif kind == "change":
        extra = ""
        after = ""
        rows = sorted((r for r in d["rows"] if r["rank"]["change"]), key=lambda r: (r["rank"]["change"], r["name"]))
        lines = [[str(r["rank"]["change"]), pref_link(r), n(r["ytd"][cur]), n(r["ytd"][done]),
                  f'{r["ytd"][cur] / r["ytd"][done] * 100:.0f}%'] for r in rows]
        lines = [[str(i + 1)] + ln[1:] for i, ln in enumerate(lines)]
        head = ["順位", "道府県", f"{fy_label(cur)}({month_range(d)})", f"{fy_label(done)}の同じ期間", "前年度の同じ期間に対する割合"]
        h1 = "熊(クマ)の出没件数 前年度の同じ期間との比較"
        lead = (f"{fy_label(cur)}の{month_range(d)}の出没件数が、{fy_label(done)}の同じ期間の何%にあたるかを、高い順に並べています。"
                f"{fy_label(done)}の同じ期間が{d['base_floor']}件未満の道府県は、割合が不安定になるため、載せていません。")
        extra = ""
    elif kind == "deaths":
        years = [y for y in d["inj"]["years"] if y != cur]          # the year in progress is shown on its own: its count will still change
        tot = {r["short"]: sum(r["inj"][y][2] for y in years) for r in d["rows"]}
        last5 = {r["short"]: sum(r["inj"][y][2] for y in years[-5:]) for r in d["rows"]}
        rows = sorted((r for r in d["rows"] if tot[r["short"]] > 0), key=lambda r: (-tot[r["short"]], -r["inj"][done][2], r["name"]))
        rk = rank_of({r["short"]: tot[r["short"]] for r in rows})
        lines = [[str(rk[r["short"]]), pref_link(r), n(r["inj"][done][2]), n(last5[r["short"]]), rankfacts_mod.deaths_trend(d, r), n(tot[r["short"]]), n(r["inj"][cur][2])] for r in rows]
        head = ["順位", "道府県", f"{fy_label(done)}", f"直近5年度({fy_or_h(years[-5])}〜{fy_label(done)})の合計", rankfacts_mod.deaths_head(d), f"{fy_or_h(years[0])}〜{fy_label(done)}の合計", f"{fy_label(cur)}(途中)"]
        after = rankfacts_mod.deaths_after(d, d["rows"])
        zero = [r["name"] for r in d["rows"] if tot[r["short"]] == 0]
        nat = d["inj"]["national"]
        nat_tot = sum(nat[y][2] for y in years)
        top = "、".join(f"{r['name']}({n(tot[r['short']])}人)" for r in rows[:3])
        h1 = "熊(クマ)による死亡者数 都道府県別ランキング"
        lead = (f"{fy_label(done)}に熊(クマ)に襲われて亡くなった人は、全国で{n(nat[done][2])}人でした。{fy_or_h(years[0])}から{fy_label(done)}までの{len(years)}年度の合計は{n(nat_tot)}人で、"
                f"道府県別では{top}の順に多くなっています。")
        yr = table(["年度", "全国の死亡者数(人)"], [[fy_or_h(y) + ("(途中)" if y == cur else ""), n(nat[y][2])] for y in reversed([*years, cur])])
        extra = (f'<h2>全国の死亡者数の年度別の推移</h2>{yr}'
                 f'<p>死亡者数は、環境省の人身被害の統計(死亡者数の欄)の数字です。{len(zero)}道府県({"・".join(zero)})は、この{len(years)}年度に死亡者の記録がないため、表に載せていません。{rankfacts_mod.only_this_year(d, zero)}'
                 f'事故の日付と場所は、各道府県のページの「熊(クマ)による死亡事故はあったか」で、環境省の一覧にある分を確認できます。全国の一覧と、月別・道府県別の集計は、<a href="/deaths/">熊(クマ)による死亡事故の一覧</a>で確認できます。</p>'
                 f'<p>人数の多い少ないは、山に入る人の数や、クマの生息する範囲にも左右されます。件数・人数の全体は<a href="/ranking/injuries/">人身被害ランキング</a>で確認できます。</p>'
                 + ('<p>時期ごとの違いは<a href="/research/">研究ノート</a>で読めます。</p>' if d.get("research") else ""))
    else:
        rows = sorted(d["rows"], key=lambda r: (-r["inj"][done][1], r["name"]))
        lines = [[str(r["rank"]["injured"]), pref_link(r), f'{n(r["inj"][done][0])}', f'{n(r["inj"][done][1])}', f'{n(r["inj"][done][2])}',
                  f'{n(r["injured7"])}', *rankfacts_mod.injuries_cols(d, r)] for r in rows]
        head = ["順位", "道府県", f"{fy_label(done)} 件数", "人数", "死亡", f"令和元年度〜{fy_label(done)}の人数の合計", f"人口100万人あたり({fy_label(done)})", "人口100万人あたり(7年間の合計)"]
        after = rankfacts_mod.injuries_after(d, rows)
        h1 = "熊(クマ)による人身被害ランキング"
        lead = f"{fy_label(done)}の人身被害(人数)が多い順に、39道府県を並べています。人身被害は、出没件数と違って、全国で同じ基準(件数・人数・死亡者数)で数えられています。人口100万人あたりの被害者数も載せています。"
        extra = f'<p class="notice">人身被害の{fy_label(cur)}は、{d["inj_as_of"].replace("R08年", "令和8年")}の速報値で、全国で{n(d["inj"]["national"][cur][0])}件・{n(d["inj"]["national"][cur][1])}人(うち死亡{n(d["inj"]["national"][cur][2])}人)です。</p>'
    body = f"""{crumbs([("全国", "/"), ("ランキング", None)])}
<h1>{h1}</h1>
<p class="lead">{lead}</p>
{ranking_tabs(kind, bool(d.get('captures')))}
{extra if kind == "sightings" else ""}{table(head, lines)}
{after}
{extra if kind in ("injuries", "deaths") else ""}{note}
<p class="notice">{freshness(d)}</p>"""
    if kind == "deaths":
        return page(cfg, preview, path="/ranking/deaths/", title=f"熊(クマ)による死亡者数 都道府県別ランキング({fy_or_h(years[0])}〜{fy_label(done)}の合計・環境省)",
                    description=f"熊に襲われて亡くなった人の数を、道府県別に並べた表です。{fy_label(done)}は全国で{n(nat[done][2])}人。{fy_or_h(years[0])}から{len(years)}年度の合計、直近5年度、{fy_label(cur)}の途中経過を、環境省の統計から載せています。", body=body)
    title = f"{h1}({fy_label(done)}・環境省の速報値)" if kind != "sightings" else f"熊が多い県ランキング 出没件数の都道府県別一覧({fy_label(done)}・環境省の速報値)"
    desc = lead[:110] if kind != "sightings" else f"{first}{rankfacts_mod.sightings_now_lead(d)}{len(rows)}道府県の出没件数の一覧です。"
    return page(cfg, preview, path=f"/ranking/{kind}/", title=title,
                description=desc, body=body)


def injuries_table(d: dict, r: dict | None) -> str:
    years = d["inj"]["years"]
    src = d["inj"]["national"] if r is None else r["inj"]
    return table(["年度", "件数", "人数", "死亡"], [[fy_or_h(y), n(src[y][0]), n(src[y][1]), n(src[y][2])] for y in reversed(years)])


def fy_or_h(y: str) -> str:
    return f"平成{int(y[1:])}年度" if y.startswith("H") else fy_label(y)


def trend_page(d: dict, cfg: dict, preview: bool) -> str:
    inj = d["inj"]
    years = inj["years"]
    nat = d["national"]
    monthly_rows = [[fy_label(y)] + [n(nat["monthly"][y][i]) for i in range(12)] + [n(nat["total"][y])] for y in reversed(d["years"])]
    head = ["年度"] + [f"{m}月" for m in d["months"]] + ["合計"]
    bars = charts.bars([y.replace("H", "H").replace("R0", "R") if False else y for y in years], [inj["national"][y][1] for y in years],
                       title="人身被害の人数", desc="平成20年度から令和8年度までの、全国のクマによる人身被害の人数と、うち死亡者数",
                       uid="inj", marks=[inj["national"][y][2] for y in years], marks_label="うち死亡者数")
    body = f"""{crumbs([("全国", "/"), ("全国の推移", None)])}
<h1>クマの出没・人身被害の推移(全国)</h1>
<p class="lead">全国の出没件数を月別に、人身被害を年度別に、環境省の速報値から並べています。</p>
<h2>月別の出没件数(令和4年度から)</h2>
{charts.lines([{"label": fy_label(y), "values": nat["monthly"][y], "cls": c, "strong": y == d["cur"]} for y, c in zip(d["years"], ("c0", "c1", "c2", "c3", "c4"))], [f"{m}月" for m in d["months"]], title="全国の月別の出没件数", desc="全国の月別の出没件数", uid="tr")}
{table(head, monthly_rows)}
<p class="notice">{fy_label(d['cur'])}は、{month_range(d)}までの公表です。{CAUTION}</p>
<h2>人身被害の人数(平成20年度から)</h2>
{bars}
{injuries_table(d, None)}
<p class="notice">表の「R」は令和、「H」は平成です。{fy_label(d['cur'])}は、{d['inj_as_of'].replace('R08年', '令和8年')}までの速報値です。</p>"""
    return page(cfg, preview, path="/trend/", title="クマの出没・人身被害の推移(全国・環境省の速報値)",
                description="全国のクマの出没件数(月別・令和4年度から)と人身被害(平成20年度から)の推移を、環境省の速報値からまとめています。", body=body)


def emergency_page(d: dict, cfg: dict, preview: bool) -> str:
    cur, done = d["cur"], d["done"]
    emg, prev_emg = d["emergency"][cur], d["emergency"][done]
    fatal, prev_fatal = d["fatal"][cur], d["fatal"][done]
    species = {}
    for c in emg["cases"]:
        species[c["species"]] = species.get(c["species"], 0) + 1
    by_pref = {}
    for c in emg["cases"]:
        by_pref[c["prefecture"]] = by_pref.get(c["prefecture"], 0) + 1
    pref_text = "、".join(f"{k}{v}件" for k, v in sorted(by_pref.items(), key=lambda kv: (-kv[1], kv[0]))[:6])
    sp_text = "、".join(f"{k}{v}件" for k, v in sorted(species.items(), key=lambda kv: -kv[1]))
    emg_rows = [[md(c["date"]), esc(c["prefecture"] + c["place"]), esc(c["species"])] for c in reversed(emg["cases"])]
    fatal_rows = [[md(i["date"]) + ("(被害者発見日)" if i["found_date"] else ""), esc(i["prefecture"] + i["place"]), f'{i["victims"]}人'] for i in reversed(fatal["incidents"])]
    prev_fatal_rows = [[md(i["date"]), esc(i["prefecture"] + i["place"])] for i in reversed(prev_fatal["incidents"])]
    body = f"""{crumbs([("全国", "/"), ("緊急銃猟・死亡事故", None)])}
<h1>緊急銃猟と、クマによる死亡事故({fy_label(cur)})</h1>
<p class="lead">環境省が把握している、{fy_label(cur)}の緊急銃猟の実施状況(日付・場所・対象)と、クマによる死亡事故の概要(日付・場所)です。どちらも、環境省が把握する事例に限ります。</p>
<div class="stats">{stat("緊急銃猟(実施)", f"{n(len(emg['cases']))}件", f"{jp_date(emg['updated'])}更新・{md(emg['cases'][-1]['date'])}分まで", True)}{stat("死亡事故", f"{n(fatal['deaths'])}人", f"{jp_date(fatal['as_of'])}現在")}{stat(f"{fy_label(done)}(1年間)", f"緊急銃猟{n(len(prev_emg['cases']))}件", f"死亡事故{n(prev_fatal['deaths'])}人")}</div>
<p>{fy_label(cur)}の緊急銃猟は、対象が{sp_text}です。件数が多い道府県は、{pref_text}です。</p>
<h2>緊急銃猟の実施状況({fy_label(cur)})</h2>
{table(["日付", "場所", "対象"], emg_rows)}
<p class="notice">環境省の資料(令和8年度の緊急銃猟実施状況、{jp_date(emg['updated'])}更新)を、日付順に並べ替えたものです。</p>
<h2>クマによる死亡事故({fy_label(cur)})</h2>
{table(["日付", "場所", "人数"], fatal_rows)}
<p class="notice">環境省の資料(令和8年度のクマによる死亡事故数等、{jp_date(fatal['as_of'])}現在)です。「被害者発見日」は、事故の日ではなく、被害者が見つかった日です。この資料の更新が、人身被害の表より遅れることがあります。</p>
<h2>{fy_label(done)}の死亡事故(参考)</h2>
{table(["日付", "場所"], prev_fatal_rows)}
<p class="notice">{jp_date(prev_fatal['as_of'])}現在の環境省の資料です。</p>
<p>2年度分を合わせた一覧と、月別・道府県別の件数は<a href="/deaths/">熊による死亡事故の一覧</a>で確認できます。</p>"""
    return page(cfg, preview, path="/emergency/", title=f"クマの緊急銃猟と死亡事故の一覧({fy_label(cur)}・環境省)",
                description=f"{fy_label(cur)}のクマの緊急銃猟{n(len(emg['cases']))}件と、死亡事故の日付・場所を、環境省の資料から一覧にしています。", body=body)


def deaths_list_page(d: dict, cfg: dict, preview: bool) -> str:
    """The ministry's two death lists (this and last fiscal year) read together: one table, newest first, counted by month and by prefecture.
    Searched as 「熊 死亡事故 一覧」(Search Console, 2026-11)."""
    cur, done = d["cur"], d["done"]
    inc = [(y, i) for y in (cur, done) for i in d["fatal"][y]["incidents"]]
    inc.sort(key=lambda t: (t[1]["date"], t[1]["no"]), reverse=True)
    slug_of = {r["name"]: r["slug"] for r in d["rows"]}
    people = {y: sum(i["victims"] for i in d["fatal"][y]["incidents"]) for y in (cur, done)}
    cases = {y: len(d["fatal"][y]["incidents"]) for y in (cur, done)}
    rows = []
    for y, i in inc:
        pref = f'<a href="/{slug_of[i["prefecture"]]}/">{esc(i["prefecture"])}</a>' if i["prefecture"] in slug_of else esc(i["prefecture"])
        rows.append([jp_date(i["date"]) + ("(被害者発見日)" if i["found_date"] else ""), pref + esc(i["place"]), f'{i["victims"]}人', fy_label(y)])
    months = [m for m in FY_MONTHS]
    by_m = {y: {m: 0 for m in months} for y in (cur, done)}
    for y, i in inc:
        by_m[y][int(i["date"][5:7])] += 1
    month_rows = [[f"{m}月", n(by_m[done][m]), n(by_m[cur][m])] for m in months if by_m[done][m] or by_m[cur][m]]
    by_p: dict[str, list[int]] = {}
    for y, i in inc:
        by_p.setdefault(i["prefecture"], [0, 0])[0 if y == done else 1] += 1
    pref_rows = [[(f'<a href="/{slug_of[p]}/">{esc(p)}</a>' if p in slug_of else esc(p)), n(v[0]), n(v[1]), n(v[0] + v[1])]
                 for p, v in sorted(by_p.items(), key=lambda kv: (-(kv[1][0] + kv[1][1]), kv[0]))]
    top = sorted(by_p.items(), key=lambda kv: (-(kv[1][0] + kv[1][1]), kv[0]))
    top_text = "、".join(f"{p}({n(v[0] + v[1])}件)" for p, v in top[:3])
    total_cases = cases[cur] + cases[done]
    total_people = people[cur] + people[done]
    listed_now = {p: sum(i["victims"] for i in d["fatal"][cur]["incidents"] if i["prefecture"] == p) for p in by_p}
    west = {y: 2018 + int(y[1:]) for y in (cur, done)}       # 令和7年度 = 2025年度; both ways of naming the year are searched
    body = f"""{crumbs([("全国", "/"), ("死亡事故の一覧", None)])}
<h1>熊(クマ)による死亡事故の一覧 {fy_label(done)}・{fy_label(cur)}</h1>
<p class="lead">環境省が公表している死亡事故の一覧は、{fy_label(done)}が{n(cases[done])}件({n(people[done])}人)、{fy_label(cur)}が{n(cases[cur])}件({n(people[cur])}人)で、合わせて{n(total_cases)}件({n(total_people)}人)です。日付の新しい順に、場所とあわせて並べました。件数が多い道府県は、{top_text}の順です。</p>
<div class="stats">{stat(fy_label(cur), f"{n(cases[cur])}件", f"{n(people[cur])}人・{jp_date(d['fatal'][cur]['as_of'])}現在", True)}{stat(fy_label(done), f"{n(cases[done])}件", f"{n(people[done])}人・{jp_date(d['fatal'][done]['as_of'])}現在")}</div>
<h2>死亡事故の一覧(日付の新しい順)</h2>
{table(["日付", "場所", "人数", "年度"], rows)}
<p class="notice">「被害者発見日」と書いた行は、事故の日ではなく、被害者が見つかった日です。環境省が把握した事例に限り、公表までに時間がかかります。事故の経過や被害者の情報は、環境省の資料にないため載せていません。</p>
{rankfacts_mod.later_deaths(d, listed_now, d['fatal'][cur]['as_of'])}
<h2>何月に起きたか(件数)</h2>
{table(["月", fy_label(done), fy_label(cur)], month_rows)}
<h2>どの道府県で起きたか(件数)</h2>
{table(["道府県", fy_label(done), fy_label(cur), "合計"], pref_rows)}
<p>年度ごとの死亡者数の合計は<a href="/ranking/deaths/">死亡者数の都道府県別ランキング</a>(平成20年度から)に、緊急銃猟の実施状況は<a href="/emergency/">緊急銃猟のページ</a>で確認できます。道府県ごとの出没と人身被害は、表の道府県名から各ページへ進めます。山に入る前は<a href="/guide/prepare/">山に入る前の備え</a>を、出会ったときは<a href="/guide/encounter/">出会ったときの行動</a>をお読みください。</p>
<p class="notice">{freshness(d)}</p>"""
    return page(cfg, preview, path="/deaths/", title=f"熊の死亡事故一覧 {west[done]}・{west[cur]}年度の日付と場所(全{n(total_cases)}件)",
                description=rankfacts_mod.deaths_description(d, cases, sum(listed_now.values()), jp_date(d['fatal'][cur]['as_of'])), body=body)


PREF_LIVE = live_mod.LIVE_SOURCES
FY_MONTHS = (4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3)


def prepare_prefs(prefs: dict | None) -> list[dict]:
    """Prefecture-published sighting lists (Miyagi, Akita): newest first, nothing dated after the prefecture's own as-of date."""
    out = []
    for key, meta in PREF_LIVE.items():
        raw = (prefs or {}).get(key)
        if not raw or not raw.get("sightings"):
            continue
        as_of = raw["as_of"]
        items = sorted((x for x in raw["sightings"] if x.get("observed_at") and x["observed_at"][:10] <= as_of),
                       key=lambda x: x["observed_at"], reverse=True)
        if not items:
            continue
        fy = raw["fy_current"]
        out.append({"key": key, **meta, "items": items, "sights": [x for x in items if x["kind"] == "目撃"] or items,
                    "fy": fy, "monthly": raw.get("monthly", {}).get(fy, {}), "as_of": as_of, "credit": raw["credit"],
                    "page": raw["source_page"], "update_note": raw["update_note"],
                    "after": raw.get("dates_after_as_of", 0), "fetched_date": raw["fetched_at"][:10]})
    return out


def place_text(x: dict) -> str:
    place = x["place"]
    return place if x["city"] in place else f"{x['city']}{place}"




def news_page(d: dict, cfg: dict, preview: bool) -> str:
    rows = "".join(
        f'<li id="n-{x["date"]}-{i}">{esc(x["title"])}'
        f'<span>{jp_date(x["date"])}</span></li>' for i, x in enumerate(d["notices"]))
    body = f"""{crumbs([("全国", "/"), ("環境省のお知らせ", None)])}
<h1>環境省の、クマに関するお知らせ</h1>
<p class="lead">環境省の「クマに関する各種情報・取組」のページに載っている、日付つきのお知らせを、新しい順に並べました。大臣の談話・会見、自治体への事務連絡、講習会の案内などです。</p>
<ul class="link-list news-list">{rows}</ul>
<p class="notice">題名は、環境省のページの表記のままです(日付の後ろにある発信元の記載は省いています)。このサイトでは、報道各社の記事は載せていません。お住まいの地域のいまの情報は、都道府県・市町村の発表で確認してください。このサイトで見られる件数は、<a href="/ranking/sightings/">各道府県のページ</a>にまとめています。{' 都道府県・市町村が自分のサイトで発表したお知らせは、<a href="/notices/">自治体のクマ関連のお知らせ</a>で確認できます。' if d.get("muni_notices") else ''}</p>
<p class="notice credit">出典: 環境省「クマに関する各種情報・取組」を加工して作成。環境省が作成したものではありません。取得日: {jp_date(d['fetched_date'])}。</p>"""
    return page(cfg, preview, path="/news/", title="環境省のクマに関するお知らせ(新着)",
                description="環境省が公表している、クマに関する大臣の談話・会見、自治体への事務連絡などの新着を、日付順に一覧にしています。", body=body)


def fatal_summary(d: dict, r: dict) -> str:
    """One sentence for the meta description: what the ministry's two death lists say about the prefecture (same facts as fatal_answer)."""
    cur, done, name = d["cur"], d["done"], r["name"]
    count = sum(1 for y in (cur, done) for i in d["fatal"][y]["incidents"] if i["prefecture"] == name)
    if count:
        return f"{name}の熊(クマ)による死亡事故は、環境省の一覧に{n(count)}件載っています(日付つき)。"
    years = d["inj"]["years"]
    last = next((y for y in reversed(years) if r["inj"][y][2] > 0), None)
    history = (f"{fy_or_h(years[0])}以降で死亡者が出た直近の年度は、{fy_or_h(last)}({n(r['inj'][last][2])}人)です。" if last
               else f"{fy_or_h(years[0])}以降の人身被害の統計にも、死亡者の記録は載っていません。")
    return f"{name}の熊(クマ)による死亡事故は、環境省の一覧({fy_label(done)}・{fy_label(cur)})には載っていません。{history}"


def fatal_answer(d: dict, r: dict) -> str:
    """"Did anyone die of bears in this prefecture?" answered only from the ministry's two lists and its injury statistics, always with their dates.
    It never says that nothing happened: it says what the ministry's lists contain (or do not contain) as of their dates."""
    done, cur, name = d["done"], d["cur"], r["name"]
    when = f"{fy_label(done)}は{jp_date(d['fatal'][done]['as_of'])}時点、{fy_label(cur)}は{jp_date(d['fatal'][cur]['as_of'])}時点"
    inc = sorted((i for y in (cur, done) for i in d["fatal"][y]["incidents"] if i["prefecture"] == name), key=lambda i: i["date"], reverse=True)
    if inc:
        people = sum(i["victims"] for i in inc)
        first = (f"<p>環境省の死亡事故の一覧({when})に、{esc(name)}の死亡事故が{n(len(inc))}件({n(people)}人)載っています。</p>\n"
                 "<ul class='mini-list'>" + "".join(f'<li>{jp_date(i["date"])}{"(被害者発見日)" if i["found_date"] else ""} {esc(i["place"])}<b>{i["victims"]}人</b></li>' for i in inc) + "</ul>")
    else:
        first = f"<p>環境省の死亡事故の一覧({when})には、{esc(name)}の死亡事故は載っていません。</p>"
    years = d["inj"]["years"]
    dead = [y for y in reversed(years) if r["inj"][y][2] > 0]
    if dead:
        shown = "、".join(f"{fy_or_h(y)}({n(r['inj'][y][2])}人)" for y in dead[:5])
        more = f"、ほか{n(len(dead) - 5)}年度" if len(dead) > 5 else ""
        stat_line = f"人身被害の統計(環境省・{esc(d['inj_as_of'].replace('R08年', '令和8年'))}まで)で、{fy_or_h(years[0])}以降に死亡者が出た年度は、{shown}{more}です。"
    else:
        stat_line = f"人身被害の統計(環境省・{esc(d['inj_as_of'].replace('R08年', '令和8年'))}まで)に、{fy_or_h(years[0])}以降の死亡者の記録はありません。"
    return (f"<h2>{esc(name)}で、熊(クマ)による死亡事故はあったか</h2>\n{first}\n<p>{stat_line}"
            f"環境省の資料は、公表までに時間がかかります。直近の事故は、{esc(name)}・警察・市町村の発表で確認してください。</p>\n")


# Prefectures where the Ministry says there are no wild bears: the page is a short explanation (no table of zeros), noindex, and names the neighbouring prefectures.
NO_BEAR_NEIGHBOURS = {"千葉": ("茨城", "埼玉", "東京")}


def has_no_bears(d: dict, r: dict) -> bool:
    """True only while every number for the prefecture is empty or zero: no ministry count and no injury in any year (otherwise the full page is shown)."""
    return (r["short"] in NO_BEAR_NEIGHBOURS and not r["has"] and all(v == 0 for y in d["inj"]["years"] for v in r["inj"][y])
            and not any(c["prefecture"] == r["name"] for y in d["emergency"] for c in d["emergency"][y]["cases"]))


def no_bear_page(d: dict, r: dict, cfg: dict, preview: bool) -> str:
    done = d["done"]
    near = [x for x in d["rows"] if x["short"] in NO_BEAR_NEIGHBOURS[r["short"]]]
    grid = "".join(f'<a href="/{x["slug"]}/">{esc(x["name"])}<span>{n(x["total"][done]) + "件" if x["has"] else "-"}</span></a>' for x in near)
    years = d["inj"]["years"]
    body = f"""{crumbs([("全国", "/"), ("ランキング", "/ranking/sightings/"), (r["name"], None)])}
<h1>{esc(r['name'])}にクマはいる?(環境省の資料)</h1>
<p class="lead">環境省の出没件数の表に、{esc(r['name'])}の数値がありません(「-」)。県内に、野生のクマが生息していないとされているためです。</p>
{NO_COUNT_WHY.get(r['short'], '')}
<p>人身被害の統計(環境省・{fy_or_h(years[0])}から{fy_or_h(years[-1])})にも、{esc(r['name'])}の記録はありません。{esc(r['name'])}で見かけた動物がクマかどうか気になるときは、{esc(r['name'])}の自然保護の担当課や、市町村の窓口に問い合わせてください。</p>
<h2>近くの都県の出没({fy_label(done)}・環境省の速報値)</h2>
<div class="rel-grid">{grid}</div>
<p>{esc(r['name'])}の外で山に入るときは、<a href="/guide/prepare/">山に入る前の備え</a>と、<a href="/guide/encounter/">出会ったときの行動</a>を、お読みください。ほかの都道府県は、<a href="/ranking/sightings/">出没件数のランキング</a>で確認できます。</p>
{caution_box()}
<p class="notice">{freshness(d)}</p>"""
    return page(cfg, preview, path=f"/{r['slug']}/", title=f"{r['name']}にクマはいる?生息していないとされる根拠と、近くの都県の出没",
                description=f"{r['name']}は、環境省の資料で、ツキノワグマの生息地から除かれている県です。出没件数の表に数値がない理由と、近くの都県の出没件数をまとめています。", body=body)


def fy_span(done: str, cur: str) -> str:
    """Both fiscal years a prefecture page shows, for its title and h1: 'R07', 'R08' -> '令和7・8年度'."""
    return f"令和{int(done[1:])}・{int(cur[1:])}年度"


def pref_page(d: dict, r: dict, cfg: dict, preview: bool, links: dict) -> str:
    if has_no_bears(d, r):
        return no_bear_page(d, r, cfg, preview)
    done, cur, prev = d["done"], d["cur"], d["years"][-3]
    emg = [c for c in d["emergency"][cur]["cases"] if c["prefecture"] == r["name"]]
    # the prefecture's own pages are not linked (owner 2026-11-15: no outbound source links); the section points to this site's own list instead
    off_html = (f'<p>{esc(r["name"])}の最新の出没は、<a href="/live/">自治体の目撃情報の一覧</a>と<a href="/map/">地図</a>で、現在地の近くから探せます。'
                f'市町村が独自に出没情報を出していることもあります。</p>') if d.get("lv") else (
        f'<p>{esc(r["name"])}の最新の出没は、{esc(r["name"])}と市町村の最新の発表で確認してください。</p>')
    if r["has"]:
        peak_i = max(range(12), key=lambda i: r["monthly"][done][i] or 0)
        sight = f"""<div class="stats">{stat(f"{fy_label(done)}の出没件数", f"{n(r['total'][done])}件", f"39道府県中{r['rank']['done']}位", True, "sightings")}{stat(f"{fy_label(prev)}", f"{n(r['total'][prev])}件", f"前年度との比: {ratio_text(r['total'][done], r['total'][prev])}")}{stat(f"{fy_label(cur)}({month_range(d)})", f"{n(r['ytd'][cur])}件", f"前年度の同じ期間: {n(r['ytd'][done])}件")}</div>
<p>{fy_label(done)}は、{d['months'][peak_i]}月が最も多く({n(r['monthly'][done][peak_i])}件)でした。</p>
<h2>月別の出没件数</h2>
{charts.lines([{"label": fy_label(y), "values": r["monthly"][y], "cls": c, "strong": y == cur} for y, c in zip((prev, done, cur), ("c1", "c3", "c4"))], [f"{m}月" for m in d["months"]], title=f"{r['name']}の月別の出没件数", desc=f"{r['name']}の月別の出没件数", uid="p")}
{table(["年度"] + [f"{m}月" for m in d["months"]] + ["合計"], [[fy_label(y)] + [n(r["monthly"][y][i]) for i in range(12)] + [n(r["total"][y])] for y in reversed(d["years"])])}"""
    else:
        sight = f"<p>環境省の出没件数の表には、{esc(r['name'])}の数値がありません(「-」)。人身被害の件数は、下に載せています。</p>{NO_COUNT_WHY.get(r['short'], '')}"
    emg_html = ("<ul class='mini-list'>" + "".join(f'<li>{md(c["date"])} {esc(c["place"])}<b>{esc(c["species"])}</b></li>' for c in emg) + "</ul>") if emg else f"<p>環境省の{fy_label(cur)}の一覧には、{esc(r['name'])}の事例はありません(環境省が把握する事例に限ります)。</p>"
    live_block = ""
    for src in d["live_prefs"]:
        if live_mod.LIVE_SOURCES[src["key"]]["pref"] == r["short"]:
            recent = "".join(f'<li>{day_text(x["observed_at"])} {esc(place_text(x))}</li>' for x in src["sights"][:5])
            live_block += (f'<h2>{src["name"]}の最新の目撃情報</h2>\n'
                          f'<p>{src["as_of_text"].format(d=jp_date(src["as_of"]))}。</p>\n<ul class="mini-list">{recent}</ul>\n'
                          f'<p><a href="/live/{r["slug"]}/">{src["name"]}の目撃情報の一覧(市町村別・地図)</a></p>\n')
    cap_html = captures_mod.pref_block(d["captures"], r["short"], r["name"])
    has_confirmed_only = False
    for c in d["live_counts"]:
        if c["pref"] == r["short"]:
            if live_mod.LIVE_SOURCES[c["key"]].get("confirmed_only"):         # no prefecture figure: only what two other publications agree on
                has_confirmed_only = True
                live_block += (f'<h2>{c["name"]}の、複数の公開情報で一致を確認できた目撃</h2>\n<p>{fy_label(c["fy"])}は{n(c["total"])}件で、最新は{md(c["latest"])}の分です。'
                              f'福島県内の目撃の全体の件数ではありません。</p>\n<p><a href="/live/{r["slug"]}/">市町村別・月別の件数と場所</a></p>\n')
                continue
            live_block += (f'<h2>{c["name"]}の目撃件数</h2>\n<p>{fy_label(c["fy"])}は{n(c["total"])}件で、最新は{md(c["latest"])}の分です。件数だけを載せています。</p>\n'
                          f'<p><a href="/live/{r["slug"]}/">市町村別・月別の件数</a></p>\n')
    held = live_mod.WITHHELD.get(r["short"])
    if held and (has_confirmed_only or not live_block):
        live_block += f'<h2>{held["name"]}の目撃情報について</h2>\n<p>{esc(held["note"] if has_confirmed_only else held["note_none"])}</p>\n'
    nav = "".join(f'<li><a href="/{x["slug"]}/">{esc(x["name"])}</a></li>' for x in d["rows"] if x is not r)
    mates = [x for x in d["rows"] if x is not r and x["region_slug"] == r["region_slug"]]
    rel = ""
    if mates:
        rel = (f'<h2>{esc(r["region"])}のほかの道府県</h2>\n<div class="rel-grid">' + "".join(
            f'<a href="/{x["slug"]}/">{esc(x["name"])}<span>{n(x["total"][done]) + "件" if x["has"] else "-"}</span></a>' for x in mates) + "</div>\n")
    body = f"""{crumbs([("全国", "/"), ("ランキング", "/ranking/sightings/"), (r["name"], None)])}
<h1>{esc(r['name'])}のクマ出没({fy_span(done, cur)}・環境省の速報値)</h1>
<button class="btn-ghost" type="button" data-mypref-toggle data-slug="{r['slug']}" data-name="{esc(r['name'])}" aria-pressed="false" hidden>この県を「マイ都道府県」にする</button>
<p class="lead">{"".join(preffacts_mod.lead(d, r))}</p>
{fatal_answer(d, r)}{sight}
{preffacts_mod.section_html(d, r)}{live_block}<h2>人身被害</h2>
{preffacts_mod.injury_html(d, r)}
{charts.bars([y for y in d['inj']['years']], [r['inj'][y][1] for y in d['inj']['years']], title="人身被害の人数", desc=f"{r['name']}の人身被害の人数と死亡者数(平成20年度から)", uid="pi", marks=[r['inj'][y][2] for y in d['inj']['years']], marks_label="うち死亡者数")}
{injuries_table(d, r)}
<h2>{fy_label(cur)}の緊急銃猟</h2>
{emg_html}
{cap_html}<h2>{esc(r['name'])}の最新の出没情報</h2>
<p>いま近くで出ているかは、最新の情報で確認してください。</p>
{off_html}
{caution_box()}
{rel}<h2>ほかの道府県</h2>
<ul class="pref-nav">{nav}</ul>
<div class="next-box"><h2>次に見る</h2><ul><li><a href="/ranking/sightings/">{icon("chart")}出没件数ランキング</a></li><li><a href="/trend/">{icon("calendar")}月別の推移</a></li><li><a href="/season/">{icon("calendar")}何月に多いか(都道府県別)</a></li><li><a href="/emergency/">{icon("emergency")}緊急銃猟</a></li><li><a href="/guide/">{icon("guide")}クマへの対処法</a></li></ul></div>
<p class="notice">{freshness(d)}</p>"""
    has_captures = bool(d["captures"]) and r["short"] in d["captures"]["by"]    # named in the title only where the page shows the count
    topics = "の熊(クマ)の捕獲数・死亡事故・出没件数・人身被害" if has_captures else "の熊(クマ)による死亡事故・出没件数・人身被害"
    return page(cfg, preview, scripts=True, path=f"/{r['slug']}/", title=f"{r['name']}{topics}({fy_span(done, cur)}・環境省の速報値)",
                description=f"{fatal_summary(d, r)}出没件数(月別)、人身被害、{"捕獲数(駆除数)、" if has_captures else ""}緊急銃猟の数字をまとめています。環境省の速報値をもとにしています。", body=body)


def guide_hub(cfg: dict, preview: bool) -> str:
    cards = "".join(guide_card(g) for g in content.GUIDES)
    body = f"""{crumbs([("全国", "/"), ("対処法・解説", None)])}
<h1>クマへの対処法と、データの見方</h1>
<p class="lead">公的機関の資料にもとづいて、クマに出会わないための備えと、出会ったときの行動、数字の読み方をまとめています。</p>
<div class="card-grid" style="grid-template-columns:repeat(auto-fill,minmax(260px,1fr))">{cards}</div>"""
    return page(cfg, preview, path="/guide/", title="クマへの対処法と、出没データの見方", description="クマに出会わないための備え、出会ったときの行動、出没データの読み方を、公的機関の資料にもとづいてまとめています。", body=body)


def guide_page(g: dict, cfg: dict, preview: bool) -> str:
    others = "".join(f'<li><a href="/guide/{x["slug"]}/">{esc(x["title"])}</a></li>' for x in content.GUIDES if x is not g)
    body = f"""{crumbs([("全国", "/"), ("対処法・解説", "/guide/"), (g["title"], None)])}
<h1>{esc(g['title'])}</h1>
<p class="lead">{esc(g['lead'])}</p>
<img class="page-banner" src="/assets/img/guide-{g['slug']}.webp" alt="" width="800" height="450">
<article class="prose">{g['body']}</article>
<p class="notice">内容の確認日: {jp_date(content.VERIFIED_AT)}。公的機関の資料は更新されることがあります。身の危険があるときは、ためらわず 110 番へ連絡してください。</p>
{guide_goods_box(g['slug'], cfg)}
<h2>ほかの解説</h2>
<ul class="link-list">{others}</ul>"""
    return page(cfg, preview, path=f"/guide/{g['slug']}/", title=f"{g['title']} | {cfg['site_name']}", description=g["description"], body=body)


def notify_page(d: dict, cfg: dict, preview: bool) -> str:
    social = ""
    if cfg.get("bluesky_handle"):
        social += f'<li><a href="https://bsky.app/profile/{esc(cfg["bluesky_handle"])}" rel="noopener" target="_blank">Bluesky(@{esc(cfg["bluesky_handle"])})</a>をフォローすると、環境省のデータが更新されたときのお知らせが届きます。</li>'
    if cfg.get("x_handle"):
        social += f'<li><a href="https://x.com/{esc(cfg["x_handle"])}" rel="noopener" target="_blank">X(@{esc(cfg["x_handle"])})</a>でも、主なお知らせを掲載します。</li>'
    body = f"""{crumbs([("全国", "/"), ("通知を受け取る", None)])}
<h1>更新を、通知で受け取る</h1>
<p class="lead">環境省のクマの出没・人身被害・緊急銃猟のデータが更新されたときに、お知らせを受け取れます。登録は不要で、メールアドレスなどの個人情報も預かりません。</p>
<h2>フィード(RSS)</h2>
<ul class="link-list"><li><a href="/feed.xml">更新のお知らせ(フィード)</a>: 出没件数・人身被害・緊急銃猟のデータが更新されるたびに、1件ずつ載ります。</li></ul>
<p>フィードリーダーに、このアドレスを登録してください。</p>
{"<h2>SNS</h2><ul class='link-list'>" + social + "</ul>" if social else ""}
<p class="notice">お知らせは、環境省の公表にあわせて更新します。{freshness(d)}</p>"""
    return page(cfg, preview, path="/notify/", title=f"更新を通知で受け取る方法 | {cfg['site_name']}",
                description="環境省のクマのデータが更新されたときのお知らせを、フィード(RSS)や SNS で受け取る方法です。", body=body)


def feed_xml(d: dict, cfg: dict) -> str:
    """One entry per data update, dated by the ministry's own update date (so rebuilding never re-announces)."""
    base = cfg["site_url"].rstrip("/")
    host = urlparse(base).hostname or "localhost"
    done, cur = d["done"], d["cur"]
    emg = d["emergency"][cur]
    nat = d["national"]
    entries = [
        (d["sight_updated"], f"sightings-{d['sight_updated']}", f"クマの出没件数を、{fy_label(cur)}の{d['latest_month']}月分まで更新しました",
         f"{fy_label(cur)}の{month_range(d)}は、全国で{n(d['nat_ytd'][cur])}件です(前年度の同じ期間は{n(d['nat_ytd'][done])}件)。", "/trend/"),
        (d["inj_updated"], f"injuries-{d['inj_updated']}", f"クマによる人身被害を、{d['inj_as_of'].replace('R08年', '令和8年')}まで更新しました",
         f"{fy_label(cur)}は、{n(d['inj']['national'][cur][0])}件・{n(d['inj']['national'][cur][1])}人(うち死亡{n(d['inj']['national'][cur][2])}人)です。", "/ranking/injuries/"),
        (emg["updated"], f"emergency-{emg['updated']}", f"クマの緊急銃猟の実施状況を更新しました({fy_label(cur)}は{n(len(emg['cases']))}件)",
         f"最新は、{md(emg['cases'][-1]['date'])}の{emg['cases'][-1]['prefecture']}{emg['cases'][-1]['place']}です。", "/emergency/"),
    ]
    for i, x in enumerate(d["notices"][:3]):
        entries.append((x["date"], f"notice-{x['date']}-{i}", f"環境省が、クマに関するお知らせを掲載しました: {x['title']}",
                        "環境省のページに載っている、日付つきのお知らせです。", f"/news/#n-{x['date']}-{i}"))
    c = d.get("captures")
    if c:
        entries.append((c["updated"], f"captures-{c['updated']}", f"クマの許可捕獲数を、{c['as_of_text']}まで更新しました",
                        f"{fy_label(c['cur'])}は、{c['as_of_text']}までで全国{n(c['national'][c['cur']][0])}頭です(暫定値)。", "/ranking/captures/"))
    entries.sort(reverse=True)
    body = "".join(
        f"<entry><id>tag:{host},{day}:{eid}</id><title>{esc(t)}</title><link href=\"{esc(base + path + ('' if '#' in path else '#u-' + day))}\"/>"
        f"<updated>{day}T00:00:00+09:00</updated><summary>{esc(s)}</summary></entry>\n" for day, eid, t, s, path in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="ja">\n'
            f"<id>tag:{host},2026:updates</id><title>{esc(cfg['site_name'])} 更新のお知らせ</title>"
            f'<link href="{esc(base)}/feed.xml" rel="self"/><link href="{esc(base)}/"/>'
            f"<updated>{entries[0][0]}T00:00:00+09:00</updated>\n{body}</feed>\n")



# ---------------------------------------------------------------- goods (affiliate; every link is marked PR)

GOODS = [
    {"title": "クマ鈴・ベル", "query": "クマ鈴", "guide": ("prepare", "山に入る前の備え"),
     "points": ["音で、人がいることを知らせるための道具です(音の出るものの携帯が呼びかけられています)。",
                "登山・農作業・散歩など、使う場面に合うか、音の大きさ・重さ・取り付け方を、商品ページで確認します。"]},
    {"title": "携帯ラジオ", "query": "携帯ラジオ 防災", "guide": ("prepare", "山に入る前の備え"),
     "points": ["音を出して人の存在を知らせるほか、天気や災害の情報を得る手段にもなります。",
                "電池の種類・持ち運びやすさ・受信できる放送(AM/FM)を、商品ページで確認します。"]},
    {"title": "ヘッドライト・小型ライト", "query": "ヘッドライト 防災", "guide": ("prepare", "山に入る前の備え"),
     "points": ["クマは、早朝や夕方に注意が必要とされています。薄暗い時間の作業・行動に、明るさの確保が役立ちます。",
                "明るさ(ルーメン)・点灯時間・防水を、商品ページで確認します。"]},
    {"title": "ホイッスル(笛)", "query": "ホイッスル 登山", "guide": ("prepare", "山に入る前の備え"),
     "points": ["音で存在を知らせる、軽い道具です。ザックに付けておけます。",
                "音の大きさ・紐の長さ・水に濡れても鳴るかを、商品ページで確認します。"]},
    {"title": "クマ撃退スプレー", "query": "クマ撃退スプレー", "guide": ("spray", "選び方と使い方"),
     "points": ["出会ってしまったときの「最終手段」です。まず、出会わないための対策が第一です。",
                "クマ用で、撃退用のものを選びます。噴射距離・噴射時間などの性能表示を確認します。国は、令和8年8月に、性能に係る推奨要件を公表しています。",
                "このサイトは、製品の効果を保証しません。保管・持ち運び・航空機への持ち込み不可などの注意は、解説のページで確認してください。"]},
    {"title": "登山・ハイキングの用品(ザック・ヘッドライト)", "query": "登山 リュック ヘッドライト", "guide": ("prepare", "山に入る前の備え"),
     "points": ["山や林に入る日は、日の出から日没までの時間に収まる行程にして、予備の明かりを持つのが基本です(薄暗い時間を避ける呼びかけもあります)。",
                "ザックの容量・背負い心地・防水を、商品ページで確認します。ヘッドライトは明るさと点灯時間が選ぶ目安です。"]},
    {"title": "防災セット・非常用の備え", "query": "防災セット 避難リュック", "guide": ("home", "家の周りに、クマを寄せつけない"),
     "points": ["クマの出没で外に出にくい日や、停電・断水をともなう災害に備えて、家に置く備えです。",
                "人数・日数に合う中身か、食料と水の消費期限、入れ替えのしやすさを、商品ページで確認します。"]},
    {"title": "ごみ・食べ物を、外に置かないための容器", "query": "密閉 ごみ容器 屋外", "guide": ("home", "家の周りに、クマを寄せつけない"),
     "points": ["生ごみ・果樹・農作物などが、クマを人里に引き寄せる要因になります。",
                "ふたが閉まり、においが漏れにくいか・固定できるかを、商品ページで確認します。"]},
]


def rakuten_link(query: str) -> str:
    """The Rakuten link to the search results of a word: the code the affiliate screen issued, as it is; only the words are ours (sokuhou/rakutenlinks.py).
    A word without an issued code stops the build."""
    return rakutenlinks.search_anchor(query)


def amazon_url(cfg: dict, query: str) -> str:
    """Amazon.co.jp search results for a keyword, with the Associates tracking ID."""
    return f"https://www.amazon.co.jp/s?k={quote(query, safe='')}&tag={quote(cfg['amazon_tracking_id'], safe='')}"


# A8.net text ads of media 005 (クマ出没速報): "code" is what the link creation screen gave (obtained again 2026-12-01), published as it is - nothing added or removed
# (sokuhou/adcodes.py).  A programme is shown only if it is listed here.  The PR mark and the sentence beside it are ours, outside the code.
A8_BOUSAI = [
    {"program": "あかまる防災", "note": "防災士・消防士が監修した、44点の防災グッズのセットです。",
     "code": '<a href="https://px.a8.net/svt/ejp?a8mat=4BEL1J+AMTTUA+5HQC+5YJRM" rel="nofollow">防災士監修の防災グッズ44点セット</a>\n<img border="0" width="1" height="1" src="https://www16.a8.net/0.gif?a8mat=4BEL1J+AMTTUA+5HQC+5YJRM" alt="">'},
    {"program": "スツーレ", "note": "普段使いから非常時まで使える、防災グッズ専門のブランドです。",
     "code": '<a href="https://px.a8.net/svt/ejp?a8mat=4BEL1J+ATDLHU+5VK4+5YRHE" rel="nofollow">【スツーレ】</a>\n<img border="0" width="1" height="1" src="https://www15.a8.net/0.gif?a8mat=4BEL1J+ATDLHU+5VK4+5YRHE" alt="">'},
]
A8_INTRO = "クマの出没で外に出にくい日や、停電・断水をともなう災害の日に使う、家に置く防災グッズのセットを探すときの例です。セットの中身・点数・価格は、販売ページでご確認ください。"


def a8_bousai_list() -> str:
    rows = "".join(
        f'<li><span class="pr-note">PR</span>{a["code"]}<br><span class="a8-note">{esc(a["program"])}: {esc(a["note"])}</span></li>' for a in A8_BOUSAI)
    return f'<ul class="link-list">{rows}</ul>' if rows else ""


# A8.net, media 005: 山・野外の装備と非常食(2026-11-22 に提携。2026-12-01 に取り直した発行コードをそのまま出す)。置く理由の1文をリンクの直前に出す。
A8_OUTDOOR = [
    {"program": "WAQ アウトドアストア", "why": "山や野外の作業に出る日の装備を、アウトドア用品のお店でまとめて見られます。",
     "code": '<a href="https://px.a8.net/svt/ejp?a8mat=4BGR94+A7CK42+3YN0+5YJRM" rel="nofollow">日本発のアウトドアブランド【WAQアウトドアストア】</a>\n<img border="0" width="1" height="1" src="https://www17.a8.net/0.gif?a8mat=4BGR94+A7CK42+3YN0+5YJRM" alt="">'},
    {"program": "hinataストア", "why": "キャンプや野外で使う道具を、セレクトショップで探せます。",
     "code": '<a href="https://px.a8.net/svt/ejp?a8mat=4BGR94+AGA26Q+4U5Q+BX3J6" rel="nofollow">【hinataストア】</a>\n\n<img border="0" width="1" height="1" src="https://www10.a8.net/0.gif?a8mat=4BGR94+AGA26Q+4U5Q+BX3J6" alt="">'},
    {"program": "アルファー食品 安心米", "why": "登山の行動食や、家に置いておく非常食に使える、保存のきくご飯です。",
     "code": '<a href="https://px.a8.net/svt/ejp?a8mat=4BGR94+AKG3F6+50BY+5YJRM" rel="nofollow">もしもの時に、備えて安心。安心米</a>\n<img border="0" width="1" height="1" src="https://www17.a8.net/0.gif?a8mat=4BGR94+AKG3F6+50BY+5YJRM" alt="">'},
    {"program": "スーパースポーツゼビオ", "why": "登山靴やウェアなど、山に入る日のスポーツ用品を、通販で見られます。",
     "code": '<a href="https://px.a8.net/svt/ejp?a8mat=4BGR94+ALMYMQ+4ABU+5YJRM" rel="nofollow">【公式】スポーツ用品総合通販ならスーパースポーツゼビオ</a>\n<img border="0" width="1" height="1" src="https://www13.a8.net/0.gif?a8mat=4BGR94+ALMYMQ+4ABU+5YJRM" alt="">'},
    {"program": "アルペン スポーツデポ", "why": "ザックやレインウェアなど、登山・アウトドア用品を、通販で見られます。",
     "code": '<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFW+4V1JPU+3OSK+5YJRM" rel="nofollow">【最短翌日配送】スポーツデポの公式オンラインストア</a>\n<img border="0" width="1" height="1" src="https://www15.a8.net/0.gif?a8mat=4BGJFW+4V1JPU+3OSK+5YJRM" alt="">'},
]
A8_OUTDOOR_INTRO = "山や林に入る日の装備と、家に置く非常食を探すときの例です。商品の中身・価格は、販売ページでご確認ください。"


def a8_outdoor_list() -> str:
    rows = "".join(
        f'<li><span class="a8-note">{esc(a["why"])}</span><br><span class="pr-note">PR</span>{a["code"]}</li>' for a in A8_OUTDOOR)
    return f'<ul class="link-list">{rows}</ul>' if rows else ""


# Slugs of the guides that carry a "tools to look for" box (2026-11-13, owner: affiliate links in natural places).  Only guides about equipment and preparation:
# "encounter" (what to do when a bear is met) and "data" (how to read the numbers) get none.  Rows come from GOODS (search pages only, no product names or prices).
GUIDE_GOODS_SLUGS = ("prepare", "spray", "home")
NEXT_ACTION_ITEMS = ("クマ撃退スプレー", "クマ鈴・ベル", "登山・ハイキングの用品(ザック・ヘッドライト)")


def guide_goods_box(slug: str, cfg: dict) -> str:
    items = [g for g in GOODS if g["guide"][0] == slug]
    if not items or not cfg.get("rakuten_affiliate_id"):
        return ""
    rows_r, rows_a = "", ""
    for g in items:
        rows_r += f'<li><span class="pr-note">PR</span>{rakuten_link(g["query"])}</li>'
        if cfg.get("amazon_tracking_id"):
            rows_a += (f'<li><a href="{esc(amazon_url(cfg, g["query"]))}" target="_blank" rel="nofollow sponsored noopener">'
                       f'<span class="pr-note">PR</span>{esc(g["title"])}をAmazonで探す</a></li>')
    amazon = f'<ul class="link-list">{rows_a}</ul>' if rows_a else ""
    a8_box = (f'<h3>家に置く防災グッズのセット</h3><p>{esc(A8_INTRO)}</p>{a8_bousai_list()}' if slug in ("prepare", "home") and A8_BOUSAI else "")
    if slug == "prepare" and A8_OUTDOOR:
        a8_box += f'<h3>山・野外に出る日の装備と非常食</h3><p>{esc(A8_OUTDOOR_INTRO)}</p>{a8_outdoor_list()}'
    return (f'<aside class="pr-guide-box"><h2><span class="pr-note">PR</span>この備えに使う道具を探す</h2>'
            f'<p>道具は、出会わないための対策の補助です。選ぶときの確認点は<a href="/goods/">クマ対策のグッズ</a>にまとめています。</p>'
            f'<ul class="link-list">{rows_r}</ul>{amazon}{a8_box}'
            f'<p class="notice">このボックスには、広告(楽天アフィリエイト・Amazonアソシエイト{"・A8.net" if a8_box else ""})のリンクが含まれます。リンク先で購入されると、運営者に報酬が支払われることがあります。</p>'
            f'{amazon_disclosure(cfg) if rows_a else ""}</aside>')


def next_action_box(cfg: dict, reason: str, *, with_a8: bool = False) -> str:
    """「次の行動」の節(PR)。リンクの直前に、置く理由を1文。道具の探し方の検索ページ(楽天・Amazon)だけで、商品名・価格は出さない。人身被害が主題のページには置かない。"""
    if not cfg.get("rakuten_affiliate_id"):
        return ""
    rows_r, rows_a = "", ""
    for g in (x for x in GOODS if x["title"] in NEXT_ACTION_ITEMS):
        rows_r += f'<li><span class="pr-note">PR</span>{rakuten_link(g["query"])}</li>'
        if cfg.get("amazon_tracking_id"):
            rows_a += (f'<li><a href="{esc(amazon_url(cfg, g["query"]))}" target="_blank" rel="nofollow sponsored noopener">'
                       f'<span class="pr-note">PR</span>{esc(g["title"])}をAmazonで探す</a></li>')
    a8 = f'<h3>家に置く防災グッズのセット</h3><p>{esc(A8_INTRO)}</p>{a8_bousai_list()}' if with_a8 and A8_BOUSAI else ""
    return (f'<aside class="pr-guide-box next-action"><h2><span class="pr-note">PR</span>次の行動: 出かける前に、道具をそろえる</h2>'
            f'<p>{esc(reason)}選ぶときの確認点は<a href="/goods/">クマ対策のグッズ</a>にまとめています。</p>'
            f'<ul class="link-list">{rows_r}</ul><ul class="link-list">{rows_a}</ul>{a8}'
            f'<p class="notice">このボックスには、広告(楽天アフィリエイト・Amazonアソシエイト{"・A8.net" if a8 else ""})のリンクが含まれます。リンク先で購入されると、運営者に報酬が支払われることがあります。</p>'
            f'{amazon_disclosure(cfg) if rows_a else ""}</aside>')


NEXT_ACTION_PAGES = {
    "ranking/sightings/index.html": ("出没の多い県の山や郊外へ出かける予定があるなら、出会わないための道具を、先にそろえておくと安心です。", True),
    "ranking/change/index.html": ("去年より出没が増えている県へ出かけるときは、人の存在を知らせる道具と、日が暮れる前に戻る準備を、先に確かめておきたいところです。", False),
    "ranking/captures/index.html": ("捕獲の多い県の山や郊外へ出かける予定があるなら、人がいると知らせる鈴や撃退スプレー、暗くなっても歩けるライトを、先に確かめておくと安心です。", False),
    "research/winter-months/index.html": ("冬も記録のある県で、雪の中の作業や里山の散歩に出るなら、秋に使った音の出る道具や明かりを、しまわずに手元に置いておくと安心です。", True),
    "research/capture-release/index.html": ("山歩きや野外の作業に出かける日は、人がいると知らせる鈴やラジオと、薄暗くなったとき用の明かりを持っていくのが一般的です。", True),
    "research/spring-autumn/index.html": ("春の件数が少なかった県でも秋に増える年があります。秋の山に入るなら、人がいると知らせる鈴と、薄暗くなっても使える明かりを、早めに用意しておくと安心です。", True),
    "research/chome-address/index.html": ("朝のごみ出しや夜の帰り道で記録のある地区を通るなら、人がいると知らせる鈴と、暗い道を照らせる明かりを、玄関に置いておくと安心です。", True),
    "season/index.html": ("出没が増える月に山歩きや野外の作業をするなら、音の出る道具と、薄暗くなっても使える明かりを、前もって用意しておくと安心です。", False),
}


def add_next_action(pages: dict, cfg: dict, d: dict | None = None) -> None:
    """The ranking, season and prefecture pages, and the research notes, end with a 「次の行動」 box (the pages whose subject is deaths and injuries never get one)."""
    for rel, (reason, with_a8) in NEXT_ACTION_PAGES.items():
        t = pages.get(rel)
        if t and "</main>" in t and "next-action" not in t:
            pages[rel] = t.replace("</main>", next_action_box(cfg, reason, with_a8=with_a8) + "</main>", 1)
    # the prefecture pages (report desk, 2026-12-21): at the very end of the page, away from the deaths / injuries text and the sighting tables.
    # A prefecture the ministry leaves out of the bears' range gets none: there is no gear to look for there.
    for r in (d or {}).get("rows", []):
        rel = f"{r['slug']}/index.html"
        t = pages.get(rel)
        if t and not has_no_bears(d, r) and "</main>" in t and "next-action" not in t:
            reason = f"{r['name']}の山や林に出かける予定があるなら、人がいると知らせる鈴と、薄暗くなっても使える明かりを、先に確かめておくと安心です。"
            pages[rel] = t.replace("</main>", next_action_box(cfg, reason) + "</main>", 1)


def a8_goods_sections() -> str:
    """The A8 sections of /goods/; a section with no link is not shown."""
    note = '<p class="notice">このセクションのリンクは、広告(A8.net)です。リンク先で申し込み・購入されると、運営者に報酬が支払われることがあります。</p>\n'
    out = ""
    for heading, intro, links in (("家に置く防災グッズのセット", A8_INTRO, a8_bousai_list()), ("山・野外に出る日の装備と非常食", A8_OUTDOOR_INTRO, a8_outdoor_list())):
        if links:
            out += f"<h2>{heading}</h2>\n<p>{esc(intro)}</p>\n{links}\n{note}"
    return out


def goods_page(d: dict, cfg: dict, preview: bool) -> str:
    cards = ""
    for g in GOODS:
        pts = "".join(f"<li>{esc(p)}</li>" for p in g["points"])
        cards += (f'<div class="goods-card"><h3>{esc(g["title"])}</h3><ul>{pts}</ul>'
                  f'<p style="margin:0;font-size:.88rem"><a href="/guide/{g["guide"][0]}/">{esc(g["guide"][1])}</a>を読む</p>'
                  f'<div class="goods-cta goods-cta-rakuten"><span class="pr-note">PR</span>{rakuten_link(g["query"])}</div>'
                  + (f'<div class="goods-cta goods-cta-amazon"><a href="{esc(amazon_url(cfg, g["query"]))}" target="_blank" rel="nofollow sponsored noopener">'
                     f'<span class="pr-note">PR</span>Amazonで探す</a></div>' if cfg.get("amazon_tracking_id") else "")
                  + '</div>')
    body = f"""{crumbs([("全国", "/"), ("クマ対策グッズ", None)])}
<h1>クマ対策のグッズ</h1>
<p class="lead"><span class="pr-note">PR</span>このページは、広告(楽天アフィリエイト・Amazonアソシエイト)のリンクを含みます。リンク先で購入されると、運営者に報酬が支払われることがあります。</p>
{amazon_disclosure(cfg)}
<p>グッズは、<strong>クマに出会わないための対策の、補助</strong>です。まず、<a href="/guide/prepare/">山に入る前の備え</a>と、<a href="/guide/home/">家の周りの対策</a>を、お読みください。以下は、公的機関の資料に出てくる対策に関連する、商品の種類です。個々の商品を推奨するものではなく、効果も保証しません。各リンクは、楽天市場・Amazonの検索結果のページです。商品の仕様・価格・在庫は、販売ページでご確認ください。</p>
<div class="goods-grid">{cards}</div>
{a8_goods_sections()}<p class="notice">クマの目撃や被害の通報は、お住まいの市町村、または警察(110番)へお願いします。製品の安全な使い方は、各製品の取扱説明書に従ってください。</p>"""
    return page(cfg, preview, path="/goods/", title="クマ対策のグッズ(PR) 音の出る道具・ライト・撃退スプレーの選び方",
                description="クマに出会わないための備えに関連する、グッズの種類と、確認するポイントを、公的機関の資料にもとづいてまとめています。広告(PR)を含みます。", body=body)


# ---------------------------------------------------------------- weekly digest

def digest_sources(prefs: dict | None) -> list[dict]:
    out = [digest.pref_source(k, meta["name"], (prefs or {})[k]) for k, meta in PREF_LIVE.items() if (prefs or {}).get(k)]
    return [x for x in out if x]


def week_range(key: str) -> str:
    a = digest.week_start(key)
    b = a + timedelta(days=6)
    return f"{a.year}年{a.month}月{a.day}日から{b.month}月{b.day}日" if a.year == b.year else f"{a.year}年{a.month}月{a.day}日から{b.year}年{b.month}月{b.day}日"


DIGEST_NOTE = ("各自治体が公表している目撃情報の一覧を、月曜から日曜までの週ごとに数えたものです。自治体ごとに、数える対象(目撃のみか、痕跡などを含むか)と、更新の時期が違うため、"
               "<strong>自治体どうしの件数の大小は、そのまま比べられません</strong>。自治体が後から記録を追加・修正すると、件数が変わることがあります。"
               "一覧の件数が、その自治体の月の合計と合わない月は、対象から外しています。")


def digest_hub(dig: dict, cfg: dict, preview: bool, has_monthly: bool = False) -> str:
    rows = []
    for k in dig["weeks"]:
        tot, prev, both = digest.common_total(dig, k)
        rows.append([f'<a href="/digest/{k}/">{week_range(k)}</a>', n(sum(dig["by_week"][k].values())),
                     f"{len(dig['by_week'][k])}か所", ratio_text(tot, prev) if prev is not None else "-"])
    names = "・".join(s["name"] for s in dig["sources"].values())
    body = f"""{crumbs([("全国", "/"), ("週ごとのまとめ", None)])}
<h1>クマの目撃情報 週ごとのまとめ</h1>
<p class="lead">自治体が公式に公表しているクマの目撃情報を、週ごとに数えて、前の週と比べています。いまは、{esc(names)}の公表分です。</p>
{table(["週", "件数(取得できた自治体の合計)", "対象", "前の週との比較"], rows)}
<p class="notice">{DIGEST_NOTE}「前の週との比較」は、両方の週で数えられた自治体だけの合計どうしです。</p>
{'<p><a href="/monthly/">月ごとのまとめ</a>もあります。</p>' if has_monthly else ''}"""
    return page(cfg, preview, path="/digest/", title="クマの目撃情報 週ごとのまとめ(自治体の公式)",
                description="自治体が公表しているクマの目撃情報を、週ごとに数えて、前の週と比べています。", body=body)


def digest_page(dig: dict, key: str, cfg: dict, preview: bool, months=()) -> str:
    cur, prev = dig["by_week"][key], dig["by_week"].get(digest.prev_key(key), {})
    tot, ptot, both = digest.common_total(dig, key)
    rows, notes = [], ""
    for sk, c in cur.items():
        src = dig["sources"][sk]
        rows.append([esc(src["name"]), n(c), n(prev[sk]) if sk in prev else "-", ratio_text(c, prev[sk]) if sk in prev else "-"])
        if src["note"]:
            notes += f'<p class="notice">{esc(src["name"])}: {esc(src["note"])}</p>\n'
    if both:
        rows.append(["<strong>合計(両週で数えた自治体)</strong>", n(tot), n(ptot), ratio_text(tot, ptot)])
    places, frozen_names = "", []
    for sk in cur:
        src = dig["sources"][sk]
        e = digest.entry(dig, sk, key)
        if (key, sk) in dig.get("frozen", {}):
            frozen_names.append(src["name"])
        named = sum(e["cities"].values())
        tops = []
        if e["cities"]:
            top = max(e["cities"].values())
            tops = sorted(c for c, v in e["cities"].items() if v == top)
        # only when every row of the week names a city, so "most" is not decided on a partial count
        most = (f"。市町村別で最も多かったのは、{'・'.join(esc(c) for c in tops)}の{n(max(e['cities'].values()))}件" + ("ずつ" if len(tops) > 1 else "")) if tops and named == e["count"] else ""
        places += (f"<li>{esc(src['name'])}: {md(e['first'])}から{md(e['last'])}まで({n(e['count'])}件){most}</li>" if e["count"]
                   else f"<li>{esc(src['name'])}: 記録なし</li>")
    if frozen_names:
        notes += (f'<p class="notice">{esc("・".join(frozen_names))}の件数は、その週の記録が自治体の一覧から外れたあとも残せるよう、'
                  "一覧が週の数と合っていた時点で保存した値です。</p>\n")
    ks = dig["weeks"]
    i = ks.index(key)
    links = ([f'<a href="/digest/{ks[i + 1]}/">前の週</a>'] if i + 1 < len(ks) else []) + ([f'<a href="/digest/{ks[i - 1]}/">次の週</a>'] if i > 0 else [])
    ws = digest.week_start(key)
    mks = []
    for dd in (ws, ws + timedelta(days=6)):          # a week can straddle two months: link each month that has a page
        mk = digest.month_key(dd)
        if mk in months and mk not in mks:
            mks.append(mk)
    month_links = (f'<p>この週が入る月のまとめ: {" ・ ".join(f"""<a href="/monthly/{mk}/">{month_label(mk)}のクマの目撃情報</a>""" for mk in mks)}</p>') if mks else ""
    head = f"{week_range(key)}の週に、自治体が公表したクマの目撃は、取得できた{len(cur)}か所で、合計{n(sum(cur.values()))}件です。"
    if both:
        head += (f"前の週と同じ{len(both)}か所で比べると、{n(tot)}件で、前の週({n(ptot)}件)と同じです。" if tot == ptot
                 else f"前の週と同じ{len(both)}か所で比べると、{n(tot)}件で、前の週({n(ptot)}件)の{ratio_text(tot, ptot)}です。")
    body = f"""{crumbs([("全国", "/"), ("週ごとのまとめ", "/digest/"), (week_range(key), None)])}
<h1>{week_range(key)}の、クマの目撃情報</h1>
<p class="lead">{head}</p>
{table(["自治体", "この週の件数", "前の週", "前の週との比較"], rows)}
<h2>記録のあった日と、多かった市町村</h2>
<ul>{places}</ul>
<p>{" ・ ".join(links)} ・ <a href="/digest/">週ごとのまとめの一覧</a></p>
{month_links}
<p class="notice">{DIGEST_NOTE}</p>
{notes}<p class="notice credit">出典: 各自治体が公開している目撃情報を加工して作成。各自治体が作成したものではありません。取得日: {jp_date(dig['fetched_date'])}。</p>"""
    return page(cfg, preview, path=f"/digest/{key}/", title=f"{week_range(key)}のクマの目撃情報(週ごとのまとめ)",
                description=head, body=body)


def month_label(key: str) -> str:
    a = digest.month_start(key)
    return f"{a.year}年{a.month}月"


def monthly_hub(dig: dict, cfg: dict, preview: bool) -> str:
    rows = []
    for k in dig["months"]:
        tot, prev, both = digest.common_total_month(dig, k)
        rows.append([f'<a href="/monthly/{k}/">{month_label(k)}</a>', n(sum(dig["by_month"][k].values())),
                     f"{len(dig['by_month'][k])}か所", ratio_text(tot, prev) if prev is not None else "-"])
    names = "・".join(s["name"] for s in dig["sources"].values())
    body = f"""{crumbs([("全国", "/"), ("週ごとのまとめ", "/digest/"), ("月ごとのまとめ", None)])}
<h1>クマの目撃情報 月ごとのまとめ</h1>
<p class="lead">自治体が公式に公表しているクマの目撃情報を、暦の月ごとに数えて、前の月と比べています。対象は、終わった月のうち、一覧の件数が自治体の月の合計と合った月です。いまは、{esc(names)}の公表分です。</p>
{table(["月", "件数(取得できた自治体の合計)", "対象", "前の月との比較"], rows)}
<p class="notice">{DIGEST_NOTE}「前の月との比較」は、両方の月で数えられた自治体だけの合計どうしです。</p>
<p><a href="/digest/">週ごとのまとめ</a> ・ <a href="/live/">自治体の目撃情報の一覧</a></p>"""
    return page(cfg, preview, path="/monthly/", title="クマの目撃情報 月ごとのまとめ(自治体の公表分)",
                description=f"自治体が公表したクマの目撃情報を月ごとに数え、前の月と比べています。最新は{month_label(dig['months'][0])}。", body=body)


def month_week_links(key: str, weeks) -> str:
    """The week pages that fall in this month (the other direction of the week page's link): oldest first; a week that straddles two months is listed on both."""
    ks = sorted(k for k in weeks if key in (digest.month_key(digest.week_start(k)), digest.month_key(digest.week_start(k) + timedelta(days=6))))
    if not ks:
        return ""
    items = "".join(f'<li><a href="/digest/{k}/">{week_range(k)}の週</a></li>' for k in ks)
    straddle = any(digest.month_key(digest.week_start(k)) != digest.month_key(digest.week_start(k) + timedelta(days=6)) for k in ks)
    note = '<p class="notice">月をまたぐ週は両方の月に載せています。その週の件数には隣の月の分も入ります。</p>' if straddle else ""
    return f"""<h2>{month_label(key)}の週ごとのまとめ</h2>
<ul>{items}</ul>
{note}"""


def monthly_page(dig: dict, key: str, cfg: dict, preview: bool, weeks=()) -> str:
    cur, prev = dig["by_month"][key], dig["by_month"].get(digest.prev_month_key(key), {})
    tot, ptot, both = digest.common_total_month(dig, key)
    rows, places = [], ""
    for sk, c in cur.items():
        src = dig["sources"][sk]
        rows.append([esc(src["name"]), n(c), n(prev[sk]) if sk in prev else "-", ratio_text(c, prev[sk]) if sk in prev else "-"])
        tops, top, named = digest.top_cities_month(src, key)
        most = (f"。市町村別で最も多かったのは、{'・'.join(esc(x) for x in tops)}の{n(top)}件" + ("ずつ" if len(tops) > 1 else "")) if tops and named == c else ""
        places += f"<li>{esc(src['name'])}: {n(c)}件{most}</li>"
    if both:
        rows.append(["<strong>合計(両月で数えた自治体)</strong>", n(tot), n(ptot), ratio_text(tot, ptot)])
    ks = dig["months"]
    i = ks.index(key)
    links = ([f'<a href="/monthly/{ks[i + 1]}/">前の月</a>'] if i + 1 < len(ks) else []) + ([f'<a href="/monthly/{ks[i - 1]}/">次の月</a>'] if i > 0 else [])
    head = f"{month_label(key)}に、自治体が公表したクマの目撃は、取得できた{len(cur)}か所で、合計{n(sum(cur.values()))}件です。"
    if both:
        head += (f"前の月と同じ{len(both)}か所で比べると、{n(tot)}件で、前の月({n(ptot)}件)と同じです。" if tot == ptot
                 else f"前の月と同じ{len(both)}か所で比べると、{n(tot)}件で、前の月({n(ptot)}件)の{ratio_text(tot, ptot)}です。")
    body = f"""{crumbs([("全国", "/"), ("週ごとのまとめ", "/digest/"), ("月ごとのまとめ", "/monthly/"), (month_label(key), None)])}
<h1>{month_label(key)}の、クマの目撃情報</h1>
<p class="lead">{head}</p>
{table(["自治体", "この月の件数", "前の月", "前の月との比較"], rows)}
<h2>多かった市町村</h2>
<ul>{places}</ul>
{month_week_links(key, weeks)}
<p>{" ・ ".join(links)} ・ <a href="/monthly/">月ごとのまとめの一覧</a> ・ <a href="/digest/">週ごとのまとめ</a></p>
<p class="notice">{DIGEST_NOTE}</p>
<p class="notice credit">出典: 各自治体が公開している目撃情報を加工して作成。各自治体が作成したものではありません。取得日: {jp_date(dig['fetched_date'])}。</p>"""
    return page(cfg, preview, path=f"/monthly/{key}/", title=f"{month_label(key)}のクマの目撃情報(月ごとのまとめ)",
                description=head, body=body)


# ---------------------------------------------------------------- site

def render_site(raw: dict, cfg: dict, out: Path, release: bool = False, links: dict | None = None,
                prefs: dict | None = None, today: date | None = None,
                captures: dict | None = None, update_lastmod: bool = False, feeds: dict | None = None, research: list | None = None,
                snapshot: dict | None = None) -> list[str]:
    global SITE
    missing = missing_config(cfg)
    if release and missing:
        raise BuildError(f"release build refused: set {', '.join(missing)} in config.json")
    preview = bool(missing)
    d = prepare(raw)
    d["captures"] = captures_mod.prepare(captures)
    d["muni_feeds"] = feeds
    d["muni_notices"] = notices_mod.bear_notices(feeds)         # the bear notices of the municipalities' own feeds (sokuhou/feedscan.py)
    d["research"] = research or []                              # the research notes (sites/kuma/research/*.json, see research.py)
    research_mod.check(d["research"], ROOT)
    links = links or {}
    from sokuhou.sources import kumalib   # a source on the stop list is shown nowhere (list, counts, map, feed, CSV, digest, sources page)
    prefs = {k: v for k, v in (prefs or {}).items() if not kumalib.is_stopped(k)} or None
    d["live_prefs"] = prepare_prefs(prefs)
    d["live_counts"] = live_mod.prepare_counts(prefs)
    any_live = bool(d["live_prefs"] or d["live_counts"])
    dig = digest.merge_snapshot(digest.build(digest_sources(prefs)), snapshot)      # built before the navigation: /digest/ is linked only when a week page exists
    d["has_digest"] = bool(dig["weeks"])
    nav = [x for x in BASE_NAV if x[1] != "/live/" or any_live]
    if any_live:
        nav = nav[:-1] + [("地図", "/map/", "/map/")] + ([("週ごとのまとめ", "/digest/", "/digest/")] if d["has_digest"] else []) + nav[-1:]
    if cfg.get("rakuten_affiliate_id"):
        nav = nav[:-1] + [("グッズ(PR)", "/goods/", "/goods/")] + nav[-1:]
    SITE = {**SITE, "nav": nav}
    # the footer of every page links to where the numbers come from (the page exists only with live data); SITE is module-wide, so set it every time
    SITE["source_html"] = SOURCE_HTML + (' <a href="/cite/">数え方・利用条件・引用のしかた</a>は、別のページにまとめています。' if any_live else "")
    d["lv"] = live_mod.prepare_live(d, today or datetime.now(JST).date()) if any_live else None
    pages: dict[str, str | bytes] = {"index.html": index_page(d, cfg, preview)}
    thin_pages: set[str] = set()      # pages kept out of the index: thin municipality pages, old week pages, a prefecture without bears (sites/kuma/indexing.py)
    for kind in ("sightings", "change", "injuries", "deaths"):
        pages[f"ranking/{kind}/index.html"] = ranking_page(d, kind, cfg, preview)
    if d["captures"]:
        pages["ranking/captures/index.html"] = captures_mod.ranking_page(lambda **kw: page(cfg, preview, **kw), d["captures"], lambda kind: ranking_tabs(kind, True))
    pages["trend/index.html"] = trend_page(d, cfg, preview)
    pages["emergency/index.html"] = emergency_page(d, cfg, preview)
    pages["deaths/index.html"] = deaths_list_page(d, cfg, preview)
    pages["news/index.html"] = news_page(d, cfg, preview)
    if d["research"]:
        pages["research/index.html"] = research_mod.hub_page(lambda **kw: page(cfg, preview, **kw), d["research"], has_live=any_live, has_digest=bool(dig["weeks"]))
        for doc in d["research"]:
            pages[f"research/{doc['slug']}/index.html"] = research_mod.research_page(lambda **kw: page(cfg, preview, **kw), doc, d["research"])
    if d["muni_notices"]:
        pages["notices/index.html"] = notices_mod.notices_page(lambda **kw: page(cfg, preview, **kw), d["muni_notices"], feeds)
    if any_live:
        lv = d["lv"]
        page_fn = lambda **kw: page(cfg, preview, **kw)  # noqa: E731
        pages["live/index.html"] = live_mod.hub_page(page_fn, d, lv)
        for slug in lv["by_pref"]:
            pages[f"live/{slug}/index.html"] = live_mod.pref_live_page(page_fn, d, lv, slug, links)
            for city, rows in lv["by_pref"][slug].items():
                if live_mod.city_has_page(rows, slug, city):          # only the municipalities that are kept (indexing.city_is_thin): the others are on the prefecture page, and their old URL redirects
                    rel = f"live/{slug}/{live_mod.city_slug(slug, city)}/index.html"
                    pages[rel] = live_mod.city_page(page_fn, d, lv, slug, city, links)
        for c in lv["counts"]:
            if c["slug"] in lv["by_pref"]:         # the prefecture has a record page: the counts are a section of it (live.pref_live_page)
                continue
            pages[f"live/{c['slug']}/index.html"] = live_mod.counts_page(page_fn, d, c, lv["today"], links)
        pages["live/feed.xml"] = live_mod.feed_xml(lv, cfg)
        for slug in lv["by_pref"]:
            pages[f"live/{slug}/feed.xml"] = live_mod.feed_xml(lv, cfg, slug)
        pages["map/index.html"] = live_mod.map_page(page_fn, d, lv)
        pages["search/index.html"] = finder_mod.finder_page(page_fn, d, lv)
        pages["cite/index.html"] = cite_mod.cite_page(page_fn, d, lv, cfg, cfg["site_url"].rstrip("/"))
        pages["map/points.json"] = live_mod.points_json(lv)
        if live_mod.licensed_sources(lv):
            pages["data/index.html"] = live_mod.data_page(page_fn, d, lv, cfg["site_url"].rstrip("/"))
            pages["data/" + live_mod.CSV_NAME] = live_mod.csv_text(lv)
    for r in d["rows"]:
        pages[f"{r['slug']}/index.html"] = pref_page(d, r, cfg, preview, links)
        if has_no_bears(d, r) or indexing_mod.pref_is_thin(d, r):
            thin_pages.add(f"{r['slug']}/index.html")
    pages["season/index.html"] = season_mod.season_page(lambda **kw: page(cfg, preview, **kw), d, today or datetime.now(JST).date(), bool(d.get("lv")))
    pages["official/index.html"] = official_mod.official_page(lambda **kw: page(cfg, preview, **kw), d, d.get("lv"), links)
    pages["guide/index.html"] = guide_hub(cfg, preview)
    for g in content.GUIDES:
        pages[f"guide/{g['slug']}/index.html"] = guide_page(g, cfg, preview)
    pages["notify/index.html"] = notify_page(d, cfg, preview)
    if cfg.get("rakuten_affiliate_id"):
        pages["goods/index.html"] = goods_page(d, cfg, preview)
    mdig = digest.build_monthly(digest_sources(prefs))
    if dig["weeks"]:
        dig["fetched_date"] = d["fetched_date"]
        pages["digest/index.html"] = digest_hub(dig, cfg, preview, bool(mdig["months"]))
        for k in dig["weeks"]:
            pages[f"digest/{k}/index.html"] = digest_page(dig, k, cfg, preview, set(mdig["months"]))
        thin_pages.update(f"digest/{k}/index.html" for k in indexing_mod.thin_weeks(dig["weeks"]))
    if mdig["months"]:
        mdig["fetched_date"] = d["fetched_date"]
        pages["monthly/index.html"] = monthly_hub(mdig, cfg, preview)
        for k in mdig["months"]:
            pages[f"monthly/{k}/index.html"] = monthly_page(mdig, k, cfg, preview, dig["weeks"])
            thin_pages.add(f"monthly/{k}/index.html")          # same shape as the week pages: noindex, the hub is the page that is indexed
    pages["feed.xml"] = feed_xml(d, cfg)
    lv_ = d.get("lv")
    detail_names = [i["name"] for i in lv_["infos"].values()] if lv_ else []
    count_names = [c["name"] for c in d["live_counts"]]
    live_sources_text = ""
    if detail_names:
        live_sources_text += f"。「最新の目撃」のページは、{'・'.join(detail_names)}が公開している目撃情報(各ページに利用条件と取得日を表示)"
    if count_names:
        live_sources_text += f"。{'・'.join(count_names)}は、再利用の許可が明示されていないため、公開されている情報から件数と最新の日付" + ("を集計して載せています(複数の公開情報で一致を確認できた目撃は、場所も載せています)"
                                                         if any(c.get("records") for c in d["live_counts"]) else "だけを集計して載せています")
    pages.update(legal_pages(
        SITE, cfg, preview,
        purpose="クマの出没や人身被害に関する、環境省の公表データを、都道府県別・月別に整理して、暮らしの安全の判断に役立てていただくこと。",
        sources_label="データについて",
        sources_html=f'環境省の出没情報・人身被害件数・緊急銃猟の実施状況・死亡事故の資料(いずれも速報値)を、加工して載せています' + live_sources_text,
        update_text="環境省の公表にあわせて更新します。自治体の公開データは、週1回取得します。各ページに、公表された日付と、どの月までのデータかを表示します。",
        disclaimer_html=("<p>掲載内容は、環境省が都道府県から聞き取った速報値を加工したもので、後から修正されることがあります。出没数は、都道府県ごとに異なる方法で取りまとめられています。"
                         "正確性・完全性・最新性を保証するものではありません。身近な出没情報は、お住まいの都道府県・市町村の公式の情報をご確認ください。</p>"
                         "<p>このサイトは、環境省や自治体が公表している情報を加工して作成したもので、環境省・自治体が作成したものではありません。クマ撃退スプレーなどの商品の効果を保証するものでもありません。</p>"
                         '<p>掲載の中止のご依頼(自治体・運営者の方を含む)は、<a href="/contact/">お問い合わせ</a>の「掲載内容に関するご連絡」からお願いします。該当の掲載を、速やかに取りやめます。</p>'),
        contact_notice="クマの目撃や被害の通報は、お住まいの市町村、または警察(110番)へお願いします。このサイトでは、通報や個別の相談を受け付けていません。掲載内容(データの誤り、掲載の中止のご依頼など)は、種類を選んで、ご連絡ください。",
        input_note="",
        finish=lambda s: s))
    pages["about/index.html"] = pages["about/index.html"].replace("<h2>免責事項</h2>", about_mod.editorial_html(any_live) + "<h2>免責事項</h2>", 1)
    add_next_action(pages, cfg, d)
    add_research_links(pages, d)
    pages.update(standard_files(pages, cfg, preview, max([d["fetched_date"]] + [src["fetched_date"] for src in d.get("live_prefs", [])])))   # the newest of the ministry and the municipal sources
    pages[".htaccess"] += retired_mod.htaccess_lines(pages)
    if "404.html" in pages:      # an unknown URL answers 404 with the site's own page (not the server's), which asks not to be indexed when it is opened directly
        pages[".htaccess"] += "ErrorDocument 404 /404.html\n"
        pages["404.html"] = pages["404.html"].replace("<head>", '<head>\n<meta name="robots" content="noindex,follow">', 1)
    apply_index_policy(pages, thin_pages, preview)
    drop_ads_from_noindex(pages)            # no ad tag on a page that is not indexed (kuma-adsense-about, 2026-10-20)
    render_day = today or datetime.now(JST).date()
    if update_lastmod:
        for rel in lastmod_mod.update_static(pages, render_day):
            print(f"lastmod: the text of {rel} changed; dated {render_day.isoformat()}")
    dates, static_changed = lastmod_mod.compute(pages, d, d.get("lv"), render_day)
    pages["sitemap.xml"] = lastmod_mod.apply(pages["sitemap.xml"], dates, cfg["site_url"].rstrip("/"))
    if static_changed:      # the stored hash is out of date: these pages get today's date until `build.py --update-lastmod` is run and the file committed
        print("lastmod: static pages whose text differs from sites/kuma/lastmod_static.json: " + ", ".join(static_changed), file=sys.stderr)
    originnames_mod.scrub_all(pages)       # title・description・h1 から情報元の名前を外す(2026-11-23)。更新日の計算のあと
    sourcetext_mod.scrub_all(pages)        # 本文・表に残る『環境省の表』型の出どころを一般的な言い方に(2026-11-23。ライセンス表記は残す)
    rakuten_widget_mod.add_all(pages)      # 楽天モーションウィジェット(オーナー指示 2026-11-22)。更新日の計算のあとに入れる(広告の有無で『文章が変わった』扱いにしない)
    pages.update(asset_pages(HERE / "assets"))
    write_pages(pages, out)
    return sorted(pages)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", action="store_true")
    ap.add_argument("--update-lastmod", action="store_true", help="store the hashes and today's date of the static pages whose text changed (sites/kuma/lastmod_static.json)")
    ap.add_argument("--out", default=str(HERE / "dist"))
    ap.add_argument("--data", default=str(ROOT / "data"), help="folder with the collected data/*.json (default: the repository's data/)")
    args = ap.parse_args()
    data = Path(args.data)
    cfg = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
    raw = json.loads((data / "env_kuma.json").read_text(encoding="utf-8"))
    prefs = {k: json.loads((data / f"{k}_kuma.json").read_text(encoding="utf-8"))
             for k in live_mod.LIVE_SOURCES if (data / f"{k}_kuma.json").exists()}
    feeds_file = data / "muni_feeds.json"
    feeds = json.loads(feeds_file.read_text(encoding="utf-8")) if feeds_file.exists() else None
    cap_file = data / "env_capture_kuma.json"
    captures = json.loads(cap_file.read_text(encoding="utf-8")) if cap_file.exists() else None
    snap_file = data / "kuma_digest_snapshot.json"
    snapshot = json.loads(snap_file.read_text(encoding="utf-8")) if snap_file.exists() else None
    links_file = HERE / "links.json"
    links = json.loads(links_file.read_text(encoding="utf-8")) if links_file.exists() else {}
    try:
        files = render_site(raw, cfg, Path(args.out), release=args.release, links=links, prefs=prefs, captures=captures, update_lastmod=args.update_lastmod, feeds=feeds,
                            research=research_mod.load(), snapshot=snapshot)
    except BuildError as e:
        sys.exit(str(e))
    print(f"built {len(files)} files into {args.out}")


if __name__ == "__main__":
    main()
