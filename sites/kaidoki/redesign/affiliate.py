"""Affiliate links of the calendar (owner 2026-11-12: every entry of an affiliated advertiser or mall carries its affiliate link, with the PR mark).

Four kinds of links, each in the form its programme gave:
  rakuten  the code the affiliate screen issued for the destination, as it is (sokuhou/rakutenlinks.py)
  amazon   <official page>?tag=<tag>   or   https://www.amazon.co.jp/s?k=<term>&tag=<tag>      (tag only; never a price or an image)
  vc       the ValueCommerce MyLink of the site (sid), code of the tool: //ck.jp.ap.valuecommerce.com/servlet/referral?sid=&pid=&vc_url=  and its 1x1 counter inside the link
  a8       the A8.net text link of the site: https://px.a8.net/svt/ejp?a8mat=...  and its 1x1 pixel after the link
Nothing of a mall's catalogue is shown: no product name, price, image or rank.  A shop with no programme and no store in a mall has no link (NO_LINK says why).
The codes below were read from the pages of the programmes' own tools on 2026-11-12 (ValueCommerce site 3787704, A8.net site of this calendar); they are used as the tools gave them.
"""
from __future__ import annotations

import hashlib
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import quote

from sokuhou import rakutenlinks

CFG = json.loads((Path(__file__).resolve().parents[1] / "config.json").read_text(encoding="utf-8"))
SITE_NAME = json.loads((Path(__file__).resolve().parent / "site.json").read_text(encoding="utf-8"))["name"]       # the redesign's name (config.json still has the old one)
REL = "nofollow sponsored noopener"
VC_SID = "3787704"
VC_PID = {"his": "892757627", "yahoo": "892746613", "nta": "892749530", "dhc": "892746566", "yamada": "892746569", "lenovo": "892748202", "minisforum": "892748204", "orbis": "892748240", "daimaru": "892748241", "belluna": "892748242", "ablenet": "892748243", "expedia": "892749934", "expedia_nenmatsu": "892770277", "jalan": "892753320"}               # ValueCommerce MyLink ad of each programme (Yahoo!ショッピング / DHCオンラインショップ)
A8_MAT = {"xdomain": ("4BGJFW+4W8GGY+CO4+15ORS2", "www15"), "xserver": ("4BEHX9+1F7FFM+CO4+6AZAQ", "www16"), "xbiz": ("4BEHX9+1GEAN6+CO4+3SZMKY", "www14"),
          # approved 2026-11-13, link codes read from the A8 tool (media 007 = this calendar).
          "alpen": ("4BGJFW+4V1L9E+3OSK+5YJRM", "www15"), "oisix": ("4BGJFW+6PQ50I+3RK+2T8BZM", "www13"),
          # read from the A8 tool (media 007, text materials) on 2026-11-15
          "muumuu": ("4BGJFW+5U65YA+348+1BNJ9E", "www16"), "mixhost": ("4BGJFW+6FLRQA+3JTE+5YJRM", "www10"), "lolipop": ("4BGJFW+30D1IA+348+5YZ76", "www14"),
          "sakura": ("4BGJFW+30YH42+D8Y+67RK2", "www12"), "happy": ("4BGOWL+1PBVSY+5MMG+5YZ76", "www13"), "stardomain": ("4BGJFW+5CWLEQ+1WTI+C0B9U", "www16"), "nenga": ("4BGH3G+CRMSF6+33J0+15OK2A", "www15"), "onamae": ("4BECH2+C50BFM+50+2HHVNM", "www12"),
          "colorfulbox": ("4BGTLP+F5D7J6+42SG+5YRHE", "www10")}      # approved 2026-11-25

YAHOO_GUIDE = "https://shopping.yahoo.co.jp/promotion/campaign/guide/"
RAKUTEN_EVENT = {"/rakuten/super-sale/": "https://event.rakuten.co.jp/campaign/supersale/", "/rakuten/marathon/": "https://event.rakuten.co.jp/campaign/point-up/marathon/",
                 "/rakuten/hatsuuri/": "https://event.rakuten.co.jp/newyear/", "/rakuten/pointday/": "https://event.rakuten.co.jp/card/pointday/"}
RAKUTEN_DEFAULT = "https://event.rakuten.co.jp/"
AMAZON_PAGE = {"/amazon/black-friday/": "https://www.amazon.co.jp/blackfriday", "/amazon/prime-day/": "https://www.amazon.co.jp/primeday", "/amazon/prime-day-early/": "https://www.amazon.co.jp/primeday"}
AMAZON_DEFAULT = "https://www.amazon.co.jp/gp/goldbox"
MALL_NAME = {"rakuten": "楽天市場", "amazon": "Amazon", "yahoo": "Yahoo!ショッピング"}
PROGRAMME = {"rakuten": "楽天アフィリエイト", "amazon": "Amazonアソシエイト", "vc": "バリューコマース", "a8": "A8.net"}

