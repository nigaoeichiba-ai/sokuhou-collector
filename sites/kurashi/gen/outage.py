"""A temporary notice: the websites of the National Tax Agency are stopped (seen 2026-12-10 on the agency's own notice page).

REMOVE when the sites are back: set SEEN = None, run `python -m sites.kurashi.gen`, publish. The daily routine looks at https://www.nta.go.jp/ first
while SEEN is set (the failed fetch stays open in the private fetch log until then).
"""
from __future__ import annotations

SEEN = None  # the sites are back: restarted 2026-12-12 around 19:00 (the agency's own notice, read 2026-12-13)
PAGES = ("/nenmatsu-chosei/", "/month/12/", "/kakutei-shinkoku/junbi/", "/kakutei-shinkoku/kanpu/")
EXTRA = {"/nenmatsu-chosei/": "年末調整の用紙は、勤務先から配られたものを使いましょう。"}


def add(page: dict) -> None:
    """put the notice right after the first section of the pages that send a reader to the agency's site"""
    if not SEEN or page["path"] not in PAGES:
        return
    page["sections"].insert(1, {
        "h2": f"国税庁のホームページは一時停止中です({SEEN}確認)",
        "paras": [
            f"2026年12月9日から、国税庁のホームページとe-Taxのホームページが停止しています。不審な通信が見つかったため、機器のメンテナンスをしていると案内されています。{SEEN}の時点で、再開の日は示されていません。",
            "停止中も、e-Taxを利用できる時間内なら、ログイン、申告書や申請書の送信、確定申告書等作成コーナーの利用ができます。ただし、12月12日(土)午前0時から12月14日(月)午前8時30分までは、定期メンテナンスのためe-Taxを利用できません。",
            EXTRA.get(page["path"], "") + "制度の説明や様式をインターネットで調べる予定だった人は、再開を待ちましょう。急ぐときは、税務署に聞けます。",
        ],
    })
