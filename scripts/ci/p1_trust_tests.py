"""Run the additional P1 Trust suites using the reviewed case inventory."""
import importlib
import os
import subprocess
import sys
import unittest
from pathlib import Path

from integration_catalog import CatalogError, strict_json

ROOT = Path(__file__).resolve().parents[2]
PATH = "scripts/ci/p1-trust-expected.json"
GROUPS = {
    "test_draft_ci_route.ExactRoute": 8,
    "test_main_fu_registry.MainRegistry": 13,
    "test_draft_large_change.LargeChange": 4,
    "test_draft_w6_reservation.Reservation": 4,
    "test_draft_interface_binding.DraftBindings": 12,
    "test_draft_trusted_manifest.DraftManifestTests": 7,
}


class Results(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id())


def roster(expected):
    if not isinstance(expected, dict) or set(expected) != set(GROUPS):
        raise CatalogError("p1_trust_groups")
    for group, floor in GROUPS.items():
        names = expected[group]
        if (not isinstance(names, list) or len(names) < floor
                or any(not isinstance(name, str) or not name.startswith("test_") for name in names)
                or names != sorted(set(names))):
            raise CatalogError("p1_trust_case_floor:" + group)
    return expected


def protected_roster():
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return None
    from impact import merge_changes
    event = strict_json(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    base, _head = merge_changes(event["pull_request"]["head"]["sha"])
    if base != event["pull_request"]["base"]["sha"]:
        raise CatalogError("p1_trust_base_identity")

    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args], text=True)

    if not git("ls-tree", "--name-only", base, "--", PATH).strip():
        return None
    return roster(strict_json(git("show", base + ":" + PATH)))


def collect():
    expected = roster(strict_json((ROOT / PATH).read_text(encoding="utf-8")))
    prior = protected_roster()
    if prior is not None and any(not set(names) <= set(expected[group]) for group, names in prior.items()):
        raise CatalogError("p1_trust_base_case_reduction")
    planned = []
    suites = unittest.TestSuite()
    from main_fu_registry import all_paths
    has_projection = any((ROOT / name).is_file() for name in all_paths())
    for group in GROUPS:
        module, class_name = group.split(".")
        case_type = getattr(importlib.import_module(module), class_name)
        cases = expected[group]
        test_suite = unittest.defaultTestLoader.loadTestsFromTestCase(case_type)
        observed = [test.id() for test in test_suite]
        if observed != [group + "." + name for name in cases]:
            raise CatalogError("p1_trust_inventory:" + group)
        if not has_projection and group == "test_draft_interface_binding.DraftBindings":
            # These new cases require the actual A2 interface/edge catalogs.
            # Validate their protected IDs above on the foundation as well.
            continue
        planned.extend(observed)
        suites.addTest(test_suite)
    if len(set(planned)) != len(planned):
        raise CatalogError("p1_trust_duplicate")
    return suites, planned


def run():
    suites, planned = collect()
    result = unittest.TextTestRunner(resultclass=Results).run(suites)
    if (not result.wasSuccessful() or result.skipped or result.expectedFailures
            or result.testsRun != len(planned) or result.passed != planned):
        raise CatalogError("p1_trust_outcome")
    print(f"P1 Trust: {len(planned)} cases, 0 skips")


if __name__ == "__main__":
    try:
        run()
    except CatalogError as error:
        sys.exit(str(error))
