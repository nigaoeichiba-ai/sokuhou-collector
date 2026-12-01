"""Does a product fit the person it is shown for?  Cheap, deterministic title rules (no AI): gender, age group, memorial goods.

The Rakuten search returns anything that matches the words, so "母 誕生日 財布" can return men's wallets.  These rules run at fetch time
and again at build time, so a rule change shows up without refetching.
"""
from __future__ import annotations

# (gender, age group) of each recipient; gender None = mixed or unknown, age "kids" for children
PROFILE = {
    "boyfriend": ("m", "adult"), "girlfriend": ("f", "adult"), "husband": ("m", "adult"), "wife": ("f", "adult"),
    "father": ("m", "adult"), "mother": ("f", "adult"), "grandfather": ("m", "senior"), "grandmother": ("f", "senior"),
    "friend-female": ("f", "adult"), "friend-male": ("m", "adult"), "colleague": (None, "adult"), "boss": (None, "adult"),
    "teacher": (None, "adult"), "baby": (None, "baby"), "toddler": (None, "kids"), "child": (None, "kids"), "teen": (None, "teen"), "university-student": (None, "adult"),
    "in-laws": (None, "senior"),
}
UNISEX = ("兼用", "ユニセックス", "男女", "メンズ レディース", "メンズ・レディース", "レディース メンズ", "レディース・メンズ")
FOR_MEN = ("メンズ", "男性用", "男性向け", "紳士", "ボーイズ", "男の子", "男児", "パパ")
FOR_WOMEN = ("レディース", "女性用", "女性向け", "婦人", "ガールズ", "女の子", "女児", "ママ", "マタニティ", "ウィメンズ")
FOR_KIDS = ("キッズ", "子供用", "子ども用", "子供向け", "ベビー", "幼児", "ジュニア", "赤ちゃん", "新生児")
FOR_SENIOR = ("シニア", "高齢者", "介護", "老眼")
ADULT_GENDERED = ("メンズ", "レディース", "紳士", "婦人", "男性用", "女性用", "男性向け", "女性向け")
MEMORIAL = ("香典", "お供え", "仏壇", "線香", "法事", "法要", "供花", "喪中", "喪服", "お悔やみ", "忌明け", "一周忌", "三回忌", "初盆", "新盆")
ADULT_ONLY = ("アダルト", "大人のおもちゃ", "セクシー", "ランジェリー", "下着")


HEAD_LIMIT = 50      # about what a card shows of a title


def _head(name: str, limit: int = HEAD_LIMIT) -> str:
    """The front of a title as a card shows it: the shop's bracketed sales words taken off, cut at `limit` characters."""
    import re
    return " ".join(re.sub(r"[【\[（(][^】\]）)]*[】\]）)]", " ", name).split())[:limit]


def fits(name: str, recipient: str | None) -> bool:
    gender, age = PROFILE.get(recipient, (None, "adult"))
    if any(w in name for w in MEMORIAL + ADULT_ONLY):
        return False
    unisex = any(w in name for w in UNISEX)
    if gender == "f" and any(w in name for w in FOR_MEN) and not unisex:
        return False
    if gender == "m" and any(w in name for w in FOR_WOMEN) and not unisex:
        return False
    # what a card shows is the front of the title: a title that opens "女性用 レディース ..." reads as made for women even when the shop writes ユニセックス further back
    head = _head(name)
    if gender == "m" and any(w in head for w in FOR_WOMEN) and not any(w in head for w in FOR_MEN + UNISEX):
        return False
    if gender == "f" and any(w in head for w in FOR_MEN) and not any(w in head for w in FOR_WOMEN + UNISEX):
        return False
    if age in ("adult", "senior", "teen") and any(w in name for w in FOR_KIDS) and "大人" not in name:
        return False
    if age in ("baby", "kids") and any(w in name for w in ADULT_GENDERED + FOR_SENIOR) and not unisex:
        return False
    if age == "teen" and any(w in name for w in FOR_SENIOR):
        return False
    return True


