#!/usr/bin/env python3
"""2026-12-04: M-1 2026 - the semi-final (12/3) is over; the official schedule page (read by the desk 12/4) gives the loser-revival
start 14:40 at EX THEATER ROPPONGI on 12/20; the final is on 12/20 on TV Asahi (start time not on that page; the 18:30 from the
12/1 check is kept as the broadcast plan).  The finalists were NOT read, so none is written.  Drops the stale semi-final viewing
sections.  Safe to run twice."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_deadline_20261202 as b
b.TODAY = "2026-12-04"
SLUG = "trend-m1-kessho-2026"
path, d = b.load(SLUG)
before = b.json.dumps(d, ensure_ascii=False)
S = d["sections"]
if S[1].get("paras", [""])[0].find("準決勝は12月3日（木）の午後4時開始") >= 0:
    S[1]["paras"] = ["今年の漫才日本一が決まる決勝は、2026年12月20日（日）午後6時30分から生放送です（2026年12月1日確認）。その前の関門、準決勝は12月3日（木）に終わりました。決勝の前には、同じ12月20日に敗者復活戦もあります。"]
    S[2]["html"] = ("<ul><li>敗者復活戦は12月20日（日）の午後2時40分から、東京のEX THEATER ROPPONGIで開かれます（公式の日程表、2026年12月4日確認）。</li>"
                    "<li>決勝は同じ12月20日（日）、テレビ朝日の生放送です。</li>"
                    "<li>決勝に進んだ組は、公式サイトの結果ページで確認してください。この記事では、公式で確認できた情報だけを載せています。</li></ul>")
    S[3]["paras"] = ["12月4日から数えて、決勝まで16日（計算）。録画の予約と夕飯の段取りは今から決められます。"]
    S[5]["table"]["rows"] = [["12月20日（日）", "午後2時40分", "敗者復活戦（EX THEATER ROPPONGI）"],
                             ["12月20日（日）", "午後6時30分", "決勝を生放送"]]
    S[20]["paras"] = ["敗者復活戦は東京のEX THEATER ROPPONGIが会場で、陣内智則さんと渋谷凪咲さんが進行します。決勝の前に行われる生放送で、始まる時刻は公式の日程表で午後2時40分とされています（12月4日確認）。出場する顔ぶれや、勝者の決め方、投票のやり方は、公式の案内ページで確認してください。"]
    S[21]["table"]["rows"][3] = ["開始時刻", "午後2時40分（公式の日程表）", "午後6時30分"]
    S[37]["paras"] = ["午後6時30分は決勝の開始です。敗者復活戦はそれより前の午後2時40分からなので、決勝の時刻にテレビをつけても最初からは見られません。"]
    S[42]["paras"] = ["12月4日の時点で、公式の日程表で確認できたのは進行役までです。審査員は発表を待ちましょう。"]
    S[46]["paras"] = ["準決勝へ戻る組を決める視聴者投票は、11月29日に締め切られました。次に参加の機会があるかどうかは、敗者復活戦の案内で確認を。"]
    S[48]["html"] = ("<ol><li><strong>12月20日の予定を空ける。</strong> 午後2時40分から敗者復活戦、午後6時30分から決勝です。</li>"
                     "<li><strong>録画機の空き容量を確認し、番組表が出たら予約する。</strong></li>"
                     "<li><strong>取り寄せを使うなら到着日を指定して注文する。</strong></li>"
                     "<li><strong>公式の案内ページを、当日の朝にもう一度見る。</strong> 時刻は変わることがあります。</li></ol>")
    # sections 7..17 are the semi-final viewing guide, the 31 pairs and the ticket tables: past
    d["sections"] = S[:7] + S[18:]
    d["title"] = d["h1"] = "M-1グランプリ2026決勝は12月20日の午後6時半！敗者復活戦は午後2時40分"
    d["description"] = "M-1グランプリ2026は、12月20日（日）の午後2時40分から敗者復活戦、午後6時30分から決勝の生放送です。録画と夕飯の段取りも整理しました。"
    d["top_lead"] = d["answer"] = "今年の漫才日本一が決まる決勝は、2026年12月20日（日）午後6時30分から生放送です。敗者復活戦は同じ日の午後2時40分から。"
    d["todo"] = {"deadline": "2026-12-20", "badge": "12/20は決勝", "title": "M-1決勝は12月20日、敗者復活戦は午後2時40分から",
                 "text": "録画の予約と夕飯の段取りを今から決めておきましょう。"}
    d["data_basis"] = "2026年12月4日現在"
b.save(path, d, before)
# (second pass, run by hand on 12/4: removed the 'live broadcast of the semi-final' and 'ticket resale' notes, now past)
