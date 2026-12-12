"""The content files that carry a mall's product data live OUTSIDE the public repository (owner 2026-11-30: everything obtained from outside stays private, no exception).

What is private: content/daily/*.json (Amazon ASIN, short name and maker; Rakuten item code), content/features/*.json (the deep-read articles of those products),
content/picks.json (Rakuten item codes), content/amazon_picks.json and content/amazon_rank.json (ASINs).  The same paths are used as before, but git ignores them:

  master    <repo parent>/sokuhou-sites/private/yorokobu/content/...   the original, on the owner's PC (Dropbox, not in git); older versions are kept in ../history/
  work copy sites/yorokobu/content/...                                 git-ignored; filled from the master when any sites.yorokobu command starts; an edited or new file here is a DRAFT
  server    ~/yorokobu-private/yorokobu_content.tar.gz                 what the deploy and the data workflows take (sites/yorokobu/privatedata.py)
  public    sites/yorokobu/private_content.log                         one line per publish (time, bundle hash, file counts): the commit that starts the deploy.  No names, no codes.

    python -m sites.yorokobu.privatecontent status                 the drafts of this work folder
    python -m sites.yorokobu.privatecontent publish [file ...]     check the drafts, copy them to the master, send the bundle to the server, commit the log line (then run publish.ps1)
    python -m sites.yorokobu.privatecontent take file ...          drop a draft and take the master's version
    python -m sites.yorokobu.privatecontent accept file ...        after merging a conflicting draft by hand: publish it over the master's version
    python -m sites.yorokobu.privatecontent verify                 the server's bundle holds the same files as the master
    python -m sites.yorokobu.privatecontent leaks                  tracked files that hold an identifier or a product name of the private files (paths and counts only)

Nothing here prints a product name, a code or an ASIN: the logs of the workflows are public.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "sites" / "yorokobu" / "content"
LOG = ROOT / "sites" / "yorokobu" / "private_content.log"
STATE = ROOT / "data" / "yorokobu_private_state.json"                    # which master version each work copy came from (git-ignored)
BUNDLE_NAME = "yorokobu_content.tar.gz"
BUNDLE = ROOT / "data" / BUNDLE_NAME
REWRITES_NAME = "rewrites_private.json"                                  # lines of the style dictionary that name a product (sokuhou/styleloop.py reads them beside the public ones)
REWRITES_CI = ROOT / "data" / "yorokobu_rewrites_private.json"
PATTERNS = ("daily/*.json", "features/*.json", "picks.json", "amazon_picks.json", "amazon_rank.json")
PRIVATE_PATH = re.compile(r"^sites/yorokobu/content/(?:daily/|features/|picks\.json$|amazon_picks\.json$|amazon_rank\.json$)")
REL = re.compile(r"^(?:daily/\d{4}-\d{2}-\d{2}|features/[a-z0-9]+(?:-[a-z0-9]+)*|picks|amazon_picks|amazon_rank)\.json$")
JST = timezone(timedelta(hours=9))


class PrivateContentError(Exception):
    pass


def master_dir() -> Path:
    env = os.environ.get("YOROKOBU_PRIVATE_MASTER")
    return Path(env) if env else ROOT.parent / "sokuhou-sites" / "private" / "yorokobu"


def has_master() -> bool:
    return (master_dir() / "content").is_dir()


def sha(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def files_in(base: Path) -> dict[str, Path]:
    """{relative path: file} of the private content under `base` (a content folder)."""
    out = {}
    for pat in PATTERNS:
        for p in sorted(base.glob(pat)):
            rel = p.relative_to(base).as_posix()
            if p.is_file() and REL.match(rel):
                out[rel] = p
    return out


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_bytes(data)
    for attempt in range(6):                                             # Dropbox or a scanner may hold the target for a moment
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 5:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(1 + attempt)


def _load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(state: dict) -> None:
    write_atomic(STATE, (json.dumps(state, indent=0, sort_keys=True) + "\n").encode())


# ---------------------------------------------------------------- master <-> work copy

def sync() -> list[str]:
    """Brings the work copy up to the master.  A draft (a new or edited file) is never overwritten.  Returns the relative paths written or removed."""
    if not has_master():
        return []
    master, local, state = files_in(master_dir() / "content"), files_in(CONTENT), _load_state()
    changed, before = [], dict(state)
    for rel, m in master.items():
        data = m.read_bytes()
        want = sha(data)
        l = local.get(rel)
        if l is None:
            write_atomic(CONTENT / rel, data)
            state[rel] = want
            changed.append(rel)
            continue
        have = sha(l.read_bytes())
        if have == want:
            state[rel] = want
        elif state.get(rel) == have:                                     # unedited since it was copied, and the master has moved on
            write_atomic(l, data)
            state[rel] = want
            changed.append(rel)
    for rel in [r for r in state if r not in master]:                    # removed in the master: an unedited copy goes too
        l = local.get(rel)
        if l is not None and sha(l.read_bytes()) == state[rel]:
            l.unlink()
            changed.append(rel)
        del state[rel]
    if state != before:
        _save_state(state)
    return changed


def auto_sync() -> None:
    """Called when sites.yorokobu is imported: on the owner's PC the work copy is filled from the master; in CI (no master) nothing happens."""
    if os.environ.get("YOROKOBU_NO_SYNC") or not has_master():
        return
    try:
        ignore = ROOT / "sites" / "yorokobu" / ".gitignore"
        if not ignore.is_file() or "content/daily/" not in ignore.read_text(encoding="utf-8"):                # a checkout from before the move still tracks these files: leave it alone
            return
        sync()
    except OSError as e:
        print(f"privatecontent: could not sync from the master ({type(e).__name__}); run `python -m sites.yorokobu.privatecontent status`", file=sys.stderr)