# A shop with no programme of the three ASPs: its stores in the malls (each opened in a browser on 2026-11-12: the store page opens and is the shop's own).  ("amazon_s" = a search page of Amazon.)
STORES = {
    "abcmart": [("rakuten", "https://www.rakuten.co.jp/abc-mart/")],   # ABC-MART楽天市場店(2026-11-28 ストアのページが開くことを確認)
    "newyorker": [("rakuten", "https://www.rakuten.co.jp/newyorker/")],   # NEWYORKERの楽天市場店(2026-11-28 ストアのページが開くことを確認)
    "nitori": [("rakuten", "https://www.rakuten.co.jp/nitori/")],
    "dyson": [("rakuten", "https://www.rakuten.co.jp/dyson/"), ("yahoo", "https://store.shopping.yahoo.co.jp/dyson/"), ("amazon_s", "ダイソン")],
    "panasonic": [("rakuten", "https://www.rakuten.co.jp/panasonic-store/"), ("yahoo", "https://store.shopping.yahoo.co.jp/panasonic-store/"), ("amazon_s", "パナソニック")],
    "asus": [("rakuten", "https://www.rakuten.co.jp/asus-store/")],
    "nec": [("rakuten", "https://www.rakuten.co.jp/nec-direct/")],
    "yamada": [("rakuten", "https://www.rakuten.co.jp/yamada-denki/"), ("yahoo", "https://store.shopping.yahoo.co.jp/yamada-denki/")],   # ヤマダ電機 楽天市場店 / ヤマダデンキ Yahoo!店(2026-11-12 実際に開いて確認)
    "yogibo": [("rakuten", "https://www.rakuten.co.jp/yogibo/")],
    "zoff": [("rakuten", "https://www.rakuten.co.jp/zoff/")],
    "kojima": [("rakuten", "https://www.rakuten.co.jp/r-kojima/")],
    "dreame": [("amazon_s", "Dreame")],
    "hayakawa": [("amazon_s", "早川書房")],
    "kastking": [("amazon_s", "KastKing")],
    "impress": [("amazon_s", "インプレス")],
    "shokz": [("amazon_s", "Shokz")],
    "ecoflow": [("amazon_s", "EcoFlow")],
    "bluetti": [("amazon_s", "BLUETTI")], "switchbot": [("amazon_s", "SwitchBot")], "jackery": [("amazon_s", "Jackery")],
    "suneast": [("amazon_s", "SUNEAST")],
    "musin": [("amazon_s", "SHANLING")],
    "toysrus": [("rakuten", "https://www.rakuten.co.jp/toysrus/")],
    "jins": [("rakuten", "https://www.rakuten.co.jp/jins/")],
    "dospara": [("rakuten", "https://www.rakuten.co.jp/dospara-r/")],
    "mouse": [("rakuten", "https://www.rakuten.co.jp/mousecomputer/")],
    "anker": [("rakuten", "https://www.rakuten.co.jp/anker/")],
    "ksdenki": [("rakuten", "https://www.rakuten.co.jp/ksdenki/")],
    "lowya": [("rakuten", "https://www.rakuten.co.jp/low-ya/")],
    "dji": [("rakuten", "https://www.rakuten.co.jp/dji-shop/")],
    "atcosme": [("rakuten", "https://www.rakuten.co.jp/cosmecomonline/")],
    "zozo": [("yahoo","https://store.shopping.yahoo.co.jp/zozo/")],
    "sharp": [("amazon_s", "シャープ")],
    "google": [("amazon_s", "Google Pixel")],
    "dynabook": [("amazon_s", "dynabook")],
    "xppen": [("amazon_s", "XPPen")],      # A8 の公式ストアは提携済み。発行コードが2行の形で登録の道具が受け付けないため、Amazon の検索リンク(2026-12-14)
    "playstation": [("amazon_s", "PlayStation")],
    "nintendo": [("amazon_s", "Nintendo Switch 2")],
    "levis": [("amazon_s", "リーバイス")],
    "jbl": [("amazon_s", "JBL")],
    "wacoal": [("amazon_s", "ワコール")],
    "global": [("amazon_s", "GLOBAL 包丁")],
    "yamaha": [("amazon_s", "ヤマハ")],
    "aladdin": [("amazon_s", "アラジン トースター")],
    "motorola": [("amazon_s", "motorola スマートフォン")],
}
# The shops of an ASP programme that is already ours (the programme's own landing page).
ASP = {"onamae": ("a8", "onamae", ""), "minisforum": ("vctext", "minisforum", ""), "muumuu": ("a8", "muumuu", ""), "dhc": ("vc", "dhc", "https://www.dhc.co.jp/goods/campaign.jsp"), "xdomain": ("a8", "xdomain", ""), "xserver": ("a8", "xserver", ""), "stardomain": ("a8", "stardomain", ""), "nta": ("vc", "nta", "https://www.nta.co.jp/cpn/campaign/black-friday/"),
       "jalan": ("vc", "jalan", "https://www.jalan.net/theme/jalancouponfes/"),      # じゃらんnet (VC programme 2021810, approved for this site 2026-11-20); MyLink code read from the VC tool 2026-11-20; only the programme's own domain
       "expedia": ("vctext", "expedia", ""), "his": ("vc", "his", "https://www.his-j.com/"), "colorfulbox": ("a8", "colorfulbox", ""), "lenovo": ("vctext", "lenovo", ""), "orbis": ("vctext", "orbis", "")}      # expedia: a VC free-text ad (material 2927839, its landing page is the Black Friday page), code read from the VC tool 2026-11-17      # stardomain: approved at A8 (code read from the A8 tool 2026-11-15)
