#!/usr/bin/env python3
"""2026-12-04: Individual-investor JGB - December offering dates read on the MOF page by the desk (12/7-12/30, issue 1/15; next 1/7-1/29).
No rate is written (the confirmed rate was not read). Safe to run twice."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_deadline_20261202 as b
b.TODAY = "2026-12-04"
SLUG = "trend-kojinmuke-kokusai-1111"
ADD = "次の12月募集分は、財務省の案内で、募集期間が12月7日（月）から30日（水）まで、発行日は2027年1月15日（金）です（2026年12月4日確認）。その次の募集は1月7日から29日までと案内されています。12月募集分の適用利率は、この記事の確認時点では読めていないので、数字は載せていません。曜日はこちらで計算しました。"
path, d = b.load(SLUG)
before = b.json.dumps(d, ensure_ascii=False)
done = False
for sec in d["sections"]:
    if sec.get("h2") == "次の募集分はどう比べる？":
        if ADD not in sec.get("paras", []):
            sec.setdefault("paras", []).insert(0, ADD)
        done = True
assert done
d["data_basis"] = "2026年12月4日現在"
b.save(path, d, before)
