"""Cloud watchdog (2026-10-15): finds out, without the owner's PC, that a site or the PC-side routines stopped.

Run by .github/workflows/office-watch.yml every hour and after every deploy-sites run.  It reads only public pages and the repository's own commit list, writes
watch_report.md (the issue body) and watch.json, and always exits 0: the workflow decides what to do with the problems.

What it checks (every threshold was set against the live data of 2026-10-15):
  - each site's top page answers 200 and has an <h1>;
  - each sitemap.xml's newest lastmod is at most 2 days old (the data sites are rebuilt by Actions every day: a stale sitemap = collection or deploy stopped);
    saichin-sokuho.com instead: "as_of" of its published data file, the day its build fetched the ministry's table (its lastmod is the day a page's content changed, which may be weeks ago);
  - yorokobu-present.com/picks/ shows today's or yesterday's date (written by the owner's PC every morning: a stale one = the PC routines stopped);
  - the owner's account made a commit to main in the last 36 hours (the routines commit every day; the bot's data commits do not count);
  - (2026-10-16) a change that touches a site is live within 2 hours: each site publishes the commit it was built from (/deployed-sha.txt); the commits after it that
    touch the site's files must not be older than 2 hours, else the deploy is started again by hand (watch.json "heal"), and a deploy run that has run for 150
    minutes is reported.
What it could not read is listed as 確認できなかったこと and never counted as fine.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import urllib.request

from sokuhou import deployplan

JST = dt.timezone(dt.timedelta(hours=9))
SITES = ["saichin-sokuho.com", "kuma-sokuho.com", "yorokobu-present.com", "minna-no-illust.com"]
SITEMAP_MAX_AGE_DAYS = 2
PICKS_MAX_AGE_DAYS = 1
# sites whose lastmod says when a page's content changed, not when the site was last built: read the date the build itself publishes (2026-12-20, issue #79)
DATA_STAMPS = {"saichin-sokuho.com": ("/data/minimum-wage.json", "as_of")}
HUMAN_COMMIT_MAX_HOURS = 36
BOT_NAMES = ("sokuhou-bot", "github-actions[bot]")
REPO = "nigaoeichiba-ai/sokuhou-collector"
UA = {"User-Agent": "Mozilla/5.0 (compatible; MACS-office-watch/1.0)"}

# --- deploy lag (the same ownership rules as the Gate step of deploy.yml; test_office_watch checks that the two agree) ---
LAG_MINUTES = 120
STUCK_RUN_MINUTES = 150
BACKOFF_MINUTES = (10, 20, 40, 60, 90, 120)   # the wait before the next automatic try, after the 1st, 2nd, ... failed deploy of a site in a row
MAX_FAILURES_IN_A_ROW = 6
REGISTER = deployplan.load_registry()   # data/sites.json: the ownership rules are the plan's of deploy.yml, one place (2026-10-18)
DEPLOY_SITES = {name: site["domain"] for name, site in REGISTER["sites"].items() if site.get("watch", True)}   # atomou is behind a password: nothing to read
DEPLOY_TRIGGERS = deployplan.SKIPPABLE
ACTIVE = ("in_progress", "queued", "waiting", "pending", "requested")


def fetch(url: str, headers: dict | None = None, tries: int = 2) -> str:
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={**UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.status != 200:
                    raise OSError(f"HTTP {r.status}")
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001 - every failure is reported, none is hidden
            last = e
    raise OSError(f"{url}: {last}")


def newest_lastmod(sitemap: str) -> dt.date | None:
    days = re.findall(r"<lastmod>\s*(\d{4}-\d{2}-\d{2})", sitemap)
    return max((dt.date.fromisoformat(d) for d in days), default=None)


def data_stamp(text: str, key: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(json.loads(text)[key])[:10])
    except (ValueError, KeyError, TypeError):
        return None


def newest_japanese_date(html: str) -> dt.date | None:
    found = []
    for y, m, d in re.findall(r"(20\d\d)年(\d{1,2})月(\d{1,2})日", html):
        try:
            found.append(dt.date(int(y), int(m), int(d)))
        except ValueError:
            continue
    return max(found, default=None)


def owner_of(path: str) -> str:
    return deployplan.owner_of(path, REGISTER)


def touches(site: str, files: list[str]) -> bool:
    """Does a push with these files redeploy `site`?  (what the push trigger and the plan of deploy.yml decide; a change of the register file itself is not counted
    here: the plan publishes only the sites whose entry changed, which this list of file names cannot tell)"""
    return deployplan.touches(site, files, REGISTER, changed_entries=set())


def lag_minutes(site: str) -> int:
    return int(REGISTER["sites"][site].get("lag_minutes", LAG_MINUTES))


def site_state(site: str, runs: list) -> dict:
    """What the recent deploy runs say about one site: is a job of it running or waiting, how many of its deploys failed in a row (newest first, a success ends the count,
    cancelled and skipped jobs say nothing), when the last of them failed and in which step.  A run without job detail that is active may be this site's: then it counts as busy."""
    busy, streak, counting, last_fail, cause = False, 0, True, None, ""
    for r in runs:
        jobs = r.get("jobs")
        if jobs is None:
            if r["status"] in ACTIVE:
                busy = True
            continue
        for j in jobs:
            if j["site"] != site:
                continue
            if j["status"] in ACTIVE:
                busy = True
            elif counting and j.get("conclusion") == "failure":
                streak += 1
                last_fail = last_fail or j.get("completed")
                cause = cause or j.get("failed_step", "")
            elif counting and j.get("conclusion") == "success":
                counting = False
    return {"busy": busy, "streak": streak, "last_fail": last_fail, "cause": cause}


