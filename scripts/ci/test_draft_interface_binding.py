from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import unittest

from draft_interface_binding import BindingError, bind_edge, bind_root, catalog, digest


class DraftBindings(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 1, 12, 10, tzinfo=timezone.utc)
        self.scope = dict(project="sample", environment="dev", partition="aws", account_id="000000000000",
                          region="ca-central-1")
        self.state = dict(root="database", backend_kind="S3",
                          state_key="sample/dev/ca-central-1/database/terraform.tfstate",
                          lineage="00000000-0000-0000-0000-000000000000")
        payload = dict(db_identifier="sample-db", engine="rds_postgres", endpoint="example.rds.amazonaws.com",
                       port=5432, master_secret_arn="arn:aws:secretsmanager:ca-central-1:000000000000:secret:sample")
        self.subject = dict(interface_id="database-ref", producer={"root": "database", "phase": "database:resource"},
                            consumer={"root": "database", "phase": "database:protected"}, source_commit="a"*40,
                            payload_sha256=digest(payload))
        self.env = dict(self.subject, schema_version=2, interface_version=1, deployment_scope=self.scope,
                        resource_scope=self.scope, state_identity=self.state, issued_at="2026-12-01T12:00:00Z",
                        expires_at="2026-12-01T12:20:00Z", approval_ref="AP-DEMO", evidence_refs=["EV-DEMO"],
                        readiness={"state": "READY", "open_gates": []}, evidence_class="OFFLINE", payload=payload)
        valid = {"subject": deepcopy(self.subject), "scope": deepcopy(self.scope), "expires_at": "2026-12-01T12:20:00Z"}
        self.context = dict(context_id="TC-DEMO", source="GIT_OBJECT_READBACK", retrieved_at="2026-12-01T12:05:00Z",
                            now="2026-12-01T12:06:00Z", approvals={"AP-DEMO": dict(valid, status="APPROVED")},
                            evidence_catalog={"EV-DEMO": dict(valid, status="VERIFIED", sha256="b"*64, **{"class": "OFFLINE"})},
                            gate_status={"V-01":"CLOSED"}, state_registry={"database": deepcopy(self.state)},
                            reviewed_commits=["a"*40])

    def resolve(self, edge="E061", consumer="database:protected", **overrides):
        raw = json.dumps(dict(self.context, context_sha256=digest(self.context)), sort_keys=True).encode()
        data = dict(consumer_phase=consumer, expected_scope=self.scope, context_bytes=raw,
                    context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
        data.update(overrides)
        return bind_edge(edge, self.env, **data)

    def test_all_edges_have_known_schemas_and_versions(self):
        edges, versions, roots, _, _, payloads = catalog()
        self.assertEqual(len(edges), 92)
        self.assertEqual(len(roots), 20)
        self.assertTrue({e["interface_id"] for e in edges.values()} <= (set(payloads) & set(versions)))

    def test_offline_round_trip(self):
        self.assertEqual(self.resolve()["payload"], self.env["payload"])

    def test_refuse_context_digest_scope_and_wrong_phase(self):
        for args, reason in (({"context_digest": "f"*64}, "independent-context-digest"),
                             ({"expected_scope": dict(self.scope, environment="prod")}, "scope-mismatch"),
                             ({"consumer": "database:resource"}, "wrong-consumer-phase")):
            with self.subTest(reason=reason), self.assertRaisesRegex(BindingError, reason):
                self.resolve(**args)

    def test_conditional_edge_requires_explicit_predicate(self):
        self.env = None
        edge = "E031"
        self.assertEqual(self.resolve(edge, "database:resource")["status"], "BLOCKED")
        self.assertEqual(self.resolve(edge, "database:resource", predicate_value=False)["status"], "NOT_SELECTED")
        self.assertEqual(self.resolve(edge, "database:resource", predicate_value=True)["reason"], "envelope-missing")

    def test_scope_and_freshness_of_approval(self):
        self.context["approvals"]["AP-DEMO"]["scope"]["environment"] = "prod"
        with self.assertRaisesRegex(BindingError, "approval-scope-or-freshness"):
            self.resolve()
        self.context["retrieved_at"] = "2026-12-01T11:00:00Z"
        with self.assertRaisesRegex(BindingError, "stale-or-future-input"):
            self.resolve()

    def test_foreign_payload_state_drift_and_payload_digest(self):
        self.env["payload"]["master_secret_arn"] = "arn:aws:secretsmanager:ca-central-1:000000000001:secret:sample"
        with self.assertRaisesRegex(BindingError, "payload-digest"):
            self.resolve()
        self.env["payload_sha256"] = digest(self.env["payload"])
        with self.assertRaisesRegex(BindingError, "foreign-payload-arn"):
            self.resolve()
        self.env["payload"]["master_secret_arn"] = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:sample"
        self.env["payload_sha256"] = digest(self.env["payload"])
        self.context["state_registry"]["database"]["lineage"] = "11111111-1111-1111-1111-111111111111"
        with self.assertRaisesRegex(BindingError, "state-identity-changed"):
            self.resolve()

    def test_open_gate_and_missing_context_are_independent(self):
        self.context["gate_status"]["V-01"] = "OPEN"
        self.assertEqual(self.resolve()["gates"], ["V-01"])
        self.assertEqual(self.resolve(context_bytes=None)["reason"], "independent-context-missing")

    def test_live_record_refused(self):
        self.env["evidence_class"] = "LIVE"
        with self.assertRaisesRegex(BindingError, "offline-evidence-required"):
            self.resolve()

    def test_root_readiness_keeps_edges_independent(self):
        raw = json.dumps(dict(self.context, context_sha256=digest(self.context)), sort_keys=True).encode()
        args = dict(context_bytes=raw, context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
        result = bind_root("database", ["database:protected"], self.scope, {"E061": self.env},
                           {"backup_database": False}, **args)
        self.assertEqual(result["E061"]["status"], "READY_OFFLINE")
        self.assertEqual(result["E064"]["status"], "NOT_SELECTED")
        with self.assertRaisesRegex(BindingError, "unexpected-root-envelope"):
            bind_root("database", ["database:protected"], self.scope, {"E011": self.env}, {}, **args)
