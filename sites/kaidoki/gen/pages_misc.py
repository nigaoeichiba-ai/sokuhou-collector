"""Home, calendar, buying-time hub, 'what to buy', Prime appreciation sale."""
from __future__ import annotations

from .common import TODAY, d, ev_span, jp, md, phase, state, until
from .facts import BY_ID, EVENTS, UNANNOUNCED
from .kit import R, S, T, page
from .sel import dur, grp, row, upcoming

COLS = ["名前", "期間", "今日から"]


def coming_rows():
    rows = [[e["mall"], e["name"], ev_span(e), state(e)] for e in upcoming()]
    return rows or [["—", "いま発表されているセールはありません", "—", "—"]]


def _sale_name(e) -> str:
    """'楽天の楽天ブラックフライデー' would read twice: the mall is added only when the name does not start with it."""
    return e["name"] if e["name"].startswith(e["mall"]) else f"{e['mall']}の{e['name']}"


def schedule_lead(items: list[dict] | None = None, today=TODAY) -> str:
    """facts.py has no sale left: the sentence comes from the schedule, counting the same sales as the slides of the top page."""
    from sites.kaidoki.redesign import schedule
    slides = [it for it in schedule.hero_slides(schedule.all_items() if items is None else items, today) if it["kind"] == "confirmed" and not schedule.over(it, today)]
    running = [it for it in slides if schedule.covers(it, today)]
    if running:
        return f"いま開催中のセールは{len(running)}件です。"
    if slides:
        e = min(slides, key=lambda it: it["s"])
        return f"最も近いのは、{e['title']}で、{e['when']}です。"
    return "いま日程が発表されている大型セールはありません。"


def top_lead(up: list[dict]) -> str:
    """The first sentence of the top page and the calendar: every running sale (not only the first), or else the nearest one."""
    if not up:
        return schedule_lead()
    now = [e for e in up if phase(e) == "now"]
    if len(now) > 1:
        return f"いま開催中のセールは{len(now)}件です。" + "".join(f"{_sale_name(e)}は、{ev_span(e)}です。" for e in now)
    e = now[0] if now else up[0]
    return f"{'いま開催中なのは' if now else '最も近いのは'}、{_sale_name(e)}で、{ev_span(e)}です。"


