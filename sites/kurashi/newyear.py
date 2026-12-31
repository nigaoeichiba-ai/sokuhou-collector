"""What /nenmatsu-nenshi/ says from 2026-12-29 on: the reopening page to 2027-01-04, then the page for the end of 2027 (from 2027-01-05).

Before 12/29 people search for "when do they close"; from 12/29 they search for "when do they open again" (Search Console, 2026-12).  hooks.prepare() calls
apply() with the build day, so the daily rebuild switches the page by itself.  content/ keeps the 2026 page: from 1/5 the built page is the 2027 one
below, which uses only standing rules and computed weekdays (no date that an office or a company has yet to announce, and no Mynaportal notice because it
does not send the reader there).  It needs its successor before 2027-12-29, when people start to search for the reopening day again.
"""
from __future__ import annotations

import copy
from datetime import date, timedelta

PATH = "/nenmatsu-nenshi/"
START, END = date(2026, 12, 29), date(2027, 1, 4)
NEXT_FROM = date(2027, 1, 5)
WD = "月火水木金土日"

TITLE = "市役所の年末年始休み、年明けいつから?国の役所は1月4日(月)から"
H1 = "市役所の年末年始休み、年明けいつから?国の役所は1月4日(月)から。市役所・役場が開く日は条例で決まります"
KEYWORD = "市役所の年末年始休み"
DESCRIPTION = ("市役所の年末年始休みが明けて、窓口が開くのはいつでしょうか。国の役所は2027年1月4日(月)から開きます。"
               "市役所・区役所・町村役場が開く日は自治体の条例で決まります。税務署、年金事務所、法務局、銀行の年始の日程も表にまとめました。")
ANSWER = "国の役所は2027年1月4日(月)から開きます。市役所・町村役場が開く日は条例で決まるので、お住まいの自治体の案内で確認してください。"

# sections about what had to be done before the holidays: over by 12/29
ENDED = ("12月28日までに済ませること", "12月の窓口が開く日数")
CARD_AD = "年賀状の準備をネットで済ませるなら【PR】"
BOOKS_FROM = ("/kakutei-shinkoku/", "確定申告の本を探すなら")

SECTION = {
    "h2": "1月4日(月)の窓口とサービス",
    "paras": ["12月29日から1月3日までは、国の役所の休日です。1月4日は月曜日で、国の役所はこの日から開きます。年末年始の休みが明けた最初の平日なので、窓口で待つ時間も見込んで出かけます。"],
    "table": {
        "caption": "2027年の年始の窓口とサービス",
        "cols": ["窓口・サービス", "年始の扱い", "ひとこと"],
        "rows": [
            ["税務署", "1月4日(月)から開庁", "還付申告は1月1日から出せる"],
            ["年金事務所", "1月4日(月)から", "平日の受付は午前8時30分から午後5時15分。週の最初の開所日は、午後7時まで相談の時間延長がある"],
            ["法務局", "1月4日(月)から", "窓口の時間は、行き先の法務局の案内で確認する"],
            ["市役所・区役所・町村役場", "自治体の条例で決まる", "1月4日から開く日付かどうかを、お住まいの自治体の案内で確認する"],
            ["銀行", "12月31日から1月3日が休日", "1月4日は法令上の休日ではない。店舗の営業は銀行の案内で確認する"],
            ["年賀郵便", "元日と1月3日に配達", "郵便局の窓口の時間は局ごとに違う"],
        ],
    },
}


def active(today: date) -> bool:
    return START <= today <= END


# ---------------------------------------------------------------- the page for the end of 2027
NEXT_TITLE = "市役所の年末年始休み2027-2028｜役所は年末いつまで？28日が多い"
NEXT_HOLIDAY_FROM, NEXT_HOLIDAY_TO = date(2027, 12, 29), date(2028, 1, 3)
NEXT_LAST, NEXT_OPEN = date(2027, 12, 28), date(2028, 1, 4)


def md(x: date) -> str:
    return f"{x.month}月{x.day}日({WD[x.weekday()]})"


def _closed(x: date, first_eve: int) -> bool:
    """weekend, New Year's Day, or the year-end holiday (first_eve: 29 for the national offices, 31 for the banks)"""
    return x.weekday() >= 5 or (x.month == 12 and x.day >= first_eve) or (x.month == 1 and x.day <= 3)


def _days(a: date, b: date) -> list[date]:
    return [a + timedelta(days=i) for i in range((b - a).days + 1)]


