"""Register an affiliate code that the desk read from the programme's own screen (owner 2026-12-04: "make it the ideal form - not for this time only").

    python -m sokuhou.adregister add --file CODE.txt --id valuecommerce-jtb-tds --advertiser jtb --site trend [--variable auto|manual|none] [--dry-run]
    python -m sokuhou.adregister settle [--variable auto|manual]      after the commit is on main: the variable keeps only the current seal
    python -m sokuhou.adregister check-id ID --site NAME              is the id registered (for this site)?

What it is NOT: it does not fetch anything from a programme.  It checks, registers, seals and (via sokuhou.adinject) later inserts a code that was handed to it.

One `add` does, as one step that is undone as a whole when any part fails:
  1  the FORM of the code is judged per programme (ValueCommerce / AccessTrade / A8): an attribute more or less, another order, a hand-made address, another sid/pid pair, a
     form nobody has seen are all refused (the same strictness as adgate.judge, which later checks every page against the hash)
  2  data/ad_code_hashes.json gets its row (hash, id, advertiser, sites, programme, added, ad-space hash) - the register adgate judges against
  3  data/ad_code_texts.json gets the code itself under the id - what sokuhou.adinject inserts when an article says {{ad:ID}} (the code is public on the page anyway)
  4  the seal is recomputed, and the repository variable ADGATE_SEAL becomes "<old seal> <new seal>": the gate accepts EITHER, so that the days between the variable and the commit
     (the 2026-12-04 12:30 accident: the register was committed, the variable was not, and every site stopped for 30 minutes) are no longer a stop.  `settle` drops the old one.
  5  a line in out/adregister/log.jsonl (ids, hashes and results; never the code)
If the variable cannot be set (no gh, no token), --variable auto changes NOTHING and says so; --variable manual writes the files and prints the value for the desk to set FIRST
(the order is: variable, then commit and publish).  What this does not remove: whoever can change the files and the variable can change the register (docs: adgate_ideal_form).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HASHES = ROOT / "data" / "ad_code_hashes.json"
TEXTS = ROOT / "data" / "ad_code_texts.json"
LOG = ROOT / "out" / "adregister" / "log.jsonl"
REPO = "nigaoeichiba-ai/sokuhou-collector"
VARIABLE = "ADGATE_SEAL"

_WORDS = r"[^<>\"']{1,120}"
FORMS = {
    # ValueCommerce text link with its 1x1 counting picture (sid and pid of the two addresses are the same); the MyLink variant carries vc_url=
    "valuecommerce": re.compile(
        r'^<a href="//ck\.jp\.ap\.valuecommerce\.com/servlet/referral\?sid=(?P<sid>\d+)&pid=(?P<pid>\d+)(?:&vc_url=[A-Za-z0-9%._~-]+)?" rel="nofollow">'
        r'<img src="//ad\.jp\.ap\.valuecommerce\.com/servlet/gifbanner\?sid=(?P=sid)&pid=(?P=pid)" height="1" width="[01]" border="0">' + _WORDS + r'</a>$'),
    # AccessTrade: the click address and the counting picture carry the same rk
    "accesstrade_text": re.compile(
        r'^<a href="https://h\.accesstrade\.net/sp/cc\?rk=(?P<rk>[0-9a-z]+)" rel="nofollow" referrerpolicy="no-referrer-when-downgrade">' + _WORDS +
        r'<img src="https://h\.accesstrade\.net/sp/rr\?rk=(?P=rk)" width="1" height="1" border="0" alt=""></a>$'),
    "accesstrade_image": re.compile(
        r'^<a href="https://h\.accesstrade\.net/sp/cc\?rk=(?P<rk>[0-9a-z]+)" rel="nofollow" referrerpolicy="no-referrer-when-downgrade">'
        r'<img src="https://h\.accesstrade\.net/sp/rr\?rk=(?P=rk)" alt="' + r'[^<>"]{0,200}' + r'" border="0" width="\d+" height="\d+"></a>$'),
    # A8 text link and its counting picture (the same a8mat)
    "a8_text": re.compile(
        r'^<a href="https://px\.a8\.net/svt/ejp\?a8mat=(?P<m>[0-9A-Z+]+)" rel="nofollow">' + _WORDS +
        r'</a>\n?<img border="0" width="1" height="1" src="https://www\d+\.a8\.net/0\.gif\?a8mat=(?P=m)" alt="">$'),
}


class Reject(Exception):
    """The code is refused (nothing was changed)."""


class Unavailable(Exception):
    """The repository variable cannot be set from here."""


def classify(code: str) -> tuple[str, dict]:
    """(programme, facts) of a code in a form we know, or Reject."""
    if "\r" in code or ("\n" in code and not (code.count("\n") == 1 and "</a>\n<img" in code and FORMS["a8_text"].match(code))):
        # The A8 screen gives the text link and its counting picture as two lines; that single break between them is part of the code as issued (2026-12-15).  Any other break is refused.
        raise Reject("the code has a line break: an obtained code is as the screen gave it (paste it exactly, nothing re-wrapped); only the one break A8 puts between the link and its counting picture is allowed")
    if code != code.strip():
        raise Reject("the code has a space before or after it: only the code itself")
    for name, rx in FORMS.items():
        m = rx.match(code)
        if m:
            return name.split("_")[0], m.groupdict()
    from sokuhou import adcodes
    if adcodes.TRACE.search(code):
        raise Reject("an affiliate address, but not in a form this tool knows (an attribute more or less, another order, a hand-made address, a banner or another kind of code): "
                     "ask the desk; a new form is added to FORMS with a test first")
    raise Reject("no affiliate trace in the code (ValueCommerce / AccessTrade / A8 only)")


def _dump(d: dict) -> str:
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def load_texts(path: Path = TEXTS) -> dict[str, str]:
    return json.loads(path.read_text(encoding="utf-8")).get("codes", {}) if path.exists() else {}


def valid_id(ident: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", ident))


def seal_variable_value(old: str, new: str) -> str:
    return old if old == new else f"{old} {new}"


# ----------------------------------------------------------------------------- the repository variable
def _token() -> str:
    return os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""


def get_variable() -> str:
    """The variable now.  Unavailable when neither gh nor a token is here."""
    if shutil.which("gh"):
        r = subprocess.run(["gh", "variable", "get", VARIABLE, "--repo", REPO], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout.strip()
        raise Unavailable(f"gh could not read the variable: {r.stderr.strip()[:150]}")
    if _token():
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/actions/variables/{VARIABLE}", headers={"Authorization": f"Bearer {_token()}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["value"].strip()
    raise Unavailable("neither the gh command nor GH_TOKEN is available here")


def set_variable(value: str) -> None:
    if shutil.which("gh"):
        r = subprocess.run(["gh", "variable", "set", VARIABLE, "--repo", REPO, "--body", value], capture_output=True, text=True)
        if r.returncode:
            raise Unavailable(f"gh variable set failed: {r.stderr.strip()[:150]}")
        return
    if _token():
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/actions/variables/{VARIABLE}", data=json.dumps({"name": VARIABLE, "value": value}).encode(), method="PATCH",
                                     headers={"Authorization": f"Bearer {_token()}", "Accept": "application/vnd.github+json", "Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=30).read()
        except Exception as e:
            raise Unavailable(f"the GitHub API refused the variable: {type(e).__name__}: {e}")
        return
    raise Unavailable("neither the gh command nor GH_TOKEN is available here")


def log(event: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------------------- add
def add(code: str, ident: str, advertiser: str, sites: list[str], variable: str = "auto", dry_run: bool = False, root: Path = ROOT,
        getter=None, setter=None) -> dict:
    """Register one code.  Returns what was done.  Raises Reject (nothing changed) or Unavailable (nothing changed, in auto mode); any other failure restores both files."""
    from sokuhou import adcodes, adgate
    getter, setter = getter or get_variable, setter or set_variable
    hashes, texts = root / "data" / "ad_code_hashes.json", root / "data" / "ad_code_texts.json"
    if not valid_id(ident):
        raise Reject("the id must be lower-case letters, digits and hyphens (3 to 61 characters)")
    if not advertiser or not re.fullmatch(r"[a-z0-9-]+", advertiser):
        raise Reject("--advertiser is required (lower-case letters, digits, hyphens)")
    if not sites:
        raise Reject("--site is required: the site(s) this code is made for")
    known = adgate.site_names(root)
    for s in sites:
        if s not in known:
            raise Reject(f"unknown site {s}")
    programme, _ = classify(code)
    reg = json.loads(hashes.read_text(encoding="utf-8"))
    row = adcodes.entry_of(code, ident, advertiser)
    if any(r["id"] == ident for r in reg["originals"]):
        raise Reject(f"the id {ident} is already registered")
    if any(r["sha256"] == row["sha256"] for r in reg["originals"]):
        raise Reject("this exact code is already registered")
    row["sites"] = sorted(sites)
    row["programme"] = programme
    row["added"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    old_seal = adgate.seal(root)
    out = {"id": ident, "programme": programme, "sha256": row["sha256"], "old_seal": old_seal}
    if dry_run:
        return {**out, "dry_run": True}
    old_hashes, old_texts = hashes.read_text(encoding="utf-8"), (texts.read_text(encoding="utf-8") if texts.exists() else None)
    current = ""
    if variable == "auto":
        try:
            current = getter()
        except Unavailable as e:
            log({"event": "add", "id": ident, "result": "nothing changed: variable unavailable", "why": str(e)})
            raise
    try:
        reg["originals"].append(row)
        _atomic_write(hashes, _dump(reg))
        t = json.loads(old_texts) if old_texts else {"_about": "The obtained codes themselves, by id (sokuhou/adinject.py inserts them where an article says {{ad:ID}}). The gate still judges every page against ad_code_hashes.json.", "codes": {}}
        t["codes"][ident] = code
        _atomic_write(texts, _dump(t))
        new_seal = adgate.seal(root)
        out["new_seal"] = new_seal
        out["variable_value"] = seal_variable_value(old_seal, new_seal)
        if variable == "auto":
            setter(out["variable_value"])
            if getter() != out["variable_value"]:
                raise Unavailable("the variable does not read back as set")
        out["variable"] = variable
    except BaseException as e:
        _atomic_write(hashes, old_hashes)
        if old_texts is None:
            texts.unlink(missing_ok=True)
        else:
            _atomic_write(texts, old_texts)
        if variable == "auto" and current:
            try:
                setter(current)
            except Exception:
                pass
        log({"event": "add", "id": ident, "result": f"undone: {type(e).__name__}: {e}"})
        raise
    log({"event": "add", "id": ident, "programme": programme, "sha256": row["sha256"], "old_seal": old_seal, "new_seal": out["new_seal"], "variable": variable, "result": "done"})
    return out


def settle(variable: str = "auto", root: Path = ROOT, setter=None) -> dict:
    """After the commit is on main: the variable keeps only the seal of the files as they are."""
    from sokuhou import adgate
    setter = setter or set_variable
    now = adgate.seal(root)
    if variable == "auto":
        setter(now)
    log({"event": "settle", "seal": now, "variable": variable, "result": "done"})
    return {"seal": now, "variable": variable}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="sokuhou.adregister")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("--file", required=True, help="a UTF-8 file holding the code exactly (one trailing line break is ignored)")
    p.add_argument("--id", required=True)
    p.add_argument("--advertiser", required=True)
    p.add_argument("--site", action="append", required=True)
    p.add_argument("--variable", choices=("auto", "manual", "none"), default="auto")
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("settle")
    p.add_argument("--variable", choices=("auto", "manual"), default="auto")
    p = sub.add_parser("check-id")
    p.add_argument("id")
    p.add_argument("--site")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "add":
            raw = Path(a.file).read_bytes().decode("utf-8")
            code = raw[:-1] if raw.endswith("\n") and not raw.endswith("\n\n") else raw
            if code.endswith("\r"):
                code = code[:-1]
            r = add(code, a.id, a.advertiser, a.site, a.variable, a.dry_run)
            print(json.dumps(r, indent=1))
            if a.variable == "manual" and not a.dry_run:
                print(f"MANUAL: set the repository variable {VARIABLE} to exactly:\n{r['variable_value']}\nthen commit and publish; afterwards run `settle`.")
            elif a.variable == "none" and not a.dry_run:
                print("variable NOT touched: until it is set, the gate accepts only the old seal. Do not publish yet.")
            return 0
        if a.cmd == "settle":
            print(json.dumps(settle(a.variable)))
            return 0
        rows = {r["id"]: r for r in json.loads(HASHES.read_text(encoding="utf-8"))["originals"]}
        r = rows.get(a.id)
        ok = bool(r) and (not a.site or a.site in r.get("sites", [a.site]))
        print("registered" if ok else "not registered (for this site)")
        return 0 if ok else 1
    except (Reject, Unavailable) as e:
        print(f"adregister: refused, nothing changed: {e}")
        return 11
    except Exception as e:
        print(f"adregister: failed and undone: {type(e).__name__}: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
