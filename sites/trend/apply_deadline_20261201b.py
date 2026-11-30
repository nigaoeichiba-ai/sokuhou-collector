#!/usr/bin/env python3
"""2026-12-01 morning, second pass after apply_deadline_20261201.py: the price changes that start with today's shipments (Rohto eye
drops, Savas drinks), today's cosmetics releases, the Famima early-reservation deadline (9:00 today, worded to hold before and
after it) and FNS (no new performers since 11/26, no timetable yet; some songs announced).  Links are kept.  Safe to run twice."""
from apply_deadline_20261201 import BASIS, R, S, edit, h2, head, html, p, reshape, todo


def fns():
    songs = ("歌う曲も少しずつ出てきました。第1夜は、Snow Manが「show time…」と「ブラザービート」を披露し、堂本剛さんと三浦大知さんの「街」、"
             "相川七瀬さんと＝LOVEの「夢見る少女じゃいられない」というコラボも予定されています。第2夜は、timeleszの「クリスマス・イブ」、"
             "氷川きよしさんの「川の流れのように」、近藤真彦さんとモナキの「ギンギラギンにさりげなく」などが発表されました（2026年12月1日確認）。")

    def add(d):
        paras = d["sections"][14]["paras"]
        if songs not in paras:
            assert len(paras) == 1 and paras[0].startswith("第2夜には、映画『高校生家族』"), paras
            paras.append(songs)

    reshape("trend-fns-kayosai-2026", add)
    edit("trend-fns-kayosai-2026", [
        R("sections.2.html", "タイムテーブルは、2026年11月26日の確認時点で未発表です。", "タイムテーブルは、2026年12月1日の朝の確認時点で未発表です。"),
        p(31, 0, "公式のタイムテーブル欄は", "タイムテーブルは、12月1日の朝に確認した時点でも発表されていません。SNSで出回る順番の予想は、正式な発表とは別物です。発表されるまでは、夜ごと丸ごと録画しておくのが安心です。"),
    ], {"data_basis": BASIS,
        "credit": "番組の公式サイトの案内（2026年11月26日確認）、音楽を扱う媒体の報道（2026年12月1日確認）"})


def megusuri():
    ans = "ロート製薬の目薬など51品目は、2026年12月1日（火）の出荷分から値上げが始まりました。"
    old = "ロート製薬が、2026年12月1日"
    fields = {"data_basis": BASIS, "credit": "企業の発表資料（2026年11月24日、12月1日確認）、企業の利用者向け案内（2026年11月26日確認）、報道記事（企業への取材、2026年11月26日確認）"}
    fields.update(todo("2026-12-01", "12月1日出荷分から", "目薬の値上げ対象を確認",
                       "ロートの目薬など51品目は12月1日の出荷分から値上げ。家の目薬の名前と使用期限を確かめましょう。"))
    edit("trend-megusuri-nesage-1201", head(
        "目薬の値上げは12月出荷分から！", "目薬の値上げが12月1日出荷分から開始！ロート51品目、うちのは対象？",
        old, "ロート製薬の目薬など51品目は、12月1日（火）の出荷分から値上げが始まりました。",
        old, ans + "店の値札が変わる時期は店ごとに違います。対象の商品名と使用期限の見方をまとめました。",
        old, ans) + [
        p(1, 0, old, ans + "上がるのは会社からの出荷価格で、店の値札がきょう一斉に変わると決まったわけではありません。まずは洗面所やバッグの目薬の商品名を一覧と照らし合わせて、残りが少ないものだけ買い足すかどうかを決めましょう。"),
    ], fields)


def savas():
    ans = "ザバスは12月1日（火）の出荷分から値上げが始まりました。"
    old = "ザバス値上げは12月1日（火）の出荷分からです。"
    more = "対象は飲むタイプのプロテイン22品で、明治が出荷価格を約6〜11％引き上げる内容です。"
    edit("trend-savas-nesage-1201", head(
        "ザバス値上げは12月から！", "ザバス値上げが12月1日出荷分から開始！飲むタイプ22品とまとめ買いの損得",
        old, ans, old, ans + more, old, ans) + [
        p(1, 0, old, ans + more),
        R("sections.16.paras.0", "12月に入ってからの変化を自分の目で追えます。", "これからの変化を自分の目で追えます。"),
        R("sections.61.html", "12月以降の変化がひと目で比べられます。", "これからの変化がひと目で比べられます。"),
    ], {"data_basis": BASIS,
        "credit": "製造元の価格改定の案内（2026年10月公表、12月1日確認、2026年4月公表、11月28日確認）、製造元の商品情報と新商品の案内（2026年11月28日確認、4件）、価格改定を伝える報道（2026年10月13日、2026年4月16日）、食品の期限表示に関する公的な解説資料（2026年11月28日確認）"})


