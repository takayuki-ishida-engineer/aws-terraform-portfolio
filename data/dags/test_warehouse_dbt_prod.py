"""PROD projection and quality binding of the offline warehouse dbt package. No Airflow runtime is loaded.

test_warehouse_dbt.py stays byte-identical, because its IDs and bytes are registered in the permanent FU
registry. This file reuses that synthetic fixture and changes only the scope and the State keys to PROD.
"""

from datetime import timedelta
import hashlib
import json
import unittest
from unittest.mock import patch

import test_warehouse_dbt as base
import warehouse_dbt
import warehouse_dbt_deployment as deployment


def prod(value):
    """Return the same synthetic value with the PROD environment and PROD State keys."""
    if isinstance(value, dict):
        return {key: "prod" if (key, item) == ("environment", "dev") else prod(item)
                for key, item in value.items()}
    if isinstance(value, list):
        return [prod(item) for item in value]
    return value.replace("fixture/dev/", "fixture/prod/") if isinstance(value, str) else value


class ProdProjectionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = base.WarehouseDbtDeployment()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        from draft_interface_binding import digest

        self.fixture.scope = prod(self.fixture.scope)
        self.fixture.raw_envelopes = {edge: json.dumps(prod(json.loads(raw))).encode()
                                      for edge, raw in self.fixture.raw_envelopes.items()}
        context = prod(json.loads(self.fixture.context))
        del context["context_sha256"]
        self.fixture.context = json.dumps(dict(context, context_sha256=digest(context))).encode()
        self.approved = {
            "warehouse_input_database": "warehouse_fixture",
            "warehouse_input_schema": "approved",
            "warehouse_input_table": "events",
            "warehouse_projection_columns": ["event_id", "observed_at"],
        }
        # Independent synthetic data-owner document, not derived from a candidate package.
        approval = {"generation": 7, "scope": dict(self.fixture.scope), "vars": self.approved}
        words = json.dumps(approval, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.expected = hashlib.sha256(words).hexdigest()
        # Synthetic upstream projection. A release operator must never compute its own approval.
        self.quality = {
            "scope": self.fixture.scope, "generation": 7, "projection_sha256": self.expected,
            "ruleset_sha256": "3"*64, "release_ref_sha256": "4"*64,
            "emr_state": "SUCCESS", "dq_status": "SUCCEEDED", "required_rules": ["a", "b"],
            "rule_results": [{"name": n, "result": "PASS"} for n in ("a", "b")],
            "issued_at": deployment._stamp(self.fixture.now),
            "valid_until": deployment._stamp(self.fixture.now + timedelta(seconds=45)),
        }
        self.reviewed_quality_sha = hashlib.sha256(json.dumps(
            self.quality, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()

    def test_quality_rejects_missing_failed_duplicate_scope_and_expiry(self):
        for changes in (
            {"required_rules": []}, {"rule_results": []}, {"emr_state": "SUCCEEDED"},
            {"dq_status": "SUCCESS"}, {"generation": 8}, {"projection_sha256": "b"*64},
            {"valid_until": deployment._stamp(self.fixture.now)},
            {"rule_results": [{"name":"a","result":"PASS"},{"name":"a","result":"PASS"}]},
            {"rule_results": [{"name":"a","result":"PASS"},{"name":"b","result":"ERROR"}]},
        ):
            candidate = self.quality | changes
            # An independently pinned but bad synthetic result must still be rejected by content.
            pin = hashlib.sha256(deployment._canonical(candidate)).hexdigest()
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                deployment.reviewed_quality(candidate, pin, self.fixture.scope, 7,
                                            self.expected, self.fixture.now)

    def test_quality_missing_pin_and_wrong_payload(self):
        for doc, pin in ((None, self.reviewed_quality_sha), (self.quality, None),
                         (self.quality, "f"*64)):
            with self.subTest(doc=doc is None, pin=pin), self.assertRaises(ValueError):
                deployment.reviewed_quality(doc, pin, self.fixture.scope, 7,
                                            self.expected, self.fixture.now)

    def test_short_quality_window_caps_package(self):
        raw = self.fixture.package(projection=self.approved, reviewed_projection_sha256=self.expected,
                                   quality=self.quality, reviewed_quality_sha256=self.reviewed_quality_sha)
        obj = json.loads(raw)
        self.assertEqual(obj["expires_at"], self.quality["valid_until"])
        self.assertEqual(obj["deployment"]["quality_evidence_sha256"], self.reviewed_quality_sha)
        with self.assertRaisesRegex(ValueError, "package-expired"):
            deployment.inspect_package(raw, pin=self.fixture.pin(raw),
                                       now=deployment._instant(self.quality["valid_until"]))

    def test_reviewed_prod_package(self):
        raw = self.fixture.package(projection=self.approved, reviewed_projection_sha256=self.expected,
                                   quality=self.quality, reviewed_quality_sha256=self.reviewed_quality_sha)
        state = deployment.inspect_package(raw, pin=self.fixture.pin(raw), now=self.fixture.now)
        self.assertEqual(state["deployment"]["dbt_vars"], self.approved)
        self.assertEqual(state["activation"], "BLOCKED")

    def test_old_prod_package_is_rejected_even_when_package_pin_matches(self):
        raw = self.fixture.package(projection=self.approved, reviewed_projection_sha256=self.expected,
                                   quality=self.quality, reviewed_quality_sha256=self.reviewed_quality_sha)
        obj = json.loads(raw)
        del obj["deployment"]["dbt_vars"]
        del obj["deployment"]["dbt_vars_sha256"]
        old = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        with self.assertRaisesRegex(ValueError, "projection-inventory"):
            deployment.inspect_package(old, pin=self.fixture.pin(old), now=self.fixture.now)

    def test_reordering_and_wrong_generation_cannot_reuse_receipt(self):
        candidate = dict(self.approved, warehouse_projection_columns=["observed_at", "event_id"])
        for values, generation in ((candidate, 7), (self.approved, 8)):
            with self.subTest(generation=generation), self.assertRaisesRegex(ValueError, "projection-not-reviewed"):
                deployment.projection_binding(self.fixture.scope, generation, values, self.expected)

    def test_issued_vars_reach_blocked_dag(self):
        raw = self.fixture.package(projection=self.approved, reviewed_projection_sha256=self.expected,
                                   quality=self.quality, reviewed_quality_sha256=self.reviewed_quality_sha)
        state = deployment.inspect_package(raw, pin=self.fixture.pin(raw), now=self.fixture.now)
        with patch("warehouse_dbt_discovery.discover_startup", return_value=state), patch.object(
            warehouse_dbt, "build_warehouse_dbt_dag"
        ) as build:
            warehouse_dbt._register_startup_candidate({}, self.fixture.now)
        self.assertEqual(build.call_args.kwargs["dbt_vars"], self.approved)
        self.assertIs(build.call_args.kwargs["runtime_blocked"], True)

    def test_shape_and_identifier_boundaries(self):
        self.assertEqual(deployment.projected_values(dict(self.approved, warehouse_input_table="a"*63))
                         ["warehouse_input_table"], "a"*63)
        for changes in (
            {"warehouse_input_table": "a"*64}, {"warehouse_input_table": "a.b"},
            {"warehouse_projection_columns": []}, {"warehouse_projection_columns": ["a", "a"]},
            {"warehouse_projection_columns": ["*"]}, {"extra": "unexpected"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                deployment.projected_values(dict(self.approved, **changes))


if __name__ == "__main__":
    unittest.main()
