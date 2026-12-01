"""Fetch the products for every page of よろこぶプレゼント from the Rakuten API and keep only what the pages show.

    python -m sites.yorokobu.fetch --out out/yorokobu_items.json [--limit-pairs N] [--plan]

Needs RAKUTEN_APP_ID and RAKUTEN_ACCESS_KEY in the environment (GitHub secrets; --plan needs neither and only counts the first-pass requests).

Per page: one keyword search per IDEA (4 kinds of gift, each with its own search phrase), then price-bounded searches only for budget tiers
that stayed short.  The result per page is {"ideas": [{label, type, why, query, items}], "tiers": {tier: [items]}}; it is a build input, not
committed, because it changes every day.  Rakuten's rules: prices/stock may be cached at most 24 h and must be refreshed weekly at least.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from sites.yorokobu import content as ct  # noqa: E402
from sites.yorokobu.picking import pick  # noqa: E402
from sokuhou import rakuten  # noqa: E402

JST = timezone(timedelta(hours=9))
HITS = 30
PORTRAIT_SHOP = "2gaoe"  # the operator's own caricature shop; shown with a disclosure, linked directly
MAX_ERROR_SHARE = 0.03
MIN_PAIR_SHARE = 0.7
IDEA_ITEMS = 8        # products kept per idea
TIER_MIN = 4          # a budget tier with fewer products than this gets a price-bounded search
TIER_EXTRA_REQUESTS = 2


IDEA_MIN = 3          # an idea with fewer products than this (after only the right kind is kept) gets other searches
EXTRA_QUERIES = 2


def extra_queries(idea: dict, recipient: str | None) -> list[str]:
    """Other searches for an idea that came out short: its title, then its first must-word with the person's gender word (the words that name the kind of thing)."""
    from sites.yorokobu import relevance
    gender = {"f": "レディース", "m": "メンズ"}.get(relevance.PROFILE.get(recipient, (None, "adult"))[0], "")
    out = [f'{idea["label"]} ギフト']
    for w in (idea.get("must") or [])[:2]:
        out.append(f"{gender} {w} ギフト".strip())
    return list(dict.fromkeys(out))[:EXTRA_QUERIES]


LIKE_ITEMS = 4


def collect_likes(c: dict, client: rakuten.Client, state: dict) -> dict:
    """The products under each line of a person's 「喜ばれやすいもの」: one search per query of the line, only titles of that line's kind (its must-words) and that fit
    the person, the best of each query in turn.  {recipient slug: [[items] for each line]}."""
    out: dict = {}
    for r in c.get("recipients", []):
        rows = r.get("like_rows") or []
        lines = []
        for n, row in enumerate(rows):
            per_query = []
            for q in row["queries"]:
                found = _search(client, f'{r["slug"]} like {n}', state, 1000, keyword=q, hits=HITS)
                per_query.append(pick(found, None, c["filters"], limit=LIKE_ITEMS, recipient=r["slug"], must=row["must"]))
            items, seen = [], set()
            for rnd in range(LIKE_ITEMS):
                for lst in per_query:
                    if rnd < len(lst) and lst[rnd]["code"] not in seen and len(items) < LIKE_ITEMS:
                        seen.add(lst[rnd]["code"])
                        items.append(lst[rnd])
            lines.append(items)
        if lines:
            out[r["slug"]] = lines
    return out


def plan(c: dict) -> list[dict]:
    """The first-pass requests: one keyword search per idea of every page."""
    return [{"pair": ct.pair_key(p), "idea": i, "params": {"keyword": idea["query"], "hits": HITS}}
            for p in ct.pages(c) for i, idea in enumerate(p["ideas"])]


def _tier_params(query: str, tier: dict) -> dict:
    params = {"keyword": query, "hits": HITS, "sort": "-reviewCount"}
    if tier.get("min"):
        params["minPrice"] = tier["min"] + 1
    if tier.get("max"):
        params["maxPrice"] = tier["max"]
    return params


