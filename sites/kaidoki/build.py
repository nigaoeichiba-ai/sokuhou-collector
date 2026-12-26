"""Builds this site (the scaffold of sokuhou/newsite.py) for today's date.  python sites/kaidoki/build.py --release --out release"""
from pathlib import Path
import argparse
import json
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sokuhou import newsite  # noqa: E402

if __name__ == "__main__":
    if not os.environ.get("KAIDOKI_NO_GEN"):
        from sites.kaidoki import gen  # noqa: E402
        gen.write()
    site_dir = Path(__file__).resolve().parent
    newsite.main_build(site_dir)
    # sitemap.xml の lastmod を、ページごとの確認日にする(lastmod.py)
    from sites.kaidoki import lastmod  # noqa: E402
    from sites.kaidoki.gen.common import TODAY  # noqa: E402
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(site_dir / "dist"))
    out = Path(ap.parse_known_args()[0].out)
    sitemap = out / "sitemap.xml"
    base = json.loads((site_dir / "config.json").read_text(encoding="utf-8"))["site_url"]
    sitemap.write_bytes(lastmod.apply(sitemap.read_text(encoding="utf-8"), out, base, TODAY).encode("utf-8"))
    # 更新日の表示と dateModified も、同じ確認日にそろえる
    lastmod.apply_pages(out, TODAY)
