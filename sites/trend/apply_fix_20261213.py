#!/usr/bin/env python3
"""2026-12-13: (1) Kanji of the Year: the result time (12/14 about 14:30, site and X) and the closed area at the temple,
both read on the organizer's page 12/13.  (2) Yahoo! Flea Market Yamato shipping: Compact +10 yen written in the text
(official notice and its price table read 12/13).  (3) Common Test page: the on-screen mention of the source document is
removed (D26).  Safe to run twice."""
import apply_deadline_20261202 as b
import apply_deadline_20261211 as p11

b.TODAY = p11.b.TODAY = "2026-12-13"
BASIS = "2026年12月13日現在"


def kanji():
    lead = "今年の漢字2026は、12月14日（月）の14時から京都の清水寺で発表され、結果は14時30分ごろに主催団体の公式サイトと公式Xで出ます。"
    b.edit("trend-kotoshi-no-kanji-2026", [
        ("今年の漢字2026は、12月14日（月）に京都の清水寺で発表されます。Webの応募は12月9日の18時で締め切られました。はがきの必着日（12月4日）も過ぎています。ここからは、発表を待つ楽しみ方と展示の予定を確かめましょう。",
         lead + "Webの応募は12月9日の18時で締め切られ、はがきの必着日（12月4日）も過ぎています。ここからは、当日の追い方と展示の予定を確かめましょう。"),
        ("<li>発表の時刻は、確認した案内には載っていません。</li>", "<li>結果は14日の14時30分ごろ、公式サイトと公式Xで出ます。</li>"),
        ("12月11日から数えると、発表まで3日です（当サイトの計算）。", "発表は月曜の午後。昼休みのあとに画面を開くと間に合います。"),
        ("清水寺で字を書く場面は、現地では見学できません。安全のため、発表の場所は関係者以外の立ち入りが制限されます。ネット中継を行う場合もあると案内されていますが、2026年に実施するかは公式のX（旧Twitter）で確認してください。",
         "清水寺で字を書く場面は、現地では見学できません。当日は12時30分ごろから15時30分ごろまで奥の院への入場が規制されます。結果は14時30分ごろ、公式サイトと公式X（旧Twitter）で確かめましょう。"),
        ("<li><strong>14日を予定表に入れる。</strong> 発表の時刻は前日までに公式の発信でチェックします。</li>",
         "<li><strong>14日の14時30分を予定表に入れる。</strong> 公式サイトか公式Xを開く時間です。</li>"),
    ], {"answer": lead, "top_lead": lead, "data_basis": BASIS,
        "description": lead + "展示の日程と、過去の漢字もまとめています。"})


    p11.exact("trend-kotoshi-no-kanji-2026", {"清水寺で発表": "14時から清水寺で発表（結果の公開は14時30分ごろ）"})


def yahoofuri():
    # exact whole-phrase edits with the preceding text, so a second run changes nothing
    s = "trend-yahoofuri-otegaru-yamato-2026"
    b.edit(s, [
        ("変わります。80〜160サイズは30円、", "変わります。宅急便コンパクトは10円、80〜160サイズは30円、"),
        ("据え置き。80〜160サイズは+30円、", "据え置き。コンパクトは+10円、80〜160サイズは+30円、"),
    ], {"data_basis": BASIS})


def kyotsu():
    b.edit("trend-kyotsu-test-2027-jukenhyo", [
        ("試験の時間は、公式の「受験上の注意」にもとづきます。遅刻は、", "遅刻は、"),
    ], {"credit": "公式の発表をはじめとする情報をもとにしています（2026年12月4日確認）"})


if __name__ == "__main__":
    kanji()
    yahoofuri()
    kyotsu()
