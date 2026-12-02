"""G3-014 original witness against frozen legacy and main-draft count projections."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace
import unittest

from impact import Tree, load_map
from integration_catalog import CatalogError, check_floor, strict_json
from main_fu_registry import INVENTORY, all_paths, draft_inventory, path, preserve_protected_tests


ROOT = Path(__file__).resolve().parents[2]


class ExpectedCountFragments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = (ROOT / INVENTORY).read_text()
        cls.entries = strict_json(cls.original)["rows"]
        cls.files = all_paths() | {INVENTORY, "infra/catalog/dependencies.json", "infra/catalog/ownership.json",
                                   "scripts/ci/integration_contract.json"}
        cls.files.update(name for row in cls.entries.values() for name in row["test_sources"])

    def read(self, relative):
        return (ROOT / relative).read_text()

    def changed(self, overrides=None, files=None):
        overrides = {} if overrides is None else overrides
        return draft_inventory(lambda file: overrides[file] if file in overrides else self.read(file),
                               self.files if files is None else files)

    def test_CI_02_G3_014_preserves_and_deterministically_reads_frozen_count_sets(self):
        contract = strict_json(self.read("scripts/ci/integration_contract.json"))
        legacy = strict_json(self.read("tests/expected-counts.json"))["suites"]
        self.assertEqual((len(contract["baseline_counts"]), sum(map(len, contract["baseline_counts"].values()))),
                         (38, 154))
        self.assertEqual((len(legacy), sum(map(len, legacy.values()))), (39, 156))
        self.assertTrue(check_floor(contract, load_map(Tree()), legacy))
        first, second = self.changed(), self.changed(files=sorted(self.files, reverse=True))
        self.assertEqual(list(first), sorted(second))
        self.assertEqual(first, second)
        protected = SimpleNamespace(fileset={INVENTORY}, read=self.read)
        preserve_protected_tests(protected, second)

    def test_CI_02_G3_014_refuses_duplicate_reduction_unknown_and_missing(self):
        count_path = path("expected-counts", "C4")
        original = self.read(count_path)
        doc = strict_json(original)
        suite, = doc["suites"]
        reduced = deepcopy(doc)
        reduced["suites"][suite]["checks"] -= 1
        duplicate = re.sub(r'"checks": (\d+)', r'"checks": \1, "checks": \1', original, count=1)
        unknown = doc | {"suites": doc["suites"] | {"unknown_suite": {"checks": 1}}}
        missing = doc | {"suites": {}}
        for overrides, files, reason in (
            ({count_path: duplicate}, self.files, "duplicate_json_key"),
            ({count_path: json.dumps(reduced)}, self.files, "main_fu_test_and_counts_binding"),
            ({count_path: json.dumps(unknown)}, self.files, "main_fu_test_and_counts_binding"),
            ({count_path: json.dumps(missing)}, self.files, "main_fu_test_and_counts_binding"),
            ({}, self.files | {"tests/expected-counts.d/S99.json"}, "main_fu_fragment_inventory"),
            ({}, self.files - {count_path}, "main_fu_fragment_inventory"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(CatalogError, reason):
                self.changed(overrides, files)

        inventory = strict_json(self.original)
        row = inventory["rows"]["C4"]
        test_id = row["test_ids"].pop()
        file, run_id = test_id.split("::")
        source_before_new_test, separator, _ = self.read(file).rpartition(f'\nrun "{run_id}"')
        self.assertTrue(file.endswith(".tftest.hcl") and separator)
        row["test_sources"][file] = sha256(source_before_new_test.encode()).hexdigest()
        verification_path = path("verification", "C4")
        verification = strict_json(self.read(verification_path))
        verification["checks"]["integration_contracts"].remove(test_id)
        proposed = self.changed({INVENTORY: json.dumps(inventory),
                                 verification_path: json.dumps(verification),
                                 count_path: json.dumps(reduced), file: source_before_new_test})
        protected = SimpleNamespace(fileset={INVENTORY}, read=self.read)
        with self.assertRaisesRegex(CatalogError, "main_fu_protected_test_reduction:C4"):
            preserve_protected_tests(protected, proposed)
        contract = strict_json(self.read("scripts/ci/integration_contract.json"))
        legacy = strict_json(self.read("tests/expected-counts.json"))["suites"]
        legacy["ci_policy"]["tests"] = contract["baseline_counts"]["ci_policy"]["tests"] - 1
        with self.assertRaisesRegex(CatalogError, "baseline_count_reduction:ci_policy"):
            check_floor(contract, load_map(Tree()), legacy)