ENDED_LANDING = {"expedia"}          # material 2927839 lands on the Black Friday page, which read "終了しました" on 2026-12-10; no other issued ad of the programme fits these rows
ASP_BY_ID = {"c-xs-init": "xbiz", "c-expedia-nenmatsu": "expedia_nenmatsu"}                                  # エックスサーバー Business = the XServerビジネス programme
ASP_NAME = {"minisforum": "MINISFORUM", "expedia_nenmatsu": "エクスペディア", "his": "HIS", "colorfulbox": "ColorfulBox", "orbis": "オルビス", "happy": "家電レンタルみんなのHappy", "lenovo": "Lenovo公式オンラインストア", "expedia": "エクスペディア", "jalan": "じゃらんnet", "nta": "日本旅行", "dhc": "DHC", "xdomain": "XServerドメイン", "xserver": "エックスサーバー", "xbiz": "XServerビジネス", "alpen": "スポーツデポ・アルペン", "oisix": "Oisix", "muumuu": "ムームードメイン", "mixhost": "mixhost", "lolipop": "ロリポップ！", "sakura": "さくらのレンタルサーバ", "stardomain": "スタードメイン", "onamae": "お名前.com", "nenga": "年賀状スクエア"}
MALLS = ("rakuten", "amazon", "yahoo")
# An advertiser who asked us to stop showing its ads: no link, banner or counter of it is written anywhere.  The programme's ids stay where they are;
# deleting the line here brings the links back once the advertiser says so.
# 大丸松坂屋(VC 2304640): 2026-11-27から停止、広告主の再開依頼(2026-12-08 0:00から全プログラム)で2026-12-09に再開。
# 2026-12-18 0:00から再び停止(緊急メンテナンス。広告主の掲載停止依頼、再開日は未定)。
PAUSED: dict[str, str] = {"daimaru": "広告主の掲載停止依頼(2026-12-18 0:00から、緊急メンテナンス)"}