def pages() -> list[dict]:
    up = upcoming()
    first = up[0] if up else None
    lead = top_lead(up)
    done = [e for e in sorted(EVENTS, key=lambda e: e["start"], reverse=True) if phase(e) == "done"][:10]
    cal = page(
        "/calendar/", "list", "/", "セール カレンダー", "セールカレンダー|楽天・Amazon・Yahoo!ショッピングの日程を日付順に",
        "セールカレンダー(楽天・Amazon・Yahoo!ショッピング)",
        "楽天、Amazon、Yahoo!ショッピングの大型セールを日付順に並べたカレンダーです。これから始まるもの、まだ発表のないもの、最近終わったものを載せ、毎年開かれるセールは例年の予想として別に出しています。",
        lead,
        [
            S("これから始まるもの・開催中のもの", f"{jp(TODAY)}時点で、主催者が発表している日程です。日付の下の「今日から」は、日付から計算しています。",
              table=T("これからのセール", ["モール", "名前", "期間", "今日から"], coming_rows())),
            S("まだ発表のないもの", "次のセールは、主催者が発表するまで、確定の日付を書きません。毎年開かれているものは、月間カレンダーに「例年の予想」として、過去の年の日付つきで載せています。予想は、決まった日程ではありません。",
              table=T("未発表のセール", ["名前", "モール", "状況"], [[a, b, c] for a, b, c in UNANNOUNCED])),
            S("最近終わったもの", "終わったセールは、次の年の並びを見る手がかりにもなります。年ごとに日取りは数日ずれるので、前年と同じ日だと思い込まないようにします。",
              table=T("直近に終わったセール", ["モール", "名前", "期間"], [[e["mall"], e["name"], ev_span(e)] for e in done])),
        ],
        [R("/rakuten/", "楽天のセール"), R("/amazon/sale-calendar/", "Amazonのセール"), R("/yahoo/", "Yahoo!ショッピングのセール"), R("/black-friday/", "ブラックフライデーの日程"), R("/yahoo/black-friday/", "ヤフーショッピングの買い回りの組み立て"), R("/deadline/", "年内の締切カレンダー"), R("/deadline/december/", "12月の年内最後の締切"), R("/calc/", "実質価格の計算ツール")],
        intent=1, basis=f"{jp(TODAY)}時点の主催者の発表",
    )
    hub = page(
        "/buytime/", "hub", "/", "買い時はいつ", "買い時はいつ?セールの日と、家電・ランドセルの買い時の調べ方",
        "買い時はいつ?セールの日と、品物ごとの調べ方",
        "セールの日取りと、家電やランドセルの買い時を、どこまで分かるかを分けて並べました。メーカーの発表日と量販店の決算月は確かめられます。型落ちが安い時期は、公式の根拠が見つからず経験則です。",
        "買い時は、セールの日、メーカーの新製品の発表、買う側の事情の3つで決まります。確かめられる部分と、経験則の部分を分けて載せました。",
        [
            S("買い時を決める3つ", "セールの日は、主催者が発表します。新製品の発表日は、メーカーが出します。買う側の事情は、壊れる前の余裕や、引っ越しなどの期限です。この3つのうち、前の2つは、メーカーや主催者の発表で確かめられます。",
              "確かめられない部分は、「一般に言われる」と書いて、断定しません。たとえば、型落ちの家電がいつ安くなるかは、公式の数字が見つかっていません。",
              table=T("このサイトの買い時のページ", ["品物", "言えること", "言えないこと"], [
                  ["冷蔵庫", "日立の発表は3年とも1月", "月ごとの出荷"],
                  ["エアコン", "ダイキン・三菱電機は秋に発表", "夏前に需要が集中する数字"],
                  ["パソコン", "2025年は特需で出荷が4割増", "今後の価格"],
                  ["洗濯機・掃除機・炊飯器・テレビ", "家電リサイクル法の対象かどうか", "発表時期、月別の出荷(公式の資料なし)"],
                  ["ランドセル", "調査の平均金額と検討開始の時期", "時期による値段の変化"],
              ])),
            S("セールの日とどう組み合わせるか", "買う物と、買う期限が決まったら、期限までに来るセールの日を探します。楽天のお買い物マラソンなら月に1回から3回、スーパーSALEは不定期、Amazonの大型セールは年に5回ほどです。",
              "日程は一覧のページにまとめ、ポイントの計算は計算ツールで行います。"),
        ],
        [R("/kaden/", "家電の買い時"), R("/randoseru/", "ランドセルの買い時"), R("/calendar/", "セール日程の一覧"), R("/calc/", "実質価格の計算ツール"), R("/what-to-buy/", "セールで買うもの・見送るもの"), R("/deadline/december/", "12月の年内最後の締切")],
        intent=4, basis="メーカー・業界団体・主催者の発表(2023〜2026年)",
    )
    wtb = page(
        "/what-to-buy/", "article", "/buytime/", "セールで買うもの", "セールで買うもの・見送るもの|プライムデーとブラックフライデーの考え方",
        "セールで買うもの・見送るもの",
        "セールで買うものと見送るものを、価格ではなく買い方の面から整理しました。使い切れるポイント、送料、買う期限の3つで決めます。プライムデーやブラックフライデーにも当てはまります。",
        "セールで買うのは、買う期限が決まっていて、使い切れるポイントで実質価格が下がる物です。期限のない物は、次のセールを待てます。",
        [
            S("買う前の3つの問い", "1つ目は、いつまでに要るか。期限がある物は、期限までに来るセールを探します。期限がない物は、次のセールを待てます。2つ目は、ポイントを使い切れるか。期間限定ポイントは、期限までに使えないと意味がありません。3つ目は、送料を足してもまだ安いか。",
              "この3つを数字にしたものが、計算ツールの実質価格です。商品の価格はサイトでは扱わないので、自分で見た価格を入れてください。",
              table=T("セールで買う・見送るの目安", ["状況", "買う", "見送る"], [
                  ["買う期限が決まっている", "期限前のセールで買う", "期限後のセールを待つ"],
                  ["日用品の買い足し", "ポイントを使い切れる量だけ", "使い切れない量のまとめ買い"],
                  ["高額な家電", "上限を超えない範囲で", "上限を超える分は別の日に分ける"],
                  ["理由なく欲しくなった物", "1週間置いて、まだ要る物", "セールの表示だけで決めた物"],
              ])),
            S("セールの言葉に注意", "「最大○倍」「最大○%OFF」は、すべての人・すべての商品が対象ではありません。倍率は、エントリーや、ほかのサービスの条件を満たしたときの最大です。",
              "ポイント倍率が高くても、上限で止まれば、実質の値引き率は下がります。上限に届く金額は、買いまわりのページの表で確かめられます。"),
            S("買わない判断も、節約", "セールの日に買わなかったことは、損ではありません。買う物と期限を決めてから、セールの日を探すほうが、使うお金は減ります。"),
        ],
        [R("/calc/", "実質価格の計算ツール"), R("/rakuten/marathon-cap/", "お買い物マラソンの上限と攻略"), R("/amazon/prime-day/", "プライムデーはいつ")],
        intent=4, secondary=["プライムデー 何を買う", "ブラックフライデー 買うもの"], basis="",
    )
    ake, akan = BY_ID["akane-2026"], BY_ID["akan-2026"]
    apd = BY_ID["apd-2026"]
    gap = (d(ake["start"]) - d(apd["end"])).days
    kansha = page(
        "/amazon/prime-appreciation/", "article", "/amazon/sale-calendar/", "プライム感謝祭 いつ", "プライム感謝祭いつ?2026年は10月16日から・先行セールとプライムデーとの間隔",
        "プライム感謝祭いつ?2026年の日程と次の予定",
        "Amazonのプライム感謝祭の2026年の日程を、先行セールを含めて並べました。プライムデーから約3か月後の10月で、先行セール3日と本セール4日の並びです。2027年は未発表です。",
        f"2026年のプライム感謝祭の本セールは、{ev_span(akan)}でした。先行セールは{md(ake['start'])}からです。2027年は未発表です。",
        [
            S("2026年の日程", f"プライム感謝祭は、Amazonが秋に開く、プライム会員向けの大型セールです。2026年の先行セールは{ev_span(ake)}でした。本セールは{ev_span(akan)}です。長さは先行セールが{dur(ake)}、本セールが{dur(akan)}です。",
              f"プライムデーの本セールが終わった7月13日から、感謝祭の先行セールが始まる10月13日まで、{gap}日あきました。",
              table=T("プライム感謝祭 2026", COLS + ["長さ"], [row(ake) + [dur(ake)], row(akan) + [dur(akan)]])),
            S("プライムデー・ブラックフライデーとの並び", "プライム会員向けのセールは、7月のプライムデー、10月のプライム感謝祭、11月下旬のブラックフライデーの順に来ます。どれも、先行セールの3日のあとに本セールが続く形が、確認できた範囲では共通です。",
              ("ブラックフライデーは、2026年は先行セールが11月27日から始まります。" if phase(BY_ID["abfe-2026"]) == "before" else "ブラックフライデーは、2026年は先行セールが11月27日に始まりました。") + "10月の感謝祭が終わったあとに、買い足しが必要な物があるなら、11月のブラックフライデーを待つか、他のモールのセールを見るかを選べます。"),
            S("2027年は", "2027年のプライム感謝祭は、Amazonの発表がありません。確定の日付は書かず、月間カレンダーに「10月上旬から中旬ごろ」の予想として載せています。"),
        ],
        [R("/amazon/prime-day/", "プライムデーはいつ"), R("/amazon/prime-day-early/", "先行セールと本セールの違い"), R("/amazon/sale-calendar/", "Amazonのセールの年間の並び")],
        secondary=["プライム感謝祭 2026"], basis="Amazonの発表(2026年)",
    )
    home = page(
        "/", "hub", None, "買い時カレンダー", "買い時カレンダー|セールの日程と、家電・日用品の買い時を毎年使える形で",
        "買い時カレンダー",
        "楽天、Amazon、Yahoo!ショッピングの大型セールの日程と、家電などの買い時を、主催者とメーカーの発表で確かめられた範囲だけまとめています。実質価格の計算ツールもあります。",
        lead,
        [
            S("いま分かっている日程", f"{jp(TODAY)}時点で、主催者が発表している日程です。", table=T("これからのセール", ["モール", "名前", "期間", "今日から"], coming_rows())),
            S("このサイトでできること", "セールの日程は、モールごとのページと、日付順の一覧で見られます。買い時は、家電とランドセルで、メーカーの発表日や、出荷の動きを調べました。",
              "ポイント倍率やクーポンの数字を入れると、実質価格が出る計算ツールもあります。入れた数字は、送信も保存もしません。"),
            S("決まり", "日程は、主催者の発表や信頼できる報道で確かめたものだけを出します。未発表のものは、確定とは別に、月間カレンダーの「例年の予想」として、過去の年の日付つきで載せています。商品の価格や順位は出しません。詳しい決まりは、調べ方のページにあります。"),
        ],
        [R("/calendar/", "セール日程の一覧"), R("/yahoo/black-friday/", "ヤフーショッピングの買い回りの組み立て"), R("/deadline/", "年内の締切カレンダー"), R("/rakuten/", "楽天のセール"), R("/amazon/sale-calendar/", "Amazonのセール"), R("/yahoo/", "Yahoo!ショッピングのセール"), R("/buytime/", "買い時のハブ"), R("/calc/", "実質価格の計算ツール"), R("/method/", "調べ方と決まり")],
        intent=1, basis=f"{jp(TODAY)}時点の主催者の発表", closing=False,
    )
    home["noindex"] = False
    return [home, cal, hub, wtb, kansha]
