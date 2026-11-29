"""Compares the dates on the live pages of kurashi-calendar.com with the dates of a build of the same commit.

    python -m sites.kurashi.livecompare --built <build folder> [--base https://kurashi-calendar.com] [--page /month/12/ ...]

Run it after a deploy, with a folder built on the same day (the day counts follow the build day). It reads the <main> of every page of the build's sitemap
and compares the dates written there ("2026年12月28日", "12月28日"), with how often each appears. A page that cannot be read, or that has no <main>, is a
failure and never "no difference". Exit code 0 = every page matches, 1 = a difference or a page that could not be compared.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

BASE = "https://kurashi-calendar.com"
DATE = re.compile(r"(?:\d{4}年)?\d{1,2}月\d{1,2}日")


def dates(page: str) -> Counter | None:
    """the dates of the <main> of a page; None when the page has no <main>"""
    m = re.search(r"<main\b.*?</main>", page, re.S)
    if not m:
        return None
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", m.group(0), flags=re.S)
    return Counter(DATE.findall(html.unescape(re.sub(r"<[^>]+>", "", body))))


def paths_of(built: Path) -> list[str]:
    xml = (built / "sitemap.xml").read_text(encoding="utf-8")
    return [re.sub(r"^https?://[^/]+", "", u) for u in re.findall(r"<loc>([^<]+)</loc>", xml)]


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "site-check", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def compare(built: Path, base: str, paths: list[str], get=fetch) -> list[str]:
    """one line for each page that differs or could not be compared"""
    if not paths:
        return ["no page to compare"]
    problems = []
    stamp = int(time.time())
    for path in paths:
        local = built / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))
        try:
            want = dates(local.read_text(encoding="utf-8"))
            got = dates(get(f"{base.rstrip('/')}{path}?check={stamp}"))
        except Exception as e:      # any failure to read is reported, not skipped
            problems.append(f"{path}: could not be read ({type(e).__name__}: {e})")
            continue
        if want is None or got is None:
            problems.append(f"{path}: no <main> in the {'build' if want is None else 'live page'}")
        elif want != got:
            problems.append(f"{path}: only in the build {dict(want - got)} / only on the live page {dict(got - want)}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--built", required=True)
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--page", action="append")
    a = ap.parse_args(argv)
    built = Path(a.built)
    paths = a.page or paths_of(built)
    problems = compare(built, a.base, paths)
    for line in problems:
        print("DIFF", line)
    print(f"compared {len(paths)} pages: {len(problems)} with a difference or a failure")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