# Titles that name another, narrower occasion (a winter-gift listing on a birthday page, a baby-shower pouch for a mother's birthday)
OCCASION_ONLY = {
    "oseibo": ("お歳暮", "御歳暮"), "ochugen": ("お中元", "御中元"), "birth-gift": ("母子手帳",),
    "homecoming": (), "new-year": ("お年賀",),
}
OCCASION_ONLY_ALL = tuple(w for ws in OCCASION_ONLY.values() for w in ws) + ("ハロウィン", "お年賀")


OCCASION_WORDS = ("誕生日", "母の日", "父の日", "敬老の日", "クリスマス", "バレンタイン", "ホワイトデー", "結婚祝い", "出産祝い", "退職祝い", "内祝い", "お歳暮", "御歳暮",
                  "お中元", "御中元", "ハロウィン", "お年賀", "入学祝い", "卒業祝い", "就職祝い", "新築祝い", "長寿祝い", "還暦祝い", "引越し祝い", "快気祝い", "お見舞い")


# Occasions held in the cold season, and goods that are only for summer
WINTER_OCCASIONS = ("oseibo", "year-end-gathering", "christmas", "new-year")
SUMMER_ONLY = ("夏用", "甚平", "甚兵衛", "浴衣", "水着", "うちわ", "団扇", "かき氷", "夏向け", "夏物")


def fits_occasion(name: str, occasion: str, occasion_name: str = "") -> bool:
    """False when the title is made for a different, narrower occasion than the page's.  A title that names this page's own occasion, or that
    lists three or more occasions (keyword stuffing: a generic gift), is fine; one that names only another narrow occasion is not."""
    if occasion in WINTER_OCCASIONS and any(w in name for w in SUMMER_ONLY):
        return False                                # a summer garment on a year-end page (the grandfather's 甚平, weekly review 2026-10-12)
    if occasion_name and occasion_name in name:
        return True
    own = OCCASION_ONLY.get(occasion, ())
    if not any(w in name and w not in own for w in OCCASION_ONLY_ALL):
        return True
    return sum(1 for w in OCCASION_WORDS if w in name) >= 3


def _norm(text: str) -> str:
    """Titles are written in full-width and half-width forms and in any case; compare them as one."""
    import unicodedata
    return unicodedata.normalize("NFKC", text).lower().replace(" ", "")


SHORT_KATAKANA = None     # compiled below
BOUNDARY_TAILS = ("セット", "ギフト", "ペア", "アソート", "サンド", "タイプ")        # what may follow a short katakana kind word without making it another word


# Words that say how a thing is made or kept, not what it is: next to a naming word of the same list they do not match by themselves ("硬貨カプセル" listing カプセル took
# a supplement, 2026-11-30).  A list made only of such words keeps them, so that no shelf is emptied by this rule.
GENERIC_WORDS = frozenset("木製 防水 折りたたみ 折り畳み 収納 携帯 卓上 大容量 ミニ セット ギフト 名入れ 手作り 天然 おしゃれ カプセル".split())
# one-letter words that are also the end or the start of a longer word of the same thing
ONE_LETTER_COMPOUNDS = {
    "桃": ("白桃", "黄桃"), "梨": ("和梨", "洋梨"), "皿": ("小皿", "大皿", "豆皿", "角皿", "丸皿", "平皿", "深皿", "銘々皿"), "鉢": ("小鉢", "大鉢", "植木鉢"),
    "箸": ("夫婦箸", "菜箸", "塗箸", "若狭箸"), "瓶": ("花瓶", "小瓶"), "革": ("本革", "牛革", "皮革"), "傘": ("日傘", "雨傘", "長傘"), "盃": ("酒盃",), "杯": ("酒杯",),
    "鏡": ("手鏡",), "鋏": ("裁鋏", "裁ち鋏", "糸切鋏"), "栞": ("金属栞",), "網": ("金網",), "鍋": ("土鍋",), "花": ("生花", "切花"), "米": ("白米", "玄米", "新米"),
    "肉": ("牛肉", "豚肉", "鶏肉", "馬肉"), "酒": ("日本酒", "地酒", "梅酒", "清酒"), "袋": ("巾着袋", "保存袋"), "缶": ("保存缶", "茶缶"),
}
ACCESSORY_TAIL = r"(付き|付属|同梱|つき(?!み)|付(?![箋け]))"          # "脱毛器 ... ゴーグル付き" is not goggles


