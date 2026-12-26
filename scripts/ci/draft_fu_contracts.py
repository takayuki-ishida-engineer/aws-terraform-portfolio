"""Explicit local collection for the 65 reviewed draft FU test cases."""
from contextlib import ExitStack
import importlib.util
from pathlib import Path
import sys
import unittest

from registered_draft_inputs import INPUTS, private_root

ROOT = Path(__file__).resolve().parents[2]
SUITES = {
    41: (
        "pr-a/A6/draft_registry_invariants.py",
        "pr-c/C1/draft_network_contract.py",
        "pr-o/O2/draft_alarm_event_contract.py",
        "pr-s/S2/draft_access_contract.py",
    ),
    24: (
        "pr-a/A4/b05_opensearch_iam_contract.py",
        "pr-c/C4/b05_rest_vpclink_tls_contract.py",
        "pr-o/O3/b05_ddb_retention_contract.py",
        "pr-o/O5/b05_ssm_schedule_contract.py",
        "pr-o/O6/b05_backup_pitr_ownership_contract.py",
        "pr-s/S1/b05_kms_retention_contract.py",
    ),
}


def suite(context):
    collected = unittest.TestSuite()
    for expected, names in SUITES.items():
        group = unittest.TestSuite()
        for name in names:
            source, fu = "docs/step3/" + name, name.split("/")[1]
            root = context.enter_context(private_root(ROOT, fu, [source])) if fu in INPUTS else ROOT
            path = root / source
            spec = importlib.util.spec_from_file_location("q1g_" + path.stem, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            group.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
        if group.countTestCases() != expected:
            raise ValueError("draft FU contract collection differs from the reviewed inventory")
        collected.addTests(group)
    return collected


if __name__ == "__main__":
    with ExitStack() as private_roots:
        result = unittest.TextTestRunner().run(suite(private_roots))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped and not result.unexpectedSuccesses else 1)