def _search(client: rakuten.Client, label: str, state: dict, total: int, **params) -> list[dict]:
    try:
        raw = client.search(availability=1, imageFlag=1, **params)
    except rakuten.RakutenError as e:
        state["errors"] += 1
        print(f"warning: {label}: {e}", file=sys.stderr)
        if state["errors"] > max(3, MAX_ERROR_SHARE * total):
            raise
        return []
    return [it for it in (rakuten.normalize(x) for x in raw) if it]


def collect(c: dict, client: rakuten.Client, limit_pairs: int | None = None, now: datetime | None = None) -> dict:
    pairs = ct.pages(c)[:limit_pairs] if limit_pairs else ct.pages(c)
    filters = c["filters"]
    total = sum(len(p["ideas"]) for p in pairs)
    state = {"errors": 0}
    out_pairs, nonempty, thin = {}, 0, []
    for p in pairs:
        key = ct.pair_key(p)
        pool = [[] for _ in p["ideas"]]
        for i, idea in enumerate(p["ideas"]):
            pool[i] = _search(client, f"{key} idea {i}", state, total, keyword=idea["query"], hits=HITS)
        everything = [it for lst in pool for it in lst]
        # budget tiers that are still short get a price-bounded search with the page's first idea
        tiers = {}
        for t in p["tiers"]:
            tier = c["tiers"][t]
            items = pick(everything, tier, filters, recipient=p.get("recipient"))
            extra = 0
            for idea in p["ideas"]:
                if len(items) >= TIER_MIN or extra >= TIER_EXTRA_REQUESTS:
                    break
                everything += _search(client, f"{key} tier {t}", state, total, **_tier_params(idea["query"], tier))
                extra += 1
                items = pick(everything, tier, filters, recipient=p.get("recipient"))
            tiers[t] = items
        used: set = set()
        ideas_out = []
        for i, idea in enumerate(p["ideas"]):
            items = pick(pool[i], None, filters, limit=IDEA_ITEMS, recipient=p.get("recipient"), exclude=used, must=idea.get("must"), never=idea.get("not"))
            if len(items) < IDEA_MIN:                        # too few that are really of this kind: other searches, sorted by how many reviews they have
                for q in extra_queries(idea, p.get("recipient")):
                    more = pick(_search(client, f"{key} idea {i} extra", state, total, keyword=q, hits=HITS, sort="-reviewCount"), None, filters,
                                limit=IDEA_ITEMS - len(items), recipient=p.get("recipient"), exclude=used | {x["code"] for x in items}, must=idea.get("must"), never=idea.get("not"))
                    items += more
                    if len(items) >= IDEA_MIN:
                        break
            used |= {it["code"] for it in items}
            ideas_out.append({k: idea[k] for k in ("label", "type", "query", "why", "must") if k in idea} | {"items": items})
        out_pairs[key] = {"ideas": ideas_out, "tiers": tiers}
        count = len({it["code"] for i in ideas_out for it in i["items"]} | {it["code"] for lst in tiers.values() for it in lst})
        nonempty += count > 0
        if count < 8:
            thin.append((key, count))
    if pairs and nonempty < MIN_PAIR_SHARE * len(pairs):
        raise rakuten.RakutenError(f"only {nonempty} of {len(pairs)} pages have any product; not using this fetch")
    portrait = []
    try:
        for x in client.search(shopCode=PORTRAIT_SHOP, hits=HITS, availability=1):
            item = rakuten.normalize(x)
            if item:
                portrait.append(item)
    except rakuten.RakutenError as e:
        print(f"warning: portrait shop: {e}", file=sys.stderr)
    now = now or datetime.now(JST)
    if thin:
        print("pages with fewer than 8 products:", ", ".join(f"{k}={n}" for k, n in thin), file=sys.stderr)
    return {"version": 2, "fetched_at": now.isoformat(timespec="seconds"), "pairs": out_pairs, "portrait": portrait, "likes": collect_likes(c, client, state),
            "stats": {"requests": client.calls, "pages": len(pairs), "pages_with_products": nonempty, "thin_pages": len(thin), "errors": state["errors"]}}


CANDIDATES_PER_IDEA = 15
CANDIDATES_MIN = 12       # an idea with fewer clean products than this gets more searches
CANDIDATES_EXTRA = 3      # at most this many extra keyword searches per idea