# Shops with no link, and why (reported to the owner; the test pins that every shop of the calendar is here or has a link).
NO_LINK = {
    "aupaymarket": "2026-12-31にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "sourcenext": "2026-12-31にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "ariake": "2026-12-31にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "shimamura": "2026-12-31にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "nothing": "2026-12-31にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "sogo": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "hankyu": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "marui": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "lazona": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "japanet": "2027-01-02にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "cio": "2027-01-02にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "xreal": "2027-01-02にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "huawei": "2027-01-02にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "iherb": "2027-01-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "storm": "2027-01-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "sycom": "2027-01-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "jal": "2027-01-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "epicgames": "2027-01-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "acer": "2027-01-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "soramachi": "2027-01-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "joinus": "2027-01-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "cocoon": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "odaiba": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "terracemall": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "lumine": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "kfc": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "thirtyone": "2026-12-29にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "daimaru": "広告主の掲載停止依頼(2026-12-18から、緊急メンテナンス)の間は、リンクを置かない",
    "sukiya": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "zojirushi": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "vaio": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "pcseven": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "nishikawa": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "wego": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "airtrip": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "knt": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "ikyu": "2026-12-28にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "apple": "2026-12-27にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "bookoff": "2026-12-27にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "snowpeak": "2026-12-27にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "midtown": "2026-12-27にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "olympic": "2026-12-27にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "hattendo": "2026-12-26にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "ohsho": "2026-12-26にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "attenir": "2026-12-26にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "gundambase": "2026-12-26にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "scramble": "2026-12-26にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "laforet": "2026-12-26にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索とモール公式店の確認は未実施",
    "docomo": "2026-12-24追加。A8の提携一覧での確認と、ほかのASPの管理画面の検索は未実施",
    "hamster": "2026-12-23追加。A8の提携一覧(A8_PROGRAMS.md)に載っていない。3つのASPの管理画面での検索と、モール公式店の確認は未実施",
    "plst": "2026-12-23追加。A8の提携一覧(A8_PROGRAMS.md)に載っていない。3つのASPの管理画面での検索と、モール公式店の確認は未実施",
    "ymobile": "2026-12-23追加。A8の提携一覧(A8_PROGRAMS.md)に載っていない。3つのASPの管理画面での検索と、モール公式店の確認は未実施",
    "aeonmall": "2026-12-23追加。A8の提携一覧(A8_PROGRAMS.md)に載っていない。3つのASPの管理画面での検索と、モール公式店の確認は未実施",
    "muji": "2026-11-12のASP調査表で案件が見つからない。2026-12-23追加",
    "tsukumo": "2026-12-20にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "tiger": "2026-12-20にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "lion": "2026-12-19にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "takaq": "2026-12-19にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "kuvings": "2026-12-19にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "broccoli": "2026-12-19にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "pikii": "2026-12-19にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "yaman": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "sbonline": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "iijmio": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "zagzag": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "beelicious": "2026-12-18にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "newt": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "denon": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "marantz": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "sekikagu": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "otsuka": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "cosmekitchen": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "hamazushi": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "sharkninja": "2026-12-17にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "ginzasix": "2026-12-16にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "parco": "2026-12-16にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "roppongihills": "2026-12-16にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "manabe": "2026-12-16にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "crastina": "2026-12-16にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "ninben": "2026-12-16にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "doutor": "2026-12-15にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "komeri": "2026-12-15にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "mitsui": "2026-12-15にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。A8は再認証、バリューコマースは自動ログアウトで、管理画面の検索は未確認",
    "prince": "2026-12-15にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。A8は再認証、バリューコマースは自動ログアウトで、管理画面の検索は未確認",
    "tedukuri": "2026-12-15にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。A8は再認証、バリューコマースは自動ログアウトで、管理画面の検索は未確認",
    "yudetaro": "2026-12-15にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。A8は再認証、バリューコマースは自動ログアウトで、管理画面の検索は未確認",
    "steam": "2026-12-14にA8の参加中プログラムを社名で検索して0件。バリューコマース・アクセストレードは未確認",
    "odakyu": "2026-12-14にA8の参加中プログラムを社名で検索して0件。バリューコマース・アクセストレードは未確認",
    "mos": "2026-12-14にA8の参加中プログラムを社名で検索して0件。バリューコマース・アクセストレードは未確認",
    "maarket": "2026-12-14にA8の参加中プログラムを社名で検索して0件。バリューコマース・アクセストレードは未確認",
    "aoyama": "2026-12-13にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "ikea": "2026-12-13にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "pckoubou": "2026-12-13にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "dell": "2026-11-12のASP横断の調査でA8とバリューコマースに案件なし。アクセストレードは未確認",
    "xprice": "2026-12-09にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。楽天市場店(rakuten.co.jp/a-price/)は開くことを確認したが、楽天の画面で発行したリンクコードがまだない",
    "kinokuniya": "2026-12-09にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "msi": "2026-12-11にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "frontier": "2026-12-11にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "nell": "2026-12-11にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "mtg": "2026-12-11にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。ASPの管理画面の検索は未確認",
    "yoshinoya": "2026-12-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。A8は再認証、アクセストレードはログインの時間切れで、管理画面の検索は未確認。バリューコマースの検索も未確認",
    "gindako": "2026-12-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。A8は再認証、アクセストレードはログインの時間切れで、管理画面の検索は未確認。バリューコマースの検索も未確認",
    "decencia": "2026-12-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。A8は再認証、アクセストレードはログインの時間切れで、管理画面の検索は未確認。バリューコマースの検索も未確認",
    "iittala": "2026-12-01にA8_PROGRAMS.mdとadvertisers.jsonを社名で検索して該当なし。A8は再認証、アクセストレードはログインの時間切れで、管理画面の検索は未確認。バリューコマースの検索も未確認",
    "kaldi": "2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "refa": "2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "pokecen": "2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "puma": "2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "xiaomi": "2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "buyma": "2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "depaco": "大丸松坂屋の広告は2026-12-09に再開(DEPACOは別のプログラム)。DEPACOのプログラムはSALEカレンダーでは提携していない(11/30にバリューコマースで確認)。2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "loft": "2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "anamall": "2026-11-30にA8の提携中98件を読んで該当なし。アクセストレード(SALEカレンダー)の提携中は11/29の確認で募集の案内1件だけ。バリューコマースのSALEカレンダーの提携済み14件にもない(11/30確認)",
    "sonystore": "3つのASPに案件がない(アクセストレードでも「ソニーストア」「SONY」「ソニー」を検索して該当なし、2026-11-23確認)。楽天市場・Yahoo!・Amazonの公式ストアは、開いて確かめられなかった",
    "lg": "3つのASPに案件がない。楽天市場・Yahoo!・Amazonの公式ストアは、開いて確かめられなかった",
    "hands": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。VCにハンズネットストアのプログラム(即時提携)があるが未提携(申請していない)",
    "joshin": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "toshiba": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "aqua": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "regza": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "canon": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。直販ストアの案件は見つからない",
    "fujifilm": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。直販ストアの案件は見つからない",
    "aoki": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。A8のORIHICA(AOKI社の別ブランド)は未提携。AOKIの案件は見つからない",
    "tcl": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "hisense": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "haier": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "brother": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "nikon": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。直販ストアの案件は見つからない",
    "seiyu": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "donki": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "yokado": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはない(A8のイトーヨーカドーbyONIGOは別のサービスで未提携)",
    "aeon": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはない(イオン系の別サービスの案件はあるが未提携。総合の企画の案件は確認できない)",
    "gu": "3つのASPの調査表(2026-11-12)に載っていない。案件の有無を調べて、あれば申請する(未確認)",
    "yodobashi": "A8.netに物販の案件がない(2026-11-12の調査表)",
    "edion": "提携済みのASP案件がない(2026-11-21追加。3つのASPの調査表に載っていない。案件の有無を調べて、あれば申請する=未確認)",
    "bic": "A8.netに物販の案件がない(2026-11-12の調査表)",
    "nojima": "A8.netに物販の案件がない(2026-11-12の調査表)。ノジマオンラインはセール対象外",
    "gap": "A8の提携一覧(A8_PROGRAMS.md)に載っていない。3つのASPの管理画面での検索と、モール公式店の確認(Gap・ウエルシアは楽天の店のURLが404)は不足(2026-11-25追加)",
    "welcia": "A8の提携一覧(A8_PROGRAMS.md)に載っていない。3つのASPの管理画面での検索と、モール公式店の確認(Gap・ウエルシアは楽天の店のURLが404)は不足(2026-11-25追加)",
    "tsuruha": "A8の提携一覧(A8_PROGRAMS.md)に載っていない。3つのASPの管理画面での検索と、モール公式店の確認(Gap・ウエルシアは楽天の店のURLが404)は不足(2026-11-25追加)",
    "greenbeans": "A8.netと2026-12-15に提携。掲載中の企画はなく(BLACK FRIDAYは12/2に終了)、広告コードの登録は検査の封印の更新が要るためまだ置いていない(オーナーの承認が要る)",
    "shiseido": "直営ストアの案件は VC・A8の保存一覧・アクセストレードで見つからない(2026-11-25 窓口が確認)",
    "omsystem": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。A8にOM SYSTEMのプログラムがあるが未提携(申請していない)。VC・ATは見つからない",
    "owndays": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "mistore": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "takashimaya": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない(VCの大丸松坂屋は別の百貨店)",
    "akachan": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。VCにアカチャンホンポ Online Shopのプログラム(審査あり)があるが未提携(申請していない)。A8・ATは見つからない",
    "mitsuioutlet": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "lalaport": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない(A8の三井ショッピングパークカードは別のサービス)",
    "premiumoutlets": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "hp": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。直販の案件は見つからない。楽天市場の公式店は確認していない",
    "au": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。au Online Shopの案件は見つからない(A8のau PAY系などは別のサービスで未提携)",
    "microsoft": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。Microsoft Storeの案件は見つからない",
    "samsung": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。VCに案件(審査あり)があるが未提携(申請していない)。A8・ATは見つからない",
    "fmv": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。A8にFMV Storeのプログラムがあるが未提携(申請していない)。VC・ATは見つからない",
    "ark": "2026-12-10に提携の控え(A8_PROGRAMS.md・advertisers.json)を調べて該当なし。ASPの管理画面は未検索",
    "rmobile": "2026-12-10に提携の控え(A8_PROGRAMS.md・advertisers.json)を調べて該当なし。ASPの管理画面は未検索",
    "geo": "2026-12-21 オーナー判断: ゲオの広告はSALEカレンダーに貼らない(提携があっても漏れと数えない)",
    "tfal": "2026-11-26にA8・バリューコマース・アクセストレードで検索(読むだけ)。提携済みはなく、案件は見つからない",
    "apita": "2026-11-27にアクセストレードで「アピタ」「ピアゴ」を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認",
    "seven": "2026-11-27にアクセストレードで「セブン」を検索して該当なし(出た8件は別の事業者)。A8の提携一覧に載っていない。バリューコマースは未確認",
    "famima": "2026-11-27にアクセストレードで「ファミリーマート」を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認",
    "dennys": "2026-11-27にアクセストレードで「デニーズ」を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認",
    "squareenix": "2026-11-27にアクセストレードで社名を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認。公式の楽天市場店は確認できない",
    "capcom": "2026-11-27にアクセストレードで社名を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認。公式の楽天市場店は確認できない",
    "sega": "2026-11-27にアクセストレードで社名を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認。公式の楽天市場店は確認できない",
    "bandainamco": "2026-11-27にアクセストレードで社名を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認。公式の楽天市場店は確認できない",
    "kayanoya": "2026-11-27にアクセストレードで社名を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認。公式の楽天市場店は確認できない",
    "balmuda": "2026-11-27にアクセストレードで社名を検索して該当なし。A8の提携一覧に載っていない。バリューコマースは未確認。公式の楽天市場店は確認できない",
    "disney": "2026-11-29に確認。A8の提携中98件とアクセストレード(SALEカレンダー)の提携中にない。アクセストレードの検索でディズニーストアの案件は出ない。バリューコマースのSALEカレンダーの提携済み14件にもない(2026-11-30確認)",
    "jtb": "2026-11-29に確認。A8とアクセストレード(SALEカレンダー)の提携中にない(アクセストレードにJTB国内旅行の案件はあるが未提携。申請はオーナーの許可が要る)。バリューコマースの提携は別のサイトのみ(2026-11-20の記録)",
    "qoo10": "2026-11-29に確認。A8の提携中にない。アクセストレードの検索でも案件が出ない。バリューコマースのSALEカレンダーの提携済み14件にもない(2026-11-30確認)",
    "kao": "2026-11-29に確認。A8の提携中にない。アクセストレードの検索でも案件が出ない。バリューコマースのSALEカレンダーの提携済み14件にもない(2026-11-30確認)",
    "uniqlo": "3つのASPに案件がない。楽天市場にもYahoo!ショッピングにも出店がない(ストアのページが開かなかった)",
}


