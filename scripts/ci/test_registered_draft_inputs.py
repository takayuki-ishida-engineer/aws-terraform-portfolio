"""Offline contract tests for the two frozen draft tests that keep their registered input bytes."""
import copy
import hashlib
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from integration_catalog import CatalogError
import registered_draft_inputs as subject

ROOT = Path(__file__).resolve().parents[2]
LOCK = "kubernetes/images.lock.json"
SOURCES = {
    "A6": ("docs/step3/pr-a/A6/draft_registry_invariants.py", "LOCK_SHA256", LOCK),
    "C1": ("docs/step3/pr-c/C1/draft_network_contract.py", "SOURCE_SHA256", subject.CONTRACTS),
}


class RegisteredInputTests(unittest.TestCase):
    def test_private_root_holds_the_pinned_bytes_only(self):
        for fu, (source, constant, pinned) in SOURCES.items():
            with self.subTest(fu), subject.private_root(ROOT, fu, [source]) as private:
                text = (private / source).read_text(encoding="utf-8")
                pin = re.search("^" + constant + " = '([0-9a-f]{64})'$", text, re.M)[1]
                self.assertEqual(hashlib.sha256((private / pinned).read_bytes()).hexdigest(), pin)
                self.assertEqual({str(path.relative_to(private)) for path in private.rglob("*") if path.is_file()},
                                 {source, *subject.INPUTS[fu]})

    def test_missing_or_other_bytes_stop(self):
        with self.assertRaisesRegex(CatalogError, "registered_input_object"):
            subject.git_object(ROOT, "0" * 40)
        with self.assertRaisesRegex(CatalogError, "registered_input_bytes"):
            with subject.private_root(ROOT, "C1", [], read=lambda root, oid: b"{}\n"):
                self.fail("other bytes were accepted")

    def test_every_row_runs_once_on_its_own_tree(self):
        rows = {fu: {"test_sources": {source: "a" * 64}} for fu, (source, _, _) in SOURCES.items()}
        rows["S1"] = {"test_sources": {"docs/step3/pr-s/S1/b05_kms_retention_contract.py": "a" * 64}}
        calls = []

        def execute(root, part):
            calls.append((sorted(part), root == ROOT, (root / subject.CONTRACTS).is_file(), (root / LOCK).is_file()))
            return {"fu_" + fu.lower() + "_draft": {"checks": 1} for fu in part}
        judged = []
        with patch.object(subject, "execute_registry", execute), patch.object(subject, "present_files_kept", lambda root, fu: judged.append((root, fu))):
            results = subject.run(ROOT, rows)
        self.assertEqual(judged, [(ROOT, "A6"), (ROOT, "C1")])
        self.assertEqual(calls, [(["S1"], True, True, True), (["A6"], False, False, True), (["C1"], False, True, False)])
        self.assertEqual(set(results), {"fu_a6_draft", "fu_c1_draft", "fu_s1_draft"})

    def test_the_catalogue_may_grow_but_keeps_both_network_schemas(self):
        registered = json.loads(subject.registered_bytes(ROOT, "C1", subject.CONTRACTS))
        with TemporaryDirectory(prefix="registered-draft-test-") as directory:
            root = Path(directory).resolve()
            (root / subject.CONTRACTS).parent.mkdir(parents=True)

            def check(document):
                (root / subject.CONTRACTS).write_text(json.dumps(document), encoding="utf-8")
                subject.network_schemas_kept(root, read=lambda _, oid: subject.git_object(ROOT, oid))
            check({**registered, "added_contract": {}})
            for name in subject.NETWORK_SCHEMAS:
                shorter = copy.deepcopy(registered)
                shorter[name]["required"].pop()
                without = {key: value for key, value in registered.items() if key != name}
                for document in (shorter, without):
                    with self.subTest(name), self.assertRaisesRegex(CatalogError, "registered_network_schema"):
                        check(document)

    def test_the_frozen_conditions_judge_the_present_files(self):
        """The digest of the shared file is free, and everything that the frozen tests refused stays refused."""
        for fu in subject.PRESENT:
            subject.present_files_kept(ROOT, fu)
        manifest = "kubernetes/image-manifests/lbc.index.json"

        def row(document, purpose="lbc"):
            return next(item for item in document["images"] if item["purpose"] == purpose)

        def second_amd64(root):
            """A second amd64 entry in the index, listed and pinned consistently. One platform must have one image."""
            index = json.loads((root / manifest).read_text(encoding="utf-8"))
            entry = next(item for item in index["manifests"] if (item["platform"]["architecture"], item["platform"]["os"]) == ("amd64", "linux"))
            index["manifests"].append({**entry, "platform": {**entry["platform"], "variant": "v3"}})
            raw = json.dumps(index).encode()
            (root / manifest).write_bytes(raw)
            document = json.loads((root / LOCK).read_text(encoding="utf-8"))
            row(document)["digest"] = "sha256:" + hashlib.sha256(raw).hexdigest()
            (root / LOCK).write_text(json.dumps(document), encoding="utf-8")

        def changed(path, change):
            def apply(root):
                document = json.loads((root / path).read_text(encoding="utf-8"))
                change(document)
                (root / path).write_text(json.dumps(document), encoding="utf-8")
            return apply
        zero = "sha256:" + "0" * 64
        cases = {
            "A6": {
                "purpose_missing": changed(LOCK, lambda d: d["images"].pop()), "purpose_twice": changed(LOCK, lambda d: d["images"].append(d["images"][0])),
                "purpose_unknown": changed(LOCK, lambda d: row(d).update(purpose="other")), "other_platform": changed(LOCK, lambda d: d.update(required_platform="linux/arm64")),
                "index_digest": changed(LOCK, lambda d: row(d).update(digest=zero)), "platform_digest": changed(LOCK, lambda d: row(d)["platforms"]["linux/amd64"].update(digest=zero)),
                "single_image": changed(LOCK, lambda d: row(d).update(kind="manifest")), "manifest_bytes": lambda root: (root / manifest).write_bytes((root / manifest).read_bytes() + b" "),
                "manifest_missing": lambda root: (root / manifest).unlink(), "second_amd64": second_amd64, "lock_missing": lambda root: (root / LOCK).unlink(),
            },
            "C1": {
                "field_missing": changed(subject.CONTRACTS, lambda d: d["network_v1_schema"]["required"].pop()),
                "field_added": changed(subject.CONTRACTS, lambda d: d["network_v2_schema"]["required"].append("other")),
                "type_open": changed(subject.CONTRACTS, lambda d: d["network_v2_schema"]["properties"].update(subnet_az_ids={})),
                "schema_missing": changed(subject.CONTRACTS, lambda d: d.pop("network_v2_schema")), "catalogue_missing": lambda root: (root / subject.CONTRACTS).unlink(),
            },
        }
        for fu, changes in cases.items():
            for name, change in changes.items():
                with self.subTest(fu + ":" + name), TemporaryDirectory(prefix="registered-present-") as directory:
                    root = Path(directory).resolve()
                    for path in (subject.PRESENT[fu][0], *subject.INPUTS[fu]):
                        (root / path).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(ROOT / path, root / path)
                    subject.present_files_kept(root, fu)
                    change(root)
                    with self.assertRaisesRegex(CatalogError, "present_input_(?:refused|missing):" + fu):
                        subject.present_files_kept(root, fu)


if __name__ == "__main__":
    unittest.main()
