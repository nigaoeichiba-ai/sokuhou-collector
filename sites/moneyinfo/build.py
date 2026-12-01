"""Builds this site for the deploy: python sites/moneyinfo/build.py --release --out release

The pages come from generate.py (and case_articles / case_finances / category_pages / faithful_pages); release_build.py turns them into the publishable folder
(canonical, og, JSON-LD, sitemap, robots, the site's own contact form).  Without --release the REVIEW build is made (noindex, robots Disallow)."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import release_build  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", action="store_true")
    ap.add_argument("--out", default="release")
    a = ap.parse_args()
    release_build.build(Path(a.out).resolve(), None, review=not a.release, own_contact=a.release)
    from sokuhou import widgetplace      # the Rakuten motion widgets (owner 2026-12-02): the wide and the tall one, in the common places
    print(f"rakuten widgets: {widgetplace.add_to_folder(Path(a.out).resolve())} pages")
    from sokuhou import adgate
    adgate.guard_folder(Path(a.out).resolve(), "moneyinfo")          # the affiliate-link gate, build stage (owner 2026-12-02)