def candidates(c: dict, client: rakuten.Client, limit_pairs: int | None = None, now: datetime | None = None, existing: dict | None = None) -> dict:
    """The shortlist the editors (Claude and Codex) choose the real picks from: per page and idea, the best fitting products of keyword searches.
    Each idea is searched twice (default order and most reviews first); an idea that still has too few clean products is topped up with the
    page's other keywords.  Written by hand-triggered runs (data/yorokobu_candidates.json); the daily job only refreshes the products that were picked."""
    pairs = ct.pages(c)[:limit_pairs] if limit_pairs else ct.pages(c)
    total = sum(len(p["ideas"]) for p in pairs) * 3
    state = {"errors": 0}
    out, thin = {}, []
    done = (existing or {}).get("pairs", {})
    for p in pairs:
        key = ct.pair_key(p)
        if key in done:          # new-only run: pages that already have a shortlist keep it
            out[key] = done[key]
            continue
        used: set = set()
        lists = []
        for i, idea in enumerate(p["ideas"]):
            found: dict[str, dict] = {}

            def add(keyword: str, **extra) -> None:
                for it in _search(client, f"{key} idea {i}", state, total, keyword=keyword, hits=HITS, **extra):
                    found.setdefault(it["code"], it)

            add(idea["query"])
            add(idea["query"], sort="-reviewCount")
            top = pick(list(found.values()), None, c["filters"], limit=CANDIDATES_PER_IDEA, per_shop=3, recipient=p.get("recipient"), exclude=used)
            tried = {idea["query"]}
            for kw in [*p.get("keywords", []), idea["label"]]:
                if len(top) >= CANDIDATES_MIN or len(tried) > CANDIDATES_EXTRA:
                    break
                if kw not in tried:
                    tried.add(kw)
                    add(kw)
                    top = pick(list(found.values()), None, c["filters"], limit=CANDIDATES_PER_IDEA, per_shop=3, recipient=p.get("recipient"), exclude=used)
            if len(top) < CANDIDATES_MIN:
                thin.append((key, i, len(top)))
            used |= {it["code"] for it in top}
            lists.append(top)
        out[key] = lists
    now = now or datetime.now(JST)
    if thin:
        print(f"ideas with fewer than {CANDIDATES_MIN} candidates: {len(thin)}", file=sys.stderr)
    return {"version": 1, "fetched_at": now.isoformat(timespec="seconds"), "pairs": out,
            "stats": {"requests": client.calls, "errors": state["errors"], "thin_ideas": len(thin), "thin": [f"{k}#{i}={n}" for k, i, n in thin]}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", action="store_true", help="write the editors shortlist instead of the page data")
    ap.add_argument("--out", default="out/yorokobu_items.json")
    ap.add_argument("--limit-pairs", type=int)
    ap.add_argument("--plan", action="store_true", help="count the first-pass requests and exit")
    ap.add_argument("--new-only", action="store_true", help="with --candidates: keep the shortlist of pages that already have one (--out is read first)")
    a = ap.parse_args()
    ct.require_private()
    c = ct.load()
    if a.plan:
        reqs = plan(c)
        print(f"{len(c['pairs'])} pages, {len(reqs)} first-pass requests (plus tier top-ups), about {len(reqs) * 1.2 / 60:.0f}+ minutes")
        return
    app_id, key = os.environ.get("RAKUTEN_APP_ID"), os.environ.get("RAKUTEN_ACCESS_KEY")
    if not (app_id and key):
        sys.exit("RAKUTEN_APP_ID / RAKUTEN_ACCESS_KEY are not set")
    cfg = json.loads((ROOT / "sites" / "yorokobu" / "config.json").read_text(encoding="utf-8"))
    client = rakuten.Client(app_id, key, referer=cfg["site_url"].rstrip("/") + "/", affiliate_id=cfg["rakuten_affiliate_id"])
    existing = None
    if a.candidates and a.new_only and Path(a.out).exists():
        existing = json.loads(Path(a.out).read_text(encoding="utf-8"))
    data = candidates(c, client, a.limit_pairs, existing=existing) if a.candidates else collect(c, client, a.limit_pairs)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(data["stats"]))


if __name__ == "__main__":
    main()