def coffret():
    first = "クリスマスコフレ2026の限定品は、12月1日（火）が発売日の品がそろっています。"
    old = "クリスマスコフレ2026は、12月1日（火）発売の限定品がまだ狙えます。"
    ans = first + "次の区切りは、4日（金）のクラランスの限定セットです。"
    closed = "B.Aのクリーム本体セットは、ポーラの通販予約が11月30日で締め切られました。"
    edit("trend-christmas-coffret-2026", head(
        "クリスマスコフレ2026の12月発売分！間に合う", "クリスマスコフレ2026の12月発売分！1日と4日の限定品と予算別の選び方",
        old, ans, old, ans + closed, old, ans) + [
        p(1, 0, old, ans + closed),
        R("sections.2.html", "<li>12月1日はランコム、ポール ＆ ジョー ボーテ、B.A、ONE BY KOSÉ、コスメデコルテの品が出ます。</li>",
          "<li>12月1日発売は、ランコム、ポール ＆ ジョー ボーテ、B.A、ONE BY KOSÉ、コスメデコルテの品です。</li>"),
        h2(4, "12月1日に出るのはどれ", "12月1日発売の品はどれ？"),
        R("sections.7.paras.0", "1日を逃しても、週の後半にもう一度チャンスがある格好です。", "1日の品が手に入らなくても、週の後半にもう一度チャンスがある格好です。"),
        p(12, 0, "予約の受け付けが始まっている品でも", "限定品は、数がなくなれば終わります。発売日を過ぎても残るとは限らないので、買うと決めた品は先に在庫や受付状況を調べるのが安全です。"),
        R("sections.57.html", "<strong>12月1日と4日をカレンダーに入れる。</strong>", "<strong>4日の発売日をカレンダーに入れる。</strong>"),
    ])


def famima():
    edit("trend-famima-christmas-cake-2026", [
        R("sections.2.html", "<li>400円引きの早期予約は対象が5品で、12月1日（火）午前9時まで。</li>",
          "<li>400円引きの早期予約は対象が5品で、締切は12月1日（火）午前9時。この時刻のあとは通常の締切で予約します。</li>"),
        h2(17, "400円引きの早期予約は5品だけ", "400円引きの早期予約は12月1日の午前9時が締切"),
        p(18, 0, "早く動くと得をするのは", "早期予約の対象は、ミルフィーユ・シャンティ、ショコラ・ミルフィーユ、ガトーブランシュ5号、ピエール マルコリーニ監修の2品です。条件は、12月1日の午前9時までの予約なら店でもネットでも400円引き、ネット予約のファミマオンラインなら300円相当のファミマポイントも付くというものです。"),
        R("sections.43.paras.0", "400円引きは対象5品の早期予約なら店頭でも受けられます。", "400円引きは、締切までに早期予約した対象5品なら店頭の予約も対象です。"),
        R("sections.54.html", "<li><strong>早期予約の5品が目当てなら、12月1日の午前9時前に手続きする。</strong> 過ぎていた場合は通常の締切を目指します。</li>",
          "<li><strong>早期予約の締切を過ぎたら、通常の締切を目指す。</strong> 400円引きの区切りは12月1日の午前9時です。</li>"),
        h2(13, "今日からの逆算カレンダー", "締切の逆算カレンダー"),
    ], {"data_basis": BASIS, "credit": "販売会社の予約カタログと案内ページ（2026年9月公表、2026年12月1日確認）、Webメディアの報道記事（2026年11月公表、2026年11月30日確認）"})


def additions():
    """The eyedrop maker's own voluntary recall of some lots (11/11), and the manga store text link on Jump Festa."""
    import apply_batch_20261129 as day29
    import json
    import os
    CONTENT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content")
    adds = (
        ("trend-megusuri-nesage-1201", 3, [{"paras": ["あわせて知っておきたいのが、ロート製薬が11月11日に発表した自主回収です。ロートクール40α、ロートビタ40α、ロートCキューブの3品、ロートアイストレッチは、一部のロットが店や流通の在庫から回収される対象です。手元の品が気になる方は、会社の案内でロット番号を照らし合わせましょう。"]}]),
        ("trend-jumpfesta-2027-haishin", 29, [{"paras": ["巻をまとめてそろえたい場合は、漫画の全巻セットを扱う専門の通販も候補です。欲しい作品の取り扱いと巻の範囲を注文前に見比べてください。"]},
                                              {"html": day29.link_html("漫画全巻ドットコム（PR）")}]),
    )
    for slug, after, new in adds:
        path = os.path.join(CONTENT, slug + ".json")
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        if new[0] in d["sections"]:
            print("skip (already):", slug)
            continue
        d["sections"][after + 1:after + 1] = new
        d["updated"] = "2026-12-01"
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(json.dumps(d, ensure_ascii=False, indent=1) + chr(10))
        print("added", slug)


if __name__ == "__main__":
    for fn in (fns, megusuri, savas, coffret, famima):
        fn()
    additions()
