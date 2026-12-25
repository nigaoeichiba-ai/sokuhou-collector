"""A temporary notice: some applications in Mynaportal are stopped after an unauthorized access (from 2026-12-19, seen on Mynaportal's own notice page).

REMOVE when they are back: restore the two sentences in ../guides/moving.json (the 転出届 note and the first section), set SEEN = None, run `python -m sites.kurashi.gen`, publish. While SEEN is set, the daily routine looks at
https://myna.go.jp/html/info/index.html first and moves SEEN to the day it read the page.
"""
from __future__ import annotations

from . import checks
from .common import a, para_html

SEEN = "2026-12-25"  # the day the notice page was last read (stopped, no date for the restart)
PAGES = ("/", "/moving/", "/moving/tenshutsu/", "/nenmatsu-nenshi/")

STOPPED = "12月19日に、マイナポータルの引越しの申請が停止しました。転出届のオンライン提出と、転入・転居の来庁予定の連絡は利用できません。復旧の時期は未定です。"
BY_MAIL = "急ぐ場合は、市区町村の窓口で手続きしてください。転出届は郵送で出す方法もあるので、市区町村の案内で確認してください。"
ROW_NAME = "マイナポータル(電子申請)"
ROW = [ROW_NAME,
       "12月19日から一部の機能が停止中。引越しの申請、手続き・電子申請、公金受取口座の登録・変更、パスポートや年金の申請などが使えない。復旧の時期は未定",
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
            "停止中は、送った申請が「やること」に表示されないか、「処理中」と表示される場合があります。自治体によっては、12月18日午後5時頃以降の申請は、申請が完了していても内容を確認できません。その間に送った人は、市区町村に問い合わせてください。"]})
    elif path == "/moving/":
        page["sections"].insert(0, {"h2": heading(), "html": para_html(
            STOPPED + BY_MAIL + "引っ越しの前の手続きは、", a("/moving/tenshutsu/", "転出届の期限と出し方"), "で確かめられます。")})
    elif path == "/":
        page["sections"].insert(1, {"h2": heading(), "html": para_html(
            "マイナポータルの引越しなどの申請が停止しています。急ぐ手続きは窓口などから申請してください。引っ越し前の確認には、",
            a("/moving/tenshutsu/", "転出届の出し方と停止中の注意"), "を使えます。")})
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
