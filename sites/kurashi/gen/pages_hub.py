"""The hubs: the home page, the month list, five month pages, the list of life events (11 to 3 only: the months where the deadlines gather)."""
from __future__ import annotations

from . import checks, shop_links
from .common import CHECKED, TODAY_MD, TODAY_YMD, a, d, days, jp, md, page, para_html, plus, rel, row_link, wd

# ---- the dates that more than one page uses (computed once) ------------------------------------------------------------------------------------------
# e-Tax around the new year (the calendar of usable hours): the days it stops, and the days the text and the calendar files use. Every sentence reads these.
ETAX_LAST_DAY = d(2026, 12, 28)                       # usable until 24:00
ETAX_STOP_FROM, ETAX_YEAR_LAST_STOP = d(2026, 12, 29), d(2026, 12, 31)
ETAX_STOP_TO = d(2027, 1, 3)
ETAX_RESUME = d(2027, 1, 4)                           # from 8:30
# the certificate renewal (e-Tax notice of 2026-12-21): 0:00-10:00 on the 26th; {until:} drops the words after that day
ETAX_MAINT_NOTE = "{until:2026-12-26|12月26日(土)の0時から10時も、メンテナンスで使えない予定です。}"
PENSION_DEC_PAY = d(2026, 12, 15)                     # the December pension payment (the 15th of even months)
NENGA_SALE = d(2026, 11, 2)
NENGA_SALE_END = d(2027, 1, 15)
NENGA_START = d(2026, 12, 20)
NENGA_NEW_YEAR = d(2026, 12, 27)
NENGA_OLD_START, NENGA_OLD_END = d(2026, 12, 15), d(2026, 12, 25)
YEAR_END = d(2026, 12, 31)
ONESTOP_PAPER_LATE = d(2027, 1, 12)     # some municipalities accept the paper application until this day (checked 2026-11-27)
CLOSED_FROM, CLOSED_TO = d(2026, 12, 29), d(2027, 1, 3)
ONESTOP_CHANGE = d(2027, 1, 10)
KAKUTEI_START, KAKUTEI_END = d(2027, 2, 16), d(2027, 3, 15)
KAKUTEI_PHONE_SUNDAY = d(2027, 2, 28)      # the one Sunday in the filing period with telephone consultation (令和8年分)
SHOHIZEI_END = d(2027, 3, 31)              # consumption tax of individual businesses (令和8年分)
KAKUTEI_PREV_END = d(2026, 3, 16)          # reiwa 7 filing: the 15th was a Sunday (the NTA page shows 3/16 (Mon))
KYOTSU = (d(2027, 1, 16), d(2027, 1, 17))
KYOTSU_RETEST = (d(2027, 1, 23), d(2027, 1, 24))
REFUND_START = d(2027, 1, 1)
PREMIUM_NOV_DUE = d(2027, 1, 4)          # month end, or the next business day when it falls on 12/31 (Japan Pension Service)
REFUND_R3_END = d(2026, 12, 31)          # the 5th year of the 令和3年分 refund return ends


def n_days(x) -> str:
    return rel(x)


def home() -> dict:
    rows = [
        [jp(NENGA_START), n_days(NENGA_START), "年賀状の引受開始(2027年用から、従来の12月15日より遅い)", row_link("年賀状はいつまでに出すか", "/nengajo/")],
        [jp(NENGA_NEW_YEAR), n_days(NENGA_NEW_YEAR), "元日に届けるための差し出し日の目安(従来は12月25日)", row_link("年賀状はいつまでに出すか", "/nengajo/")],
        [jp(CLOSED_FROM) + "から", n_days(CLOSED_FROM), f"国の行政機関が{md(CLOSED_TO)}まで休み(窓口は閉まる)", row_link("年末年始の役所・銀行の休み", "/nenmatsu-nenshi/")],
        [jp(YEAR_END), n_days(YEAR_END), "ふるさと納税と医療費は、この日までの分がその年のもの", row_link("ふるさと納税はいつまで", "/furusato/deadline/")],
        [jp(REFUND_R3_END), n_days(REFUND_R3_END), "令和3年分(2021年分)の還付申告を出せる最後の日", row_link("還付申告はいつまで出せるか", "/kakutei-shinkoku/kanpu/")],
        [jp(ONESTOP_CHANGE), n_days(ONESTOP_CHANGE), "ワンストップ特例で住所などが変わったときの変更届の期限", row_link("ワンストップ特例の期限", "/furusato/one-stop/")],
        [jp(KAKUTEI_START), n_days(KAKUTEI_START), "確定申告の受付開始(法律上の原則の期間)", row_link("確定申告はいつまで", "/kakutei-shinkoku/")],
        [jp(KAKUTEI_END), n_days(KAKUTEI_END), "確定申告と納税の期限(法律上の原則)", row_link("確定申告はいつまで", "/kakutei-shinkoku/")],
    ]
    rows = [[r[0], r[1], r[2], r[3]] for r in rows]
    return page(
        "/", "hub", None,
        "暮らしの手続き 期限カレンダー(月ごと・出来事ごと)",
        "暮らしの手続きと準備の期限を、月ごと・出来事ごとに並べたカレンダー",
        "暮らしの手続き 期限", 1,
        "年末調整、ふるさと納税、確定申告、引越し、出生届など、暮らしの手続きの期限を月と出来事から探せます。日付と曜日は年ごとに計算して出し、今日から近い順にも確かめられます。",
        f"{TODAY_YMD}時点で次に来る日程は、{md(NENGA_START)}の年賀状の引受開始と、{md(YEAR_END)}のふるさと納税・医療費の締めです。",
        [
            {"h2": "今日から近い期限", "paras": [
                "{until:2026-12-31|年末までの}期限を、日付の順にまとめました。日付と曜日は、年ごとに計算して出しています。"],
             "table": {"caption": f"{TODAY_YMD}時点で近い期限", "cols": ["日付", f"{TODAY_MD}から", "内容", "詳しい記事"], "num_cols": [1], "rows": rows,
                       "note": f"確定申告の期間は{jp(KAKUTEI_START)}から{md(KAKUTEI_END)}までです({checks.label(checks.TOKUSHU_SEEN)}確認)。"}},
            {"h2": "月から探す", "html": para_html(
                "期限が集まる11月から3月までを、月ごとにまとめています。", a("/month/11/", "11月"), "、", a("/month/12/", "12月"), "、", a("/month/1/", "1月"), "、",
                a("/month/2/", "2月"), "、", a("/month/3/", "3月"), "の順です。一覧は", a("/month/", "月別のやること"), "にあります。会社に出す年末調整の書類は、", a("/nenmatsu-chosei/", "年末調整の提出日と、期限を過ぎたとき"), "にまとめました。春に向けた準備は、", a("/kafun/", "花粉症の薬を準備する時期"), "にあります。役所が休む年末年始の日程は、", a("/nenmatsu-nenshi/", "役所の年末年始の休み"), "にまとめています。")},
            {"h2": "出来事から探す", "html": para_html(
                "引越し、出生、退職、結婚、家族の死亡、介護の始まりは、期限が法律で決まっています。", a("/life/", "人生の節目の手続き"), "から、誰が・いつまでに・どこへ出すかを引けます。",
                "引越しは", a("/moving/", "引越しの手続き一覧"), "に、提出先と期限を表にしました。")},
        ],
        [("/month/", "月別のやること(11月〜3月)"), ("/life/", "人生の節目の手続き"), ("/method/", "このサイトの作り方と確認のしかた")],
        ["nta_2020", "post_nenga", "egov_kyujitsu"],
        secondary=["暮らし 手続き カレンダー"],
    )


