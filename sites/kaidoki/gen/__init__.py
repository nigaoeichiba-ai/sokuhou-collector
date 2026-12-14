"""Writes sites/kaidoki/content/*.json and site.json from the sales in facts.py and the pages in pages_*.py, for today's date (JST).

    python -m sites.kaidoki.gen           (from sokuhou-collector/)  write
    python -m sites.kaidoki.gen --stale   read only: what has passed since the facts were read, and what is still unannounced
    python -m sites.kaidoki.gen --restore put back the files a killed run left rewritten
KAIDOKI_TODAY=2026-11-03 fixes the day (tests).
"""
from __future__ import annotations

import atexit
import base64
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

from .common import CHECKED, TODAY, d, ev_span

SITE = Path(__file__).resolve().parents[1]


def all_pages() -> list[dict]:
    from . import pages_amazon, pages_calc, pages_deadline, pages_kaden, pages_misc, pages_rakuten, pages_trust, pages_yahoo
    out = []
    for m in (pages_misc, pages_calc, pages_trust, pages_rakuten, pages_amazon, pages_kaden, pages_deadline, pages_yahoo):
        out += m.pages()
    from .extra import extra
    from .extra2 import extra2
    ex = extra()
    from .extra3 import extra3
    for part in (extra2(), extra3()):
        for k, v in part.items():
            ex.setdefault(k, []).extend(v)
    for p in out:
        p["updated"] = TODAY.isoformat()
        add = ex.get(p["path"], [])
        if add:
            secs = p["sections"]
            p["sections"] = secs[:-1] + add + secs[-1:] if secs[-1]["h2"].startswith("申し込む前の") else secs + add
    return out


# write() regenerates the tracked files of content/ and site.json for today's date.  A test or a local build must not leave them changed in the working folder (it dirties other sessions' folders and
# stops publish.ps1): the first write of a process remembers the files as they were and puts them back when the process ends.  In CI (the deploy builds from the regenerated files) or with KAIDOKI_KEEP_GEN=1 they stay.
# A killed process (time-out, app crash) never reaches atexit (2026-12-14), so the originals also go to a file outside the repository before anything is changed; the next write() (or --restore) puts
# back every file that still holds exactly what the dead run wrote.  A file edited since is left alone.
_ORIGINAL: dict[Path, bytes | None] = {}
_WRITTEN: dict[Path, set[str]] = {}
BACKUPS = Path(tempfile.gettempdir()) / "kaidoki-gen-backup"


def _remember(base: Path) -> None:
    for f in list((base / "content").glob("*.json")) + [base / "site.json"]:
        if f not in _ORIGINAL:
            _ORIGINAL[f] = f.read_bytes() if f.exists() else None


def restore() -> int:
    """Put the files back as they were before the first write() of this process; returns how many files were changed back."""
    n = 0
    for f, data in _ORIGINAL.items():
        if data is None:
            if f.exists():
                f.unlink()
                n += 1
        elif not f.exists() or f.read_bytes() != data:
            f.write_bytes(data)
            n += 1
    _own_backup().unlink(missing_ok=True)
    return n


def _sig(data: bytes | None) -> str:
    return "gone" if data is None else hashlib.sha1(data.replace(b"\r\n", b"\n")).hexdigest()


def _backup_dir() -> Path:
    return BACKUPS / hashlib.sha1(str(SITE).encode("utf-8")).hexdigest()[:12]


def _own_backup() -> Path:
    return _backup_dir() / f"{os.getpid()}.json"


def _alive(pid: int) -> bool:
    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            pass
        return True
    import ctypes                                   # os.kill(pid, 0) on Windows is not a probe
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return ctypes.get_last_error() == 5         # access denied: it exists
    code = ctypes.c_ulong()
    ok = kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
    kernel.CloseHandle(ctypes.c_void_p(handle))
    return not ok or code.value == 259


def _save_backup(new: dict[Path, bytes]) -> None:
    for f in _ORIGINAL:
        seen = _WRITTEN.setdefault(f, set())
        seen.update({_sig(new.get(f)), _sig(b"")})
        if f.name != "site.json":
            seen.add("gone")                        # killed between the delete and the write
    files = {f.relative_to(SITE).as_posix(): {"orig": None if d is None else base64.b64encode(d).decode("ascii"), "wrote": sorted(_WRITTEN[f])} for f, d in _ORIGINAL.items()}
    try:
        _backup_dir().mkdir(parents=True, exist_ok=True)
        _own_backup().write_text(json.dumps({"pid": os.getpid(), "started": time.time(), "files": files}), encoding="utf-8")
    except OSError as e:
        print(f"kaidoki gen: no backup written ({e}); a killed run would leave the files changed")


