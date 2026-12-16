#!/usr/bin/env python3
"""2026-12-17: the daily rewrite of one existing page with search impressions (D54-5): put the deadlines that are
still open first on /trend-xmas-cake-hayawari/.  Only the deadlines already on the page are used.  Safe to run twice."""
import glob
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, "content")
OLD_TITLE = "クリスマスケーキの予約締切は12月16日から本番！店ごとの期限を日付順に"
NEW_TITLE = "クリスマスケーキの予約は18日・19日・20日が最後！いまから間に合う店"
LEAD = "クリスマスケーキの予約でいま間に合うのは、ローソン店頭が18日18時、セブンが19日、ファミマの一部が20日午前9時までです。"

EDITS = [
    ('"updated": "2026-12-14"', '"updated": "2026-12-17"'),
    ('"top_lead": "クリスマスケーキの通常予約は、ローソンのアプリ予約が12月13日（日）で締め切られました。"', '"top_lead": "%s"' % LEAD),
    ('"answer": "クリスマスケーキの通常予約は、ローソンのアプリ予約が12月13日（日）で締め切られました。"', '"answer": "%s"' % LEAD),
    ('"description": "クリスマスケーキの通常予約は、ローソンのアプリ予約が12月13日（日）で締め切られました。ファミマは品により14日・16日・20日の午前9時、セブンは16日と19日、ローソン店頭は18日です。"',
     '"description": "クリスマスケーキの予約でいま間に合うのは、ローソンの店頭が12月18日18時、セブンイレブンの24日・25日受け取りが19日、ファミマの一部の品の24日・25日受け取りが20日午前9時までです。"'),
    ("クリスマスケーキの通常予約は、ローソンのアプリ予約が12月13日（日）で締め切られました。これから予約するなら、ファミマは品によって14日・16日・20日の午前9時、セブンイレブンは16日と19日、ローソンの店頭は18日18時が区切りです。まず受け取り日を決めてください。",
     "クリスマスケーキの予約でいま間に合う大きな区切りは3つです。ローソンの店頭は18日18時、セブンイレブンの24日・25日受け取りは19日、ファミマの一部の品の24日・25日受け取りは20日の午前9時まで。24日か25日に受け取れるかどうかで選べる店が変わるので、まず受け取り日を決めてください。"),
    ("<li>ローソンのアプリ予約は12月13日で締め切り。次の区切りはファミリーマートの一部の品で12月14日午前9時</li>",
     "<li>ローソンのアプリ予約は13日、ファミリーマートの多くの品は16日午前9時で締め切り。次の区切りはローソン店頭の12月18日18時</li>"),
    ('"12月11日から"', '"12月17日から"'),
    ('"あと3日"', '"終了"'),
    ('"あと5日"', '"終了（16日まで）"'),
    ('"あと7日"', '"あと1日"'),
    ('"あと8日"', '"あと2日"'),
    ('"あと9日"', '"あと3日"'),
    ('"12月16日（水）午前9時"', '"終了（12月16日午前9時）"'),
    ('"12月16日（水）"', '"終了（12月16日）"'),
    ('"12月14日（月）午前9時"', '"終了（12月14日午前9時）"'),
]

p = os.path.join(CONTENT, "trend-xmas-cake-hayawari.json")
s = open(p, encoding="utf-8").read()
for old, new in EDITS:
    if old in s:
        s = s.replace(old, new, 1)
    elif new not in s:
        print("NOT FOUND", old[:60])
open(p, "w", encoding="utf-8", newline="").write(s)

for f in glob.glob(os.path.join(CONTENT, "*.json")):
    t = open(f, encoding="utf-8").read()
    u = t.replace(OLD_TITLE, NEW_TITLE)
    if u != t:
        open(f, "w", encoding="utf-8", newline="").write(u)
        print("title", os.path.basename(f))