def month_index() -> dict:
    rows = [
        [row_link("11月", "/month/11/"), "年末調整の書類、ふるさと納税、医療費の整理、年賀はがきの発売中", row_link("11月のやること", "/month/11/")],
        [row_link("12月", "/month/12/"), "年賀状の引受開始と差し出し日、年末の休み、年内の締め", row_link("12月のやること", "/month/12/")],
        [row_link("1月", "/month/1/"), "ワンストップの変更届、還付申告の開始、共通テスト", row_link("1月のやること", "/month/1/")],
        [row_link("2月", "/month/2/"), "確定申告の開始、医療費控除の準備、花粉の飛散前", row_link("2月のやること", "/month/2/")],
        [row_link("3月", "/month/3/"), "確定申告の期限、引越しと退職の手続きの数え方", row_link("3月のやること", "/month/3/")],
    ]
    p = page(
        "/month/", "hub", "/",
        "月別のやること 11月〜3月の手続きと準備(期限つき)",
        "月別のやること。11月から3月までの手続きと準備を、期限の順に",
        "月別 やること", 1,
        "期限が集まる11月から3月までを、月ごとに並べました。各月に日付・曜日・確認日からの日数と、詳しい記事へのリンクがあります。日付は年ごとに計算して出しています。",
        "11月から3月は、年末調整、年賀状、ふるさと納税、確定申告と、期限のある手続きが続きます。月ごとに日付で並べました。",
        [
            {"h2": "11月から3月の月別ページ", "paras": [
                "この5か月は、1年のなかで期限のある手続きが最も多い時期です。税金は年末と2〜3月、年賀状は12月、共通テストは1月に動きます。",
                "月別ページは、日付の順に表にして、各項目から詳しい記事へ飛べるようにしました。"],
             "table": {"caption": "月別ページの一覧", "cols": ["月", "主な項目", "ページ"], "rows": rows}},
            {"h2": "確認日から数えた日数", "paras": [
                f"{TODAY_YMD}から、年末まで{days(YEAR_END)}日、確定申告の期限まで{days(KAKUTEI_END)}日です。",
                f"5か月は合わせて{(KAKUTEI_END - d(2026, 11, 1)).days + 1}日(2026年11月1日〜2027年3月15日)あります。年賀状の引受開始は{md(NENGA_START)}、共通テストの本試験は{md(KYOTSU[0])}です。"]},
            {"h2": "11月から3月に出てくる法律の日数", "paras": [
                "このサイトで使う日数は、出来事ごとに違います。戸籍の届出は7日と14日、住民票は14日、自動車の登録は15日、健康保険の任意継続は20日、介護保険の認定は30日です。",
                "月で数える期限は、相続の放棄の3か月、準確定申告の4か月、相続税の10か月です。年で数える期限は、還付申告の5年と相続登記の3年です。"]},
            {"h2": "月別ページの読み方", "paras": [
                "表の「あと何日」は、今日の日付から数えた日数です。",
                "日数は、法律の原文で確かめて書いています。",
                "出来事(引越し・出生・退職など)の手続きは、月でなく起点の日から数えます。そちらは人生の節目のページに分けました。"]},
        ],
        [("/life/", "人生の節目の手続き(引越し・出生・退職・結婚・死亡・介護)"), ("/kakutei-shinkoku/", "確定申告はいつまで"), ("/nengajo/", "年賀状はいつまでに出すか")],
        ["nta_2020", "post_nenga"],
    )
    p["later"] = {"from": "2027-01-01", "answer": p["answer"], "paras": {"確認日から数えた日数": [
        f"{TODAY_YMD}の時点で、2026年の年末の締めは過ぎています。確定申告の期限まで{days(KAKUTEI_END)}日です。",
        f"5か月は合わせて{(KAKUTEI_END - d(2026, 11, 1)).days + 1}日(2026年11月1日〜2027年3月15日)あります。年賀状の引受開始は{md(NENGA_START)}、共通テストの本試験は{md(KYOTSU[0])}です。"]}}
    return p


