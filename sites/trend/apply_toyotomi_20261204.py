#!/usr/bin/env python3
"""2026-12-04: Toyotomi Kyodai final episode time is now announced (NHK: 12/13 20:00-21:00, 15 min extended; ep.47 on 12/6).
Only the confirmed difference is applied. Safe to run twice."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_deadline_20261202 as b
b.TODAY = "2026-12-04"
b.edit("trend-toyotomi-saishukai-2026", [
    ("最終回の開始・終了時刻は、11月29日の時点で放送予定にまだ載っていません。",
     "最終回は、12月13日（日）の午後8時から9時までと案内されています（NHKの案内、2026年12月4日確認）。"),
], {"data_basis": "2026年12月4日現在"})
