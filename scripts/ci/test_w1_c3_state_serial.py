"""Offline-only synthetic witnesses for the proposed shared serial bound; no real state."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local-workflow"))
import preflight


class W1StateSerial(unittest.TestCase):
    def test_safe_integer_type_and_bound(self):
        for value in (0, 1, 9007199254740991):
            with self.subTest(value=value):
                self.assertTrue(preflight._valid_state_serial(value))
        for value in (-1, 9007199254740992, True, False, None, "0", 1.0):
            with self.subTest(value=value):
                self.assertFalse(preflight._valid_state_serial(value))

    def test_approval_and_observed_reject_bad_types_independently(self):
        catalog = preflight.load_root_catalog()
        stamp = "2030-01-01T00:05:00Z"
        fixed = dict(status="APPROVED", approval_id="fixture-approval", operation_id="fixture-op",
                     issued_at=stamp, expires_at="2030-01-01T00:10:00Z", root="network", action="apply",
                     scope=dict(project="fixture", environment="dev", partition="aws", region="ca-central-1",
                                account_id="123456789012"),
                     backend_kind="LOCAL", backend_identity="local:terraform.tfstate", state_presence="PRESENT",
                     state_lineage="fixture-lineage", plan_sha256="a" * 64,
                     effective_input_sha256="b" * 64, provider_lock_sha256="c" * 64,
                     source_commit="d" * 40, source_tree="e" * 40, addresses_sha256="f" * 64)
        def check(a, b):
            approval = dict(fixed, state_serial=a)
            observed = dict(approval, state_serial=b, retrieved_at=stamp, plan_verification="PASS")
            return preflight.verify_plan_binding(
                catalog=catalog, catalog_digest=preflight.ROOT_CATALOG_CANONICAL_SHA256,
                approval=approval, expected_approval_digest=preflight.canonical(approval), observed=observed,
                now=datetime(2030, 1, 1, 0, 5, tzinfo=timezone.utc))
        for x in (0, 9007199254740991):
            self.assertEqual(check(x, x), "STATE_BINDING_MATCH")
        for a, b in ((1, True), (0, False), (1, 1.0), (True, 1), (1.0, 1), (-1, -1),
                     (9007199254740992, 9007199254740992)):
            with self.subTest(approval=a, observed=b):
                with self.assertRaisesRegex(preflight.Rejected, "state_metadata"):
                    check(a, b)

    def test_metadata_parser_with_mocked_process_only(self):
        root = MagicMock()
        root.__truediv__.return_value.is_symlink.return_value = False
        for serial, accepted in ((0, True), (9007199254740991, True), (9007199254740992, False),
                                 (-1, False), (True, False), ("1", False), (1.0, False)):
            response = SimpleNamespace(returncode=0, stdout=json.dumps({"lineage": "fixture", "serial": serial}))
            with self.subTest(serial=serial), patch.object(preflight, "terraform_environment", return_value={}), \
                    patch.object(preflight.subprocess, "run", return_value=response):
                if accepted:
                    self.assertEqual(preflight.current_state(root, "uninvoked", {}, None), ("PRESENT", "fixture", serial))
                else:
                    with self.assertRaisesRegex(preflight.Rejected, "state_metadata"):
                        preflight.current_state(root, "uninvoked", {}, None)