def _month(path, title, h1, kw, desc, answer, intro, table, extra_sections, related, sources, secondary=()):
    return page(path, "list", "/month/", title, h1, kw, 1, desc, answer,
                [{"h2": "日付の順に見る", "paras": intro, "table": table}] + extra_sections, related, sources, secondary=secondary)


def m11() -> dict:
    cols = ["日付", f"{TODAY_MD}から", "内容", "詳しい記事"]
    rows = [
        [jp(NENGA_SALE), "発売中", f"2027年用の年賀はがきの発売開始({md(NENGA_SALE_END)}まで販売)", row_link("年賀状", "/nengajo/")],
        ["会社が決める日", "-", "年末調整の書類の提出(会社が12月の給与で精算する)", row_link("年末調整", "/nenmatsu-chosei/")],
        ["11月〜12月", "-", "スギ雄花の調査(毎年11〜12月)。春の飛散量の予測に使われる", row_link("花粉症", "/kafun/")],
        [jp(YEAR_END), n_days(YEAR_END), "医療費の支払いとふるさと納税は、この日までの分が令和8年分", row_link("医療費控除", "/iryouhi-koujo/")],
    ]
    p = _month(
        "/month/11/", "11月 やること 手続きと準備(期限つき・2026年版)", "11月のやること。年末調整・ふるさと納税・医療費・年賀状の準備",
        "11月 やること",
        "11月にやる手続きと準備を、日付と曜日つきで並べました。年末調整、ふるさと納税、医療費の整理、年賀はがきの発売中の期間まで、まとめました。年内の締めに向けて、早めにそろえたい項目も整理しました。",
        f"11月は、年末調整の書類を出し、ふるさと納税と医療費の年内分を決める月です。年内の締めは{md(YEAR_END)}で、{TODAY_MD}から{days(YEAR_END)}日後です。",
        [f"{TODAY_MD}の時点で、年末まであと{days(YEAR_END)}日です。この月に済ませると12月が楽になる項目を、日付順に並べました。",
         "11月に期限が来る手続きは多くありません。この月の仕事は、12月と1月の期限に備えて材料をそろえることです。"],
        {"caption": f"11月の項目(確認日 {checks.label(checks.checked_day('/month/11/'))})", "cols": cols, "num_cols": [1], "rows": rows},
        [
            {"h2": "年末調整の書類を出す", "html": para_html(
                "会社員は、勤務先の年末調整で所得税を精算します。12月に行う年末調整の対象は、1年を通じて勤務している人と、年の途中で就職して年末まで勤務している人です。",
                "給与が年2,000万円を超える人は対象から外れます。令和8年分は基礎控除の引上げなどの見直しがあります。詳しくは", a("/nenmatsu-chosei/", "年末調整の書類と期限"), "にまとめました。")},
            {"h2": "年内にそろえる材料", "paras": [
                f"医療費は、{jp(YEAR_END)}までに実際に支払った分が令和8年分です。未払いの医療費は、支払った年の分になります。領収書は捨てずに、年末にまとめて集計できる形で置いておきます。",
                "ふるさと納税は、寄附をした年の分として数えます。何日の寄附がその年分になるかは、支払い方法で変わることがあるため、寄附先の案内で確認してください。"]},
        ],
        [("/month/12/", "12月のやること"), ("/nenmatsu-chosei/", "年末調整の書類と期限"), ("/furusato/deadline/", "ふるさと納税はいつまで")],
        ["nta_nencho", "nta_2665", "nta_1120", "post_nenga", "env_kafun", "soumu_deduction"],
        secondary=["11月 手続き"],
    )
    # what the page says from 12/1 (hooks.prepare swaps it in on the build day): November is over, so nothing asks the reader to act "within November"
    p["later"] = [{
        "from": "2026-12-01",
        "answer": f"11月の項目は、日付を過ぎたものがあります。いま確かめるなら12月のやることへ進みましょう。年内の締めは{md(YEAR_END)}で、{TODAY_MD}から{days(YEAR_END)}日後です。",
        "paras": {
            "日付の順に見る": [f"{TODAY_MD}の時点で、年末まであと{days(YEAR_END)}日です。11月のうちに終わらなかった項目は、12月に持ち越して進めます。",
                          "これからの日程は、12月のやることに日付の順でまとめています。"],
            "11月に役所の窓口が開く日数": ["11月は、文化の日(11月3日・火)と勤労感謝の日(11月23日・月)が祝日でした。",
                                   f"ふるさと納税の寄附先、年末調整で出す控除の書類、年賀状の住所録がまだの人は、12月の最初の週のうちに決めておくと安心です。年賀状の引受開始の{md(NENGA_START)}と、年末の休みの{md(CLOSED_FROM)}に間に合います。"],
        },
    }, {
        "from": "2027-01-01",
        "answer": f"11月の項目は、年内の締めの{jp(YEAR_END)}を過ぎました。いま確かめるなら1月のやることへ進みましょう。",
        "paras": {
            "日付の順に見る": [f"{TODAY_YMD}の時点で、2026年の年内の締めは過ぎています。", "これからの日程は、1月のやることに日付の順でまとめています。"],
            "11月に役所の窓口が開く日数": ["11月は、文化の日(11月3日・火)と勤労感謝の日(11月23日・月)が祝日でした。"],
        },
    }]
    return p