def drafts() -> dict[str, str]:
    """{relative path: 'new' | 'modified' | 'conflict'} of this work folder against the master."""
    master, state, out = files_in(master_dir() / "content"), _load_state(), {}
    for rel, l in files_in(CONTENT).items():
        have = sha(l.read_bytes())
        m = master.get(rel)
        if m is None:
            out[rel] = "new"
            continue
        want = sha(m.read_bytes())
        if have != want:
            out[rel] = "modified" if state.get(rel) == want else "conflict"
    return out


# ---------------------------------------------------------------- the bundle

def make_bundle(content: Path, rewrites: Path | None = None) -> bytes:
    """A tar.gz of the private content (and the private dictionary lines) with fixed times and order: the same files give the same bytes."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w:", format=tarfile.PAX_FORMAT) as tf:
        items = [(f"content/{rel}", p) for rel, p in files_in(content).items()]
        if rewrites and rewrites.is_file():
            items.append((f"style/{REWRITES_NAME}", rewrites))
        for name, p in sorted(items):
            data = p.read_bytes()
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(data), 0o600, 0
            tf.addfile(info, io.BytesIO(data))
    return gzip.compress(raw.getvalue(), mtime=0)


def read_bundle(blob: bytes) -> dict[str, bytes]:
    """{member name: bytes}; anything that is not one of the private files is refused (never written outside the content folder)."""
    out = {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
        for m in tf:
            ok = (m.name.startswith("content/") and REL.match(m.name[len("content/"):])) or m.name == f"style/{REWRITES_NAME}"
            if not (m.isfile() and ok):
                raise PrivateContentError("the bundle holds a member that is not private content; not unpacked")
            out[m.name] = tf.extractfile(m).read()
    return out


def counts(rels) -> dict[str, int]:
    return {"daily": sum(r.startswith("daily/") for r in rels), "features": sum(r.startswith("features/") for r in rels)}


def expected(log: Path | None = None) -> dict[str, int] | None:
    """The file counts of the newest publish (by its time, whatever order a merge left the lines in); None when nothing was ever published."""
    try:
        lines = (log or LOG).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    rows = [m for m in (re.match(r"(\S+) bundle=[0-9a-f]+ daily=(\d+) features=(\d+)", x) for x in lines) if m]
    if not rows:
        return None
    newest = max(rows, key=lambda m: datetime.fromisoformat(m.group(1)))
    return {"daily": int(newest.group(2)), "features": int(newest.group(3))}


def require(content: Path | None = None, log: Path | None = None) -> None:
    """Raises when the private content is not (all) here: a build without it would publish the site without its pick and article pages."""
    want = expected(log)
    if want is None:
        return
    have = counts(files_in(content or CONTENT))
    missing = [n for n in ("picks.json", "amazon_picks.json", "amazon_rank.json") if not ((content or CONTENT) / n).is_file()]
    short = [f"{k} {have[k]} of {want[k]}" for k in want if have[k] < want[k]]
    if short or missing:
        raise PrivateContentError("the private content is not here (" + ", ".join(short + missing) + "). On the owner's PC: python -m sites.yorokobu.privatecontent status; "
                                  "in a workflow: python -m sites.yorokobu.privatedata pull yorokobu_content.tar.gz")


def unpack(blob: bytes, content: Path | None = None, rewrites: Path | None = None) -> int:
    """The bundle into the work copy (a workflow, or a PC without the master)."""
    members = read_bundle(blob)
    for name, data in members.items():
        target = (rewrites or REWRITES_CI) if name.startswith("style/") else (content or CONTENT) / name[len("content/"):]
        write_atomic(target, data)
    return len(members)


# ---------------------------------------------------------------- publishing

def held() -> set[str]:
    """The drafts that must not be published yet: one relative path per line of <master>/hold.txt ('#' starts a comment).  Take the line out to release the file."""
    try:
        lines = (master_dir() / "hold.txt").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return set()
    return {x.split("#")[0].strip() for x in lines} - {""}


class _Lock:
    def __init__(self, path: Path):
        self.path = path

    def __enter__(self):
        for _ in range(60):
            try:
                os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > 600:     # left by a run that died
                        self.path.unlink()
                        continue
                except OSError:
                    pass
                time.sleep(5)
        raise PrivateContentError(f"another publish holds {self.path}")

    def __exit__(self, *a):
        self.path.unlink(missing_ok=True)


def validate(rels: list[str]) -> list[str]:
    """What is wrong with the drafts (empty = they can be published): the same gates the build runs."""
    from sites.yorokobu import content as ct
    from sites.yorokobu import dailypicks, features
    out = []
    for rel in rels:
        try:
            d = json.loads((CONTENT / rel).read_text(encoding="utf-8"))
        except ValueError:
            out.append(f"{rel}: not valid JSON")
            continue
        if rel.startswith("daily/"):
            if d.get("date") != Path(rel).stem:
                out.append(f"{rel}: the date inside differs from the file name")
            out += [f"{rel}: {p}" for p in dailypicks.problems(d)]
        elif rel.startswith("features/"):
            day = CONTENT / "daily" / f"{d.get('date', '')}.json"
            entry = features.entry_of(json.loads(day.read_text(encoding="utf-8")) if day.is_file() else None, d.get("ref", ""))
            out += [f"{rel}: {p}" for p in features.problems(d, entry)]
    if not out:
        try:
            ct.load()
        except Exception as e:                                           # the whole content, as the build reads it
            out.append(f"the content does not load: {type(e).__name__}: {e}")
    return out


def _push_bundle() -> int:
    from sites.yorokobu import privatedata
    if privatedata._conn() is None:
        raise PrivateContentError("XSERVER_SSH_KEY_FILE / XSERVER_HOST / XSERVER_USER are not set: the bundle cannot be sent to the server")
    return privatedata.run("push", [BUNDLE_NAME])


def publish(names: list[str] | None = None, commit: bool = True, push=None) -> int:
    if not has_master():
        raise PrivateContentError(f"there is no master at {master_dir()}")
    m = master_dir()
    with _Lock(m / ".publish.lock"):
        sync()
        found = drafts()
        pick = {_rel(n) for n in names} if names else set(found)
        unknown = pick - set(found)
        if unknown:
            print("not a draft (nothing to publish for it): " + ", ".join(sorted(unknown)))
        pick &= set(found)
        stop = pick & held()
        if stop:
            print("on hold, not published (" + str(m / "hold.txt") + "): " + ", ".join(sorted(stop)))
            pick -= stop
        bad = sorted(r for r in pick if found[r] == "conflict")
        if bad:
            print("stop: the master changed after these drafts were started: " + ", ".join(bad) + "\n  merge by hand (the master's file is under " + str(m / "content") +
                  "), then `accept <file>`; or drop the draft with `take <file>`.  Nothing was published.")
            return 3
        problems = validate(sorted(pick))
        if problems:
            print("stop: the drafts do not pass the gates; nothing was published:\n  " + "\n  ".join(problems[:30]))
            return 1
        state, stamp = _load_state(), datetime.now(JST).strftime("%Y%m%d-%H%M%S")
        for rel in sorted(pick):
            target, data = m / "content" / rel, (CONTENT / rel).read_bytes()
            if target.is_file():
                write_atomic(m / "history" / stamp / rel, target.read_bytes())
            write_atomic(target, data)
            state[rel] = sha(data)
            print(f"to the master: {rel} ({found[rel]})")
        _save_state(state)
        blob = make_bundle(m / "content", m / "style" / REWRITES_NAME)
        write_atomic(BUNDLE, blob)
        if (push or _push_bundle)() != 0:
            print("stop: the bundle did not reach the server (the master is updated). Run publish again; nothing was committed.")
            return 5
        digest = hashlib.sha256(blob).hexdigest()[:16]
        c = counts(files_in(m / "content"))
        old = LOG.read_text(encoding="utf-8") if LOG.is_file() else ""
        if f"bundle={digest} " in (old.splitlines() or [""])[-1]:
            print("the server and the log are up to date; nothing to commit")
            return 0
        line = f"{datetime.now(JST).isoformat(timespec='seconds')} bundle={digest} daily={c['daily']} features={c['features']}\n"
        LOG.write_bytes((old + line).encode())
    if commit:
        rel_log = LOG.relative_to(ROOT).as_posix()
        subprocess.run(["git", "-C", str(ROOT), "add", "--", rel_log], check=True)
        subprocess.run(["git", "-C", str(ROOT), "commit", "-m", "yorokobu: private content published (counts only)\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>", "--", rel_log], check=True)
        print("committed the log line. Now run publish.ps1 in this work folder (it starts the deploy).")
    return 0


def _rel(name: str) -> str:
    n = name.replace("\\", "/")
    for prefix in (str(CONTENT).replace("\\", "/") + "/", "sites/yorokobu/content/", "content/"):
        if n.startswith(prefix):
            n = n[len(prefix):]
    if not REL.match(n):
        raise PrivateContentError(f"not a private content file: {name}")
    return n


def take(names: list[str]) -> None:
    state = _load_state()
    for rel in map(_rel, names):
        m = master_dir() / "content" / rel
        if m.is_file():
            write_atomic(CONTENT / rel, m.read_bytes())
            state[rel] = sha(m.read_bytes())
        else:
            (CONTENT / rel).unlink(missing_ok=True)
            state.pop(rel, None)
    _save_state(state)


def accept(names: list[str]) -> None:
    state = _load_state()
    for rel in map(_rel, names):
        m = master_dir() / "content" / rel
        if m.is_file():
            state[rel] = sha(m.read_bytes())
    _save_state(state)


def verify(pull=None) -> int:
    """The bundle on the server holds exactly the files of the master (compared by hash)."""
    from sites.yorokobu import privatedata
    if pull is None:
        c = privatedata._conn()
        if c is None:
            raise PrivateContentError("the server settings are not set")
        blob = privatedata.fetch_bytes(BUNDLE_NAME)
    else:
        blob = pull()
    if not blob:
        print("verify: there is no bundle on the server")
        return 1
    server = {k: sha(v) for k, v in read_bundle(blob).items() if k.startswith("content/")}
    master = {f"content/{r}": sha(p.read_bytes()) for r, p in files_in(master_dir() / "content").items()}
    diff = sorted(k for k in set(server) | set(master) if server.get(k) != master.get(k))
    print(f"verify: master {len(master)} files, server {len(server)} files, differing {len(diff)}" + (": " + ", ".join(diff[:20]) if diff else ""))
    return 1 if diff else 0


# ---------------------------------------------------------------- what must not be in a tracked file

def identifiers(content: Path | None = None) -> dict[str, set[str]]:
    """The ASINs, Rakuten item codes and Amazon product names of the private files (for the leak check; never printed)."""
    base = content or CONTENT
    ids = {"asin": set(), "code": set(), "name": set()}
    for rel, p in files_in(base).items():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue

        def walk(o):
            if isinstance(o, dict):
                if isinstance(o.get("asin"), str):
                    ids["asin"].add(o["asin"])
                    if isinstance(o.get("name"), str) and len(o["name"]) >= 8:
                        ids["name"].add(o["name"])
                if isinstance(o.get("code"), str) and ":" in o["code"]:
                    ids["code"].add(o["code"])
                for k, v in o.items():
                    if k == "scores" and isinstance(v, dict):
                        ids["asin"].update(v)
                    if k == "backups" and isinstance(v, list):
                        ids["code"].update(x for x in v if isinstance(x, str) and ":" in x)
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d)
    return ids


TOKEN = re.compile(r"[A-Za-z0-9_\-]+:\d+|(?<![A-Za-z0-9])[A-Z0-9]{10}(?![A-Za-z0-9])")


def leak_hits(paths: list[str], ids: dict[str, set[str]], root: Path | None = None) -> dict[str, dict[str, int]]:
    """{tracked file: {kind: how many identifiers or names}} for the files that hold one."""
    out = {}
    wanted_tokens = ids["asin"] | ids["code"]
    for rel in paths:
        if rel.endswith((".png", ".webp", ".jpg", ".jpeg", ".gif", ".ico", ".zip", ".woff2", ".p7m", ".pdf")):
            continue
        try:
            text = ((root or ROOT) / rel).read_bytes().decode("utf-8", "replace")
        except OSError:
            continue
        found = set(TOKEN.findall(text)) & wanted_tokens
        hit = {"asin": len(found & ids["asin"]), "code": len(found & ids["code"]), "name": sum(1 for n in ids["name"] if n in text)}
        if any(hit.values()):
            out[rel] = {k: v for k, v in hit.items() if v}
    return out


def tracked() -> list[str]:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True).stdout.decode("utf-8", "replace")
    return [p for p in out.split("\0") if p]


def main(argv: list[str] | None = None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    cmd, rest = (a[0], a[1:]) if a else ("", [])
    try:
        if cmd == "status":
            sync()
            d = drafts()
            print(f"master: {master_dir()}\ndrafts in this work folder: {len(d)}")
            for rel, kind in sorted(d.items()):
                print(f"  {kind:9s} {rel}" + ("   [on hold]" if rel in held() else ""))
            return 0
        if cmd == "publish":
            return publish([x for x in rest if x != "--no-commit"] or None, commit="--no-commit" not in rest)
        if cmd in ("take", "accept") and rest:
            (take if cmd == "take" else accept)(rest)
            print("done")
            return 0
        if cmd == "verify":
            return verify()
        if cmd == "leaks":
            sync()
            hits = leak_hits(tracked(), identifiers())
            for p, h in sorted(hits.items()):
                print(p, h)
            print(f"{len(hits)} tracked file(s) hold an identifier or a name of the private content")
            from sokuhou import styleprivate                  # 2026-12-12: headings and descriptions of the private files in the public dictionary
            quoted = styleprivate.main(["check"]) if (ROOT / styleprivate.DICTIONARY).is_file() else 0
            return 1 if hits or quoted else 0
    except PrivateContentError as e:
        print(f"privatecontent: {e}")
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
