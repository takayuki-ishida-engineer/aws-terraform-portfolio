"""Offline synthetic test source. No provider, state, credential, registered reader, or Git access."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest

from w1_c3_candidate_reader import CandidateRejected, screen_full_candidate


EDGE_IDS = ("E093", "E094", "E095", "E096", "E097", "E098", "E099", "E100", "E101",
            "E102", "E103", "E104", "E105", "E106")
NOW = "2030-01-01T00:05:00Z"
END = "2030-01-01T00:10:00Z"


def schema_bytes():
    return (Path(__file__).resolve().parent / "fixtures" / "w1-c3" / "selection-ref.schema.json").read_bytes()


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def fingerprint(x):
    return hashlib.sha256(encode(x)).hexdigest()


def synthetic():
    # Scope ID only from LR01 LONG_RUN_W1_Implementation.md:C3-T/SCOPE, not tenant data.
    scope = {"project": "fixture", "environment": "prod", "partition": "aws",
             "region": "ca-central-1", "account_id": "123456789012"}
    sel = {"interface_version": 1, "environment": "prod",
           "or": {"apm": "datadog", "log_analytics": "unselected", "gitops": "eks_argocd_capability",
                  "artifact_registry": "amazon_ecr", "event_streaming": "amazon_msk",
                  "metrics_storage": "amazon_managed_prometheus", "visualization": "self_managed_grafana",
                  "secrets_management": "aws_secrets_manager", "relational_database": "aurora_postgresql",
                  "ai_search": "amazon_opensearch_service", "siem": "unselected"},
           "and": {k: True for k in ("opentelemetry_adot", "prometheus_collector", "kustomize",
                                     "sonarqube", "trivy", "pagerduty")},
           "optional": {"vault_dynamic_credentials": False, "solarwinds_observability": False,
                        "bmc_helix": False}}
    sel["sha256"] = fingerprint(sel)
    payload = {"cloud_provider": "aws", "scope": scope, "selection": sel}
    caps = {"issued_at": "2030-01-01T00:00:00Z", "approval_end": "2030-01-01T00:15:00Z",
            "issuer_end": END, "reader_end": END, "envelope_end": END, "reservation_end": END,
            "context_retrieved_at": "2029-12-31T23:40:00Z", "evidence_ends": {"synthetic:e1": END}}
    rows = {}
    for edge in EDGE_IDS:
        rows[edge] = {"technology_selection_reference": deepcopy(payload),
                      "selection_receipt_candidate": {"edge": edge, "producer_commit": "1" * 40,
                          "producer_tree": "2" * 40, "selection_sha256": sel["sha256"],
                          "payload_sha256": fingerprint(payload), "expires_at": END},
                      "observed_caps": deepcopy(caps)}
    return {"candidate_version": 1, "by_edge": rows}


class W1PassiveCandidate(unittest.TestCase):
    def reject(self, obj, *, clock=NOW):
        raw = obj if type(obj) is bytes else encode(obj)
        with self.assertRaises(CandidateRejected):
            screen_full_candidate(raw, clock_utc=clock, selection_schema_bytes=schema_bytes())

    def test_screens_full_set_but_returns_no_receipt(self):
        self.assertIsNone(screen_full_candidate(encode(synthetic()), clock_utc=NOW, selection_schema_bytes=schema_bytes()))

    def test_unpinned_domain_source_is_refused(self):
        with self.assertRaisesRegex(CandidateRejected, "schema-projection"):
            screen_full_candidate(encode(synthetic()), clock_utc=NOW, selection_schema_bytes=b'{}')

    def test_requires_all_edges_and_no_foreign_edge(self):
        for edge in EDGE_IDS:
            with self.subTest(edge=edge):
                b = synthetic()
                b["by_edge"].pop(edge)
                self.reject(b)
        b = synthetic()
        b["by_edge"]["E107"] = b["by_edge"]["E106"]
        self.reject(b)

    def test_no_duplicate_or_noncanonical_input_type(self):
        raw = encode(synthetic())
        marker = b'"interface_version":1'
        self.assertIn(marker, raw)
        self.reject(raw.replace(marker, marker + b',' + marker, 1))
        self.reject(raw.replace(marker, b'"interface_version":NaN', 1))
        self.reject(raw.replace(marker, b'"interface_version":true', 1))
        self.reject(b'\xff')
        self.reject(b' ' * 4_000_001)

    def test_raw_unexpected_and_missing_keys(self):
        for field in ("technology_selection_reference", "selection_receipt_candidate", "observed_caps"):
            with self.subTest(field=field):
                b = synthetic()
                b["by_edge"]["E106"].pop(field)
                self.reject(b)
                b = synthetic()
                b["by_edge"]["E106"][field]["extra"] = None
                self.reject(b)

    def test_bad_selection_values_and_scope(self):
        b = synthetic()
        p = b["by_edge"]["E106"]["technology_selection_reference"]
        p["scope"]["environment"] = "stg"
        self.reject(b)
        b = synthetic()
        p = b["by_edge"]["E106"]["technology_selection_reference"]
        p["selection"]["or"]["artifact_registry"] = "unknown_choice"
        self.reject(b)
        b = synthetic()
        p = b["by_edge"]["E106"]["technology_selection_reference"]
        p["selection"]["and"]["kustomize"] = 1
        self.reject(b)

    def test_mixed_generations_and_wrong_edge(self):
        for k, v in (("producer_tree", "3" * 40), ("producer_commit", "4" * 40),
                     ("edge", "E093"), ("selection_sha256", "0" * 64), ("payload_sha256", "0" * 64)):
            with self.subTest(k=k):
                b = synthetic()
                b["by_edge"]["E106"]["selection_receipt_candidate"][k] = v
                self.reject(b)

    def test_last_row_each_deadline_is_binding(self):
        early = "2030-01-01T00:09:59Z"
        for field in ("envelope_end", "approval_end", "issuer_end", "reader_end", "reservation_end"):
            with self.subTest(field=field):
                b = synthetic()
                b["by_edge"]["E106"]["observed_caps"][field] = early
                self.reject(b)
        for evidence in ({}, {"e1": END, "e2": early}):
            b = synthetic()
            b["by_edge"]["E106"]["observed_caps"]["evidence_ends"] = evidence
            self.reject(b)

    def test_utc_second_and_half_open_window(self):
        for clock in (END, END.replace("Z", "+00:00"), END.replace("Z", ".000Z"),
                      "2030-1-01T00:05:00Z", "2030-02-31T00:05:00Z"):
            with self.subTest(clock=clock):
                self.reject(synthetic(), clock=clock)
        for field, value in (("issued_at", "2030-01-01T00:06:00Z"), ("approval_end", "2030-01-01T00:15:01Z"),
                             ("approval_end", "2030-01-01T00:00:00Z"), ("context_retrieved_at", "2029-12-31T23:39:59Z"),
                             ("context_retrieved_at", "2030-01-01T00:05:01Z")):
            with self.subTest(field=field):
                b = synthetic()
                b["by_edge"]["E106"]["observed_caps"][field] = value
                self.reject(b)