def ideco_books() -> str:
    return ("<p class=\"pr-note\"><strong>【PR】</strong>しくみを本で読むなら、次の検索ページから探せます。</p>"
            f"<ul><li>{shop_links.rakuten('iDeCo 本')}</li><li>{shop_links.amazon('iDeCo 本')}</li></ul>")


def m12() -> dict:
    cols = ["日付", f"{TODAY_MD}から", "内容", "詳しい記事"]
    rows = [
        [jp(PENSION_DEC_PAY), n_days(PENSION_DEC_PAY), "公的年金の12月の支払い。この支払いで1年分の所得税を精算する", row_link("確定申告", "/kakutei-shinkoku/")],
        [jp(NENGA_START), n_days(NENGA_START), "年賀状の引受開始。これより前に出した分は、通常郵便として年内に届く", row_link("年賀状", "/nengajo/")],
        [jp(NENGA_NEW_YEAR), n_days(NENGA_NEW_YEAR), "元日に届けるための差し出し日の目安", row_link("年賀状", "/nengajo/")],
        [jp(d(2026, 12, 28)), n_days(d(2026, 12, 28)), "国の行政機関の最後の平日(窓口で手続きするならこの日まで)", row_link("年末年始の休み", "/nenmatsu-nenshi/")],
        [jp(ETAX_LAST_DAY), n_days(ETAX_LAST_DAY), "e-Taxで年内に送るならこの日の24時まで(29日から31日は休止の予定{until:2026-12-26|。26日の0時から10時もメンテナンス})", row_link("還付申告", "/kakutei-shinkoku/kanpu/")],
        [f"{jp(CLOSED_FROM)}〜{md(CLOSED_TO)}", n_days(CLOSED_FROM), "国の行政機関は休み。銀行は12月31日〜1月3日が休日", row_link("年末年始の休み", "/nenmatsu-nenshi/")],
        [jp(YEAR_END), n_days(YEAR_END), "ふるさと納税の寄附の年内の締め", row_link("ふるさと納税", "/furusato/deadline/")],
        [jp(YEAR_END), n_days(YEAR_END), "医療費控除に入れる支払いの年内の締め(支払った日で年が決まる)", row_link("医療費控除", "/iryouhi-koujo/")],
        [jp(REFUND_R3_END), n_days(REFUND_R3_END), "令和3年分(2021年分)の還付申告を出せる最後の日", row_link("還付申告", "/kakutei-shinkoku/kanpu/")],
        [jp(PREMIUM_NOV_DUE), n_days(PREMIUM_NOV_DUE), "国民年金保険料の2026年11月分の納付期限(自分で納める人。12月31日は年末年始のため、期限は1月4日。ペイジーによる電子納付は1月1日から3日まで休止)", row_link("退職後の年金", "/life/taishoku/")],
    ]
    return _month(
        "/month/12/", "12月 やること 年末の手続きと期限(2026年版・曜日つき)", "12月のやること。年賀状・年末の休み・年内の締めを日付で",
        "12月 やること",
        "12月の手続きと準備を日付と曜日つきで並べました。年賀状の引受開始と差し出し日、役所と銀行の休み、ふるさと納税と医療費の年内の締め、還付申告の期限、iDeCoの改正もまとめました。",
        f"12月は{md(NENGA_START)}の年賀状の引受開始から、{md(CLOSED_FROM)}の役所の休みまで日程が詰まります。年内の締めは{md(YEAR_END)}です。",
        [f"12月の日程は、年賀状と年末の休みで決まります。2027年用の年賀状は、引受開始が{md(NENGA_START)}に遅くなりました。",
         "役所の窓口が必要な手続きは、12月28日までに済ませるか、年明けの1月4日以降に回します。"],
        {"caption": f"12月の項目(確認日 {checks.label(checks.checked_day('/month/12/'))})", "cols": cols, "num_cols": [1], "rows": rows},
        [
            {"h2": "年末調整の精算はいつ起きるか", "paras": [
                "年末調整で払い過ぎの所得税が見つかると、会社は年末調整をした月の源泉所得税の納付額から差し引いて、本人に還付します。通常は12月分です。",
                "差し引いても足りないときは、翌月以降の納付額から順に差し引きます。給与明細に出る時期は会社ごとに違うので、勤務先に聞くのが確実です。"]},
            {"h2": "公的年金は12月の支払いで所得税を精算する", "paras": [
                f"令和8年分は基礎控除の引上げがあり、公的年金から引く所得税の計算も変わります。11月の支払いまでは改正前の控除額で計算し、12月の支払いのときに、改正後の控除額で出した1年分の税額との差を精算します。年金の支払いは偶数月の15日が原則で、今年の12月は{md(PENSION_DEC_PAY)}です。",
                "精算で返す金額が出る場合は、原則として返されます。振り込まれた金額に分からないところがあれば、年金事務所に聞きましょう。",
                "年金生活者支援給付金を受け取っている人は、この12月の支払い(10月分と11月分)から金額が変わることがあります。令和7年分の所得をもとに支給を見直し、金額が変わる人と対象から外れる人には、12月7日に通知書を送ることになっています。通知書をなくしたときは、年金事務所に再発行を申し込めます。",
                "扶養控除などの対象になる親族の所得の条件は、62万円に上がりました。令和8年分でこの条件を新しく満たした親族の控除を受ける場合は、原則として確定申告が必要です。"],
             "html": para_html("申告の期間は", a("/kakutei-shinkoku/", "確定申告はいつまで"), "にまとめています。")},
            {"h2": "年内に済ませる理由がある手続き", "paras": [
                "ふるさと納税と医療費は、1月1日をまたぐと翌年分になります。同じ寄附や支払いでも、年をまたいだだけで申告する年が変わります。",
                f"銀行の窓口は、12月31日から1月3日が休日と法令で決まっています。現金の準備やお年玉の新札は、{md(d(2026, 12, 30))}までに済ませます。",
                f"2021年分の医療費控除などの還付申告を出し忘れている人は、{md(REFUND_R3_END)}が期限です。税務署の窓口は{md(CLOSED_FROM)}から休みなので、窓口に出すなら{md(d(2026, 12, 28))}までです。e-Taxは{ETAX_STOP_FROM.month}月{ETAX_STOP_FROM.day}日から{ETAX_YEAR_LAST_STOP.day}日まで休止する予定なので、e-Taxで送るなら{md(ETAX_LAST_DAY)}の24時までに済ませましょう。{ETAX_MAINT_NOTE}",
                f"税金を電子で納める人は、{md(ETAX_LAST_DAY)}の時間にも注意が必要です。17時15分から24時まで、受信通知などからインターネットバンキングに移って払う方式が使えない予定です。金融機関のインターネットバンキングにログインして、収納機関番号などを入力すれば、この時間も納められます。"]},
            {"h2": "12月からiDeCoの掛金の上限が上がる", "paras": [
                "iDeCo(個人型確定拠出年金)は、2026年12月から掛金の上限と加入できる年齢が変わります。自営業者などは、国民年金基金などと合わせた上限が月6万8,000円から7万5,000円になります。会社員と公務員は、企業年金などと合わせて月6万2,000円が上限です。企業年金のない会社員の場合は、月2万3,000円からの引き上げです。",
                "加入できる年齢の上限は、一定の要件を満たせば70歳未満までに広がります。掛金を変えるときの手続きと、新しい金額が引き落とされる月は、加入している金融機関の案内で確かめておきましょう。掛金の額を変えられるのは、12月分から翌年11月分までの間に1回です。"],
             "html": ideco_books()},
        ],
        [("/month/11/", "11月のやること"), ("/month/1/", "1月のやること"), ("/nengajo/", "年賀状はいつまでに出すか")],
        ["post_nenga", "egov_kyujitsu", "egov_ginko", "nta_2675", "nta_1120", "mhlw_ideco", "etax_hours", "nenkin_r8", "nenkin_hokenryo"],
        secondary=["年末 やること"],
    )