def _next_sections(old: list[dict], books: dict) -> list[dict]:
    keep = {s["h2"]: copy.deepcopy(s) for s in old if s.get("h2")}
    first = keep["市役所・区役所・町村役場の年末年始の休み・正月休みはいつからいつまで"]
    daily = keep["日ごとの休みと営業"]
    family = keep["出生・死亡の届出は休日でも出せるか"]
    daily["table"]["caption"] = "2027年12月25日〜2028年1月5日の国の行政機関と銀行(曜日から計算)"
    daily["table"]["rows"] = [[md(x), "休み" if _closed(x, 29) else "開庁", "休み" if _closed(x, 31) else "営業"]
                              for x in _days(date(2027, 12, 25), date(2028, 1, 5))]
    open_days = sum(not _closed(x, 29) for x in _days(date(2027, 12, 1), NEXT_LAST))
    gap = len(_days(NEXT_HOLIDAY_FROM, NEXT_HOLIDAY_TO))
    windows = {
        "h2": "年末の窓口とサービスの一覧(2027年末)",
        "paras": [f"2027年末の国の窓口は、{md(NEXT_LAST)}が年内の最後の日で、次に開くのは2028年{md(NEXT_OPEN)}です。行き先ごとの休みは、次の表で引けます。"],
        "table": {
            "caption": "年末年始の窓口とサービス(2027年12月〜2028年1月)",
            "cols": ["窓口・サービス", "年末年始の扱い", "年内の最後の日・閉まっている間の方法"],
            "rows": [
                ["税務署", "土曜・日曜・祝日と、12月29日から1月3日は閉庁", f"窓口は{md(NEXT_LAST)}まで。閉庁中も、時間外収受箱への投函や、郵便・信書便での送付ができる"],
                ["年金事務所", "土曜・日曜・祝日と、12月29日から1月3日は休業", f"窓口は{md(NEXT_LAST)}まで(平日の受付は午前8時30分から午後5時15分)"],
                ["法務局", "国の行政機関で、12月29日から1月3日は休み", f"窓口は{md(NEXT_LAST)}まで"],
                ["市役所・区役所・町村役場", "12月29日から1月3日の自治体が多い(条例で決まる)", "住んでいる自治体の年末年始の案内で確認する"],
                ["銀行", "12月31日から1月3日は休日", f"法令上は{md(date(2027, 12, 30))}が年内の最後の営業日。店舗の営業は銀行の案内で確認する"],
                ["コンビニの証明書交付", "毎日6時30分から23時まで(市区町村で時間が違うことがある)", "年末年始に使えるかは、市区町村の案内で確認する"],
            ],
            "note": "表にない窓口の年末年始の時間は、行き先の案内で確認してください。",
        },
    }
    count = {
        "h2": "12月の窓口が開く日数",
        "paras": [f"2027年12月1日から28日までのうち、国の窓口が開く平日は{open_days}日です。12月には祝日がありません。",
                  f"{md(NEXT_LAST)}を過ぎると、次に開くのは{md(NEXT_OPEN)}で、間に{gap}日の休みがはさまります。年内に済ませたい書類があるなら、12月に入ってすぐ窓口の予定を決めます。"],
    }
    meanwhile = {
        "h2": "窓口が閉まっている間に出せるもの",
        "paras": ["確定申告は、国税庁の確定申告書等作成コーナーで入力して作れます。年末年始はe-Taxが止まる期間があるので、送信できる時間は国税庁の案内で確認してください。還付申告は翌年の1月1日から出せます。",
                  "税務署へ郵便で送る、時間外収受箱に入れるといった方法は、閉庁中も使えます。ほかの窓口の郵送の受け付けは、提出先の案内で確認してください。",
                  "郵便の配達日と郵便局の窓口の営業は、役所の休みとは別に決まります。年末が近づいたら、郵便局の案内で確認してください。"],
    }
    back = {
        "h2": "窓口で出す手続きの逆算",
        "paras": [f"役所の窓口に行く手続きは、{md(NEXT_LAST)}までか、2028年{md(NEXT_OPEN)}以降です。年内に済ませたいものは、12月28日が実質の最終日になります。",
                  "郵送した書類が閉庁中に届いた場合、処理は年明けになることがあります。期限のある書類は、必着か消印有効かを提出先の案内で確かめてから送ります。",
                  f"銀行の窓口で現金や新札を用意するなら、{md(date(2027, 12, 30))}までに済ませます。"],
    }
    books["h2"] = "還付申告と確定申告の準備を始めるなら"
    books["paras"] = ["還付申告は、翌年の1月1日から出せます。書き方の本は、検索ページから探せます。"]
    return [first, windows, daily, count, meanwhile, back, family, books]