# The words of a Rakuten link must say where it goes (only the words may be ours; sokuhou/rakutenlinks.py).  The pages of Rakuten's events by their names:
RAKUTEN_NAMES = {
    "https://event.rakuten.co.jp/": "楽天市場のイベント一覧のページ",
    "https://event.rakuten.co.jp/beauty/korea/": "楽天市場の韓国コスメのページ",
    "https://event.rakuten.co.jp/campaign/point-up/marathon/": "楽天市場のお買い物マラソンのページ",
    "https://event.rakuten.co.jp/campaign/sports/": "楽天市場の勝ったら倍のページ",
    "https://event.rakuten.co.jp/campaign/supersale/": "楽天市場のスーパーSALEのページ",
    "https://event.rakuten.co.jp/card/pointday/": "楽天の「5と0のつく日」のページ",
    "https://event.rakuten.co.jp/furusato/": "楽天ふるさと納税のページ",
    "https://event.rakuten.co.jp/genre/festival/": "楽天市場のジャンル祭のページ",
    "https://event.rakuten.co.jp/newyear/": "楽天市場の福袋・初売りのページ",
    "https://event.rakuten.co.jp/oseibo/early/": "楽天市場のお歳暮のページ",
    "https://event.rakuten.co.jp/toshikoshi/": "楽天市場のおせち特集",
    "https://event.rakuten.co.jp/xmas/": "楽天市場のクリスマス特集",
    "https://event.travel.rakuten.co.jp/special/supersale/": "楽天トラベルのセールのページ",
}