def backoff_minutes(streak: int) -> int:
    return BACKOFF_MINUTES[min(streak, len(BACKOFF_MINUTES)) - 1] if streak > 0 else 0


def deploy_lag(now: dt.datetime, served: dict, commits_after, runs: list) -> dict:
    """served: {site: commit id the live site was built from, or None}; commits_after(sha) -> [{'sha','time','files'}] oldest first, or None when unreadable;
    runs: [{'status','event','created','jobs'?}] of deploy-sites, newest first (jobs: [{'site','status','conclusion','completed','failed_step'}]).

    The guarantee (owner, 2026-10-18): no site stays behind main for long.  A site is stale when a change that concerns it is older than its limit (2 hours, yorokobu 3: the
    register's lag_minutes) and the live commit is still older.  A stale site is deployed again, that site only, when no job of it is running or waiting; after a failed deploy of
    it the next try waits 10, 20, 40, 60, 90, 120 minutes, and after 6 failures in a row nothing more is started: that is reported with the step that failed.
    Returns problems / unverified / ok / heal (the sites to deploy again) / stale (one record per stale site, for the log)."""
    out = {"problems": [], "unverified": [], "ok": [], "heal": [], "stale": []}
    active = [r for r in runs if r["status"] in ACTIVE]
    for r in active:
        mins = (now - r["created"]).total_seconds() / 60
        if r["status"] == "in_progress" and mins > STUCK_RUN_MINUTES:
            out["problems"].append(f"deploy-sites の実行が {mins:.0f} 分続いています(目安は {STUCK_RUN_MINUTES} 分まで)。GitHub の Actions で、どのジョブが長いか確認が必要です")
    for site, domain in DEPLOY_SITES.items():
        sha = served.get(site)
        if not sha:
            out["unverified"].append(f"{domain}: 公開中のコミット(/deployed-sha.txt)がまだ読めません。次の公開のあとに現れます")
            continue
        commits = commits_after(sha)
        if commits is None:
            out["unverified"].append(f"{domain}: 公開中のコミット {sha[:8]} 以降の変更を GitHub から読めませんでした")
            continue
        waiting = [c for c in commits if touches(site, c["files"])]
        if not waiting:
            out["ok"].append(f"{domain}: 公開は最新です(公開中のコミット {sha[:8]}。これ以降、このサイトに関わる変更はありません)")
            continue
        oldest = min(c["time"] for c in waiting)
        age = (now - oldest).total_seconds() / 60
        limit = lag_minutes(site)
        if age <= limit:
            out["ok"].append(f"{domain}: 公開待ちの変更が {len(waiting)} 件(最古で {age:.0f} 分前。{limit} 分までは通常の待ち)")
            continue
        st = site_state(site, runs)
        why = f"最後の失敗: {st['cause']}" if st["cause"] else "最後の失敗の記録なし"
        out["problems"].append(f"{domain}: 公開されていない変更が {len(waiting)} 件あり、最古は {age:.0f} 分前です(目安は {limit} 分まで。連続失敗 {st['streak']} 回。{why})")
        record = {"site": site, "domain": domain, "waiting": len(waiting), "age_minutes": round(age), "limit_minutes": limit, "busy": st["busy"],
                  "failures_in_a_row": st["streak"], "last_failure": st["cause"], "action": ""}
        if st["busy"]:
            record["action"] = "wait: a job of this site is running or waiting"
            out["unverified"].append(f"{domain}: このサイトのデプロイが実行中または待機中のため、自動の再公開はまだ行いません")
        elif st["streak"] >= MAX_FAILURES_IN_A_ROW:
            record["action"] = "gave up: failed %d times in a row" % st["streak"]
            out["problems"].append(f"{domain}: 自動の再公開は {st['streak']} 回続けて失敗したので、これ以上は行いません。{why}。人の確認が必要です")
        elif st["streak"] and st["last_fail"] and (now - st["last_fail"]).total_seconds() / 60 < backoff_minutes(st["streak"]):
            wait = backoff_minutes(st["streak"]) - (now - st["last_fail"]).total_seconds() / 60
            record["action"] = f"cool down: next try in {wait:.0f} minutes"
            out["unverified"].append(f"{domain}: 直前のデプロイが失敗(連続 {st['streak']} 回)したため、あと {wait:.0f} 分あけてから再公開します")
        else:
            record["action"] = "deploy again"
            out["heal"].append(site)
        out["stale"].append(record)
    return out


