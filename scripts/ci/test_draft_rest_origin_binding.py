"""Bind the complete REST-origin receipt without activation."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import unittest

from draft_interface_binding import BindingError, bind_regional_rest_origin, catalog, digest


class RegionalRestOrigin(unittest.TestCase):
    def setUp(self):
        self.scope = {"project": "sample", "environment": "dev", "partition": "aws",
                      "account_id": "000000000000", "region": "ca-central-1"}
        self.now = datetime(2026, 12, 2, 12, 10, tzinfo=timezone.utc)
        self.payloads = {
            "E052": {"distribution_arn": "arn:aws:cloudfront::000000000000:distribution/EABCDEFGHIJ",
                     "distribution_id": "EABCDEFGHIJ"},
            "E053": {"rest_api_id": "abcdefghij", "authorizer_id": "abc123", "stage_name": "dev"},
            "E054": {"certificate_arn": "arn:aws:acm:ca-central-1:000000000000:certificate/12345678-1234-1234-1234-123456789abc",
                     "certificate_parameter_name": "/sample/dev/ca-central-1/pki/backend-client-certificate-arn",
                     "parameter_version": 2, "state": "READY"},
        }

    def resolve(self, *, missing=None, altered_output=None, open_gate=None, extra=None):
        envelopes, snapshots = {}, {}
        edges, versions, *_ = catalog()
        context = {
            "context_id": "TC-ORIGIN", "source": "GIT_OBJECT_READBACK", "retrieved_at": "2026-12-02T12:05:00Z",
            "now": "2026-12-02T12:06:00Z", "approvals": {}, "evidence_catalog": {}, "state_registry": {},
            "gate_status": {"V-01": "CLOSED", "B-05": "CLOSED"}, "reviewed_commits": ["a" * 40],
        }
        for index, (edge_id, payload) in enumerate(self.payloads.items()):
            edge = edges[edge_id]
            name = edge["interface_id"]
            phase = edge["producer"]
            root = phase.split(":")[0]
            state = {"root": root, "backend_kind": "LOCAL", "state_key": "terraform.tfstate",
                     "lineage": "00000000-0000-0000-0000-000000000000"}
            approval, evidence = f"AP-ORIGIN-{index}", f"EV-ORIGIN-{index}"
            subject = {"interface_id": name, "producer": {"root": root, "phase": phase}, "source_commit": "a" * 40,
                       "consumer": {"root": "edge", "phase": "edge:origin-ready"}, "payload_sha256": digest(payload)}
            expiry = "2026-12-02T12:20:00Z"
            current = {"scope": self.scope, "subject": subject, "expires_at": expiry}
            context["state_registry"][root] = state
            context["approvals"][approval] = dict(current, status="APPROVED")
            context["evidence_catalog"][evidence] = dict(current, status="VERIFIED", sha256="b" * 64, **{"class": "OFFLINE"})
            envelopes[edge_id] = dict(subject, schema_version=2, interface_version=versions[name],
                                      deployment_scope=self.scope, resource_scope=self.scope, state_identity=state,
                                      issued_at="2026-12-02T12:00:00Z", expires_at=expiry, approval_ref=approval,
                                      evidence_class="OFFLINE", evidence_refs=[evidence], payload=payload,
                                      readiness={"state": "READY", "open_gates": []})
            snapshots[edge_id] = {name: deepcopy(payload)}
        if missing:
            del snapshots[missing]
        if altered_output:
            snapshots["E053"]["api-ref"]["stage_name"] = "other"
        if open_gate:
            context["gate_status"][open_gate] = "OPEN"
        if extra:
            envelopes[extra] = envelopes["E053"]
        raw = json.dumps(dict(context, context_sha256=digest(context)), sort_keys=True).encode()
        return bind_regional_rest_origin(snapshots, envelopes, expected_scope=self.scope, context_bytes=raw,
                                         context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)

    def test_all_three_bound_outputs_are_draft_only(self):
        result = self.resolve()
        self.assertEqual(result["activation"], "DRAFT_ONLY")
        self.assertEqual((result["rest_api_id"], result["certificate_parameter_version"]), ("abcdefghij", 2))
        self.assertNotIn("certificate_arn", result)

    def test_missing_or_open_edge_fails_as_a_group(self):
        self.assertEqual(self.resolve(missing="E054"), {"status": "BLOCKED", "edges": {"E054": "producer-output-missing"}})
        self.assertEqual(self.resolve(open_gate="B-05"), {"status": "BLOCKED", "edges": {"E053": "readiness", "E054": "readiness"}})

    def test_changed_outputs_and_foreign_edge_are_refused(self):
        with self.assertRaisesRegex(BindingError, "producer-output-identity"):
            self.resolve(altered_output=True)
        with self.assertRaisesRegex(BindingError, "origin-edge-inventory"):
            self.resolve(extra="E055")

    def test_uninitialized_certificate_is_blocked(self):
        payload = self.payloads["E054"]
        payload["state"] = "UNINITIALIZED"
        del payload["certificate_arn"]
        blocked = {"status": "BLOCKED", "edges": {"E054": "certificate-not-initialized"}}
        self.assertEqual(self.resolve(), blocked)
        self.setUp()
        payload = self.payloads["E054"]
        payload["certificate_arn"] = payload["certificate_arn"].rsplit("/", 1)[0] + "/00000000-0000-0000-0000-000000000000"
        self.assertEqual(self.resolve(), blocked)

    def test_incompatible_scoped_references_are_refused(self):
        cases = (("E052", "distribution_arn", "arn:aws:cloudfront::000000000000:distribution/EZZZZZZZZZZ",
                  "origin-distribution-identity"),
                 ("E053", "authorizer_id", None, "origin-rest-authorizer-required"),
                 ("E054", "certificate_parameter_name", "/other/dev/ca-central-1/pki/backend-client-certificate-arn",
                  "origin-certificate-parameter-scope"),
                 ("E054", "certificate_arn", "arn:aws:iam::000000000000:role/fixture", "origin-certificate-service"),
                 ("E054", "certificate_arn",
                  "arn:aws:acm:ca-central-1:000000000001:certificate/12345678-1234-1234-1234-123456789abc",
                  "foreign-payload-arn"))
        for edge, key, value, reason in cases:
            with self.subTest(reason=reason):
                self.setUp()
                if value is None:
                    del self.payloads[edge][key]
                else:
                    self.payloads[edge][key] = value
                with self.assertRaisesRegex(BindingError, reason):
                    self.resolve()