def heal() -> int:
    """Put back what killed runs left behind; returns how many files were changed back."""
    found = []
    for b in _backup_dir().glob("*.json"):
        try:
            data = json.loads(b.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data["pid"] == os.getpid() or not _alive(data["pid"]):
            found.append((data["started"], b, data["files"]))
    n = 0
    for _, b, files in sorted(found, key=lambda x: x[0], reverse=True):    # newest first: a killed child is undone before its killed parent
        for rel, entry in files.items():
            f = SITE / rel
            orig = None if entry["orig"] is None else base64.b64decode(entry["orig"])
            now = f.read_bytes() if f.exists() else None
            if now == orig or _sig(now) not in entry["wrote"]:
                continue
            if orig is None:
                f.unlink()
            else:
                f.parent.mkdir(exist_ok=True)
                f.write_bytes(orig)
            n += 1
        b.unlink(missing_ok=True)
    if n:
        print(f"kaidoki gen: put back {n} file(s) that a killed run had left rewritten")
    return n


def write() -> int:
    pages = all_pages()
    content = SITE / "content"
    content.mkdir(exist_ok=True)
    if not _ORIGINAL and not os.environ.get("GITHUB_ACTIONS") and not os.environ.get("KAIDOKI_KEEP_GEN"):
        heal()
        _remember(SITE)
        atexit.register(restore)
    targets = []
    for p in pages:
        slug = p["path"].strip("/").replace("/", "-") or "home"
        slug = {"calendar": "sale-list"}.get(slug, slug)    # tests/test_wadaipost.py keeps a file named calendar.json out of git
        targets.append((content / f"{slug}.json", p))
    if _ORIGINAL:          # a page file this write is about to CREATE was not there before: restore() removes it (2026-11-26: two such files stayed untracked in the working folders)
        for f, _ in targets:
            if f not in _ORIGINAL:
                _ORIGINAL[f] = f.read_bytes() if f.exists() else None
    texts = {f: json.dumps(p, ensure_ascii=False, indent=1) + "\n" for f, p in targets}
    site = json.loads((SITE / "site.json").read_text(encoding="utf-8"))
    site["updated"] = TODAY.isoformat()
    site.update({
        "nav": [["日程カレンダー", "/calendar/", "/calendar/"], ["楽天", "/rakuten/", "/rakuten/"], ["Amazon", "/amazon/sale-calendar/", "/amazon/"],
                ["買い時", "/buytime/", "/buytime/"], ["計算ツール", "/calc/", "/calc/"]],
        "footer_html": "日程や条件は、あとから変わる場合があります。",
        "purpose": "大型セールの日程と、家電などの買い時を、主催者とメーカーの発表で確かめられた範囲だけ載せること。買う日を決める人が、日付と条件を見落とさないための道具です。",
        "update_text": "",
        "disclaimer": [
            "日程は、主催者が変更することがあります。買う前に、主催者の公式ページで最新の内容を確認しておきましょう。",
            "このサイトは、日付と条件の事実を伝えるものです。商品の価格は扱わず、どの商品やどのモールが得かの判定もしません。",
            "ページ内のリンクからモールで買い物をすると、このサイトに紹介料が入ることがあります。",
        ],
        "method": [
            "主催者の特設ページやプレスリリースを開いて、開始と終了の日時を読み取り、表に組み直しています。曜日と「あと何日」は日付から計算しています。",
            "発表のない日程は、確定として書かず、未発表と書いています。毎年開かれているものは、確定と分けて、「例年の予想」として過去の年の日付つきで載せています。",
            "各社の表や文章は写していません。日付や条件という事実だけを、当サイトの表に組み直しています。",
        ],
        "sources_style": "credit",
        "credits": [],
        "sources": {"official": {"org": "各主催者・メーカー・業界団体", "table": "主催者の発表と報道", "credit": "各主催者・メーカー・業界団体の発表と報道をもとに作成",
                                 "url": "", "basis": CHECKED, "fetched": CHECKED}},
    })
    texts[SITE / "site.json"] = json.dumps(site, ensure_ascii=False, indent=2) + "\n"
    if _ORIGINAL:          # saved before the first change
        _save_backup({f: t.encode("utf-8") for f, t in texts.items()})
    for f in content.glob("*.json"):
        f.unlink()
    for f, t in texts.items():
        f.write_text(t, encoding="utf-8")
    return len(pages)


def stale() -> list[str]:
    """Read only.  Sales whose end passed after CHECKED (the sentences were written when they were still ahead), and the sales still unannounced."""
    from .facts import EVENTS, UNANNOUNCED
    out = []
    for e in sorted(EVENTS, key=lambda e: e["start"]):
        if d(CHECKED) < d(e["end"]) < TODAY:
            out.append(f"過ぎた: {e['name']} {ev_span(e)}")
    out += [f"未発表のまま(公式を再確認): {n} ({m}) {why}" for n, m, why in UNANNOUNCED]
    return out