def _next_page(p: dict, books: dict) -> None:
    span = f"2027年{md(NEXT_HOLIDAY_FROM)}から2028年{md(NEXT_HOLIDAY_TO)}"
    p.update(title=NEXT_TITLE,
             description=(f"市役所・区役所・町村役場の年末年始の休みは条例で決まります。{span}まで休みの自治体が多く、"
                          f"その場合、年内の窓口は{md(NEXT_LAST)}まで、年明けは{md(NEXT_OPEN)}からです。"),
             answer=(f"市役所・町村役場は{md(NEXT_HOLIDAY_FROM)}から{md(NEXT_HOLIDAY_TO)}が休みの自治体が多く、"
                     f"その場合は年内が{md(NEXT_LAST)}まで、年明けは{md(NEXT_OPEN)}からです。"),
             updated=NEXT_FROM.isoformat(), sections=_next_sections(p["sections"], books))


def next_faq() -> list[dict]:
    """the three questions of the guide that carry the year"""
    last, start, end, open_ = md(NEXT_LAST), md(NEXT_HOLIDAY_FROM), md(NEXT_HOLIDAY_TO), md(NEXT_OPEN)
    return [
        {"question": "市役所は年内いつまで開いていますか？",
         "answer": f"2027年は、年内の窓口が{last}までの自治体が多いです。{start}から2028年{end}まで休みの場合、年明けの窓口は{open_}からです。年末年始の休みは自治体の条例で決まります。"},
        {"question": "市役所の正月休みはいつからいつまでですか？",
         "answer": f"いわゆる正月休みは年末年始の休みに含まれます。2027年{start}から2028年{end}までを休みとする市役所・区役所・町村役場が多いです。日付は各市区町村の条例で決まります。"},
        {"question": "市役所は年明けいつから開きますか？",
         "answer": f"2028年の年明けに窓口が開くのは、{open_}からの市役所・区役所・町村役場が多いです。休みの日付は各市区町村の条例で決まります。なお、出生届・死亡届などの戸籍の届出は、閉庁中も宿直室などで預かる自治体があります。"},
    ]


def apply_guide(guides: dict, today: date) -> None:
    """the FAQ of the page's guide follows the page (guides: shell.load_guides())"""
    if today < NEXT_FROM:
        return
    for g in guides.values():
        if g.get("path") == PATH:
            new = {f["question"]: f for f in next_faq()}
            g["faq"] = [new.pop(f["question"], f) for f in g.get("faq", [])]
            assert not new, ("the questions of the guide changed: update sites/kurashi/newyear.py", list(new))


def apply(pages: list[dict], today: date) -> list[dict]:
    if not (active(today) or today >= NEXT_FROM):
        return pages
    by_path = {p["path"]: p for p in pages}
    if PATH not in by_path or BOOKS_FROM[0] not in by_path:      # a caller that prepares a few pages only (tests)
        return pages
    p = by_path[PATH]
    # the books section is taken from the filing page as it is: its affiliate links are not rebuilt here
    books = copy.deepcopy(next(s for s in by_path[BOOKS_FROM[0]]["sections"] if s.get("h2") == BOOKS_FROM[1]))
    if "/" in by_path:          # the top shows the newest update day of the pages
        by_path["/"]["updated"] = max(by_path["/"].get("updated", ""), (NEXT_FROM if today >= NEXT_FROM else START).isoformat())
    if today >= NEXT_FROM:
        _next_page(p, books)
        return pages
    p.update(title=TITLE, h1=H1, primary_kw=KEYWORD, description=DESCRIPTION, answer=ANSWER, updated=START.isoformat())
    kept = [s for s in p["sections"] if s.get("h2") not in ENDED and s.get("h2") != CARD_AD]
    books["h2"] = "還付申告と確定申告の準備を始めるなら"
    books["paras"] = ["還付申告は、1月1日から出せます。年始の休みのうちに準備するなら、書き方の本は検索ページから探せます。"]
    p["sections"] = [copy.deepcopy(SECTION)] + kept + [books]
    return pages
