"""The schedule data and the calendars of sale-calendar.com (2026-11-12): every mall in one monthly calendar, and one calendar per mall.

Four kinds of entries, always told apart by a word, a symbol and a style (never by colour alone):
  confirmed  (確定)       a date the organiser published, or that two independent reports agree on.  From gen/facts.py (read on the organiser's page) plus the entries of EXTRA_CONFIRMED.
  expected   (例年の予想)  not announced yet, but held every year.  Each carries the dates of the past years it rests on (basis).  A year seen only once is not listed.
  regular    (毎月の定例)  the days that come every month (5と0のつく日, ワンダフルデー, ...), and the dated days of a campaign the mall lists by date.
  notice     (発表予定日)  the day the organiser said it will publish the details.
Only dates, names and conditions in a sentence.  No product, no price, no commission.  The words "ごろ" and "予想" are used for every entry that is not confirmed.

How it is drawn: the month grid and the list of months are written into the page (so the page reads without a script); sites/kaidoki/redesign/static/scripts/calendar.js moves the grid
from month to month, filters by mall and kind, and writes "開催中" / "あとN日" from the visitor's own clock (never from the build time).
"""
from __future__ import annotations

import re

import os

import html
import json
from datetime import date, datetime, timedelta, timezone
from html import escape

from sites.kaidoki.gen.common import CHECKED, REVERIFIED, hm, ev_span
from sites.kaidoki.redesign import affiliate as AFF

WD = "月火水木金土日"
MIN_YM, MAX_YM = "2026-01", "2027-12"          # the months the calendar can show
REGULAR_FROM = date(2026, 11, 1)                 # a monthly day is listed from this month on (the older months show announced sales only)
REGULAR_TO = date(2027, 6, 30)                   # ... and up to this day (a campaign's rules can change; the page says so)
VERIFIED = REVERIFIED                             # the day the entries below were read again (gen/common.py: one value for the top page, the tiles and the calendars)

MALLS = {"rakuten": ("楽天市場", "楽"), "amazon": ("Amazon", "A"), "yahoo": ("Yahoo!ショッピング", "Y")}      # the three malls: each has its own calendar page
SEGMENTS = {"mall": "大型モール", "ec": "そのほか大手EC", "brand": "ブランド直販EC", "store": "実店舗の企画", "web": "WEBサービス"}
# every shop the calendar lists: id -> (name, one letter for the grid, segment).  A shop is listed only when a sale of it is confirmed (the malls: or expected).
ENT = {"japanet": ("ジャパネット", "ジ", "ec"), "cio": ("CIO", "C", "brand"), "xreal": ("XREAL", "X", "brand"), "huawei": ("HUAWEI", "H", "brand"), "rakuten": ("楽天市場", "楽", "mall"), "amazon": ("Amazon", "A", "mall"), "yahoo": ("Yahoo!ショッピング", "Y", "mall"),
       "ikea": ("IKEA", "イ", "brand"), "pckoubou": ("パソコン工房", "工", "ec"), "dell": ("デル", "デ", "brand"), "onamae": ("お名前.com", "名", "web"), "aoyama": ("洋服の青山", "青", "brand"),
       "yamada": ("ヤマダウェブコム", "ヤ", "ec"), "nitori": ("ニトリ", "ニ", "brand"), "dyson": ("ダイソン", "ダ", "brand"), "playstation": ("PlayStation公式", "P", "brand"),
       "sonystore": ("ソニーストア", "ソ", "brand"), "xserver": ("エックスサーバー", "X", "web"), "xdomain": ("XServerドメイン", "ド", "web"),
       "google": ("Googleストア", "G", "brand"), "asus": ("ASUS Store", "エ", "brand"), "lg": ("LG", "L", "brand"), "sharp": ("シャープ COCORO STORE", "シ", "brand"),
       "panasonic": ("パナソニック", "パ", "brand"), "nec": ("NEC", "N", "brand"), "uniqlo": ("ユニクロ", "ユ", "brand"), "zozo": ("ZOZOTOWN", "Z", "ec"), "hands": ("ハンズ", "ハ", "ec"), "nojima": ("ノジマ", "ノ", "ec"), "edion": ("エディオン", "エ", "ec"), "joshin": ("Joshin web", "ジ", "ec"), "toshiba": ("東芝ライフスタイル", "東", "brand"), "aqua": ("AQUA", "ア", "brand"), "regza": ("TVS REGZA", "レ", "brand"), "aoki": ("AOKI", "青", "brand"), "tcl": ("TCL", "T", "brand"), "expedia": ("エクスペディア", "旅", "web"), "yodobashi": ("ヨドバシ.com", "橋", "ec"), "bic": ("ビックカメラ", "ビ", "ec"), "gu": ("GU", "U", "brand"), "yokado": ("イトーヨーカドー", "ヨ", "ec"), "donki": ("ドン・キホーテ", "ド", "ec"), "seiyu": ("西友", "西", "ec"), "aeon": ("イオン", "イ", "ec"), "nikon": ("ニコン", "コ", "brand"), "hisense": ("ハイセンス", "海", "brand"), "haier": ("ハイアール", "ハ", "brand"), "brother": ("ブラザー", "ブ", "brand"), "canon": ("キヤノン", "キ", "brand"), "fujifilm": ("富士フイルム", "富", "brand"),
       "stardomain": ("スタードメイン", "ス", "web"), "nta": ("日本旅行", "日", "web"), "jalan": ("じゃらんnet", "ら", "web"), "dhc": ("DHC公式オンラインショップ", "D", "brand"), "lenovo": ("Lenovo公式オンラインストア", "ボ", "brand"), "orbis": ("オルビス", "オ", "brand"),
       "yogibo": ("Yogibo", "ぎ", "brand"), "gap": ("Gap", "ギ", "brand"), "zoff": ("Zoff", "ゾ", "brand"), "welcia": ("ウエルシアグループ", "ウ", "store"), "tsuruha": ("ツルハグループ", "ツ", "store"),
       "greenbeans": ("グリーンビーンズ", "緑", "ec"), "shiseido": ("資生堂オンラインストア", "資", "brand"), "kojima": ("コジマ", "こ", "ec"), "toysrus": ("トイザらス", "ト", "ec"),
       "his": ("HIS", "H", "web"), "jtb": ("JTB", "J", "web"), "rtravel": ("楽天トラベル", "ト", "web"), "disney": ("ディズニーストア", "デ", "ec"), "qoo10": ("Qoo10", "Q", "ec"), "kao": ("花王", "花", "brand"), "colorfulbox": ("ColorfulBox", "カ", "web"),
       "kaldi": ("カルディコーヒーファーム", "カ", "brand"), "refa": ("ReFa", "R", "brand"), "pokecen": ("ポケモンセンターオンライン", "ポ", "brand"), "puma": ("PUMA", "P", "brand"),
       "xiaomi": ("Xiaomi", "X", "brand"), "buyma": ("BUYMA", "B", "ec"), "depaco": ("DEPACO(大丸松坂屋)", "D", "ec"), "loft": ("ロフト", "ロ", "ec"), "anamall": ("ANA Mall", "A", "ec"),
       "omsystem": ("OM SYSTEM", "O", "brand"), "jins": ("JINS", "J", "brand"), "owndays": ("OWNDAYS", "眼", "brand"), "mistore": ("三越伊勢丹オンラインストア", "三", "ec"), "takashimaya": ("高島屋オンラインストア", "高", "ec"), "akachan": ("アカチャンホンポ", "赤", "ec"),
       "mitsuioutlet": ("三井アウトレットパーク", "井", "store"), "lalaport": ("ららぽーと", "ら", "store"), "premiumoutlets": ("プレミアム・アウトレット", "プ", "store"), "muumuu": ("ムームードメイン", "ム", "web"),
       "dospara": ("ドスパラ", "ス", "ec"), "mouse": ("マウスコンピューター", "マ", "brand"), "hp": ("日本HP", "H", "brand"), "anker": ("Anker", "ア", "brand"), "ksdenki": ("ケーズデンキオンラインショップ", "ケ", "ec"),
       "au": ("au", "a", "ec"), "newyorker": ("NEWYORKER", "N", "brand"), "squareenix": ("スクウェア・エニックス", "ス", "brand"), "capcom": ("カプコン", "カ", "brand"), "sega": ("セガ・アトラス", "セ", "brand"), "bandainamco": ("バンダイナムコエンターテインメント", "バ", "brand"), "lowya": ("LOWYA", "ロ", "brand"), "atcosme": ("@cosme", "コ", "ec"), "dji": ("DJI", "D", "brand"), "kayanoya": ("茅乃舎", "茅", "brand"), "balmuda": ("バルミューダ", "バ", "brand"), "apita": ("アピタ・ピアゴ", "ア", "store"), "seven": ("セブン-イレブン", "7", "store"), "famima": ("ファミリーマート", "フ", "store"), "dennys": ("デニーズ", "デ", "store"), "abcmart": ("ABC-MART", "A", "brand"), "microsoft": ("Microsoft Store", "M", "brand"), "samsung": ("Samsung", "サ", "brand"), "fmv": ("FMV Store", "F", "brand"), "nintendo": ("Nintendo Store", "任", "brand"), "yoshinoya": ("吉野家", "吉", "store"), "gindako": ("築地銀だこ", "銀", "store"), "decencia": ("ディセンシア", "デ", "brand"), "iittala": ("イッタラ・アラビア公式オンライン", "イ", "brand"), "levis": ("リーバイス", "L", "brand"), "jbl": ("JBL", "J", "brand"), "minisforum": ("MINISFORUM", "M", "brand"), "tfal": ("ティファール", "テ", "brand"), "wacoal": ("ワコールウェブストア", "ワ", "brand"), "xprice": ("XPRICE", "X", "ec"), "global": ("GLOBAL(吉田金属工業)", "包", "brand"), "kinokuniya": ("紀伊國屋書店", "紀", "ec"), "ark": ("アーク", "ア", "ec"), "yamaha": ("ヤマハ", "ヤ", "brand"), "rmobile": ("楽天モバイル", "モ", "ec"), "geo": ("ゲオ", "ゲ", "store"), "aladdin": ("アラジン", "ラ", "brand"), "motorola": ("モトローラ公式ストア", "モ", "brand"), "msi": ("MSI", "M", "brand"), "frontier": ("FRONTIER", "F", "ec"), "nell": ("NELL", "N", "brand"), "mtg": ("MTG ONLINESHOP", "M", "brand"), "xppen": ("XPPen", "X", "brand"), "steam": ("Steam", "S", "ec"), "odakyu": ("小田急百貨店", "小", "ec"), "mos": ("モスバーガー", "モ", "store"), "dynabook": ("Dynabook Direct", "ダ", "brand"), "maarket": ("MAARKET", "M", "ec"), "mitsui": ("三井アウトレットパーク", "三", "store"), "prince": ("軽井沢・プリンスショッピングプラザ", "プ", "store"), "suneast": ("SUNEAST", "S", "brand"), "musin": ("MUSIN", "M", "brand"), "tedukuri": ("手づくりタウン", "手", "ec"), "yudetaro": ("ゆで太郎", "ゆ", "store"), "dreame": ("Dreame", "D", "brand"), "shokz": ("Shokz", "S", "brand"), "komeri": ("コメリ", "コ", "ec"), "doutor": ("ドトール", "ド", "store"), "sekikagu": ("関家具", "関", "ec"), "otsuka": ("大塚家具", "大", "store"), "cosmekitchen": ("コスメキッチン", "キ", "ec"), "hamazushi": ("はま寿司", "は", "store"), "sharkninja": ("SharkNinja", "S", "brand"), "yaman": ("ヤーマン", "ヤ", "brand"), "sbonline": ("ソフトバンクオンラインショップ", "ソ", "ec"), "iijmio": ("IIJmio", "I", "web"), "zagzag": ("ザグザグ", "ザ", "store"), "newt": ("NEWT", "N", "web"), "denon": ("デノン", "デ", "brand"), "marantz": ("マランツ", "マ", "brand"), "impress": ("インプレス", "イ", "brand"), "ginzasix": ("GINZA SIX", "G", "store"), "parco": ("パルコ", "パ", "store"), "roppongihills": ("六本木ヒルズ", "六", "store"), "manabe": ("マナベインテリアハーツ", "マ", "ec"), "crastina": ("クラスティーナ", "ク", "ec"), "ninben": ("にんべん", "に", "store"), "hayakawa": ("早川書房", "早", "ec"), "kastking": ("KastKing", "K", "brand"), "takaq": ("タカキュー", "タ", "brand"), "kuvings": ("Kuvings", "K", "brand"), "broccoli": ("ブロッコリー", "ブ", "brand"), "pikii": ("Pikii", "P", "brand"), "lion": ("ライオン", "ラ", "brand"), "tsukumo": ("ツクモ", "ツ", "ec"), "tiger": ("タイガー魔法瓶", "タ", "brand"), "beelicious": ("Beelicious", "B", "brand")}
ENT.update({"apple": ("Apple", "A", "brand"), "bookoff": ("ブックオフ", "ブ", "store"), "snowpeak": ("スノーピーク", "ス", "brand"), "midtown": ("東京ミッドタウン", "東", "store"), "olympic": ("Olympic", "O", "store"),
            "docomo": ("ドコモオンラインショップ", "ド", "ec"), "switchbot": ("SwitchBot", "S", "brand"), "muji": ("無印良品", "無", "brand"), "ecoflow": ("EcoFlow", "E", "brand"), "bluetti": ("BLUETTI", "B", "brand"), "hamster": ("ハムスター", "ハ", "brand"),
            "hattendo": ("八天堂", "八", "ec"), "ohsho": ("大阪王将", "王", "ec"), "attenir": ("アテニア", "ア", "brand"), "gundambase": ("ガンダムベース", "ガ", "store"), "scramble": ("渋谷スクランブルスクエア", "渋", "store"), "laforet": ("ラフォーレ原宿", "ラ", "store"), "plst": ("PLST", "P", "brand"), "jackery": ("Jackery", "J", "brand"), "ymobile": ("ワイモバイル", "Y", "ec"), "aeonmall": ("イオンモール", "イ", "store")})
ENT.update({"sukiya": ("すき家", "す", "store"), "zojirushi": ("象印ダイレクト", "象", "brand"), "vaio": ("VAIOストア", "V", "brand"), "pcseven": ("パソコンショップSEVEN", "S", "brand"), "nishikawa": ("西川ストア", "西", "brand"),
            "wego": ("WEGO", "W", "brand"), "airtrip": ("エアトリ", "ア", "web"), "knt": ("近畿日本ツーリスト", "近", "web"), "ikyu": ("一休.com", "一", "web")})
ENT.update({"daimaru": ("大丸・松坂屋", "丸", "store"), "sogo": ("そごう・西武", "西", "store"), "hankyu": ("阪急・阪神百貨店", "阪", "store"), "marui": ("マルイ・モディ", "丸", "store"), "lazona": ("ラゾーナ川崎プラザ", "ラ", "store"),
            "cocoon": ("コクーンシティ", "コ", "store"), "odaiba": ("お台場の商業施設", "台", "store"), "terracemall": ("テラスモール湘南", "テ", "store"), "lumine": ("ルミネ・ニュウマン", "ル", "store"), "kfc": ("ケンタッキーフライドチキン", "ケ", "store"), "thirtyone": ("サーティワン", "サ", "store")})
ENT.update({"aupaymarket": ("au PAY マーケット", "a", "ec"), "sourcenext": ("ソースネクスト", "ソ", "ec"), "ariake": ("有明ガーデン", "有", "store"), "shimamura": ("しまむら", "し", "store"), "nothing": ("Nothing", "N", "brand")})
AFF.ENT_NAME.update({k: v[0] for k, v in ENT.items()})
MALL_OF = {"楽天": "rakuten", "Amazon": "amazon", "Yahoo!ショッピング": "yahoo"}
MALL_PAGE = {"rakuten": "/rakuten/", "amazon": "/amazon/sale-calendar/", "yahoo": "/yahoo/"}
CAL_PATH = {"rakuten": "/calendar/rakuten/", "amazon": "/calendar/amazon/", "yahoo": "/calendar/yahoo/"}
KINDS = {"confirmed": ("確定", "●", "主催者が発表した日程です。"),
         "expected": ("例年の予想", "◇", "まだ発表がありません。毎年開かれているので、過去の日付をもとに「ごろ」で示しています。"),
         "regular": ("毎月の定例", "↻", "毎月決まった日に開かれる企画です。"),
         "notice": ("発表予定日", "▲", "主催者が、詳細を公表すると案内した日です。")}
GROUP_PAGE = {"rthanks": "/rakuten/", "rsup": "/rakuten/super-sale/", "rmar": "/rakuten/marathon/", "rbf": "/rakuten/black-friday/", "rhat": "/rakuten/hatsuuri/",
              "apd": "/amazon/prime-day/", "apde": "/amazon/prime-day-early/", "akan": "/amazon/prime-appreciation/", "akane": "/amazon/prime-appreciation/",
              "abf": "/amazon/black-friday/", "abfe": "/amazon/black-friday/", "ashin": "/amazon/sale-calendar/", "ahat": "/amazon/sale-calendar/",
              "ypp": "/yahoo/", "ybaku": "/yahoo/", "ybf": "/yahoo/"}

SRC_OFFICIAL = "主催者の公式発表"
SRC_PAGE = "公式ページの表示"
SRC_PRESS = "報道・解説記事(2件以上が一致)"


def d(x) -> date:
    return x if isinstance(x, date) else date.fromisoformat(x)


def jpd(x, year=False) -> str:
    x = d(x)
    return (f"{x.year}年" if year else "") + f"{x.month}月{x.day}日({WD[x.weekday()]})"


def _t(t: str) -> str:
    return hm(t) if t else ""


def start_hm(it: dict) -> str:
    """The hour a dated sale starts on its first day as 'HH:MM', read from the words shown ('2026年12月4日(金)20時から…' -> '20:00'); '' when no start hour is written or only the end day is known (then the day alone decides)."""
    if it.get("kind") != "confirmed" or end_only(it):
        return ""
    m = re.match(r"[^から]*?(\d{1,2})時(?:(\d{1,2})分)?から", it.get("when") or "")
    if not m or int(m.group(1)) > 23 or not m.group(0).strip() or "まで" in m.group(0):
        return ""
    return f"{int(m.group(1)):02d}:{int(m.group(2) or 0):02d}"


def end_hm(it: dict) -> str:
    """The hour a dated sale ends on its last day as 'HH:MM', read from the words shown ('…1時59分まで' -> '01:59'); '' when no hour is written (then the day alone decides)."""
    if it.get("kind") not in ("confirmed", "notice"):
        return ""
    found = re.findall(r"(\d{1,2})時(?:(\d{1,2})分)?まで", it.get("when") or "")
    if not found or int(found[-1][0]) > 23:
        return ""
    return f"{int(found[-1][0]):02d}:{int(found[-1][1] or 0):02d}"


def now_hm() -> str | None:
    """The hour of the build (JST); None when only KAIDOKI_TODAY is set (tests)."""
    v = os.environ.get("KAIDOKI_NOW")
    if v:
        return datetime.fromisoformat(v).strftime("%H:%M")
    if os.environ.get("KAIDOKI_TODAY"):
        return None
    return datetime.now(timezone(timedelta(hours=9))).strftime("%H:%M")


def over(it: dict, today: date) -> bool:
    """The sale has ended: its last day is past, or today is its last day and the hour written for the end is past."""
    last = d(it.get("e") or it["s"])
    if last != today:
        return last < today
    et, now = end_hm(it), now_hm()
    return bool(et and now and now > et)


def ev_item(ev: dict) -> dict:
    mall = MALL_OF[ev["mall"]]
    return {"id": ev["id"], "kind": "confirmed", "mall": mall, "title": ev["name"], "s": ev["start"], "e": ev["end"], "when": ev_span(ev), "note": ev.get("note", ""),
            "basis": [], "src": SRC_OFFICIAL if ev.get("read") != "summary" else SRC_PAGE, "checked": ev.get("checked", REVERIFIED), "announce": "", "href": GROUP_PAGE[ev["group"]]}


def C(id, mall, title, s, e, when, href, note="", src=SRC_PAGE, checked=VERIFIED):
    return {"id": id, "kind": "confirmed", "mall": mall, "title": title, "s": s, "e": e, "when": when, "note": note, "basis": [], "src": src, "checked": checked, "announce": "", "href": href}


def X(id, mall, title, when, href, basis, src=SRC_PRESS, s=None, e=None, month=None, note="", announce=""):
    """An expected entry: a day marker (s) with the words "ごろ", or a month only (month 'YYYY-MM') when the day moves from year to year."""
    return {"id": id, "kind": "expected", "mall": mall, "title": title, "s": s, "e": e or s, "mo": month, "when": when, "note": note, "basis": basis, "src": src,
            "checked": VERIFIED, "announce": announce, "href": href}


def N(id, mall, title, day, when, href, src, note=""):
    return {"id": id, "kind": "notice", "mall": mall, "title": title, "s": day, "e": day, "when": when, "note": note, "basis": [], "src": src, "checked": VERIFIED, "announce": "", "href": href}


def R(id, mall, title, rule, href, note, src, days=None, pattern=None, skip=(), checked=VERIFIED):
    """A regular entry: pattern = the days of the month (1, 5, 15 ...), or days = the dated days the mall lists."""
    return {"id": id, "kind": "regular", "mall": mall, "title": title, "when": rule, "note": note, "basis": [], "src": src, "checked": checked, "announce": "", "href": href,
            "pattern": pattern, "days": days, "skip": list(skip), "s": None, "e": None}


# The confirmed entries the site did not have before (the Yahoo! official guide read on VERIFIED).
EXTRA_CONFIRMED = [
    C("ybrand-2027-02", "yahoo", "ヤフショ Brand Weekクーポン・ポイントキャンペーン", "2027-02-09", "2027-02-15", "2027年2月9日(火)12時から2月15日(月)23時59分まで", "/yahoo/", checked="2026-12-31",
      note="ポイント企画のページは、2月9日12時に公開の予定です。"),
]

def _span(a: str, b: str, ta: str = "", tb: str = "") -> str:
    return f"{jpd(a, True)}{_t(ta)}から{jpd(b, a[:4] != b[:4])}{_t(tb)}まで"


