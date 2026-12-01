"""Is each A8 / AccessTrade / ValueCommerce ad on a page the obtained code, character for character?  (owner 2026-12-01: the code is published as it was given -
nothing added, removed, reordered or reworded.)  data/ad_code_hashes.json holds, for each obtained original, only its length, the place of its first trace and its
SHA-256: no code and no address.  A new original is added there when it has been obtained from the programme's own tool (entry_of()).

Not judged here (the owner's answer is awaited): Rakuten, Amazon and Yahoo! links put together by a formula - for ValueCommerce, the links of the site's Yahoo! ad
(YAHOO_PIDS) and the MyLinks that lead to a yahoo.co.jp page."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

REGISTER = Path(__file__).resolve().parents[1] / "data" / "ad_code_hashes.json"
TRACE = re.compile(r"px\.a8\.net|www\d*\.a8\.net/0\.gif|h\.accesstrade\.net/sp/|(?:ck|ad)\.jp\.ap\.valuecommerce\.com/servlet/")
# ValueCommerce ads of the Yahoo! mall that the sites build links from (kaidoki, trend, moneyinfo, yorokobu)
YAHOO_PIDS = {"892746613", "892755274", "892757587"}
# A ValueCommerce ad whose ad space has no registered original is held as it is until the desk says otherwise (2026-12-01): not judged yet.  One that has an original is judged.
HELD = ("valuecommerce.com/",)
_YAHOO_TARGET = re.compile(r"vc_url=https?(?:%3A|:)(?:%2F|/){2}(?:[a-z0-9-]+(?:\.|%2E))*yahoo(?:\.|%2E)co(?:\.|%2E)jp", re.I)


def entry_of(code: str, ident: str, advertiser: str = "") -> dict:
    m = TRACE.search(code)
    if not m:
        raise ValueError(f"{ident}: no ad trace in the code")
    row = {"id": ident, "advertiser": advertiser, "len": len(code), "lead": m.start(), "sha256": hashlib.sha256(code.encode("utf-8")).hexdigest()}
    space = _space(code)
    if space:
        row["space_sha256"] = space
    return row


def _space(text: str) -> str:
    """The hash of the ValueCommerce ad space (sid and pid) of an address; "" for another programme."""
    m = re.search(r"valuecommerce\.com/servlet/\w+\?sid=(\d+)&(?:amp;)?pid=(\d+)", text)
    return hashlib.sha256((m.group(1) + ":" + m.group(2)).encode()).hexdigest() if m else ""


def load(path: Path | None = None) -> list[dict]:
    return json.loads((path or REGISTER).read_text(encoding="utf-8"))["originals"]


def _address(text: str, pos: int) -> str:
    """The whole address a trace sits in (up to the closing quote)."""
    start = max(text.rfind(q, 0, pos) for q in "\"'")
    ends = [i for i in (text.find(q, pos) for q in "\"'<> ") if i >= 0]
    return text[start + 1: min(ends) if ends else len(text)].replace("&amp;", "&")


def yahoo_formula(address: str, yahoo_pids: set[str] = YAHOO_PIDS) -> bool:
    if "valuecommerce.com/servlet/" not in address:
        return False
    pid = re.search(r"[?&]pid=(\d+)", address)
    return bool(_YAHOO_TARGET.search(address)) or bool(pid and pid.group(1) in yahoo_pids)


def problems(html: str, originals: list[dict] | None = None, yahoo_pids: set[str] = YAHOO_PIDS, held: tuple[str, ...] | None = None) -> list[str]:
    """The ad addresses of a page that are not inside a verbatim copy of an obtained original (an empty list: all are)."""
    rows = load() if originals is None else originals
    held = HELD if held is None else held
    text = html.replace("\r\n", "\n")
    spans: list[tuple[int, int]] = []
    out: list[str] = []
    for m in TRACE.finditer(text):
        pos = m.start()
        if any(a <= pos < b for a, b in spans):
            continue
        for r in rows:
            start = pos - r["lead"]
            if start >= 0 and start + r["len"] <= len(text) and hashlib.sha256(text[start:start + r["len"]].encode("utf-8")).hexdigest() == r["sha256"]:
                spans.append((start, start + r["len"]))
                break
        else:
            address = _address(text, pos)
            waiting = any(h in address for h in held) and _space(address) not in {r.get("space_sha256") for r in rows}
            if not (yahoo_formula(address, yahoo_pids) or waiting):
                out.append(re.sub(r"(a8mat=|rk=)[0-9A-Za-z+]+", r"\1...", address)[:80])
    return out


def has_original(advertiser: str, originals: list[dict] | None = None, site: str | None = None) -> bool:
    """Is there an obtained code of this advertiser (for this site: an original made for one site's medium says so in "sites")?"""
    return any(r.get("advertiser") == advertiser and (not site or site in r.get("sites", [site])) for r in (load() if originals is None else originals))