def m1() -> dict:
    cols = ["日付", f"{TODAY_MD}から", "内容", "詳しい記事"]
    rows = [
        [jp(REFUND_START), n_days(REFUND_START), "令和8年分の還付申告の期間が始まる日(期限は5年間。国の窓口は1月4日から)", row_link("還付申告", "/kakutei-shinkoku/kanpu/")],
        [jp(d(2027, 1, 3)), n_days(d(2027, 1, 3)), "年賀郵便の配達日(元日と1月3日)", row_link("年賀状", "/nengajo/")],
        [jp(PREMIUM_NOV_DUE), n_days(PREMIUM_NOV_DUE), "国民年金保険料の2026年11月分の納付期限(自分で納める人。12月31日は年末年始のため、期限は1月4日。ペイジーによる電子納付は1月1日から3日まで休止)", row_link("退職後の年金", "/life/taishoku/")],
        [jp(ONESTOP_CHANGE), n_days(ONESTOP_CHANGE), "ワンストップ特例の申請書の期限(この日の必着とする自治体の例。寄附先の案内で確かめる)", row_link("ワンストップ特例", "/furusato/one-stop/")],
        [jp(ONESTOP_CHANGE), n_days(ONESTOP_CHANGE), "ワンストップ特例の申請後に住所などが変わったときの変更届の期限(法律上の日。寄附先の案内も確かめる)", row_link("ワンストップ特例", "/furusato/one-stop/")],
        [jp(d(2027, 1, 13)), n_days(d(2027, 1, 13)), "22時〜翌朝6時は郵便のシステム保守。郵便局アプリ(全機能)、Webゆうびん・e内容証明、e発送サービスの送り状登録が使えない(時間は前後することがある)。使う予定は前もって済ませる", row_link("1月の予定", "/month/1/")],
        [jp(d(2027, 1, 15)), n_days(d(2027, 1, 15)), "22時〜翌朝6時は郵便のシステム保守。郵便追跡、配達の申込み、Web集荷、はこぽすへの再配達申込、郵便局アプリ、Webゆうびん・e内容証明などが使えない(時間は前後することがある)。急ぐ手続きは前もって", row_link("1月の予定", "/month/1/")],
        [jp(NENGA_SALE_END), n_days(NENGA_SALE_END), "年賀はがきの販売の最終日", row_link("年賀状", "/nengajo/")],
        [f"{jp(KYOTSU[0])}・{md(KYOTSU[1])}", n_days(KYOTSU[0]), "大学入学共通テストの本試験(令和9年度)", row_link("共通テストの日程", "/month/1/")],
        [f"{jp(KYOTSU_RETEST[0])}・{md(KYOTSU_RETEST[1])}", n_days(KYOTSU_RETEST[0]), "追・再試験", row_link("共通テストの日程", "/month/1/")],
    ]
    return _month(
        "/month/1/", "1月 やること 年始の手続きと期限(2027年版・曜日つき)", "1月のやること。ワンストップの変更届・還付申告・共通テストの日付",
        "1月 やること",
        "1月の手続きと日程を、日付と曜日つきで並べました。ワンストップ特例の変更届、還付申告の開始、年賀状の配達日、共通テストの本試験と追試験まで、まとめました。郵送の締切の注意もあります。",
        f"1月は{md(ONESTOP_CHANGE)}のワンストップ特例の変更届と、{md(KYOTSU[0])}の共通テストが主な日付です。還付申告の期間は{md(REFUND_START)}に始まります。",
        ["1月は新しい期限が少なく、年内に決めたことの後始末が中心の月です。",
         "役所の窓口が開くのは1月4日からです。窓口で出す書類は、年始の混み具合も見て日を決めます。"],
        {"caption": f"1月の項目(確認日 {checks.label(checks.checked_day('/month/1/'))})", "cols": cols, "num_cols": [1], "rows": rows},
        [
            {"h2": "還付申告の期間は1月1日に始まる", "html": para_html(
                f"給与から引かれた所得税が多すぎるときは、確定申告の期間を待たずに還付申告を出せます。令和8年分は、2027年1月1日から5年間です。国の窓口は1月3日まで休みです。e-Taxも1月1日から{ETAX_STOP_TO.day}日は休止する予定で、{ETAX_RESUME.month}月{ETAX_RESUME.day}日は8時30分から使えます。{{until:2027-01-04|令和8年分の作成コーナーは、1月4日(月)の午前8時30分ごろに公開される予定です。}}",
                "医療費控除や住宅ローン控除の人が、年が明けてすぐ出す例があります。詳しくは", a("/kakutei-shinkoku/kanpu/", "還付申告のしくみ"), "にまとめました。")},
            {"h2": "年始の窓口", "paras": [
                f"国の行政機関が開くのは{md(d(2027, 1, 4))}からです。年末年始の6日間が明けるため、窓口が混む日が続きます。ワンストップの申請書と変更届で目安になる{md(ONESTOP_CHANGE)}は、日曜日に当たります。普通郵便は土曜と日曜に配達されないため、郵送するなら{md(d(2027, 1, 8))}までに届くように出しておきましょう。"]},
            {"h2": "共通テストの日程の読み方", "paras": [
                f"令和9年度の本試験は{jp(KYOTSU[0])}と{md(KYOTSU[1])}の2日間です。追・再試験は{jp(KYOTSU_RETEST[0])}と{md(KYOTSU_RETEST[1])}です。本試験の1週間後に当たります。",
                "受験案内は紙の冊子を配布せず、大学入試センターのサイトで読む形です。出願は郵送ではできません。",
                "出願の期間はすでに終わっています。受験する人が今できるのは、受験案内を読み直して、当日の動き方を確かめることです。"]},
        ],
        [("/month/12/", "12月のやること"), ("/month/2/", "2月のやること"), ("/furusato/one-stop/", "ワンストップ特例の期限")],
        ["nta_2030", "soumu_onestop", "post_nenga", "dnc_r9", "etax_hours", "nenkin_hokenryo"],
        secondary=["1月 手続き"],
    )