def rakuten_link(target: str, label: str) -> dict:
    """A Rakuten link: the code the affiliate screen issued for this destination, as it is, with our words (a destination without an issued code stops the build)."""
    tag = rakutenlinks.open_tag(target)
    return {"kind": "rakuten", "href": re.search(r'href="([^"]+)"', tag).group(1), "label": label, "key": "", "target": target}


def rakuten_template_key(l: dict) -> str:
    return "rk-" + hashlib.sha1(rakutenlinks.anchor(l["target"], l["label"]).encode("utf-8")).hexdigest()[:10]


def amazon_href(target: str) -> str:
    return f"{target}?tag={CFG['amazon_tracking_id']}"


def amazon_search_href(term: str) -> str:
    return f"https://www.amazon.co.jp/s?k={quote(term, safe='')}&tag={CFG['amazon_tracking_id']}"


def vc_href(pid: str, url: str) -> str:
    return f"//ck.jp.ap.valuecommerce.com/servlet/referral?sid={VC_SID}&pid={pid}&vc_url={quote(url, safe='')}"


def vc_text_href(pid: str) -> str:
    """A ValueCommerce text ad: the programme's own landing page (no vc_url)."""
    return f"//ck.jp.ap.valuecommerce.com/servlet/referral?sid={VC_SID}&pid={pid}"


def vc_counter(pid: str) -> str:
    return f'<img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid={VC_SID}&amp;pid={pid}" height="1" width="0" border="0" alt="">'


def a8_href(key: str) -> str:
    return f"https://px.a8.net/svt/ejp?a8mat={A8_MAT[key][0]}"


def a8_pixel(key: str) -> str:
    mat, host = A8_MAT[key]
    return f'<img border="0" width="1" height="1" src="https://{host}.a8.net/0.gif?a8mat={mat}" alt="">'


# 取得した原本がある広告主は、発行されたままのコードを出す(一字も足さず引かず。オーナー 2026-12-01)。A8 は原本が無いものを出さない。
# 変えるときは画面で取り直して data/ad_code_hashes.json にも登録する(sokuhou/adcodes.py)。
# 原本の無いバリューコマースの掲載は、窓口の返事があるまでそのまま(2026-12-01)。楽天・Amazon は返事待ち。
ISSUED: dict[str, str] = {
    # ValueCommerce free-text ad of 大丸松坂屋オンラインストア (ad space 892748241): read from the VC tool again on 2026-12-09; only the free text is ours
    'daimaru': '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=3787704&pid=892748241" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=3787704&pid=892748241" height="1" width="1" border="0">大丸松坂屋オンラインストアを見る</a>',
    # ValueCommerce free-text ad (material 2928523, 国内年末特大セール): obtained from the VC tool on 2026-12-09; only the free text is ours
    'expedia_nenmatsu': '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=3787704&pid=892770277" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=3787704&pid=892770277" height="1" width="1" border="0">エクスペディアの国内年末特大セールのページを見る</a>',
    'his': '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=3787704&pid=892757627&vc_url=https%3A%2F%2Fwww.his-j.com%2F" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=3787704&pid=892757627" height="1" width="0" border="0">H.I.S.で旅行を探す</a>',
    'ablenet': '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=3787704&pid=892748243" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=3787704&pid=892748243" height="1" width="1" border="0">ABLENET VPS 選べるOS WindowsServerオプション</a>',
    'belluna': '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=3787704&pid=892748242" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=3787704&pid=892748242" height="1" width="1" border="0">ベルーナグルメ</a>',
    'lenovo': '<a href="//ck.jp.ap.valuecommerce.com/servlet/referral?sid=3787704&pid=892748202" rel="nofollow"><img src="//ad.jp.ap.valuecommerce.com/servlet/gifbanner?sid=3787704&pid=892748202" height="1" width="1" border="0">Lenovo</a>',
    # A8.net: obtained again from the link creation screen on 2026-12-01 (media of this calendar)
    'xdomain': '<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFW+4W8GGY+CO4+15ORS2" rel="nofollow">XServerドメイン</a>\n<img border="0" width="1" height="1" src="https://www14.a8.net/0.gif?a8mat=4BGJFW+4W8GGY+CO4+15ORS2" alt="">',
    'xserver': '<a href="https://px.a8.net/svt/ejp?a8mat=4BEHX9+1F7FFM+CO4+6AZAQ" rel="nofollow">エックスサーバー</a>\n<img border="0" width="1" height="1" src="https://www16.a8.net/0.gif?a8mat=4BEHX9+1F7FFM+CO4+6AZAQ" alt="">',
    'xbiz': '<a href="https://px.a8.net/svt/ejp?a8mat=4BEHX9+1GEAN6+CO4+3SZMKY" rel="nofollow">XServerビジネス</a>\n<img border="0" width="1" height="1" src="https://www15.a8.net/0.gif?a8mat=4BEHX9+1GEAN6+CO4+3SZMKY" alt="">',
    'muumuu': '<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFW+5U65YA+348+1BNJ9E" rel="nofollow">MuuMuu Domain!</a>\n<img border="0" width="1" height="1" src="https://www11.a8.net/0.gif?a8mat=4BGJFW+5U65YA+348+1BNJ9E" alt="">',
    'lolipop': '<A HREF="https://px.a8.net/svt/ejp?a8mat=4BGJFW+30D1IA+348+5YZ76" rel="nofollow">ロリポップ！</A>\n<img border="0" width="1" height="1" src="https://www17.a8.net/0.gif?a8mat=4BGJFW+30D1IA+348+5YZ76" alt="">',
    'sakura': '<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFW+30YH42+D8Y+67RK2" rel="nofollow">さくらのレンタルサーバ</a>\n<img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BGJFW+30YH42+D8Y+67RK2" alt="">',
    'mixhost': '<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFW+6FLRQA+3JTE+5YJRM" rel="nofollow">mixhost</a>\n<img border="0" width="1" height="1" src="https://www16.a8.net/0.gif?a8mat=4BGJFW+6FLRQA+3JTE+5YJRM" alt="">',
    'stardomain': '<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFW+5CWLEQ+1WTI+C0B9U" rel="nofollow">スタードメイン</a>\n<img border="0" width="1" height="1" src="https://www14.a8.net/0.gif?a8mat=4BGJFW+5CWLEQ+1WTI+C0B9U" alt="">',
    'nenga': '<a href="https://px.a8.net/svt/ejp?a8mat=4BGH3G+CRMSF6+33J0+15OK2A" rel="nofollow">当日出荷☆喪中・年賀状印刷は年賀状スクウェアで</a>\n<img border="0" width="1" height="1" src="https://www15.a8.net/0.gif?a8mat=4BGH3G+CRMSF6+33J0+15OK2A" alt="">',
    'onamae': '<a href="https://px.a8.net/svt/ejp?a8mat=4BECH2+C50BFM+50+2HHVNM" rel="nofollow">お名前.com</a>\n<img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BECH2+C50BFM+50+2HHVNM" alt="">',
    'colorfulbox': '<a href="https://px.a8.net/svt/ejp?a8mat=4BGTLP+F5D7J6+42SG+5YRHE" rel="nofollow">ColorfulBox</a>\n<img border="0" width="1" height="1" src="https://www10.a8.net/0.gif?a8mat=4BGTLP+F5D7J6+42SG+5YRHE" alt="">',
    'alpen': '<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFW+4V1L9E+3OSK+5YJRM" rel="nofollow">【最短翌日配送】スポーツデポの公式オンラインストア</a>\n<img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BGJFW+4V1L9E+3OSK+5YJRM" alt="">',
    'oisix': '<A HREF="https://px.a8.net/svt/ejp?a8mat=4BGJFW+6PQ50I+3RK+2T8BZM" rel="nofollow">Ｏｉｓｉｘ（おいしっくす）</a>\n<img border="0" width="1" height="1" src="https://www13.a8.net/0.gif?a8mat=4BGJFW+6PQ50I+3RK+2T8BZM" alt="">',
}


