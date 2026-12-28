from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from draft_large_change import W6_NEED, full_coverage, git, qualify_delta, w6_checkpoint, w6_path_plan
from draft_trusted_manifest import Rejected
from safety_checks import triggers, yaml

ROOT = Path(__file__).resolve().parents[2]


def tree_reader(repo):
    """Fixture adapter with the direct GitHub API shape, using local direct objects."""
    def get(oid):
        entries = []
        for row in git(repo, "ls-tree", "-z", oid).split(b"\0")[:-1]:
            metadata, path = row.split(b"\t", 1)
            mode, kind, blob = metadata.decode("ascii").split()
            entries.append({"path": path.decode(), "mode": mode, "type": kind, "sha": blob})
        return {"sha": oid, "truncated": False, "tree": entries}
    return get


class LargeChange(unittest.TestCase):
    def test_302_exact_entries_with_last_path_and_intermediate_tree_proofs(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)

            def commit(msg):
                git(repo, "add", "-A")
                git(repo, "-c", "user.name=Synthetic", "-c", "user.email=fixture@example.invalid", "commit", "-qm", msg)
                return git(repo, "rev-parse", "HEAD").decode().strip()

            git(repo, "init", "--quiet")
            (repo / "README").write_text("immutable\n")
            base = commit("base")
            names = [f"aaa/file-{i:03}.tf" for i in range(301)] + ["infra/root/main.tf"]
            for name in names:
                p = repo / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(name + "\n")
            head = commit("candidate")
            expected = {}
            for path in names:
                raw = (repo / path).read_bytes()
                oid = git(repo, "rev-parse", head + ":" + path).decode().strip()
                expected[path] = dict(status="A", mode="100644", blob=oid, sha256=hashlib.sha256(raw).hexdigest(),
                                      writer="PR-C")
            get = tree_reader(repo)
            owners = dict.fromkeys(names, "PR-C")
            record = qualify_delta(repo, base, head, get, expected, writers=owners)
            self.assertEqual(record["path_count"], 302)
            plan = w6_path_plan(record["changed_paths"], {"push":{"branches":["main"], "paths":["infra/**"]},
                                                           "workflow_dispatch":{}}, historical=True, result_head=head,
                                result_tree=record["head_tree"])
            self.assertEqual(plan["matches"], ["infra/root/main.tf"])
            self.assertEqual(w6_checkpoint(plan, None), "HOLD_W6_MISSING")
            with self.assertRaisesRegex(Rejected, "manifest-completeness"):
                qualify_delta(repo, base, head, get, {k: v for k, v in expected.items() if k != names[-1]}, writers=owners)
            with self.assertRaisesRegex(Rejected, "manifest-object-mismatch"):
                changed = {**expected, names[-1]:dict(expected[names[-1]], sha256="a"*64)}
                qualify_delta(repo, base, head, get, changed, writers=owners)

            def missing(oid):
                response = get(oid)
                if any(row["path"] == "root" for row in response["tree"]):
                    response["tree"].pop()
                return response

            for reader, reason in ((missing, "directory-tree-hash-or-bound"),
                                   (lambda oid:dict(get(oid), truncated=True), "directory-tree-truncated")):
                with self.subTest(reason=reason), self.assertRaisesRegex(Rejected, reason):
                    qualify_delta(repo, base, head, reader, expected, writers=owners)
            with self.assertRaisesRegex(Rejected, "manifest-writer-mismatch"):
                qualify_delta(repo, base, head, get, expected, writers={**owners, names[-1]:"PR-S"})
            (repo / "README").unlink()
            with self.assertRaisesRegex(Rejected, "delete-or-mode-needs-qualification"):
                qualify_delta(repo, base, commit("delete"), get,
                              {**expected, "README":dict(expected[names[0]], status="D")},
                              writers={**owners, "README":"PR-C"})

    def test_prefixed_names_tree_sort_and_nested_mode_keep_git_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            git(p, "init", "--quiet")
            (p / "foo").mkdir()
            for name in ["foo.bar", "foo/a", "foo0"]:
                (p / name).write_text(name)
            git(p, "add", "-A")
            from draft_large_change import independent_tree, local_tree
            tree = git(p, "write-tree").decode().strip()
            self.assertEqual(independent_tree(tree_reader(p), tree), local_tree(p, tree))

    def test_full_coverage_cannot_skip_mismatch_or_reduce_floor(self):
        steps = ["step" + str(i) for i in range(42)]
        counts = {f"suite{i}": {f"counter{j}": 1 for j in range(5)} for i in range(38)}
        head, tree = "a"*40, "b"*40
        baseline = dict(baseline_steps=steps, baseline_counts=counts)
        actual = dict(head=head, tree=tree, attempt=1, mode="FULL", app_id=15368,
                      steps=dict.fromkeys(steps, "success"), counts=deepcopy(counts))
        self.assertEqual(full_coverage(steps, counts, actual, head=head, tree=tree, **baseline), "OBSERVED_FULL_COVERAGE")
        altered = deepcopy(actual)
        altered["steps"]["step41"] = "skipped"
        with self.assertRaisesRegex(Rejected, "incomplete-full-steps"):
            full_coverage(steps, counts, altered, head=head, tree=tree, **baseline)
        altered = deepcopy(actual)
        altered["counts"]["suite37"]["counter4"] = True
        with self.assertRaisesRegex(Rejected, "incomplete-full-counts"):
            full_coverage(steps, counts, altered, head=head, tree=tree, **baseline)
        with self.assertRaisesRegex(Rejected, "step-floor"):
            full_coverage(steps[:-1], counts, actual, head=head, tree=tree, **baseline)
        replaced = [*steps[1:], "renamed"]
        with self.assertRaisesRegex(Rejected, "baseline-step-or-count-reduction"):
            full_coverage(replaced, counts, actual, head=head, tree=tree, **baseline)

    def test_w6_first_attempt_tree_cleanup_and_manual_authority_are_required(self):
        receipt = json.loads((ROOT / "docs/evidence/emulator-runs/44988721098-attempt-1.json").read_text())
        # This receipt is from an automatic run, so it is checked with the trigger of that time.
        workflow = {"push": {"branches": ["main"], "paths": ["infra/**"]}, "workflow_dispatch": {}}
        plan = w6_path_plan(["infra/modules/fixture.tf"], workflow, historical=True, result_head=receipt["tested"]["sha"],
                            result_tree="d"*40)
        kw = dict(latest_attempt=1, readback_tree=plan["tree"])
        self.assertEqual(w6_checkpoint(plan, receipt, **kw), "OBSERVED_W6")
        with self.assertRaisesRegex(Rejected, "w6-exact-attempt-tree"):
            w6_checkpoint(plan, receipt, latest_attempt=2, readback_tree=plan["tree"])
        for mutate in (
            lambda row: row["cleanup"].update(host="FAIL"),
            lambda row: row["roots"][0].update(required_operations=["plan"], operations={"plan": "PASS"}),
            lambda row: row["roots"][0]["evidence"].update(inventory_sha256="f"*64),
            lambda row: row["roots"][0].update(api_ids={}),
        ):
            partial = deepcopy(receipt)
            mutate(partial)
            with self.assertRaisesRegex(Rejected, "w6-ledger-contract"):
                w6_checkpoint(plan, partial, **kw)
        receipt["run"]["event"] = "workflow_dispatch"
        with self.assertRaisesRegex(Rejected, "w6-unauthorized-dispatch"):
            w6_checkpoint(plan, receipt, **kw)
        self.assertEqual(w6_checkpoint(plan, None, dispatch_authorized=True), "HOLD_W6_OWNER_DISPATCH_DECISION")
        self.assertEqual(w6_checkpoint(w6_path_plan(["docs/readme.md"], workflow, historical=True, result_head=plan["head"],
                                                  result_tree=plan["tree"]), None), "NOT_APPLICABLE")
        # The committed workflow has only the Owner's dispatch: the need is assessed, not derived from paths.
        live = triggers(yaml.safe_load((ROOT / ".github/workflows/aws-emulator-rehearsal.yml").read_text()))
        subject = {"result_head": plan["head"], "result_tree": plan["tree"]}
        no_need = {**dict.fromkeys(W6_NEED, False), "reason": "fixture"}
        self.assertEqual(w6_checkpoint(w6_path_plan(["infra/example.tf"], live, assessment=no_need, **subject), None),
                         "NOT_APPLICABLE")
        pushed = deepcopy(receipt)
        pushed["run"]["event"] = "push"
        for key in W6_NEED:
            manual = w6_path_plan(["docs/readme.md"], live, assessment={**no_need, key: True}, **subject)
            self.assertEqual(w6_checkpoint(manual, None), "HOLD_W6_MISSING")
            self.assertEqual(w6_checkpoint(manual, receipt, dispatch_authorized=True, **kw), "OBSERVED_W6")
            with self.assertRaisesRegex(Rejected, "w6-unauthorized-dispatch"):
                w6_checkpoint(manual, receipt, **kw)
            with self.assertRaisesRegex(Rejected, "w6-unauthorized-dispatch"):
                w6_checkpoint(manual, pushed, dispatch_authorized=True, **kw)
        for bad in (None, {}, {**no_need, "reason": " "}, {**no_need, "material_impact": None}, {**no_need, "extra": True}):
            with self.assertRaisesRegex(Rejected, "w6-assessment"):
                w6_path_plan(["infra/example.tf"], live, assessment=bad, **subject)
        with self.assertRaisesRegex(Rejected, "w6-manual-trigger"):
            w6_path_plan(["infra/example.tf"], workflow, assessment=no_need, **subject)


if __name__ == "__main__":
    unittest.main()
