"""Exact main registry draft and readback boundaries."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from integration_catalog import CatalogError
from main_fu_registry import (ANCHOR, DIRECTORIES, INVENTORY, STEP, active_registry, all_paths, as_selection, candidate_delta,
                              digest, draft_inventory, execute_registry, main_pull, path, prepare_offline_workspace)

ROOT = Path(__file__).resolve().parents[2]
HEAD = "a" * 40
TREE = "b" * 40
NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


class Tree:
    def __init__(self, files, alternatives=None):
        self.fileset = set(files)
        self.alternatives = alternatives or {}

    def read(self, path):
        if path in self.alternatives:
            return self.alternatives[path]
        return (ROOT / path).read_text(encoding="utf-8")


class MainRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        inventory = json.loads((ROOT / INVENTORY).read_bytes())
        cls.files = all_paths() | {INVENTORY, "infra/catalog/dependencies.json", "infra/catalog/ownership.json",
                                  "scripts/ci/integration_contract.json"}
        cls.files.update(p for r in inventory["rows"].values() for p in r["test_sources"])
        cls.head = Tree(cls.files)
        cls.draft = draft_inventory(cls.head.read, cls.files)
        cls.anchor = dict(schema="main-fu-registry-v1", delta_sha256="d"*64, decision="OD-TEST", version=1,
                          expires_at="2026-12-03T00:00:00Z", inventory_sha256=digest(cls.head.read(INVENTORY)),
                          authorized_rows={fu: {"status":"CLOSED_FOR_SCOPE", "gates":row["gates"],
                                                "fragment_sha256":{k:digest(cls.head.read(path(k,fu))) for k in DIRECTORIES}}
                                           for fu,row in cls.draft.items()})

    def verify(self, base, head=None, **delta):
        options = dict(base_ref="main", event_head=HEAD, tested_tree=TREE, now=NOW)
        if head is None:
            head = (Tree(self.files | {ANCHOR}, {ANCHOR:base.read(ANCHOR)})
                    if ANCHOR in base.fileset else self.head)
        with patch("main_fu_registry.candidate_delta", return_value="d"*64 if options["tested_tree"] ==
                   (options | delta)["tested_tree"] else "c"*64):
            return active_registry(base, head, **(options | delta))

    def test_full_draft_and_legacy_catalog_projection(self):
        self.assertEqual(len(self.draft),27)
        self.assertEqual(len(all_paths()),162)
        self.assertEqual({k for k,v in self.draft.items() if v["historic"]},{"A6","C1","O2","S2"})
        self.assertEqual(sum(len(x["test_ids"]) for x in self.draft.values()),245)
        self.assertTrue(all(as_selection(self.draft)["path_steps"][p] == [STEP] for p in all_paths()))

    def test_unregistered_or_non_main_never_uses_proposal_anchor(self):
        proposal = Tree(self.files | {ANCHOR}, {ANCHOR:json.dumps(self.anchor)})
        with self.assertRaisesRegex(CatalogError, "main_fu_not_registered"):
            self.verify(Tree([]), proposal)
        with self.assertRaisesRegex(CatalogError, "main_fu_not_registered"):
            self.verify(proposal, base_ref="integration/step3-v4")

    def test_protected_anchor_binds_all_fu_bytes_expiry_and_tested_tree(self):
        def base(record):
            return Tree([ANCHOR],{ANCHOR:json.dumps(record)})
        self.assertEqual(self.verify(base(self.anchor)),self.draft)
        with self.assertRaisesRegex(CatalogError,"main_fu_anchor_mutated"):
            self.verify(base(self.anchor),self.head)
        with self.assertRaisesRegex(CatalogError,"main_fu_delta_pin"):
            self.verify(base(self.anchor),tested_tree="f"*40)
        with self.assertRaisesRegex(CatalogError,"main_fu_anchor_expired"):
            self.verify(base(self.anchor | {"expires_at":NOW.isoformat()}))
        incomplete = dict(self.anchor["authorized_rows"])
        incomplete.pop("A6")
        with self.assertRaisesRegex(CatalogError,"main_fu_anchor_inventory"):
            self.verify(base(self.anchor | {"authorized_rows":incomplete}))
        wrong = dict(self.anchor["authorized_rows"])
        wrong["S1"] = wrong["S1"] | {"gates":[]}
        with self.assertRaisesRegex(CatalogError,"main_fu_qualified_row_identity"):
            self.verify(base(self.anchor | {"authorized_rows":wrong}))

    def test_missing_forged_misbound_fragments_and_test_sources_refused(self):
        for candidate, reason in (
            (Tree(self.files-{path("alerts","S2")}),"fragment_inventory"),
            (Tree(self.files,{path("verification","C1"):self.head.read(path("verification","C1"))+" "}),"historical_bytes"),
            (Tree(self.files,{path("schedulers","O5"):self.head.read(path("schedulers","O5")).replace('"DISABLED"','"ACTIVE"')}),"operational_boundary"),
            (Tree(self.files,{path("expected-counts","S1"):self.head.read(path("expected-counts","S1")).replace('"checks": 5','"checks": 1')}),"test_and_counts_binding"),
            (Tree(self.files,{"docs/step3/pr-s/S8/test_draft_qualification.py":"# drift\n"}),"test_source"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(CatalogError,reason):
                draft_inventory(candidate.read,candidate.fileset)

    def test_selectable_regular_main_pr_context_only(self):
        owner = {"full_name":"takayuki-ishida-engineer/aws-terraform-portfolio"}
        pull = {"base":{"ref":"main","repo":owner,"sha":TREE},"head":{"sha":HEAD,"repo":owner}}
        with TemporaryDirectory() as tmp:
            event_file=Path(tmp)/"event.json"
            event_file.write_text(json.dumps({"pull_request":pull}))
            with patch.dict("os.environ",{"GITHUB_EVENT_NAME":"pull_request","GITHUB_EVENT_PATH":str(event_file)}):
                self.assertTrue(main_pull(TREE,HEAD))
                with self.assertRaisesRegex(CatalogError,"main_fu_event_binding"):
                    main_pull(TREE,"f"*40)
                pull["base"]["ref"]="integration/step3-v4"
                event_file.write_text(json.dumps({"pull_request":pull}))
                self.assertFalse(main_pull(TREE,HEAD))

    def test_static_map_dispatches_only_with_main_merge_parent_anchor(self):
        import impact
        from unittest.mock import Mock
        with TemporaryDirectory() as tmp:
            event_file=Path(tmp)/"event.json"
            event_file.write_text(json.dumps({"pull_request":{"base":{"ref":"main"},"head":{"sha":HEAD}}}))
            with (patch.dict("os.environ",{"GITHUB_EVENT_NAME":"pull_request","GITHUB_EVENT_PATH":str(event_file)}),
                  patch("impact.merge_changes",return_value=(HEAD,"c"*40)),
                  patch("main_fu_registry.main_pull",return_value=True),
                  patch("impact.Tree",side_effect=lambda rev=None: Mock(fileset={ANCHOR} if rev == HEAD else set())),
                  patch("impact.git",return_value=TREE+"\n"),
                  patch("impact.Analysis") as analysis):
                impact.repository_analysis()
                self.assertEqual(analysis.call_args.kwargs,{"main_proposal":(HEAD,TREE)})
            with patch.dict("os.environ",{"GITHUB_EVENT_NAME":"pull_request_target"}):
                self.assertFalse(main_pull(TREE,HEAD))

    def test_registered_runner_emits_exact_suite_and_rejects_skip(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            name="fixture.py"
            text="import unittest\nclass Draft(unittest.TestCase):\n    def test_case(self):\n        pass\n"
            row={"S1":{"test_ids":["S1/catalog-contract",name+"::Draft.test_case"],"test_sources":{name:digest(text)}}}
            (root/name).write_text(text)
            self.assertEqual(execute_registry(root,row),{"fu_s1_draft":{"checks":2}})
            skipped=text.replace("pass","self.skipTest('fixture')")
            (root/name).write_text(skipped)
            with self.assertRaisesRegex(CatalogError,"main_fu_checkout_test_bytes"):
                execute_registry(root,row)
            row["S1"]["test_sources"][name]=digest(skipped)
            with self.assertRaisesRegex(CatalogError,"main_fu_python_outcome"):
                execute_registry(root,row)

    def test_inventory_refuses_a_dropped_case_even_with_agreeing_fragment_and_counts(self):
        inventory = json.loads((ROOT / INVENTORY).read_bytes())
        fu = "O4"
        row = inventory["rows"][fu]
        row["test_ids"].pop()
        verification = json.loads(self.head.read(path("verification", fu)))
        verification["checks"][STEP] = row["test_ids"]
        counts = json.loads(self.head.read(path("expected-counts", fu)))
        counts["suites"]["fu_o4_draft"]["checks"] = len(row["test_ids"])
        mutant = Tree(self.files, {INVENTORY: json.dumps(inventory),
                                   path("verification", fu): json.dumps(verification),
                                   path("expected-counts", fu): json.dumps(counts)})
        with self.assertRaisesRegex(CatalogError, "main_fu_source_test_inventory"):
            draft_inventory(mutant.read, mutant.fileset)

    def test_offline_workspace_refuses_an_unpinned_lock_or_export_filtered_tree(self):
        from main_fu_registry import AWS_LOCK_SOURCE
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            source.mkdir()
            stage = Path(tmp) / "stage"

            def git(*args):
                subprocess.run(["git", "-C", str(source), "-c", "user.name=Fixture",
                                "-c", "user.email=fixture@example.invalid", *args],
                               check=True, capture_output=True)

            git("init", "--quiet")
            lock = source / AWS_LOCK_SOURCE
            lock.parent.mkdir(parents=True)
            lock.write_text("unpinned content")
            extra = source / "infra/fixture.txt"
            extra.write_text("tracked")
            git("add", ".")
            git("commit", "-qm", "unapproved lock")
            with self.assertRaisesRegex(CatalogError, "main_fu_offline_lock_pin"):
                prepare_offline_workspace(source, stage)
            (source / ".gitattributes").write_text("infra/fixture.txt export-ignore\n")
            git("add", ".gitattributes")
            git("commit", "-qm", "archive omits an input")
            with self.assertRaisesRegex(CatalogError, "main_fu_mock_workspace_inventory"):
                prepare_offline_workspace(source, stage)

    def test_delta_has_no_commit_self_reference_and_binds_actual_merge_tree(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.run(["git","-C",tmp,"-c","user.name=Fixture","-c",
                                       "user.email=fixture@example.invalid",*args], check=True,
                                      capture_output=True,text=True).stdout.strip()

            git("init","--quiet")
            (root/"baseline").write_text("baseline\n")
            git("add","baseline")
            git("commit","-qm","base")
            first = git("rev-parse","HEAD")
            (root/"candidate").write_text("candidate\n")
            git("add","candidate")
            git("commit","-qm","code")
            head = git("rev-parse","HEAD")
            tree = git("rev-parse","HEAD^{tree}")
            merge = git("commit-tree",tree,"-p",first,"-p",head,"-m","merge")
            record = candidate_delta(SimpleNamespace(rev=first,cwd=root),SimpleNamespace(rev=merge,cwd=root),head,tree)
            git("checkout","--quiet","--detach",first)
            anchor = root/ANCHOR
            anchor.parent.mkdir(parents=True)
            anchor.write_text(json.dumps({"delta_sha256":record}))
            git("add",ANCHOR)
            git("commit","-qm","authority")
            base = git("rev-parse","HEAD")
            git("cherry-pick",head)
            successor = git("rev-parse","HEAD")
            new_tree = git("rev-parse","HEAD^{tree}")
            new_merge = git("commit-tree",new_tree,"-p",base,"-p",successor,"-m","merge")
            before, after = (SimpleNamespace(rev=sha,cwd=root) for sha in (base,new_merge))
            self.assertNotEqual(tree,new_tree)
            self.assertEqual(candidate_delta(before,after,successor,new_tree), record)
            with self.assertRaisesRegex(CatalogError,"main_fu_tested_tree"):
                candidate_delta(before,after,successor,tree)