def check(now: dt.datetime, get=fetch, commits=None, deploy=None) -> dict:
    """Return {'problems': [...], 'unverified': [...], 'ok': [...]}.  `get`, `commits` and `deploy` (the result of deploy_lag) are replaced in the tests."""
    today = now.astimezone(JST).date()
    out = {"problems": [], "unverified": [], "ok": [], "heal": [], "stale": []}
    if deploy is not None:
        for k in ("problems", "unverified", "ok", "heal", "stale"):
            out[k].extend(deploy[k])

    for site in SITES:
        try:
            top = get(f"https://{site}/")
            if "<h1" not in top:
                out["problems"].append(f"{site}: トップページに見出し(h1)がありません。公開されたページが壊れている可能性があります")
            else:
                out["ok"].append(f"{site}: トップページは開きます")
        except OSError as e:
            out["problems"].append(f"{site}: トップページが開きません({e})")
            continue
        path, key = DATA_STAMPS.get(site, ("/sitemap.xml", None))
        what = "公開データの取得日" if key else "sitemap の最新の日付"
        try:
            text = get(f"https://{site}{path}")
            newest = data_stamp(text, key) if key else newest_lastmod(text)
            if newest is None:
                out["unverified"].append(f"{site}: {path} に日付がなく、更新の新しさを確認できませんでした")
            elif (today - newest).days > SITEMAP_MAX_AGE_DAYS:
                out["problems"].append(f"{site}: {what}が {newest}({(today - newest).days}日前)です。毎日の自動更新か公開が止まっている可能性があります")
            else:
                out["ok"].append(f"{site}: {what}は {newest}")
        except OSError as e:
            out["unverified"].append(f"{site}: {path} を読めませんでした({e})")

    try:
        newest = newest_japanese_date(get("https://yorokobu-present.com/picks/"))
        if newest is None:
            out["unverified"].append("yorokobu-present.com/picks/: 日付を読み取れませんでした")
        elif (today - newest).days > PICKS_MAX_AGE_DAYS:
            out["problems"].append(f"yorokobu-present.com/picks/ の最新の日付が {newest} です。毎朝の「今日のおすすめ」が{(today - newest).days}日分たまっていない=パソコン側の定期実行が止まっている可能性があります")
        else:
            out["ok"].append(f"yorokobu-present.com/picks/ の最新の日付は {newest}")
    except OSError as e:
        out["unverified"].append(f"yorokobu-present.com/picks/ を読めませんでした({e})")

    if commits is None:
        out["unverified"].append("コミットの履歴を取得できませんでした")
    else:
        human = [c for c in commits if c["author"] not in BOT_NAMES]
        if not human:
            out["problems"].append(f"直近{HUMAN_COMMIT_MAX_HOURS}時間に、オーナーのアカウントのコミットがありません。パソコン側の定期実行(毎日コミットする)が止まっている可能性があります")
        else:
            newest_c = max(c["time"] for c in human)
            out["ok"].append(f"オーナーのアカウントの最新のコミット: {newest_c.astimezone(JST):%m-%d %H:%M}")
    return out


