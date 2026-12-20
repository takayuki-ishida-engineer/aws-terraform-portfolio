from base64 import b64encode
from datetime import datetime, timezone
from hashlib import sha256
from email.message import Message
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from draft_ci_route import OFFLINE, SAFETY, MainReadOnly, REPOSITORY, SHARDS, full_and_offline, objects, observe
from draft_trusted_manifest import FUS, Rejected, identity


class ExactRoute(unittest.TestCase):
    def test_main_reader_refuses_write_foreign_and_unbounded_routes(self):
        calls = []
        reader = MainReadOnly(calls.append)
        reader.get("/branches/main")
        for path in ("/branches/integration/step3-v4", "/statuses/" + "a" * 40,
                     "//api.github.com/repos/elsewhere/pr", "/git/trees/" + "a" * 40 + "?recursive=1",
                     "/pulls/1?page=2&page=3", "/actions/runs/3/dispatches"):
            with self.subTest(path=path), self.assertRaisesRegex(Rejected, "main-read"):
                reader.get(path)
        self.assertEqual(calls, ["/branches/main"])
        self.assertFalse(hasattr(reader, "status"))

    def test_https_main_reader_get_is_pinned_to_github_and_never_leaks_http_body(self):
        reply = BytesIO(b'{"protected":true}')
        reply.status = 200
        reply.headers = Message()
        reply.headers["Content-Type"] = "application/json"
        with patch("draft_ci_route.build_opener") as build:
            client = build.return_value
            client.open.return_value = reply
            reader = MainReadOnly.from_github(token="fixture-token")
            self.assertEqual(reader.get("/branches/main"), {"protected": True})
            request = client.open.call_args.args[0]
            self.assertEqual(request.get_method(), "GET")
            self.assertEqual(request.full_url, "https://api.github.com/repos/" + REPOSITORY + "/branches/main")
            self.assertEqual(request.get_header("Authorization"), "Bearer fixture-token")
            handler = build.call_args.args[0]
            with self.assertRaisesRegex(Rejected, "main-read-redirect"):
                handler.redirect_request(request, None, 301, None, None, "https://elsewhere.invalid")
            client.open.side_effect = HTTPError(request.full_url, 403, "fixture-token", {}, BytesIO(b"fixture-token"))
            with self.assertRaisesRegex(ValueError, "^main-read-http-403$"):
                reader.get("/branches/main/protection/required_status_checks")
            with self.assertRaisesRegex(Rejected, "main-read-path"):
                reader.get("/actions/runs/3/dispatches")

    def test_required_workflow_identity_has_no_candidate_replacement_or_missing_pin(self):
        from draft_ci_route import main_required_checks, verify_required_workflow_blobs
        check = {"context": "PR Safety CI", "app_id": 15368}
        self.assertTrue(main_required_checks({"strict": True, "checks": [check]}))
        for readback in (
            {"strict": 1, "checks": [check]},
            {"strict": True, "checks": []},
            {"strict": True, "checks": [check, check]},
            {"strict": True, "checks": [check | {"app_id": None}]},
        ):
            self.assertFalse(main_required_checks(readback))
        baseline = {SAFETY: ("100644", "blob", "a" * 40), OFFLINE: ("100644", "blob", "b" * 40)}
        verify_required_workflow_blobs(baseline, baseline.copy())
        for candidate in ({SAFETY: baseline[SAFETY]},
                          baseline | {OFFLINE: ("100644", "blob", "c" * 40)},
                          baseline | {SAFETY: ("120000", "blob", "a" * 40)}):
            with self.subTest(candidate=candidate), self.assertRaisesRegex(Rejected, "required-workflow"):
                verify_required_workflow_blobs(baseline, candidate)

    def test_observe_binds_all_302_blobs_to_main_and_rejects_incomplete_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)

            def git(*args):
                return subprocess.run(["git", "-C", tmp, "-c", "user.name=fixture", "-c",
                                       "user.email=fixture@example.invalid", *args], check=True,
                                      capture_output=True).stdout

            def put(path, raw):
                target = repo / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)

            def revision(*args):
                return git(*args).decode().strip()

            def encode(value):
                return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()

            git("init", "--quiet")
            fus = sorted(FUS)
            scopes = {fu: {} for fu in fus}
            for number in range(302):
                path = f"draft/files/{number:03}.json"
                blob = identity((path + "\n").encode(), "100644")
                scopes[fus[number % len(fus)]][path] = {"mode": blob.mode, "oid": blob.oid, "sha256": blob.sha256}
            deadline = "2026-12-03T00:00:00+00:00"
            qualifications = {}
            for fu, scope in scopes.items():
                raw = encode(dict(fu=fu, version=1, decision="OD-TEST", registration="REGISTERED_EXACT",
                                  gate_status="CLOSED_FOR_SCOPE", valid_until=deadline,
                                  inventory_sha256=sha256(encode(scope)).hexdigest()))
                qualifications[fu] = {"record_sha256": sha256(raw).hexdigest()}
                put(f"docs/step3/qualification/{fu}.json", raw)
            steps = [f"step{i}" for i in range(42)]
            counts = {f"suite{i}": {f"count{j}": 1 for j in range(5)} for i in range(38)}
            coverage = dict(steps=steps, counts=counts, baseline_steps=steps, baseline_counts=counts)
            plan = encode(dict(schema=1, mode="FULL", valid_until=deadline, fus=scopes, qualification=qualifications,
                               coverage=coverage))
            plan_path = "docs/step3/qualification/main-plan.json"
            put(plan_path, plan)
            for path in (SAFETY, OFFLINE):
                put(path, b"name: trusted workflow fixture\n")
            git("add", ".")
            git("commit", "-qm", "base")
            base = revision("rev-parse", "HEAD")
            for scope in scopes.values():
                for path in scope:
                    put(path, (path + "\n").encode())
            git("add", ".")
            git("commit", "-qm", "head")
            head = revision("rev-parse", "HEAD")
            tree = revision("rev-parse", "HEAD^{tree}")
            merge = revision("commit-tree", tree, "-p", base, "-p", head, "-m", "fixture merge")
            repo_id = {"full_name": REPOSITORY, "id": 17}
            subject = {"base": {"repo": repo_id, "ref": "main", "sha": base},
                       "head": {"repo": repo_id, "ref": "impl/draft", "sha": head}}
            event = {"number": 2, "action": "opened", "repository": repo_id, "pull_request": subject}
            now = datetime(2026, 12, 2, tzinfo=timezone.utc)
            anchor = {"base_ref": "refs/heads/main", "path": plan_path, "retrieved_at": now, "mode": "FULL",
                      "repository": REPOSITORY, "plan_origin": "INDEPENDENT_PROTECTED_MAIN_READBACK",
                      "base": base, "head": head, "tree": tree, "sha256": sha256(plan).hexdigest()}
            perturb = None
            hits = []

            def get(path):
                hits.append(path)
                if path == "/branches/main":
                    return {"protected": True, "commit": {"sha": base}}
                if path == "/branches/main/protection/required_status_checks":
                    return {"strict": perturb != "strict", "checks": [{"context": "PR Safety CI", "app_id": 15368}]}
                if path == "/pulls/2":
                    return subject | {"number": 2, "state": "open", "merge_commit_sha": merge,
                                      "changed_files": 300 if perturb == "cap" else 302}
                if path.startswith("/compare/"):
                    return {"behind_by": 0, "merge_base_commit": {"sha": base}}
                oid = path.rsplit("/", 1)[1]
                if "/commits/" in path:
                    parents = revision("show", "-s", "--format=%P", oid).split()
                    return {"sha": oid, "tree": {"sha": revision("rev-parse", oid + "^{tree}")},
                            "parents": [{"sha": parent} for parent in parents]}
                if "/trees/" in path:
                    rows = []
                    for entry in git("ls-tree", "-z", oid).split(b"\0")[:-1]:
                        meta, name = entry.split(b"\t", 1)
                        mode, kind, blob = meta.decode().split()
                        rows.append(dict(mode=mode, type=kind, sha=blob, path=name.decode()))
                    if perturb == "omitted" and len(rows) == 302:
                        rows.pop()
                    return {"sha": oid, "truncated": False, "tree": rows}
                raw = git("cat-file", "blob", oid)
                if perturb == "forged" and raw == b"draft/files/301.json\n":
                    raw = b"forged\n"
                return {"sha": oid, "encoding": "base64", "size": len(raw), "content": b64encode(raw).decode()}

            full_receipt = dict(base=base, head=head, tree=tree, run=17, attempt=1, app_id=15368, mode="FULL",
                                steps=dict.fromkeys(steps, "success"), counts=counts)
            args = dict(api=MainReadOnly(get), event=event, repo=repo, anchor_path=plan_path, anchor=anchor,
                        full_receipt=full_receipt, now=now)
            with patch("draft_ci_route.full_and_offline",
                       return_value={"safety": {"tree": tree, "run": 17, "attempt": 1},
                                     "offline_contracts": {"tree": tree}}):
                result = observe(**args)
                self.assertEqual(result["binding"], {"fu_count": 27, "paths": 302, "tree": tree})
                self.assertEqual(result["coverage"], "OBSERVED_FULL_COVERAGE")
                self.assertIn("draft/files/301.json", result["blobs"])
                self.assertFalse(any("recursive" in path or "/statuses/" in path for path in hits))
                for fault, reason in (("strict", "protected-base"), ("cap", "pull-diff-count"),
                                      ("omitted", "tree-hash-or-bound"), ("forged", "main-blob-mismatch")):
                    perturb = fault
                    with self.subTest(fault=fault), self.assertRaisesRegex(Rejected, reason):
                        observe(**args)
                perturb = None
                wrong = event | {"pull_request": subject | {"base": subject["base"] | {"ref": "integration/step3-v4"}}}
                with self.assertRaisesRegex(Rejected, "main-only-event"):
                    observe(**(args | {"event": wrong}))
                wrong_anchor = anchor | {"sha256": "f" * 64}
                with self.assertRaisesRegex(Rejected, "protected-plan-digest"):
                    observe(**(args | {"anchor": wrong_anchor}))
                with self.assertRaisesRegex(Rejected, "full-receipt-attempt"):
                    observe(**(args | {"full_receipt": full_receipt | {"attempt": 2}}))
                partial = full_receipt | {"steps": full_receipt["steps"] | {steps[-1]: "skipped"}}
                with self.assertRaisesRegex(Rejected, "incomplete-full-steps"):
                    observe(**(args | {"full_receipt": partial}))

    def test_local_git_delta_checks_cardinality_before_reading_blobs(self):
        entries = [(b"A", f"fixture/{index:03}.json".encode()) for index in range(301)]
        for count in (0, 300, 301):
            status = b"".join(action + b"\0" + path + b"\0" for action, path in entries[:count])

            def git_fixture(cmd, **_options):
                method = cmd[cmd.index("-C") + 2]
                if method == "--literal-pathspecs":
                    blob = identity(b"{}\n", "100644")
                    output = f"100644 blob {blob.oid}\t{cmd[-1]}\0".encode()
                elif method == "cat-file":
                    output = b"{}\n"
                else:
                    output = {"rev-parse": b"c"*40 + b"\n", "merge-base": b"a"*40 + b"\n", "diff": status}[method]
                return subprocess.CompletedProcess(cmd, 0, stdout=output)

            with self.subTest(count=count), patch("draft_ci_route.subprocess.run", side_effect=git_fixture) as mock_git:
                if count == 300:
                    self.assertEqual(len(objects(".", "a"*40, "b"*40)[1]), 300)
                else:
                    with self.assertRaisesRegex(Rejected, "incomplete-diff"):
                        objects(".", "a"*40, "b"*40)
                    self.assertEqual(mock_git.call_count, 3)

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
            return {"run": 4 if name == "static-contracts" else 3, "attempt": 1,
                    "suite": 6 if name == "static-contracts" else 5, "pr": 7, "merge": "f"*40,
                    "job_names": ["PR Safety CI", *SHARDS],
                    "app": 15368, "head": "a"*40, "current_base": "b"*40, "tree": "c"*40,
                    "workflow": path, "job": 1 + ("PR Safety CI", *SHARDS, "static-contracts").index(name)}
        with patch("draft_ci_route.latest_ci_run", side_effect=case):
            result = full_and_offline(None, {})
            self.assertEqual(len(result["full_shards"]), 5)
            self.assertEqual(result["offline_contracts"]["run"], 4)

        def wrong_attempt(*args):
            return dict(case(*args), attempt=2) if args[2] == SHARDS[-1] else case(*args)
        with patch("draft_ci_route.latest_ci_run", side_effect=wrong_attempt), self.assertRaisesRegex(Rejected, "full-shard-origin"):
            full_and_offline(None, {})

        def same_suite(*args):
            return dict(case(*args), suite=5)
        with patch("draft_ci_route.latest_ci_run", side_effect=same_suite), self.assertRaisesRegex(Rejected, "offline-origin"):
            full_and_offline(None, {})

        def stale_offline(*args):
            return dict(case(*args), tree="d"*40) if args[2] == "static-contracts" else case(*args)
        with patch("draft_ci_route.latest_ci_run", side_effect=stale_offline), self.assertRaisesRegex(Rejected, "offline-origin"):
            full_and_offline(None, {})

    def test_readonly_manifest_negatives_match_legacy_protected_workflow_and_delta(self):
        from draft_ci_route import complete_delta, verify_required_workflow_blobs
        from integration_premerge import Refusal, bind_pull

        base, head, merge, tree = ("a"*40, "b"*40, "c"*40, "d"*40)
        extra = ".github/workflows/terraform-offline-ci.yml"
        ordinary = "docs/existing.json"
        original = {path: ("100644", "blob", "e"*40) for path in (SAFETY, OFFLINE, extra, ordinary)}
        proposal = original | {ordinary: ("100644", "blob", "f"*40)}
        raw = {"base": {"sha": base, "ref": "integration/step3-v4", "repo": {"id": 7}},
               "head": {"sha": head, "ref": "impl/test"}, "number": 4, "changed_files": 1,
               "merge_commit_sha": merge}
        api = MainReadOnly(lambda _path: {"behind_by": 0, "merge_base_commit": {"sha": base}})

        def legacy(candidate):
            records = [(dict(tree={"sha": "1"*40}), original),
                       (dict(tree={"sha": tree}), candidate),
                       (dict(tree={"sha": tree}, parents=[{"sha": base}, {"sha": head}]), candidate)]
            with (patch("integration_premerge.current_pr", return_value=raw),
                  patch("integration_premerge.tree_readback", side_effect=records)):
                return bind_pull(api, {"number": 4}, base)[1]["entries"]

        def new(candidate):
            verify_required_workflow_blobs(original, candidate)
            return complete_delta(original, candidate)

        self.assertEqual(legacy(proposal), new(proposal))
        for candidate, legacy_reason, read_only_reason in (
            (proposal | {extra: ("100644", "blob", "f"*40)}, "workflow_changed", "required-workflow"),
            (proposal | {".github/workflows/injected.yml": ("100644", "blob", "f"*40)},
             "workflow_changed", "required-workflow"),
            ({p: v for p, v in original.items() if p != ordinary}, "unsupported_change", "unsafe"),
            (original | {ordinary: ("120000", "blob", "f"*40)}, "unsupported_change", "unsafe"),
        ):
            with self.subTest(legacy_reason=legacy_reason):
                with self.assertRaisesRegex(Refusal, legacy_reason):
                    legacy(candidate)
                with self.assertRaisesRegex(Rejected, read_only_reason):
                    new(candidate)
