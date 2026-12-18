from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest import mock

import draft_interface_binding as B
from draft_interface_binding import BindingError, bind_edge, bind_producer_output, bind_root, catalog, compose_network_v1_binding, digest

# Batch 12A SA02 fixed ledger (copied constants; never read back from catalog() for the expectation).
CURRENT_ROOTS = ("tfstate", "network", "platform", "api", "serverless-api", "registry", "developer-access", "kms",
                 "access", "security-baseline", "network-protection", "edge", "database", "observability",
                 "ops-automation", "backup", "data-streaming", "data-warehouse", "platform-addons", "ec2-service",
                 "artifactory", "cost-guardrails", "external-services", "storage", "technology-selection",
                 "vault-config")
CURRENT_DESCRIPTORS = {name: int(version) for name, version in (item.split("@") for item in (
    "network-v1@1 network-v2@2 dns-policy-ref@1 firewall-ref@1 firewall-readiness@1 route-readiness@1 key-ref@1 "
    "identity-ref@1 pki-ref@1 certificate-ref@1 api-ref@1 platform-ref@1 explicit-serverless-ref@1 edge-ref@1 "
    "artifact-ref@1 bootstrap-input@1 protected-bootstrap-evidence@1 bootstrap-readiness@1 argo-readiness@1 "
    "database-ref@1 vault-ref@1 backup-target-ref@1 backup-coverage@1 telemetry-ref@1 operations-ref@1 signal-ref@1 "
    "stream-ref@1 data-sink-ref@1 warehouse-ref@1 mwaa-ref@1 dbt-execution-ref@1 data-route-ref@1 backend-ref@1 "
    "selection-ref@1 storage-ref@1 audit-delivery-ref@1 audit-ref@1 security-lake-ref@1 vendor-destination-ref@1 "
    "egress-allowlist-ref@1 hashicorp-vault-ref@1 waf-ref@1 network-capacity-ref@1 network-endpoint-ref@1 "
    "compute-ref@1 database-boundary-ref@1 streaming-boundary-ref@1 warehouse-boundary-ref@1 search-boundary-ref@1 "
    "jfrog-artifact-ref@1 telemetry-ref-v2@2 telemetry-log-source-ref@1 operations-helix-transport-ref@1 "
    "helix-queue-ref@1 helix-egress-allowlist-ref@1").split())}