def _inside_longer_word(n: str, keep: list[int], at: int, end: int, w: str) -> bool:
    """A one-letter kind word with a kanji or a number touching it is part of another word (「3種」「缶詰」「肉厚」「花柄」), unless the two make a known name of the thing."""
    import re
    i, j = keep[at], keep[end - 1]
    before, after = n[i - 1:i], n[j + 1:j + 2]
    touching = re.compile(r"[0-9々〆ヶ㐀-鿿]")
    if not (touching.match(before) or touching.match(after)):
        return False
    return not any(c in n[max(0, i - 3):j + 4] for c in ONE_LETTER_COMPOUNDS.get(w, ()))


def word_positions(name: str, word: str) -> list[int]:
    """Where `word` stands in `name` (compared like _norm: width, case and spaces ignored; the numbers count in the text without spaces) AS A WORD.  A short katakana word
    (up to 4 letters) that goes on into more katakana is the beginning of another word: 「トレー」 in 「トレーニング」 and 「ストレート」, 「アンテナ」 in 「アンテナショップ」, 「マグ」 in 「マグネット」
    (weekly review 2026-10-26: a ginger syrup of an antenna shop was shown as 「アンテナ」, a solar lantern as 「トレー」).  A one-letter word inside a longer word does not
    count either (weekly review 2026-11-30)."""
    import re
    import unicodedata
    n = unicodedata.normalize("NFKC", name).lower()
    keep = [i for i, ch in enumerate(n) if not ch.isspace()]
    s = "".join(n[i] for i in keep)
    w = _norm(word)
    if not w:
        return []
    short = bool(re.fullmatch(r"[ァ-ヶー]{1,4}", w))
    out, at = [], s.find(w)
    while at >= 0:
        end = at + len(w)
        ok = True
        if short and end < len(keep) and keep[end] == keep[end - 1] + 1:          # the next letter touches the word (a space between them is a border)
            rest = n[keep[end]:]
            if re.match(r"[ァ-ヶー]", rest) and not any(rest.startswith(t) for t in BOUNDARY_TAILS):
                ok = False
        if ok and len(w) == 1 and _inside_longer_word(n, keep, at, end, w):
            ok = False
        if ok:
            out.append(at)
        at = s.find(w, at + 1)
    return out


GENERIC_NORM = frozenset(_norm(w) for w in GENERIC_WORDS)


def _named(name: str, word: str) -> bool:
    """The title names the product with this word: at least one place of it is not followed by 「付き」「同梱」 (that only says what comes with another product)."""
    import re
    import unicodedata
    s = "".join(ch for ch in unicodedata.normalize("NFKC", name).lower() if not ch.isspace())
    n = len(_norm(word))
    return any(not re.match(ACCESSORY_TAIL, s[at + n:]) for at in word_positions(name, word))


def fits_idea(name: str, must: list[str] | tuple[str, ...] | None, never: list[str] | tuple[str, ...] | None = None, strict: bool = False) -> bool:
    """Is this product the kind of thing the idea is about?  `must` is the idea's list of words (any one is enough; spelling variants are in the list):
    "保温タンブラー" lists タンブラー, ボトル, 水筒, so a card case that the search returned for it is not shown.  An idea without a list accepts everything.
    `never` (optional) lists words of things that only sound like the idea (a "ピンチハンガー" for hats under 洗濯ピンチ): a title with one of them is not shown.
    `strict` (theme pages): a one-letter or general word never matches by itself (theme_naming_words)."""
    n = _norm(name)
    if never and any(_norm(w) in n for w in never if _norm(w)):
        return False
    if not must:
        return True
    if strict:
        return any(_named(name, w) for w in theme_naming_words(must))
    naming = [w for w in must if _norm(w) not in GENERIC_NORM] or list(must)
    return any(_named(name, w) for w in naming)


