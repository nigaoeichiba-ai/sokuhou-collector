#!/usr/bin/env python3
"""2026-12-04: Rakuten Super SALE (December) - the official page (read by the desk 12/4 14:5x) matches the article: period 12/4 20:00 - 12/11 1:59,
1,000 yen per shop, up to 10x, 7,000-point cap, grant about 1/15, expiry 2/28.  Only the lead's check date and the 'tonight' wording change.  Safe to run twice."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_deadline_20261202 as b
b.TODAY = "2026-12-04"
b.edit("trend-rakuten-supersale-2026-12", [
    ("楽天市場の「楽天スーパーSALE」は、12月4日（金）の夜8時から12月11日（金）の午前1時59分まで（2026年11月29日確認）。エントリーは受付中なので、先にボタンを押して、買う物のメモを作っておきましょう。",
     "楽天市場の「楽天スーパーSALE」は、今夜12月4日（金）の夜8時から12月11日（金）の午前1時59分まで（2026年12月4日確認）。エントリーは受付中です。開幕前に、先にボタンを押して、買う物のメモを作っておきましょう。"),
], {"data_basis": "2026年12月4日現在",
    "todo": {"deadline": "2026-12-11", "badge": "今夜8時から", "title": "楽天スーパーSALEは今夜8時から",
             "text": "先にエントリーして、買う物を店ごとに書き出しましょう。終了は12月11日午前1時59分。買いまわりの上乗せ上限は7,000ポイントです。"}})