def publishable(l: dict) -> bool:
    return l["key"] not in PAUSED and (l["kind"] != "a8" or l["key"] in ISSUED)


def _link(kind: str, href: str, label: str, key: str = "") -> dict:
    return {"kind": kind, "href": href, "label": label, "key": key}


LOHACO_URL, LOHACO_LABEL = "https://lohaco.yahoo.co.jp/", "Yahoo!ショッピングのLOHACOのページを見る"


def links_for(it: dict) -> list[dict]:
    """The affiliate links of one calendar entry (a list: a shop with stores in several malls has one link per mall)."""
    mall, iid, page = it["mall"], it["id"].split("@")[0], it.get("href") or ""
    if mall == "rakuten":
        target = RAKUTEN_EVENT.get(page, RAKUTEN_DEFAULT)
        return [rakuten_link(target, RAKUTEN_NAMES[target] + "を見る")]
    if mall == "rtravel":      # Rakuten Travel is a Rakuten service: the same affiliate redirect, to the travel sale page
        return [rakuten_link("https://event.travel.rakuten.co.jp/special/supersale/", "楽天トラベルのセールのページを見る")]
    if mall == "amazon":
        return [_link("amazon", amazon_href(AMAZON_PAGE.get(page, AMAZON_DEFAULT)), "Amazonのページを見る")]
    if mall == "yahoo" and it.get("title", "").startswith("LOHACO"):      # LOHACO's own sale: every row that names it links to LOHACO, the same link as the /yahoo/ and genre pages
        return [_link("vc", vc_href(VC_PID["yahoo"], LOHACO_URL), LOHACO_LABEL, "yahoo")]
    if mall == "yahoo":
        return [_link("vc", vc_href(VC_PID["yahoo"], YAHOO_GUIDE), "Yahoo!ショッピングのページを見る", "yahoo")]
    if mall in ASP:
        kind, key, url = ASP[mall]
        key = ASP_BY_ID.get(iid, key)
        if key in ENDED_LANDING:                                             # the ad leads to a page that says its sale is over: the row stays, without an ad
            return []
        name = ASP_NAME[key]
        if kind == "vc":
            return [_link("vc", vc_href(VC_PID[key], url), f"{name}のページを見る", key)]
        if kind == "vctext":
            return [_link("vc", vc_text_href(VC_PID[key]), f"{name}のページを見る", key)]
        return [_link("a8", a8_href(key), f"{name}のサイトを見る", key)]
    out = []
    for kind, target in STORES.get(mall, []):
        name = STORE_LABEL.get(mall) or ENT_NAME.get(mall, mall)
        if kind == "rakuten":
            out.append(rakuten_link(target, f"{name}の楽天市場ストアを見る" + STORE_ASIDE.get(iid, "")))
        elif kind == "yahoo":
            out.append(_link("vc", vc_href(VC_PID["yahoo"], target), f"{name}のYahoo!ショッピングストアを見る", "yahoo"))
        elif kind == "amazon_s":
            out.append(_link("amazon", amazon_search_href(target), f"Amazonで{target}を探す"))
    return out