def recent_commits(now: dt.datetime, token: str | None) -> list[dict] | None:
    since = (now - dt.timedelta(hours=HUMAN_COMMIT_MAX_HOURS)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        data = json.loads(fetch(f"https://api.github.com/repos/{REPO}/commits?sha=main&since={since}&per_page=100", headers))
    except (OSError, ValueError):
        return None
    return [{"author": (c.get("commit", {}).get("author", {}) or {}).get("name", ""),
             "time": dt.datetime.fromisoformat(c["commit"]["committer"]["date"].replace("Z", "+00:00"))} for c in data]


def _api(path: str, token: str | None):
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return json.loads(fetch(f"https://api.github.com{path}", headers))


def read_served() -> dict:
    out = {}
    for site, domain in DEPLOY_SITES.items():
        try:
            text = fetch(f"https://{domain}/deployed-sha.txt").strip()
            out[site] = text if re.fullmatch(r"[0-9a-f]{40}", text) else None
        except OSError:
            out[site] = None
    return out


def make_commits_after(token: str | None):
    def commits_after(sha: str):
        try:
            cmp_ = _api(f"/repos/{REPO}/compare/{sha}...main", token)
            rows = []
            for c in cmp_.get("commits", [])[:60]:
                detail = _api(f"/repos/{REPO}/commits/{c['sha']}", token)
                rows.append({"sha": c["sha"], "files": [f["filename"] for f in detail.get("files", [])],
                             "time": dt.datetime.fromisoformat(detail["commit"]["committer"]["date"].replace("Z", "+00:00"))})
            return rows
        except (OSError, ValueError, KeyError):
            return None
    return commits_after


def _parse_time(text: str | None):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")) if text else None


def read_runs(token: str | None) -> list[dict]:
    """The recent deploy-sites runs with the jobs of each (the site of a job comes from its name 'deploy (site, domain, ...)'; the step that failed is kept)."""
    try:
        data = _api(f"/repos/{REPO}/actions/workflows/deploy.yml/runs?per_page=20", token)
    except (OSError, ValueError):
        return []
    runs = []
    for i, r in enumerate(data.get("workflow_runs", [])):
        row = {"status": r["status"], "event": r["event"], "created": _parse_time(r["created_at"]), "jobs": None}
        if i < 14 or r["status"] in ACTIVE:
            try:
                jobs = []
                for j in _api(f"/repos/{REPO}/actions/runs/{r['id']}/jobs?per_page=100", token).get("jobs", []):
                    m = re.match(r"deploy \((\w+),", j.get("name", ""))
                    if not m:
                        continue
                    failed = next((s["name"] for s in j.get("steps", []) if s.get("conclusion") == "failure"), "")
                    jobs.append({"site": m.group(1), "status": j["status"], "conclusion": j.get("conclusion"), "completed": _parse_time(j.get("completed_at")),
                                 "failed_step": re.sub(r"\s*\(.*", "", failed)[:60]})
                row["jobs"] = jobs
            except (OSError, ValueError, KeyError):
                row["jobs"] = None
        runs.append(row)
    return runs


def report(result: dict, now: dt.datetime, test: bool = False) -> str:
    lines = [f"# 見張りの結果 {now.astimezone(JST):%Y-%m-%d %H:%M} JST", ""]
    if test:
        lines += ["**これは通知のテストです。** 届いたことを確認したら、このイシューは次の見張り(1時間以内)で自動的に閉じます。", ""]
    if result["problems"]:
        lines += ["## おかしいところ", *[f"- {p}" for p in result["problems"]], ""]
    if result.get("heal"):
        lines += ["## 自動で再公開を依頼しました", *[f"- {DEPLOY_SITES[h]}(deploy-sites を、このサイトだけ、実際に公開する設定で起動)" for h in result["heal"]], ""]
    if result.get("stale"):
        lines += ["## 公開が遅れているサイト(記録)", "| サイト | 最古の未公開の変更 | 目安 | 連続失敗 | 最後の失敗の工程 | 見張りの判断 |", "|---|---|---|---|---|---|",
                  *[f"| {x['domain']} | {x['age_minutes']} 分前({x['waiting']} 件) | {x['limit_minutes']} 分 | {x['failures_in_a_row']} | {x['last_failure'] or '-'} | {x['action']} |" for x in result["stale"]], ""]
    if result["unverified"]:
        lines += ["## 確認できなかったこと(問題なしとは扱っていません)", *[f"- {p}" for p in result["unverified"]], ""]
    lines += ["## 確認できたこと", *[f"- {p}" for p in result["ok"]], "",
              "---", "GitHub Actions の office-watch(予約は毎時だが、GitHub が実際に動かすのは数時間に1回。デプロイのあとにも動く)が自動で書いています。直ったことを確認すると、自動で閉じます。",
              "パソコンが止まっていたときは、パソコンが起きれば定期実行が遅れて動きます。"]
    return "\n".join(lines) + "\n"


def main() -> int:
    now = dt.datetime.now(dt.timezone.utc)
    test = os.environ.get("WATCH_TEST") == "true"
    token = os.environ.get("GITHUB_TOKEN")
    try:
        deploy = deploy_lag(now, read_served(), make_commits_after(token), read_runs(token))
    except Exception as e:  # noqa: BLE001 - a failure here must show up in the report, never stop the other checks
        deploy = {"problems": [], "unverified": [f"公開の遅れの確認に失敗しました({e})"], "ok": [], "heal": []}
    result = check(now, commits=recent_commits(now, token), deploy=deploy)
    if test:
        result["problems"].insert(0, "通知のテスト: 本当の異常ではありません")
    with open("watch_report.md", "w", encoding="utf-8") as f:
        f.write(report(result, now, test))
    with open("watch.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(report(result, now, test))
    return 0


if __name__ == "__main__":
    sys.exit(main())
