"""The genres of the calendar ('ジャンルで探す'): one page each (家電・デジタル is /kaden/, the others are /<id>/), the shop and product pages under it, and the sales that belong to it.

The facts of a genre page are the same kind as everywhere on the site: a rate, an amount off, a perk or a date, each with its check day and an official link.  No price, no ranking, no 'cheapest'.
The malls' sales (楽天・Amazon・Yahoo!) belong to every genre, the shops' own sales (schedule.py entries) to the genre of the shop.
"""
from __future__ import annotations

# genre id -> (page path, the shops of schedule.ENT that sell in it, the word of the Amazon search link on the page, the page's own title and description)
GENRES: dict[str, dict] = {
    "electronics": {"path": "/kaden/", "brands": ("xiaomi", "yamada", "sonystore", "google", "asus", "lg", "sharp", "panasonic", "nec", "lenovo", "dyson", "kojima", "canon", "nikon", "fujifilm", "omsystem", "dospara", "mouse", "hp", "anker", "ksdenki", "au", "microsoft", "samsung", "fmv", "tfal", "dji", "balmuda", "jbl", "minisforum", "xprice", "kuvings"), "amazon": "家電", "crumb": "家電・デジタル"},
    "food": {"path": "/food/", "brands": ("kaldi", "greenbeans", "seven", "famima", "dennys", "kayanoya", "yoshinoya", "gindako", "kfc", "thirtyone"), "amazon": "食品", "crumb": "食品・飲料"},
    "daily": {"path": "/daily/", "brands": ("loft", "anamall", "kao", "welcia", "tsuruha", "akachan", "apita", "lion"), "amazon": "日用品", "crumb": "日用品"},
    "fashion": {"path": "/fashion/", "brands": ("puma", "buyma", "uniqlo", "zozo", "gap", "zoff", "jins", "owndays", "mistore", "takashimaya", "mitsuioutlet", "lalaport", "premiumoutlets", "abcmart", "newyorker", "levis", "wacoal", "takaq", "daimaru", "sogo", "hankyu", "marui", "lazona", "cocoon", "odaiba", "terracemall", "lumine"), "amazon": "ファッション", "crumb": "ファッション"},
    "beauty": {"path": "/beauty/", "brands": ("refa", "depaco", "qoo10", "dhc", "orbis", "shiseido", "atcosme", "decencia"), "amazon": "美容", "crumb": "美容・健康"},
    "home": {"path": "/home/", "brands": ("nitori", "yogibo", "lowya", "iittala", "global"), "amazon": "インテリア", "crumb": "家具・暮らし"},
    "hobby": {"path": "/hobby/", "brands": ("pokecen", "playstation", "toysrus", "squareenix", "capcom", "sega", "bandainamco", "nintendo", "kinokuniya", "broccoli", "pikii"), "amazon": "スポーツ アウトドア", "crumb": "趣味・レジャー"},
    "service": {"path": "/service/", "brands": ("xserver", "xdomain", "stardomain", "colorfulbox", "his", "jtb", "rtravel", "muumuu"), "amazon": "", "crumb": "WEBサービス"},
}
GENRE_PATH = {k: v["path"] for k, v in GENRES.items()}
# genres whose product pages are shown to each other as related (a symmetric relation: the listing below is read both ways, so a page that lists another is listed by it)
NEIGHBOURS = (("food", "daily"), ("daily", "beauty"), ("beauty", "fashion"), ("fashion", "hobby"), ("hobby", "electronics"), ("electronics", "service"), ("home", "daily"), ("home", "electronics"))


def related_genres(gid: str) -> set[str]:
    return {gid} | {b for a, b in NEIGHBOURS if a == gid} | {a for a, b in NEIGHBOURS if b == gid}

GENRE_OF_BRAND = {b: k for k, v in GENRES.items() for b in v["brands"]}
GENRE_PREFIXES = tuple(v["path"] for k, v in GENRES.items())

# the programmes we are partners of, per genre: the shop's own page behind our link (no claim about a sale; the sales stay in the tables above).  ("a8" | "vctext", key, link text)
PARTNERS: dict[str, list[tuple[str, str, str]]] = {
    "electronics": [("vctext", "lenovo", "Lenovo公式オンラインストアを見る"), ("vctext", "minisforum", "MINISFORUMのサイトを見る"), ("a8", "happy", "家電レンタルみんなのHappyを見る(対象は東京23区など一部の地域)")],
    "food": [("a8", "oisix", "Oisixのおためしセットのページを見る"), ("vctext", "belluna", "ベルーナグルメのサイトを見る")],
    "beauty": [("vctext", "orbis", "オルビスのサイトを見る")],
    "fashion": [("vctext", "daimaru", "大丸松坂屋オンラインストアを見る")],
    "hobby": [("a8", "alpen", "スポーツデポ・ゴルフ5・アルペンの公式オンラインストアを見る")],
    "service": [("a8", "xserver", "エックスサーバーを見る"), ("a8", "xdomain", "XServerドメインを見る"), ("a8", "onamae", "お名前.comを見る"), ("a8", "muumuu", "ムームードメインを見る"),
                ("a8", "lolipop", "ロリポップ！を見る"), ("a8", "mixhost", "mixhostを見る"), ("a8", "sakura", "さくらのレンタルサーバを見る"), ("a8", "stardomain", "スタードメインを見る"), ("vctext", "ablenet", "ABLENETのサイトを見る")],
}

# a page that was published and then merged into another: its old address answers 301 to the new one (written into .htaccess by render.apply)
REDIRECTS = {"/hobby/steam/": "/hobby/game-sales/"}