def m2() -> dict:
    cols = ["日付", f"{TODAY_MD}から", "内容", "詳しい記事"]
    rows = [
        [jp(KAKUTEI_START), n_days(KAKUTEI_START), "確定申告の期間の初日(令和8年分。期間は令和9年2月16日から3月15日)", row_link("確定申告", "/kakutei-shinkoku/")],
        ["飛散の1週間前まで", "-", "毎年症状が出る人は、本格的な飛散開始の1週間前までに薬を準備して使い始める", row_link("花粉症", "/kafun/")],
    ]
    return _month(
        "/month/2/", "2月 やること 確定申告の開始と準備(2027年版・曜日つき)", "2月のやること。確定申告の開始日と医療費控除・花粉の準備",
        "2月 やること",
        "2月の手続きと準備を、日付と曜日つきで並べました。確定申告の開始日、期間の28日間の曜日の数え方、医療費控除の準備、花粉の飛散前の薬の準備まで、日付の順にまとめました。",
        f"2月は{jp(KAKUTEI_START)}に確定申告の期間が始まります。期限の{md(KAKUTEI_END)}まで{(KAKUTEI_END - KAKUTEI_START).days + 1}日間です。",
        ["2月の中心は確定申告の準備です。期間が始まる前に、源泉徴収票や控除の証明書を手元に集めておきます。",
         "確定申告の期間は、法律で翌年の2月16日から3月15日までが原則です。令和7年分は3月15日が日曜だったため、期限は3月16日(月)でした。"],
        {"caption": f"2月の項目(確認日 {checks.label(checks.checked_day('/month/2/'))})", "cols": cols, "num_cols": [1], "rows": rows},
        [
            {"h2": "期間の前と後で何が違うか", "paras": [
                "確定申告の申告と納付の期限は、どちらも原則として翌年3月15日です。申告書を出す日と、税金を納める日が、同じ期限になります。",
                f"還付申告は期間の外でも出せます。令和8年分は{jp(REFUND_START)}から、5年間です。給与が1か所で、医療費控除だけを受ける人は、{jp(KAKUTEI_START)}の前に出してもかまいません。",
                "申告義務がある人は、期間のうちに出します。副収入が20万円を超える会社員などが当たります。"]},
            {"h2": "28日間の曜日の数え方", "paras": [
                f"{jp(KAKUTEI_START)}から{jp(KAKUTEI_END)}までは{(KAKUTEI_END - KAKUTEI_START).days + 1}日間です。その間の土曜日と日曜日は合わせて{sum(1 for i in range((KAKUTEI_END - KAKUTEI_START).days + 1) if plus(KAKUTEI_START, i).weekday() >= 5)}日あります。",
                f"2月23日({wd(d(2027, 2, 23))})は天皇誕生日で祝日です。土日と祝日を除くと、平日は{sum(1 for i in range((KAKUTEI_END - KAKUTEI_START).days + 1) if plus(KAKUTEI_START, i).weekday() < 5) - 1}日です。税務署の窓口に行く日を考えるときは、この数字で考えます。",
                "e-Taxで出せば、窓口の開く日に関係なく出せます。窓口に行く人は、期間の最初の週と最後の週が混みやすいと考えて、日を選びます。"]},
            {"h2": "準備を始める順番", "html": para_html(
                "会社員は源泉徴収票、医療費は領収書と明細、ふるさと納税は寄附金受領証明書、保険料は控除証明書が材料です。",
                "準備の全体は", a("/kakutei-shinkoku/junbi/", "確定申告の準備"), "に、医療費の計算は", a("/iryouhi-koujo/", "医療費控除"), "にまとめました。",
                "会場で相談するなら事前の予約が要ります。予約の方法と期間は", a("/kakutei-shinkoku/", "確定申告の会場相談と期間"), "で確かめましょう。")},
            {"h2": "確定申告が要る人と要らない人", "html": para_html(
                "給与を1か所から受けている会社員は、年末調整で納税が済むのが原則です。副収入が20万円を超える人などは申告が要ります。",
                "自分が当てはまるかは", a("/kakutei-shinkoku/hitsuyo/", "確定申告が必要な会社員の条件"), "で確かめられます。")},
        ],
        [("/month/1/", "1月のやること"), ("/month/3/", "3月のやること"), ("/kakutei-shinkoku/", "確定申告はいつまで")],
        ["nta_2020", "nta_tokushu", "env_kafun"],
        secondary=["2月 手続き"],
    )


