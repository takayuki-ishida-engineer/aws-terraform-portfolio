"""Offline DAG constructor contract. No Airflow or Kubernetes runtime is loaded."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

import warehouse_dbt
import warehouse_dbt_deployment as deployment


ACCOUNT = "000000000000"
REGION = "ca-central-1"
REPOSITORY = f"{ACCOUNT}.dkr.ecr.{REGION}.amazonaws.com/fixture/dbt"
REF = {
    "namespace": "warehouse-dbt",
    "service_account": "warehouse-runtime",
    "image_digest": "sha256:" + "0" * 64,
    "role_arn": f"arn:aws:iam::{ACCOUNT}:role/fixture-warehouse-dbt",
}


class WarehouseDbtContract(unittest.TestCase):
    def build(self, ref=REF, **override):
        options = dict(image_repository=REPOSITORY, kubernetes_conn_id="fixture-a3", timeout_seconds=300,
                       account_id=ACCOUNT, region=REGION)
        return warehouse_dbt.build_warehouse_dbt_dag(ref, **(options | override))

    def test_build_uses_scoped_digest_pinned_ephemeral_pod(self):
        captured = {}

        class DagFixture:
            def __init__(self, **kwargs):
                captured["dag"] = kwargs

            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

        def pod_fixture(**kwargs):
            captured["pod"] = kwargs

        sdk = ModuleType("airflow.sdk")
        sdk.DAG = DagFixture
        pod = ModuleType("airflow.providers.cncf.kubernetes.operators.pod")
        pod.KubernetesPodOperator = pod_fixture
        with patch.dict(sys.modules, {sdk.__name__: sdk, pod.__name__: pod}):
            self.assertIsInstance(self.build(), DagFixture)

        self.assertEqual(captured["dag"]["dag_id"], "a3_warehouse_dbt")
        self.assertIsNone(captured["dag"]["schedule"])
        self.assertTrue(captured["dag"]["is_paused_upon_creation"])
        self.assertEqual(captured["pod"]["image"], REPOSITORY + "@" + REF["image_digest"])
        self.assertEqual(captured["pod"]["namespace"], REF["namespace"])
        self.assertEqual(captured["pod"]["service_account_name"], REF["service_account"])
        self.assertEqual(captured["pod"]["cmds"], ["dbt"])
        self.assertEqual(captured["pod"]["arguments"], ["build"])
        self.assertEqual(captured["pod"]["kubernetes_conn_id"], "fixture-a3")
        self.assertFalse(captured["pod"]["in_cluster"])
        self.assertEqual(captured["pod"]["execution_timeout"], timedelta(seconds=300))
        self.assertEqual(captured["pod"]["on_finish_action"], "delete_pod")
        self.assertEqual(captured["pod"]["retries"], 0)

    def test_invalid_or_cross_scope_binding_fails_before_operator_import(self):
        with patch.dict(sys.modules, {"airflow": None, "airflow.sdk": None}):
            for ref, options in (
                ({}, {}),
                (REF | {"image_digest": "latest"}, {}),
                (REF | {"role_arn": "arn:aws:iam::111111111111:role/foreign"}, {}),
                (REF | {"namespace": "../other"}, {}),
                (REF, {"image_repository": REPOSITORY + ":latest"}),
                (REF, {"image_repository": REPOSITORY.replace(REGION, "us-east-1")}),
                (REF, {"kubernetes_conn_id": ""}),
                (REF, {"timeout_seconds": 0}),
            ):
                with self.subTest(ref=ref, options=options), self.assertRaises(ValueError):
                    self.build(ref, **options)

    def test_no_automatic_dag_registration(self):
        self.assertFalse(hasattr(warehouse_dbt, "dag"))



class WarehouseDbtDeployment(unittest.TestCase):
    def setUp(self):
        ci = Path(__file__).resolve().parents[2] / "scripts/ci"
        self.enterContext(patch.object(sys, "path", [str(ci), *sys.path]))
        from draft_interface_binding import catalog, digest

        edges, versions, _, _, _, _ = catalog()
        self.scope = dict(project="fixture", environment="dev", partition="aws", account_id=ACCOUNT,
                          region=REGION)
        self.now = datetime(2026, 12, 3, 12, 10, tzinfo=timezone.utc)
        self.cutoff = self.now + timedelta(minutes=3)
        self.commit = "a" * 40
        mwaa = {
            "environment_arn": f"arn:aws:airflow:{REGION}:{ACCOUNT}:environment/fixture",
            "execution_role_arn": f"arn:aws:iam::{ACCOUNT}:role/fixture-mwaa",
            "dag_bucket_arn": "arn:aws:s3:::fixture-warehouse-dags",
        }
        self.target = deployment.DeploymentTarget(
            REPOSITORY, REF["namespace"], REF["service_account"], REF["role_arn"],
            REF["image_digest"], "c" * 64, "fixture-a3", "d" * 64,
        )
        self.raw_envelopes, approvals, evidence, states = {}, {}, {}, {}
        gate_status = {}
        for edge_id, payload in (("E071", mwaa), ("E072", REF)):
            edge = edges[edge_id]
            interface_id = edge["interface_id"]
            root = edge["producer"].split(":", 1)[0]
            state = dict(root=root, backend_kind="S3",
                         state_key=f"fixture/dev/{REGION}/{root}/terraform.tfstate",
                         lineage="00000000-0000-0000-0000-000000000000")
            states[root] = state
            gate_status.update(dict.fromkeys(edge["evidence_gate_ids"], "CLOSED"))
            subject = dict(interface_id=interface_id, source_commit=self.commit,
                           producer={"root": root, "phase": edge["producer"]},
                           consumer={"root": "data-warehouse", "phase": "data-warehouse:dag"},
                           payload_sha256=digest(payload))
            approval_ref, evidence_ref = f"AP-{edge_id}", f"EV-{edge_id}"
            record = dict(scope=self.scope, subject=subject, expires_at="2026-12-03T12:13:00Z")
            approvals[approval_ref] = dict(record, status="APPROVED")
            evidence[evidence_ref] = dict(record, status="VERIFIED", sha256="b" * 64,
                                          **{"class": "OFFLINE"})
            envelope = dict(subject, schema_version=2, interface_version=versions[interface_id],
                            deployment_scope=self.scope, resource_scope=self.scope,
                            state_identity=state, issued_at="2026-12-03T12:00:00Z",
                            expires_at="2026-12-03T12:20:00Z", approval_ref=approval_ref,
                            evidence_refs=[evidence_ref], readiness={"state": "READY", "open_gates": []},
                            evidence_class="OFFLINE", payload=payload)
            self.raw_envelopes[edge_id] = json.dumps(envelope).encode()
        context = dict(context_id="TC-FIXTURE", source="GIT_OBJECT_READBACK",
                       retrieved_at="2026-12-03T12:05:00Z", now="2026-12-03T12:06:00Z",
                       approvals=approvals, evidence_catalog=evidence, gate_status=gate_status,
                       state_registry=states, reviewed_commits=[self.commit])
        self.context = json.dumps(dict(context, context_sha256=digest(context))).encode()
        self.source = Path(warehouse_dbt.__file__).read_bytes()
        self.source_digest = hashlib.sha256(self.source).hexdigest()

    def package(self, **overrides):
        args = dict(envelopes=self.raw_envelopes, context_bytes=self.context,
                    context_sha256=hashlib.sha256(self.context).hexdigest(), scope=self.scope,
                    mwaa_dbt=True, target=self.target, generation=7, source_commit=self.commit,
                    dag_bytes=self.source, reviewed_dag_sha256=self.source_digest,
                    expires_at=self.now + timedelta(minutes=8), now=self.now)
        return deployment.build_package(**(args | overrides))

    def pin(self, raw, **overrides):
        args = dict(generation=7, scope=self.scope, package_sha256=hashlib.sha256(raw).hexdigest(),
                    dag_commit=self.commit, dag_sha256=self.source_digest,
                    expires_at=self.now + timedelta(minutes=9))
        return deployment.PackagePin(**(args | overrides))

    def test_verified_package_is_deterministic_and_stays_blocked(self):
        raw = self.package()
        self.assertEqual(raw, self.package())
        with patch.dict(sys.modules, {"airflow": None, "airflow.sdk": None}):
            receipt = deployment.inspect_package(raw, pin=self.pin(raw), now=self.now)
        self.assertEqual(receipt["activation"], "BLOCKED")
        self.assertEqual(receipt["expires_at"], "2026-12-03T12:13:00Z")
        self.assertEqual(receipt["edges"]["E071"]["payload"]["execution_role_arn"],
                         f"arn:aws:iam::{ACCOUNT}:role/fixture-mwaa")
        self.assertEqual(receipt["edges"]["E072"]["payload"], REF)
        self.assertNotIn("dag_source_utf8", receipt)

    def test_selection_and_stage_one_inputs_fail_closed(self):
        from dataclasses import replace

        self.assertIsNone(self.package(mwaa_dbt=False, envelopes={}))
        for options, error in (
            ({"mwaa_dbt": False}, "inactive-edge"),
            ({"mwaa_dbt": None}, "predicate-or-scope"),
            ({"envelopes": {"E072": self.raw_envelopes["E072"]}}, "E071-envelope"),
            ({"context_sha256": "e" * 64}, "independent-context-digest"),
            ({"target": replace(self.target, namespace="other")}, "target-e072-mismatch"),
            ({"dag_bytes": b"tampered"}, "reviewed-source-required"),
            ({"source_commit": "e" * 40}, "unreviewed-dag-source"),
        ):
            with self.subTest(options=list(options)), self.assertRaisesRegex(ValueError, error):
                self.package(**options)

    def test_discovery_rejects_partial_expired_and_wrong_generation(self):
        raw = self.package()
        for candidate, pin, now, error in (
            (raw, None, self.now, "independent-package-pin"),
            (raw[:-8], self.pin(raw), self.now, "package-incomplete"),
            (raw, self.pin(raw, generation=8), self.now, "generation-or-scope"),
            (raw, self.pin(raw, scope=self.scope | {"environment": "prod"}), self.now, "generation-or-scope"),
            (raw, self.pin(raw, dag_sha256="e" * 64), self.now, "dag-inventory"),
            (raw, self.pin(raw), self.cutoff, "package-expired"),
            (raw, self.pin(raw, expires_at=self.now), self.now, "pin-expired"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                deployment.inspect_package(candidate, pin=pin, now=now)

if __name__ == "__main__":
    unittest.main()