PRESS2 = "報道(2件以上が一致)"
SRC_AD = "広告主(DHC)の案内"
# Other shops (the daily report of the desk, 2026-11-12 pm; only the end day where the start day was not read).
EXTRA_CONFIRMED += [
    C("c-nitori-bf", "nitori", "ニトリ ブラックフライデー", "2026-10-30", "2026-11-24", _span("2026-10-30", "2026-11-24"), "", src=PRESS2, checked="2026-11-24"),
    C("c-dyson-bf", "dyson", "ダイソン ブラックフライデー", "2026-10-30", "2026-12-01", _span("2026-10-30", "2026-12-01", "10:00", "10:00"), "", src=PRESS2, checked="2026-11-28"),
    C("c-ps-1", "playstation", "PlayStation 第1弾", "2026-11-04", "2026-11-20", _span("2026-11-04", "2026-11-20"), "", src=PRESS2),
    C("c-ps-2", "playstation", "PlayStation 第2弾", "2026-11-16", "2026-11-30", _span("2026-11-16", "2026-11-30"), "", src=PRESS2, checked="2026-11-27"),
    C("c-yamada-bf", "yamada", "ヤマダウェブコム ブラックフライデー 期間限定商品", "2026-10-31", "2026-12-04", _span("2026-10-31", "2026-12-04"), "", src=SRC_PAGE, checked="2026-11-27",
      note="三つの段に分かれています。第1弾は10月31日から11月8日、第2弾は11月10日から11月19日、第3弾(クライマックスセール)は11月20日から12月4日です(ヤマダウェブコムの特設ページの表示)。"),
    C("c-yamada-app", "yamada", "ヤマダアプリ 新規入会特典(終了日)", "2026-12-31", "2026-12-31", f"{jpd('2026-12-31')}まで(開始日は確認していません)", "", src=SRC_PAGE,
      note="ネット限定で、初回購入に使えるクーポンがもらえます。条件は、ヤマダウェブコムのトップページの表示にあります。", checked="2026-12-26"),
    C("c-lenovo-coupon", "lenovo", "Lenovo 期間限定キャンペーン(終了日)", "2026-11-26", "2026-11-26", f"{jpd('2026-11-26')}23時59分まで(開始日は確認していません)", "", src="広告主(Lenovo)の案内",
      note="対象の製品が決まった期間限定のキャンペーンです。製品と条件は、Lenovo公式オンラインストアの表示にあります(広告主の案内 2026-11-18)。"),
    C("c-orbis-wrinkle", "orbis", "オルビス ザ リンクルセラム 1周年 贅沢マスクプレゼント(終了日)", "2026-11-30", "2026-11-30", f"{jpd('2026-11-30')}まで(開始日は確認していません)", "", src="オルビスのページの表示",
      note="対象の商品を買うともらえるプレゼントの企画です。対象と条件は、オルビスの特集ページの表示にあります。"),
    C("c-sony-thanks", "sonystore", "ソニーストア Thanks Lot", "2026-10-01", "2027-01-13", _span("2026-10-01", "2027-01-13", "10:00", "10:00"), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-google-bf", "google", "Googleストア ブラックフライデーセール", "2026-11-20", "2026-12-03", _span("2026-11-20", "2026-12-03", "07:00", "06:59"), "", src="公式ページの題名と、報道(3件が一致)", checked="2026-11-28"),
    C("c-asus-flash", "asus", "ASUS Store フラッシュセール", "2026-11-09", "2026-11-24", _span("2026-11-09", "2026-11-24", "", "12:00"), "", src=SRC_PAGE, checked="2026-11-24"),
    C("c-lg-md", "lg", "LG Member Days", "2026-11-05", "2026-11-18", _span("2026-11-05", "2026-11-18", "", "23:59"), "", src=SRC_PAGE),
    C("c-sharp-autumn", "sharp", "シャープ 秋のスマホ・家電キャンペーン", "2026-10-23", "2026-11-23", _span("2026-10-23", "2026-11-23"), "", src=SRC_PAGE),
    C("c-pana-lets", "panasonic", "パナソニック レッツノート30周年 第2弾", "2026-10-01", "2026-11-17", _span("2026-10-01", "2026-11-17", "11:00", "13:00"), "", src=SRC_PAGE,
      note="11月17日13時までの、ご注文分が対象です。"),
    C("c-nojima-bf", "nojima", "ノジマ ブラックフライデー(店舗)", "2026-11-14", "2026-11-30", _span("2026-11-14", "2026-11-30"), "", src=SRC_PAGE,
      note="対象はノジマの店舗です。ノジマオンラインは対象外と、公式ページに書かれています。", checked="2026-11-29"),
    C("c-joshin-bf", "joshin", "Joshin web ブラックフライデーSALE(終了日)", "2026-12-05", "2026-12-05", f"{jpd('2026-12-05')}の9時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-11-26",
      note="Joshin webショップ限定の企画です。店舗とモール内の店は対象外と、公式ページに書かれています。"),
    C("c-xperia-cb", "sonystore", "Xperia 1 VIII(SIMフリー) キャッシュバック", "2026-10-30", "2027-01-11", _span("2026-10-30", "2027-01-11", "", "23:59"), "", src=PRESS2, checked="2027-01-01",
      note="購入期間です。応募の締め切りは、2027年1月18日の10時です。"),
    C("c-pana-eolia", "panasonic", "パナソニック エアコン 2台まとめ買いキャンペーン", "2026-10-30", "2026-12-06", _span("2026-10-30", "2026-12-06"), "", src=PRESS2,
      note="購入期間です。対象は指定のエアコンで、応募の締め切りは2027年2月1日です。", checked="2026-11-27"),
    C("c-pana-beauty", "panasonic", "パナソニック ヘアケア・ビューティキャンペーン", "2026-09-29", "2026-12-27", _span("2026-09-29", "2026-12-27"), "", src=PRESS2, checked="2026-12-25"),
    C("c-sharp-dryer", "sharp", "シャープ プラズマクラスタードライヤー キャッシュバック", "2026-10-22", "2026-12-25", _span("2026-10-22", "2026-12-25"), "", src=PRESS2,
      note="購入期間です。対象は指定のドライヤーで、応募の締め切りは2027年2月12日です。", checked="2026-12-25"),
    C("c-toshiba-vegeta", "toshiba", "東芝 冷蔵庫 冬のVEGETAキャッシュバック", "2026-10-29", "2026-12-02", _span("2026-10-29", "2026-12-02"), "", src=PRESS2, checked="2026-11-27"),
    C("c-aqua-cb", "aqua", "AQUA 冷蔵庫 キャッシュバックキャンペーン", "2026-09-29", "2027-01-15", _span("2026-09-29", "2027-01-15"), "", src=PRESS2, checked="2026-12-25"),
    C("c-zozo-matsuri-1", "zozo", "本気のZOZO祭(Yahoo!ショッピングのZOZOTOWN店)", "2026-11-22", "2026-11-22", jpd("2026-11-22", True), "", src=PRESS2),
    C("c-zozo-matsuri-2", "zozo", "本気のZOZO祭(Yahoo!ショッピングのZOZOTOWN店)", "2026-11-29", "2026-11-30", "2026年11月29日(日)0時から11月30日(月)1時59分まで", "", src=SRC_OFFICIAL, note="エントリーが必要です。", checked="2026-11-29"),
    C("c-bravia-cb", "sonystore", "ブラビア 冬の大感謝祭 キャッシュバックキャンペーン", "2026-11-06", "2027-01-07", _span("2026-11-06", "2027-01-07"), "", src=PRESS2, note="購入期間です。", checked="2027-01-01"),
    C("c-regza-cb", "regza", "レグザ20周年 ホームシアターキャンペーン", "2026-10-09", "2027-01-12", _span("2026-10-09", "2027-01-12"), "", src=PRESS2, note="購入期間です。応募の締め切りは、2027年2月24日です。", checked="2026-12-25"),
    C("c-canon-r8", "canon", "EOS R8 Mark II 発売記念キャッシュバックキャンペーン", "2026-10-29", "2027-01-12", _span("2026-10-29", "2027-01-12"), "", src=PRESS2, checked="2026-12-31", note="購入期間です。応募の締め切りは、2027年1月26日です。"),
    C("c-fuji-gfx", "fujifilm", "GFXシリーズ・GFレンズ 2026年冬キャッシュバックキャンペーン", "2026-10-30", "2026-12-29", _span("2026-10-30", "2026-12-29"), "", src=PRESS2, note="購入期間です。応募の締め切りは、2027年3月1日です。", checked="2026-12-23"),
    C("c-fuji-xhalf", "fujifilm", "X half ご購入応援キャンペーン", "2026-10-01", "2027-01-31", _span("2026-10-01", "2027-01-31"), "", src=PRESS2, note="購入期間です。応募の締め切りは、2027年3月1日です。", checked="2026-12-31"),
    C("c-aoki-bf", "aoki", "AOKI ブラックフライデーセール(終了日)", "2026-12-07", "2026-12-07", f"オンラインショップは{jpd('2026-12-07')}の9時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-06",
      note="店舗は12月6日(日)までです。店舗とオンラインショップで、取り扱い商品が一部変わります。"),
    C("c-tcl-year-end", "tcl", "TCL 年末年始キャンペーン(テレビ)", "2026-10-30", "2027-01-11", _span("2026-10-30", "2027-01-11"), "", src=PRESS2, note="購入期間です。応募の締め切りは、2027年1月31日です。", checked="2026-12-23"),
    C("c-hisense-cb", "hisense", "ハイセンス テレビ・冷蔵庫 キャッシュバックキャンペーン", "2026-10-15", "2027-01-17", _span("2026-10-15", "2027-01-17", "11:00", "23:59"), "", src=PRESS2, note="購入期間です。応募の締め切りは、2027年2月17日です。", checked="2026-12-31"),
    C("c-haier-tsukiyo", "haier", "ハイアール Tsukiyo(冷蔵庫) キャッシュバックキャンペーン", "2026-09-29", "2027-01-31", _span("2026-09-29", "2027-01-31"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。応募の締め切りは、2027年2月15日です。"),
    C("c-brother-wback", "brother", "ブラザー 年末Wバックキャンペーン(プリンター)", "2026-11-05", "2027-01-14", _span("2026-11-05", "2027-01-14"), "", src=PRESS2, checked="2026-12-23"),
    C("c-sony-tele", "sonystore", "ソニー 望遠レンズ+テレコンバーター キャッシュバックキャンペーン", "2026-09-29", "2027-01-12", _span("2026-09-29", "2027-01-12"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。応募の締め切りは、2027年1月26日です。"),
    C("c-sony-alpha-winter", "sonystore", "ソニー αウィンターキャッシュバックキャンペーン 2026", "2026-11-20", "2027-01-12", _span("2026-11-20", "2027-01-12"), "", src=PRESS2, checked="2027-01-01", note="購入期間です。応募の締め切りは、2027年1月26日です。"),
    C("c-hands-bf", "hands", "ハンズ ブラックフライデー", "2026-11-13", "2026-11-29", _span("2026-11-13", "2026-11-29"), "", src=PRESS2, checked="2026-11-29", note="ハンズの各店とネットストアの企画です。報道されている日程です。"),
    C("c-lenovo-bf", "lenovo", "Lenovo ブラックフライデー", "2026-11-13", "2026-12-03", _span("2026-11-13", "2026-12-03", "10:00", "23:59"), "", src=PRESS2, checked="2026-11-26", note="レノボ公式ストアと学生ストアの企画です。商品ごとに終了日が違うものがあります。報道されている日程です。"),
    C("c-zozo-bf", "zozo", "ZOZOTOWN ブラックフライデー", "2026-11-19", "2026-11-29", _span("2026-11-19", "2026-11-29", "12:00", "23:59"), "", src=PRESS2, checked="2026-11-29", note="同じショップで2点以上買うと、そのショップのポイントが20%戻る企画です。報道されている日程です。"),
    C("c-seiyu-bf", "seiyu","西友 ブラックフライデー", "2026-11-20", "2026-11-29", _span("2026-11-20", "2026-11-29"), "", src=PRESS2, note="全国の西友の店舗です。報道されている日程です。", checked="2026-11-27"),
    C("c-pana-face", "panasonic", "パナソニック フェイスケア 新商品デビューキャンペーン", "2026-09-15", "2026-12-27", _span("2026-09-15", "2026-12-27"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。応募の締め切りは、2027年1月15日です。"),
    C("c-aqua-drum", "aqua", "AQUA まっ直ぐドラム キャッシュバックキャンペーン", "2026-11-05", "2027-02-07", _span("2026-11-05", "2027-02-07"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。"),
    C("c-viera-x97c", "panasonic", "ビエラ X97C デビューキャンペーン", "2026-10-13", "2027-01-11", _span("2026-10-13", "2027-01-11"), "", src=PRESS2, note="購入期間です。応募の期間は、2026年11月13日から2027年2月26日までです。", checked="2026-12-25"),
    C("c-aquos-25", "sharp", "AQUOS 25周年 ご愛顧感謝祭 キャッシュバックキャンペーン", "2026-10-24", "2027-01-12", _span("2026-10-24", "2027-01-12"), "", src=PRESS2, note="購入期間です。応募の締め切りは、2027年2月1日です。", checked="2026-12-31"),
    C("c-wh1000x", "sonystore", "WH-1000Xシリーズ 10周年記念キャンペーン", "2026-10-28", "2027-01-12", _span("2026-10-28", "2027-01-12"), "", src=PRESS2, note="購入期間です。", checked="2027-01-01"),
    C("c-toshiba-oven", "toshiba", "東芝 オーブンレンジ 冬のキャンペーン", "2026-10-29", "2026-12-31", _span("2026-10-29", "2026-12-31"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。応募の締め切りは、2027年1月29日です。"),
    C("c-pana-lx", "panasonic", "ドラム式洗濯機 LX ヒートポンプユニット クリーニングサービス プレゼントキャンペーン", "2026-08-20", "2026-12-31", _span("2026-08-20", "2026-12-31"), "", src=PRESS2, note="購入期間です。", checked="2026-12-25"),
    C("c-nikon-zf", "nikon", "Zf プレミアムエクステリア無料張り替えキャンペーン", "2026-07-31", "2027-03-31", _span("2026-07-31", "2027-03-31"), "", src=PRESS2, checked="2026-12-25", note="申し込みの期間です。"),
    C("c-ps5-warranty", "playstation", "PS5 保証2年 新規購入キャンペーン", "2026-09-14", "2027-03-31", _span("2026-09-14", "2027-03-31", "10:00", "23:59"), "", src=PRESS2, checked="2026-12-25"),
    C("c-yokado-bf", "yokado", "イトーヨーカドー ブラックフライデー", "2026-11-18", "2026-11-29", _span("2026-11-18", "2026-11-29"), "", src=PRESS2, note="全国のイトーヨーカドーとヨークの店舗です。日ごとに企画の内容が変わります。", checked="2026-11-27"),
    C("c-donki-bf", "donki", "ドン・キホーテ 驚ブラックフライデー", "2026-11-13", "2026-11-29", _span("2026-11-13", "2026-11-29"), "", src=PRESS2, note="全国のドン・キホーテとアピタ・ピアゴの店舗です。チラシの第2弾は、ドン・キホーテが11月20日から、アピタ・ピアゴが11月19日からです。", checked="2026-11-29"),
    C("c-aeon-net", "aeon", "イオン ブラックフライデー ネット先行セール", "2026-10-31", "2026-11-16", _span("2026-10-31", "2026-11-16", "10:00", "09:59"), "", src=PRESS2, note="イオンスタイルオンラインのセールです。"),
    C("c-aeon-store", "aeon", "イオン 超!ブラックフライデーフェス(店頭)", "2026-11-20", "2026-11-30", _span("2026-11-20", "2026-11-30"), "", src=PRESS2, note="店頭の期間と内容は、地域や運営会社によって異なります。", checked="2026-11-27"),
    C("c-gu-thanks", "gu", "GU感謝祭", "2026-11-20", "2026-11-26", _span("2026-11-20", "2026-11-26"), "", src=PRESS2, note="開始は、GUの公式サイトのカウントダウンでも確かめました。終了日は、報道の日付です。", checked="2026-11-26"),
    C("c-gu-app", "gu", "GU アプリ会員特別価格(終了日)", "2026-11-19", "2026-11-19", f"{jpd('2026-11-19')}まで(開始日は確認していません)", "", src=SRC_PAGE),
    C("c-ypp-2026-12", "yahoo", "超PayPay祭 2026年12月", "2026-12-18", "2026-12-20", f"{jpd('2026-12-18', True)}0時から{jpd('2026-12-20')}25時59分まで", "/yahoo/", src=SRC_PAGE,
      note="Yahoo!ショッピングの超PayPay祭では、最大21%のPayPayポイントが付きます(利用先・期間限定、条件と上限あり)。BONUS表記のある商品には、決済の合計額に応じて4%または7%が加わります。先行クーポンは12月14日12時から配布され、12月18日から20日まで使えます。", checked="2026-12-14"),
    C("c-nta-bf", "nta", "日本旅行 ブラックフライデーセール", "2026-11-16", "2026-11-30", f"{jpd('2026-11-16', True)}15時から{jpd('2026-11-30')}14時59分まで", "", src=SRC_PAGE, checked="2026-11-24",
      note="スペシャルクーポンの配布と予約の期間です。国内は宿泊・JR+宿泊・飛行機+宿泊、海外は海外ツアーと海外航空券+ホテルが対象で、日本旅行の会員登録が必要です。予約上限に達し次第、終了します。"
           "出発できる期間は、国内が2026年11月17日(火)から2027年2月28日(日)まで、海外が2026年11月23日(月)から2027年5月31日(月)までです。公式は、11月20日(金)からのセールの予告も出しています。"),
    C("c-jalan-10days", "jalan", "じゃらんのお得な10日間", "2026-11-20", "2026-11-30", f"{jpd('2026-11-20', True)}10時から{jpd('2026-11-30')}まで", "", src="広告主(じゃらんnet)の案内", checked="2026-11-28",
      note="お得な10日間の割引プランと、期間中の予約に使えるクーポンの配布があります。金額や条件は、じゃらんnetの表示にあります(広告主の案内 2026-11-20)。国内の宿・ホテルの企画です。航空券は、エクスペディアのOneKeyCashプレゼント(11月25日まで)が別にあります。"),
    C("c-uniqlo-thanks", "uniqlo", "ユニクロ感謝祭", "2026-11-20", "2026-11-26", _span("2026-11-20", "2026-11-26"), "", src=SRC_PAGE, note="ユニクロの公式サイトに、7日間と案内されています。GUも同じ期間です。", checked="2026-11-26"),
    C("c-lavie-cb", "nec", "LAVIE キャッシュバックキャンペーン", "2026-10-27", "2027-01-11", _span("2026-10-27", "2027-01-11"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。申し込みの締め切りは、2027年2月14日です。"),
    C("c-yodobashi-food-bf", "yodobashi", "ヨドバシ.com 食品ブラックフライデーセール", "2026-11-20", "2026-12-06", _span("2026-11-20", "2026-12-06"), "", src=SRC_OFFICIAL, note="対象の食品・飲料・お酒が期間限定の特価です。"),
    C("c-edion-point", "edion", "エディオンネットショップ ポイント還元キャンペーン(終了日)", "2026-12-03", "2026-12-03", f"{jpd('2026-12-03')}まで(開始日は確認していません)", "", src=SRC_OFFICIAL, note="当社指定の商品が対象です。", checked="2026-11-28"),
    C("c-edion-bf", "edion", "エディオンネットショップ ブラックフライデーセール(終了日)", "2026-12-03", "2026-12-03", f"{jpd('2026-12-03')}まで(開始日は確認していません)", "", src=SRC_OFFICIAL, checked="2026-11-30",
      note="対象の商品が期間限定の特価です。使えるお支払い方法は、注文の前にエディオンネットショップの案内で確認しておきましょう。"),
    C("c-yodobashi-stock", "yodobashi", "ヨドバシ.com 文房具・ファッション 在庫限りの特価(終了日)", "2026-11-30", "2026-11-30", f"{jpd('2026-11-30')}まで(開始日は確認していません)", "", src=SRC_PAGE),
    C("c-yogibo-bf", "yogibo", "Yogibo ブラックフライデー", "2026-11-13", "2026-11-30", f"実店舗と公式オンラインストアは{jpd('2026-11-13', True)}から{jpd('2026-11-30')}まで", "", src=SRC_OFFICIAL, checked="2026-11-29",
      note="公式オンラインストアは11月13日(金)0時から11月30日(月)23時59分までです。下のリンクの楽天市場店は別のクーポン企画で、期間は11月19日(木)から11月30日(月)までです。"),
    C("c-gap-bf", "gap", "Gap ブラックフライデー 2026", "2026-11-19", "2026-11-30", _span("2026-11-19", "2026-11-30"), "", src=PRESS2, checked="2026-11-27"),
    C("c-zoff-bf", "zoff", "Zoff BLACK FRIDAY", "2026-11-11", "2026-12-03", f"全国の店舗は{jpd('2026-11-12', True)}から{jpd('2026-12-03')}まで", "", src=SRC_OFFICIAL, checked="2026-11-27",
      note="一部の店舗は期間が異なります。公式オンラインストアは11月11日(水)11時から12月3日(木)23時59分までです。下のリンクは楽天市場店で、この日程と特典が当てはまるかは発表にありません。"),
    C("c-welcia-bf", "welcia", "ウエルシアグループ BLACKFRIDAYキャンペーン", "2026-10-05", "2026-12-06", _span("2026-10-05", "2026-12-06"), "", src=PRESS2, checked="2026-11-27",
      note="店頭での購入が対象の企画です。"),
    C("c-tsuruha-bf", "tsuruha", "ツルハグループ ブラックフライデー", "2026-10-01", "2026-11-30", f"対象の購入期間は{jpd('2026-10-01', True)}から{jpd('2026-11-30')}まで", "", src=SRC_OFFICIAL, checked="2026-11-29",
      note="対象店舗での購入が対象です。ネット購入は対象外です。エントリーの締め切りは11月30日(月)23時59分です。"),
    C("c-greenbeans-bf", "greenbeans", "グリーンビーンズ BLACK FRIDAY SALE", "2026-11-11", "2026-12-02", f"{jpd('2026-11-11', True)}9時から{jpd('2026-12-02')}8時59分まで", "", src=SRC_OFFICIAL, checked="2026-11-25", note="ネット専用スーパーの企画です。配送できる地域は、東京・千葉・神奈川・埼玉・茨城の一部の市区町です。"),
    C("c-shiseido-bf", "shiseido", "資生堂オンラインストア ブラックフライデー2026", "2026-11-20", "2026-11-30", _span("2026-11-20", "2026-11-30"), "", src=SRC_OFFICIAL, checked="2026-11-29", note="エントリーと購入の対象期間です。"),
    C("c-shiseido-xmasgift", "shiseido", "資生堂オンラインストア クリスマスギフト・対象リップの刻印サービス料無料(終了日)", "2026-12-25", "2026-12-25", f"{jpd('2026-12-25')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-23", note="資生堂オンラインストアでは、オンラインストア限定のクリスマスギフトがあります。対象のリップは刻印のサービス料が無料です。"),
    C("c-shiseido-elixir-uv", "shiseido", "資生堂オンラインストア エリクシール UV乳液サンプルプレゼント(終了日)", "2026-12-28", "2026-12-28", f"{jpd('2026-12-28')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-23", note="2種から選べるサンプルです。"),
    C("c-kojima-bf", "kojima", "コジマ ブラックフライデー ハッピーマジック", "2026-11-07", "2026-11-29", _span("2026-11-07", "2026-11-29"), "", src=SRC_OFFICIAL, checked="2026-11-29", note="コジマネットには、11月30日(月)23時59分までと表示された特価もあります。下のリンクは楽天市場店です。"),
    C("c-toysrus-bf", "toysrus", "トイザらス・ベビーザらス ブラックフライデーセール", "2026-11-19", "2026-11-29", f"オンラインストアは{jpd('2026-11-19', True)}12時から{jpd('2026-11-29')}23時59分まで", "", src=SRC_OFFICIAL, checked="2026-11-29", note="店舗は11月20日(金)から11月29日(日)までです。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-his-bf", "his", "HIS BLACK FRIDAY 2026", "2026-11-11", "2026-12-06", _span("2026-11-11", "2026-12-06"), "", src=SRC_OFFICIAL, checked="2026-11-25", note="旅行の予約の企画です。オンライン予約は12月7日(月)10時までと伝えられています。"),
    C("c-colorfulbox-bf", "colorfulbox", "ColorfulBox ブラックフライデーキャンペーン(終了日)", "2026-12-08", "2026-12-08", f"{jpd('2026-12-08')}まで(開始日は確認していません)", "", src=SRC_OFFICIAL, checked="2026-12-08", note="レンタルサーバーの企画です。"),
    C("c-bic-bf", "bic", "ビックカメラ ブラックフライデー", "2026-11-13", "2026-11-30", _span("2026-11-13", "2026-11-30"), "", src=PRESS2, note="全店とビックカメラ.comの企画です。まとめ買い割は11月23日(月)までです。", checked="2026-11-29"),
    C("c-expedia-flight", "expedia", "エクスペディア 航空券の予約でOneKeyCashプレゼント(終了日)", "2026-11-25", "2026-11-25", f"{jpd('2026-11-25')}まで(開始日は確認していません)", "", src="広告主(エクスペディア)の案内",
      note="期間中に航空券を予約すると、エクスペディアのポイント(OneKeyCash)がもらえます。もらったポイントは30日間の期間限定で、ブラックフライデーセールの宿泊の予約に使えます。条件は、エクスペディアの表示にあります(広告主の案内 2026-11-19)。"),
    C("c-expedia-bf", "expedia", "エクスペディア ブラックフライデーセール 2026(香港ディズニーランドのホテル)", "2026-11-17", "2026-12-15", _span("2026-11-17", "2026-12-15"), "", src="広告主の案内",
      note="予約の期間です。旅行の期間は、2027年1月3日から10月31日までです。"),
    C("c-zozo-2", "zozo", "ZOZOWEEK 第2弾(終了日)", "2026-11-15", "2026-11-15", f"{jpd('2026-11-15')}まで(開始日は確認していません)", "", src=SRC_PAGE),
    C("c-nec", "nec", "NEC 新製品発売記念セール(終了日)", "2026-11-12", "2026-11-12", f"{jpd('2026-11-12')}の15時まで(開始日は確認していません)", "", src=SRC_PAGE),
    C("c-uniqlo-winter", "uniqlo", "ユニクロ 冬本番突入号 期間限定価格", "2026-11-13", "2026-11-19", _span("2026-11-13", "2026-11-19"), "", src=SRC_PAGE),
    C("c-uniqlo", "uniqlo", "ユニクロ 期間限定価格(終了日)", "2026-11-12", "2026-11-12", f"{jpd('2026-11-12')}まで(開始日は確認していません)", "", src=SRC_PAGE),
    C("c-dhc-thanks", "dhc", "DHC 大感謝祭", "2026-10-29", "2026-11-26", f"{jpd('2026-10-29', True)}5時から{jpd('2026-11-26')}まで", "", src=SRC_AD,
      note="終了日の11月26日は、DHC公式オンラインショップの表示でも確かめました。開始日は、公式サイトでの確認はまだです。", checked="2026-11-26"),
    C("c-dhc-wed", "dhc", "DHC 第三水曜日ハッピークーポンデー", "2026-11-18", "2026-11-18", f"{jpd('2026-11-18', True)}の24時間限定", "", src=SRC_AD,
      note="割引の条件は、DHC公式オンラインショップの表示にあります。会員登録の条件があります。"),
    C("c-dhc-special20", "dhc", "DHC スペシャルデイ[20日]", "2026-11-20", "2026-11-20", f"{jpd('2026-11-20', True)}の24時間限定", "", src=SRC_AD,
      note="割引の条件は、DHC公式オンラインショップの表示にあります(広告主の案内 2026-11-19)。"),
    # DHC ブラックフライデー(11/21〜11/26)のクーポンは、広告主の事情で実施を見直し・中止(バリューコマースの通知 2026-11-17 11:06)。再開の連絡があれば足し直す。
    C("c-stardomain-jp", "stardomain", "スタードメイン .jp 割引", "2026-11-06", "2027-01-29", _span("2026-11-06", "2027-01-29", "12:00", "17:00"), "", src=SRC_PAGE,
      note="割引の対象は、1年目の登録です。価格は載せていません。", checked="2027-01-02"),
    C("c-xs-wp", "xserver", "エックスサーバー for WordPress キャンペーン", "2026-10-15", "2026-12-15", _span("2026-10-15", "2026-12-15", "", "17:00"), "", src=SRC_PAGE, checked="2026-12-14"),
    C("c-xs-init", "xserver", "エックスサーバー Business 初期費用無料", "2026-10-13", "2026-12-09", _span("2026-10-13", "2026-12-09", "17:00", "17:00"), "", src=SRC_PAGE, checked="2026-12-09", note="12か月以上の契約が対象です。条件は、エックスサーバーの表示にあります。"),
]

# 2026-11-26 added by the daily run (two sources, or the shop's own page, each).
EXTRA_CONFIRMED += [
    C("c-canon-winter", "canon", "キヤノン 冬のキャッシュバック2026(カメラ)", "2026-11-20", "2027-01-12", _span("2026-11-20", "2027-01-12"), "", src=PRESS2, checked="2026-12-31", note="購入期間です。応募の締め切りは、2027年1月26日です。"),
    C("c-lumix-winter", "panasonic", "LUMIX 年末・年始キャッシュバックキャンペーン", "2026-11-20", "2027-01-17", _span("2026-11-20", "2027-01-17"), "", src=PRESS2, checked="2026-12-19", note="購入期間です。応募の締め切りは、2027年2月14日です。"),
    C("c-nikon-winter", "nikon", "Nikon Creators 応援 ウィンターキャンペーン2026", "2026-11-13", "2027-01-12", _span("2026-11-13", "2027-01-12"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。応募の締め切りは、2027年2月12日です。"),
    C("c-om-winter", "omsystem", "OM SYSTEM 冬のキャッシュバック", "2026-11-13", "2027-01-17", _span("2026-11-13", "2027-01-17"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。応募の締め切りは、2027年2月1日です。"),
    C("c-sony-cinema", "sonystore", "ソニー Cinema Line ウィンターキャッシュバックキャンペーン2026", "2026-11-20", "2027-01-12", _span("2026-11-20", "2027-01-12"), "", src=PRESS2, checked="2027-01-01", note="購入期間です。応募の締め切りは、2027年1月26日10時です。"),
    C("c-fuji-x", "fujifilm", "Xシリーズ・XFレンズ 2026年冬キャッシュバックキャンペーン", "2026-10-30", "2026-12-29", _span("2026-10-30", "2026-12-29"), "", src=PRESS2, checked="2026-12-25", note="購入期間です。応募の締め切りは、2027年3月1日です。"),
    C("c-jins-bf", "jins", "JINS ブラックフライデー", "2026-11-12", "2026-11-30", _span("2026-11-12", "2026-11-30"), "", src=SRC_PAGE, checked="2026-11-28", note="店舗の期間です。オンラインショップは11月12日(木)10時から12月1日(火)8時59分までです。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-owndays-bf", "owndays", "OWNDAYS ブラックフライデー", "2026-11-13", "2026-11-30", _span("2026-11-13", "2026-11-30"), "", src=PRESS2, checked="2026-11-29", note="全国の店舗とオンラインストアの企画です。"),
    C("c-isetan-bf", "mistore", "三越伊勢丹オンラインストア ブラックフライデー", "2026-11-04", "2026-12-02", _span("2026-11-04", "2026-12-02", "10:00", "10:00"), "", src=SRC_PAGE, checked="2026-11-27", note="ブランドごとに期間が違うタイムセールがあります。"),
    C("c-takashimaya-bf", "takashimaya", "高島屋オンラインストア ブラックフライデー", "2026-11-18", "2026-11-28", _span("2026-11-18", "2026-11-28", "10:00", "10:00"), "", src=PRESS2, checked="2026-11-27", note="一部の商品は、対象の期間や条件が違います。"),
    C("c-akachan-red", "akachan", "アカチャンホンポ レッドフライデー", "2026-10-30", "2026-12-03", _span("2026-10-30", "2026-12-03"), "", src=PRESS2, checked="2026-11-27", note="店舗の期間です。オンラインショップは12月4日(金)9時59分までです。週ごとに対象の商品が変わります。"),
    C("c-mop-bf", "mitsuioutlet", "三井アウトレットパーク ブラックフライデー", "2026-11-13", "2026-11-29", _span("2026-11-13", "2026-11-29"), "", src=PRESS2, checked="2026-11-29", note="施設によって内容が違います。"),
    C("c-lalaport-bf", "lalaport", "ららぽーと ブラックフライデー", "2026-11-13", "2026-11-29", _span("2026-11-13", "2026-11-29"), "", src=PRESS2, checked="2026-11-29", note="施設によって内容が違います。"),
    C("c-premium-bf", "premiumoutlets", "プレミアム・アウトレット ブラックフライデー", "2026-11-20", "2026-11-29", _span("2026-11-20", "2026-11-29"), "", src=PRESS2, checked="2026-11-29", note="全国10施設の企画です。"),
    C("c-muumuu-kaigyo", "muumuu", "ムームードメイン 開業・会社設立応援キャンペーン", "2026-11-18", "2026-12-17", _span("2026-11-18", "2026-12-17", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-17", note="対象と条件は、ムームードメインのキャンペーンの表示にあります。"),
]

EXTRA_CONFIRMED += [
    C("c-dospara-bf", "dospara", "ドスパラ ブラックフライデー", "2026-11-13", "2026-12-04", _span("2026-11-13", "2026-12-04", "11:00", "10:59"), "", src=PRESS2, checked="2026-11-30", note="通販サイトの期間です。実店舗は12月3日(木)の閉店までです。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-mouse-bf", "mouse", "マウスコンピューター ブラックフライデーセール", "2026-11-18", "2026-12-09", _span("2026-11-18", "2026-12-09", "11:00", "10:59"), "", src=PRESS2, checked="2026-12-08", note="公式の通販サイトの企画です。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-hp-bf", "hp", "日本HP 個人向けパソコン ブラックフライデーセール", "2026-11-16", "2026-12-14", _span("2026-11-16", "2026-12-14", "13:00", "12:59"), "", src=PRESS2, checked="2026-12-08", note="個人向けの期間です。法人向けは、期間が違います。"),
    C("c-anker-early", "anker", "Anker ブラックフライデー先行セール", "2026-11-20", "2026-11-26", _span("2026-11-20", "2026-11-26", "11:00", "23:59"), "", src=SRC_PAGE, checked="2026-11-26", note="Anker Japanの公式オンラインストアと直営店の企画です。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-ks-bf", "ksdenki", "ケーズデンキオンラインショップ ブラックフライデーセール", "2026-11-20", "2026-11-30", _span("2026-11-20", "2026-11-30"), "", src=PRESS2, checked="2026-11-26", note="下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
]

EXTRA_CONFIRMED += [
    C("c-au-bf", "au", "au BLACK FRIDAY 2026", "2026-11-13", "2026-12-06", _span("2026-11-13", "2026-12-06"), "", src=SRC_PAGE, checked="2026-11-30", note="スマートウォッチなどの周辺機器が対象です。直営店やau Online Shopなどで開かれています。"),
    C("c-abcmart-bf", "abcmart", "ABC-MART BLACK FRIDAY SALE", "2026-11-19", "2026-11-30", _span("2026-11-19", "2026-11-30"), "", src=PRESS2, checked="2026-11-30", note="店舗によって、開催日や取り扱う商品が違います。オンラインストアのブラックフライデーは12月1日(火)9時59分までです。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-ms-bf", "microsoft", "Microsoft Store ブラックフライデーセール(終了日)", "2026-12-07", "2026-12-07", f"{jpd('2026-12-07')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-11-26", note="対象の製品と条件は、Microsoft Storeの表示にあります。"),
    C("c-samsung-bf", "samsung", "Samsung ブラックフライデー", "2026-11-20", "2026-12-01", _span("2026-11-20", "2026-12-01", "10:00", "15:00"), "", src=SRC_PAGE, checked="2026-11-26", note="公式オンラインショップなどの企画です。"),
    C("c-fmv-bf", "fmv", "FMV Store BLACK FRIDAY特別企画(終了日)", "2026-12-02", "2026-12-02", f"{jpd('2026-12-02')}の14時まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-11-26", note="富士通のパソコン通販サイトの企画です。"),
    C("c-tfal-bf", "tfal", "ティファール公式オンラインストア ブラックフライデー", "2026-11-06", "2026-11-30", _span("2026-11-06", "2026-11-30"), "", src=SRC_PAGE, checked="2026-11-29", note="第1弾は11月6日(金)から11月19日(木)、第2弾は11月20日(金)から11月30日(月)です。"),
]

# 2026-11-27 added by the daily run (two sources, or the maker's own page, each).
EXTRA_CONFIRMED += [
    C("c-pana-doltz", "panasonic", "ドルツ(電動歯ブラシ・ジェットウォッシャー) 冬のキャンペーン", "2026-11-02", "2027-01-15", _span("2026-11-02", "2027-01-15"), "", src=SRC_PAGE, checked="2026-12-19", note="購入期間です。応募の締め切りは、2027年2月1日(月)16時59分です。対象の型番が決まっています。"),
    C("c-pana-lamdash", "panasonic", "ラムダッシュ パームイン PRO6枚刃 冬のプレゼントキャンペーン", "2026-11-18", "2027-01-15", _span("2026-11-18", "2027-01-15"), "", src=SRC_PAGE, checked="2026-12-25", note="購入期間です。応募の締め切りは、2027年2月1日(月)16時59分です。対象の型番が決まっています。"),
    C("c-apita-bf", "apita", "アピタ・ピアゴ 驚ブラックフライデー", "2026-11-13", "2026-11-29", _span("2026-11-13", "2026-11-29"), "", src=PRESS2, checked="2026-11-29", note="店舗の期間です。店舗によって、取り扱う商品が違います。"),
    C("c-seven-fry", "seven", "セブン-イレブン 揚げ物日替わり半額セール", "2026-11-26", "2026-11-29", _span("2026-11-26", "2026-11-29"), "", src=PRESS2, checked="2026-11-29", note="対象の商品は日ごとに1つです。数に限りがあります。"),
    C("c-famima-fry", "famima", "ファミリーマート ブラック“フライ”デー(クーポンの発券)", "2026-11-17", "2026-11-30", _span("2026-11-17", "2026-11-30"), "", src=PRESS2, checked="2026-11-29", note="レジ横の揚げ物・お惣菜を2個買うと、次の買い物で使える値引きクーポンが出ます。クーポンを使える期間は、12月7日(月)までです。"),
    C("c-dennys-bf", "dennys", "デニーズ ブラックフライデー", "2026-11-02", "2026-12-31", _span("2026-11-02", "2026-12-31"), "", src=PRESS2, checked="2026-12-25", note="企画ごとに期間が違います。"),
]

# 2026-11-27 evening: nine sales the owner approved (each period re-read on the shop's or the maker's page that evening).
EXTRA_CONFIRMED += [
    C("c-sqex-sw", "squareenix", "スクエニ BLACK FRIDAY SALE Part 2(終了日)", "2026-11-30", "2026-11-30", f"{jpd('2026-11-30')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-11-27", note="ニンテンドーのストアに出ているセールです。作品によって、終了日が違う場合があります。"),
    C("c-capcom-sw", "capcom", "CAPCOM NOVEMBER SALE(終了日)", "2026-11-30", "2026-11-30", f"{jpd('2026-11-30')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-11-27", note="ニンテンドーのストアに出ている、ダウンロード版のセールです。"),
    C("c-sega-sw", "sega", "セガ・アトラス ブラックフライデーセール Part2(終了日)", "2026-11-30", "2026-11-30", f"{jpd('2026-11-30')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-11-27", note="ニンテンドーのストアに出ている、ダウンロード版のセールです。"),
    C("c-bne-sw", "bandainamco", "バンダイナムコ ダウンロード版セール(終了日)", "2026-12-13", "2026-12-13", f"{jpd('2026-12-13')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-08", note="ニンテンドーのストアに出ているセールです。11月29日(日)に終わる企画も別にあります。"),
    C("c-lowya-bf", "lowya", "LOWYA ブラックフライデー", "2026-11-20", "2026-12-03", _span("2026-11-20", "2026-12-03", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-11-27", note="公式の特設ページの期間です。数量に限りがある特価もあります。下のリンクは楽天市場店で、この日程が当てはまるかは確認していません。"),
    C("c-atcosme-bd", "atcosme", "@cosme BEAUTY DAY 2026", "2026-12-01", "2026-12-03", _span("2026-12-01", "2026-12-03", "12:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-11-27", note="公式通販の@cosme SHOPPINGの期間です。店舗は、同じ3日間の各店の営業時間内です。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-dji-bf", "dji", "DJI ブラックフライデー", "2026-11-27", "2026-12-07", _span("2026-11-27", "2026-12-07", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-11-27", note="DJIの公式オンラインストアなどのセールです。下のリンクは楽天市場店で、この日程が当てはまるかは確認していません。"),
    C("c-kayanoya-oseibo", "kayanoya", "茅乃舎 対象商品の送料半額ギフト(終了日)", "2026-12-15", "2026-12-15", f"{jpd('2026-12-15')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-14", note="公式通販で、対象の商品の送料が半額になる、お歳暮向けの企画です。"),
    C("c-balmuda-holiday", "balmuda", "バルミューダ ホリデーキャンペーン(終了日)", "2026-12-25", "2026-12-25", f"{jpd('2026-12-25')}の13時まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-25", note="贈りもの向けの限定ラッピングが無料になる企画です。対象の製品が決まっています。"),
]

# 2026-11-28 from the advertisers' messages (ValueCommerce) and the makers' own pages or releases, read this morning.
EXTRA_CONFIRMED += [
    C("c-nta-bf-all", "nta", "日本旅行 全施設が対象のブラックフライデーセール", "2026-11-27", "2026-11-30", _span("2026-11-27", "2026-11-30", "11:00", "14:59"), "", src="広告主(日本旅行)の案内", checked="2026-11-28",
      note="予約の期間です。対象の出発日は、11月28日(土)から2027年1月11日(月)です。国内の宿泊、JR+宿泊、飛行機+宿泊の旅行代金が1人あたり5%引きになります。一部の観光ツアーと日帰りは対象外で、ほかの割引やクーポンと一緒には使えません。キャンペーンのページを通して予約する条件があります。"),
    C("c-dhc-special30", "dhc", "DHC スペシャルデイ[30日]", "2026-11-30", "2026-11-30", f"{jpd('2026-11-30', True)}の24時間限定", "", src=SRC_AD, checked="2026-11-28",
      note="DHC公式オンラインショップの、1日限りの値引きです。購入額の条件と内容は、ショップの表示にあります。"),
    C("c-lenovo-affcoupon", "lenovo", "Lenovo 期間限定特別クーポン(終了日)", "2026-12-03", "2026-12-03", f"{jpd('2026-12-03')}の23時59分まで(開始日は確認していません)", "", src="広告主(Lenovo)の案内", checked="2026-11-28",
      note="対象の製品が決まったクーポンです。対象と条件は、Lenovo公式オンラインストアの表示にあります。"),
    C("c-anker-bf", "anker", "Anker ブラックフライデー", "2026-11-27", "2026-12-07", _span("2026-11-27", "2026-12-07", "00:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-11-28",
      note="Anker Japanの公式オンラインストア、アプリ、直営店の本セールです。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-asus-bf", "asus", "ASUS Store ブラックフライデーセール", "2026-11-27", "2026-12-10", _span("2026-11-27", "2026-12-10"), "", src=SRC_OFFICIAL, checked="2026-12-08",
      note="モニターと一部の製品は、12月7日(月)までです。下のリンクは楽天市場店で、この日程が当てはまるかは発表にありません。"),
    C("c-nec-bf", "nec", "NEC LAVIE ブラックフライデーセール(終了日)", "2026-12-03", "2026-12-03", f"{jpd('2026-12-03')}の15時まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-11-28",
      note="対象の製品と条件は、NEC LAVIEのキャンペーンの表示にあります。"),
    C("c-xserver-vps", "xserver", "XServer VPSクラウド 契約期間3か月追加(終了日)", "2026-12-14", "2026-12-14", f"{jpd('2026-12-14')}の12時まで(開始日は確認していません)", "", src="広告主(エックスサーバー)の案内", checked="2026-12-13",
      note="XServer VPSクラウドは対象サービスの申し込みで契約期間が3か月分追加されます。当初は2027年1月27日までの予定でしたが早期終了が案内され、条件はXServer VPSの画面に出ています。"),
    C("c-muumuu-gws", "muumuu", "ムームードメイン Google Workspace 割引キャンペーン", "2026-11-01", "2026-11-30", _span("2026-11-01", "2026-11-30", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-11-28",
      note="対象と条件は、ムームードメインのキャンペーンの表示にあります。"),
    C("c-lg-bf", "lg", "LG Black Friday 2026", "2026-11-27", "2026-12-13", _span("2026-11-27", "2026-12-13", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-08",
      note="LG公式オンラインショップのセールです。対象の製品と条件は、特設ページの表示にあります。"),
    C("c-nitori-sogyo", "nitori", "ニトリ 59周年創業祭", "2026-11-27", "2026-12-28", _span("2026-11-27", "2026-12-28"), "", src=PRESS2, checked="2026-12-26",
      note="期間限定価格の商品が対象です。下のリンクは楽天市場店で、この日程が当てはまるかは確認していません。"),
    C("c-sharp-aircleaner", "sharp", "シャープ 空気清浄機 新製品デビューキャッシュバック", "2026-10-14", "2026-12-25", _span("2026-10-14", "2026-12-25"), "", src=SRC_PAGE, checked="2026-12-25",
      note="購入期間です。応募の締め切りは、2027年1月8日(金)16時59分です。対象の型番が決まっています。"),
    C("c-uniqlo-1127", "uniqlo", "ユニクロ 期間限定価格(11月27日から)", "2026-11-27", "2026-12-03", _span("2026-11-27", "2026-12-03"), "", src=PRESS2, checked="2026-11-28",
      note="防寒の商品が中心です。"),
    C("c-yokado-net-bf", "yokado", "イトーヨーカドー ネット通販 ブラックフライデー", "2026-10-30", "2026-11-30", _span("2026-10-30", "2026-11-30", "12:00", "23:59"), "", src=PRESS2, checked="2026-11-28",
      note="ネット通販の期間です。店舗の期間とは違います。"),
    C("c-dhc-fuku", "dhc", "DHC 2027年の福袋 一部の種類の受付(終了日)", "2026-12-24", "2026-12-24", f"{jpd('2026-12-24')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-17",
      note="12月24日までなのは、洗顔や毛穴ケアなどの一部の福袋です。ほかの種類は、2027年1月26日(火)までです。"),
    C("c-muumuu-newco", "muumuu", "ムームードメイン 新設法人応援キャンペーン(Google Workspace)", "2026-10-01", "2026-12-31", _span("2026-10-01", "2026-12-31", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-25",
      note="登記から1年以内の法人が対象で、利用料の一部がキャッシュバックされます。条件は、キャンペーンの表示にあります。"),
    C("c-muumuu-seats", "muumuu", "ムームードメイン Google Workspace 20シート以上の割引(終了日)", "2026-12-31", "2026-12-31", f"{jpd('2026-12-31')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-25",
      note="20から300シートの新規の年間契約が対象です。条件は、キャンペーンの表示にあります。"),
]

# 2026-11-29 daily run.
EXTRA_CONFIRMED += [
    C("c-jtb-bf", "jtb", "JTB ブラックフライデー 2026", "2026-11-17", "2026-12-01", _span("2026-11-17", "2026-12-01"), "", src=SRC_PAGE, checked="2026-11-29",
      note="予約の期間です。対象の出発日は企画ごとに違い、2027年3月31日(水)までのものがあります。"),
    C("c-rtravel-ss", "rtravel", "楽天トラベル スーパーSALE(先行を含む)", "2026-12-01", "2026-12-28", _span("2026-12-01", "2026-12-28", "10:00", "09:59"), "", src=SRC_PAGE, checked="2026-12-25",
      note="先行は12月1日(火)10時から12月4日(金)19時59分まで、本セールは12月4日(金)20時からです。宿泊などの予約の期間です。"),
    C("c-sony-inzone", "sonystore", "ソニーストア INZONE タイムセール", "2026-11-27", "2026-12-09", _span("2026-11-27", "2026-12-09"), "", src=PRESS2, checked="2026-12-08",
      note="ゲーミング向けのINZONEの製品が対象です。"),
    C("c-sony-ps5", "sonystore", "ソニーストア PlayStation ブラックフライデーセール", "2026-11-16", "2026-12-02", _span("2026-11-16", "2026-12-02", "", "23:59"), "", src=PRESS2, checked="2026-11-29",
      note="周辺機器やソフトが対象で、PS5の本体は対象外です。"),
    C("c-disney-bf", "disney", "ディズニーストア ブラックフライデー(通販)", "2026-11-20", "2026-12-01", _span("2026-11-20", "2026-12-01", "10:00", "09:59"), "", src=PRESS2, checked="2026-11-29",
      note="通販の期間です。店舗は11月30日(月)までです。"),
    C("c-nitori-dec", "nitori", "ニトリ 12月の値引き企画", "2026-11-27", "2026-12-31", _span("2026-11-27", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-17",
      note="対象の商品が値引きになります。下のリンクは楽天市場店で、この日程が当てはまるかは確認していません。"),
    C("c-qoo10-mega", "qoo10", "Qoo10 20%メガ割", "2026-11-20", "2026-12-02", _span("2026-11-20", "2026-12-02", "10:00", "23:59"), "", src=PRESS2, checked="2026-11-28",
      note="クーポンを使う企画です。対象と枚数の条件は、Qoo10の表示にあります。"),
    C("c-kao-fes", "kao", "花王トクトクフェス 第1弾", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31"), "", src=PRESS2, checked="2026-12-25",
      note="ドラッグストアなどで対象の商品を買うと、ポイントが増える企画です。対象の店と条件は、店ごとに違います。"),
]

# 2026-11-30 daily run.
EXTRA_CONFIRMED += [
    C("y-maker-1207", "yahoo", "Yahoo!ショッピング 12月のメーカー協賛PayPayポイント企画", "2026-12-07", "2026-12-21", _span("2026-12-07", "2026-12-21", "12:00", "01:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-17",
      note="対象の店と商品が決まっています。付与の上限などの条件があります。"),
    C("c-zozo-matsuri-3", "zozo", "本気のZOZO祭(Yahoo!ショッピングのZOZOTOWN店)", "2026-12-19", "2026-12-21", _span("2026-12-19", "2026-12-21", "00:00", "01:59"), "", src=SRC_PAGE, checked="2026-12-17",
      note="クーポンとポイントの企画です。対象者と購入額の条件があります。"),
    C("c-kaldi-fuku-net", "kaldi", "カルディ 2027年の福袋 オンラインストアの抽選申込", "2026-11-18", "2026-11-30", _span("2026-11-18", "2026-11-30", "10:00", "23:59"), "", src=PRESS2, checked="2026-11-30",
      note="食品の福袋と、オンラインストア限定のコーヒーの福袋の抽選です。"),
    C("c-kaldi-fuku-app", "kaldi", "カルディ 2027年の食品福袋 店舗受取の抽選申込", "2026-11-18", "2026-12-08", _span("2026-11-18", "2026-12-08", "00:00", "23:59"), "", src=PRESS2, checked="2026-12-08",
      note="公式アプリから、受取を希望する店を選んで申し込みます。"),
    C("c-refa-lucky", "refa", "ReFa LUCKY STAR 2026(冬のギフト企画)", "2026-11-11", "2026-12-31", _span("2026-11-11", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-25",
      note="購入額に応じて、数量限定のノベルティが付きます。内容は売り場で違います。"),
    C("c-pokecen-fuku", "pokecen", "ポケモンセンターオンライン 福袋の再販分の抽選受付(終了日)", "2026-11-30", "2026-11-30", f"{jpd('2026-11-30')}の16時59分まで(開始日は確認していません)", "", src=PRESS2, checked="2026-11-30",
      note="「ピカピカボックス2027」の再販分の抽選です。"),
    C("c-puma-cyber", "puma", "PUMA サイバーマンデーセール(終了日)", "2026-11-30", "2026-11-30", f"{jpd('2026-11-30')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-11-30",
      note="公式通販とアプリの企画です。対象はセール価格の商品などで、条件は表示にあります。"),
    C("c-xiaomi-bf", "xiaomi", "Xiaomi Hyper Black Friday 2026", "2026-11-19", "2026-12-07", _span("2026-11-19", "2026-12-07", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-11-30",
      note="売り場によって期間が違います。"),
    C("c-buyma-bf", "buyma", "BUYMA BLACK FRIDAY 2026", "2026-11-25", "2026-12-01", _span("2026-11-25", "2026-12-01", "12:00", "23:59"), "", src=SRC_PAGE, checked="2026-11-30",
      note="海外ファッションの通販の企画です。"),
    C("c-depaco-bf", "depaco", "DEPACO ブラックフライデー", "2026-11-13", "2026-12-01", _span("2026-11-13", "2026-12-01", "10:00", "10:00"), "", src=SRC_PAGE, checked="2026-11-30",
      note="大丸松坂屋の化粧品の通販の企画です。"),
    C("c-loft-bf", "loft", "ロフト ブラックフライデー", "2026-11-19", "2026-11-30", _span("2026-11-19", "2026-11-30"), "", src=SRC_PAGE, checked="2026-11-30",
      note="11月24日(火)以降はアプリ会員向けです。一部の店は対象外です。"),
    C("c-dospara-ssd", "dospara", "ドスパラ 対象パソコンのSSD容量アップ値引き(終了日)", "2026-12-18", "2026-12-18", f"{jpd('2026-12-18')}の10時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-17",
      note="対象の新品パソコンで、SSDを500GBから1TBに増やすときの値引きです。"),
    C("c-dospara-amd-year", "dospara", "ドスパラ AMD 年末大感謝祭 2026(購入対象は終了日まで)", "2026-12-26", "2026-12-26", f"{jpd('2026-12-26')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-21",
      note="ドスパラのキャンペーン一覧で、購入対象期間が12月26日(土)までとされている企画です。景品の応募などの終了は2027年1月16日(土)と表示されています。対象の商品や条件は、同じ一覧に書かれています。"),
    C("c-dospara-galleria-winter", "dospara", "ドスパラ GALLERIA WINTER CAMPAIGN(終了日)", "2027-01-05", "2027-01-05", f"{jpd('2027-01-05')}の10時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-21",
      note="ゲーミングPC GALLERIA の冬の企画です。対象の機種や特典は、ドスパラのキャンペーン一覧に書かれています。"),
    C("c-anamall-bf", "anamall", "ANA Mall ブラックフライデー", "2026-11-20", "2026-11-30", _span("2026-11-20", "2026-11-30", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-11-30",
      note="タイムセールの第2弾は、11月25日(水)10時からです。"),
]

# 2026-12-01 の朝の更新
EXTRA_CONFIRMED += [
    C("c-muumuu-gws12", "muumuu", "ムームードメイン Google Workspace 割引キャンペーン(12月)", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-20",
      note="期間中の新規契約が対象です。条件は、ムームードメインのキャンペーンの表示にあります。"),
    C("c-expedia-bf-all", "expedia", "エクスペディア ブラックフライデーセール 2026(国内・海外の宿泊)", "2026-11-17", "2026-12-03", _span("2026-11-17", "2026-12-03", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-01",
      note="予約の期間で、時刻は宿泊施設の現地時間です。旅行の期間は2027年12月30日までです。"),
    C("c-minisforum-cm", "minisforum", "MINISFORUM サイバーマンデー", "2026-11-30", "2026-12-07", _span("2026-11-30", "2026-12-07"), "", src=SRC_PAGE, checked="2026-12-01",
      note="公式通販の企画です。対象と条件は、MINISFORUMの表示にあります。"),
    C("c-pana-nenmatsu", "panasonic", "パナソニックストア 年末感謝祭", "2026-11-27", "2027-01-11", _span("2026-11-27", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-19",
      note="クーポンの企画です。終わる日は商品の分類で違い、12月20日、22日、24日、27日、2027年1月11日などがあります。"),
    C("c-canon-nenmatsu", "canon", "キヤノンオンラインショップ 2026年 年末感謝祭", "2026-11-09", "2026-12-28", _span("2026-11-09", "2026-12-28"), "", src=SRC_PAGE, checked="2026-12-25",
      note="対象と条件は、キヤノンの表示にあります。"),
    C("c-nintendo-holiday", "nintendo", "Nintendo Store ホリデーキャンペーン", "2026-11-18", "2026-12-17", _span("2026-11-18", "2026-12-17", "08:00", "23:59"), "", src=PRESS2, checked="2026-12-17",
      note="Nintendo Switch 2の本体を買うと、購入特典が付きます。"),
    C("c-ps-saimatsu", "playstation", "PlayStation Store 歳末感謝セール(終了日)", "2026-12-21", "2026-12-21", f"{jpd('2026-12-21')}まで(開始日は確認していません)", "", src=PRESS2, checked="2026-12-17",
      note="作品によって、終了日が違う場合があります。"),
    C("c-sqex-dec", "squareenix", "スクエニ DECEMBER SALE(終了日)", "2026-12-21", "2026-12-21", f"{jpd('2026-12-21')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-17",
      note="ニンテンドーのストアに出ているセールです。作品によって、終了日が違う場合があります。"),
    C("c-levis-holiday", "levis", "リーバイス Holiday Special Week 2026", "2026-12-01", "2026-12-14", _span("2026-12-01", "2026-12-14"), "", src=SRC_PAGE, checked="2026-12-09",
      note="公式オンラインストアの企画です。対象と条件は、リーバイスの表示にあります。"),
    C("c-jbl-winter", "jbl", "JBL・AKG ウィンター・セール 2026", "2026-11-27", "2026-12-09", _span("2026-11-27", "2026-12-09"), "", src=PRESS2, checked="2026-12-09",
      note="対象の製品と売り場は、メーカーの案内にあります。"),
]

# 2026-12-01 の朝の更新(2回目)
EXTRA_CONFIRMED += [
    C("c-yogibo-xmas", "yogibo", "Yogibo クリスマスセール", "2026-12-01", "2026-12-26", f"実店舗は{jpd('2026-12-01', True)}から{jpd('2026-12-25')}まで、公式オンラインストアは{jpd('2026-12-26')}の8時59分まで", "", src=SRC_PAGE, checked="2026-12-25",
      note="売り場によって、終わる日が違います。"),
    C("c-yoshinoya-nenmatsu", "yoshinoya", "吉野家 年末感謝祭(アプリのクーポン)", "2026-12-01", "2026-12-28", _span("2026-12-01", "2026-12-28", "", "24:00"), "", src=SRC_PAGE, checked="2026-12-25",
      note="週ごとに内容が替わるアプリ限定のクーポンです。一部の店は対象外です。"),
    C("c-gindako-nenmatsu", "gindako", "築地銀だこ 年末大感謝祭", "2026-12-02", "2026-12-06", _span("2026-12-02", "2026-12-06"), "", src=SRC_PAGE, checked="2026-12-01",
      note="日によって内容が違います。一部の店は対象外です。"),
    C("c-decencia-holiday", "decencia", "ディセンシア ホリデースペシャルキャンペーン 2026", "2026-11-10", "2026-12-25", _span("2026-11-10", "2026-12-25"), "", src=SRC_PAGE, checked="2026-12-17",
      note="公式通販と一部の店舗の企画です。対象のセットがあります。"),
    C("c-iittala-xmas", "iittala", "イッタラ・アラビア公式オンライン クリスマスキャンペーン(購入特典)", "2026-10-30", "2026-12-25", _span("2026-10-30", "2026-12-25"), "", src=SRC_PAGE, checked="2026-12-25",
      note="購入額の条件を満たすと特典が付きます。なくなり次第終了します。"),
    C("c-jalan-couponfes", "jalan", "じゃらんクーポンフェス(クーポンの配布)", "2026-11-05", "2026-12-04", _span("2026-11-05", "2026-12-04"), "", src=SRC_PAGE, checked="2026-12-01",
      note="配布の期間は予定です。最後の回は11月26日からです。"),
]

# 2026-12-08 の朝の更新
EXTRA_CONFIRMED += [
    C("c-uniqlo-saimatsu", "uniqlo", "ユニクロ 歳末セール(期間限定価格)", "2026-12-04", "2026-12-10", _span("2026-12-04", "2026-12-10"), "", src=SRC_PAGE, checked="2026-12-08",
      note="対象の商品と条件は、ユニクロの表示にあります。"),
    C("c-fmv-xmas", "fmv", "FMV Store クリスマスセール", "2026-12-02", "2026-12-23", _span("2026-12-02", "2026-12-23", "14:00", "14:00"), "", src=SRC_PAGE, checked="2026-12-17",
      note="くじで割引クーポンが当たる企画があります。"),
    C("c-nec-saimatsu", "nec", "NEC Direct 歳末セール(終了日)", "2026-12-24", "2026-12-24", f"{jpd('2026-12-24')}の15時まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-17",
      note="NECの直販サイトの企画です。商品ごとに終了日が違うものがあります。"),
    C("c-dospara-memory", "dospara", "ドスパラ メモリ32GBへのアップグレード半額(終了日)", "2026-12-25", "2026-12-25", f"{jpd('2026-12-25')}の10時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-25",
      note="対象の新品パソコンで、16GBから32GBにする費用が半額です。"),
    C("c-lenovo-winter", "lenovo", "レノボ 冬のボーナスセール(終了日)", "2026-12-24", "2026-12-24", f"{jpd('2026-12-24')}まで(開始日は確認していません)", "", src=PRESS2, checked="2026-12-17",
      note="対象と条件は、レノボの表示にあります。"),
    C("c-fuji-instax", "fujifilm", "instax チェキ デジタルギフトプレゼントキャンペーン", "2026-11-26", "2027-01-31", _span("2026-11-26", "2027-01-31"), "", src=SRC_PAGE, checked="2026-12-25",
      note="購入期間です。応募の締め切りは、2027年1月31日です。"),
    C("c-ps5-mhwilds", "playstation", "PS5・PS Portal 購入キャンペーン(ゲームの割引クーポン)", "2026-12-03", "2027-01-10", _span("2026-12-03", "2027-01-10"), "", src=PRESS2, checked="2026-12-25",
      note="モンスターハンターワイルズを割引で買えるクーポンが付きます。なくなり次第終了します。"),
    C("c-capcom-winter", "capcom", "CAPCOM WINTER SALE(終了日)", "2027-01-08", "2027-01-08", f"{jpd('2027-01-08')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-23",
      note="売り場によって終了日が違います。"),
    C("c-sega-dec", "sega", "セガ・アトラス 12月のセール(終了日)", "2026-12-21", "2026-12-21", f"{jpd('2026-12-21')}まで(開始日は確認していません)", "", src=PRESS2, checked="2026-12-17",
      note="売り場や作品によって、終了日が違う場合があります。"),
    C("c-omsystem-xmas", "omsystem", "OM SYSTEM STORE クリスマスセール2026(終了日)", "2026-12-24", "2026-12-24", f"{jpd('2026-12-24')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-17",
      note="直販サイトの企画です。限定のカメラとレンズのセットがあります。"),
    C("c-sharp-happybag", "sharp", "COCORO STORE 2027年の福袋とクーポン", "2026-12-01", "2027-01-11", _span("2026-12-01", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-25",
      note="シャープの直販サイトの企画です。福袋に使えるクーポンがあります。"),
]

# 2026-12-09 の朝の更新
EXTRA_CONFIRMED += [
    C("c-expedia-nenmatsu", "expedia", "エクスペディア 国内年末特大セール", "2026-12-10", "2026-12-21", _span("2026-12-10", "2026-12-21"), "", src="広告主(エクスペディア)の案内", checked="2026-12-17",
      note="国内の宿泊の予約の期間です。宿泊の期間は2027年3月31日(水)までです。12月10日(木)から12日(土)は、3日間だけの企画があります。"),
    C("c-sony-wf1000xm6", "sonystore", "ソニーストア WF-1000XM6 タイムセール", "2026-11-27", "2026-12-23", _span("2026-11-27", "2026-12-23", "", "23:59"), "", src=PRESS2, checked="2026-12-17",
      note="完全ワイヤレスイヤホンの1機種が対象です。"),
    C("c-owndays-xmas", "owndays", "OWNDAYS Happy Christmas Campaign 2026", "2026-12-04", "2026-12-25", _span("2026-12-04", "2026-12-25", "10:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-17",
      note="通販だけの企画です。第2弾のセールは、12月10日(木)10時からです。"),
    C("c-wacoal-xmas", "wacoal", "ワコールウェブストア クリスマスキャンペーン 2026", "2026-11-25", "2026-12-27", _span("2026-11-25", "2026-12-27", "15:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-25",
      note="プレゼントの第1弾は12月13日(日)まで、第2弾は12月17日(木)15時からです。"),
    C("c-xprice-saimatsu", "xprice", "XPRICE 歳末大感謝祭", "2026-12-03", "2026-12-24", _span("2026-12-03", "2026-12-24", "12:00", "12:00"), "", src=SRC_PAGE, checked="2026-12-17",
      note="家電の通販の企画です。対象と条件は、XPRICEの表示にあります。"),
    C("c-global-xmas", "global", "GLOBAL(吉田金属工業) クリスマスキャンペーン", "2026-11-10", "2026-12-24", _span("2026-11-10", "2026-12-24", "10:00", "15:00"), "", src=SRC_PAGE, checked="2026-12-17",
      note="包丁の企画です。終わる時刻までの注文が対象です。"),
    C("c-kinokuniya-xmas", "kinokuniya", "紀伊國屋書店 クリスマス ポイント2倍", "2026-12-14", "2026-12-25", _span("2026-12-14", "2026-12-25"), "", src=SRC_PAGE, checked="2026-12-22",
      note="本のポイントの企画です。対象と条件は、紀伊國屋書店の表示にあります。"),
    C("y-lion-1207", "yahoo", "Yahoo!ショッピング ライオン商品の割引クーポン", "2026-12-07", "2026-12-20", _span("2026-12-07", "2026-12-20", "12:00", "23:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-17",
      note="注文金額の条件があります。"),
    C("y-cocacola-1207", "yahoo", "Yahoo!ショッピング コカ・コーラ対象商品のPayPayポイント企画", "2026-12-07", "2026-12-21", _span("2026-12-07", "2026-12-21", "12:00", "01:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-17",
      note="最大+15%です。エントリーと、注文金額の条件があります。"),
    C("y-week-cosme-1209", "yahoo", "Yahoo!ショッピング 週替わりクーポン(コスメ・美容・ヘアケア)", "2026-12-09", "2026-12-15", _span("2026-12-09", "2026-12-15", "00:00", "23:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-14",
      note="対象の店と条件は、クーポンの表示にあります。"),
    C("y-week-food-1216", "yahoo", "Yahoo!ショッピング 週替わりクーポン(食品)", "2026-12-16", "2026-12-22", _span("2026-12-16", "2026-12-22", "00:00", "23:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-17",
      note="対象の店と条件は、クーポンの表示にあります。"),
    C("y-red-1207", "yahoo", "Yahoo!ショッピング ReD対象商品のPayPayポイント企画", "2026-12-07", "2026-12-21", _span("2026-12-07", "2026-12-21", "12:00", "01:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-19",
      note="最大+5%です。エントリーと、注文金額の条件があります。"),
    C("y-mytrex-1207", "yahoo", "Yahoo!ショッピング MYTREX対象商品のPayPayポイント企画", "2026-12-07", "2026-12-21", _span("2026-12-07", "2026-12-21", "12:00", "01:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-19",
      note="最大+5%です。エントリーと、注文の条件があります。"),
    C("y-gift-1205", "yahoo", "Yahoo!ショッピング 「ギフトで贈る」の抽選企画", "2026-12-05", "2026-12-25", _span("2026-12-05", "2026-12-25", "12:00", "23:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-23",
      note="抽選で、先着順です。注文金額の条件があります。"),
    C("y-voucher-1201", "yahoo", "Yahoo!ショッピング ヤフーショッピング商品券キャンペーン", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31"), "/yahoo/", src=SRC_PAGE, checked="2026-12-23",
      note="増額率は、日によって違います。"),
    C("y-clean-1211", "yahoo", "Yahoo!ショッピング クリーニング・タイヤ取付などのカテゴリクーポン", "2026-12-11", "2026-12-20", _span("2026-12-11", "2026-12-20", "10:00", "23:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-10",
      note="対象の店と条件は、クーポンの表示にあります。"),
    C("y-pg-1214", "yahoo", "Yahoo!ショッピング P&G対象商品の割引クーポン", "2026-12-14", "2026-12-27", _span("2026-12-14", "2026-12-27", "12:00", "23:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-23",
      note="対象者限定です。注文金額の条件があります。"),
    C("y-week-fashion-1223", "yahoo", "Yahoo!ショッピング 週替わりクーポン(ファッション)", "2026-12-23", "2026-12-29", _span("2026-12-23", "2026-12-29", "00:00", "23:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-23",
      note="対象の店と条件は、クーポンの表示にあります。"),
    C("c-ark-saimatsu", "ark", "アーク 歳末大感謝祭 2026", "2026-12-04", "2026-12-30", _span("2026-12-04", "2026-12-30", "17:00", "23:59"), "", src=PRESS2, checked="2026-12-19",
      note="BTOパソコンの企画です。対象と条件は、アークの表示にあります。"),
    C("c-asus-flash-1207", "asus", "ASUS Store フラッシュセール", "2026-12-07", "2026-12-21", _span("2026-12-07", "2026-12-21", "", "09:00"), "", src=SRC_PAGE, checked="2026-12-19",
      note="対象のパソコンの特価です。"),
    C("c-yodobashi-matome", "yodobashi", "ヨドバシ.com ブラックフライデー家電まとめ買いキャンペーン", "2026-11-20", "2026-12-13", _span("2026-11-20", "2026-12-13"), "", src=SRC_PAGE, checked="2026-12-10",
      note="対象の家電の同時購入で、ゴールドポイントがもらえます。"),
    C("c-yodobashi-health", "yodobashi", "ヨドバシ.com 冬の理美容・健康家電スペシャルDAY", "2026-11-20", "2027-01-11", _span("2026-11-20", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-21",
      note="対象商品の購入で、ゴールドポイントがもらえます。"),
    C("c-yamaha-winter", "yamaha", "ヤマハ 冬の感謝祭プレゼントキャンペーン 2026-2027", "2026-11-24", "2027-01-31", _span("2026-11-24", "2027-01-31", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-31",
      note="抽選のプレゼント企画です。"),
    C("c-rmobile-majitoku", "rmobile", "楽天モバイル×楽天カード マジ得フェスティバル", "2026-11-20", "2026-12-21", _span("2026-11-20", "2026-12-21", "10:00", "10:00"), "", src=SRC_PAGE, checked="2026-12-19",
      note="楽天カード会員の初めての申し込みが対象です。条件があります。"),
    C("c-geo-xmas", "geo", "ゲオ クリスマスSALE 2026", "2026-12-12", "2026-12-25", _span("2026-12-12", "2026-12-25"), "", src=PRESS2, checked="2026-12-19",
      note="ゲーム関連のセールです。"),
    C("c-aladdin-winter", "aladdin", "アラジン 2026アラジンキャンペーン(冬の感謝祭)", "2026-11-14", "2026-12-31", _span("2026-11-14", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-23",
      note="抽選のプレゼント企画です。"),
    C("c-krups-cb", "tfal", "COFFEE CRUSH 日本上陸記念 キャッシュバックキャンペーン(KRUPS)", "2026-11-09", "2027-01-08", _span("2026-11-09", "2027-01-08", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-31",
      note="先着の企画です。対象と条件は、ティファールの表示にあります。"),
    C("c-moto-tradein", "motorola", "モトローラ公式ストア 下取り額の上乗せキャンペーン", "2026-10-15", "2026-12-31", _span("2026-10-15", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-23",
      note="新品の購入が対象です。"),
    C("c-dyson-oosouji", "dyson", "ダイソン 年末大掃除キャンペーン(終了日)", "2026-12-14", "2026-12-14", f"{jpd('2026-12-14')}の10時まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-10",
      note="公式通販の企画です。"),
    C("c-abcmart-clearance", "abcmart", "ABC-MART MEGA CLEARANCE SALE(終了日)", "2026-12-26", "2026-12-26", f"{jpd('2026-12-26')}の9時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-20",
      note="公式通販の企画です。"),
]

# 2026-12-11 の朝の更新(各社のセール・特典)
EXTRA_CONFIRMED += [
    C("c-aoki-coupon-1225", "aoki", "AOKI 店舗で使えるクーポン(終了日)", "2026-12-25", "2026-12-25", f"{jpd('2026-12-25', True)}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-23",
      note="オンラインショップは対象外です。条件は、AOKIの表示にあります。"),
    C("r-xmas-point4", "rakuten", "楽天市場 クリスマス特集 ポイント最大10倍(第4弾)", "2026-12-11", "2026-12-26", _span("2026-12-11", "2026-12-26", "10:00", "09:59"), "/rakuten/", src=SRC_PAGE, checked="2026-12-22",
      note="特集の対象商品が対象です。条件は、特集ページの表示にあります。"),
    C("c-frontier-bonus", "frontier", "FRONTIER 冬のボーナスセール", "2026-12-04", "2026-12-11", _span("2026-12-04", "2026-12-11", "15:00", "15:00"), "", src=SRC_PAGE, checked="2026-12-11",
      note="受注生産のパソコンの企画です。"),
    C("r-iris-stamp", "rakuten", "アイリスプラザ楽天市場店 スタンプラリー", "2026-11-02", "2026-12-31", _span("2026-11-02", "2026-12-31", "10:00", "09:59"), "/rakuten/", src=SRC_PAGE, checked="2026-12-23",
      note="エントリーが必要です。対象額以上の買い物の回数で、ポイントの倍率が上がります。"),
    C("c-nell-winter", "nell", "NELL WINTER SALE 2026", "2026-12-07", "2026-12-20", _span("2026-12-07", "2026-12-20", "10:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-19",
      note="寝具などが対象です。一部の商品は対象外です。"),
    C("c-sixpad-holiday", "mtg", "SIXPAD ホリデーキャンペーン", "2026-12-01", "2026-12-24", _span("2026-12-01", "2026-12-24", "", ""), "", src=SRC_PAGE, checked="2026-12-19",
      note="対象の商品と特典は、MTGの表示にあります。"),
    C("c-xdomain-jp", "xdomain", "XServerドメイン .jpドメインの割引キャンペーン", "2026-11-06", "2027-01-29", _span("2026-11-06", "2027-01-29", "12:00", "17:00"), "", src=SRC_PAGE, checked="2027-01-01",
      note=".jpドメインの新規取得が対象です。"),
    C("y-gourmet-1201", "yahoo", "Yahoo!ショッピング グルメクーポン", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31", "00:00", "23:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-23",
      note="食品の対象商品が対象です。"),
    C("y-kcosme-1213", "yahoo", "Yahoo!ショッピング 韓国コスメの割引クーポン", "2026-12-13", "2026-12-21", _span("2026-12-13", "2026-12-21", "00:00", "01:59"), "/yahoo/", src=SRC_PAGE, checked="2026-12-11",
      note="対象の店と条件は、クーポンの表示にあります。"),
    C("c-shiseido-retinol", "shiseido", "資生堂オンラインストア 化粧液の予約キャンペーン(終了日)", "2026-12-23", "2026-12-23", f"{jpd('2026-12-23', True)}の16時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-23",
      note="対象の商品を予約すると、特製サイズが付きます。"),
    C("c-msi-winter", "msi", "MSI 2026年 冬の大感謝祭", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31"), "", src=PRESS2, checked="2026-12-19",
      note="購入期間です。応募の締め切りは、2027年1月7日(木)です。対象の製品が決まっていて、特典には先着と抽選があります。"),
    C("c-shiseido-lipbomb", "shiseido", "資生堂オンラインストア リップグロウボム購入キャンペーン(終了日)", "2027-01-08", "2027-01-08", f"{jpd('2027-01-08', True)}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-23",
      note="エントリーと購入の条件を満たすと、プレゼントがあります。"),
]

# 2026-12-12 の更新(持ち越しの確認)
EXTRA_CONFIRMED += [
    C("c-nojima-fukubukuro", "nojima", "ノジマオンライン 2027新春福袋の事前抽選", "2026-12-01", "2026-12-13", _span("2026-12-01", "2026-12-13", "", "23:59"), "", src=PRESS2, checked="2026-12-12",
      note="抽選の受付の期間です。条件は、ノジマオンラインの表示にあります。"),
    C("c-edion-coupon-1213", "edion", "エディオンネットショップ クーポンセール(終了日)", "2026-12-13", "2026-12-13", f"{jpd('2026-12-13')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-12",
      note="対象の商品と条件は、エディオンネットショップの表示にあります。"),
    C("c-edion-point-1220", "edion", "エディオンネットショップ ポイント還元キャンペーン(12月20日まで)", "2026-12-12", "2026-12-20", _span("2026-12-12", "2026-12-20", "09:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-14",
      note="対象と上限は、エディオンネットショップの表示にあります。"),
    C("c-edion-regza-1223", "edion", "エディオンネットショップ REGZAセール(終了日)", "2026-12-23", "2026-12-23", f"{jpd('2026-12-23')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-21",
      note="対象の商品は、エディオンネットショップの表示にあります。"),
]

# 2026-12-13 の更新
EXTRA_CONFIRMED += [
    C("c-google-holiday", "google", "Googleストア ホリデーセール", "2026-12-11", "2026-12-29", _span("2026-12-11", "2026-12-29", "09:00", "23:59"), "", src=PRESS2, checked="2026-12-21",
      note="Googleストアのホリデーセールで、Pixel 11 Pro などが値引きされます。在庫がなくなり次第終了する特典もあります。"),
    C("c-abcmart-yearend", "abcmart", "ABC-MART 年末在庫一掃SALE", "2026-12-10", "2026-12-25", _span("2026-12-10", "2026-12-25"), "", src=SRC_OFFICIAL, checked="2026-12-23",
      note="ABC-MARTの店舗と通販が対象の年末在庫一掃SALEです。店舗により開始日が異なり、MEGA CLEARANCE SALEとは別の企画です。"),
    C("c-ikea-winter", "ikea", "IKEA ウィンターセール", "2026-12-03", "2026-12-28", _span("2026-12-03", "2026-12-28"), "", src=SRC_PAGE, checked="2026-12-21",
      note="IKEAのウィンターセールで、対象商品が10〜60%オフになります。"),
    C("c-bic-jumbo", "bic", "ビックカメラ 年末ビックジャンボ(抽選)", "2026-11-13", "2026-12-31", _span("2026-11-13", "2026-12-31"), "", src=PRESS2, checked="2026-12-21",
      note="ビックカメラの年末の抽選企画で、合計1万円(税込)以上の購入が条件です。ビックカメラのアプリから応募します。"),
    C("c-pckoubou-bonus", "pckoubou", "パソコン工房 超ボーナスセール", "2026-12-04", "2026-12-18", _span("2026-12-04", "2026-12-18", "16:00", "11:59"), "", src=SRC_PAGE, checked="2026-12-17",
      note="パソコン工房の超ボーナスセールです。WEBのパーツは12月12日12時から対象で、店舗は12月18日の閉店までです。"),
    C("c-frontier-bonus-2", "frontier", "FRONTIER 冬のボーナスセール(12月11日15時から)", "2026-12-11", "2026-12-18", _span("2026-12-11", "2026-12-18", "15:00", "15:00"), "", src=SRC_PAGE, checked="2026-12-17",
      note="FRONTIERの冬のボーナスセールの次の回です。前の回は12月11日15時に終わりました。"),
    C("c-dell-rewards", "dell", "デル Dell Rewards の期間限定特典(終了日)", "2026-12-22", "2026-12-22", f"{jpd('2026-12-22')}の6時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-13",
      note="デルの会員プログラム Dell Rewards の期間限定の特典です。新規登録でポイントが2倍になり、税抜15万円以上のカートには6%分のポイントが付きます。"),
    C("c-mouse-store-bonus", "mouse", "マウスコンピューター 直営店の冬のボーナスセール", "2026-11-20", "2026-12-31", _span("2026-11-20", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-23",
      note="マウスコンピューターの直営店で開く、店舗限定の冬のボーナスセールです。"),
    C("c-onamae-transfer", "onamae", "お名前.com ドメイン移管の全額キャッシュバック", "2026-11-30", "2026-12-28", _span("2026-11-30", "2026-12-28", "12:00", "12:00"), "", src=SRC_PAGE, checked="2026-12-20",
      note="お名前.comのドメイン移管全額キャッシュバックです。クレジットカード払いが条件で、国内事業者から移管する.com、.net、汎用JP、都道府県型JPが10件まで対象です。"),
    C("c-lg-oled-cb", "lg", "LG 有機ELモニター キャッシュバックキャンペーン", "2026-11-20", "2026-12-31", _span("2026-11-20", "2026-12-31"), "", src=SRC_OFFICIAL, checked="2026-12-23",
      note="対象の有機ELモニターのキャッシュバックは表示期間が購入期間で、応募締め切りは2027年1月31日です。"),
    C("c-bne-winter", "bandainamco", "バンダイナムコ ダウンロード版セール(12月27日まで)", "2026-11-30", "2026-12-27", _span("2026-11-30", "2026-12-27"), "", src=SRC_OFFICIAL, checked="2026-12-23",
      note="バンダイナムコのダウンロード版セールです。PlayStationは12月14日まで、Nintendo Switchは12月27日までです。"),
    C("c-bne-nintendo-jan", "bandainamco", "バンダイナムコ ダウンロード版セール(Nintendo Store、1月11日まで)", "2026-12-16", "2027-01-11", _span("2026-12-16", "2027-01-11"), "", src=SRC_OFFICIAL, checked="2026-12-22", note="バンダイナムコエンターテインメントの発表では、Nintendo SwitchとNintendo Switch 2のダウンロード版が対象です。開始と終了の時刻は発表に書かれていません。"),
    C("c-aoyama-saimatsu", "aoyama", "洋服の青山 歳末バーゲン(終了日)", "2026-12-20", "2026-12-20", f"{jpd('2026-12-20')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-13",
      note="洋服の青山の歳末バーゲンで、最大半額になります。オンラインストアは12月21日9時59分までです。"),
    C("c-joshin-saimatsu", "joshin", "Joshin web 歳末大感謝SALE", "2026-12-05", "2026-12-19", _span("2026-12-05", "2026-12-19", "10:00", "09:59"), "", src=SRC_PAGE, checked="2026-12-14",
      note="Joshin webの歳末大感謝SALEで、数量限定の商品があります。"),
    C("c-joshin-coupon-1214", "joshin", "Joshin web 事前にコードを入力するwebクーポン", "2026-12-11", "2026-12-14", _span("2026-12-11", "2026-12-14", "17:00", "01:59"), "", src=SRC_PAGE, checked="2026-12-13",
      note="Joshin webショップ限定です。対象商品で購入額別のwebクーポンが使えます。事前のコード入力が必要で、一部商品は対象外です。"),
    C("c-pckoubou-amd", "pckoubou", "パソコン工房 怒涛のAMD祭(終了日)", "2026-12-31", "2026-12-31", f"{jpd('2026-12-31')}の10時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-21",
      note="パソコン工房の「怒涛のAMD祭」では、対象のBTOパソコンが値引きになります。"),
    C("c-pckoubou-upgrade", "pckoubou", "パソコン工房 冬の超お得アップグレード還元祭", "2026-12-04", "2026-12-17", _span("2026-12-04", "2026-12-17", "", "10:59"), "", src=SRC_PAGE, checked="2026-12-17",
      note="WEB・ビジネスご優待会員が指定パソコンを買い、対象品を追加するとWEBポイントが還元されます。上記期間はWEB通販で、店舗は12月16日閉店までです。"),
    C("c-edion-fukubukuro", "edion", "エディオンネットショップ 福袋の抽選受付", "2026-12-04", "2026-12-14", _span("2026-12-04", "2026-12-14", "", "23:59"), "", src=PRESS2, checked="2026-12-13",
      note="エディオンの福袋の抽選受付で、当選発表は12月22日です。"),
]

# 2026-12-14 の更新
EXTRA_CONFIRMED += [
    C("r-fashion-early-winter", "rakuten", "Rakuten Fashion Early Winter SALE", "2026-12-11", "2026-12-18", _span("2026-12-11", "2026-12-18", "10:00", "09:59"), "/rakuten/", src=SRC_PAGE, checked="2026-12-17",
      note="Rakuten FashionのEarly Winter SALEは12月11日10時から18日9時59分までです。次回は12月24日10時から31日23時59分までの予定です。"),
    C("r-oseibo-point10", "rakuten", "楽天市場 お歳暮・冬ギフト ポイント最大10倍(最終期間)", "2026-12-14", "2026-12-29", _span("2026-12-14", "2026-12-29", "10:00", "09:59"), "/rakuten/", src=SRC_PAGE, checked="2026-12-23",
      note="楽天市場のお歳暮・冬ギフトです。対象の贈答品はポイントが最大10倍になり、エントリーは不要です。"),
    C("r-oseibo-weekend", "rakuten", "楽天市場 お歳暮・冬ギフト 週末限定ポイント15倍", "2026-12-18", "2026-12-21", _span("2026-12-18", "2026-12-21", "10:00", "09:59"), "/rakuten/", src=SRC_PAGE, checked="2026-12-14",
      note="楽天市場のお歳暮・冬ギフトの週末限定です。対象品のみポイントが15倍になり、エントリーは不要です。"),
    C("r-books-pointup", "rakuten", "楽天ブックス ポイント最大10倍キャンペーン(12月)", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31", "", "23:59"), "/rakuten/", src=SRC_PAGE, checked="2026-12-23",
      note="楽天ブックスでは、在庫がある本や雑誌が対象です。条件を満たすとポイントが最大10倍になります。"),
    C("c-rmobile-chotoku", "rmobile", "楽天モバイル超得祭", "2026-12-01", "2026-12-28", _span("2026-12-01", "2026-12-28", "10:00", "09:59"), "", src=SRC_PAGE, checked="2026-12-23",
      note="楽天モバイルの超得祭です。契約者向けのクーポンや抽選があり、企画ごとに期限が異なります。"),
    C("y-xmas-coupon-2026", "yahoo", "Yahoo!ショッピング クリスマス特集クーポン(終了日)", "2026-12-25", "2026-12-25", f"{jpd('2026-12-25')}まで(開始日は確認していません)", "/yahoo/", src=SRC_PAGE, checked="2026-12-23",
      note="Yahoo!ショッピングのクリスマス特集です。対象ストアで使える割引クーポンを先着で配り、12月17日と22日にも新しいクーポンが始まります。"),
    C("c-atcosme-hatsuuri-yoyaku", "atcosme", "@cosme 初売り2027の事前予約販売", "2026-12-15", "2026-12-25", _span("2026-12-15", "2026-12-25", "12:00", "15:59"), "", src=SRC_PAGE, checked="2026-12-22",
      note="@cosmeの通販では、2027年の初売りセットを先に予約できます。"),
    C("c-odakyu-fukubukuro", "odakyu", "小田急百貨店 2027年福袋のオンライン予約", "2026-11-01", "2026-12-20", _span("2026-11-01", "2026-12-20", "10:00", ""), "", src=SRC_PAGE, checked="2026-12-14",
      note="小田急百貨店の通販の2027年福袋の予約です。数量限定で、お届け日は商品によって異なります。"),
    C("c-mos-fukubukuro", "mos", "モスバーガー 2027冬福袋のネット予約", "2026-11-25", "2026-12-24", _span("2026-11-25", "2026-12-25", tb="02:00"), "", src=SRC_PAGE, checked="2026-12-23",
      note="モスバーガーの2027冬福袋のネット予約です。コラボの福袋で、受け取りは12月30日から1月11日までです。"),
    C("c-dynabook-newyear", "dynabook", "Dynabook Direct 年末年始セール", "2026-12-11", "2027-01-12", _span("2026-12-11", "2027-01-12", "14:00", "14:00"), "", src=SRC_PAGE, checked="2027-01-01",
      note="Dynabook Directの年末年始セールです。会員登録が必要で、対象のノートパソコンが会員価格からさらに値引きになります。"),
    C("c-maarket-winter", "maarket", "MAARKET WINTER SALE 2026", "2026-12-04", "2027-01-03", _span("2026-12-04", "2027-01-03", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-31",
      note="MAARKETの冬のセールです。生活雑貨の店舗と通販が対象で、店舗は12月28日から1月3日まで休みです。"),
    C("c-asus-zenbook-gift", "asus", "ASUS Zenbook 選べるデジタルギフトキャンペーン", "2026-10-07", "2027-01-11", _span("2026-10-07", "2027-01-11", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-31",
      note="ASUSのZenbookの対象製品を購入して応募すると、デジタルギフトがもらえます。応募の締め切りは1月24日です。"),
    C("c-regza-debut", "regza", "レグザ 新商品デビューキャンペーン", "2026-11-18", "2027-01-25", _span("2026-11-18", "2027-01-25"), "", src=SRC_PAGE, checked="2026-12-23",
      note="レグザの新商品デビューキャンペーンは、対象の新商品を買って応募します。応募の締め切りは2月24日です。"),
    C("c-pokecen-holiday", "pokecen", "ポケモンセンターオンライン いっしょにホリデー！", "2026-11-20", "2027-01-11", _span("2026-11-20", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-23",
      note="ポケモンセンターオンラインのホリデー企画です。一定の金額以上の買い物でもらえる特典があります。"),
    C("c-steam-winter", "steam", "Steam ウィンターセール2026", "2026-12-18", "2027-01-05", f"{jpd('2026-12-18', True)}から{jpd('2027-01-05', True)}の3時まで", "", src=SRC_PAGE, checked="2027-01-01",
      note="Steamの年末の大型セールです。PC向けのゲームが値引きになり、日本時間で1月5日3時までです。"),
    C("c-dyson-xmas", "dyson", "ダイソン クリスマスセール(終了日)", "2026-12-28", "2026-12-28", f"{jpd('2026-12-28')}の10時まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-23"),
    C("c-xppen-xmas", "xppen", "XPPen クリスマスセール", "2026-12-04", "2026-12-24", _span("2026-12-04", "2026-12-24"), "", src="広告主(XPPen)の案内", checked="2026-12-23",
      note="XPPenのクリスマスセールでは、対象のペンタブレットなどが最大で半額になります。期間中の注文は返品を2027年2月4日まで受け付け、ギフトラッピングは無料です。"),
    C("c-edion-apple10", "edion", "エディオンネットショップ Apple SPECIAL 10DAYS", "2026-12-12", "2026-12-21", _span("2026-12-12", "2026-12-21"), "", src=SRC_PAGE, checked="2026-12-14"),
    C("c-edion-matome", "edion", "エディオンネットショップ 理美容・健康家電まとめ買い割セール", "2026-11-13", "2026-12-31", _span("2026-11-13", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-23"),
]

# 2026-12-15 の更新
EXTRA_CONFIRMED += [
    C("c-uniqlo-saimatsu-1211", "uniqlo", "ユニクロ 歳末大セール", "2026-12-11", "2026-12-17", _span("2026-12-11", "2026-12-17"), "", src=PRESS2, checked="2026-12-17"),
    C("c-gu-nenmatsu", "gu", "GU 年末祭", "2026-12-18", "2026-12-31", _span("2026-12-18", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-23"),
    C("c-gu-shinnen", "gu", "GU 新年祭", "2027-01-01", "2027-01-07", _span("2027-01-01", "2027-01-07"), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-sharp-app-point", "sharp", "COCORO STORE アプリ限定冬のポイントプレゼントキャンペーン", "2026-11-26", "2027-01-11", _span("2026-11-26", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-23"),
    C("c-amazon-audible-99", "amazon", "Audible プレミアムプラン 最初の3か月の割引(終了日)", "2026-12-23", "2026-12-23", f"{jpd('2026-12-23')}の23時59分まで(開始日は確認していません)", "", src=PRESS2, checked="2026-12-23"),
    C("c-kojima-saimatsu", "kojima", "コジマネット 歳末セール限定特価(終了日)", "2026-12-31", "2026-12-31", f"{jpd('2026-12-31')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-23"),
    C("c-mitsui-outlet", "mitsui", "三井アウトレットパーク SUPER OUTLET SALE", "2026-12-26", "2027-01-17", _span("2026-12-26", "2027-01-17"), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-prince-karuizawa", "prince", "軽井沢・プリンスショッピングプラザ 冬theバーゲン", "2026-12-25", "2027-01-04", _span("2026-12-25", "2027-01-04"), "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-suneast-thanks", "suneast", "SUNEAST 年末年始THANKSセール", "2026-12-11", "2027-01-31", _span("2026-12-11", "2027-01-31"), "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-musin-nenmatsu", "musin", "SHANLING・ONIX ハイエンドオーディオ年末年始セール", "2026-11-27", "2027-01-11", _span("2026-11-27", "2027-01-11", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-23"),
    C("c-tedukuri-nenmatsu", "tedukuri", "手づくりタウン 年末年始セール", "2026-12-14", "2027-01-08", _span("2026-12-14", "2027-01-08", "", "15:00"), "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-dreame-saimatsu", "dreame", "Dreame 歳末・新春ビッグセール", "2026-11-18", "2027-01-18", _span("2026-11-18", "2027-01-18", "20:00", "11:00"), "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-shokz-fukubukuro", "shokz", "Shokz福袋2027の販売", "2026-12-16", "2026-12-22", _span("2026-12-16", "2026-12-22"), "", src=SRC_PAGE, checked="2026-12-15"),
    C("c-komeri-fukubukuro", "komeri", "コメリ 2027年の予約福袋", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-23"),
    C("c-kao-getsu", "kao", "My Kao Mall 花王の月グッズが当たるプレゼントキャンペーン", "2026-11-16", "2027-01-16", _span("2026-11-16", "2027-01-16", "", "23:59"), "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-doutor-fukubukuro", "doutor", "ドトール×シナモロール 福袋2027の予約", "2026-10-30", "2026-12-25", _span("2026-10-30", "2026-12-25"), "", src=PRESS2, checked="2026-12-23"),
    C("c-dhc-wed-1216", "dhc", "DHC 第三水曜日ハッピークーポンデー", "2026-12-16", "2026-12-16", f"{jpd('2026-12-16', True)}の24時間限定", "", src=SRC_AD, checked="2026-12-15"),
    C("c-lenovo-affcoupon-1224", "lenovo", "Lenovo 期間限定特別クーポン(終了日)", "2026-12-24", "2026-12-24", f"{jpd('2026-12-24')}の23時59分まで(開始日は確認していません)", "", src="広告主(Lenovo)の案内", checked="2026-12-23"),
    C("c-yudetaro-hayawari", "yudetaro", "ゆで太郎 年越しそば・もつ煮の早割", "2026-12-01", "2026-12-25", _span("2026-12-01", "2026-12-25"), "", src=SRC_PAGE, checked="2026-12-23"),
]

# 2026-12-16 の更新
EXTRA_CONFIRMED += [
    C("c-lalaport-countdown", "lalaport", "ららぽーと カウントダウンセール", "2026-12-26", "2026-12-31", _span("2026-12-26", "2026-12-31"), "", src=PRESS2, checked="2026-12-24", note="施設によって内容が違います。"),
    C("c-lalaport-bargain-2027", "lalaport", "ららぽーとバーゲン 2027", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11"), "", src=PRESS2, checked="2026-12-24", note="施設によって内容が違います。"),
    C("c-premium-newyear-2027", "premiumoutlets", "プレミアム・アウトレット New Year Sale", "2027-01-01", "2027-01-03", _span("2027-01-01", "2027-01-03"), "", src=PRESS2, checked="2027-01-01", note="施設によって内容が違います。"),
    C("c-premium-bargain-2027", "premiumoutlets", "Premium Outlets Bargain", "2027-01-15", "2027-01-24", _span("2027-01-15", "2027-01-24"), "", src=PRESS2, checked="2026-12-24", note="施設によって内容が違います。"),
    C("c-parco-bazar-2027", "parco", "パルコグランバザール 2027冬", "2027-01-02", "2027-01-11", _span("2027-01-02", "2027-01-11"), "", src=PRESS2, checked="2026-12-24", note="施設によって内容が違います。"),
    C("c-ginzasix-sale-2027", "ginzasix", "GINZA SIX SALE", "2027-01-03", "2027-01-11", _span("2027-01-03", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-24"),
    C("c-roppongi-sale-2027", "roppongihills", "六本木ヒルズセール 2027 WINTER", "2027-01-02", "2027-01-11", _span("2027-01-02", "2027-01-11"), "", src=PRESS2, checked="2026-12-24"),
    C("c-manabe-saimatsu", "manabe", "マナベ 歳末売り尽くしセール2026", "2026-12-12", "2026-12-21", _span("2026-12-12", "2026-12-21"), "", src=SRC_PAGE, checked="2026-12-16"),
    C("c-crastina-nenmatsu", "crastina", "クラスティーナ 家具の年末セール", "2026-12-01", "2026-12-28", _span("2026-12-01", "2026-12-28"), "", src=SRC_PAGE, checked="2026-12-24"),
    C("c-ninben-fukubukuro", "ninben", "にんべん 日本橋本店 2027年福袋の事前予約", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-24"),
]

# 2026-12-16 の更新(2回目)
EXTRA_CONFIRMED += [
    C("c-uniqlo-nenmatsu", "uniqlo", "ユニクロ年末祭", "2026-12-18", "2026-12-31", _span("2026-12-18", "2026-12-31"), "", src=PRESS2, checked="2026-12-24"),
    C("c-uniqlo-shinnen", "uniqlo", "ユニクロ新年祭", "2027-01-01", "2027-01-07", _span("2027-01-01", "2027-01-07"), "", src=PRESS2, checked="2027-01-01"),
    C("c-hp-nenmatsu", "hp", "日本HP 年末大感謝祭(終了日)", "2026-12-25", "2026-12-25", f"{jpd('2026-12-25')}の12時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-24"),
    C("c-hayakawa-relay", "hayakawa", "ハヤカワ 年末年始リレーセール", "2026-12-11", "2027-01-21", _span("2026-12-11", "2027-01-21"), "", src=SRC_PAGE, checked="2026-12-24"),
    C("c-kastking-nenmatsu", "kastking", "KastKing 2026クリスマス＆年末感謝セール", "2026-12-15", "2026-12-23", _span("2026-12-15", "2026-12-23"), "", src=SRC_PAGE, checked="2026-12-16"),
    C("c-musin-fukubukuro", "musin", "MUSIN福袋2027の販売", "2026-12-18", "2027-01-05", _span("2026-12-18", "2027-01-05", "12:00", "12:00"), "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-xserver-vps-shokai2x", "xserver", "XServer VPSクラウドなど 紹介特典2倍キャンペーン", "2026-12-02", "2027-03-31", _span("2026-12-02", "2027-03-31", "11:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-24"),
    C("c-nta-sanyo-wester", "nta", "日本旅行 こころに響く日本の旅 山陽 WESTERポイントキャンペーン", "2026-10-26", "2027-03-29", _span("2026-10-26", "2027-03-29"), "", src="広告主(日本旅行)の案内", checked="2026-12-24"),
]

# 2026-12-17 の更新
EXTRA_CONFIRMED += [
    C("c-sekikagu-daikanshasai", "sekikagu", "関家具 公式通販 年末年始 大感謝祭", "2026-12-18", "2027-01-11", _span("2026-12-18", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-25"),
    C("c-otsuka-hatsuuri-2027", "otsuka", "大塚家具 2027年 新春初売", "2026-12-28", "2027-01-11", _span("2026-12-28", "2027-01-11"), "", src=SRC_OFFICIAL, checked="2026-12-26"),
    C("c-cosmekitchen-fukubukuro", "cosmekitchen", "コスメキッチン 2027年福袋の先行予約", "2026-11-13", "2026-12-17", _span("2026-11-13", "2026-12-17", "10:00", "23:59"), "", src=PRESS2, checked="2026-12-17"),
    C("c-hamazushi-fukubako", "hamazushi", "はま寿司 しろたん福箱2027の抽選受付", "2026-12-15", "2026-12-21", _span("2026-12-15", "2026-12-21", "10:00", "15:00"), "", src=SRC_PAGE, checked="2026-12-17"),
    C("c-sharkninja-happybag", "sharkninja", "SharkNinja 2027年福袋の一般販売", "2026-12-18", "2027-01-18", _span("2026-12-18", "2027-01-18", "10:00", "10:00"), "", src=SRC_PAGE, checked="2026-12-25"),
    C("c-abcmart-wear", "abcmart", "ABC-MART ウェアSALE(終了日)", "2026-12-26", "2026-12-26", f"{jpd('2026-12-26')}の9時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-26"),
]

# 2026-12-17 の更新(2回目)
EXTRA_CONFIRMED += [
    C("c-softbank-nenmatsu-mobile", "sbonline", "ソフトバンク 年末大感謝 モバイルセール", "2026-12-14", "2026-12-25", _span("2026-12-14", "2026-12-25", "15:00", "15:00"), "", src=SRC_PAGE, checked="2026-12-25"),
    C("c-iijmio-daitokka", "iijmio", "IIJmio スマホ大特価セール(のりかえ価格)", "2026-12-01", "2027-01-04", _span("2026-12-01", "2027-01-04", tb="21:59"), "", src=SRC_PAGE, checked="2026-12-25"),
    C("c-zagzag-nenmatsu", "zagzag", "ザグザグ 年末クーポン祭り(アプリ会員)", "2026-12-01", "2026-12-31", _span("2026-12-01", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-25"),
    C("c-newt-xmas", "newt", "NEWT クリスマスセール", "2026-12-05", "2026-12-24", _span("2026-12-05", "2026-12-24", "12:00", "11:59"), "", src=PRESS2, checked="2026-12-17"),
    C("c-denon-cleaning", "denon", "デノン レコードプレーヤー購入のクリーニングセット プレゼント", "2026-11-06", "2027-01-12", _span("2026-11-06", "2027-01-12"), "", src=PRESS2, checked="2026-12-26"),
    C("c-marantz-10-2nd", "marantz", "マランツ 10シリーズ 発売2周年記念 ケーブルプレゼント", "2026-12-11", "2027-03-31", _span("2026-12-11", "2027-03-31"), "", src=PRESS2, checked="2026-12-25"),
    C("c-dhc-final-coupon-2026", "dhc", "DHC 2026年ファイナルクーポン", "2026-12-18", "2026-12-20", _span("2026-12-18", "2026-12-20"), "", src=SRC_AD, checked="2026-12-17"),
    C("c-beelicious-dec", "beelicious", "Beelicious 12月大感謝祭(TikTok Shop)", "2026-12-17", "2026-12-24", _span("2026-12-17", "2026-12-24"), "", src="社のリリース(PR TIMES)", checked="2026-12-18"),
    C("c-amazon-xmas-2026", "amazon", "Amazon クリスマスSale", "2026-12-17", "2026-12-23", _span("2026-12-17", "2026-12-23", "9:00", "23:59"), "/calendar/amazon/", src=PRESS2, checked="2026-12-18"),
    C("c-dell-winter-2026", "dell", "デル ウィンターセール(終了日)", "2026-12-22", "2026-12-22", f"{jpd('2026-12-22')}の6時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-21"),
    C("c-impress-nenmatsu-1", "impress", "インプレスグループ 年末年始大感謝祭 第1弾(Kindle本)", "2026-12-14", "2026-12-20", _span("2026-12-14", "2026-12-20", tb="23:59"), "", src=PRESS2, checked="2026-12-17"),
]

# 2026-12-17 の更新(3回目)
EXTRA_CONFIRMED += [
    C("c-nintendo-paidy-cashback", "nintendo", "Nintendo Store あと払い(ペイディ) キャッシュバック", "2026-12-01", "2026-12-20", _span("2026-12-01", "2026-12-20", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-17"),
    C("c-samsung-holiday-2026", "samsung", "Samsungオンラインショップ Holidayキャンペーン", "2026-12-16", "2027-01-07", _span("2026-12-16", "2027-01-07", "10:00", "15:00"), "", src=SRC_PAGE, checked="2026-12-25"),
    C("c-yaman-yearend-2026", "yaman", "ヤーマン YEAR END SALE", "2026-12-01", "2026-12-27", _span("2026-12-01", "2026-12-27"), "", src=SRC_PAGE, checked="2026-12-25"),
]

# 2026-12-19 の更新
EXTRA_CONFIRMED += [
    C("c-pckoubou-saimatsu-1218", "pckoubou", "パソコン工房 超 歳末大売出しセール", "2026-12-18", "2026-12-31", _span("2026-12-18", "2026-12-31", "16:00", "11:59"), "", src=SRC_PAGE, checked="2026-12-19"),
    C("c-frontier-xmas-1218", "frontier", "FRONTIER クリスマス本番セール", "2026-12-18", "2026-12-25", _span("2026-12-18", "2026-12-25", "15:00", "15:00"), "", src=SRC_PAGE, checked="2026-12-19"),
    C("c-msi-nenmatsu-1217", "msi", "MSIストア 年末年始セール", "2026-12-17", "2027-01-12", _span("2026-12-17", "2027-01-12", "12:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-12-19"),
    C("c-minisforum-xmas", "minisforum", "MINISFORUM 2026 クリスマスキャンペーン", "2026-12-08", "2027-01-05", _span("2026-12-08", "2027-01-05"), "", src=SRC_OFFICIAL, checked="2026-12-31"),
    C("c-lowya-nenmatsu-1", "lowya", "LOWYA 年末年始SALE 第1弾", "2026-12-19", "2026-12-27", _span("2026-12-19", "2026-12-27", "00:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-12-19"),
    C("c-lowya-nenmatsu-2", "lowya", "LOWYA 年末年始SALE 第2弾", "2027-01-01", "2027-01-04", _span("2027-01-01", "2027-01-04", "00:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-12-19"),
    C("c-takaq-newyear-2027", "takaq", "タカキュー NEW YEAR SALE 2027(オンライン)", "2026-12-25", "2027-01-12", _span("2026-12-25", "2027-01-12", "18:00", "13:00"), "", src=SRC_OFFICIAL, checked="2026-12-19"),
    C("c-kuvings-mega", "kuvings", "Kuvings 年末年始 メガ感謝祭(終了日)", "2027-01-04", "2027-01-04", f"{jpd('2027-01-04', True)}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-pana-viera-black", "panasonic", "パナソニック 黒のビエラ 冬のおトクキャンペーン", "2026-11-27", "2027-01-11", _span("2026-11-27", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-19", note="購入期間です。"),
    C("c-aqua-kura-gift", "aqua", "AQUA 冷蔵庫 KURA特別仕様 ギフトカードプレゼント", "2026-12-01", "2027-03-31", _span("2026-12-01", "2027-03-31"), "", src=SRC_PAGE, checked="2026-12-19", note="購入期間です。"),
    C("c-sharp-sense11", "sharp", "シャープ AQUOS sense11 新登場キャンペーン", "2026-11-26", "2027-01-14", _span("2026-11-26", "2027-01-14"), "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-broccoli-winter", "broccoli", "ブロッコリー ウィンターゲームセール2026", "2026-12-17", "2027-01-11", _span("2026-12-17", "2027-01-11", "00:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-19"),
    C("c-pikii-holiday", "pikii", "Pikii Winter Holiday Sale 2026", "2026-12-17", "2027-01-11", _span("2026-12-17", "2027-01-11"), "", src=SRC_OFFICIAL, checked="2027-01-02"),
    C("c-au-nenmatsu-2027", "au", "au 年末年始おトクキャンペーン", "2026-12-18", "2027-01-12", _span("2026-12-18", "2027-01-12"), "", src=SRC_PAGE, checked="2026-12-19"),
    C("c-jtb-fukuharu-2027", "jtb", "JTB 福春2027(歳末・新春初売りキャンペーン)", "2026-12-17", "2027-01-31", _span("2026-12-17", "2027-01-31"), "", src=SRC_PAGE, checked="2027-01-01", note="予約の対象期間です。"),
    C("c-jtb-timesale-1223", "jtb", "JTB タイムセール(終了日)", "2026-12-23", "2026-12-23", f"{jpd('2026-12-23')}の23時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-20"),
    C("c-tsukumo-weekend-1218", "tsukumo", "ツクモ 週末セール", "2026-12-18", "2026-12-21", _span("2026-12-18", "2026-12-21", "18:00", "16:00"), "", src=SRC_PAGE, checked="2026-12-20"),
    C("c-tsukumo-collabo-1218", "tsukumo", "ツクモ コラボ商品 クリスマス＆歳末セール", "2026-12-18", "2026-12-28", _span("2026-12-18", "2026-12-28", "18:00", "16:00"), "", src=SRC_PAGE, checked="2026-12-20"),
    C("c-lg-holiday-2026", "lg", "LG Holiday SALE 2026", "2026-12-14", "2026-12-27", _span("2026-12-14", "2026-12-27", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-20"),
    C("c-tiger-lucky-2027", "tiger", "タイガー オンラインストア限定 2027年 新春福袋", "2026-12-01", "2027-01-12", _span("2026-12-01", "2027-01-12", "10:00", "16:00"), "", src=SRC_PAGE, checked="2026-12-20"),
    C("c-dospara-monitor-half", "dospara", "ドスパラ 新品パソコンと同時購入の指定モニター半額(終了日)", "2026-12-25", "2026-12-25", f"{jpd('2026-12-25', True)}の10時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-20"),
    C("c-xbox-countdown-2026", "microsoft", "Xbox カウントダウンセール", "2026-12-17", "2027-01-06", _span("2026-12-17", "2027-01-06"), "", src=PRESS2, checked="2026-12-20", note="対象のゲームごとに、終了日が違うことがあります。"),
    C("c-amazon-furusato-matsuri-12", "amazon", "Amazonふるさと納税 今年最後のふるさとまつり", "2026-12-08", "2026-12-31", _span("2026-12-08", "2026-12-31", "12:00", "23:59"), "/calendar/amazon/", src=PRESS2, checked="2026-12-20", note="抽選の企画です。回ごとにエントリーが必要です。"),
    C("y-pg-coupon-1227", "yahoo", "Yahoo!ショッピング P＆G対象商品の割引クーポン(終了日)", "2026-12-27", "2026-12-27", f"{jpd('2026-12-27', True)}まで(開始日は確認していません)", "/yahoo/", src=SRC_PAGE, checked="2026-12-20", note="注文金額の条件があります。"),
    C("c-colorfulbox-nenmatsu-2027", "colorfulbox", "ColorfulBox 歳末＆新春キャンペーン", "2026-12-18", "2027-01-31", _span("2026-12-18", "2027-01-31", "11:00", "23:59"), "", src=SRC_PAGE, checked="2027-01-01", note="新規で12か月以上の契約をする人が対象です。"),
    C("c-lion-maruko-receipt", "lion", "ライオン ちびまる子ちゃんコラボ レシート応募キャンペーン", "2026-11-01", "2027-01-14", _span("2026-11-01", "2027-01-14"), "", src=SRC_PAGE, checked="2027-01-02"),
]

# 2026-12-23 の更新(Yahoo!ショッピングの公式お得ガイド)
_YG = "Yahoo!ショッピングの公式ページ(お得ガイド)"
EXTRA_CONFIRMED += [
    C("y-multi-coupon-1221", "yahoo", "Yahoo!ショッピング 複数注文で使える定率OFFクーポン", "2026-12-21", "2026-12-31", _span("2026-12-21", "2026-12-31", "10:00", "23:59"), "/yahoo/", src=_YG, checked="2026-12-23", note="対象のストアがあります。先着順で、なくなり次第終了します。"),
    C("y-giftcard-1228", "yahoo", "Yahoo!ショッピング ギフトカード公式ストアのポイント上乗せ", "2026-12-28", "2027-01-04", _span("2026-12-28", "2027-01-04", "00:00", "00:00"), "/yahoo/", src=_YG, checked="2027-01-02", note="エントリーが必要です。対象のストアと商品、付与の上限があります。"),
    C("y-osechi-2027", "yahoo", "Yahoo!ショッピング おせち・年越しグルメのクーポン", "2026-10-22", "2026-12-27", _span("2026-10-22", "2026-12-27", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2026-12-23", note="おせちと食品のカテゴリが対象で、注文金額の条件があります。"),
    C("y-zozo-matsuri-0101", "zozo", "本気のZOZO祭(Yahoo!ショッピングのZOZOTOWN店・1月1日)", "2027-01-01", "2027-01-01", jpd("2027-01-01", True), "", src=_YG, checked="2026-12-31", note="ポイント企画で、注文金額の条件と付与の上限があります。"),
    C("y-zozo-matsuri-0103", "zozo", "本気のZOZO祭(Yahoo!ショッピングのZOZOTOWN店・1月3日)", "2027-01-03", "2027-01-03", jpd("2027-01-03", True), "", src=_YG, checked="2027-01-02", note="ポイント企画で、注文金額の条件と付与の上限があります。"),
    C("y-zozo-matsuri-0111", "zozo", "本気のZOZO祭(Yahoo!ショッピングのZOZOTOWN店・1月11日)", "2027-01-11", "2027-01-11", jpd("2027-01-11", True), "", src=_YG, checked="2027-01-02", note="ポイント企画で、注文金額の条件と付与の上限があります。"),
    C("y-bonus-selection-2701", "yahoo", "Yahoo!ショッピング ボーナスセレクション(1月)", "2027-01-01", "2027-01-31", _span("2027-01-01", "2027-01-31", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="対象のストアと商品があり、付与の上限があります。"),
    C("y-week-daily-0106", "yahoo", "Yahoo!ショッピング 週替わりクーポン(インテリア・日用品・1月)", "2027-01-06", "2027-01-12", _span("2027-01-06", "2027-01-12", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件と値引きの上限があり、対象はストアと商品が決まっています。"),
    C("y-week-food-0113", "yahoo", "Yahoo!ショッピング 週替わりクーポン(食品・1月)", "2027-01-13", "2027-01-19", _span("2027-01-13", "2027-01-19", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件があり、対象はストアと商品が決まっています。"),
    C("y-week-fashion-0120", "yahoo", "Yahoo!ショッピング 週替わりクーポン(ファッション・1月)", "2027-01-20", "2027-01-26", _span("2027-01-20", "2027-01-26", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件と値引きの上限があり、対象はストアと商品が決まっています。"),
    C("y-week-kaden-0127", "yahoo", "Yahoo!ショッピング 週替わりクーポン(家電・1月)", "2027-01-27", "2027-02-02", _span("2027-01-27", "2027-02-02", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件と値引きの上限があり、対象はストアと商品が決まっています。"),
    C("y-valentine-2027", "yahoo", "Yahoo!ショッピング バレンタイン特集2027のクーポン", "2027-01-08", "2027-02-15", _span("2027-01-08", "2027-02-15", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件があり、対象はストアと商品が決まっています。"),
]

# 2026-12-23 の更新(各社の公式ページ・リリース、または報道2件以上)
EXTRA_CONFIRMED += [
    C("c-mouse-kansha-1216", "mouse", "マウスコンピューター 冬の大感謝セール(ECサイト)", "2026-12-16", "2027-01-06", _span("2026-12-16", "2027-01-06", "11:00", "10:59"), "", src=PRESS2, checked="2027-01-01"),
    C("c-nojima-saimatsu", "nojima", "ノジマ 歳末大感謝祭(店舗)", "2026-12-12", "2026-12-31", _span("2026-12-12", "2026-12-31"), "", src=SRC_PAGE, checked="2026-12-23", note="ノジマの店舗が対象で、モバイル会員向けの企画です。"),
    C("c-sony-yearend-store", "sonystore", "ソニーストア直営店 歳末感謝キャンペーン", "2026-12-10", "2026-12-27", _span("2026-12-10", "2026-12-27"), "", src=SRC_PAGE, checked="2026-12-23", note="直営店が対象です。"),
    C("c-ymobile-nenmatsu", "ymobile", "ワイモバイル 年末年始SALE(オンラインストア)", "2026-12-18", "2027-01-12", _span("2026-12-18", "2027-01-12", "10:00", "14:59"), "", src=PRESS2, checked="2026-12-23"),
    C("c-ecoflow-nenmatsu", "ecoflow", "EcoFlow 年末年始セール", "2026-12-22", "2027-01-05", _span("2026-12-22", "2027-01-05"), "", src="社のリリース(PR TIMES)", checked="2026-12-23"),
    C("c-bluetti-nenmatsu", "bluetti", "BLUETTI 年末年始セール", "2026-12-22", "2027-01-18", _span("2026-12-22", "2027-01-18"), "", src="社のリリース(PR TIMES)", checked="2026-12-31"),
    C("c-hamster-aca", "hamster", "ハムスター アーケードアーカイブス 年末年始セール2026-2027", "2026-12-21", "2027-01-08", _span("2026-12-21", "2027-01-08", "", "23:59"), "", src=SRC_PAGE, checked="2027-01-01", note="時刻はストアの地域で異なります。"),
    C("c-ps-holiday-2026", "playstation", "PlayStation Store ホリデーセール(第1弾・第2弾)", "2026-12-21", "2027-01-20", _span("2026-12-21", "2027-01-20"), "", src=PRESS2, checked="2027-01-01", note="第1弾は1月8日まで、第2弾は1月4日から1月20日までです。"),
    C("c-squareenix-holiday-1", "squareenix", "スクエニ HOLIDAY SALE Part 1", "2026-12-18", "2027-01-11", _span("2026-12-18", "2027-01-11", tb="23:59"), "", src=SRC_OFFICIAL, checked="2027-01-01", note="終了日はストアごとに違います。PlayStation Storeは1月8日、Steamは1月5日、Microsoft Storeは1月7日ごろまでです。"),
    C("c-plst-nenmatsu", "plst", "PLST 年末祭・新年祭", "2026-12-18", "2027-01-07", _span("2026-12-18", "2027-01-07"), "", src="社のリリース(PR TIMES)", checked="2026-12-23", note="新年祭は1月1日に始まります。"),
    C("c-muji-nenmatsu", "muji", "無印良品 年末年始のお買い得市(店舗)", "2026-12-25", "2027-01-07", _span("2026-12-25", "2027-01-07"), "", src=PRESS2, checked="2027-01-01", note="全国の店舗が対象で、ネットストアは対象外です。"),
    C("c-pckoubou-hatsuuri-2027", "pckoubou", "パソコン工房 超 笑門来福 初売りセール", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11"), "", src=PRESS2, checked="2027-01-01", note="一部の店舗は1月2日からです。"),
    C("c-pckoubou-fukubukuro-web", "pckoubou", "パソコン工房 初夢福袋の抽選受付(WEB)", "2026-12-24", "2026-12-30", _span("2026-12-24", "2026-12-30", "15:00", "09:59"), "", src=PRESS2, checked="2026-12-23", note="組立キットの福袋の抽選です。"),
    C("c-atcosme-hatsuuri-2027", "atcosme", "@cosme 初売り2027(公式通販)", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11", "12:00", "17:59"), "", src=SRC_OFFICIAL, checked="2026-12-31"),
    C("c-aeonmall-hatsuuri-2027", "aeonmall", "イオンモール イオン超!初売り", "2027-01-01", "2027-01-04", _span("2027-01-01", "2027-01-04"), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-bic-otoshidama-2027", "bic", "ビックカメラ 初売りのお年玉特典(店舗)", "2027-01-01", "2027-01-03", _span("2027-01-01", "2027-01-03", "10:00"), "", src=PRESS2, checked="2026-12-23"),
]


# 2026-12-24: 年末年始の追加(公式ページ、または独立した2媒体)
EXTRA_CONFIRMED += [
    C("c-amazon-nenmatsu-point-2026", "amazon", "Amazon 年末ポイント祭り", "2026-12-17", "2026-12-30", _span("2026-12-17", "2026-12-30", "09:00", "23:59"), "", src=PRESS2, checked="2026-12-24", note="対象の商品で、ポイントが多く付く企画です。"),
    C("c-amazon-doublepoint-1226", "amazon", "Amazon ダブルポイント祭り", "2026-12-26", "2026-12-27", _span("2026-12-26", "2026-12-27", "00:00", "23:59"), "", src=PRESS2, checked="2026-12-24", note="対象の商品を条件の金額まで買うと、ポイントが2倍になる企画です。条件はAmazonの案内にあります。"),
    C("c-switchbot-nenmatsu-2027", "switchbot", "SwitchBot 年末年始おトク祭", "2026-12-25", "2027-01-07", _span("2026-12-25", "2027-01-07", "00:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-12-24", note="対象はスマートロックやロボット掃除機などです。"),
    C("y-kaidoki-days-0103", "yahoo", "Yahoo!ショッピング 買いどきクーポンDays(1月3日)", "2027-01-03", "2027-01-03", jpd("2027-01-03", True), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件があり、対象のストアがあります。"),
    C("y-kaidoki-days-0105", "yahoo", "Yahoo!ショッピング 買いどきクーポンDays(1月5日)", "2027-01-05", "2027-01-05", jpd("2027-01-05", True), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件があり、対象のストアがあります。"),
    C("y-kaidoki-days-0110", "yahoo", "Yahoo!ショッピング 買いどきクーポンDays(1月10日)", "2027-01-10", "2027-01-10", jpd("2027-01-10", True), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件があり、対象のストアがあります。"),
    C("y-bakugai-0129", "yahoo", "Yahoo!ショッピング 爆買WEEK", "2027-01-29", "2027-01-31", _span("2027-01-29", "2027-01-31", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="内容は公式のお得ガイドで順に示されます。"),
    C("y-week-daily-0203", "yahoo", "Yahoo!ショッピング 週替わりクーポン(インテリア・日用品・2月)", "2027-02-03", "2027-02-09", _span("2027-02-03", "2027-02-09", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2026-12-24", note="対象はストアと商品が決まっています。"),
    C("y-week-food-0210", "yahoo", "Yahoo!ショッピング 週替わりクーポン(食品・2月)", "2027-02-10", "2027-02-16", _span("2027-02-10", "2027-02-16", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2026-12-24", note="対象はストアと商品が決まっています。"),
    C("y-week-fashion-0217", "yahoo", "Yahoo!ショッピング 週替わりクーポン(ファッション・2月)", "2027-02-17", "2027-02-23", _span("2027-02-17", "2027-02-23", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2026-12-24", note="対象はストアと商品が決まっています。"),
    C("y-week-kaden-0224", "yahoo", "Yahoo!ショッピング 週替わりクーポン(家電・2月)", "2027-02-24", "2027-03-02", _span("2027-02-24", "2027-03-02", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2026-12-24", note="対象はストアと商品が決まっています。"),
    C("c-atcosme-store-hatsuuri-2027", "atcosme", "@cosme TOKYO・OSAKA 初売り2027(店舗)", "2027-01-01", "2027-01-05", _span("2027-01-01", "2027-01-05"), "", src=SRC_OFFICIAL, checked="2026-12-24", note="OSAKAは1月2日からです。"),
    C("c-joshin-fukubukuro-300k-2027", "joshin", "Joshin 税込30万円の福袋(終了日)", "2027-01-11", "2027-01-11", f"{jpd('2027-01-11')}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-24", note="店舗の企画で、Joshin webは対象外です。全店の合計で数に限りがあります。"),
]


# 2026-12-24: ブランドの巡回で見つけた分
EXTRA_CONFIRMED += [
    C("c-fmv-fukubukuro-2027", "fmv", "FMV 新春福袋セール", "2026-12-23", "2027-01-12", _span("2026-12-23", "2027-01-12", "14:00", "11:00"), "", src=PRESS2, checked="2026-12-24"),
    C("c-rmobile-free-2612", "rmobile", "楽天モバイル 料金が無料になるキャンペーン(申込期限)", "2026-12-02", "2026-12-31", _span("2026-12-02", "2026-12-31", "09:00", "08:59"), "", src=SRC_OFFICIAL, checked="2026-12-24", note="期限は申し込みのものです。利用開始の期限と条件は、楽天モバイルのキャンペーンページにあります。"),
    C("c-docomo-applewatch-26aw", "docomo", "ドコモ Apple Watch の割引キャンペーン", "2026-11-24", "2027-01-05", _span("2026-11-24", "2027-01-05", "", "23:59"), "", src=SRC_OFFICIAL, checked="2026-12-24", note="ドコモオンラインショップなどの企画で、対象の機種と条件があります。"),
]


# 2026-12-25: 年末年始の追加(公式のリリース、または2件の報道)
EXTRA_CONFIRMED += [
    C("c-nitori-hatsuuri-2027", "nitori", "ニトリの初売り2027", "2027-01-01", "2027-01-12", _span("2027-01-01", "2027-01-12"), "", src=SRC_OFFICIAL, checked="2027-01-02", note="店舗と通販サイトの企画で、家具や家電が期間限定の価格になります。"),
    C("c-aeon-hatsuuri-2027", "aeon", "2027年 イオン超!初売り", "2027-01-01", "2027-01-03", _span("2027-01-01", "2027-01-03"), "", src=SRC_OFFICIAL, checked="2027-01-02", note="イオンの店舗の企画です。一部の売り場は、期間が異なります。"),
    C("c-donki-hatsuuri-2027", "donki", "ドン・キホーテ 初売り2027", "2027-01-01", "2027-01-07", _span("2027-01-01", "2027-01-07"), "", src=SRC_OFFICIAL, checked="2027-01-02", note="MEGAドン・キホーテは1月11日までです。"),
    C("y-lohaco-kurashi-0106", "yahoo", "LOHACO くらし応援まとめ割", "2026-12-02", "2027-01-06", _span("2026-12-02", "2027-01-06", "12:00", "12:00"), "/yahoo/", src=SRC_PAGE, checked="2026-12-25", note="LOHACOの企画で、対象商品をまとめて買うと割引になります。"),
    C("y-lohaco-lion-1231", "yahoo", "LOHACO ライオン商品の割引クーポン(終了日)", "2026-12-31", "2026-12-31", f"{jpd('2026-12-31')}の22時まで(開始日は確認していません)", "/yahoo/", src=SRC_PAGE, checked="2026-12-25", note="クーポンの獲得が必要で、対象商品の合計金額に条件があります。"),
    C("c-dhc-specialday-1230", "dhc", "DHC スペシャルデイ(30日)", "2026-12-30", "2026-12-30", jpd("2026-12-30", True), "", src=SRC_AD, checked="2026-12-25", note="DHC公式オンラインショップの24時間限定の企画です。条件の金額以上の購入で使えるクーポンがあります。"),
    C("c-jackery-nenmatsu-2026", "jackery", "Jackery 年末年始セール", "2026-12-26", "2027-01-04", _span("2026-12-26", "2027-01-04"), "", src=PRESS2, checked="2026-12-25", note="ポータブル電源などが値引きになります。"),
]


# 2026-12-26: 広告主の案内(レノボ 12/25 のメッセージ)
EXTRA_CONFIRMED += [
    C("c-lenovo-affcoupon-0107", "lenovo", "Lenovo 期間限定特別クーポン(終了日)", "2027-01-07", "2027-01-07", f"{jpd('2027-01-07', True)}の23時59分まで(開始日は確認していません)", "", src="広告主(Lenovo)の案内", checked="2026-12-26", note="レノボの通販サイトの企画で、対象の製品が決まっています。"),
    C("c-nintendo-shinshun-2027", "nintendo", "ニンテンドーeショップ 新春セール", "2026-12-28", "2027-01-11", _span("2026-12-28", "2027-01-11", "00:00", "23:59"), "", src=PRESS2, checked="2026-12-26", note="ダウンロード版ソフトの値引きです。一部のソフトは終了日が違います。"),
    C("c-hp-shinshun-2027", "hp", "日本HP 新春大祭り 2027", "2026-12-25", "2027-01-18", _span("2026-12-25", "2027-01-18", "", "12:59"), "", src=PRESS2, checked="2027-01-01", note="パソコンのセールです。"),
    C("c-lenovo-hatsuuri-2027", "lenovo", "レノボ 年末年始初売りセール", "2026-12-25", "2027-01-14", _span("2026-12-25", "2027-01-14"), "", src=PRESS2, checked="2027-01-01", note="パソコンの値引きとクーポンがあります。"),
    C("c-nec-nenmatsu-2026", "nec", "NEC Direct 年末年始大感謝セール", "2026-12-24", "2027-01-14", _span("2026-12-24", "2027-01-14", "15:00", "15:00"), "", src=PRESS2, checked="2027-01-01", note="パソコンの特典とクーポンがあり、クーポンは期限が別です。"),
    C("c-frontier-nenmatsu-2026", "frontier", "FRONTIER 年末年始セール", "2026-12-25", "2027-01-08", _span("2026-12-25", "2027-01-08", "15:00", "15:00"), "", src=SRC_PAGE, checked="2027-01-01", note="パソコンの期間限定の価格です。"),
    C("c-ark-hatsuuri-2027", "ark", "アーク 新春初売セール 2027", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11", "00:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-12-26", note="通販の初売りです。秋葉原の店舗は日程が違います。"),
    C("c-geo-hatsuuri-2027", "geo", "ゲオの初売り 2027", "2027-01-01", "2027-01-03", _span("2027-01-01", "2027-01-03"), "", src=PRESS2, checked="2027-01-01", note="店舗の企画で、中古のゲームやスマートフォンなどが対象です。"),
    C("c-aoyama-hatsuuri-2027", "aoyama", "洋服の青山 2027年の初売り", "2026-12-29", "2027-01-07", _span("2026-12-29", "2027-01-07"), "", src=SRC_OFFICIAL, checked="2026-12-26", note="店舗の特設コーナーの企画です。1月1日は休みです。"),
]

# 2026-12-26: 年末年始と初売り(2回目の巡回)
EXTRA_CONFIRMED += [
    C("c-pckoubou-ultra-2612", "pckoubou", "パソコン工房 年末年始ウルトラ還元祭(通販)", "2026-12-17", "2027-01-13", _span("2026-12-17", "2027-01-13", "11:00", "10:59"), "", src=SRC_OFFICIAL, checked="2026-12-26", note="対象のパソコンを買うと特典があります。店舗は1月12日の閉店までです。"),
    C("c-panasonic-battery-2612", "panasonic", "パナソニック 電池の購入キャンペーン", "2026-11-11", "2027-01-22", _span("2026-11-11", "2027-01-22"), "", src=SRC_OFFICIAL, checked="2026-12-26", note="対象の電池を買って応募する企画です。応募の締切は別にあります。"),
    C("c-akachan-fukubukuro-2027", "akachan", "アカチャンホンポ 福袋2027", "2026-12-26", "2027-01-03", _span("2026-12-26", "2027-01-03"), "", src=SRC_OFFICIAL, checked="2026-12-26", note="店舗の福袋です。一部の店舗は対象外です。"),
    C("c-hattendo-fukubukuro-2027", "hattendo", "八天堂 福袋2027(公式通販)", "2026-12-01", "2027-01-03", _span("2026-12-01", "2027-01-03", "11:00", "23:59"), "", src=PRESS2, checked="2026-12-26", note="届く時期ごとに注文の締切が違います。"),
    C("c-ohsho-fukubukuro-2027", "ohsho", "大阪王将 お年玉福袋2027(公式通販)", "2026-12-01", "2027-01-31", _span("2026-12-01", "2027-01-31", "10:00", "09:59"), "", src=PRESS2, checked="2026-12-26", note="冷凍食品の福袋で、なくなり次第終了します。"),
    C("c-attenir-happybag-2027", "attenir", "アテニア HAPPY BAG(直営店限定)", "2027-01-02", "2027-01-11", _span("2027-01-02", "2027-01-11"), "", src=SRC_OFFICIAL, checked="2026-12-26", note="直営店の福袋です。"),
    C("c-gundambase-bag-2027", "gundambase", "ガンダムベースお楽しみ袋2027の抽選受付(一部の店舗)", "2026-12-21", "2026-12-27", _span("2026-12-21", "2026-12-27", "18:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-12-26", note="一部の店舗は抽選、東京の店舗は1月1日の店頭販売です。"),
    C("c-scramble-newyear-2027", "scramble", "渋谷スクランブルスクエア SCRAMBLE NEW YEAR 2027", "2027-01-02", "2027-01-11", _span("2027-01-02", "2027-01-11"), "", src=PRESS2, checked="2026-12-26", note="館のセールと福袋です。"),
    C("c-laforet-grand-2027", "laforet", "ラフォーレ原宿 グランバザール", "2027-01-21", "2027-01-25", _span("2027-01-21", "2027-01-25"), "", src=PRESS2, checked="2026-12-26", note="館のバーゲンです。"),
    C("y-zozo-yahoo-2701", "yahoo", "ZOZOTOWN Yahoo!店 条件達成の上乗せ(1月)", "2027-01-01", "2027-01-31", _span("2027-01-01", "2027-01-31", "00:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="注文金額の条件があります。"),
    C("y-supercoupon-2701", "yahoo", "Yahoo!ショッピング スーパーPayPayクーポン(1月)", "2027-01-01", "2027-01-31", _span("2027-01-01", "2027-01-31"), "/yahoo/", src=_YG, checked="2027-01-02", note="対象はストアと商品が決まっています。"),
    C("y-contact-0105", "yahoo", "Yahoo!ショッピング コンタクトレンズのクーポン", "2027-01-05", "2027-01-18", _span("2027-01-05", "2027-01-18", "12:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="対象はストアと商品が決まっています。"),
    C("y-gift-0118", "yahoo", "Yahoo!ショッピング 「ギフトで贈る」の抽選企画(1月・2月)", "2027-01-18", "2027-02-14", _span("2027-01-18", "2027-02-14", "12:00", "23:59"), "/yahoo/", src=_YG, checked="2027-01-02", note="条件は企画のページにあります。"),
]


# 2026-12-27: 日曜の巡回で見つけた分(公式ページ、または2件の報道)
EXTRA_CONFIRMED += [
    C("c-apple-hatsuuri-2027", "apple", "Appleの初売り2027", "2027-01-02", "2027-01-05", _span("2027-01-02", "2027-01-05"), "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-rakuten-shinshun-pointup-2027", "rakuten", "楽天市場 新春ポイントアップ祭 2027", "2027-01-01", "2027-01-03", _span("2027-01-01", "2027-01-03", "00:00", "23:59"), "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-rfashion-thesale-2027", "rakuten", "Rakuten Fashion THE SALE", "2027-01-01", "2027-01-29", _span("2027-01-01", "2027-01-29", "00:00", "01:59"), "", src=SRC_PAGE, checked="2027-01-02"),
    C("y-zozo-matsuri-0124", "zozo", "本気のZOZO祭(Yahoo!ショッピングのZOZOTOWN店・1月24日)", "2027-01-24", "2027-01-24", jpd("2027-01-24", True), "", src=_YG, checked="2027-01-02"),
    C("y-zozo-matsuri-0129", "zozo", "本気のZOZO祭(Yahoo!ショッピングのZOZOTOWN店・1月29日から)", "2027-01-29", "2027-01-31", _span("2027-01-29", "2027-01-31", "00:00", "23:59"), "", src=_YG, checked="2027-01-02"),
    C("c-his-hatsuyume-2027", "his", "HIS 初夢フェア", "2026-12-18", "2027-02-08", _span("2026-12-18", "2027-02-08"), "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-newt-hatsuuri-2027", "newt", "NEWT メガ初売りセール", "2026-12-26", "2027-02-06", _span("2026-12-26", "2027-02-06", "12:00", "11:59"), "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-hands-nenmatsu-2026", "hands", "ハンズ 年末大感謝祭", "2026-12-21", "2026-12-31", _span("2026-12-21", "2026-12-31"), "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-hands-hatsuuri-2027", "hands", "ハンズ 新春初売祭", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11"), "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-anker-happybox-2027", "anker", "Anker Happy Box 2027 の発売(開始日)", "2027-01-01", "2027-01-01", f"{jpd('2027-01-01', True)}11時から(終了日は確認していません)", "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-kaldi-coffeefuku-2027", "kaldi", "カルディ コーヒー福袋のオンライン販売(開始日)", "2027-01-01", "2027-01-01", f"{jpd('2027-01-01', True)}10時から(終了日は確認していません)", "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-muji-fukukan-2027", "muji", "無印良品 2027年の福缶 店頭の抽選券", "2026-12-28", "2026-12-31", "2026年12月28日(月)から各店の年内最後の営業日まで", "", src=PRESS2, checked="2026-12-27"),
    C("c-bookoff-ultra-2027", "bookoff", "ブックオフ ウルトラセール", "2027-01-02", "2027-01-05", _span("2027-01-02", "2027-01-05"), "", src=SRC_OFFICIAL, checked="2027-01-01"),
    C("c-snowpeak-hatsuuri-2027", "snowpeak", "スノーピーク 初売り2027", "2027-01-01", "2027-01-05", _span("2027-01-01", "2027-01-05"), "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-yamada-hatsuuri-2027", "yamada", "ヤマダデンキの初売り(開始日・一部の店舗を除く)", "2027-01-02", "2027-01-02", f"{jpd('2027-01-02', True)}から(終了日は確認していません)", "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-mouse-hatsuuri-2027", "mouse", "マウスコンピューター 初売り(直販の店舗)", "2027-01-02", "2027-01-21", _span("2027-01-02", "2027-01-21"), "", src=PRESS2, checked="2026-12-27"),
    C("c-midtown-sale-2027", "midtown", "東京ミッドタウン 冬のセール", "2027-01-02", "2027-01-11", _span("2027-01-02", "2027-01-11"), "", src=PRESS2, checked="2026-12-27"),
    C("c-apita-hatsuuri-2027", "apita", "アピタ・ピアゴ 初売り2027", "2027-01-01", "2027-01-05", _span("2027-01-01", "2027-01-05"), "", src=PRESS2, checked="2027-01-01"),
    C("c-olympic-hatsuuri-2027", "olympic", "Olympic 初売り2027", "2027-01-01", "2027-01-03", _span("2027-01-01", "2027-01-03"), "", src=PRESS2, checked="2027-01-01"),
    C("c-toysrus-hatsuuri-2027", "toysrus", "トイザらス 初売り2027", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11"), "", src=PRESS2, checked="2027-01-01"),
    C("x-ahat-2027", "amazon", "Amazon 初売り 2027", "2027-01-03", "2027-01-07", _span("2027-01-03", "2027-01-07", "09:00", "23:59"), "/amazon/sale-calendar/", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-amazon-hatsuuri-pointup-entry-2027", "amazon", "Amazon 初売りのポイントアップキャンペーン(エントリー期間)", "2026-12-29", "2027-01-07", _span("2026-12-29", "2027-01-07", "00:00", "23:59"), "", src=SRC_OFFICIAL, checked="2026-12-27"),
    C("c-lg-nenmatsu-nenshi-2027", "lg", "LG 年末年始SALE", "2026-12-29", "2027-01-11", _span("2026-12-29", "2027-01-11", "", "23:59"), "", src=SRC_PAGE, checked="2026-12-27"),
    C("c-dji-xmas-2026", "dji", "DJI クリスマスセール", "2026-12-25", "2026-12-31", _span("2026-12-25", "2026-12-31", "", ""), "", src=SRC_PAGE, checked="2026-12-27"),
    C("c-asus-nenmatsu-2026", "asus", "ASUS Store 年末年始大感謝セール(終了日)", "2027-01-12", "2027-01-12", f"{jpd('2027-01-12')}の9時まで(開始日は確認していません)", "", src=PRESS2, checked="2027-01-01"),
    C("c-dospara-memory-0108", "dospara", "ドスパラ メモリ32GBへのアップグレード半額(終了日)", "2027-01-08", "2027-01-08", f"{jpd('2027-01-08', True)}の10時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-27"),
    C("c-yoshinoya-otoshidama-2027", "yoshinoya", "吉野家 お年玉クーポン(公式アプリ)", "2026-12-28", "2027-01-08", _span("2026-12-28", "2027-01-08", "15:00", "24:00"), "", src=SRC_PAGE, checked="2026-12-27"),
    C("x-rhat-2027", "rakuten", "Rakuten初売り 2027", "2027-01-01", "2027-01-15", _span("2027-01-01", "2027-01-15", "00:00", "09:59"), "/rakuten/hatsuuri/", src=SRC_PAGE, checked="2026-12-27"),
]

# 2026-12-28: 年末年始と初売りの追加(公式ページ、または2件の報道)
EXTRA_CONFIRMED += [
    C("c-sukiya-smilebox-2027", "sukiya", "すき家の福袋 SMILE BOX 2027(開始日)", "2026-12-28", "2026-12-28", f"{jpd('2026-12-28', True)}11時から(なくなり次第終了)", "", src=SRC_PAGE, checked="2026-12-28", note="すき家の福袋「SMILE BOX 2027」は12月28日11時から一部を除く店舗で販売され、公式通販でも取り扱いがあり、数量限定で1人2個まで購入できます。"),
    C("c-zojirushi-hatsuuri-2027", "zojirushi", "象印ダイレクト 新春初売りセール", "2026-12-25", "2027-01-05", _span("2026-12-25", "2027-01-05", "10:00", "13:59"), "", src=SRC_PAGE, checked="2026-12-28", note="象印ダイレクトの新春初売りセールでは、会員向け価格で購入するにはログインが必要で、一部商品は対象外です。"),
    C("c-owndays-fukubukuro-2027", "owndays", "OWNDAYS 福袋2027", "2026-11-02", "2027-01-05", _span("2026-11-02", "2027-01-05"), "", src=SRC_PAGE, checked="2026-12-28", note="OWNDAYSの福袋2027は通販では11月2日から、店舗では12月28日から1月5日までの販売で、数量限定で1人2点まで購入でき、付属の券は1月6日から3月31日まで使えます。"),
    C("c-abcmart-newyear-2027", "abcmart", "ABC-MART 通販の年末年始クーポン", "2026-12-26", "2027-01-05", _span("2026-12-26", "2027-01-05", "10:00", "09:59"), "", src=SRC_PAGE, checked="2026-12-28", note="ABC-MARTの通販の年末年始セールでは、12月26日10時から1月5日9時59分まで通販限定クーポンを利用できます。"),
    C("c-tsukumo-nenmatsu-2612", "tsukumo", "ツクモネットショップ 年末年始大感謝セール", "2026-12-25", "2027-01-04", _span("2026-12-25", "2027-01-04", "18:00", "16:00"), "", src=SRC_PAGE, checked="2026-12-28", note="ツクモの通販の年末年始大感謝セールでは、数量限定商品や日替わり商品があり、セール内容が変わることがあります。"),
    C("c-vaio-nenmatsu-2612", "vaio", "VAIOストア 年末年始キャンペーン", "2026-12-01", "2027-01-28", _span("2026-12-01", "2027-01-28", "10:00", "09:59"), "", src=SRC_PAGE, checked="2026-12-28", note="VAIOの直販サイトの年末年始キャンペーンでは、対象機種が値引きされ、同じ期間に長期保証の企画も実施されます。"),
    C("c-pcseven-nenmatsu-2612", "pcseven", "パソコンショップSEVEN 年末年始セール", "2026-12-26", "2027-01-12", _span("2026-12-26", "2027-01-12", "00:00", "23:59"), "", src=PRESS2, checked="2026-12-28", note="パソコンショップSEVENの年末年始セールでは、BTOパソコンなどが対象です。"),
    C("c-nishikawa-25off-0106", "nishikawa", "西川ストア公式本店 値引き企画(終了日)", "2027-01-06", "2027-01-06", f"{jpd('2027-01-06', True)}の11時59分まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-28", note="西川ストア公式本店のセールでは、ネット限定と表示された商品が最大25％割引になります。"),
    C("c-wego-newyear-2027", "wego", "WEGO NEW YEAR SALE", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-28", note="WEGOの新春セールは店舗と通販で開催され、実施期間や対象店舗は企画によって異なります。"),
    C("c-airtrip-shinshun-2027", "airtrip", "エアトリ 超新春セール2027", "2026-12-21", "2027-02-04", _span("2026-12-21", "2027-02-04", "12:00", "14:59"), "", src=SRC_PAGE, checked="2026-12-28", note="エアトリの超新春セール2027では、クーポンの内容は時期によって異なり、配布数に上限があり、国内旅行の第1弾は1月6日14時59分までです。"),
    C("c-jalan-specialweek-2701", "jalan", "じゃらんスペシャルウィーク(予約期間)", "2027-01-04", "2027-01-17", _span("2027-01-04", "2027-01-17", "10:00", "23:59"), "", src=SRC_PAGE, checked="2026-12-28", note="じゃらんのスペシャルウィークでは、12月25日から1月3日までにエントリーし、1月4日から1月17日までに対象プランを予約すると、1月5日以降の宿泊で2月28日チェックアウト分までが対象となります。抽選などのポイント企画も実施されます。"),
    C("c-knt-otoshidama-2027", "knt", "近畿日本ツーリスト 新春お年玉キャンペーン2027", "2026-12-11", "2027-01-31", _span("2026-12-11", "2027-01-31"), "", src=SRC_PAGE, checked="2026-12-28", note="近畿日本ツーリストの新春お年玉キャンペーン2027では、公式サイトで国内旅行を予約する際にクーポンを利用できます。"),
    C("c-ikyu-day-2612", "ikyu", "一休.com 一休の日セール", "2026-12-01", "2027-01-01", _span("2026-12-01", "2027-01-01", "12:00", "12:00"), "", src=SRC_PAGE, checked="2026-12-28", note="一休の日セールでは、時期によって対象の宿が変わります。"),
]

# 2026-12-29: 初売りと年末年始の追加(2件の独立した情報が一致したもの、または公式ページ)
EXTRA_CONFIRMED += [
    C("c-rakuten-newyear-tokushu-2027", "rakuten", "楽天市場 初売り・福袋特集2027", "2026-12-26", "2027-01-15", _span("2026-12-26", "2027-01-15", "10:00", "09:59"), "/rakuten/hatsuuri/", src=SRC_PAGE, checked="2027-01-02"),
    C("c-yamada-apple-nenmatsu-2612", "yamada", "ヤマダウェブコム Apple 年末年始セール(終了日)", "2027-01-05", "2027-01-05", f"{jpd('2027-01-05', True)}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-29"),
    C("c-yodobashi-hatsuuri-2027", "yodobashi", "ヨドバシカメラの初売り(開始日・店舗)", "2027-01-01", "2027-01-01", f"{jpd('2027-01-01', True)}8時から(一部の店舗は時刻が違います)", "", src=PRESS2, checked="2026-12-29"),
    C("c-ksdenki-hatsuuri-2027", "ksdenki", "ケーズデンキの初売り(開始日・店舗)", "2027-01-02", "2027-01-02", f"{jpd('2027-01-02', True)}から(一部の店舗は違います)", "", src=PRESS2, checked="2026-12-29"),
    C("c-mistore-hatsuuri-2027", "mistore", "日本橋三越本店・伊勢丹新宿店の初売り(開始日)", "2027-01-02", "2027-01-02", f"{jpd('2027-01-02', True)}10時から", "", src=PRESS2, checked="2026-12-29"),
    C("c-takashimaya-hatsuuri-2027", "takashimaya", "新宿高島屋の初売り(開始日)", "2027-01-03", "2027-01-03", f"{jpd('2027-01-03', True)}9時30分から", "", src=PRESS2, checked="2026-12-29"),
    C("c-daimaru-hatsuuri-2027", "daimaru", "大丸・松坂屋の初売り(開始日)", "2027-01-03", "2027-01-03", f"{jpd('2027-01-03', True)}から", "", src=PRESS2, checked="2026-12-29"),
    C("c-sogo-seibu-hatsuuri-2027", "sogo", "そごう・西武の初売り(開始日)", "2027-01-02", "2027-01-02", f"{jpd('2027-01-02', True)}から", "", src=PRESS2, checked="2026-12-29"),
    C("c-hankyu-hatsuuri-2027", "hankyu", "阪急うめだ本店・阪神梅田本店の初売り(開始日)", "2027-01-03", "2027-01-03", f"{jpd('2027-01-03', True)}から", "", src=PRESS2, checked="2026-12-29"),
    C("c-hakatahankyu-clearance-2027", "hankyu", "博多阪急 冬のクリアランス", "2027-01-02", "2027-01-12", _span("2027-01-02", "2027-01-12"), "", src=PRESS2, checked="2026-12-29"),
    C("c-marui-hatsuuri-2027", "marui", "マルイ・モディの初売り(開始日・多くの店舗)", "2027-01-04", "2027-01-04", f"{jpd('2027-01-04', True)}から(一部の店舗は先に始まります)", "", src=PRESS2, checked="2026-12-29"),
    C("c-lazona-bargain-2027", "lazona", "ラゾーナ川崎プラザ 冬のバーゲン", "2026-12-26", "2027-01-31", _span("2026-12-26", "2027-01-31"), "", src=PRESS2, checked="2026-12-29"),
    C("c-cocooncity-bargain-2027", "cocoon", "コクーンシティ 冬のバーゲン", "2026-12-26", "2027-01-11", _span("2026-12-26", "2027-01-11"), "", src=PRESS2, checked="2026-12-29"),
    C("c-odaiba-bargain-2027", "odaiba", "お台場の冬の合同バーゲン(お台場ーゲン)", "2026-12-26", "2027-01-11", _span("2026-12-26", "2027-01-11"), "", src=PRESS2, checked="2026-12-29"),
    C("c-terracemall-wintersale-2027", "terracemall", "テラスモール湘南 WINTERセール2027", "2027-01-01", "2027-01-31", _span("2027-01-01", "2027-01-31"), "", src=PRESS2, checked="2026-12-29"),
    C("c-lumine-sale-2027", "lumine", "ルミネ・ニュウマンのセール", "2027-01-02", "2027-02-03", _span("2027-01-02", "2027-02-03", "", ""), "", src=PRESS2, checked="2027-01-01"),
    C("c-kfc-fukubukuro-2027", "kfc", "ケンタッキーの福袋の一般販売(開始日)", "2027-01-01", "2027-01-01", f"{jpd('2027-01-01', True)}から(数量限定)", "", src=PRESS2, checked="2026-12-29"),
    C("c-thirtyone-fukubukuro-2027", "thirtyone", "サーティワンの福袋の店舗販売(開始日)", "2027-01-01", "2027-01-01", f"{jpd('2027-01-01', True)}から", "", src=PRESS2, checked="2026-12-29"),
]

# Read on 2026-12-31: New Year sales that were not listed yet (official pages opened that day; PRESS2 = two agreeing reports).
EXTRA_CONFIRMED += [
    C("c-aupaymarket-rally-202701", "aupaymarket", "au PAY マーケット 新春BIGお買い物ラリー", "2027-01-03", "2027-01-11", _span("2027-01-03", "2027-01-11", "00:00", "09:59"), "", src=SRC_OFFICIAL, checked="2026-12-31"),
    C("c-kojima-hatsuuri-2027", "kojima", "コジマの初売り(開始日・店舗)", "2027-01-01", "2027-01-01", f"{jpd('2027-01-01', True)}10時から(店舗によって開始の日時が違います)", "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-edion-hatsuuri-chirashi-2027", "edion", "エディオンネットショップ 初売りチラシのお買得品", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11", "11:00", "23:59"), "", src=PRESS2, checked="2026-12-31"),
    C("c-ikea-newyear-2027", "ikea", "IKEA 新年キャンペーン", "2027-01-01", "2027-01-03", _span("2027-01-01", "2027-01-03"), "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-loft-yellowbazaar-2612", "loft", "ロフトイエローバザー", "2026-12-26", "2027-01-11", _span("2026-12-26", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-shimamura-hatsuuri-2027", "shimamura", "しまむらの初売り(開始日・店舗)", "2027-01-01", "2027-01-01", f"{jpd('2027-01-01', True)}から順次(終了日は確認していません)", "", src=SRC_OFFICIAL, checked="2026-12-31"),
    C("c-sourcenext-fukubukuro-2027", "sourcenext", "ソースネクスト 福袋2027", "2026-12-28", "2027-01-06", _span("2026-12-28", "2027-01-06"), "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-ariake-winter-2027", "ariake", "有明ガーデン 冬のバーゲン", "2026-12-11", "2027-01-11", _span("2026-12-11", "2027-01-11"), "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-nothing-fukubukuro-2027", "nothing", "Nothing 福袋と初売り", "2027-01-02", "2027-01-06", _span("2027-01-02", "2027-01-06", "10:00", "23:59"), "", src=PRESS2, checked="2026-12-31"),
    C("c-dhc-fukubukuro-2027", "dhc", "DHC 2027新春福袋(終了日)", "2027-01-26", "2027-01-26", f"{jpd('2027-01-26', True)}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2026-12-31"),
    C("c-xserver-drive-shokihi-2027", "xserver", "XServerドライブ 初期費用無料キャンペーン", "2026-10-14", "2027-01-14", _span("2026-10-14", "2027-01-14", "17:00", "17:00"), "", src=SRC_PAGE, checked="2026-12-31"),
]


EXPECTED = [
    X("x-rsup-2027-03", "rakuten", "楽天スーパーSALE 2027年3月", "3月4日(木)20時ごろから3月11日(木)1時59分ごろまで", "/rakuten/super-sale/",
      ["2024年から2026年まで、3月は4日20時から11日1時59分"], s="2027-03-04"),
    X("x-rsup-2027-06", "rakuten", "楽天スーパーSALE 2027年6月", "6月4日(金)20時ごろから6月11日(金)1時59分ごろまで", "/rakuten/super-sale/",
      ["2024年から2026年まで、6月は4日20時から11日1時59分"], s="2027-06-04"),
    X("x-rsup-2027-09", "rakuten", "楽天スーパーSALE 2027年9月", "9月4日(土)20時ごろから9月11日(土)1時59分ごろまで", "/rakuten/super-sale/",
      ["2024年から2026年まで、9月は4日20時から11日1時59分"], s="2027-09-04"),
    X("x-rsup-2027-12", "rakuten", "楽天スーパーSALE 2027年12月", "12月4日(土)20時ごろから12月11日(土)1時59分ごろまで", "/rakuten/super-sale/",
      ["2024年と2025年の12月は、4日から11日"], s="2027-12-04"),
    X("x-rbf-2027", "rakuten", "楽天ブラックフライデー 2027", "11月ごろ", "/rakuten/black-friday/", ["2024年と2025年は、どちらも11月下旬の20時に始まりました"],
      src="楽天の公式ニュース(過去2年の実績)", month="2027-11"),
    X("x-abf-2027", "amazon", "Amazon ブラックフライデー 2027", "11月ごろ", "/amazon/black-friday/", ["2024年と2025年は、どちらも11月下旬に始まりました"], src=SRC_OFFICIAL + "(過去2年の実績)", month="2027-11"),
    X("x-ashin-2027", "amazon", "Amazon 新生活セール 2027", "2月下旬から3月ごろ", "/amazon/sale-calendar/",
      ["2025年は、2月28日から3月4日と、3月28日から4月1日の2回", "2026年は、本セールが3月6日から9日"], month="2027-03"),
    X("x-apd-2027", "amazon", "プライムデー 2027", "7月10日(土)ごろ(先行セールは本セールの3日前から)", "/amazon/prime-day/",
      ["2025年は、本セールが7月11日から14日、先行セールが7月8日から", "2026年は、本セールが7月10日から13日、先行セールが7月7日から"], src=SRC_OFFICIAL + "(過去2年の実績)", s="2027-07-10",
      note="2026年の日程の発表は、開始の3週間ほど前の6月16日でした。"),
    X("x-akan-2027", "amazon", "プライム感謝祭 2027", "10月上旬から中旬ごろ", "/amazon/prime-appreciation/",
      ["2025年は、先行セールが10月4日から、本セールが10月7日から10日", "2026年は、先行セールが10月13日から、本セールが10月16日から19日"], month="2027-10"),
    X("x-ypp-2027-03", "yahoo", "超PayPay祭 2027年3月", "3月3日(水)12時ごろから、3週間ほど", "/yahoo/",
      ["2025年は、3月3日12時から23日", "2026年は、3月3日12時から22日"], s="2027-03-03"),
    X("x-ypp-2027-07", "yahoo", "超PayPay祭 2027年夏", "6月下旬から7月上旬ごろ", "/yahoo/",
      ["2025年は、7月1日から27日", "2026年は、6月26日12時から7月12日"], month="2027-07"),
]

for _x in EXPECTED:                                                          # 2027 の予想は 2026-12-24 に、新しい発表がないか見直した(Yahoo! お得ガイド・About Amazon・検索)
    _x["checked"] = {}.get(_x["id"], "2026-12-24")      # 初売りの2件は 12/25 に、発表がまだないことを見直した

NOTICES = [
    N("n-ybf-2026", "yahoo", "ブラックフライデー 2026 の条件・上限などを事前公開", "2026-11-16", "11月16日(月)12時", "/yahoo/", "報道(スマートウォッチライフ)",
      note="一部の目玉商品も、この時刻から特設ページで先に公開される予定と伝えられています。"),
]

# 2027-01-01 の朝の更新
ENT.update({"iherb": ("iHerb", "i", "ec"), "storm": ("STORM", "S", "brand"), "sycom": ("サイコム", "サ", "brand"), "jal": ("JAL", "J", "web"),
            "epicgames": ("Epic Games Store", "E", "ec"), "acer": ("Acer公式オンラインストア", "A", "brand"), "soramachi": ("東京ソラマチ", "ソ", "store"), "joinus": ("ジョイナス", "ジ", "store")})
AFF.ENT_NAME.update({k: v[0] for k, v in ENT.items()})
EXTRA_CONFIRMED += [
    C("c-nojima-hatsuuri-2027", "nojima", "ノジマの初売り(店舗)", "2027-01-01", "2027-01-15", _span("2027-01-01", "2027-01-15", "", ""), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-aoki-hatsuuri-2027", "aoki", "AOKI 年始初売り", "2027-01-01", "2027-01-05", _span("2027-01-01", "2027-01-05", "", ""), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-lohaco-osouji-2611", "yahoo", "LOHACO 大掃除と寒さ対策・日用品ストックまとめ割", "2026-11-02", "2027-01-15", _span("2026-11-02", "2027-01-15", "12:00", "12:00"), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-iherb-newyear-2027", "iherb", "iHerb 新春・初磨きセール", "2027-01-02", "2027-01-12", _span("2027-01-02", "2027-01-12", "03:00", "03:00"), "", src=SRC_PRESS, checked="2027-01-01"),
    C("c-muumuu-gws-2701", "muumuu", "ムームードメイン Google Workspace 割引キャンペーン(1月)", "2027-01-01", "2027-01-31", _span("2027-01-01", "2027-01-31", "00:00", "23:59"), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-storm-yearend-2612", "storm", "STORM 年末年始キャンペーン", "2026-12-21", "2027-01-11", _span("2026-12-21", "2027-01-11", "", ""), "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-sycom-winter-2026", "sycom", "サイコム 冬の特大キャンペーン(終了日)", "2027-01-18", "2027-01-18", f"{jpd('2027-01-18', True)}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2027-01-01"),
    C("c-ksdenki-online-hatsuuri-2027", "ksdenki", "ケーズデンキオンラインショップの初売り", "2027-01-02", "2027-01-08", _span("2027-01-02", "2027-01-08", "10:00", "23:59"), "", src=PRESS2, checked="2027-01-01"),
    C("c-xiaomi-fukubukuro-2027", "xiaomi", "Xiaomi 新春福袋2027", "2026-12-24", "2027-01-07", _span("2026-12-24", "2027-01-07", "00:00", "23:59"), "", src=PRESS2, checked="2027-01-01"),
    C("c-jal-lunlun-newyear-2027", "jal", "JALunLun 新春セール2027", "2027-01-04", "2027-01-20", _span("2027-01-04", "2027-01-20", "17:00", "23:59"), "", src=PRESS2, checked="2027-01-01"),
    C("c-yamada-web-hatsuuri-2027", "yamada", "ヤマダウェブコムの初売り(開始日)", "2027-01-01", "2027-01-01", f"{jpd('2027-01-01', True)}0時から(終了日は確認していません)", "", src=PRESS2, checked="2027-01-01"),
    C("c-epic-holiday-2026", "epicgames", "Epic Games Store ホリデーセール", "2026-12-11", "2027-01-08", _span("2026-12-11", "2027-01-08", "01:00", "01:00"), "", src=PRESS2, checked="2027-01-01"),
    C("c-acer-holiday-2026", "acer", "Acer公式ストア Holiday&Winterセール(終了日)", "2027-01-12", "2027-01-12", f"{jpd('2027-01-12', True)}の11時59分まで(開始日は確認していません)", "", src=PRESS2, checked="2027-01-01"),
    C("c-soramachi-hatsusora-2027", "soramachi", "東京ソラマチ 初空バーゲン", "2027-01-01", "2027-01-31", _span("2027-01-01", "2027-01-31", "", ""), "", src=PRESS2, checked="2027-01-01"),
    C("c-laforet-hatsuuri-2027", "laforet", "ラフォーレ原宿の新春初売り", "2027-01-01", "2027-01-07", _span("2027-01-01", "2027-01-07", "", ""), "", src=PRESS2, checked="2027-01-01"),
    C("c-joinus-bazar-2027", "joinus", "JOINUS BAZAR", "2027-01-03", "2027-01-11", _span("2027-01-03", "2027-01-11", "", ""), "", src=PRESS2, checked="2027-01-01"),
    C("c-pana-fuyu-coupon-2612", "panasonic", "パナソニックストア 冬のくらし応援クーポン", "2026-12-25", "2027-01-11", _span("2026-12-25", "2027-01-11", "", ""), "", src=SRC_PAGE, checked="2027-01-01"),
]


EXTRA_CONFIRMED += [
    C("c-kojima-net-hatsuuri-2027", "kojima", "コジマネット 新春初売りセール(終了日)", "2027-01-08", "2027-01-08", f"{jpd('2027-01-08', True)}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-komeri-net-hatsuuri-2027", "komeri", "コメリドットコム 新春初売り", "2027-01-01", "2027-01-11", _span("2027-01-01", "2027-01-11", "", ""), "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-bic-net-hatsuuri-2027", "bic", "ビックカメラ.com 新春初売りセール", "2027-01-01", "2027-01-03", _span("2027-01-01", "2027-01-03", "", ""), "", src=SRC_PAGE, checked="2027-01-02"),
    C("c-japanet-hatsuuri-2027", "japanet", "ジャパネット 初売大特価(終了日)", "2027-01-12", "2027-01-12", f"{jpd('2027-01-12', True)}まで(開始日は確認していません)", "", src=SRC_PAGE, checked="2027-01-02"),
    C("y-suntory-0102", "yahoo", "Yahoo!ショッピング サントリー対象商品の先着クーポン(対象者限定)", "2027-01-02", "2027-01-31", _span("2027-01-02", "2027-01-31", "", ""), "/yahoo/", src=SRC_PAGE, checked="2027-01-02"),
    C("y-payment-coupon-0108", "yahoo", "Yahoo!ショッピング 指定決済クーポン(対象者限定)", "2027-01-08", "2027-01-29", _span("2027-01-08", "2027-01-29", "00:00", "00:00"), "/yahoo/", src=SRC_PAGE, checked="2027-01-02"),
    C("c-seven-shinnensai-2027", "seven", "セブン-イレブン新年祭2027", "2026-12-26", "2027-01-04", _span("2026-12-26", "2027-01-04", "", ""), "", src=PRESS2, checked="2027-01-02"),
    C("c-cio-fukubukuro-2027", "cio", "CIO 福袋2027", "2026-12-16", "2027-01-11", _span("2026-12-16", "2027-01-11", "", "23:59"), "", src=PRESS2, checked="2027-01-02"),
    C("c-xreal-fukubukuro-2027", "xreal", "XREAL 福袋2027", "2026-12-14", "2027-01-15", _span("2026-12-14", "2027-01-15", "12:00", "23:59"), "", src=PRESS2, checked="2027-01-02"),
    C("c-huawei-fukubukuro-2027", "huawei", "HUAWEI 福袋2027", "2026-12-15", "2027-01-15", _span("2026-12-15", "2027-01-15", "", "23:59"), "", src=PRESS2, checked="2027-01-02"),
]


REGULAR = [
    R("r-rak-50", "rakuten", "5と0のつく日", "毎月5・10・15・20・25・30日", "/rakuten/pointday/",
      "楽天カードで楽天市場を使うと、特典の1倍が足されます。エントリーが必要で、特典の上限は月1,000ポイントです。2月に30日はありません。", "楽天の案内", pattern=[5, 10, 15, 20, 25, 30],
      checked=CHECKED),
    R("r-rak-w", "rakuten", "ワンダフルデー", "毎月1日", "/rakuten/", "エントリーして、合計の購入額が条件に届くと、全ショップのポイントが3倍になります。条件の金額は、楽天の公式ページにあります。クーポンは前日の朝10時から配られます。",
      "楽天の公式ページ", pattern=[1]),
    R("r-yah-1", "yahoo", "ファーストデイ", "毎月1日", "/yahoo/", "「プレミアムな日曜日」や「爆買WEEK」と重なる月は開かれません。", "Yahoo!ショッピングの公式ページ(お得ガイド)", pattern=[1]),
    R("r-yah-5", "yahoo", "5のつく日", "毎月5・15・25日", "/yahoo/", "2026年9月5日から、期間限定PayPayポイントの上限が、1人あたりの額で決まっています。額は、公式のお得ガイドにあります。2026年11月25日は、ブラックフライデーのため開かれません。",
      "Yahoo!ショッピングの公式ページ(お得ガイド)", pattern=[5, 15, 25], skip=["2026-11-25"]),
    R("r-yah-29", "yahoo", "ニクの日キャンペーン", "原則毎月29日", "/yahoo/", "不定期の開催で、中止になる月があります。", "Yahoo!ショッピングの公式ページ(お得ガイド)", pattern=[29]),
    R("r-yah-sun", "yahoo", "プレミアムな日曜日", "公式が日付を挙げている日", "/yahoo/", "公式は、2026年12月の6日・13日・27日と、2027年1月の3日・10日・17日・24日、2月の7日を挙げています。", "Yahoo!ショッピングの公式ページ(お得ガイド)",
      days=["2026-12-06", "2026-12-13", "2026-12-27", "2027-01-03", "2027-01-10", "2027-01-17", "2027-01-24", "2027-02-07"]),
    R("r-yah-kan", "yahoo", "ヤフショ感謝デー", "公式が日付を挙げている日", "/yahoo/", "公式は、2026年12月の11日・22日と、2027年1月の11日・22日、2月の11日・22日を挙げています。エントリーが必要です。", "Yahoo!ショッピングの公式ページ(お得ガイド)",
      days=["2026-12-11", "2026-12-22", "2027-01-11", "2027-01-22", "2027-02-11", "2027-02-22"]),
]


# ------------------------------------------------------------------ assembling
def all_items() -> list[dict]:
    from sites.kaidoki.gen import facts
    items = [ev_item(ev) for ev in facts.EVENTS if ev["end"] >= "2026-01-01"] + [dict(x) for x in EXTRA_CONFIRMED] + [dict(x) for x in EXPECTED] + [dict(x) for x in NOTICES]
    for r in REGULAR:
        r = dict(r)
        if r["pattern"]:
            days, x = [], REGULAR_FROM
            while x <= REGULAR_TO:
                if x.day in r["pattern"] and x.isoformat() not in r["skip"]:
                    days.append(x.isoformat())
                x += timedelta(days=1)
            r["days"] = days
        items.append(r)
    for it in items:
        it.setdefault("mo", None)
        it.setdefault("days", None)
    return items


def for_mall(items: list[dict], mall: str | None) -> list[dict]:
    return [i for i in items if not mall or i["mall"] == mall]


def end_only(it: dict) -> bool:
    """Only the end day of the sale was read ("(終了日)" in its name): its s is that day and is not a start."""
    return "(終了日)" in it["title"]


def covers(it: dict, day: date) -> bool:
    if it.get("days") is not None:
        return day.isoformat() in it["days"]
    if it.get("s"):
        return d(it["s"]) <= day <= d(it["e"] or it["s"])
    return False


def months() -> list[str]:
    y, m = map(int, MIN_YM.split("-"))
    out = []
    while f"{y}-{m:02d}" <= MAX_YM:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def payload(items: list[dict]) -> str:
    rows = []
    for it in items:
        row = {"id": it["id"], "k": it["kind"], "m": it["mall"], "g": ENT[it["mall"]][2], "t": it["title"], "w": it["when"], "h": it["href"]}
        shown = []
        for l in AFF.links_for(it):
            if AFF.publishable(l) and l["key"] in AFF.ISSUED:
                shown.append({"t": l["key"]})      # an obtained code: not copied into the data; calendar.js takes it from the page's <template> (ad_templates)
            elif AFF.publishable(l) and l["kind"] == "rakuten":
                shown.append({"t": AFF.rakuten_template_key(l)})      # an issued Rakuten code: the same way
            elif AFF.anchor(l, False):
                shown.append(AFF.anchor(l, False))
        if shown:
            row["a"] = shown          # the affiliate links (each already with its PR rel); calendar.js writes them under the day's entry
        if it.get("days") is not None:
            row["d"] = it["days"]
        elif it.get("s"):
            row["s"], row["e"] = it["s"], it["e"] or it["s"]
        if it["kind"] == "expected" and it.get("s"):
            row["e"] = it["s"]                          # an expected entry marks its first day only
        rows.append(row)
    return json.dumps({"items": rows, "min": MIN_YM, "max": MAX_YM, "ent": {k: [v[0], v[1]] for k, v in ENT.items()}, "seg": SEGMENTS}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def ad_templates(items: list[dict]) -> str:
    """The obtained codes the day's detail may show, each once and whole, in an inert <template> (nothing loads until the script puts it on the page)."""
    links = [l for it in items for l in AFF.links_for(it) if AFF.publishable(l)]
    codes = {l["key"]: AFF.ISSUED[l["key"]] for l in links if l["key"] in AFF.ISSUED}
    codes.update({AFF.rakuten_template_key(l): AFF.anchor(l) for l in links if l["kind"] == "rakuten"})
    return "".join(f'<template class="cal-ad" data-ad="{k}">{codes[k]}</template>' for k in sorted(codes))


# ------------------------------------------------------------------ html
def e(v) -> str:
    return escape(str(v), quote=True)


def mark(it: dict) -> str:
    label, sym, _ = KINDS[it["kind"]]
    mall_title, letter, _ = ENT[it["mall"]]
    return (f'<li class="cal-mk k-{it["kind"]}" title="{e(mall_title)} {e(label)} {e(it["title"])}"><span aria-hidden="true">{letter}{sym}</span>'
            f'<span class="sr">{e(mall_title)} {e(label)} {e(it["title"])}</span></li>')


def grid(ym: str, items: list[dict], today: date) -> str:
    y, m = map(int, ym.split("-"))
    first = date(y, m, 1)
    start = first - timedelta(days=first.weekday())
    rows = ""
    cur = start
    while cur <= date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1) or cur.weekday() != 0:
        if cur.weekday() == 0:
            rows += "<tr>"
        inm = cur.month == m
        todays = [it for it in items if covers(it, cur)] if inm else []
        todays.sort(key=lambda it: 0 if (it.get("days") is not None or it.get("s") == cur.isoformat()) else 1)      # the sales that start on the day first, the ones running on after
        marks = "".join(mark(it) for it in todays[:3]) + (f'<li class="cal-more">+{len(todays) - 3}</li>' if len(todays) > 3 else "")
        cls = "cal-day" + ("" if inm else " is-out") + (" is-today" if cur == today else "") + (" has-ev" if todays else "")
        label = f"{cur.month}月{cur.day}日" if inm else ""
        rows += (f'<td class="{cls}" data-date="{cur.isoformat()}"' + (f' aria-label="{label}"' if inm else ' aria-hidden="true"') + f'><span class="cal-num">{cur.day if inm else ""}</span>'
                 + (f'<ul class="cal-mks">{marks}</ul>' if marks else "") + "</td>")
        if cur.weekday() == 6:
            rows += "</tr>"
        cur += timedelta(days=1)
    head = "".join(f'<th scope="col" class="{"sat" if i == 5 else "sun" if i == 6 else ""}">{c}</th>' for i, c in enumerate(WD))
    return f'<table class="cal-grid"><caption class="sr">{y}年{m}月のカレンダー</caption><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'


def legend() -> str:
    return ('<ul class="cal-legend" aria-label="凡例">' + "".join(
        f'<li><span class="cal-mk k-{k}"><span aria-hidden="true">{sym}</span></span><strong>{e(label)}</strong><span>{e(txt)}</span></li>' for k, (label, sym, txt) in KINDS.items())
        + '<li class="cal-legend-mall"><span class="cal-mk k-letters"><span aria-hidden="true">楽 A Y</span></span><span>マークの文字は店名の頭文字です(楽は楽天市場、AはAmazon、YはYahoo!ショッピング)。マークに触れると、正式な名前が表示されます。</span></li></ul>')


def controls(mall: str | None, items: list[dict]) -> str:
    kinds = "".join(f'<label><input type="checkbox" data-kind="{k}" checked> {sym} {e(label)}</label>' for k, (label, sym, _) in KINDS.items())
    present = {it["mall"] for it in items}
    segs = "" if mall else "".join(f'<label><input type="checkbox" data-seg="{k}" checked> {e(t)}</label>' for k, t in SEGMENTS.items() if any(ENT[m][2] == k for m in present))
    malls = "" if mall else ("".join(f'<label><input type="checkbox" data-mall="{k}" checked> {e(t)}</label>' for k, (t, _) in MALLS.items()))
    return (f'<div class="cal-controls" hidden><fieldset><legend>種類</legend>{kinds}</fieldset>' + (f'<fieldset><legend>区分</legend>{segs}</fieldset>' if segs else "") + (f'<fieldset><legend>大型モール</legend>{malls}</fieldset>' if malls else "") + "</div>")


def item_li(it: dict) -> str:
    label, sym, _ = KINDS[it["kind"]]
    mall_title = ENT[it["mall"]][0]
    dates = ""
    if it.get("s") and it["kind"] != "regular":
        dates = f' data-s="{it["s"]}" data-e="{it["e"] or it["s"]}" data-et="{end_hm(it)}" data-st="{start_hm(it)}"' + (" data-endonly" if end_only(it) else "")
    extra = f'<p class="cal-note">{e(it["note"])}</p>' if it.get("note") else ""
    ann = f'<p class="cal-note">公式が発表を予定している日時は、{e(it["announce"])}です。</p>' if it.get("announce") else ""
    basis = ""
    if it.get("basis"):
        basis = '<details class="cal-basis"><summary>予想の根拠(過去の実績)</summary><ul>' + "".join(f"<li>{e(b)}</li>" for b in it["basis"]) + "</ul></details>"
    return (f'<li class="cal-item k-{it["kind"]}" data-mall="{it["mall"]}" data-seg="{ENT[it["mall"]][2]}" data-kind="{it["kind"]}"{dates}><div class="cal-head"><span class="cal-badge k-{it["kind"]}">{sym} {e(label)}</span>'
            f'<span class="cal-mall">{e(mall_title)}</span><span class="cal-seg">{e(SEGMENTS[ENT[it["mall"]][2]])}</span><span class="cal-live" data-live></span></div>'
            f'<h4>{f'<a href="{e(it["href"])}">{e(it["title"])}</a>' if it["href"] else e(it["title"])}</h4><p class="cal-when">{e(it["when"])}</p>{extra}{ann}{basis}'
            f'<p class="cal-src">確認日 {e(it["checked"].replace("-", "/"))}</p>{AFF.lines(AFF.links_for(it))}</li>')


def month_section(ym: str, items: list[dict], shown: bool) -> str:
    y, m = map(int, ym.split("-"))
    a, b = date(y, m, 1), date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    dated, regs, undated = [], [], []
    for it in items:
        if it["kind"] == "regular":
            ds = [x for x in (it["days"] or []) if a <= d(x) <= b]
            if ds:
                regs.append((it, ds))
        elif it.get("s"):
            if d(it["s"]) <= b and d(it["e"] or it["s"]) >= a:
                dated.append(it)
        elif it.get("mo") == ym:
            undated.append(it)
    dated.sort(key=lambda it: (it["s"], it["title"]))
    out = ""
    if dated:
        out += '<ul class="cal-list">' + "".join(item_li(it) for it in dated) + "</ul>"
    if regs:
        out += '<h4 class="cal-sub">毎月の定例</h4><ul class="cal-list">' + "".join(
            item_li(dict(it, when=it["when"] + ": この月は " + "・".join(f"{d(x).day}日" for x in ds))) for it, ds in regs) + "</ul>"
    if undated:
        out += '<h4 class="cal-sub">日付が決まっていないもの</h4><ul class="cal-list">' + "".join(item_li(it) for it in undated) + "</ul>"
    if not out:
        out = '<p class="cal-empty">この月に載せられる予定は、いまのところありません。未発表の予定は推測しません。</p>'
    return f'<section class="cal-month" id="m-{ym}" data-month="{ym}"' + ("" if shown else " hidden") + f'><h3>{y}年{m}月の予定</h3>{out}</section>'


def calendar_block(items: list[dict], mall: str | None, today: date) -> str:
    """The month grid (first view: the month of `today`), the controls the script shows, the list of every month (the script shows one) and the data."""
    ym = f"{today.year}-{today.month:02d}"
    y, m = today.year, today.month
    its = for_mall(items, mall)
    name = MALLS[mall][0] if mall else "全モール・全ショップ"
    bar = (f'<div class="cal-bar"><button type="button" class="small-btn cal-prev" aria-label="前の月">← 前の月</button><h3 class="cal-title" aria-live="polite">{y}年{m}月</h3>'
           f'<button type="button" class="small-btn cal-next" aria-label="次の月">次の月 →</button><button type="button" class="small-btn cal-today">今月へ</button></div>')
    secs = "".join(month_section(x, its, x == ym) for x in months())
    return (f'<div class="cal" data-cal data-mall="{mall or "all"}" data-ym="{ym}" data-min="{MIN_YM}" data-max="{MAX_YM}"><p class="cal-name">{e(name)}のカレンダー</p>{AFF.disclosure()}{bar}{controls(mall, its)}'
            f'<div class="tablewrap cal-scroll">{grid(ym, its, today)}</div>{legend()}'
            f'<div class="cal-detail" aria-live="polite" hidden></div>'
            f'<div class="cal-lists"><p class="cal-listlead">下の一覧は、カレンダーの月に合わせて切り替わります。スクリプトが動かないときは、すべての月の予定が日付順に続きます。</p>'
            f'<p class="cal-all" hidden><button type="button" class="small-btn cal-showall">すべての月を表示する</button></p>{secs}</div>'
            f'<script type="application/json" class="cal-data">{payload(its)}</script>{ad_templates(its)}</div>')


def upcoming_rows(items: list[dict], mall: str | None, today: date) -> list[dict]:
    """The coming and running sales (confirmed, expected, the day an organiser will announce) of the mall(s), by the day they start.  A monthly rule is not here (it has its own table)."""
    out = []
    for it in for_mall(items, mall):
        if it["kind"] == "regular":
            continue
        if it.get("s"):
            if over(it, today):
                continue
        elif not it.get("mo") or it["mo"] < f"{today.year}-{today.month:02d}":
            continue
        out.append(it)
    out.sort(key=lambda it: ((it.get("s") or (it["mo"] + "-31")), 0 if it["kind"] == "confirmed" else 1, it["title"]))
    return out


def _upcoming_days(it: dict) -> tuple[str, str]:
    """(the first day, the last day) as shown: what is not known is said so."""
    if not it.get("s"):
        return f"{int(it['mo'][5:])}月ごろ", "未発表"
    s, en = jpd(it["s"], True), jpd(it["e"] or it["s"], True)
    if it["kind"] == "expected":
        return f"{s}ごろ", (f"{en}ごろ" if (it["e"] or it["s"]) != it["s"] else "未発表")
    if "(終了日)" in it["title"]:
        return "確認していません", en
    if "(開始日)" in it["title"]:
        return s, "未発表"
    return s, en


def upcoming_table(items: list[dict], mall: str | None, today: date) -> str:
    rows = ""
    for it in upcoming_rows(items, mall, today):
        label, sym, _ = KINDS[it["kind"]]
        a, b = _upcoming_days(it)
        title = f'<a href="{e(it["href"])}">{e(it["title"])}</a>' if it["href"] else e(it["title"])
        rows += (f'<tr class="k-{it["kind"]}" data-kind="{it["kind"]}" data-id="{e(it["id"])}"><td><span class="cal-badge k-{it["kind"]}">{sym} {e(label)}</span></td>'
                 f'<th scope="row">{title}<br><small>{e(ENT[it["mall"]][0])}</small>{AFF.lines(AFF.links_for(it))}</th><td>{e(a)}</td><td>{e(b)}</td></tr>')
    if not rows:
        return ""
    return (AFF.disclosure() + '<div class="tablewrap"><table class="cal-table cal-upcoming"><caption>これから開かれる企画(開催中を含む。開始日の順)</caption><thead><tr><th scope="col">区分</th><th scope="col">名前</th>'
            '<th scope="col">開始日</th><th scope="col">終了日</th></tr></thead><tbody>' + rows + "</tbody></table></div>")


def regular_table(items: list[dict], mall: str | None) -> str:
    rows = ""
    for it in for_mall(items, mall):
        if it["kind"] != "regular":
            continue
        nxt = " ".join(it["days"] or [])
        rows += (f'<tr data-next="{e(nxt)}"><th scope="row">{f'<a href="{e(it["href"])}">{e(it["title"])}</a>' if it["href"] else e(it["title"])}<br><small>{e(ENT[it["mall"]][0])}</small>{AFF.lines(AFF.links_for(it))}</th><td>{e(it["when"])}</td>'
                 f'<td>{e(it["note"])}</td><td><span class="cal-next-day" data-next-day></span></td><td>{e(it["checked"].replace("-", "/"))}</td></tr>')
    if not rows:
        return ""
    return ('<div class="tablewrap"><table class="cal-table"><caption>毎月の定例</caption><thead><tr><th scope="col">名前</th><th scope="col">開かれる日</th><th scope="col">条件</th>'
            '<th scope="col">次の日</th><th scope="col">確認日</th></tr></thead><tbody>' + rows + "</tbody></table></div>")


def basis_table(items: list[dict], mall: str | None) -> str:
    rows = ""
    for it in for_mall(items, mall):
        if it["kind"] != "expected":
            continue
        rows += (f'<tr><th scope="row">{f'<a href="{e(it["href"])}">{e(it["title"])}</a>' if it["href"] else e(it["title"])}<br><small>{e(ENT[it["mall"]][0])}</small>{AFF.lines(AFF.links_for(it))}</th><td>{e(it["when"])}</td>'
                 f'<td><ul>{"".join(f"<li>{e(b)}</li>" for b in it["basis"])}</ul></td></tr>')
    if not rows:
        return ""
    return ('<div class="tablewrap"><table class="cal-table"><caption>例年の予想と、その根拠</caption><thead><tr><th scope="col">名前</th><th scope="col">予想</th><th scope="col">過去の実績</th></tr></thead><tbody>' + rows + "</tbody></table></div>")


def counts(items: list[dict]) -> dict:
    out: dict = {}
    for it in items:
        out.setdefault(it["mall"], {}).setdefault(it["kind"], 0)
        out[it["mall"]][it["kind"]] += 1
        if it["kind"] == "regular":
            out[it["mall"]]["regular_days"] = out[it["mall"]].get("regular_days", 0) + len(it["days"] or [])
    return out


# ------------------------------------------------------------------ the top page: "これから2週間の日程"
HOME_DAYS, HOME_MAX, HOME_POOL_DAYS = 14, 8, 60
KIND_ORDER = {"confirmed": 0, "notice": 1, "expected": 2, "regular": 3}


def home_pool(items: list[dict], today: date) -> list[dict]:
    """Every entry that can fall in the window within HOME_POOL_DAYS (the script picks the visitor's own two weeks from them); a monthly day appears as its next three days."""
    hi = today + timedelta(days=HOME_POOL_DAYS)
    pool = []
    for it in items:
        if it["kind"] == "regular":
            for x in [x for x in (it["days"] or []) if today <= d(x) <= hi][:3]:
                pool.append(dict(it, id=f'{it["id"]}@{x}', rule=it["id"], s=x, e=x, when=f'{jpd(x)}、{it["when"]}'))
        elif it.get("s") and "(終了日)" not in it["title"] and not over(it, today) and d(it["s"]) <= hi:      # an entry with only an end day is not a "coming" sale
            pool.append(dict(it, rule=""))
    seg = {"mall": 0, "ec": 1, "brand": 1, "store": 1, "web": 1}
    pool.sort(key=lambda it: (0 if d(it["s"]) >= today else 1, it["s"], seg[ENT[it["mall"]][2]], KIND_ORDER[it["kind"]]))
    return pool


def home_choose(pool: list[dict], today: date) -> list[str]:
    """The ids shown: the entries that run in [today, today + HOME_DAYS - 1], the first day of each monthly rule only, at most HOME_MAX (calendar.js does the same with the visitor's clock)."""
    end = today + timedelta(days=HOME_DAYS - 1)
    out, seen = [], set()
    for it in pool:
        if d(it["s"]) <= end and not over(it, today):
            if it["rule"]:
                if it["rule"] in seen:
                    continue
                seen.add(it["rule"])
            out.append(it["id"])
        if len(out) >= HOME_MAX:
            break
    return out


def home_li(it: dict, shown: bool) -> str:
    label, sym, _ = KINDS[it["kind"]]
    title = f'<a href="{e(it["href"])}">{e(it["title"])}</a>' if it["href"] else e(it["title"])
    return (f'<li class="cal-item k-{it["kind"]}" data-kind="{it["kind"]}" data-s="{it["s"]}" data-e="{it["e"] or it["s"]}" data-et="{end_hm(it)}" data-st="{start_hm(it)}" data-rule="{e(it["rule"])}" data-id="{e(it["id"])}"{"" if shown else " hidden"}>'
            f'<div class="cal-head"><span class="cal-badge k-{it["kind"]}">{sym} {e(label)}</span><span class="cal-mall">{e(ENT[it["mall"]][0])}</span><span class="cal-live" data-live></span></div>'
            f'<h4>{title}</h4><p class="cal-when">{e(it["when"])}</p>{AFF.lines(AFF.links_for(it))}</li>')


def home_block(items: list[dict], today: date) -> str:
    pool = home_pool(items, today)
    chosen = set(home_choose(pool, today))
    lis = "".join(home_li(it, it["id"] in chosen) for it in pool)
    return (f'<section class="home-cal" data-fortnight data-days="{HOME_DAYS}" data-max="{HOME_MAX}"><h3>これから2週間の日程</h3>{AFF.disclosure()}'
            f'<p class="cal-note">赤い●は確定、破線の◇は例年の予想、↻は毎月の定例、▲は発表予定日です。予想は、決まった日程ではありません。</p>'
            f'<ul class="cal-list home-cal-list">{lis}</ul><p class="cal-empty" data-fortnight-empty{"" if not chosen else " hidden"}>この2週間に載せられる予定は、いまのところありません。</p>'
            f'<div class="home-cal-links"><a class="btn btn-red" href="/calendar/">月間カレンダーを見る →</a>'
            + "".join(f'<a class="btn btn-light" href="{CAL_PATH[m]}">{e(MALLS[m][0])}のカレンダー</a>' for m in MALLS) + "</div></section>")


# ------------------------------------------------------------------ the top page's table 'いま分かっている日程': the same data as the calendar (every shop, not only the malls)
HOME_TABLE_DAYS, HOME_TABLE_MAX = 14, 16


def home_table_items(items: list[dict], today: date) -> list[dict]:
    """The confirmed dates and the 'to be announced on' days that run or start in [today, today + 13], by start day (an entry with only an end day is left out, as in the two weeks' list)."""
    end = today + timedelta(days=HOME_TABLE_DAYS - 1)
    rows = [it for it in items if it["kind"] in ("confirmed", "notice") and it.get("s") and "(終了日)" not in it["title"] and not over(it, today) and d(it["s"]) <= end]
    rows.sort(key=lambda it: ((0, it["s"]) if d(it["s"]) > today else (1, it["e"] or it["s"]), 0 if it["kind"] == "confirmed" else 1, it["title"]))      # the ones still to start by their start day, then the running ones by the day they end
    return rows


def home_table(items: list[dict], today: date) -> str:
    rows = home_table_items(items, today)
    body = ""
    keep = {it["id"] for it in sorted(rows, key=lambda it: it["mall"] not in MALLS)[:HOME_TABLE_MAX]}      # when the table is full, the three malls' sales are never the ones left out
    for it in [it for it in rows if it["id"] in keep]:
        s0, e0 = d(it["s"]), d(it["e"] or it["s"])
        if it["kind"] == "notice":
            name, nxt = "【発表予定日】" + it["title"], ("今日" if s0 == today else f"発表予定日まであと{(s0 - today).days}日")
        else:
            name, nxt = it["title"], ("開催中" if s0 <= today <= e0 else f"開始まであと{(s0 - today).days}日")
        live = f'data-sale-s="{it["s"]}" data-e="{it["e"] or it["s"]}" data-et="{end_hm(it)}" data-st="{start_hm(it)}" data-kind="{it["kind"]}"'      # on the cell: the linkage gate reads the rows as plain <tr>
        body += f'<tr><td>{e(ENT[it["mall"]][0])}</td><td>{e(name)}{AFF.lines(AFF.links_for(it))}</td><td>{e(it["when"])}</td><td {live}>{e(nxt)}</td></tr>'
    if not body:
        return ""
    more = f'<p class="cal-homelink"><a class="text-link" href="/calendar/">{"全部の日程は、月間カレンダーにあります" if len(rows) > HOME_TABLE_MAX else "ほかの日程は、月間カレンダーにあります"} →</a></p>'
    return (AFF.disclosure() + '<div class="tablewrap"><table><caption>これから2週間の確定した日程</caption><thead><tr><th scope="col">モール・ショップ</th><th scope="col">名前</th><th scope="col">期間</th><th scope="col">今日から</th></tr></thead><tbody>'
            + body + "</tbody></table></div>" + more)


# ------------------------------------------------------------------ the tables written in the pages: a row of a mall or of a calendar entry carries its links
TABLE_MALLS = {"楽天": "rakuten", "楽天市場": "rakuten", "Amazon": "amazon", "Yahoo!ショッピング": "yahoo"}
_ROW = re.compile(r"<tr\b[^>]*>.*?</tr>", flags=re.S)
_CELL = re.compile(r"(<t[hd]\b[^>]*>)(.*?)(</t[hd]>)", flags=re.S)


def row_links(name: str, items: list[dict]) -> list[dict]:
    """The links of a table row by the words of its first cell: a mall's name, or an entry's title (alone or after its mall's name).  Anything else has none."""
    m = "yahoo" if re.match(r"\d+月超PayPay祭", name) else TABLE_MALLS.get(name)      # a coming 超PayPay祭 written month first (the past years' rows are not matched)
    if m:
        return AFF.links_for({"mall": m, "id": m, "href": ""})
    for it in items:
        short = MALLS[it["mall"]][0].replace("市場", "") if it["mall"] in MALLS else ENT[it["mall"]][0]
        if name in (it["title"], f"{short} {it['title']}", f"{ENT[it['mall']][0]} {it['title']}"):
            return AFF.links_for(it)
    return []


def link_tables(page: str, items: list[dict]) -> str:
    """Add the affiliate links to the rows of the page's tables that name a partner and have none yet; the page gets the PR sentence if it had none."""
    added = []

    def row(m):
        tr = m.group(0)
        cell = _CELL.search(tr)
        if not cell or "aff-line" in tr or "sponsored" in tr:
            return tr
        name = html.unescape(re.sub(r"<[^>]+>", "", cell.group(2))).strip()
        links = row_links(name, items)
        if not links:
            return tr
        added.append(name)
        return tr[:cell.end(2)] + AFF.lines(links) + tr[cell.end(2):]

    def table(m):
        return _ROW.sub(row, m.group(0))

    out = re.sub(r"<table\b.*?</table>", table, page, flags=re.S)
    if added and "aff-disclose" not in out:
        first = re.search(r'(<div class="tablewrap">\s*)?<table\b', out)
        out = out[:first.start()] + AFF.disclosure() + out[first.start():]
    return out


# ------------------------------------------------------------------ the top page's slides: the coming big sales of the three malls (confirmed / announced / expected, told apart), then other shops' confirmed ones
HERO_OTHERS = 4                                    # the other shops' sales after the malls
HERO_OTHER_ORDER = ["google", "dhc", "playstation", "sonystore", "dyson", "nitori", "yamada", "asus", "lg", "sharp", "panasonic", "stardomain", "xdomain"]      # the nearest starts first (Google 11/20, DHC 11/21, ...), one card per shop
HERO_EXPECTED_DAYS = 45


def hero_kind(it: dict) -> str:
    """confirmed / announced (the month is announced, the days are not) / expected."""
    if it["kind"] == "expected" and it.get("announce"):
        return "announced"
    return it["kind"]


def hero_slides(items: list[dict], today: date) -> list[dict]:
    """The sales on the slides: every mall sale that is running or coming (confirmed with days, announced, expected within HERO_EXPECTED_DAYS days or this / next month),
    then the confirmed sales of the other shops (the nearest HERO_OTHERS, in HERO_OTHER_ORDER)."""
    nm = f"{today.year}-{today.month:02d}"
    nxt = f"{today.year + (today.month == 12)}-{today.month % 12 + 1:02d}"
    malls, others = [], []
    for it in items:
        if it["kind"] not in ("confirmed", "expected"):
            continue
        is_mall = ENT[it["mall"]][2] == "mall"
        if it["kind"] == "confirmed":
            if "(終了日)" in it["title"] or over(it, today):
                continue
            if is_mall:
                if d(it["s"]) <= today + timedelta(days=60):
                    malls.append(it)
            elif d(it["s"]) <= today + timedelta(days=30):
                others.append(it)
        elif is_mall:
            near = (it.get("s") and today <= d(it["s"]) <= today + timedelta(days=HERO_EXPECTED_DAYS)) or it.get("mo") in (nm, nxt)
            if near:
                malls.append(it)
    rank = {"confirmed": 0, "announced": 1, "expected": 2}
    malls.sort(key=lambda it: (rank[hero_kind(it)], it.get("s") or (it.get("mo") or "9999") + "-99", it["title"]))
    others.sort(key=lambda it: (HERO_OTHER_ORDER.index(it["mall"]) if it["mall"] in HERO_OTHER_ORDER else 99, it["s"]))
    best: dict[str, dict] = {}
    for it in sorted(others, key=lambda it: it["s"]):          # one card per shop: the sale that started last (the one that is running or coming next)
        best[it["mall"]] = it
    picked = sorted(best.values(), key=lambda it: (HERO_OTHER_ORDER.index(it["mall"]) if it["mall"] in HERO_OTHER_ORDER else 99, it["s"]))
    return malls + picked[:HERO_OTHERS]


HERO_BADGE = {"confirmed": ("確定", "●", "confirmed"), "announced": ("開催は発表済み・詳細待ち", "▲", "notice"), "expected": ("例年の予想", "◇", "expected")}


def hero_card(it: dict, n: int, total: int) -> str:
    label, sym, cls = HERO_BADGE[hero_kind(it)]
    title = f'<a href="{e(it["href"])}">{e(it["title"])}</a>' if it["href"] else e(it["title"])
    notes = ""
    if it["kind"] == "expected":
        notes += f'<p class="cal-note">予想の根拠: {e(it["basis"][0])}</p>' if it.get("basis") else ""
    if it.get("announce"):
        notes += f'<p class="cal-note">公式が発表を予定している日時は、{e(it["announce"])}です。</p>'
    if it.get("note") and it["kind"] != "expected":
        notes += f'<p class="cal-note">{e(it["note"])}</p>'
    dates = f' data-s="{it["s"]}" data-e="{it["e"] or it["s"]}" data-et="{end_hm(it)}" data-st="{start_hm(it)}"' if it.get("s") else ""
    more = f'<p class="hs-more"><a class="text-link" href="{e(it["href"])}">このセールのページを見る →</a></p>' if it["href"] else ""
    return (f'<li class="hs-slide cal-item k-{cls}" data-kind="{it["kind"]}" data-id="{e(it["id"])}"{dates} aria-roledescription="スライド" aria-label="{n} / {total}">'
            f'<div class="cal-head"><span class="cal-badge k-{cls}">{sym} {e(label)}</span><span class="cal-mall">{e(ENT[it["mall"]][0])}</span><span class="cal-seg">{e(SEGMENTS[ENT[it["mall"]][2]])}</span>'
            f'<span class="cal-live" data-live></span></div><h3>{title}</h3><p class="cal-when">{e(it["when"])}</p>{notes}'
            f'<p class="cal-src">確認日 {e(it["checked"].replace("-", "/"))}</p>{AFF.lines(AFF.links_for(it))}{more}</li>')


def hero_html(items: list[dict], today: date) -> str:
    sl = hero_slides(items, today)
    cards = "".join(hero_card(it, i + 1, len(sl)) for i, it in enumerate(sl))
    return ('<section class="hero-slides" data-slides aria-roledescription="カルーセル" aria-label="直近の大型セール"><div class="hs-head"><h2>直近の大型セール</h2>'
            '<p>開催中と、これから開くセールを全部並べています。確定・開催は発表済み・例年の予想は、バッジで分けています。</p>' + AFF.disclosure() + '</div>'
            f'<div class="hs-viewport"><ol class="hs-track">{cards}</ol></div>'
            '<div class="hs-controls" hidden><button type="button" class="hs-prev" aria-label="前のセール">←</button><div class="hs-dots"></div>'
            '<button type="button" class="hs-next" aria-label="次のセール">→</button><button type="button" class="hs-pause" aria-pressed="false">自動で切り替えを止める</button></div></section>')