def m3() -> dict:
    move = d(2027, 3, 27)
    quit_next = d(2027, 4, 1)
    cols = ["日付", f"{TODAY_MD}から", "内容", "詳しい記事"]
    rows = [
        [jp(KAKUTEI_END), n_days(KAKUTEI_END), "確定申告と納税の期限(原則)。令和8年分は月曜日", row_link("確定申告", "/kakutei-shinkoku/")],
        [jp(d(2027, 3, 31)), n_days(d(2027, 3, 31)), "年度末。3月末で退職する人の退職日になりやすい日", row_link("退職の手続き", "/life/taishoku/")],
        [jp(quit_next), n_days(quit_next), "退職日の翌日。国民年金の14日と任意継続の20日は、この日から数える", row_link("退職の手続き", "/life/taishoku/")],
    ]
    return _month(
        "/month/3/", "3月 やること 申告期限と引越し・退職の手続き(2027年版)", "3月のやること。確定申告の期限と、引越し・退職の期限の数え方",
        "3月 やること",
        "3月の手続きと期限を、日付と曜日つきで並べました。確定申告の期限、3月末の引越しと退職で起きる14日・20日の数え方、退職日別の最終日の表まで、日付の順にまとめました。",
        f"3月の期限は、{jp(KAKUTEI_END)}の確定申告が最大です。3月末の引越しと退職は、翌月に14日や20日の期限が来ます。",
        ["3月は、確定申告の期限と、年度替わりの引越し・退職が重なります。",
         "引越しと退職の手続きは、起点の日から数えます。3月末に動いた人の期限は、4月の中旬に来ます。"],
        {"caption": f"3月の項目(確認日 {checks.label(checks.checked_day('/month/3/'))})", "cols": cols, "num_cols": [1], "rows": rows},
        [
            {"h2": "確定申告の相談は早めに予約する", "html": para_html(
                "期限が近づくほど確定申告会場は混みます。会場で相談するなら、LINEのオンライン事前予約を先に取りましょう。申告書を出すだけなら予約はいりません。",
                "詳しくは", a("/kakutei-shinkoku/", "確定申告の会場相談と期間"), "にまとめました。")},
            {"h2": "3月27日に引越した場合の数え方", "html": para_html(
                f"引越し日を{jp(move)}とすると、新住所での転入届は{jp(last_day_exclusive_date(move, 14))}までです。",
                "初日を数えない数え方での最終日です。窓口が閉まる土日にかかるときは、その前の開庁日までに出すと確実です。",
                "詳しくは", a("/moving/tenshutsu/", "転出届と転入届の期限"), "にあります。")},
            {"h2": "退職日別の最終日", "paras": [
                "退職日が月の途中でも末でも、起点は退職日の翌日です。次の3つの退職日で、どちらの数え方でも間に合う日を並べました。"],
             "table": {"caption": "退職日と、国民年金(14日)・任意継続(20日)の間に合う日", "cols": ["退職日", "起点(翌日)", "国民年金(14日)", "任意継続(20日)"], "rows": [
                 [jp(q), jp(plus(q, 1)), jp(plus(q, 14)), jp(plus(q, 20))] for q in (d(2027, 3, 15), d(2027, 3, 25), d(2027, 3, 31))],
                 "note": f"任意継続の欄の{md(plus(d(2027, 3, 15), 20))}は休日です。協会けんぽの場合は、20日目が土日・祝日なら翌営業日まで出せます。"}},
            {"h2": "3月31日に退職した場合の数え方", "html": para_html(
                f"退職日が{jp(d(2027, 3, 31))}なら、資格を失う日は翌日の{jp(quit_next)}です。国民年金の加入手続きは、この日から14日以内です。",
                f"初日を数えない場合の最終日は{jp(last_day_exclusive_date(quit_next, 14))}、初日を数える場合は{jp(last_day_exclusive_date(quit_next, 13))}です。",
                "どちらの数え方でも間に合うのは、早いほうの日付です。詳しくは", a("/life/taishoku/", "退職したときの手続き"), "に詳しくあります。")},
        ],
        [("/month/2/", "2月のやること"), ("/moving/", "引越しの手続き一覧"), ("/kakutei-shinkoku/", "確定申告はいつまで")],
        ["nta_2020", "egov_juki", "egov_minpo", "nenkin_kanyu", "egov_kenpo"],
        secondary=["3月 手続き"],
    )


