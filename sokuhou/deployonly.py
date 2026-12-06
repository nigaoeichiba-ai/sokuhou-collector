"""Which sites a merged change concerns: the answer the merge-and-deploy workflow turns into `gh workflow run deploy.yml -f only=<site>`.

It is NOT a second rule.  Every decision is made by sokuhou.deployplan (relevant_files = is_trigger + owner_of from the register data/sites.json), the same
functions the push-triggered deploy uses; this module only collects the sites for which that function says "a changed file concerns it".

    git diff --name-only BASE...HEAD | python -m sokuhou.deployonly      prints one site name per line; "*" = every site; nothing = no site (nothing to deploy)
    git diff --name-only BASE...HEAD | python -m sokuhou.deployonly --data-only      exit 0 only if every file is plain data a scheduled data workflow may publish; else lists the refused files and exits 1
"""
from __future__ import annotations

import sys

from sokuhou import adgate, deployplan

# files under data/ that a data workflow must never publish by a pr/data-* branch: the register of the sites, the gate's own registers, the linkage baselines, anything about ads
DATA_REFUSED_PREFIXES = ("data/linkage/", "data/ad_", "data/rakuten_link")
DATA_REFUSED_FILES = ("data/sites.json",)


def sites_for(files: list[str], reg: dict) -> list[str]:
    """The sites with at least one relevant changed file, in register order.  data/sites.json counts as a whole-register change (every site)."""
    files = [f.strip() for f in files if f.strip()]
    return [n for n in reg["sites"] if deployplan.relevant_files(n, files, reg, None)]


def dispatch_plan(files: list[str], reg: dict) -> list[str]:
    """[] = nothing to deploy; ["*"] = one run for every site (a shared file changed, or every site is concerned); else the sites, one run each."""
    names = sites_for(files, reg)
    if not names:
        return []
    if len(names) == len(reg["sites"]):
        return ["*"]
    return names


def data_only_refused(files: list[str]) -> list[str]:
    """The files that stop a pr/data-* branch (written with the data deploy key, D57) from being merged by merge-and-deploy.
    Allowed: a file under data/ that is not protected by the gate (sokuhou.adgate.PROTECTED), not the site register, not under the refused prefixes, with no '..'."""
    out = []
    for f in (x.strip() for x in files):
        if not f:
            continue
        ok = (f.startswith("data/") and ".." not in f.split("/") and f not in adgate.PROTECTED and f not in DATA_REFUSED_FILES
              and not f.startswith(DATA_REFUSED_PREFIXES))
        if not ok:
            out.append(f)
    return out


def main(argv: list[str] | None = None) -> int:
    files = sys.stdin.read().splitlines()
    if argv and "--data-only" in argv:
        refused = data_only_refused(files)
        if not [f for f in files if f.strip()]:
            print("no files: refused")
            return 1
        for f in refused:
            print("refused:", f)
        return 1 if refused else 0
    reg = deployplan.load_registry()
    for item in dispatch_plan(files, reg):
        print(item)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