STORE_ASIDE = {"c-nec-saimatsu": "(日程は別に確認)", "c-abcmart-yearend": "(日程は別に確認)", "c-mouse-store-bonus": "(日程は別に確認)", "c-dospara-memory": "(日程は別に確認)", "c-abcmart-bf": "(日程は別に確認)", "abcmart": "(日程は別に確認)", "newyorker": "(日程は別に確認)", "c-yogibo-bf": "(別の企画)", "c-zoff-bf": "(日程は別に確認)", "c-kojima-bf": "(日程は別に確認)", "c-kojima-saimatsu": "(日程は別に確認)", "c-toysrus-bf": "(日程は別に確認)", "c-jins-bf": "(日程は別に確認)", "c-dospara-bf": "(日程は別に確認)", "c-mouse-bf": "(日程は別に確認)", "c-anker-early": "(日程は別に確認)", "c-ks-bf": "(日程は別に確認)", "c-lowya-bf": "(日程は別に確認)", "c-atcosme-bd": "(日程は別に確認)", "c-dji-bf": "(日程は別に確認)"}      # entries whose dates are not those of the mall store
STORE_LABEL = {"yamada": "ヤマダデンキ", "abcmart": "ABC-MART", "newyorker": "NEWYORKER"}      # the mall stores are the company's (ヤマダ電機 楽天市場店 / ヤマダデンキ Yahoo!店), not the web shop the calendar entry names
ENT_NAME: dict[str, str] = {}      # filled by schedule.py (id -> name) so the labels name the shop


def anchor(l: dict, pixels: bool = True) -> str:
    """The link with its programme's 1x1 counter / pixel as given (the copy inside calendar.js's JSON, written into a day's detail by the script, has none: the lists in the page carry them)."""
    if not publishable(l):
        return ""
    if l["key"] in ISSUED:       # the whole obtained code or nothing: the copy for the script's JSON (pixels=False) carries none
        return ISSUED[l["key"]] if pixels else ""
    if l["kind"] == "rakuten":   # the issued code as it is (the script takes it from the page's <template>, never from its data)
        return rakutenlinks.anchor(l["target"], l["label"]) if pixels else ""
    counter = vc_counter(VC_PID[l["key"]]) if l["kind"] == "vc" and pixels else ""
    return f'<a href="{escape(l["href"], quote=True)}" target="_blank" rel="{REL}">{escape(l["label"])}{counter}</a>'


def lines(links: list[dict], cls: str = "aff-lines") -> str:
    """Each link on its own line with the PR mark (a mall's link never shares a line with another mall's)."""
    links = [l for l in links if publishable(l)]
    if not links:
        return ""
    return f'<div class="{cls}">' + "".join(f'<p class="aff-line"><span class="pr-chip">PR</span>{anchor(l)}</p>' for l in links) + "</div>"


def disclosure(links_present: set[str] | None = None) -> str:
    """Owner 2026-12-04: no long notice near headings or links (only the PR mark by each link); the one notice is at the foot of the page: foot_note()."""
    return ""


def foot_note() -> str:
    """The one notice of a page, at its foot."""
    amazon = f"Amazonのアソシエイトとして、{CFG.get('amazon_disclosure_name') or SITE_NAME}は適格販売により収入を得ています。"
    return (f'<p class="aff-foot">「PR」の付いたリンクは広告です(楽天アフィリエイト・Amazonアソシエイト・バリューコマース・A8.net)。'
            f'リンク先で購入や申し込みがあると、運営者に報酬が支払われることがあります。リンクの有無や報酬で、日程の内容を変えることはありません。{amazon}</p>')


AMAZON_PRODUCT_TERM = {"iphone-18-pro": "iPhone 18 Pro"}        # the search word of a product page's Amazon row (a search page, never a product, price or image)
PRODUCT_STORE_PROGRAMMES = ("Amazon",)                           # the rows of a product page that have a link: the store's name starts with one of these (Apple, 楽天モバイル, ソフトバンク: no programme)


def product_links(pr: dict, st: dict) -> list[dict]:
    out = []
    for spec in st.get("aff", []):          # the row's own links, as the data names them (a shop's programme, or the mall's campaign page); each in the form its programme gave
        k = spec["k"]
        if k == "rakuten":
            out.append(rakuten_link(spec["url"], spec["label"]))
        elif k == "yahoo":
            out.append(_link("vc", vc_href(VC_PID["yahoo"], spec["url"]), spec["label"], "yahoo"))
        elif k == "amazon_s":
            out.append(_link("amazon", amazon_search_href(spec["term"]), f"Amazonで{spec['term']}を探す"))
        elif k == "vc":
            out.append(_link("vc", vc_href(VC_PID[spec["key"]], spec["url"]), spec["label"], spec["key"]))
        elif k == "stores":          # a shop with no programme of its own: its stores in the malls (STORES above, opened in a browser)
            out.extend(links_for({"mall": spec["key"], "id": spec["key"], "href": ""}))
        elif k == "vctext":
            out.append(_link("vc", vc_text_href(VC_PID[spec["key"]]), spec["label"], spec["key"]))
        elif k == "a8":
            out.append(_link("a8", a8_href(spec["key"]), spec["label"], spec["key"]))
    if out:
        return out
    if st["name"].startswith("Amazon"):
        term = AMAZON_PRODUCT_TERM.get(pr["slug"], pr["crumb"])
        return [_link("amazon", amazon_search_href(term), f"Amazonで{term}を探す")]
    return []
