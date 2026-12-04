#!/usr/bin/env python3
"""2026-12-04: One-stop special case deadline - a prefecture's official page (read by the desk 12/4) gives paper = Tue 2027-01-12 (must arrive),
online = Sun 2027-01-10 23:59.  The articles say '1月10日必着'; add the confirmed difference without removing the rest. Safe to run twice."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_deadline_20261202 as b
b.TODAY = "2026-12-04"
SLUG = "trend-furusato-nenmatsu-schedule-2026"
ADD = "2027年1月10日は日曜です。自治体の公式ページには、紙の申請書は1月12日（火）必着、オンラインは1月10日（日）の23時59分までと案内している例があります（2026年12月4日確認）。紙の期限は自治体ごとに違うことがあるので、寄附先の案内で必ず確認してください。曜日はこちらで計算しました。"
path, d = b.load(SLUG)
before = b.json.dumps(d, ensure_ascii=False)
done = False
for i, sec in enumerate(d["sections"]):
    if "ワンストップの期限は寄付の日とは別" in sec.get("html", ""):
        nxt = d["sections"][i + 1]
        if ADD not in nxt.get("paras", []):
            nxt.setdefault("paras", []).append(ADD)
        done = True
        break
assert done
b.save(path, d, before)
