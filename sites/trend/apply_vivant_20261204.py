#!/usr/bin/env python3
"""2026-12-04: VIVANT film opened today - add a confirmed 'opening day' section from the official site (read by the desk 12/4).
Nothing about the admission bonus, running order or streaming is added (not read). Safe to run twice."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_deadline_20261202 as b
b.TODAY = "2026-12-04"
SLUG = "trend-vivant-eiga-2026"
path, d = b.load(SLUG)
before = b.json.dumps(d, ensure_ascii=False)
H2 = "12月4日、公開初日に公式で確認できたこと"
if not any(s.get("h2") == H2 for s in d["sections"]):
    new = [
        {"h2": H2},
        {"paras": ["VIVANT映画は、2026年12月4日（金）に公開が始まりました。公式サイトでは「NOW SHOWING」と表示されています（2026年12月4日確認）。主演は堺雅人さん、監督は福澤克雄さん。次の表は、公式サイトで確認できた内容です。"]},
        {"table": {"caption": "", "cols": ["項目", "公式サイトで確認できたこと"], "num_cols": [],
                   "rows": [["公開日", "2026年12月4日（金）"],
                            ["上映の種類", "IMAX上映あり。劇場は公式の「上映劇場」ページで確認"],
                            ["バリアフリー", "音声ガイドと日本語字幕に対応（HELLO! MOVIE方式）"],
                            ["公開記念キャンペーン", "「ラストピースキャンペーン」。11月27日（金）〜12月24日（木）。劇場のポスターの「ピース」を撮影し、公式Xをフォローして「#VIVANTラストピースキャンペーン」を付けて投稿すると、抽選で25名に賞品"]]}},
        {"paras": ["キャンペーンは、アカウントを公開設定にすることなど、応募の規約があります。応募する前に、公式サイトの規約を最後まで読んでください。入場者特典と上映時間、配信先は、この記事の確認時点では読めていないので、載せていません。"]},
    ]
    # right after the lead (section 1 is the first paragraph) so a reader sees the opening-day facts early
    d["sections"][2:2] = new
d["data_basis"] = "2026年12月4日現在"
b.save(path, d, before)
