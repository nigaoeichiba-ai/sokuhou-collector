"""sokuhou.deployonly: which sites a merged pull request concerns (the `only` of the dispatch started by merge-and-deploy.yml).

It must give the same answer as the push-triggered plan: the tests run the register of tests/fixtures/deploy_sites.json (a fixed snapshot) through deployplan.relevant_files
and compare.  Negative cases: a change that no site watches deploys nothing (a dispatch without `only` would build every site), and a shared file is never narrowed to one site.
"""
import json
import unittest
from pathlib import Path

from sokuhou import deployonly, deployplan

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "deploy_sites.json"
WF = ROOT / ".github" / "workflows"


class DispatchPlan(unittest.TestCase):
    def setUp(self):
        self.reg = deployplan.load_registry(FIXTURE, env={"ATOMOU_BUILD_FLAG": "--release", "ATOMOU_PROBE": "/assets/catalog.json"})
        self.names = list(self.reg["sites"])

    def own_file(self, name):
        return next(f for f in (f"sites/{name}/x.json", f"sites/{name}/content/x.json", f"data/{name}/x.json") if deployplan.owner_of(f, self.reg) == name)

    def test_one_sites_file_gives_that_site_only(self):
        n = self.names[1]
        self.assertEqual(deployonly.dispatch_plan([self.own_file(n)], self.reg), [n])

    def test_two_sites_files_give_both_in_register_order(self):
        a, b = self.names[3], self.names[1]
        self.assertEqual(deployonly.dispatch_plan([self.own_file(a), self.own_file(b)], self.reg), [b, a])

    def test_a_file_no_site_watches_deploys_nothing(self):
        self.assertEqual(deployonly.dispatch_plan(["README.md", "docs/a.md", ".github/workflows/notify.yml"], self.reg), [])
        self.assertEqual(deployonly.dispatch_plan([], self.reg), [])

    def test_a_shared_file_is_never_narrowed(self):
        for f in ("sokuhou/adgate.py", "data/ad_code_hashes.json", ".github/workflows/deploy.yml"):
            self.assertEqual(deployonly.dispatch_plan([f], self.reg), ["*"], f)

    def test_the_answer_is_the_planned_relevance_not_a_second_rule(self):
        files = [self.own_file(n) for n in self.names[:3]] + ["README.md"]
        want = [n for n in self.names if deployplan.relevant_files(n, files, self.reg, None)]
        self.assertEqual(deployonly.sites_for(files, self.reg), want)

    def test_every_site_concerned_is_one_run_for_all(self):
        files = [self.own_file(n) for n in self.names]
        self.assertEqual(deployonly.dispatch_plan(files, self.reg), ["*"])


class Workflows(unittest.TestCase):
    """The shape that matters for safety (the real behaviour was tried in the test repository sokuhou-gate-test, 2026-12-06)."""

    def text(self, name):
        return (WF / name).read_text(encoding="utf-8")

    def test_the_files_exist_and_parse(self):
        import yaml
        for n in ("pr-check.yml", "auto-pr.yml", "merge-and-deploy.yml"):
            self.assertIsInstance(yaml.safe_load(self.text(n)), dict, n)

    def test_the_check_is_named_check_and_runs_on_the_branch_push(self):
        import yaml
        d = yaml.safe_load(self.text("pr-check.yml"))
        self.assertEqual(d["name"], "check")
        self.assertIn("check", d["jobs"])
        on = d.get("on", d.get(True))
        self.assertIn("pr/**", on["push"]["branches"])

    def test_merge_and_deploy_never_runs_the_branch_code(self):
        t = self.text("merge-and-deploy.yml")
        self.assertIn("ref: main", t)                       # the trusted checkout
        self.assertNotIn("head_sha }}\n          fetch", t)
        self.assertNotIn("ref: ${{ github.event.workflow_run.head", t)
        self.assertIn("concurrency:", t)
        self.assertIn("-f deploy=true", t)
        self.assertIn("deployonly", t)

    def test_merge_and_deploy_uses_only_the_workflow_token(self):
        for n in ("pr-check.yml", "auto-pr.yml", "merge-and-deploy.yml"):
            t = self.text(n)
            self.assertNotIn("secrets.", t.replace("secrets.GITHUB_TOKEN", ""), n)

    def test_auto_pr_only_opens_the_pull_request(self):
        self.assertNotIn("gh pr merge", self.text("auto-pr.yml"))