# Theme pages (owner's request 2026-11-30: a one-letter word or a general word ALONE is not a match).  Their ideas name small tools, and a word that many
# kinds of goods carry took the wrong ones: 「クリップ」 a money clip under kimono clips, 「ブラシ」 a hair brush under a mud brush, 「乾燥」 a face cream under a
# drying rack, 「カード」 crab ("楽天カードで") under recipe cards.  Such a word says nothing by itself: the title has to hold one of the idea's naming words.
THEME_BROAD_WORDS = frozenset("""
スタンド ケース カバー ホルダー ポーチ ブラシ クリーナー クリップ マット シート テープ トレー トレイ ラック ライト ネット フック ボックス 箱 収納 収納ケース バスケット かご カゴ
プレート ボード 仕切り 回転 持ち手 ハンドル 取っ手 伸縮 充電 充電器 乾燥 ドライ 吸水 撥水 防水 車用 靴用 衣類 布 台 カート キャリー キャリーバッグ カード ラベル シール ステッカー
ペン クロス タオル スプレー ファイル チェーン クッション アクリル ウール フェルト メジャー スケール 園芸 植物 土 鉢 保温 保冷 保存 保存容器 冷凍 蓋付き 温度 温度調節 高さ調節
印刷 キット 読書 整理 分類 色分け 識別 作品 文具 料理 旅行 トラベル 保護 滑り止め 携帯 卓上 折りたたみ 吊り下げ メッシュ ヘッド 清掃 掃除 洗浄 レンズ パソコン タブレット
マウス ドリンク コップ ボトル ミラー 照明 LED 配線 ケーブル コード 雪 子ども 子供 デジタル 食品用 食器棚 防災 扉 窓 結露 壁紙 ピン 支柱 ジャケット ディスプレイ
バッグ セット ギフト ミニ 大容量 名入れ おしゃれ 手作り 天然 木製 カプセル
帆布 アルミ 真鍮 コルク 二層 紙製 布用 布製 軽量 耐熱 使い捨て 壁付け 壁面収納 弁当用 室内 名前 本体 玄関 洗面 バス 防犯 可動 足元 小型 着替え 引き出し 非接触 個包装
リピート 観戦 電車 鉄道 浅型 拡大 観察 目隠し 栽培 結束 新聞
""".split())
MATERIAL_LETTERS = ("革",)     # a compound made of a material (本革, 牛革) says what a thing is made of, not what it is


def is_weak_theme_word(word: str) -> bool:
    """A word that does not match by itself on a theme page: one letter, a way something is made or kept, or a name that many kinds of goods carry."""
    n = _norm(word)
    return len(n) < 2 or n in {_norm(w) for w in GENERIC_WORDS | THEME_BROAD_WORDS}


def theme_naming_words(must: list[str] | tuple[str, ...]) -> list[str]:
    """The words of a theme idea that name its thing: the strong ones of its list, and the known longer names of its one-letter words (白桃 for 桃)."""
    out = [w for w in must if not is_weak_theme_word(w)]
    for w in must:
        if len(_norm(w)) == 1 and w not in MATERIAL_LETTERS:
            out += [c for c in ONE_LETTER_COMPOUNDS.get(w, ()) if not is_weak_theme_word(c)]
    return out


def head_position(name: str, must: list[str] | tuple[str, ...] | None, limit: int = 50) -> int | None:
    """Where in the head of the title (see fits_head) the first of the words stands: 0 is the very front; None when none of them is there."""
    import re
    head = re.sub(r"[【\[（(][^】\]）)]*[】\]）)]", " ", name)
    head = " ".join(head.split())[:limit]
    hits = [p for w in (must or []) for p in word_positions(head, w)[:1]]
    return min(hits) if hits else None


def fits_head(name: str, must: list[str] | tuple[str, ...] | None, limit: int = 50) -> bool:
    """Like fits_idea, but the word has to be near the front of the title, once the shop's bracketed sales words are taken off: the kind of thing a product is comes
    first in its title ("ハンドクリーム ギフト ..."), while a word far behind is often only one of the keywords the shop stuffed in ("... 花柄").  For the product lists
    that are made from every product of the site (ask/rec.json), where an idea of a page does not already tell what the product is."""
    import re
    head = re.sub(r"[【\[（(][^】\]）)]*[】\]）)]", " ", name)
    head = " ".join(head.split())[:limit]
    return fits_idea(head, must)


