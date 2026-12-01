#!/usr/bin/env python3
"""2026-12-01 afternoon: the noon openings (HARIO, Yuzawaya), the 11:59 end of the VIVANT episodes and the 14:00
result of the buzzword award.  Safe to run twice."""
import json
import os

CONTENT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content")
TODAY = "2026-12-01"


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
        if new in node:
            hits.append(1)
        elif old in node:
            hits.append(1)
            return node.replace(old, new)
    return node


def edit(slug, texts, fields=None, drop_todo=False):
    path, d = load(slug)
    before = json.dumps(d, ensure_ascii=False)
    for old, new in texts:
        hits = []
        d = replace(d, old, new, hits)
        assert hits, (slug, old)
    d.update(fields or {})
    if drop_todo:
        d.pop("todo", None)
    save(path, d, before)


def hario():
    title = "HARIO福袋2027は12月1日正午に予約スタート！全9種の中身と選び方"
    lead = "HARIOの福袋2027は、12月1日（火）の昼12時にHARIOネットショップで予約開始と案内された、数量限定の全9種です。"
    edit("trend-hario-fukubukuro-2027", [
        ("HARIOの福袋2027は、12月1日（火）の昼12時にHARIOネットショップで予約が始まる予定です（2026年11月30日確認）。全9種で税込3,300円から8,800円。中身はすべて公開されているので、今夜のうちに本命を決めておきましょう。",
         lead + "値段は税込3,300円から8,800円（2026年11月30日確認）。予約の開始時刻は過ぎたので、受付の状況と在庫を通販の画面でチェックして、欲しい袋から選びましょう。"),
        ("下の表で第1希望と第2希望を選び、正午の前に支払い方法を用意すること。",
         "下の表で第1希望と第2希望を選び、通販の画面で受付中かどうかを見ること。"),
        ("中身を比べて本命を決める。手持ちの器具も見ておく", "中身の公開を受けて本命を選ぶ期間"),
        ("予約開始（予定）", "予約開始（案内された日時）"),
        ("本命が決まったら、予約を受け付ける通販サイトを正午の前に開いておきましょう。会員登録と支払い方法の準備も先に済ませると、開始直後の手間が減ります。",
         "本命が決まったら、予約を受け付ける通販サイトを開きましょう。会員登録と支払い方法がまだなら、先に済ませると注文が早く進みます。"),
        ("<h3>予約開始は朝ではなく昼</h3>", "<h3>開始時刻を過ぎても在庫は別の話</h3>"),
        ("受付は12月1日の昼12時からの予定です。午前中に商品ページを開いても、まだ注文は進みません。",
         "受付の開始は12月1日の昼12時と案内されていました。数量限定なので、いま買えるかは商品ページの表示で判断してください。"),
        ("<h3>正午に出遅れたら？</h3>", "<h3>出遅れたかもと思ったら？</h3>"),
        ("<li><strong>12月1日の11時50分にアラームを入れる。</strong> 正午に商品ページを開けるようにします。</li>",
         "<li><strong>商品ページで受付の状況を見る。</strong> 売り切れの表示があれば第2希望に切り替えます。</li>"),
    ], {"title": title, "h1": title, "top_lead": lead, "answer": lead,
        "description": lead + "税込3,300円から8,800円。"}, drop_todo=True)


