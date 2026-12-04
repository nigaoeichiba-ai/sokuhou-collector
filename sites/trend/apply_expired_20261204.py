#!/usr/bin/env python3
"""2026-12-04: pages whose date has passed get a dated note right under the lead and a todo that is still true; nothing new is claimed.
Billie/Pokemon/Shodo/Logos (12/3 passed), VIVANT todo (12/2 passed), Christmas-cake early-bird (12/1 passed). Safe to run twice."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_deadline_20261202 as b
b.TODAY = "2026-12-04"
NOTES = {
 "trend-billie-disney-2026": ("公開日の12月4日（金）を迎えました。前売り券の販売は、公開前日の12月3日で終わっています（2026年12月4日確認）。これから観るなら、劇場の案内で当日の券の買い方を確認してください。",
    {"deadline": "2026-12-09", "badge": "公開中", "title": "ビリーは公開中。水曜割引の日を確かめる", "text": "前売り券の販売は12月3日で終わりました。観るなら、劇場の案内で当日の券と割引の日を確認しましょう。"}),
 "trend-pokemon-gosanke-nuigurumi": ("通販の受け付けは、12月3日の10時から始まっています。店頭は12月5日からです。在庫や再販の有無は、公式の案内で確認してください（2026年12月4日確認）。",
    {"deadline": "2026-12-05", "badge": "店頭は5日から", "title": "ポケモン御三家ぬいぐるみは店頭が12/5から", "text": "通販の受け付けは12月3日10時から始まっています。店頭は12月5日から。在庫は公式の案内で確認しましょう。"}),
 "trend-shodo-unesco-2026": ("決定の予定期間（12月1日から3日）は過ぎました。登録の結果は、公式の発表で確認してください。この記事では、2026年12月4日の時点で結果を確認できていません。",
    {"deadline": "2026-12-10", "badge": "結果は公式で", "title": "書道の登録の結果を公式で確かめる", "text": "決定の予定期間は12月3日までで過ぎました。結果は公式の発表で確認しましょう。"}),
 "trend-logos-fukubukuro-2027": ("販売開始の12月3日（木）は過ぎました。在庫や追加の販売は、公式の案内で確認してください（2026年12月4日確認）。この記事の中身の情報は、発売前の案内にもとづいています。",
    {"deadline": "2026-12-10", "badge": "販売中か公式で", "title": "ロゴス福袋2027は販売中か公式で確かめる", "text": "販売開始は12月3日でした。在庫や追加の販売は、公式の案内で確認しましょう。"}),
 "trend-xmas-cake-hayawari": ("早割の最終の締切だった12月1日は過ぎました。これから予約するなら、通常の予約の締切を、この記事の表で確認してください（2026年12月4日確認）。", None),
}
for slug, (note, todo) in NOTES.items():
    path, d = b.load(slug)
    before = b.json.dumps(d, ensure_ascii=False)
    S = d["sections"]
    if not any(note in "".join(s.get("paras", [])) for s in S):
        i = next(i for i, s in enumerate(S) if (s.get("paras") or s.get("html")) and 'class="eyecatch"' not in s.get("html", ""))
        S.insert(i + 1, {"paras": [note]})
    if todo:
        d["todo"] = todo
    b.save(path, d, before)
path, d = b.load("trend-vivant-eiga-2026")
before = b.json.dumps(d, ensure_ascii=False)
d["todo"] = {"deadline": "2026-12-24", "badge": "公開中", "title": "VIVANTは公開中。キャンペーンは12/24まで", "text": "公式のラストピースキャンペーンは12月24日まで。応募の規約は公式サイトで最後まで読みましょう。"}
b.save(path, d, before)