class DataOnlyRoute(unittest.TestCase):
    """The dispatch route (a data workflow starts the check by workflow_dispatch): only plain data files may be merged by it."""
    def refused(self, *files):
        return deployonly.data_only_refused(list(files))

    def test_plain_data_files_pass(self):
        self.assertEqual(self.refused("data/kuma_x.json", "data/yorokobu_ask_stats.json", "data/ok/y.json"), [])

    def test_negative_every_kind_of_non_data_file_is_refused(self):
        bad = ["data/sites.json", "data/ad_code_hashes.json", "data/ad_gate_sites.json", "data/rakuten_link_codes.json", "data/linkage/baseline_trend.json",
               ".github/workflows/deploy.yml", ".github/workflows/x.yml", "sokuhou/a.py", "sites/kuma/b.py", "tests/t.py", "data/../sokuhou/a.py", "requirements.txt"]
        self.assertEqual(self.refused(*bad), bad)

    def test_the_gates_protected_files_are_all_refused(self):
        from sokuhou import adgate
        self.assertEqual(self.refused(*adgate.PROTECTED), list(adgate.PROTECTED))

    def test_one_bad_file_among_good_ones_refuses_it_alone(self):
        self.assertEqual(self.refused("data/a.json", "sokuhou/b.py", "data/c.json"), ["sokuhou/b.py"])

    def test_the_merge_workflow_guards_the_data_branches(self):
        t = (WF / "merge-and-deploy.yml").read_text(encoding="utf-8")
        self.assertIn('pr/data-*)', t)
        self.assertIn("--data-only", t)
        self.assertLess(t.index("--data-only"), t.index('gh pr merge "$number"'))   # the guard comes before the merge
        self.assertIn("github.event.workflow_run.event == 'push'", t)                 # the push route stays the only route
        self.assertNotIn("workflow_dispatch:", t)

    def test_the_gate_workflow_does_not_widen_the_guard_by_branch_name(self):
        """A branch that is not pr/data-* is judged by the repository rules (code owners), not by this guard: the guard must not skip a data-looking branch."""
        t = (WF / "merge-and-deploy.yml").read_text(encoding="utf-8")
        self.assertEqual(t.count("--data-only"), 1)
        self.assertIn("exit 1", t[t.index("--data-only"):t.index('gh pr merge "$number"')])


    def test_ask_stats_writes_nothing_to_the_repository(self):
        """D57 option B: the counters go to the server's private folder; a push from this workflow would be refused by the repository rules."""
        t = (WF / "yorokobu-ask-stats.yml").read_text(encoding="utf-8")
        self.assertIn("contents: read", t)
        self.assertNotIn("contents: write", t)
        for needle in ("git push", "git commit", "git add"):
            self.assertNotIn(needle, t)
        self.assertIn("privatedata push yorokobu_ask_pop.json yorokobu_ask_stats.json", t)
        self.assertIn("only=yorokobu", t)
        from sites.yorokobu import privatedata
        self.assertIn("yorokobu_ask_stats.json", privatedata.FILES)


    def test_code_owners_list_every_protected_file(self):
        """The owner's review is what keeps a branch that is not pr/data-* from changing the gate (the guard only judges pr/data-*): a file of adgate.PROTECTED that CODEOWNERS forgets is unprotected."""
        from sokuhou import adgate
        owners = (WF.parent / "CODEOWNERS").read_text(encoding="utf-8")
        listed = {ln.split()[0].lstrip("/") for ln in owners.splitlines() if ln.strip() and not ln.startswith("#")}
        for f in adgate.PROTECTED:
            self.assertIn(f, listed | {".github/"} if f.startswith(".github/") else listed, f)
        self.assertIn(".github/", listed)
        self.assertIn("data/linkage/", listed)
        self.assertIn("data/sites.json", listed)

    def test_data_workflows_publish_by_pull_request_with_the_environment_key(self):
        for n in ("daily.yml", "kuma-live.yml"):
            t = (WF / n).read_text(encoding="utf-8")
            self.assertIn("contents: read", t, n)
            self.assertNotIn("contents: write", t, n)
            self.assertIn("environment: data-publish", t, n)
            self.assertIn("secrets.DATA_DEPLOY_KEY", t, n)
            self.assertIn("pr/data-", t, n)
            self.assertNotIn("git pull --rebase", t, n)
            self.assertEqual(t.count("git push"), t.count('git push "git@github.com:'), n)       # a push only to the ssh address, with the key of the Environment
            self.assertIn("StrictHostKeyChecking=yes", t, n)
        self.assertNotIn("gh workflow run", (WF / "kuma-live.yml").read_text(encoding="utf-8"))    # merge-and-deploy starts the deploy

    def test_the_check_runs_on_the_push_of_a_pr_branch_only(self):
        t = (WF / "pr-check.yml").read_text(encoding="utf-8")
        head = t.split("permissions:")[0]
        self.assertIn('branches: ["pr/**"]', head)
        self.assertNotIn("pull_request:", head.split("on:")[1])     # a second, pending "check" of the pull_request event would not satisfy the rule


if __name__ == "__main__":
    unittest.main()
