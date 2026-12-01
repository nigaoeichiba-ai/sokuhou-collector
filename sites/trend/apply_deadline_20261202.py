#!/usr/bin/env python3
"""2026-12-02 morning: Nenga Square 44%OFF ended 12/1 23:59 -> the 43%OFF (to 12/3 23:59, official price table read 12/2).
Safe to run twice."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, "content")
TODAY = "2026-12-02"


def load(slug):
    path = os.path.join(CONTENT, slug + ".json")
    with open(path, encoding="utf-8") as fh:
        return path, json.load(fh)


def save(path, d, before):
    if json.dumps(d, ensure_ascii=False) == before:
        print("skip (already):", os.path.basename(path))
        return
    d["updated"] = TODAY
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("changed", os.path.basename(path))


def replace(node, old, new, hits):
    if isinstance(node, dict):
        return {k: replace(v, old, new, hits) for k, v in node.items()}
    if isinstance(node, list):
        return [replace(v, old, new, hits) for v in node]
    if isinstance(node, str):
        if new in node and old not in node:
            hits.append(1)
        elif old in node:
            hits.append(1)
            return node.replace(old, new)
    return node


def edit(slug, texts, fields=None):
    path, d = load(slug)
    before = json.dumps(d, ensure_ascii=False)
    for old, new in texts:
        hits = []
        d = replace(d, old, new, hits)
        assert hits, (slug, old)
    d.update(fields or {})
    save(path, d, before)


def nengajo():
    edit("trend-nengajo-hayawari", [
        ("年賀状スクエア44％OFFが12月1日、", "年賀状スクエア43％OFFが12月3日、"),
        ("年賀状スクエアの44％OFFが12月1日、", "年賀状スクエアの43％OFFが12月3日、"),
        ("年賀状スクエアの44％OFF（12月1日の23時59分まで）です。",
         "年賀状スクエアの43％OFF（12月3日の23時59分まで）です。44％OFFは12月1日の23時59分で終了しました。"),
        ("年賀状スクエア、しまうまプリント、挨拶状ドットコムは2026年12月1日の朝、",
         "年賀状スクエアは2026年12月2日、しまうまプリントと挨拶状ドットコムは12月1日の朝、"),
        ("印刷料金44％OFF", "印刷料金43％OFF"),
        ("12月1日（火）23:59", "12月3日（木）23:59"),
        ("11月30日と12月1日に確認した", "11月30日から12月2日に確認した"),
        ("年賀状スクエア（12月1日まで）", "年賀状スクエア（12月3日まで）"),
        ("3,984円", "4,055円"),
        ("6,534円", "6,605円"),
        ("5,006円", "5,095円"),
        ("締切は12月1日の23時59分です", "締切は12月3日の23時59分です"),
        ("44％OFFや30％OFFという数字", "43％OFFや30％OFFという数字"),
        ("年賀状スクエアは12月1日の23時59分、", "年賀状スクエアは12月3日の23時59分、"),
        ("年賀状スクエア、しまうまプリント、挨拶状ドットコムが2026年12月1日、",
         "年賀状スクエアが2026年12月2日、しまうまプリントと挨拶状ドットコムが12月1日、"),
        ("企業の料金ページ（2026年12月1日・11月17日確認）", "企業の料金ページ（2026年12月2日・12月1日・11月17日確認）"),
    ], {
        "data_basis": "2026年12月2日現在",
        "todo": {"deadline": "2026-12-03", "badge": "年賀状スクエアは3日まで",
                 "title": "年賀状の早割、締切の早い順に確かめる",
                 "text": "年賀状スクエアの43％OFFは12月3日の23時59分まで。挨拶状ドットコムは6日、しまうまプリントは7日の昼まで使えます。"},
    })


def sim():
    path = os.path.join(HERE, "nengajo_sim", "nengajo-sim.js")
    with open(path, encoding="utf-8") as fh:
        s = fh.read()
    if "SQUARE_SALE43" in s:
        print("skip (already): sim js")
    else:
        s = s.replace("var SQUARE_SALE44 = [3377, 3674, 3984, 4313, 4557, 5111, 5426, 5627, 5845, 6146, 6587, 6965, 7418, 7675, 7934, 8190, 8393, 8596, 8806, 9188];",
                      "var SQUARE_SALE43 = [3437, 3740, 4055, 4390, 4638, 5203, 5523, 5727, 5949, 6255, 6705, 7089, 7550, 7813, 8076, 8336, 8543, 8750, 8963, 9353];")
        s = s.replace("sqPrint = SQUARE_SALE44[i]", "sqPrint = SQUARE_SALE43[i]")
        s = s.replace('square: { until: at("2026-12-02T00:00:00"), label: "12月1日(火)23:59", rate: "44%OFF" }',
                      'square: { until: at("2026-12-04T00:00:00"), label: "12月3日(木)23:59", rate: "43%OFF" }')
        s = s.replace("11/30 13時以降の割引(スクエア44%・", "12/2 以降の年賀状スクエアは43%OFF(12/3 23:59まで。お買い得定番の印刷代は公式の価格表で2026-12-02に確認)。11/30 13時以降の割引(スクエア44%は12/1 23:59で終了・")
        assert "SQUARE_SALE44" not in s and "43%OFF" in s
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("changed sim js")
    hp = os.path.join(HERE, "nengajo_sim", "nengajo-sim.html")
    with open(hp, encoding="utf-8") as fh:
        h = fh.read()
    old = "確認日 年賀状スクエア・しまうまプリント・挨拶状ドットコムは2026年12月1日"
    new = "確認日 年賀状スクエアは2026年12月2日、しまうまプリント・挨拶状ドットコムは2026年12月1日"
    if old in h:
        with open(hp, "w", encoding="utf-8", newline="") as fh:
            fh.write(h.replace(old, new))
        print("changed sim html")


def drop_sections(slug, starts):
    path, d = load(slug)
    before = json.dumps(d, ensure_ascii=False)
    keep = []
    for sec in d["sections"]:
        txt = "".join(sec.get("paras", [])) + sec.get("html", "")
        if any(txt.startswith(t) or t in txt[:60] for t in starts):
            continue
        keep.append(sec)
    d["sections"] = keep
    save(path, d, before)


def shingo():
    slug = "trend-kotoshi-no-shingo-2026"
    lead = "三省堂の「今年の新語2026」は、12月1日（火）の夜7時から選考発表会が開かれました（2026年12月2日確認）。結果の一覧は、三省堂の特設サイトで確認してください。"
    drop_sections(slug, ["会場は渋谷の「cocoti", "会場の前売り券は専用", "<h3>会場は当日ふらっと", "案内されている会場チケットは前売り"])
    edit(slug, [
        ("今年の新語2026の発表は12月1日19時！流行語大賞との違い", "今年の新語2026の発表会は12月1日夜に開催！流行語大賞との違いと結果の見方"),
        ("三省堂の「今年の新語2026」は、12月1日（火）の夜7時に始まる選考発表会でベスト10が公開されます（2026年11月30日確認）。会場は東京・渋谷で、有料の配信もあります。結果だけ知りたい方は、発表会のあとに特設サイトへ掲載されるのを待てば大丈夫です。",
         lead + "配信は12月10日（木）まで見返せます。この記事の結果の表は、公式で確認できた言葉だけを扱う方針で、確認できしだい足します。"),
        ("三省堂の「今年の新語2026」は、12月1日（火）の夜7時に始まる選考発表会でベスト10が公開されます（2026年11月30日確認）。", lead),
        ("<li>会場は東京カルチャーカルチャー。開場は18時30分、終了は21時の予定です。</li>", "<li>会場は東京カルチャーカルチャー。発表会は12月1日の夜に開かれました。</li>"),
        ("<li>配信チケットは2,000円。12月10日（木）まで見返せます。</li>", "<li>有料配信（2,000円）は、12月10日（木）まで見返せます。</li>"),
        ("<li>言葉の公募は10月31日で締め切られています。</li>", "<li>言葉の公募は終わっています。</li>"),
        ("まず決めるのは、生で楽しむか、結果だけ追うか。生で楽しむ場合は、配信か会場のチケットを今日のうちに手配しましょう。",
         "まず決めるのは、結果を特設サイトで読むか、配信の見返しで発表会の様子も見るか。配信は12月10日まで見返せます。"),
        ("同じ日の昼には「新語・流行語大賞」の発表も控えています。開始時刻はちょうど5時間差です。", "同じ日の昼には「新語・流行語大賞」の発表もありました。開始時刻はちょうど5時間差でした。"),
        ("昼の結果を知ったうえで夜を迎えると、選ばれる言葉の違いがくっきり見えてきます。時刻はどれも予定なので、多少前後する可能性があります。", "昼と夜の結果を並べて読むと、選ばれた言葉の違いがくっきり見えてきます。"),
        ("会場か配信か、どっちを選ぶ？", "結果の見方は2通り"),
        ("12月1日の夜に予定がある方も、配信なら12月10日まで9日の猶予があります（計算）。週末にゆっくり見る使い方もできます。",
         "配信は12月10日まで見返せます。12月1日から数えて9日の猶予があります（計算）。週末にゆっくり見る使い方もできます。"),
        ("結果を待つ前に、自分のベスト3を決めておきましょう。考える軸は3つです。", "結果を読んだら、自分ならどの言葉を選ぶかも考えてみましょう。考える軸は3つです。"),
        ("家族で予想するなら、言葉の意味を自分の文で書いてから発表を待つのがおすすめ。答え合わせで「その切り口があったか」と盛り上がれます。",
         "家族でやるなら、言葉の意味を自分の文で書いてから、特設サイトの説明文と見比べるのがおすすめ。「その切り口があったか」と盛り上がれます。"),
        ("発表を10倍楽しむ予想のコツ", "結果を10倍楽しむ読み方のコツ"),
        ("夜7時は「結果が出そろう時刻」ではなく開始時刻", "ベスト10は発表会の第1部で紹介された"),
        ("ベスト10は第1部の中で順に紹介されます。順位ごとの発表時刻は案内されていません。", "結果の一覧は、三省堂の特設サイトで確認してください。この記事では、公式で確認できた言葉だけを扱います。"),
        ("昼に発表される賞の受賞語が、夜のベスト10に入るとは限りません。選ぶ人も視点も違います。", "昼に発表された賞の受賞語が、夜のベスト10に入るとは限りません。選ぶ人も視点も違います。"),
        ("今年分の受付は終わっています。募集期間は9月1日から10月31日まででした。次の年に参加したい方は、秋の募集をチェックしてください。",
         "今年分の受付は終わっています。次の年に参加したい方は、秋の募集をチェックしてください。"),
        ("配信チケットを買えば12月10日まで見返せます。結果の一覧だけでよければ、発表会のあとに特設サイトで読めます。", "配信は12月10日まで見返せます。結果の一覧だけでよければ、特設サイトで読めます。"),
        ("<ol><li><strong>自分のベスト3をメモする。</strong> 理由もひとこと添えます。</li><li><strong>見方を決める。</strong> 会場、配信、あとで読むの3択です。</li><li><strong>12月1日の午後2時と午後7時に通知を入れる。</strong> 2つの発表を追えます。</li><li><strong>配信を買ったら12月10日を予定表に書く。</strong> 見返しの期限です。</li><li><strong>過去の大賞を家族に出題する。</strong> 発表前のウォーミングアップになります。</li></ol>",
         "<ol><li><strong>結果を特設サイトで読む。</strong> 気になる言葉の説明文をチェック。</li><li><strong>自分のベスト3と見比べる。</strong> 理由もひとこと添えます。</li><li><strong>配信を見返すなら12月10日を予定表に書く。</strong> 見返しの期限です。</li><li><strong>過去の大賞を家族に出題する。</strong> 言葉の流れを話すきっかけになります。</li></ol>"),
    ], {
        "data_basis": "2026年12月2日現在",
        "top_lead": lead,
        "description": lead + "配信は12月10日（木）まで見返せます。",
        "answer": lead,
        "todo": {"deadline": "2026-12-10", "badge": "配信は10日まで", "title": "今年の新語2026の結果を読む",
                 "text": "結果の一覧は三省堂の特設サイトで確認できます。配信は12月10日（木）まで見返せます。"},
    })
    # the ticket table: keep only the two rows that still apply
    path, d = load(slug)
    before = json.dumps(d, ensure_ascii=False)
    for sec in d["sections"]:
        t = sec.get("table")
        if t and t["cols"][0] == "見方":
            t["rows"] = [r for r in t["rows"] if r[0] not in ("会場の前売り", "会場の学生前売り")]
            t["cols"] = ["見方", "料金（税込）", "知っておくこと"]
            for r in t["rows"]:
                if r[0].startswith("あとで結果"):
                    r[0], r[2] = "特設サイトで結果を読む", "三省堂の特設サイトに掲載"
    save(path, d, before)


if __name__ == "__main__":
    nengajo()
    sim()
    shingo()
