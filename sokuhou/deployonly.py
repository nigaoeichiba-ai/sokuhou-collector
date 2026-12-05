"""Which sites a merged change concerns: the answer the merge-and-deploy workflow turns into `gh workflow run deploy.yml -f only=<site>`.

It is NOT a second rule.  Every decision is made by sokuhou.deployplan (relevant_files = is_trigger + owner_of from the register data/sites.json), the same
functions the push-triggered deploy uses; this module only collects the sites for which that function says "a changed file concerns it".

    git diff --name-only BASE...HEAD | python -m sokuhou.deployonly      prints one site name per line; "*" = every site; nothing = no site (nothing to deploy)
"""
from __future__ import annotations

import sys

from sokuhou import deployplan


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


def main(argv: list[str] | None = None) -> int:
    reg = deployplan.load_registry()
    for item in dispatch_plan(sys.stdin.read().splitlines(), reg):
        print(item)
    return 0


if __name__ == "__main__":
    sys.exit(main())