# Kind words that do not make a product "another kind" when they stand in front of the idea's own word: a whole family of goods ("お菓子 クッキー"), a material or a brand
# ("今治 タオル"), and words of the same family as the idea's word (a "マグ" in front of "タンブラー": both are drinkware).
PARENT_KINDS = frozenset("""お菓子 菓子 スイーツ 洋菓子 和菓子 焼き菓子 コーヒー 紅茶 日本茶 緑茶 ティー ワイン 日本酒 ビール ウイスキー 焼酎 ジュース チョコ チョコレート
今治 フラワー プリザーブド アロマ フレグランス 文具 文房具 カタログ ベビー服 おもちゃ""".split())
FAMILIES = tuple(frozenset(f.split()) for f in (
    "マグ マグカップ グラス ペアグラス コップ タンブラー ボトル 水筒 湯呑み 茶碗 皿 箸",
    "タオル タオルハンカチ ハンカチ ハンドタオル バスタオル フェイスタオル ミニタオル ガーゼ マフラー ストール ブランケット ひざ掛け",
    "バッグ エコバッグ トートバッグ ポーチ リュック 財布 キーケース ペンケース 筆箱",
    "クッキー ケーキ ゼリー プリン どら焼き せんべい 羊羹 バウムクーヘン フィナンシェ マドレーヌ",
    "ディフューザー リードディフューザー ルームフレグランス キャンドル アロマキャンドル バスソルト 入浴剤 石けん",
    "ハンドクリーム ボディクリーム リップ 化粧水 美容液 香水",
    "ノート 手帳 ボールペン 万年筆 色鉛筆 クレヨン",
    "イヤホン ワイヤレスイヤホン ヘッドホン",
    "アイマスク ホットアイマスク マスク",
    "ソックス 靴下 スリッパ ルームシューズ",
    "時計 腕時計",
))


def _same_family(v: str, words: list[str]) -> bool:
    from sites.yorokobu import blurb
    return any(v in f and any(blurb.occurrences(w, m) for m in f for w in words) for f in FAMILIES)


def foreign_kind(name: str, must: list[str] | tuple[str, ...] | None, limit: int = 50) -> str | None:
    """The word of the site's vocabulary of kinds (blurb.vocab) that stands in the head of the title BEFORE the idea's own word and names another sort of thing: a wristwatch
    titled "... 腕時計 ... カレンダー機能" is a watch, not a calendar for the fridge; a lip balm that comes with a hair "クリップ" is a lip balm.  None when the first kind word of the title is
    the idea's own (a word that contains one of the idea's words, one of the same family such as マグ for タンブラー, or a whole family such as お菓子), and when the title does not say
    where the idea's word stands."""
    import re
    import unicodedata
    from sites.yorokobu import blurb
    if not must:
        return None
    head = re.sub(r"[【\[（(][^】\]）)]*[】\]）)]", " ", name)
    h = unicodedata.normalize("NFKC", " ".join(head.split())[:limit]).lower()
    words = [unicodedata.normalize("NFKC", w).lower().replace(" ", "") for w in must if w]
    at = [h.find(w) for w in words if w and w in h]
    if not at:
        return None
    first = min(at)
    for v in blurb.vocab():
        if v in PARENT_KINDS or any(w in v for w in words) or _same_family(v, words):
            continue
        if any(p + len(v) <= first for p in blurb.occurrences(h, v)):
            return v
    return None


def fits_lead(name: str, must: list[str] | tuple[str, ...] | None, limit: int = 50) -> bool:
    """fits_head, and the product is of the idea's kind rather than of another one that the title names first (see foreign_kind): who leads a page."""
    return fits_head(name, must, limit) and not foreign_kind(name, must, limit)


def theme_shelf(items: list[dict], must: list[str] | tuple[str, ...] | None) -> list[dict]:
    """The products of one theme shelf whose title LEADS with the idea's kind (2026-12-01: of 30 shown cards that did not, about 25 were another kind of thing, such as
    a leather belt under ラチェット工具: the word was one of the keywords stuffed far back in the title, or came after the name of another kind)."""
    return [it for it in items if fits_lead(it["name"], must)]
