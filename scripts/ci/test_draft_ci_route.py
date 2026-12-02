from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from draft_ci_route import SHARDS, full_and_offline, objects
from draft_trusted_manifest import Rejected, identity


class ExactRoute(unittest.TestCase):
    def test_git_objects_ignores_worktree_and_checks_ancestry_and_deletes(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)

            def git(*args):
                run = subprocess.run(["git", "-C", tmp, "-c", "user.name=fixture",
                                      "-c", "user.email=fixture@example.invalid", *args],
                                     check=True, text=True, capture_output=True)
                return run.stdout.strip()

            git("init", "--quiet")
            tracked = repo / "existing"
            tracked.write_text("old\n")
            git("add", "existing")
            git("commit", "-qm", "base")
            base = git("rev-parse", "HEAD")
            tracked.write_text("new\n")
            (repo / "added").write_text("checked\n")
            git("add", "existing", "added")
            git("commit", "-qm", "head")
            head = git("rev-parse", "HEAD")
            tracked.write_text("stale worktree\n")
            tree, rows = objects(repo, base, head)
            self.assertEqual(tree, git("rev-parse", "HEAD^{tree}"))
            self.assertEqual(rows, {"existing": identity(b"new\n", "100644"),
                                    "added": identity(b"checked\n", "100644")})
            with self.assertRaisesRegex(Rejected, "base-not-ancestor"):
                objects(repo, head, base)
            git("rm", "-f", "existing")
            git("commit", "-qm", "deletion")
            with self.assertRaisesRegex(Rejected, "unsafe-delta"):
                objects(repo, base, git("rev-parse", "HEAD"))

    def test_full_mode_requires_every_shard_plus_independent_offline_run(self):
        def case(_api, _pr, name, path):
            return {"run": 4 if name == "static-contracts" else 3, "attempt": 2, "suite": 5,
                    "app": 15368, "head": "a"*40, "current_base": "b"*40, "tree": "c"*40,
                    "workflow": path, "job": ("PR Safety CI", *SHARDS, "static-contracts").index(name)}
        with patch("draft_ci_route.latest_ci_run", side_effect=case):
            result = full_and_offline(None, {})
            self.assertEqual(len(result["full_shards"]), 3)
            self.assertEqual(result["offline_contracts"]["run"], 4)

        def wrong_attempt(*args):
            return dict(case(*args), attempt=1) if args[2] == SHARDS[-1] else case(*args)
        with patch("draft_ci_route.latest_ci_run", side_effect=wrong_attempt), self.assertRaisesRegex(Rejected, "full-shard-origin"):
            full_and_offline(None, {})

        def stale_offline(*args):
            return dict(case(*args), tree="d"*40) if args[2] == "static-contracts" else case(*args)
        with patch("draft_ci_route.latest_ci_run", side_effect=stale_offline), self.assertRaisesRegex(Rejected, "offline-origin"):
            full_and_offline(None, {})
