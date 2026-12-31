"""A temporary notice: some applications in Mynaportal are stopped after an unauthorized access (from 2026-12-19, seen on Mynaportal's own notice page).

REMOVE when they are back: restore the two sentences in ../guides/moving.json (the 転出届 note and the first section), set SEEN = None (this also drops the lines added to the retirement and tax-return pages), run `python -m sites.kurashi.gen`, publish. While SEEN is set, the daily routine looks at
https://myna.go.jp/html/info/index.html first and moves SEEN to the day it read the page.
"""
from __future__ import annotations

from . import checks
from .common import a, para_html

SEEN = "2027-01-01"  # the day the notice page was last read (stopped, no date for the restart)
PAGES = ("/", "/moving/", "/moving/tenshutsu/", "/nenmatsu-nenshi/", "/life/taishoku/", "/kakutei-shinkoku/junbi/")

# the day aimed at for the restart and the possible leak were announced on 2026-12-25 (read 2026-12-27)
RESTART = "復旧は2027年1月のできるだけ早い時期を目指していますが、日付は決まっていません。"
LEAK = "申請データの一部が漏えいした可能性があります。関係機関を装う不審なメール・電話・SMSに注意し、身に覚えのないリンクや添付は開かず、パスワードや支払い情報は入力しないでください。"
RISHOKU = "マイナポータルでの離職票の受け取りも停止中です。急ぐ場合は、ハローワークの窓口で相談してください。"
STOPPED = "12月19日に、マイナポータルの引越しの申請が停止しました。転出届のオンライン提出と、転入・転居の来庁予定の連絡は利用できません。" + RESTART
BY_MAIL = "急ぐ場合は、市区町村の窓口で手続きしてください。転出届は郵送で出す方法もあるので、市区町村の案内で確認してください。"
# the whole of Mynaportal is down for maintenance over the new year (seen on the same notice page on 2026-12-26)
PLANNED = "{until:2027-01-04|マイナポータルは、12月29日(火)0時から1月4日(月)8時30分まで、システムメンテナンスで全般が利用できない予定です。メンテナンスの終了後も、一部の機能の停止が続く可能性があります。}"
NENKIN = "一部機能の停止中は、国民年金の加入(種別変更)の届出や保険料の免除申請などで、マイナポータルの電子申請が利用できません。窓口か郵送で手続きできます。"
TAX = "一部機能の停止の影響で、確定申告書等作成コーナーでは、日本年金機構が発行する「公的年金等の源泉徴収票」と「社会保険料(国民年金保険料)控除証明書」をマイナポータル連携で取り込めない状態です。該当する書類がある人は、手元に用意しておくと安心です。"
PENSION_SLIP = "{until:2027-01-23|令和8年分の公的年金等の源泉徴収票(はがき)は、2027年1月7日(木)から15日(金)にかけて順に発送されます。郵便事情を踏まえ、発送からお手元に届くまでの目安は8日程度です。マイナポータルがメンテナンスで停止し、源泉徴収票の電子データを送付できないため、電子送付を登録している方にも紙の源泉徴収票を郵送する予定です。}"
ROW_NAME = "マイナポータル(電子申請)"
ROW = [ROW_NAME,
       "{until:2027-01-04|12月29日(火)0時から1月4日(月)8時30分まではメンテナンスで全般が使えない予定。}12月19日から一部の機能が停止中。引越しの申請、手続き・電子申請、公金受取口座の登録・変更、パスポートや年金の申請などが、マイナポータルでは使えない。復旧は2027年1月のできるだけ早い時期が目標で、日付は未定",
       "急ぐ手続きは窓口などから申請する。市区町村の窓口は12月29日から1月3日が休みの自治体が多い。転出届は郵送の方法もある"]
OLD_PARA = "引っ越しの転出届は、マイナンバーカードがあればマイナポータルから出せます。"


def heading() -> str:
    return f"マイナポータルの一部機能が停止中です({checks.label(SEEN)}確認)"


def add(page: dict) -> None:
    """put the notice on the pages that send a reader to Mynaportal, and rewrite the lines that say it can be used"""
    path = page["path"]
    if not SEEN or path not in PAGES:
        return
    if path == "/moving/tenshutsu/":
        page["sections"].insert(0, {"h2": heading(), "paras": [
            STOPPED + "転出届は引っ越しの前に出す手続きです。" + BY_MAIL,
            "停止中は、送った申請が「やること」に表示されないか、「処理中」と表示される場合があります。自治体によっては、12月18日午後5時頃以降の申請は、申請が完了していても内容を確認できません。その間に送った人は、市区町村に問い合わせてください。", LEAK]})
    elif path == "/moving/":
        page["sections"].insert(0, {"h2": heading(), "html": para_html(
            STOPPED + BY_MAIL + "引っ越しの前の手続きは、", a("/moving/tenshutsu/", "転出届の期限と出し方"), "で確かめられます。" + PLANNED + LEAK)})
    elif path == "/":
        page["sections"].insert(1, {"h2": heading(), "html": para_html(
            "マイナポータルの引越しなどの申請が停止しています。急ぐ手続きは窓口などから申請してください。引っ越し前の確認には、",
            a("/moving/tenshutsu/", "転出届の出し方と停止中の注意"), "を使えます。" + PLANNED)})
    elif path == "/life/taishoku/":
        next(s for s in page["sections"] if s.get("h2") == "国民年金の手続き")["paras"].extend([NENKIN, RISHOKU])
    elif path == "/kakutei-shinkoku/junbi/":
        next(s for s in page["sections"] if s.get("h2") == "マイナポータル連携で入力を減らす")["paras"].extend([TAX, PENSION_SLIP])
    else:
        rows = [r for s in page["sections"] for r in (s.get("table") or {}).get("rows", [])]
        next(r for r in rows if r[0] == ROW_NAME)[:] = ROW
        for s in page["sections"]:
            paras = s.get("paras") or []
            for i, text in enumerate(paras):
                if text.startswith(OLD_PARA):
                    paras[i] = STOPPED + "転出届は郵送で出す方法もあります。窓口や郵送での手続き方法は、市区町村に確認してください。転入届は新しい住所の窓口に出すので、閉庁の間は動きません。"
                    return
        raise AssertionError("the paragraph about the online moving-out notice is gone: update sites/kurashi/gen/outage.py")
