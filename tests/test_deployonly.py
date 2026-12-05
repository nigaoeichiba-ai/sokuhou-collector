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


if __name__ == "__main__":
    unittest.main()