LEGACY_WITNESSES = {
    "E009": ("network-v1", "network:ready", "platform:base", None),
    "E031": ("key-ref", "kms:base", "database:resource", "cmk_database_resource"),
    "E061": ("database-ref", "database:resource", "database:protected", None),
}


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
        """BND-01 (12A FIX): the historical 92/20 pin stays in INT00Contracts; this is the current ledger."""
        compiled = catalog()
        self.assertEqual(len(compiled), 6)
        edges, versions, roots, _, _, payloads = compiled
        self.assertEqual(set(edges), {f"E{i:03}" for i in range(1, 141)})
        self.assertEqual(set(roots), set(CURRENT_ROOTS))
        self.assertEqual(versions, CURRENT_DESCRIPTORS)
        self.assertTrue({e["interface_id"] for e in edges.values()} <= (set(payloads) & set(versions)))
        for eid, (interface, producer, consumer, predicate) in LEGACY_WITNESSES.items():
            with self.subTest(case_id="BND-01.legacy_witness", edge=eid):
                self.assertEqual((edges[eid]["interface_id"], edges[eid]["producer"], edges[eid]["consumer"],
                                  edges[eid]["required_when"]), (interface, producer, consumer, predicate))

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


    def test_readback_output_must_equal_verified_payload(self):
        raw = json.dumps(dict(self.context, context_sha256=digest(self.context)), sort_keys=True).encode()
        args = dict(consumer_phase="database:protected", expected_scope=self.scope, context_bytes=raw,
                    context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
        self.assertEqual(bind_producer_output("E061", {}, self.env, **args)["reason"], "producer-output-missing")
        outs = {"database-ref": self.env["payload"], "other": "ignored"}
        outcome = bind_producer_output("E061", outs, self.env, **args)
        self.assertEqual(outcome["payload"], self.env["payload"])
        self.assertNotIn("other", outcome)
        outs["database-ref"] = dict(self.env["payload"], port=4444)
        with self.assertRaisesRegex(BindingError, "producer-output-identity"):
            bind_producer_output("E061", outs, self.env, **args)


    def test_network_projection_binding_rejects_digest_route_and_foreign_state(self):
        v1 = dict(interface_version=1, scope={k:v for k,v in self.scope.items() if k != "project"}, vpc_id="vpc-00000000",
                  vpc_cidr="10.0.0.0/16", private_subnet_ids={"private-a":"subnet-00000000"}, public_subnet_ids={},
                  subnet_azs={"private":{"private-a":"ca-central-1a"},"public":{}}, private_route_table_id="rtb-00000000",
                  private_route_table_ids_by_az={"ca-central-1a":"rtb-00000000"},
                  private_route_table_ids_by_subnet={"private-a":"rtb-00000000"}, public_route_table_id=None,
                  internet_gateway_id=None, nat_gateway_ids_by_az={}, nat_eips_by_az={},
                  endpoint_ids={"gateway":{},"interface":{}}, routing_mode="legacy_shared")
        v2 = dict(deepcopy(v1), interface_version=2, scope=self.scope,
                  subnet_az_ids={"private":{"private-a":"cac1-az1"},"public":{}})
        state = dict(self.state, root="network", state_key="sample/dev/ca-central-1/network/terraform.tfstate")
        rec = dict(deployment_scope=self.scope, state_identity=state, source_commit="a"*40,
                   issued_at="2026-12-01T12:00:00Z", expires_at="2026-12-01T12:20:00Z",
                   v1_payload_sha256=digest(v1), v2_payload_sha256=digest(v2), evidence_refs=["EV-DEMO"], readiness="READY")

        def compose(record, expected=None):
            raw = json.dumps(record, sort_keys=True).encode()
            return compose_network_v1_binding(v1, v2, raw, expected_receipt_digest=expected or hashlib.sha256(raw).hexdigest(),
                                              expected_scope=self.scope, now=self.now)

        output = compose(rec)
        self.assertEqual(output["subnet_bindings"]["private-a"]["route_table_id"], "rtb-00000000")
        for change in ({"project": "another-project"}, {"environment": "prod"}, {"region": "us-east-1"}):
            with self.subTest(change=change), self.assertRaisesRegex(BindingError, "network-scope"):
                compose(rec | {"deployment_scope": self.scope | change})
        with self.assertRaisesRegex(BindingError, "network-receipt-digest"):
            compose(rec, "f"*64)
        with self.assertRaisesRegex(BindingError, "network-state-key"):
            compose(dict(rec, state_identity=dict(state, state_key=self.state["state_key"])))
        v2["private_route_table_ids_by_subnet"] = {"private-a":"rtb-00000001"}
        with self.assertRaisesRegex(BindingError, "network-legacy-projection"):
            compose(dict(rec, v2_payload_sha256=digest(v2)))

    def test_b05_operator_readback_binds_design_identity_and_never_activates(self):
        from draft_interface_binding import B05_PROFILES, bind_b05_profile

        prefix = "arn:aws:kms:ca-central-1:000000000000:key/"
        key = prefix + "12345678-0000-0000-0000-000000000000"
        role = "arn:aws:iam::000000000000:role/"
        fixtures = {
            "S1": {"key_ref": key, "administrator": role + "admin"},
            "C4": {"target": "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/draft/0123456789abcdef",
                   "origin_host": "backend.example.invalid"},
            "O3": {"table": "arn:aws:dynamodb:ca-central-1:000000000000:table/sample", "key_ref": key},
            "O5": {"instance": "arn:aws:ec2:ca-central-1:000000000000:instance/i-1234567890abcdef0", "role": role+"schedule"},
            "O6": {"source": "arn:aws:rds:ca-central-1:000000000000:db:sample", "recovery_key": key, "retention_days": 35},
            "A4": {"master": role + "admin", "application": role + "app", "key_ref": key,
                   "vpc_endpoint": "arn:aws:ec2:ca-central-1:000000000000:vpc-endpoint/vpce-1234567890abcdef0"},
        }
        for fu, inputs in fixtures.items():
            with self.subTest(fu=fu):
                scoped = lambda changes: bind_b05_profile(fu, self.scope, inputs, **changes, now=self.now)
                review = dict(schema="b05-operator-readback-v1", fu=fu, decision="OD-SYNTHETIC", scope=self.scope,
                              issued_at="2026-12-01T12:00:00Z", expires_at="2026-12-01T12:20:00Z",
                              design_sha256=digest(B05_PROFILES[fu][0]), operator_inputs_sha256=digest(inputs),
                              status="VERIFIED_OFFLINE", unresolved=[])
                pack = lambda record: json.dumps(record, sort_keys=True).encode()
                raw = pack(review)
                bind = lambda raw: scoped(dict(review_bytes=raw, review_sha256=hashlib.sha256(raw).hexdigest()))
                self.assertEqual(bind(raw)["activation"], "BLOCKED")
                self.assertEqual(bind(raw)["operator_inputs"], inputs)
                self.assertEqual(bind(pack(review | {"unresolved": ["B-05"]}))["status"], "BLOCKED")
                self.assertEqual(scoped(dict(review_bytes=None, review_sha256=None))["status"], "BLOCKED")
                for changed, reason in (({"operator_inputs_sha256": "0"*64}, "subject"),
                                        ({"design_sha256": "0"*64}, "subject"),
                                        ({"expires_at": "2026-12-01T12:01:00Z"}, "expiry")):
                    with self.assertRaisesRegex(BindingError, reason):
                        bind(pack(review | changed))
                with self.assertRaisesRegex(BindingError, "b05-protected-digest"):
                    scoped(dict(review_bytes=raw, review_sha256="0"*64))
                with self.assertRaisesRegex(BindingError, "b05-operator-inputs"):
                    bind_b05_profile(fu, self.scope, inputs | {"activate": True}, review_bytes=raw,
                                     review_sha256=hashlib.sha256(raw).hexdigest(), now=self.now)


# Batch 12A SA02 classes (written, not run). The legacy fixture L is DraftBindings' own setUp
# and resolve, reused without inheriting its tests. Exits (subprocess, socket, URL opener) fail
# on call; the binder, schema validators, digest and predicates run unmocked.
# Held, not constructed in 12A: strict generation fixtures (BND-02, BND-05, BND-08 strict,
# BND-13, BND-14 bundle, catalog-raw-identity of BND-01), BND-15/16 additions (BND-16 actor
# proof is a SOURCE_GAP), PRF-01, PRF-02, PRF-03 public part, PRF-04, DEP-01..16, DEP-17 beyond
# the witnesses, DEP-18..20, HX-01..04, HX-06..08.
# Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
class _Legacy:
    setUp_fixture = DraftBindings.setUp
    resolve = DraftBindings.resolve

    def setUp(self):
        self.setUp_fixture()
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def raw(self, context=None, **replace):
        body = dict(self.context if context is None else context)
        body = dict(body, context_sha256=digest(body))
        body.update(replace)
        return json.dumps(body, sort_keys=True).encode()

    def assertReason(self, reason, call, *args, **kwargs):
        with self.assertRaises(BindingError) as caught:
            call(*args, **kwargs)
        self.assertEqual(str(caught.exception), reason)

    def unchanged(self, call):
        before = deepcopy((self.env, self.context))
        result = call()
        self.assertEqual((self.env, self.context), before)
        return result


class BinderGenerationCases(_Legacy, unittest.TestCase):
    def test_bnd_03(self):
        with self.subTest(case_id="BND-03.legacy_ready"):
            result = self.unchanged(self.resolve)
            self.assertEqual(result, {"status": "READY_OFFLINE", "edge": "E061", "payload": self.env["payload"]})
        with self.subTest(case_id="BND-03.unknown_edge"):
            self.assertReason("unknown-edge", self.resolve, edge="E141")
        with self.subTest(case_id="BND-03.wrong_consumer_phase"):
            self.assertReason("wrong-consumer-phase", self.resolve, consumer="database:resource")
        for case, field, value, reason in (
                ("interface_version", "interface_version", 2, "wrong-interface"),
                ("producer_phase", "producer", {"root": "database", "phase": "database:protected"}, "wrong-producer"),
                ("consumer_phase", "consumer", {"root": "database", "phase": "database:resource"}, "wrong-consumer")):
            with self.subTest(case_id="BND-03." + case):
                original, self.env = self.env, dict(deepcopy(self.env), **{field: value})
                try:
                    self.assertReason(reason, self.resolve)
                finally:
                    self.env = original

    def test_bnd_04(self):
        for key, value in (("project", "other"), ("environment", "stg"), ("region", "us-east-1"),
                           ("account_id", "111111111111"), ("partition", "aws-cn")):
            with self.subTest(case_id="BND-04.expected_scope", field=key):
                self.assertReason("scope-mismatch", self.resolve, expected_scope=dict(self.scope, **{key: value}))
        foreign = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:sample"
        with self.subTest(case_id="BND-04.nested_arn_digest_fixed"):
            self.env["payload"] = dict(self.env["payload"], master_secret_arn=foreign)
            self.assertReason("payload-digest", self.resolve)
        with self.subTest(case_id="BND-04.nested_arn_resealed"):
            self.env["payload_sha256"] = digest(self.env["payload"])
            self.assertReason("foreign-payload-arn", self.resolve)

    def test_bnd_06(self):
        with self.subTest(case_id="BND-06.registry_missing"):
            self.context["state_registry"] = {}
            self.assertEqual(self.resolve(), {"status": "BLOCKED", "reason": "state-identity-missing"})
        with self.subTest(case_id="BND-06.lineage_changed"):
            self.context["state_registry"] = {"database": dict(self.state,
                                                               lineage="11111111-1111-4111-8111-111111111111")}
            self.assertReason("state-identity-changed", self.resolve)
        with self.subTest(case_id="BND-06.backend_kind_changed"):
            self.context["state_registry"] = {"database": dict(self.state, backend_kind="LOCAL")}
            self.assertReason("state-identity-changed", self.resolve)

    def test_bnd_07(self):
        with self.subTest(case_id="BND-07.known_answer"):
            self.assertEqual(digest({"a": 1, "b": 2}),
                             "43258cff783fe7036d8a43033f830adfc60ec037382473548ac742b888292777")
        with self.subTest(case_id="BND-07.order_and_whitespace"):
            compact, spaced = b'{"a":1,"b":2}', b'{ "b": 2,\n  "a": 1 }'
            self.assertEqual(digest(json.loads(compact)), digest(json.loads(spaced)))
            self.assertNotEqual(hashlib.sha256(compact).hexdigest(), hashlib.sha256(spaced).hexdigest())
        with self.subTest(case_id="BND-07.non_ascii"):
            self.assertEqual(digest({"\u540d": "\u5024"}),
                             hashlib.sha256('{"\u540d":"\u5024"}'.encode("utf-8")).hexdigest())
        with self.subTest(case_id="BND-07.type_distinct"):
            self.assertEqual(len({digest(v) for v in (1, "1", True, None, 1.5)}), 5)
        with self.subTest(case_id="BND-07.payload_only"):
            original = deepcopy(self.env)
            self.env["payload"] = dict(self.env["payload"], port=5433)
            self.assertReason("payload-digest", self.resolve)
            self.env = original
        with self.subTest(case_id="BND-07.raw_context_whitespace"):
            raw = self.raw()
            spaced = json.dumps(json.loads(raw), sort_keys=True, indent=1).encode()
            self.assertReason("independent-context-digest", self.resolve, context_bytes=spaced,
                              context_digest=hashlib.sha256(raw).hexdigest())

    def test_bnd_09(self):
        def extend(expiry):
            self.env["expires_at"] = expiry
            for record in (self.context["approvals"]["AP-DEMO"], self.context["evidence_catalog"]["EV-DEMO"]):
                record["expires_at"] = expiry

        with self.subTest(case_id="BND-09.thirty_minutes"):
            extend("2026-12-01T12:40:00Z")
            self.assertEqual(self.resolve(now=datetime(2026, 12, 1, 12, 35, tzinfo=timezone.utc))["status"],
                             "READY_OFFLINE")
        with self.subTest(case_id="BND-09.one_second_late"):
            self.assertReason("stale-or-future-input", self.resolve,
                              now=datetime(2026, 12, 1, 12, 35, 1, tzinfo=timezone.utc))
        self.setUp_fixture()
        with self.subTest(case_id="BND-09.expires_equals_now"):
            self.assertReason("stale-or-future-input", self.resolve,
                              now=datetime(2026, 12, 1, 12, 20, tzinfo=timezone.utc))
        with self.subTest(case_id="BND-09.recorded_after_now"):
            context = dict(self.context, now="2026-12-01T12:11:00Z")
            raw = self.raw(context)
            self.assertReason("stale-or-future-input", self.resolve, context_bytes=raw,
                              context_digest=hashlib.sha256(raw).hexdigest())
        with self.subTest(case_id="BND-09.naive_now"):
            self.assertReason("stale-or-future-input", self.resolve, now=datetime(2026, 12, 1, 12, 10))
        with self.subTest(case_id="BND-09.raw_digest"):
            self.assertReason("independent-context-digest", self.resolve, context_digest="0" * 64)
        with self.subTest(case_id="BND-09.self_digest"):
            raw = self.raw(context_sha256="f" * 64)
            self.assertReason("context-self-digest", self.resolve, context_bytes=raw,
                              context_digest=hashlib.sha256(raw).hexdigest())

    def test_bnd_10(self):
        with self.subTest(case_id="BND-10.approval_absent"):
            self.env["approval_ref"] = "AP-ABSENT"
            self.assertEqual(self.resolve(), {"status": "BLOCKED", "reason": "approval-or-evidence-missing"})
        approval_cases = (("status_revoked", "status", "REVOKED"), ("status_pending", "status", "PENDING"),
                          ("scope", "scope", dict(self.scope, account_id="111111111111")),
                          ("expires_equals_now", "expires_at", "2026-12-01T12:10:00Z"))
        for case, field, value in approval_cases:
            with self.subTest(case_id="BND-10.approval_" + case):
                self.setUp_fixture()
                self.context["approvals"]["AP-DEMO"][field] = value
                self.assertReason("approval-scope-or-freshness", self.resolve)
        evidence_cases = (("class_live", "class", "LIVE"), ("class_emulator", "class", "EMULATOR"),
                          ("status_revoked", "status", "REVOKED"),
                          ("subject_drift", "subject", dict(self.subject, source_commit="c" * 40)))
        for case, field, value in evidence_cases:
            with self.subTest(case_id="BND-10.evidence_" + case):
                self.setUp_fixture()
                self.context["evidence_catalog"]["EV-DEMO"][field] = value
                self.assertReason("evidence-scope-or-freshness", self.resolve)
        with self.subTest(case_id="BND-10.duplicate_evidence_refs"):
            self.setUp_fixture()
            self.env["evidence_refs"] = ["EV-DEMO", "EV-DEMO"]
            self.assertReason("schema-or-clock", self.resolve)

    def test_bnd_11(self):
        for case, gates in (("gate_open", {"V-01": "OPEN"}), ("gate_record_absent", {})):
            with self.subTest(case_id="BND-11." + case):
                self.setUp_fixture()
                self.context["gate_status"] = gates
                self.assertEqual(self.resolve(), {"status": "BLOCKED", "reason": "readiness", "gates": ["V-01"]})
        with self.subTest(case_id="BND-11.envelope_not_ready"):
            self.setUp_fixture()
            self.env["readiness"] = {"state": "NOT_READY", "open_gates": []}
            self.assertEqual(self.resolve(), {"status": "BLOCKED", "reason": "readiness", "gates": []})
        with self.subTest(case_id="BND-11.context_absent"):
            self.setUp_fixture()
            self.assertEqual(self.resolve(context_bytes=None),
                             {"status": "BLOCKED", "reason": "independent-context-missing"})

    def test_bnd_12(self):
        env = self.env
        self.env = None
        with self.subTest(case_id="BND-12.e031_unresolved"):
            self.assertEqual(self.resolve("E031", "database:resource"),
                             {"status": "BLOCKED", "reason": "predicate-unresolved"})
        with self.subTest(case_id="BND-12.e031_false"):
            self.assertEqual(self.resolve("E031", "database:resource", predicate_value=False), {"status": "NOT_SELECTED"})
        with self.subTest(case_id="BND-12.e031_true_without_envelope"):
            self.assertEqual(self.resolve("E031", "database:resource", predicate_value=True),
                             {"status": "BLOCKED", "reason": "envelope-missing"})
        with self.subTest(case_id="BND-12.e031_non_bool"):
            self.assertReason("invalid-predicate", self.resolve, "E031", "database:resource", predicate_value="true")
        self.env = env
        with self.subTest(case_id="BND-12.e031_false_with_envelope"):
            self.assertReason("inactive-edge-has-envelope", self.resolve, "E031", "database:resource",
                              predicate_value=False)
        with self.subTest(case_id="BND-12.e061_unexpected_predicate"):
            self.assertReason("unexpected-predicate", self.resolve, predicate_value=True)
        with self.subTest(case_id="BND-12.e061_dependency_request"):
            self.assertReason("dependency-request", self.resolve, predicate_value=True, dependency_observation={})
        with self.subTest(case_id="BND-12.e061_dependency_context_missing"):
            self.assertEqual(self.resolve(dependency_observation={}),
                             {"status": "BLOCKED", "activation_permitted": False, "reason": "dependency-context-missing"})
        for case, field, value in (("source_tree", "source_tree", "c" * 40),
                                   ("state_serial", "state_identity", dict(self.state, serial=7))):
            with self.subTest(case_id="BND-12.e061_generation_" + case):
                original, self.env = self.env, dict(deepcopy(self.env), **{field: value})
                try:
                    self.assertReason("generation-binding-not-registered", self.resolve)
                finally:
                    self.env = original


class BinderProfileCases(unittest.TestCase):
    """PRF-03 direct part: _predicate_status with test-local inputs (public profile part held)."""

    ROOTS = {"network": {}, "platform": {}, "observability": {}, "ops-automation": {}, "registry": {}}
    PROPERTIES = {"flags": {"properties": {"observability.profile": {"enum": ["cloudwatch", "datadog", None]}}},
                  "identity_sources": {"additionalProperties": {"enum": ["sso", "oidc", "PENDING"]}},
                  "backend_modes": {"additionalProperties": {"enum": ["LOCAL", "S3"]}}}
    CAPABILITIES = {"key_consumers": {"observability": "OPEN", "ops-automation": "OPEN", "platform": "OPEN",
                                      "registry": "NEW_PURPOSES_ONLY registry-signing"}}
    ROUTES = {"helix": {}, "pagerduty": {}}

    def profile(self, **changes):
        base = {"schema_version": 1, "roots_selected": ["network", "observability"],
                "capabilities": {"private_artifacts": True, "managed_argo": False},
                "flags": {"observability.profile": None},
                "identity_sources": {"network": "PENDING"}, "backend_modes": {"network": "LOCAL"},
                "routes": ["helix"], "notification_key_plan": {"notification_routes": [], "key_consumers": {}}}
        base.update(changes)
        return base

    def status(self, expression, profile=None):
        return B._predicate_status(expression, profile or self.profile(), self.ROOTS, self.PROPERTIES,
                                   self.CAPABILITIES, self.ROUTES)

    def assertReason(self, reason, expression, profile=None):
        with self.assertRaises(BindingError) as caught:
            self.status(expression, profile)
        self.assertEqual(str(caught.exception), reason)

    def test_prf_03(self):
        sel, cap, approved = {"sel": "network"}, {"cap": "private_artifacts"}, {"approved": "IFC:explicit-serverless-ref"}
        cases = {
            "all_true": ({"all": [sel, cap]}, ("TRUE", [])),
            "all_cap_false": ({"all": [sel, {"cap": "managed_argo"}]}, ("FALSE", [])),
            "all_true_approved": ({"all": [sel, approved]}, ("BLOCKED", ["INTERFACE_APPROVAL_PENDING"])),
            "all_false_approved": ({"all": [{"sel": "platform"}, approved]}, ("FALSE", ["INTERFACE_APPROVAL_PENDING"])),
            "sel_unselected": ({"sel": "platform"}, ("FALSE", [])),
            "eq_backend_match": ({"eq": ["backend_mode:network", "LOCAL"]}, ("TRUE", [])),
            "eq_backend_mismatch": ({"eq": ["backend_mode:network", "S3"]}, ("FALSE", [])),
            "eq_root_assertion_missing": ({"eq": ["backend_mode:platform", "LOCAL"]},
                                          ("BLOCKED", ["ROOT_ASSERTION_MISSING"])),
            "eq_assertion_pending": ({"eq": ["identity_source:network", "sso"]}, ("BLOCKED", ["PROFILE_ASSERTION_PENDING"])),
            "eq_flag_null": ({"eq": ["flag:observability.profile", "datadog"]},
                             ("BLOCKED", ["LEGACY_OBSERVABILITY_PROFILE_UNSUPPORTED"])),
            "route_unselected": ({"route": "pagerduty"}, ("FALSE", [])),
            "route_selected": ({"route": "helix"}, ("BLOCKED", ["TYPED_ROUTE_EVIDENCE_PENDING"])),
            "key_consumer_v1_open": ({"key_consumer": "observability"}, ("BLOCKED", ["TYPED_KEY_CONSUMER_PENDING"])),
        }
        for case, (expression, expected) in cases.items():
            with self.subTest(case_id="PRF-03." + case):
                self.assertEqual(self.status(expression), expected)
        v2 = self.profile(schema_version=2, notification_key_plan={"notification_routes": [],
                                                                    "key_consumers": {"observability": {}}})
        with self.subTest(case_id="PRF-03.key_consumer_v2_present"):
            self.assertEqual(self.status({"key_consumer": "observability"}, v2), ("TRUE", []))
        with self.subTest(case_id="PRF-03.key_consumer_v2_absent"):
            self.assertEqual(self.status({"key_consumer": "ops-automation"}, v2), ("FALSE", []))
        refusals = {"unknown_root": ({"sel": "unknown-root"}, "predicate-root"),
                    "undefined_capability": ({"cap": "undefined"}, "predicate-capability"),
                    "rule_capability": ({"cap": "rule"}, "predicate-capability"),
                    "other_approval": ({"approved": "IFC:other"}, "predicate-approval"),
                    "unknown_route": ({"route": "other"}, "predicate-route"),
                    "unknown_operator": ({"any": "network"}, "predicate-operator"),
                    "empty_all": ({"all": []}, "predicate-all"),
                    "value_outside_enum": ({"eq": ["backend_mode:network", "DYNAMO"]}, "predicate-value"),
                    "two_operators": ({"sel": "network", "cap": "private_artifacts"}, "predicate-grammar")}
        for case, (expression, reason) in refusals.items():
            with self.subTest(case_id="PRF-03." + case):
                self.assertReason(reason, expression)


class BinderLeafCases(_Legacy, unittest.TestCase):
    def test_dep_17(self):
        """Representative witnesses only; full E001-E092 ledger and traversal stay with 12B."""
        edges = catalog()[0]
        for eid, (interface, producer, consumer, predicate) in LEGACY_WITNESSES.items():
            with self.subTest(case_id="DEP-17.ledger", edge=eid):
                self.assertEqual((edges[eid]["interface_id"], edges[eid]["producer"], edges[eid]["consumer"],
                                  edges[eid]["required_when"]), (interface, producer, consumer, predicate))
        raw = self.raw()
        args = dict(consumer_phase="database:protected", expected_scope=self.scope, context_bytes=raw,
                    context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
        with self.subTest(case_id="DEP-17.e061_named_output"):
            self.assertEqual(bind_producer_output("E061", {"database-ref": self.env["payload"]}, self.env, **args),
                             {"status": "READY_OFFLINE", "edge": "E061", "payload": self.env["payload"]})


def _collector():
    spec = importlib.util.spec_from_file_location(
        "_a01_helix_queue_reader", Path(__file__).resolve().parents[2] / "cicd/readers/helix_queue_reader.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BinderHelixCases(unittest.TestCase):
    """HX-05 collector part with a pre-set read response in place of R.aws (no CLI, no AWS)."""

    URL = "https://sqs.ca-central-1.amazonaws.com/246813579024/unitpf-dev-sqs-helix"
    ARN = "arn:aws:sqs:ca-central-1:246813579024:unitpf-dev-sqs-helix"
    DLQ = "arn:aws:sqs:ca-central-1:246813579024:unitpf-dev-sqs-helix-dlq"
    NAMES = ("MessageRetentionPeriod", "ReceiveMessageWaitTimeSeconds", "RedriveAllowPolicy", "RedrivePolicy",
             "SqsManagedSseEnabled", "VisibilityTimeout")
    RAW = {"MessageRetentionPeriod": "345600", "ReceiveMessageWaitTimeSeconds": "20",
           "RedriveAllowPolicy": '{"redrivePermission":"denyAll"}',
           "RedrivePolicy": '{"deadLetterTargetArn":"' + DLQ + '","maxReceiveCount":5}',
           "SqsManagedSseEnabled": "true", "VisibilityTimeout": "185"}
    VALUE = {"MessageRetentionPeriod": 345600, "ReceiveMessageWaitTimeSeconds": 20,
             "RedriveAllowPolicy": {"redrivePermission": "denyAll"},
             "RedrivePolicy": {"deadLetterTargetArn": DLQ, "maxReceiveCount": 5},
             "SqsManagedSseEnabled": True, "VisibilityTimeout": 185}

    def setUp(self):
        self.R = _collector()
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def body(self, returned):
        calls = []

        def read(*args):
            calls.append(args)
            if "QueueArn" in args:
                return {"Attributes": {"QueueArn": self.ARN, "Policy": '{"Version":"2012-10-17","Statement":[]}'}}
            if isinstance(returned, Exception):
                raise returned
            return {"Attributes": returned}

        with mock.patch.object(self.R, "aws", read):
            body = self.R.queue_body(self.URL, "unit-queue-reader", 7, "2026-12-01T12:05:00Z", "EV-QUEUE-OBS")
        self.assertEqual(calls, [
            ("sqs", "get-queue-attributes", "--queue-url", self.URL, "--attribute-names", "QueueArn",
             "KmsMasterKeyId", "Policy"),
            ("sqs", "get-queue-attributes", "--queue-url", self.URL, "--attribute-names", *self.NAMES)])
        self.assertEqual({k: body[k] for k in ("queue_arn", "queue_url", "kms_key_arn", "policy", "reader",
                                               "reader_generation", "requested_attribute_names")},
                         {"queue_arn": self.ARN, "queue_url": self.URL, "kms_key_arn": None,
                          "policy": {"Version": "2012-10-17", "Statement": []}, "reader": "unit-queue-reader",
                          "reader_generation": 7, "requested_attribute_names": list(self.NAMES)})
        self.assertIs(type(body["reader_generation"]), int)
        return body["attributes"]

    def entry(self, state, raw=None, value=None):
        return {"state": state, "value": value, "raw": raw, "requested": True, "reader": "unit-queue-reader",
                "observed_at": "2026-12-01T12:05:00Z", "source_ref": "EV-QUEUE-OBS", "absence_basis": None}

    def test_hx_05(self):
        with self.subTest(case_id="HX-05.observed"):
            self.assertEqual(self.body(dict(self.RAW)),
                             {n: self.entry("VALUE_OBSERVED", self.RAW[n], self.VALUE[n]) for n in self.NAMES})
        with self.subTest(case_id="HX-05.read_failure"):
            self.assertEqual(self.body(RuntimeError("aws sqs get-queue-attributes failed")),
                             {n: self.entry("UNOBTAINABLE") for n in self.NAMES})
        with self.subTest(case_id="HX-05.one_not_returned"):
            returned = {k: v for k, v in self.RAW.items() if k != "RedrivePolicy"}
            expected = {n: self.entry("VALUE_OBSERVED", self.RAW[n], self.VALUE[n]) for n in self.NAMES}
            expected["RedrivePolicy"] = self.entry("ABSENCE_CONFIRMED")
            self.assertEqual(self.body(returned), expected)
        with self.subTest(case_id="HX-05.typed"):
            self.assertEqual(self.R.typed("VisibilityTimeout", "185"), 185)
            self.assertIs(self.R.typed("SqsManagedSseEnabled", "false"), False)
            self.assertEqual(self.R.typed("RedriveAllowPolicy", '{"redrivePermission":"denyAll"}'),
                             {"redrivePermission": "denyAll"})
            for raw in ("0185", "-1", "18.5", ""):
                with self.assertRaises(ValueError) as caught:
                    self.R.typed("VisibilityTimeout", raw)
                self.assertEqual(str(caught.exception), "timer attribute is not a decimal integer")
