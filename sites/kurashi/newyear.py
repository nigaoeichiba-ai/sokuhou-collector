"""What /nenmatsu-nenshi/ says while the offices are closed and on the first working day (2026-12-29 to 2027-01-04).

Before 12/29 people search for "when do they close"; from 12/29 they search for "when do they open again" (Search Console, 2026-12).  hooks.prepare() calls
apply() with the build day, so the daily rebuild switches the page by itself and switches it back on 1/5.  The dates belong to this one New Year: next season
needs its own (the tests fail if the window is moved without them).
"""
from __future__ import annotations

import copy
from datetime import date

PATH = "/nenmatsu-nenshi/"
START, END = date(2026, 12, 29), date(2027, 1, 4)

TITLE = "市役所 年明けいつから?国の役所は2027年1月4日(月)から"
H1 = "市役所 年明けいつから。国の役所は1月4日(月)から、市役所は条例で決まる"
KEYWORD = "市役所 年明けいつから"
DESCRIPTION = ("2027年の年明け、国の役所の窓口は1月4日(月)から開きます。市役所・区役所・町村役場が開く日は、自治体の条例で決まります。"
               "税務署、年金事務所、法務局、銀行の年始の日程を、1つの表にまとめました。")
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


def apply(pages: list[dict], today: date) -> list[dict]:
    if not active(today):
        return pages
    by_path = {p["path"]: p for p in pages}
    if PATH not in by_path or BOOKS_FROM[0] not in by_path:      # a caller that prepares a few pages only (tests)
        return pages
    p = by_path[PATH]
    p.update(title=TITLE, h1=H1, primary_kw=KEYWORD, description=DESCRIPTION, answer=ANSWER, updated=START.isoformat())
    kept = [s for s in p["sections"] if s.get("h2") not in ENDED and s.get("h2") != CARD_AD]
    # the books section is taken from the filing page as it is: its affiliate links are not rebuilt here
    books = copy.deepcopy(next(s for s in by_path[BOOKS_FROM[0]]["sections"] if s.get("h2") == BOOKS_FROM[1]))
    books["h2"] = "還付申告と確定申告の準備を始めるなら"
    books["paras"] = ["還付申告は、1月1日から出せます。年始の休みのうちに準備するなら、書き方の本は検索ページから探せます。"]
    p["sections"] = [copy.deepcopy(SECTION)] + kept + [books]
    if "/" in by_path:          # the top shows the newest update day of the pages
        by_path["/"]["updated"] = max(by_path["/"].get("updated", ""), START.isoformat())
    return pages
