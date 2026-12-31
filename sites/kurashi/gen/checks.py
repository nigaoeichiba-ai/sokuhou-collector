"""The ledger of what was checked, and on which day: the check day of a page and the log of the fetches are data here, not typed into the pages.

CHECKED_ON   the pages whose facts (dates, numbers) were checked again against the primary or two secondary sources on a day. The page shows the newest day
             it is listed under ("2026年11月15日確認"). The day of the content change (data_basis is not the update day) is not touched by this.
FETCH_LOG    every source that was asked on a day and what came back, read from the private folder (never typed here). A failed fetch is never a "no change":
             tests/test_kurashi_site.py warns about the failed ones that no later "ok" covers, and the daily routine starts with them.
Only things that were really read go in. A page that was not looked at keeps its older day.
"""
from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

FIRST = "2026-11-03"

# the day the filing period of the 令和8年分 return was confirmed after the special page for that year was published (the pages say so with this day)
TOKUSHU_SEEN = "2026-12-01"

# day -> the pages whose dates were compared with the sources that day
CHECKED_ON = {
    "2027-01-01": [
        "/nengajo/", "/month/1/", "/kakutei-shinkoku/kanpu/",
    ],
    "2026-12-21": [
        "/nenmatsu-chosei/",
    ],
    "2026-12-14": [
        "/month/12/",
    ],
    "2026-12-13": [
        "/month/12/", "/kakutei-shinkoku/kanpu/",
    ],
    "2026-12-12": [
        "/nengajo/",
    ],
    "2026-12-11": [
        "/nengajo/",
    ],
    "2026-12-10": [
        "/nengajo/",
    ],
    "2026-12-09": [
        "/nengajo/", "/nenmatsu-chosei/", "/furusato/deadline/", "/month/12/",
        "/life/birth/", "/life/taishoku/",
    ],
    "2026-12-08": [
        "/life/taishoku/", "/life/birth/",
        "/moving/", "/moving/tenshutsu/",
        "/nengajo/",
        "/month/12/",
    ],
    "2026-12-01": [
        "/kakutei-shinkoku/",
        "/nenmatsu-chosei/",
        "/nengajo/",
        "/moving/", "/moving/tenshutsu/",
        "/life/birth/", "/life/kekkon/",
        "/month/12/",
        "/kakutei-shinkoku/kanpu/",
    ],
    "2026-11-30": [
        "/nengajo/",
        "/moving/", "/moving/tenshutsu/",
        "/life/birth/", "/life/kekkon/",
        "/kakutei-shinkoku/kanpu/",
        "/nenmatsu-chosei/",
    ],
    "2026-11-29": [
        "/nenmatsu-chosei/",
        "/kakutei-shinkoku/kanpu/",
        "/nengajo/",
        "/moving/", "/moving/tenshutsu/",
        "/life/birth/",
    ],
    "2026-11-28": [
        "/furusato/one-stop/",
        "/month/12/",
        "/month/1/",
        "/nenmatsu-chosei/",
        "/kakutei-shinkoku/kanpu/",
        "/nengajo/",
        "/moving/", "/moving/tenshutsu/",
        "/life/birth/", "/life/kekkon/",
    ],
    "2026-11-27": [
        "/nenmatsu-chosei/",
        "/nengajo/",
        "/furusato/deadline/", "/furusato/one-stop/",
        "/moving/", "/moving/tenshutsu/",
        "/life/birth/", "/life/kekkon/",
    ],
    "2026-11-26": [
        "/kakutei-shinkoku/kanpu/",
        "/nenmatsu-chosei/",
        "/nengajo/",
        "/furusato/deadline/", "/furusato/one-stop/",
        "/moving/", "/moving/tenshutsu/",
        "/life/birth/", "/life/kekkon/",
    ],
    "2026-11-25": [
        "/life/kekkon/",
        "/life/taishoku/",
        "/life/kaigo/",
        "/nenmatsu-chosei/",
        "/nengajo/",
        "/furusato/deadline/", "/furusato/one-stop/",
        "/moving/", "/moving/tenshutsu/",
        "/life/birth/",
    ],
    "2026-11-24": [
        "/nengajo/",
        "/nenmatsu-chosei/",
    ],
    "2026-11-23": [
        "/nenmatsu-chosei/",
        "/furusato/deadline/", "/furusato/one-stop/",
        "/nengajo/",
    ],
    "2026-11-22": [
        "/nenmatsu-chosei/",
        "/moving/", "/moving/tenshutsu/",
        "/life/birth/",
    ],
    "2026-11-21": [
        "/furusato/deadline/",
    ],
    "2026-11-20": [
        "/nengajo/",
        "/furusato/deadline/",
    ],
    "2026-11-16": [
        "/nengajo/",
        "/nenmatsu-chosei/",
        "/moving/", "/moving/tenshutsu/",
    ],
    "2026-11-15": [
        "/", "/month/", "/month/11/", "/month/12/", "/month/1/", "/month/2/", "/month/3/",
        "/nengajo/", "/nenmatsu-nenshi/", "/nenmatsu-chosei/",
        "/furusato/deadline/", "/furusato/one-stop/",
        "/kakutei-shinkoku/", "/kakutei-shinkoku/junbi/", "/kakutei-shinkoku/kanpu/", "/kakutei-shinkoku/furusato/",
    ],
}

# The log of the fetches (what was asked on a day and what came back) is NOT in this public repository (owner 2026-12-01, D41). It is a JSON list of
# [day, what, how, result, note] in the private folder beside the work folder, outside git. Where that folder does not exist (CI), the log is empty.
def private_dir() -> Path:
    v = os.environ.get("KURASHI_PRIVATE")
    return Path(v) if v else Path(__file__).resolve().parents[4] / "sokuhou-sites" / "private" / "kurashi"


def load_fetch_log(folder: Path | None = None) -> list[tuple]:
    f = (folder or private_dir()) / "fetch_log.json"
    if not f.is_file():
        return []
    return [tuple(r) for r in json.loads(f.read_text(encoding="utf-8"))]


FETCH_LOG = load_fetch_log()


def checked_day(path: str) -> str:
    """ISO day this page was last checked (FIRST when it was never checked again)."""
    days = [day for day, paths in CHECKED_ON.items() if path in paths]
    return max(days) if days else FIRST


def label(iso: str) -> str:
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{y}年{m}月{d}日"


def open_failures() -> list[tuple]:
    """failed fetches that no later 'ok' for the same source covers"""
    out = []
    for i, (day, what, how, res, note) in enumerate(FETCH_LOG):
        if res == "failed" and not any(r == "ok" and w == what and dd >= day for dd, w, _h, r, _n in FETCH_LOG[i + 1:]):
            out.append((day, what, how, note))
    return out


def stale_failures(min_days: int = 3) -> list[tuple]:
    """sources that failed on min_days or more different days and were never read ('ok') since: they are not 'no change', the routine has to find another way"""
    out = []
    for what in dict.fromkeys(w for _d, w, _h, _r, _n in FETCH_LOG):
        rows = sorted((d, r) for d, w, _h, r, _n in FETCH_LOG if w == what)
        last_ok = max((d for d, r in rows if r == "ok"), default="")
        days = sorted({d for d, r in rows if r == "failed" and d > last_ok})
        if len(days) >= min_days:
            out.append((what, days))
    return out


def latest_day() -> date:
    return date.fromisoformat(max(CHECKED_ON))