def yuzawaya():
    title = "ユザワヤ福袋2027は12月1日正午ごろ予約スタート！毛糸と生地の値段"
    lead = "ユザワヤの福袋2027のネット予約は、12月1日（火）の正午ごろ開始と案内されています。"
    edit("trend-yuzawaya-fukubukuro-2027", [
        ("ユザワヤの福袋2027のネット予約は、12月1日（火）の正午ごろに始まります（2026年11月30日確認）。毛糸は8種類で税込4,378円から17,110円。公式ネットショップの会員情報と支払い方法を、今のうちに整えておきましょう。",
         lead + "毛糸は8種類で税込4,378円から17,110円。12月1日の午後2時すぎの時点で、特設ページに受付の終了日と届く時期の記載は見当たりません（2026年12月1日確認）。欲しい袋の受付状況を通販の画面でチェックしましょう。"),
        ("欲しい福袋と予算を決める", "欲しい福袋と予算を選ぶ期間"),
        ("「正午ごろ」という案内なので、12時ちょうどに切り替わるとは限りません。少し前からページを開き、表示が変わらない場合は数分おいて読み込み直すのがおすすめです。",
         "開始の案内は「正午ごろ」でした。注文の画面が出ない場合は、少し時間をおいて読み込み直してみてください。"),
        ("当日あわてないための準備", "注文であわてないための準備"),
        ("予約の時刻にパスワードを探すのは避けたいところ。今日のうちにログインを試し、",
         "注文の途中でパスワードを探すのは避けたいところ。先にログインを試し、"),
        ("ネット予約の開始は12月1日の正午ごろ。", "ネット予約の開始は12月1日の正午ごろと案内されていました。"),
        ("<li><strong>12月1日の11時50分に通知を入れる。</strong> 開始は正午ごろです。</li>",
         "<li><strong>商品ページで受付の状況を見る。</strong> 買えない袋があれば、2つ目の候補に切り替えます。</li>"),
    ], {"title": title, "h1": title, "top_lead": lead, "answer": lead, "data_basis": "2026年12月1日現在",
        "description": lead + "毛糸は8種類で税込4,378円から17,110円。"}, drop_todo=True)
    # the table cell only (the same words also open a sentence further down)
    path, d = load("trend-yuzawaya-fukubukuro-2027")
    before = json.dumps(d, ensure_ascii=False)
    for sec in d["sections"]:
        for row in sec.get("table", {}).get("rows", []):
            row[:] = ["ネット予約の開始（案内された日時）" if c == "ネット予約の開始" else c for c in row]
    save(path, d, before)


def vivant():
    edit("trend-vivant-eiga-2026", [
        ("TVerの無料の回は期限つき。第2シーズン第18〜21話は12月1日の11時59分まで、第1シーズン第5話は12月2日の11時59分までです（11月28日確認）。",
         "TVerの無料の回は期限つき。第2シーズン第18〜21話は12月1日の11時59分で期限を過ぎました。次は第1シーズン第5話が12月2日の11時59分までです（11月28日確認）。"),
        ("12月1日（火）11:59", "12月1日（火）11:59（期限終了）"),
        ("4本とも12月1日の11:59まで", "12月1日の11:59で期限を過ぎました"),
        ("<li><strong>期限の早い回を開く。</strong> まだ見られる回のうち、終了日時が近いもの（12月1日の昼で終わる第18〜21話など）を優先します。</li>",
         "<li><strong>期限の早い回を開く。</strong> まだ見られる回のうち、終了日時が近いもの（12月2日の昼で終わる第1シーズン第5話など）を優先します。</li>"),
    ])


