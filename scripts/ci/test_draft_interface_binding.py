from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import sys
import unittest

from draft_interface_binding import ROOT, BindingError, bind_edge, bind_producer_output, bind_root, catalog, compose_network_v1_binding, digest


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


        # Same named case; independent synthetic OFFLINE projection, never real evidence.
        def e062(scope_env, name, version, p, snapshots, *, gate="CLOSED", region="ca-central-1", envelope_only=False):
            scope = dict(self.scope, environment=scope_env, region=region)
            state = dict(self.state, root="backup", state_key=f"sample/{scope_env}/{region}/backup/terraform.tfstate")
            subject = dict(self.subject, interface_id=name, producer={"root":"backup", "phase":"backup:vault"},
                           consumer={"root":"backup", "phase":"backup:association"}, payload_sha256=digest(p))
            e = dict(self.env, **subject, interface_version=version, deployment_scope=scope, resource_scope=scope,
                     state_identity=state, payload=p)
            c = deepcopy(self.context)
            c["approvals"]["AP-DEMO"].update(subject=subject, scope=scope)
            c["evidence_catalog"]["EV-DEMO"].update(subject=subject, scope=scope)
            c["state_registry"] = {"backup":state}
            c["gate_status"] = {"V-01":gate}
            raw = json.dumps(dict(c, context_sha256=digest(c)), sort_keys=True).encode()
            args = dict(consumer_phase="backup:association", expected_scope=scope, context_bytes=raw,
                        context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
            if envelope_only:
                return bind_edge("E062", e, **args)
            return bind_producer_output("E062", snapshots, e, **args)

        n = "vault-ref-prod-nolock-v2"
        p = {"vault_arn":"arn:aws:backup:ca-central-1:000000000000:backup-vault:Sample", "vault_lock_configured":False}
        legacy = {"vault_arn":p["vault_arn"], "vault_lock_mode":"governance"}
        self.assertEqual(e062("prod",n,2,p,{n:p})["status"], "READY_OFFLINE")
        self.assertEqual(e062("prod",n,2,p,{n:p},envelope_only=True)["reason"], "e062-producer-output-required")
        self.assertEqual(e062("prod",n,2,p,{"vault-ref":legacy})["reason"], "producer-output-missing")
        self.assertEqual(e062("prod",n,2,p,{n:None})["reason"], "producer-output-missing")
        self.assertEqual(e062("prod",n,2,p,{n:p},gate="OPEN")["status"], "BLOCKED")
        for bad in ({"vault_arn":p["vault_arn"]}, dict(p,vault_lock_configured=True),dict(p,vault_lock_configured=None),
                    dict(p,vault_lock_configured=0), dict(p,vault_lock_mode="compliance"),dict(p,vault_arn="arn:aws:s3:::demo"),
                    dict(p,vault_arn=p["vault_arn"].replace("000000000000","000000000001"))):
            with self.assertRaises(BindingError):
                e062("prod",n,2,bad,{n:bad})
        for env in ("dev", "stg"):
            self.assertEqual(e062(env,"vault-ref",1,legacy,{"vault-ref":legacy})["status"],"READY_OFFLINE")
            with self.assertRaises(BindingError):
                e062(env,n,2,p,{"vault-ref":p})
        for name, version, payload in (("vault-ref",1,legacy),(n,1,p)):
            with self.assertRaises(BindingError):
                e062("prod",name,version,payload,{n:payload})
        with self.assertRaises(BindingError):
            e062("prod",n,2,p,{n:dict(p,vault_lock_configured=True)})
        with self.assertRaises(BindingError):
            e062("prod",n,2,p,{n:p},region="us-east-1")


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
        spec = importlib.util.spec_from_file_location("handoff_binding", ROOT / "cicd/promotion/handoff_binding.py")
        handoff = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(handoff)
        contracts, *rest = (json.loads((ROOT / path).read_text(encoding="utf-8")) for path in handoff.CATALOG_PATHS)
        # The registered contracts do not hold the signal registry yet, so that module refuses them as they are.
        with self.assertRaisesRegex(handoff.BindingError, "primary-signal-registry"):
            handoff.catalog()
        later = handoff._compile(dict(contracts, signal_contracts_v1=handoff._SIGNAL_REGISTRY), *rest)
        handoff.catalog = lambda: later

        def routes(binder, edge_id, payload, origin=None, *, sent=None, proof=None):
            """Every public entry that can accept this payload, for one of the two binding modules."""
            edge = binder.catalog()[0][edge_id]
            subject = dict(interface_id=edge["interface_id"], source_commit="a"*40, payload_sha256=digest(payload),
                           **{role: {"root": edge[role].split(":")[0], "phase": edge[role]} for role in ("producer", "consumer")})
            env = dict(self.env, **subject, interface_version=payload["interface_version"], payload=payload, state_identity=state)
            context = deepcopy(self.context)
            context.update(state_registry={"network": state}, gate_status={gate: "CLOSED" for gate in edge["evidence_gate_ids"]})
            context["approvals"]["AP-DEMO"]["subject"] = context["evidence_catalog"]["EV-DEMO"]["subject"] = subject
            if origin is not None:
                receipt = json.dumps(origin, sort_keys=True).encode()
                context["evidence_catalog"]["EV-DEMO"]["sha256"] = hashlib.sha256(receipt).hexdigest()
                proof = dict(network_v2=v2, receipt=sent or receipt, evidence_ref="EV-DEMO")
            raw = json.dumps(dict(context, context_sha256=digest(context)), sort_keys=True).encode()
            args = dict(context_bytes=raw, context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
            flag, phase = edge["required_when"], edge["consumer"]
            one = dict(args, consumer_phase=phase, expected_scope=self.scope, network_binding=proof,
                       predicate_value=True if flag else None)
            yield lambda: binder.bind_edge(edge_id, env, **one)
            yield lambda: binder.bind_producer_output(edge_id, {edge["interface_id"]: payload}, env, **one)
            if binder is not handoff or edge_id == "E010":  # the other phases there need the anchored catalogs
                yield lambda: binder.bind_root(phase.split(":")[0], [phase], self.scope, {edge_id: env},
                                               {flag: True} if flag else {},
                                               network_bindings=None if proof is None else {edge_id: proof}, **args)[edge_id]

        foreign = dict(v2, scope=dict(self.scope, project="other"))
        for binder in (sys.modules[bind_edge.__module__], handoff):
            def refused(reason, calls):
                for call in calls:
                    with self.subTest(binder=binder.__name__, reason=reason), self.assertRaisesRegex(binder.BindingError, reason):
                        call()
            for edge_id in ("E009", "E010"):
                for call in routes(binder, edge_id, v1, rec):
                    self.assertEqual(call()["status"], "READY_OFFLINE")
                for call in routes(binder, edge_id, v1):
                    self.assertEqual(call(), {"status": "BLOCKED", "reason": "network-binding-missing"})
                refused("network-receipt-digest", routes(binder, edge_id, v1, rec, sent=json.dumps(rec).encode() + b"\n"))
                refused("network-origin", routes(binder, edge_id, v1, dict(rec, source_commit="b"*40)))
                refused("network-origin", routes(binder, edge_id, v1, dict(rec, state_identity=dict(state, lineage="1"*8 + state["lineage"][8:]))))
                refused("network-proof", routes(binder, edge_id, v1, proof={"network_v2": v2}))
                refused("network-proof-ref", routes(binder, edge_id, v1, proof=dict(network_v2=v2, receipt=b"", evidence_ref="EV-OTHER")))
            for edge_id in ("E001", "E002", "E006", "E007", "E011", "E012", "E013", "E014"):
                for call in routes(binder, edge_id, v2):
                    self.assertEqual(call()["status"], "READY_OFFLINE")
                refused("network-scope", routes(binder, edge_id, foreign))
                refused("unexpected-network-binding", routes(binder, edge_id, v2, rec))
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