def last_day_exclusive_date(x, n):
    return plus(x, n)


def life() -> dict:
    rows = [
        [row_link("引越し", "/moving/"), "転入をした日から14日以内(転入届)", "転入先の市区町村", row_link("引越しの手続き一覧", "/moving/")],
        [row_link("子どもが生まれた", "/life/birth/"), "出生の日から14日以内(出生届)", "市区町村", row_link("出生届と児童手当", "/life/birth/")],
        [row_link("会社を辞める", "/life/taishoku/"), "退職日の翌日から14日以内(国民年金)ほか", "市区町村・年金事務所・健康保険の保険者", row_link("退職の手続き", "/life/taishoku/")],
        [row_link("結婚する", "/life/kekkon/"), "届出をした日から効力が生じる", "市区町村", row_link("結婚の手続き", "/life/kekkon/")],
        [row_link("家族が亡くなった", "/life/shibo/"), "死亡の事実を知った日から7日以内(死亡届)", "市区町村", row_link("死亡後の手続きの期限", "/life/shibo/")],
        [row_link("介護が必要になった", "/life/kaigo/"), "申請の日から30日以内に処分(認定)", "市区町村の窓口", row_link("介護保険の申請", "/life/kaigo/")],
    ]
    return page(
        "/life/", "hub", "/",
        "人生の節目の手続き 期限と提出先の一覧(引越し・出生・退職・死亡・介護)",
        "人生の節目の手続き。引越し・出生・退職・結婚・死亡・介護の期限と提出先",
        "人生の節目の手続き", 1,
        "引越し、出生、退職、結婚、死亡、介護の始まりで必要な手続きを、期限と提出先つきで一覧にしました。数え方の違う期限は、起点の日から計算して示します。迷ったときに、最初に開くページです。",
        "節目の手続きの多くは、起点の日から14日以内です。死亡届は7日以内、介護保険の認定は申請から30日以内に処分と、出来事で日数が違います。",
        [
            {"h2": "出来事と最初の期限", "paras": [
                "人生の節目の手続きは、月でなく起点の日から数えます。起点は、引越しなら転入した日、出生なら生まれた日、死亡なら知った日です。",
                "最初に来る期限だけを表にしました。この先の手続きは、各ページに続きがあります。"],
             "table": {"caption": "出来事ごとの最初の期限", "cols": ["出来事", "最初の期限", "出す先", "ページ"], "rows": rows}},
            {"h2": "日数の数え方は法律によって違う", "paras": [
                "戸籍の届出は、届出期間を「事件が起きた日から」数えると決まっています。出生届の14日は、生まれた日を1日目に数えます。",
                "住民票の「転入をした日から14日」には同じ決まりがありません。この場合は民法の原則で、初日を数えません。",
                "同じ14日でも、出生届と転入届では最終日が1日ずれます。このサイトは、どちらの数え方でも間に合う日を明示します。"]},
            {"h2": "助言はしません", "paras": [
                "個々の事情(再婚、転勤、外国籍の家族、事故死、災害など)で手続きは変わります。ここに書くのは法律の原則と、一般的な手順です。",
                "迷ったときは、市区町村の窓口にある案内を確かめておきましょう。"]},
        ],
        [("/moving/", "引越しの手続き一覧"), ("/month/", "月別のやること"), ("/method/", "確認のしかた")],
        ["egov_koseki", "egov_juki", "egov_minpo", "nenkin_kanyu", "egov_kaigo"],
    )


def pages() -> list[dict]:
    return [home(), month_index(), m11(), m12(), m1(), m2(), m3(), life()]