def buzzword():
    slug = "trend-ryukogo-taisho-2026"
    path, d = load(slug)
    before = json.dumps(d, ensure_ascii=False)
    title = "流行語大賞2026は「りくりゅう」！トップテン10語まとめ"
    lead = "2026年の「新語・流行語大賞」の年間大賞は「りくりゅう」。12月1日（火）にトップテンの10語と一緒に発表されました。"
    d.update({"title": title, "h1": title, "top_lead": lead, "answer": lead,
              "description": lead + "10語の意味をまとめて確認できます。", "data_basis": "2026年12月1日現在",
              "credit": "報道機関やニュース媒体の記事（2026年12月1日公表と確認）、主催者の公式ページの候補一覧（2026年11月26日確認）"})
    d.pop("todo", None)
    secs = d["sections"]
    secs[1] = {"paras": [lead + "りくりゅうは、フィギュアスケート・ペアの三浦璃来さんと木原龍一さんの愛称です。まずは下の表で、知らない言葉がいくつあるか数えてみましょう。"]}
    secs[2] = {"html": "<ul><li>年間大賞は「りくりゅう」。</li><li>トップテンは候補の30語から選ばれた10語で、順位はついていません。</li><li>下の後半では、候補に入った言葉の意味もおさらいできます。</li></ul>"}
    secs[3] = {"paras": ["家族や職場で「どれが選ばれたの？」と聞かれる前に、サクッと押さえておきます。"]}
    secs[4] = {"h2": "トップテン10語はこの顔ぶれ"}
    secs[5] = {"table": {"caption": "", "cols": ["受賞した言葉", "ざっくり意味"], "num_cols": [], "rows": [
        ["りくりゅう（年間大賞）", "フィギュアスケート・ペアの三浦璃来さんと木原龍一さんの愛称。2月の冬季五輪で金メダル"],
        ["あかり、信じてるからな", "料理のレシピ動画をきっかけに広まったひと言"],
        ["AI暴走", "AIが意図しない動きをすることへの心配を表す言葉"],
        ["言語化", "考えや気持ちを言葉ではっきり表すこと"],
        ["酷暑日", "最高気温が40℃以上の日の呼び名"],
        ["消費税1％", "消費税の税率をめぐる議論で注目された言葉"],
        ["好きすぎて滅！", "M!LKの曲名から。好きがあふれて消えてしまいそうな気持ち"],
        ["ちいかわ（現象）", "ナガノさんの漫画を中心にした盛り上がり"],
        ["ナフサ", "石油から作る原料。供給の不足が話題に"],
        ["ボンボンドロップシール（ボンドロ）", "ぷっくり立体的でツヤのあるシール"]]}}
    secs[6] = {"paras": ["候補の公表は11月5日。30語のうち10語が選ばれたので、3語に1語がトップテン入りした計算です。"]}
    secs[7] = {"paras": ["夕食の席で「知っていた数」を比べるだけでも、けっこう盛り上がります。ここからは、候補の段階で気になった言葉の意味をジャンル別におさらいします。受賞していない言葉も混ざっています。"]}
    for old, new in (
            ("同じ作品から2つの言葉が選ばれているのは、ちいかわ人気の強さを感じるポイントです。",
             "同じ作品から2つの言葉が候補に入り、トップテンに残ったのは「ちいかわ（現象）」でした。"),
            ("<h3>30語はまだ「候補」</h3>", "<h3>候補の30語がすべて受賞したわけではない</h3>"),
            ("ノミネートは受賞とは違います。大賞やトップテンが決まるのは12月1日です。発表より前に出ている順位は、どれも予想にすぎません。",
             "受賞したのは、最初の表の10語です。後半の表には、候補どまりの言葉も入っています。"),
            ("<ol><li><strong>気になる言葉を3つ選ぶ。</strong> 上の表から、自分の予想トップを決めます。</li><li><strong>家族や友人と予想を交換する。</strong> どれを知っていて、どれが初耳かを話します。</li><li><strong>12月1日の午後2時をリマインダーに入れる。</strong> 仕事や学校がある場合は、夕方に結果を確認する予定にします。</li><li><strong>発表後に答え合わせをする。</strong> 選んだ3つがトップテンに入ったかを確認します。</li><li><strong>初耳の言葉は意味を調べてから使う。</strong> 場に合わない使い方を避けられます。</li></ol>",
             "<ol><li><strong>トップテンで知っていた言葉を数える。</strong> 初耳がいくつあるかもチェック。</li><li><strong>家族や友人と見比べる。</strong> 世代で知っている言葉がどう違うかを話します。</li><li><strong>予想していた人は答え合わせ。</strong> 選んだ言葉が10語に入ったかをチェックします。</li><li><strong>初耳の言葉は意味を調べてから使う。</strong> 場に合わない使い方を避けられます。</li></ol>")):
        hits = []
        d["sections"] = replace(d["sections"], old, new, hits)
        assert hits, (slug, old)
    save(path, d, before)
    # the card was redrawn after the result (assets/img/eye-…webp replaced the same day)
    edit(slug, [("「今年の言葉は？発表は目前！」の文字と、金色のマイクの前で身を乗り出す女性のイラスト",
                 "「今年の言葉が決定！10語を知ってる？」の文字と、金色のマイクの前で両手を広げて驚く女性のイラスト")])


if __name__ == "__main__":
    hario()
    yuzawaya()
    vivant()
    buzzword()
