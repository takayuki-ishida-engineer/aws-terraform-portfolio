import contextlib
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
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


# ---- Batch 12A SA02 §3 strict generation fixture (shared, synthetic, non-operational) ----
def _canon(value):
    """Independent canonical SHA-256 (SA02 §3). Never use B.digest for an expectation."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                     allow_nan=False).encode("utf-8")).hexdigest()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _encode(value):
    return json.dumps(value, sort_keys=True).encode("utf-8")


S12 = {"project": "unitpf", "environment": "dev", "partition": "aws", "account_id": "246813579024",
       "region": "ca-central-1"}
C12 = "0aee43f2f66ff8886e169af9e85a2919ceaed80f"
T12 = "bc9f7d0bf7c1ad686bbdcffc18b0088075e8493b"
N12 = datetime(2026, 12, 1, 12, 10, tzinfo=timezone.utc)
RETRIEVED12, RECORDED12 = "2026-12-01T12:05:00Z", "2026-12-01T12:06:00Z"
ISSUED12, EXPIRES12 = "2026-12-01T12:00:00Z", "2026-12-01T12:20:00Z"
SEL_PRODUCER = {"root": "technology-selection", "phase": "technology-selection:resolved"}
SEL_STATE = {"root": "technology-selection", "backend_kind": "LOCAL", "state_key": "terraform.tfstate",
             "backend_identity": "local:/fixture/infra/services/dev/ca-central-1/technology-selection/terraform.tfstate",
             "scope": dict(S12), "serial": 7, "lineage": "12345678-1234-4123-8123-1234567890ab"}
SEL_DESIGN_SHA256 = "5e1ec7ed" * 8   # inner selection.sha256: fixed synthetic design hash (64 lowercase hex)
G12 = {"cloud_provider": "aws", "scope": dict(S12), "selection": {
    "interface_version": 1, "environment": "dev",
    "or": {"apm": "cloudwatch_application_signals", "log_analytics": "unselected", "gitops": "eks_argocd_capability",
           "artifact_registry": "amazon_ecr", "event_streaming": "amazon_msk",
           "metrics_storage": "self_managed_prometheus", "visualization": "self_managed_grafana",
           "secrets_management": "aws_secrets_manager", "relational_database": "rds_postgresql",
           "ai_search": "unselected", "siem": "unselected"},
    "and": {"opentelemetry_adot": True, "prometheus_collector": True, "kustomize": False, "sonarqube": False,
            "trivy": True, "pagerduty": False},
    "optional": {"vault_dynamic_credentials": False, "solarwinds_observability": False, "bmc_helix": False},
    "sha256": SEL_DESIGN_SHA256}}
# SA02 §7 fixed digests (copied constants; never re-read during the test).
CATALOG_ANCHORS12 = {
    "infra/catalog/interfaces/contracts.json": {
        "raw_sha256": "9f6672179b9125ba1c5a673e417749e176cd980d1842a70f95f2ee0e58ce80bd",
        "canonical_sha256": "342cca9f4e0f671b90b38c7c6dc4b0e598748d57ad869d2337fa95383c1fb038"},
    "infra/catalog/dependencies.json": {
        "raw_sha256": "74df4c0608bd6e901b5c4c8de8038a239d394a87136aec812d85b68244af1429",
        "canonical_sha256": "cbbc1a181490942c357f6b3de1b51381fa5e41a8b2eaf28591c4529d8e1e4897"},
    "scripts/local-workflow/root_catalog.json": {
        "raw_sha256": "b894720214ed7a995c13d90098b1685797d22f0f698ff009a36a20caa8551b9d",
        "canonical_sha256": "cff183fe5b8258ae611d1ce5460711f95b716d8bed5346bd230c3d888d40b573"},
}
PROFILE_ANCHORS12 = {
    "infra/catalog/capabilities.json": {
        "raw_sha256": "9165e272100c4f59356252e9db92ca2fe21db37880a624806fb6d6fa6a248ee3",
        "canonical_sha256": "13c9a453bc7b20a8e5591710c39f5917cb3f9dd0c7611c5005846b41f2c5f8d1"},
    "infra/catalog/profiles/contracts.json": {
        "raw_sha256": "cc3d27c8b613d7adc9d6608e58be4ffdbd8b957f92591d769cf55ab99dc0d351",
        "canonical_sha256": "9fb6950da2c24cea02fc361139c5a10cea65e4c8b8e035c96e441da735c7b91f"},
}
SELECTION_CONSUMERS = {f"E{i:03}": root + ":selection-bound" for i, root in zip(range(93, 107), (
    "artifactory", "data-streaming", "data-warehouse", "database", "external-services", "network-protection",
    "network", "observability", "ops-automation", "platform-addons", "platform", "registry", "security-baseline",
    "vault-config"))}


def _sel_parts(edge, selection):
    consumer = SELECTION_CONSUMERS[edge]
    party = {"root": consumer.split(":")[0], "phase": consumer}
    number, payload_sha = edge[1:], _canon(selection)
    approval_ref, evidence_ref = "AP-SEL-" + number, "EV-SEL-" + number
    subject = {"interface_id": "selection-ref", "producer": dict(SEL_PRODUCER), "consumer": dict(party),
               "source_commit": C12, "payload_sha256": payload_sha, "edge_id": edge, "interface_version": 1,
               "scope": dict(S12), "state_identity": deepcopy(SEL_STATE), "source_tree": T12}
    envelope = {"schema_version": 2, "interface_id": "selection-ref", "interface_version": 1,
                "producer": dict(SEL_PRODUCER), "consumer": dict(party), "source_commit": C12, "source_tree": T12,
                "deployment_scope": dict(S12), "resource_scope": dict(S12), "state_identity": deepcopy(SEL_STATE),
                "issued_at": ISSUED12, "expires_at": EXPIRES12, "approval_ref": approval_ref,
                "evidence_refs": [evidence_ref], "readiness": {"state": "READY", "open_gates": []},
                "evidence_class": "OFFLINE", "payload": deepcopy(selection), "payload_sha256": payload_sha}
    approvals = {approval_ref: {"status": "APPROVED", "scope": dict(S12), "subject": deepcopy(subject),
                                "expires_at": EXPIRES12}}
    evidence = {evidence_ref: {"subject": deepcopy(subject), "scope": dict(S12), "class": "OFFLINE",
                               "status": "VERIFIED", "expires_at": EXPIRES12, "sha256": ("e" + number) * 16}}
    return envelope, subject, approvals, evidence


def _sel_world(selection=None, edge="E093", extra_edges=()):
    g = deepcopy(G12 if selection is None else selection)
    context = {"context_id": "TC-A01-SEL", "source": "GIT_OBJECT_READBACK", "retrieved_at": RETRIEVED12,
               "now": RECORDED12, "reviewed_commits": [C12], "reviewed_commit_trees": {C12: T12},
               "state_registry": {"technology-selection": deepcopy(SEL_STATE)},
               "selection_anchors": {_canon(S12): {"scope": dict(S12), "producer": dict(SEL_PRODUCER),
                                                   "source_commit": C12, "source_tree": T12,
                                                   "payload_sha256": _canon(g),
                                                   "state_identity": deepcopy(SEL_STATE)}},
               "approvals": {}, "evidence_catalog": {}, "gate_status": {"V-01": "CLOSED"},
               "catalog_anchors": deepcopy(CATALOG_ANCHORS12)}
    envelopes = {}
    for eid in (edge, *extra_edges):
        envelopes[eid], _, approvals, evidence = _sel_parts(eid, g)
        context["approvals"].update(approvals)
        context["evidence_catalog"].update(evidence)
    return {"edge": edge, "consumer": SELECTION_CONSUMERS[edge], "selection": g, "envelope": envelopes[edge],
            "envelopes": envelopes, "snapshot": {"selection_reference_candidate": deepcopy(g)},
            "context": context, "profile": None, "inventory": None}


def _seal(context):
    body = {k: v for k, v in deepcopy(context).items() if k != "context_sha256"}
    raw = _encode(dict(body, context_sha256=_canon(body)))
    return raw, _sha(raw)


def _edge_kwargs(world, context_hook=None, **changes):
    """Keyword arguments for bind_edge (pop producer_snapshot_bytes for bind_producer_output)."""
    context = deepcopy(world["context"])
    if context_hook is not None:
        context_hook(context)
    raw, anchor = _seal(context)
    kwargs = dict(consumer_phase=world["consumer"], expected_scope=dict(S12), context_bytes=raw,
                  context_digest=anchor, now=N12, producer_snapshot_bytes=_encode(world["snapshot"]))
    kwargs.update(changes)
    return kwargs


P1_FLAGS = {
    "api.v7_backend": "none", "backup.air_gapped_vault": False, "backup.vault_lock_mode": "governance",
    "certificate.origin_mtls_automation": False, "certificate.p0_02_exportable_public": False,
    "certificate.p0_03_rotation": False, "compute.ec2_service": False, "data.glue_data_quality": False,
    "data.opensearch": False, "database.backup_mode": "continuous", "database.engine": "rds",
    "ebs_csi_persistence": False, "edge.cloudfront": False, "edge.origin_mtls": False,
    "k8s.network_policy_mode": "np1", "k8s.vpc_cni_network_policy": False, "kms_mode": "aws_managed",
    "observability.amp": False, "observability.investigations": False, "observability.profile": "aws_native",
    "observability.scheduled_queries": False, "observability.synthetics": False,
    "security.cluster_signature_verification": False, "security.exposure_findings_automation": False,
    "security.macie": False, "security.network_firewall": False, "security.securityhub_unified": False,
    "security.waf_bot_control": False}
P1_CAPABILITIES = {"automated_operations": False, "core": True, "data_platform": False, "edge": False, "pki": False,
                   "search_analytics": False, "security_baseline": False, "streaming_platform": False}


def _p1(selection=None, **changes):
    profile = {"schema_version": 1, "profile_id": "UNIT-A01", "scope": dict(S12),
               "selection_payload_sha256": _canon(G12 if selection is None else selection),
               "security_profile": "baseline", "roots_selected": ["technology-selection", "artifactory"],
               "capabilities": dict(P1_CAPABILITIES), "flags": dict(P1_FLAGS),
               "identity_sources": {"technology-selection": "existing_input", "artifactory": "existing_input"},
               "backend_modes": {"technology-selection": "LOCAL", "artifactory": "LOCAL"},
               "root_modes": {"technology-selection": "create", "artifactory": "create"},
               "selected_phases": ["technology-selection:resolved", "artifactory:selection-bound"], "routes": []}
    profile.update(deepcopy(changes))
    return profile


def _p2(selection=None, **changes):
    # Do not pass profile_id / schema_version / notification_key_plan in changes (duplicate keyword).
    return _p1(selection, schema_version=2, profile_id="UNIT-A01-P2",
               notification_key_plan={"notification_routes": [], "key_consumers": {}}, **changes)


def _with_root(profile, root, *phases):
    profile["roots_selected"].append(root)
    profile["identity_sources"][root] = "existing_input"
    profile["backend_modes"][root] = "LOCAL"
    profile["root_modes"][root] = "create"
    profile["selected_phases"].extend(phases)
    return profile


def _inventory(selection=None, roots=None):
    return {"schema_version": 1, "scope": dict(S12),
            "selection_payload_sha256": _canon(G12 if selection is None else selection),
            "consumer_commit": C12, "consumer_tree": T12, "notification_routes": [],
            "roots": {} if roots is None else roots}


def _profile_world(selection=None, profile=None, inventory=None, edge="E093", extra_edges=()):
    world = _sel_world(selection, edge, extra_edges)
    world["profile"] = _p1(world["selection"]) if profile is None else profile
    world["inventory"] = inventory
    return world


def _profile_subject(world, profile_bytes, inventory_bytes=None):
    profile = json.loads(profile_bytes.decode("utf-8"))
    subject = {"kind": "selection-profile-offline-v%d" % profile["schema_version"], "scope": dict(S12),
               "profile_id": profile["profile_id"], "profile_raw_sha256": _sha(profile_bytes),
               "profile_sha256": _canon(profile), "selection_payload_sha256": _canon(world["selection"]),
               "producer_commit": C12, "producer_tree": T12, "state_identity": deepcopy(SEL_STATE),
               "consumer_commit": C12, "consumer_tree": T12, "catalog_anchors": deepcopy(PROFILE_ANCHORS12)}
    if inventory_bytes is not None:
        subject.update(notification_inventory_raw_sha256=_sha(inventory_bytes),
                       notification_inventory_sha256=_canon(json.loads(inventory_bytes.decode("utf-8"))))
    return subject


def _profile_kwargs(world, context_hook=None, **changes):
    """bind_selection_profile keyword arguments and the independent expected subject."""
    profile_bytes = _encode(world["profile"])
    inventory_bytes = None if world["inventory"] is None else _encode(world["inventory"])
    subject = _profile_subject(world, profile_bytes, inventory_bytes)
    hashes = {"EV-PRF-A01": _sha(profile_bytes)}
    if inventory_bytes is not None:
        hashes["EV-PRF-INV"] = _sha(inventory_bytes)
    context = deepcopy(world["context"])
    context["approvals"]["AP-PRF-A01"] = {"status": "APPROVED", "scope": dict(S12), "subject": deepcopy(subject),
                                          "expires_at": EXPIRES12}
    for ref, value in hashes.items():
        context["evidence_catalog"][ref] = {"subject": deepcopy(subject), "scope": dict(S12), "class": "OFFLINE",
                                            "status": "VERIFIED", "expires_at": EXPIRES12, "sha256": value}
    if context_hook is not None:
        context_hook(context)
    raw, anchor = _seal(context)
    kwargs = dict(expected_scope=dict(S12), edge_id=world["edge"], envelope_bytes=_encode(world["envelope"]),
                  producer_snapshot_bytes=_encode(world["snapshot"]), context_bytes=raw, context_digest=anchor,
                  profile_bytes=profile_bytes, profile_approval_ref="AP-PRF-A01",
                  profile_evidence_refs=sorted(hashes), consumer_commit=C12, consumer_tree=T12, now=N12)
    if inventory_bytes is not None:
        kwargs.update(notification_inventory_bytes=inventory_bytes,
                      notification_inventory_raw_sha256=_sha(inventory_bytes))
    kwargs.update(changes)
    return kwargs, subject


def _expect_reason(test, reason, call, *args, **kwargs):
    with test.assertRaises(BindingError) as caught:
        call(*args, **kwargs)
    test.assertEqual(str(caught.exception), reason)


def _unchanged(test, call, *inputs):
    """Run call(); assert every passed input object is deep-equal before and after."""
    before = deepcopy(inputs)
    result = call()
    test.assertEqual(inputs, before)
    return result


def _refused(test, reason, call, *inputs):
    before = deepcopy(inputs)
    _expect_reason(test, reason, call)
    test.assertEqual(inputs, before)


# ---- Batch 12A part 1 appendix: fixed ledger literals transcribed from infra/catalog/dependencies.json ----
EDGE_LEDGER = {'E001': (None, ('B-04', 'B-05', 'V-01')),
    'E002': (None, ('B-04', 'B-05', 'V-01')),
    'E003': (None, ('B-05', 'V-01')),
    'E004': (None, ('B-04', 'B-05', 'V-01')),
    'E005': (None, ('B-04', 'B-05', 'V-01')),
    'E006': (None, ('V-01',)),
    'E007': (None, ('V-01',)),
    'E008': ('protected_network', ('B-05', 'V-01')),
    'E009': (None, ('B-04', 'B-05', 'V-01')),
    'E010': (None, ('B-04', 'B-05', 'V-01')),
    'E011': (None, ('B-04', 'B-05', 'V-01')),
    'E012': (None, ('B-04', 'B-05', 'V-01')),
    'E013': ('vpc_data_streaming', ('B-04', 'B-05', 'V-01')),
    'E014': ('vpc_data_warehouse', ('B-04', 'B-05', 'V-01')),
    'E015': ('cmk_network_base', ('B-05', 'V-01')),
    'E016': ('access_network_base', ('B-05', 'V-01')),
    'E017': ('cmk_platform_base', ('B-05', 'V-01')),
    'E018': ('access_platform_base', ('B-05', 'V-01')),
    'E019': ('cmk_api_base', ('B-05', 'V-01')),
    'E020': ('access_api_base', ('B-05', 'V-01')),
    'E021': ('cmk_serverless_api_base', ('B-05', 'V-01')),
    'E022': ('access_serverless_api_base', ('B-05', 'V-01')),
    'E023': ('cmk_registry_base', ('B-05', 'V-01')),
    'E024': ('access_registry_base', ('B-05', 'V-01')),
    'E025': ('cmk_security_baseline_base', ('B-05', 'V-01')),
    'E026': ('access_security_baseline_base', ('B-05', 'V-01')),
    'E027': ('cmk_network_protection_firewall', ('B-05', 'V-01')),
    'E028': ('access_network_protection_firewall', ('B-05', 'V-01')),
    'E029': ('cmk_edge_base', ('B-05', 'V-01')),
    'E030': ('access_edge_base', ('B-05', 'V-01')),
    'E031': ('cmk_database_resource', ('B-05', 'V-01')),
    'E032': ('access_database_resource', ('B-05', 'V-01')),
    'E033': ('cmk_observability_base', ('B-05', 'V-01')),
    'E034': ('access_observability_base', ('B-05', 'V-01')),
    'E035': ('cmk_ops_automation_base', ('B-05', 'V-01')),
    'E036': ('access_ops_automation_base', ('B-05', 'V-01')),
    'E037': ('cmk_backup_vault', ('B-05', 'V-01')),
    'E038': ('access_backup_vault', ('B-05', 'V-01')),
    'E039': ('cmk_data_streaming_base', ('B-05', 'V-01')),
    'E040': ('access_data_streaming_base', ('B-05', 'V-01')),
    'E041': ('cmk_data_warehouse_base', ('B-05', 'V-01')),
    'E042': ('access_data_warehouse_base', ('B-05', 'V-01')),
    'E043': ('cmk_platform_addons_prerequisites', ('B-05', 'V-01')),
    'E044': ('access_platform_addons_prerequisites', ('B-05', 'V-01')),
    'E045': ('cmk_ec2_service_base', ('B-05', 'V-01')),
    'E046': ('access_ec2_service_base', ('B-05', 'V-01')),
    'E047': (None, ('B-05', 'V-01')),
    'E048': (None, ('V-01',)),
    'E049': ('backend_mtls', ('B-05', 'V-01')),
    'E050': ('api_eks_backend', ('B-05', 'V-01')),
    'E051': ('api_explicit_serverless_dependency', ('B-05', 'V-01')),
    'E052': (None, ('V-01',)),
    'E053': ('edge_rest_origin', ('B-05', 'V-01')),
    'E054': ('origin_mtls', ('B-05', 'V-01')),
    'E055': (None, ('V-01',)),
    'E056': ('addons_private_artifacts', ('B-02', 'B-03', 'B-07', 'V-01')),
    'E057': (None, ('B-02', 'B-03', 'V-01')),
    'E058': (None, ('B-04', 'V-01', 'V-02')),
    'E059': (None, ('V-01',)),
    'E060': ('managed_argo', ('V-01', 'V-02')),
    'E061': (None, ('V-01',)),
    'E062': (None, ('V-01',)),
    'E063': ('backup_database', ('B-04', 'B-05', 'V-01')),
    'E064': ('backup_database', ('B-04', 'B-05', 'V-01')),
    'E065': (None, ('V-01',)),
    'E066': (None, ('V-01',)),
    'E067': ('ops_observability', ('B-05', 'V-01')),
    'E068': (None, ('B-06', 'B-07', 'V-01')),
    'E069': ('stream_warehouse_sink', ('B-05', 'B-06', 'V-01')),
    'E070': (None, ('B-01', 'B-04', 'B-07')),
    'E071': (None, ('B-01', 'V-01')),
    'E072': ('mwaa_dbt', ('B-01', 'B-05', 'B-07', 'V-01')),
    'E073': ('dag_stream_input', ('B-06', 'V-01')),
    'E074': ('s3_network', ('V-01',)),
    'E075': ('s3_platform', ('V-01',)),
    'E076': ('s3_api', ('V-01',)),
    'E077': ('s3_serverless_api', ('V-01',)),
    'E078': ('s3_registry', ('V-01',)),
    'E079': ('s3_developer_access', ('V-01',)),
    'E080': ('s3_kms', ('V-01',)),
    'E081': ('s3_access', ('V-01',)),
    'E082': ('s3_security_baseline', ('V-01',)),
    'E083': ('s3_network_protection', ('V-01',)),
    'E084': ('s3_edge', ('V-01',)),
    'E085': ('s3_database', ('V-01',)),
    'E086': ('s3_observability', ('V-01',)),
    'E087': ('s3_ops_automation', ('V-01',)),
    'E088': ('s3_backup', ('V-01',)),
    'E089': ('s3_data_streaming', ('V-01',)),
    'E090': ('s3_data_warehouse', ('V-01',)),
    'E091': ('s3_platform_addons', ('V-01',)),
    'E092': ('s3_ec2_service', ('V-01',)),
    'E093': (None, ('V-01',)),
    'E094': (None, ('V-01',)),
    'E095': (None, ('V-01',)),
    'E096': (None, ('V-01',)),
    'E097': (None, ('V-01',)),
    'E098': (None, ('V-01',)),
    'E099': (None, ('V-01',)),
    'E100': (None, ('V-01',)),
    'E101': (None, ('V-01',)),
    'E102': (None, ('V-01',)),
    'E103': (None, ('V-01',)),
    'E104': (None, ('V-01',)),
    'E105': (None, ('V-01',)),
    'E106': (None, ('V-01',)),
    'E107': (None, ('V-01', 'B-05')),
    'E108': (None, ('V-01', 'B-05')),
    'E109': (None, ('V-01', 'B-05')),
    'E110': (None, ('V-01', 'B-05')),
    'E111': (None, ('V-01', 'B-05')),
    'E112': (None, ('V-01', 'B-05', 'B-04')),
    'E113': (None, ('V-01', 'B-05', 'B-04')),
    'E114': (None, ('V-01', 'B-05', 'B-09')),
    'E115': (None, ('V-01', 'B-05')),
    'E116': (None, ('V-01', 'B-05')),
    'E117': (None, ('V-01', 'B-05', 'B-09')),
    'E118': (None, ('V-01', 'B-05', 'B-04', 'B-09')),
    'E119': (None, ('V-01', 'B-05', 'V-02')),
    'E120': (None, ('V-01', 'B-05', 'B-04')),
    'E121': (None, ('V-01', 'B-05')),
    'E122': ('vpc_data_streaming', ('V-01', 'B-05')),
    'E123': ('vpc_data_warehouse', ('V-01', 'B-05')),
    'E124': ('vpc_data_warehouse', ('V-01', 'B-05', 'B-04')),
    'E125': (None, ('V-01', 'B-05')),
    'E126': (None, ('V-01', 'B-05')),
    'E127': (None, ('V-01', 'B-05')),
    'E128': (None, ('V-01', 'B-05', 'B-04')),
    'E129': (None, ('V-01', 'B-05', 'B-04')),
    'E130': (None, ('V-01', 'B-05', 'B-04')),
    'E131': (None, ('V-01', 'B-05', 'B-04')),
    'E132': (None, ('V-01', 'B-05')),
    'E133': ('api_eks_backend', ('V-01', 'B-05', 'B-04')),
    'E134': (None, ('V-01', 'B-05')),
    'E135': (None, ('V-01', 'B-05', 'B-09')),
    'E136': ('platform_observability_logs', ('V-01',)),
    'E137': ('serverless_observability_logs', ('V-01',)),
    'E138': ('helix_operations_transport', ('B-05', 'V-01')),
    'E139': ('helix_adapter_dispatch', ('B-05', 'V-01')),
    'E140': ('helix_o23_route', ('V-01', 'B-05', 'B-04', 'B-09'))}

PREDICATE_GATES = {'access_api_base': ('B-05',),
    'access_backup_vault': ('B-05',),
    'access_data_streaming_base': ('B-05',),
    'access_data_warehouse_base': ('B-05',),
    'access_database_resource': ('B-05',),
    'access_ec2_service_base': ('B-05',),
    'access_edge_base': ('B-05',),
    'access_network_base': ('B-05',),
    'access_network_protection_firewall': ('B-05',),
    'access_observability_base': ('B-05',),
    'access_ops_automation_base': ('B-05',),
    'access_platform_addons_prerequisites': ('B-05',),
    'access_platform_base': ('B-05',),
    'access_registry_base': ('B-05',),
    'access_security_baseline_base': ('B-05',),
    'access_serverless_api_base': ('B-05',),
    'addons_private_artifacts': ('B-02', 'B-03', 'B-07'),
    'api_eks_backend': (),
    'api_explicit_serverless_dependency': (),
    'backend_mtls': ('B-05',),
    'backup_database': ('B-04', 'B-05'),
    'cmk_api_base': ('B-05',),
    'cmk_backup_vault': ('B-05',),
    'cmk_data_streaming_base': ('B-05',),
    'cmk_data_warehouse_base': ('B-05',),
    'cmk_database_resource': ('B-05',),
    'cmk_ec2_service_base': ('B-05',),
    'cmk_edge_base': ('B-05',),
    'cmk_network_base': ('B-05',),
    'cmk_network_protection_firewall': ('B-05',),
    'cmk_observability_base': ('B-05',),
    'cmk_ops_automation_base': ('B-05',),
    'cmk_platform_addons_prerequisites': ('B-05',),
    'cmk_platform_base': ('B-05',),
    'cmk_registry_base': ('B-05',),
    'cmk_security_baseline_base': ('B-05',),
    'cmk_serverless_api_base': ('B-05',),
    'dag_stream_input': ('B-06',),
    'edge_rest_origin': (),
    'helix_adapter_dispatch': ('B-05',),
    'helix_o23_route': ('B-05', 'B-04', 'B-09'),
    'helix_operations_transport': ('B-05',),
    'managed_argo': ('V-02',),
    'mwaa_dbt': ('B-01', 'B-05', 'B-07'),
    'ops_observability': ('B-05',),
    'origin_mtls': ('B-05',),
    'platform_observability_logs': (),
    'protected_network': ('B-04', 'B-05'),
    's3_access': (),
    's3_api': (),
    's3_backup': (),
    's3_data_streaming': (),
    's3_data_warehouse': (),
    's3_database': (),
    's3_developer_access': (),
    's3_ec2_service': (),
    's3_edge': (),
    's3_kms': (),
    's3_network': (),
    's3_network_protection': (),
    's3_observability': (),
    's3_ops_automation': (),
    's3_platform': (),
    's3_platform_addons': (),
    's3_registry': (),
    's3_security_baseline': (),
    's3_serverless_api': (),
    'serverless_observability_logs': (),
    'stream_warehouse_sink': ('B-05', 'B-06'),
    'vpc_data_streaming': (),
    'vpc_data_warehouse': ()}


def _p1_predicates(version=1):
    expected = {}
    for name, gates in PREDICATE_GATES.items():
        if name.startswith(("access_", "s3_")):
            reasons = ["ROOT_ASSERTION_MISSING"]
        elif name == "cmk_registry_base":
            reasons = ["REGISTRY_NEW_PURPOSES_ONLY", "TYPED_KEY_CONSUMER_PENDING"]
        elif name.startswith("cmk_"):
            reasons = ([] if version == 2 and name in ("cmk_observability_base", "cmk_ops_automation_base")
                       else ["TYPED_KEY_CONSUMER_PENDING"])
        elif name == "api_explicit_serverless_dependency":
            reasons = ["INTERFACE_APPROVAL_PENDING"]
        else:
            reasons = []
        expected[name] = {"status": "FALSE", "reasons": reasons, "gates": list(gates)}
    return expected


def _p1_edges():
    return {eid: {"status": "REQUIRED_SELECTED" if eid == "E093" else "INACTIVE_CONSUMER",
                  "predicate_status": "TRUE" if when is None else "FALSE", "gates": list(gates)}
            for eid, (when, gates) in EDGE_LEDGER.items()}


BASE_PROFILE_BLOCKERS = ["B10_PROFILE_ACTIVATION_PENDING", "M2A_PENDING", "Q3_ACTIVATION_PENDING"]
LEGACY_P1 = {"observability_profile": "aws_native", "observability_profile_supported": True,
             "observability_amp": False, "database_engine": "rds"}
OBS_STATE = {"root": "observability", "backend_kind": "LOCAL", "state_key": "terraform.tfstate",
             "lineage": "22345678-1234-4123-8123-1234567890ab"}
OBS_CONF = {key: None for key in ("alarm_topic_design", "observability_signal_design", "event_integration_adapter",
                                  "configuration", "log_stream_forwarder", "cloudwatch_observability_addon",
                                  "amp_ingest_identity", "amp_query_identity", "managed_grafana",
                                  "log_analytics_collection")}
REVIEW_KEYS = ("edge_id", "envelope_bytes", "producer_snapshot_bytes", "profile_bytes", "profile_approval_ref",
               "profile_evidence_refs", "consumer_commit", "consumer_tree")


def _raw_identity12(value):
    if type(value) is bytes:
        return {"raw_sha256": _sha(value)}
    if type(value) is dict:
        return {k: _raw_identity12(v) for k, v in value.items()}
    if type(value) in (list, tuple):
        return [_raw_identity12(v) for v in value]
    return value


def _bundle_section(review):
    edge = review["edge_id"]
    return {"security_observations": {}, "delivery_observations": {}, "egress_vault_observations": {},
            "dependency_observations": {}, "profile_observation": review,
            "envelopes": {edge: review["envelope_bytes"]}, "producer_snapshots": {edge: review["producer_snapshot_bytes"]}}


def _bundle_identity(envelope, review, selection):
    record = {"source_commit": envelope["source_commit"], "source_tree": envelope["source_tree"],
              "state_identity": envelope["state_identity"], "envelope_raw_sha256": _sha(review["envelope_bytes"]),
              "snapshot_raw_sha256": _sha(review["producer_snapshot_bytes"]), "observation_sha256": _canon({}),
              "interface_id": envelope["interface_id"], "interface_version": envelope["interface_version"],
              "producer": envelope["producer"], "consumer": envelope["consumer"],
              "payload_sha256": envelope["payload_sha256"], "approval_ref": envelope["approval_ref"],
              "evidence_refs": sorted(envelope["evidence_refs"])}
    return dict(record, status="READY_OFFLINE", selection_anchor=dict(record),
                profile_observation_sha256=_canon(_raw_identity12(review)),
                input_name="technology_selection_reference",
                projection_sha256={"technology_selection_reference": _canon(selection)})


# ---- DUET-12A group READY fixture (LFG_*, synthetic, non-operational) ----
LFG_H = lambda c: c * 64
LFG_VPC, LFG_NODE_SG = "vpc-0a0b0c0d", "sg-0000000c"
LFG_ACCT = "246813579024"
LFG_CLUSTER = "unitpf-dev-eks"
LFG_CLUSTER_ARN = "arn:aws:eks:ca-central-1:246813579024:cluster/unitpf-dev-eks"
LFG_ORIGIN = {"origin_domain_name": "api.unit.example", "truststore_version": "ver-01", "custom_origin": True}
LFG_NS = {"status": "NOT_SELECTED", "activation_permitted": False}
LFG_GATES = {g: "CLOSED" for g in ("V-01", "V-02", "B-01", "B-02", "B-03", "B-04", "B-05", "B-06", "B-07", "B-09")}
LFG_LINEAGE = {
    "storage": "22222222-2222-4222-8222-222222222201", "security-baseline": "22222222-2222-4222-8222-222222222202",
    "edge": "22222222-2222-4222-8222-222222222206", "network": "22222222-2222-4222-8222-222222222207",
    "platform": "22222222-2222-4222-8222-222222222208", "database": "22222222-2222-4222-8222-222222222209",
    "data-streaming": "22222222-2222-4222-8222-22222222220a", "data-warehouse": "22222222-2222-4222-8222-22222222220b",
    "kms": "22222222-2222-4222-8222-22222222220c", "artifactory": "22222222-2222-4222-8222-22222222220d",
    "registry": "22222222-2222-4222-8222-22222222220e", "api": "22222222-2222-4222-8222-222222222211",
    "platform-addons": "22222222-2222-4222-8222-222222222213"}


def LFG_STATE(root):
    return {"root": root, "backend_kind": "LOCAL", "state_key": "terraform.tfstate", "lineage": LFG_LINEAGE[root],
            "serial": 7, "scope": dict(S12),
            "backend_identity": "local:/fixture/infra/services/dev/ca-central-1/%s/terraform.tfstate" % root}


# eid: (interface_id, interface_version, producer_phase, consumer_phase, output_selector, input_name)
# literal copy of contracts.json source_binding_register (= B._SOURCE_ROWS[eid][0,1,2,3,5,7]); never read back.
LFG_ROWS = {
    "E011": ("network-v2", 2, "network:ready", "database:resource", "network_v2", "comparison_only"),
    "E013": ("network-v2", 2, "network:ready", "data-streaming:base", "network_v2", "comparison_only"),
    "E014": ("network-v2", 2, "network:ready", "data-warehouse:base", "network_v2", "comparison_only"),
    "E048": ("api-ref", 1, "api:base", "api:backend-ready", "api_reference_candidate.payload", "comparison_only"),
    "E049": ("certificate-ref", 1, "security-baseline:certificate-ready", "api:backend-ready", "certificate-ref",
             "comparison_only"),
    "E050": ("platform-ref", 1, "platform:base", "api:backend-ready", "platform+private_ingress",
             "rest_private_integration.private_ingress_ref"),
    "E055": ("platform-ref", 1, "platform:base", "platform-addons:prerequisites", "platform+private_ingress",
             "comparison_only"),
    "E056": ("artifact-ref", 1, "registry:base", "platform-addons:prerequisites",
             "artifact_reference_candidate.locked_repositories", "comparison_only"),
    "E072": ("dbt-execution-ref", 1, "platform-addons:workloads", "data-warehouse:dag", "candidate_dbt_execution.payload",
             "comparison_only"),
    "E120": ("waf-ref", 1, "edge:base", "api:waf-bound", "waf_reference_candidate", "rest_private_integration.waf_ref"),
    "E121": ("network-capacity-ref", 1, "network:ready", "database:resource", "network_subnet_capacity_candidate",
             "database_network_reference"),
    "E122": ("network-capacity-ref", 1, "network:ready", "data-streaming:base", "network_subnet_capacity_candidate",
             "streaming_network_reference"),
    "E123": ("network-capacity-ref", 1, "network:ready", "data-warehouse:base", "network_subnet_capacity_candidate",
             "warehouse_network_reference"),
    "E124": ("network-endpoint-ref", 1, "network:ready", "data-warehouse:base", "network_endpoint_connection_candidate",
             "warehouse_endpoint_reference"),
    "E125": ("compute-ref", 1, "platform:base", "database:compute-bound", "compute_reference_candidate",
             "database_compute_reference"),
    "E126": ("compute-ref", 1, "platform:base", "data-streaming:compute-bound", "compute_reference_candidate",
             "streaming_compute_reference"),
    "E127": ("compute-ref", 1, "platform:base", "data-warehouse:compute-bound", "compute_reference_candidate",
             "warehouse_compute_reference"),
    "E128": ("database-boundary-ref", 1, "database:resource", "platform:database-egress-bound",
             "database_boundary_reference_candidate", "database_egress_reference"),
    "E129": ("streaming-boundary-ref", 1, "data-streaming:base", "platform:streaming-egress-bound",
             "streaming_boundary_reference_candidate", "streaming_egress_reference"),
    "E130": ("warehouse-boundary-ref", 1, "data-warehouse:base", "platform:warehouse-egress-bound",
             "warehouse_boundary_reference_candidate", "warehouse_egress_reference"),
    "E131": ("search-boundary-ref", 1, "data-warehouse:base", "platform:search-egress-bound",
             "search_boundary_reference_candidate", "search_egress_reference"),
    "E132": ("storage-ref", 1, "storage:base", "api:waf-bound", "storage_reference_candidate",
             "rest_private_integration.origin_domain.storage_ref"),
    "E133": ("network-v2", 2, "network:ready", "api:backend-ready", "network_v2", "rest_private_integration.network_ref"),
    "E134": ("key-ref", 1, "kms:base", "storage:base", "candidate_interfaces.produced.key-ref.value",
             "s3_inventory.key_ref"),
    "E135": ("jfrog-artifact-ref", 1, "artifactory:repositories-ready", "platform-addons:jfrog-app-bound",
             "artifactory_repositories_candidate.candidate", "application_repository (synthetic-app/dbt)"),
}
# companion sets under LFG_profile (B3026-3036 + compute rule B3057-3060; compute phases are selected).
LFG_MEMBERS = {
    "E120": ("E050", "E132", "E133", "E134"), "E132": ("E050", "E120", "E133", "E134"), "E133": ("E050",),
    "E121": ("E011", "E125"), "E122": ("E013", "E126"), "E123": ("E014", "E124", "E127"),
    "E124": ("E014", "E123", "E127"), "E125": ("E011", "E121"), "E126": ("E013", "E122"),
    "E127": ("E014", "E123", "E124"), "E128": ("E011", "E121", "E125"), "E129": ("E013", "E122", "E126"),
    "E130": ("E014", "E123", "E124", "E127"), "E131": ("E014", "E123", "E124", "E127"), "E135": ("E056",)}
# every other LFG leaf (E011 E013 E014 E048 E049 E050 E055 E056 E072 E134) has no companion -> None.

LFG_G = deepcopy(G12)
LFG_G["selection"]["or"].update(artifact_registry="jfrog_artifactory", ai_search="amazon_opensearch_service")
LFG_ROOTS = ("network", "platform", "security-baseline", "kms", "storage", "edge", "api", "database", "data-streaming",
             "data-warehouse", "registry", "platform-addons")
LFG_PHASES = [
    "technology-selection:resolved", "artifactory:selection-bound", "artifactory:repositories-ready",
    "network:selection-bound", "network:ready", "platform:selection-bound", "platform:base",
    "security-baseline:selection-bound", "security-baseline:certificate-ready", "kms:base", "storage:base",
    "edge:base", "api:base", "api:waf-bound", "api:backend-ready",
    "database:selection-bound", "database:compute-bound", "database:resource",
    "data-streaming:selection-bound", "data-streaming:compute-bound", "data-streaming:base",
    "data-warehouse:selection-bound", "data-warehouse:compute-bound", "data-warehouse:base",
    "platform:database-egress-bound", "platform:streaming-egress-bound", "platform:warehouse-egress-bound",
    "platform:search-egress-bound", "registry:selection-bound", "registry:base",
    "platform-addons:selection-bound", "platform-addons:prerequisites", "platform-addons:jfrog-app-bound"]
LFG_SEL_EDGES = ("E094", "E095", "E096", "E102")      # main selection edge of the world is E103
LFG_PO_KEYS = ("edge_id", "envelope_bytes", "producer_snapshot_bytes", "profile_bytes", "profile_approval_ref",
               "profile_evidence_refs", "consumer_commit", "consumer_tree")


def LFG_profile(selection):
    profile = _p1(selection)
    for root in LFG_ROOTS:
        _with_root(profile, root)
    profile["selected_phases"] = list(LFG_PHASES)
    profile["flags"].update({"api.v7_backend": "private_nlb", "data.opensearch": True})
    profile["capabilities"].update(pki=True, streaming_platform=True, data_platform=True, search_analytics=True)
    return profile


def LFG_world(selection=None):
    g = LFG_G if selection is None else selection
    world = _profile_world(g, LFG_profile(g), None, "E103", LFG_SEL_EDGES)
    world["context"]["gate_status"] = dict(LFG_GATES)
    for root in LFG_LINEAGE:
        world["context"]["state_registry"][root] = LFG_STATE(root)
    return world


LFG_ACL = ("arn:aws:wafv2:ca-central-1:246813579024:regional/webacl/unitpf-dev-waf/"
           "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d")
LFG_OIDC = ("arn:aws:iam::246813579024:oidc-provider/oidc.eks.ca-central-1.amazonaws.com/id/"
            "0123456789ABCDEF0123456789ABCDEF")
LFG_ELB = "arn:aws:elasticloadbalancing:ca-central-1:246813579024:"
LFG_SUBNET7 = "tier subnet_key subnet_id vpc_id availability_zone availability_zone_id route_table_id".split()
LFG_INGRESS7 = ("interface_version scope vpc_id nlb_arn vpc_link_client_security_group_id private_subnet_ids "
                "backend_target_port").split()


def LFG_storage_ref():
    purposes = ["access-logs", "audit", "app-data", "data-raw", "data-processed", "data-artifacts", "mtls-truststore"]
    return {"schema_version": 1, "status": "BLOCKED", "scope": dict(S12), "failure_delivery_bindings": {},
            "kms_domain_by_purpose": {"audit": "logs", "app-data": "data", "data-raw": "data",
                                      "data-processed": "data", "data-artifacts": "data", "mtls-truststore": "security"},
            "buckets": {p: {"bucket_name": "unitpf-dev-s3-" + p, "bucket_arn": "arn:aws:s3:::unitpf-dev-s3-" + p}
                        for p in purposes}}


def LFG_nv2():
    return {"interface_version": 2, "scope": dict(S12), "vpc_id": LFG_VPC, "vpc_cidr": "10.0.0.0/16",
            "private_subnet_ids": {"private-a": "subnet-000000a1", "private-b": "subnet-000000b1"},
            "public_subnet_ids": {"public-a": "subnet-000000c1"},
            "subnet_azs": {"private": {"private-a": "ca-central-1a", "private-b": "ca-central-1b"},
                           "public": {"public-a": "ca-central-1a"}},
            "private_route_table_id": "rtb-000000a1",
            "private_route_table_ids_by_az": {"ca-central-1a": "rtb-000000a1", "ca-central-1b": "rtb-000000b1"},
            "private_route_table_ids_by_subnet": {"private-a": "rtb-000000a1", "private-b": "rtb-000000b1"},
            "public_route_table_id": "rtb-000000c1", "internet_gateway_id": "igw-000000c1",
            "nat_gateway_ids_by_az": {}, "nat_eips_by_az": {},
            "endpoint_ids": {"gateway": {"s3": "vpce-0000000a"}, "interface": {"sts": "vpce-0000000b"}},
            "routing_mode": "legacy_shared",
            "subnet_az_ids": {"private": {"private-a": "cac1-az1", "private-b": "cac1-az2"},
                              "public": {"public-a": "cac1-az1"}}}


def LFG_row(tier, key, sid, cidr, az, azid, rtb):
    return {"tier": tier, "subnet_key": key, "subnet_id": sid, "vpc_id": LFG_VPC, "cidr_block": cidr,
            "availability_zone": az, "availability_zone_id": azid, "route_table_id": rtb,
            "planning_status": "within_static_ceiling", "planned_remaining_ipv4": 16, "required_free_ipv4": 6}


def LFG_capacity():
    subnets = {
        "database/db-a": LFG_row("database", "db-a", "subnet-0000d0a1", "10.0.10.0/24", "ca-central-1a", "cac1-az1",
                                 "rtb-0000d0a1"),
        "private/private-a": LFG_row("private", "private-a", "subnet-000000a1", "10.0.1.0/24", "ca-central-1a",
                                     "cac1-az1", "rtb-000000a1"),
        "private/private-b": LFG_row("private", "private-b", "subnet-000000b1", "10.0.2.0/24", "ca-central-1b",
                                     "cac1-az2", "rtb-000000b1"),
        "warehouse/wh-a": LFG_row("warehouse", "wh-a", "subnet-0000e0a1", "10.0.20.0/24", "ca-central-1a", "cac1-az1",
                                  "rtb-0000e0a1"),
        "public/public-a": LFG_row("public", "public-a", "subnet-000000c1", "10.0.100.0/24", "ca-central-1a",
                                   "cac1-az1", "rtb-000000c1")}
    return {"interface_version": 1, "scope": dict(S12), "vpc_id": LFG_VPC, "vpc_cidr": "10.0.0.0/16",
            "subnets": subnets, "activation_permitted": False}


def LFG_endpoints():
    gw = {"endpoint_id": "vpce-0000000a", "service_name": "com.amazonaws.ca-central-1.s3", "endpoint_type": "Gateway",
          "prefix_list_id": "pl-0000000a", "configured_warehouse_route_table_id": "rtb-0000e0a1",
          "configured_route_table_ids": ["rtb-000000a1", "rtb-0000e0a1"],
          "observed_route_table_ids": ["rtb-000000a1", "rtb-0000e0a1"],
          "policy_mode": "structured", "configured_policy_sha256": LFG_H("1")}
    itf = {"endpoint_id": "vpce-0000000b", "service_name": "com.amazonaws.ca-central-1.sts", "endpoint_type": "Interface",
           "private_dns_enabled": True, "security_group_ids": ["sg-0000000e"],
           "configured_source_private_subnet_keys": ["private-a"], "policy_mode": "scoped",
           "configured_policy_sha256": LFG_H("2")}
    return {"scope": dict(S12), "activation_permitted": False,
            "connection": {"interface_version": 1, "vpc_id": LFG_VPC, "gateway": {"s3": gw}, "interface": {"sts": itf}}}


def LFG_boundary_details(dest, transport):
    return {"vpc_id": LFG_VPC, "node_security_group_id": LFG_NODE_SG,
            "destination_security_group_ids": sorted(dest), "transport_contract_sha256": _canon(transport)}


def LFG_SPEC():
    """Fresh, independent raw values per leaf: payload / snapshot / details / fields (+ origin)."""
    s, nv2, cap, ep = dict(S12), LFG_nv2(), LFG_capacity(), LFG_endpoints()
    sub = lambda value, keys: {k: deepcopy(value[k]) for k in keys}
    spec = {}

    def put(eid, payload, snapshot, details, fields, origin=None):
        spec[eid] = {"payload": deepcopy(payload), "snapshot": deepcopy(snapshot), "details": deepcopy(details),
                     "fields": deepcopy(fields), "origin": deepcopy(origin)}

    for eid in ("E011", "E013", "E014"):
        put(eid, nv2, {"network_v2": nv2}, nv2, nv2)
    p48 = {"rest_api_id": "a1b2c3d4e5", "stage_name": "dev"}
    put("E048", p48, {"api_reference_candidate": {"payload": p48}}, p48, p48)
    p49 = {"certificate_parameter_name": "/unitpf/dev/ca-central-1/pki/backend-client-certificate-arn",
           "parameter_version": 1, "state": "READY",
           "certificate_arn": "arn:aws:acm:ca-central-1:246813579024:certificate/44444444-4444-4444-8444-444444444401"}
    put("E049", p49, {"certificate-ref": p49}, p49, p49)
    ingress = {"interface_version": 1,
               "scope": {"environment": "dev", "partition": "aws", "account_id": LFG_ACCT, "region": "ca-central-1"},
               "nlb_arn": LFG_ELB + "loadbalancer/net/unitpf-dev-nlb/0123456789abcdef",
               "nlb_dns_name": "unitpf-dev-nlb-0123456789abcdef.elb.ca-central-1.amazonaws.com",
               "nlb_zone_id": "Z0123456789ABC",
               "listener_arn": LFG_ELB + "listener/net/unitpf-dev-nlb/0123456789abcdef/fedcba9876543210",
               "target_group_arn": LFG_ELB + "targetgroup/unitpf-dev-tg/0123456789abcdef",
               "target_group_name": "unitpf-dev-tg", "nlb_security_group_id": "sg-0000000a",
               "vpc_link_client_security_group_id": "sg-0000000b",
               "private_subnet_ids": {"private-a": "subnet-000000a1", "private-b": "subnet-000000b1"},
               "vpc_id": LFG_VPC, "backend_target_port": 8443, "cross_zone_enabled": True}
    platform = {"cluster_name": LFG_CLUSTER, "cluster_arn": LFG_CLUSTER_ARN, "oidc_provider_arn": LFG_OIDC}
    p50 = dict(platform, private_ingress=ingress)
    put("E050", p50, {"platform": platform, "private_ingress": ingress}, p50, sub(ingress, LFG_INGRESS7))
    put("E055", p50, {"platform": platform, "private_ingress": ingress}, p50, p50)
    repos = {"argocd": {"repository_arn": "arn:aws:ecr:ca-central-1:246813579024:repository/unitpf-dev/argocd",
                        "repository_url": "246813579024.dkr.ecr.ca-central-1.amazonaws.com/unitpf-dev/argocd"}}
    p56 = {"repositories": repos, "inventory_sha256": LFG_H("d")}
    put("E056", p56, {"artifact_reference_candidate": {"locked_repositories": repos}}, p56, p56)
    p72 = {"namespace": "unitpf-data", "service_account": "unitpf-dbt", "image_digest": "sha256:" + LFG_H("e"),
           "role_arn": "arn:aws:iam::246813579024:role/unitpf-dev-dbt"}
    put("E072", p72, {"candidate_dbt_execution": {"payload": p72}}, p72, p72)
    p120 = {"schema_version": 1, "status": "BLOCKED", "scope": s, "regional_waf_acl_arn": LFG_ACL}
    put("E120", p120, {"waf_reference_candidate": p120},
        {"acl_scope": "REGIONAL", "acl_arn": LFG_ACL, "owner_account_id": LFG_ACCT},
        {"scope": s, "regional_waf_acl_arn": LFG_ACL}, LFG_ORIGIN)
    rows = cap["subnets"]
    projected = {k: sub(r, LFG_SUBNET7) for k, r in rows.items()}
    for eid, keys, fields in (
            ("E121", ["database/db-a"], {"interface_version": 1, "scope": s, "vpc_id": LFG_VPC, "subnets": projected}),
            ("E122", ["private/private-a", "private/private-b"],
             {"interface_version": 1, "scope": s, "vpc_id": LFG_VPC, "vpc_cidr": "10.0.0.0/16", "subnets": projected}),
            ("E123", ["warehouse/wh-a", "private/private-a"],
             {"interface_version": 1, "scope": s, "vpc_id": LFG_VPC, "vpc_cidr": "10.0.0.0/16", "subnets": rows})):
        put(eid, cap, {"network_subnet_capacity_candidate": cap},
            {"vpc_id": LFG_VPC, "subnet_records_sha256": _canon(rows), "selected_subnet_keys": keys}, fields)
    policies = {"gateway": {"s3": {"policy_mode": "structured", "configured_policy_sha256": LFG_H("1")}},
                "interface": {"sts": {"policy_mode": "scoped", "configured_policy_sha256": LFG_H("2")}}}
    put("E124", ep, {"network_endpoint_connection_candidate": ep},
        {"vpc_id": LFG_VPC, "endpoint_policy_sha256": _canon(policies),
         "verified_route_table_ids": ["rtb-000000a1", "rtb-0000e0a1"],
         "verified_endpoint_ids": ["vpce-0000000a", "vpce-0000000b"]}, ep)
    cmp_ = {"schema_version": 1, "status": "BLOCKED", "scope": s, "vpc_id": LFG_VPC, "cluster_name": LFG_CLUSTER,
            "cluster_arn": LFG_CLUSTER_ARN, "node_security_group_id": LFG_NODE_SG}
    d_cmp = {"cluster_arn": LFG_CLUSTER_ARN, "vpc_id": LFG_VPC, "node_security_group_id": LFG_NODE_SG,
             "node_security_group_owner_account_id": LFG_ACCT}
    put("E125", cmp_, {"compute_reference_candidate": cmp_}, d_cmp, {k: v for k, v in cmp_.items() if k != "status"})
    put("E126", cmp_, {"compute_reference_candidate": cmp_}, d_cmp, cmp_)
    put("E127", cmp_, {"compute_reference_candidate": cmp_}, d_cmp, cmp_)
    db = {"schema_version": 1, "status": "BLOCKED", "scope": s, "vpc_id": LFG_VPC, "engine": "rds_postgresql",
          "security_group_id": "sg-000000d1", "approved_source_security_group_ids": {"eks-node": LFG_NODE_SG},
          "client_tls_contract": {"port": 5432, "server_tls_required": True, "client_sslmode": "verify-full",
                                  "ca_source": "AWS RDS regional CA bundle"}}
    put("E128", db, {"database_boundary_reference_candidate": db},
        LFG_boundary_details(["sg-000000d1"], db["client_tls_contract"]), db)
    st = {"schema_version": 1, "status": "BLOCKED", "scope": s, "vpc_id": LFG_VPC,
          "broker_security_group_id": "sg-000000d2", "application_client": True,
          "application_node_security_group_id": LFG_NODE_SG, "activation_permitted": False}
    put("E129", st, {"streaming_boundary_reference_candidate": st},
        LFG_boundary_details(["sg-000000d2"], {"port": 9098, "protocol": "tcp", "tls_required": True}),
        {k: v for k, v in st.items() if k not in ("status", "activation_permitted")})
    wh = {"schema_version": 1, "status": "BLOCKED", "scope": s, "vpc_id": LFG_VPC, "security_group_id": "sg-000000d5",
          "approved_source_security_group_ids": {"eks-node": LFG_NODE_SG},
          "client_tls_contract": {"port": 5439, "server_tls_required": True, "client_sslmode": "verify-full",
                                  "ca_source": "AWS Redshift CA bundle"}, "activation_permitted": False}
    put("E130", wh, {"warehouse_boundary_reference_candidate": wh},
        LFG_boundary_details(["sg-000000d5"], wh["client_tls_contract"]),
        {k: v for k, v in wh.items() if k != "activation_permitted"})
    lane = {"port": 443, "protocol": "tcp", "tls_required": True}
    sr = {"schema_version": 1, "status": "BLOCKED", "scope": s, "vpc_id": LFG_VPC, "activation_permitted": False,
          "boundaries": {
              "a4-data": dict(lane, security_group_id="sg-000000d3",
                              approved_source_security_group_ids={"eks-node": LFG_NODE_SG, "emr": "sg-000000e1"}),
              "ai-vector": dict(lane, security_group_id="sg-000000d4",
                                approved_source_security_group_ids={"eks-node": LFG_NODE_SG})}}
    put("E131", sr, {"search_boundary_reference_candidate": sr},
        LFG_boundary_details(["sg-000000d3", "sg-000000d4"], {"a4-data": lane, "ai-vector": lane}), sr)
    p107 = LFG_storage_ref()
    put("E132", p107, {"storage_reference_candidate": p107},
        {"bucket_arn": "arn:aws:s3:::unitpf-dev-s3-mtls-truststore", "owner_account_id": LFG_ACCT,
         "versioning_enabled": True, "truststore_version": "ver-01", "truststore_object_key": "truststore.pem"},
        {"scope": s, "buckets": {"mtls-truststore": deepcopy(p107["buckets"]["mtls-truststore"])}}, LFG_ORIGIN)
    put("E133", nv2, {"network_v2": nv2},
        {"vpc_id": LFG_VPC, "subnet_az_ids_sha256": _canon(nv2["subnet_az_ids"]),
         "approved_vpc_link_subnet_keys": ["private-a", "private-b"]},
        {"interface_version": 2, "scope": s, "vpc_id": LFG_VPC, "private_subnet_ids": nv2["private_subnet_ids"],
         "public_subnet_ids": nv2["public_subnet_ids"], "subnet_az_ids": {"private": nv2["subnet_az_ids"]["private"]}})
    keys = {d: {"key_arn": "arn:aws:kms:ca-central-1:246813579024:key/11111111-1111-4111-8111-11111111110%d" % i,
                "alias_name": "alias/unitpf-dev-kms-" + d}
            for i, d in enumerate(["logs", "data", "ops", "security", "backup", "eks-secrets"], start=1)}
    p134 = {"keys": keys}
    put("E134", p134, {"candidate_interfaces": {"produced": {"key-ref": {"value": p134, "status": "PRODUCER_WIRED"}}}},
        {"key_inventory_sha256": _canon(keys), "owner_account_id": LFG_ACCT,
         "verified_key_arns": sorted(k["key_arn"] for k in keys.values())}, p134)
    jf = {"local": "unitpf-dev-docker-local", "mirror": "unitpf-dev-docker-mirror-local", "remote": None,
          "virtual": "unitpf-dev-docker"}
    img = "art.unit.example/unitpf-dev-docker-local/synthetic-app@sha256:" + LFG_H("a")
    put("E135", jf, {"artifactory_repositories_candidate": {"candidate": jf}},
        {"docker_host": "art.unit.example", "tenant_identity_sha256": LFG_H("b"), "repository_keys_sha256": _canon(jf),
         "purpose": "synthetic-app", "image_ref": img},
        {"artifactory_host": "art.unit.example", "purpose": "synthetic-app",
         "repository": "art.unit.example/unitpf-dev-docker-local/synthetic-app", "image_ref": img})
    return spec


def LFG_leaf(eid, selection, spec):
    name, version, producer, consumer, selector, target = LFG_ROWS[eid]
    proot, croot = producer.split(":")[0], consumer.split(":")[0]
    payload = spec["payload"]
    envelope = {"schema_version": 2, "interface_id": name, "interface_version": version,
                "producer": {"root": proot, "phase": producer}, "consumer": {"root": croot, "phase": consumer},
                "source_commit": C12, "source_tree": T12, "deployment_scope": dict(S12), "resource_scope": dict(S12),
                "state_identity": LFG_STATE(proot), "selection_payload_sha256": _canon(selection),
                "issued_at": ISSUED12, "expires_at": EXPIRES12, "approval_ref": "AP-" + eid,
                "evidence_refs": ["EV-%s-SNAP" % eid, "EV-%s-IN" % eid, "EV-%s-RB" % eid] + list(spec.get("extra_refs", ())),
                "readiness": {"state": "READY", "open_gates": []}, "evidence_class": "OFFLINE",
                "payload": deepcopy(payload), "payload_sha256": _canon(payload)}
    output, *path = selector.split(".")
    readback = {"source_commit": C12, "source_tree": T12, "state_identity": LFG_STATE(proot),
                "payload_sha256": _canon(payload), "scope": dict(S12), "output_name": output, "output_path": path,
                "projection_sha256": _canon(payload), "details": deepcopy(spec["details"])}
    consumer_input = {"scope": dict(S12), "input_name": target, "fields": deepcopy(spec["fields"]),
                      "consumer_commit": C12, "consumer_tree": T12}
    if spec.get("origin") is not None:                                   # E120 / E132 only (B4464-4465)
        consumer_input["origin_binding"] = deepcopy(spec["origin"])
    snap_b, in_b, rb_b = _encode(spec["snapshot"]), _encode(consumer_input), _encode(readback)
    docs = {"consumer_input_bytes": in_b, "consumer_input_raw_sha256": _sha(in_b),
            "source_readback_bytes": rb_b, "source_readback_raw_sha256": _sha(rb_b)}
    return {"eid": eid, "envelope": envelope, "consumer_input": consumer_input, "readback": readback,
            "fields": deepcopy(spec["fields"]), "target": target, "env_bytes": _encode(envelope),
            "snap_bytes": snap_b, "docs": docs}


def LFG_bindings_sha(leaves, members):
    """B4522-4527: companions sorted by edge id; None when there is no companion."""
    if not members:
        return None
    return _canon([{"source_commit": C12, "source_tree": T12,
                    "state_identity": deepcopy(leaves[k]["envelope"]["state_identity"]),
                    "payload_sha256": leaves[k]["envelope"]["payload_sha256"],
                    "input_sha256": _canon(leaves[k]["consumer_input"]), "edge_id": k,
                    "approval_ref": leaves[k]["envelope"]["approval_ref"]} for k in sorted(members)])


def LFG_expected(leaves, eid, selection, pbh, members=None):
    """Expected READY_OFFLINE row (B4548-4552) and the record subject (B4528-4534)."""
    leaf = leaves[eid]
    env = leaf["envelope"]
    identity = {"source_commit": C12, "source_tree": T12, "state_identity": deepcopy(env["state_identity"]),
                "payload_sha256": env["payload_sha256"], "selection_payload_sha256": _canon(selection),
                "profile_binding_sha256": pbh, "consumer_commit": C12, "consumer_tree": T12,
                "snapshot_raw_sha256": _sha(leaf["snap_bytes"]), "input_name": leaf["target"],
                "input_sha256": _canon(leaf["consumer_input"]),
                "consumer_input_raw_sha256": leaf["docs"]["consumer_input_raw_sha256"],
                "source_readback_raw_sha256": leaf["docs"]["source_readback_raw_sha256"],
                "details_sha256": _canon(leaf["readback"]["details"]),
                "prerequisite_bindings_sha256": LFG_bindings_sha(
                    leaves, LFG_MEMBERS.get(eid, ()) if members is None else members)}
    result = dict(status="READY_OFFLINE", activation_permitted=False, edge=eid, **identity)
    if leaf["target"] != "comparison_only":
        result["input_value"] = deepcopy(leaf["fields"])
    subject = dict(kind="dependent-source-input-offline-v1", edge_id=eid, scope=dict(S12),
                   interface_id=env["interface_id"], interface_version=env["interface_version"],
                   producer=deepcopy(env["producer"]), consumer=deepcopy(env["consumer"]), **deepcopy(identity))
    return result, subject


def LFG_records(leaf, subject):
    env = leaf["envelope"]
    hashes = (_sha(leaf["snap_bytes"]), leaf["docs"]["consumer_input_raw_sha256"],
              leaf["docs"]["source_readback_raw_sha256"])
    approvals = {env["approval_ref"]: {"status": "APPROVED", "scope": dict(S12), "subject": deepcopy(subject),
                                       "expires_at": EXPIRES12}}
    evidence = {ref: {"subject": deepcopy(subject), "scope": dict(S12), "class": "OFFLINE", "status": "VERIFIED",
                      "expires_at": EXPIRES12, "sha256": value} for ref, value in zip(env["evidence_refs"][:3], hashes)}
    return approvals, evidence


def LFG_build(selection=None, mutate=None, world=None, members=None, extra_hook=None):
    """One context for every LFG group call. mutate(spec) changes raw values before anything is sealed."""
    world = LFG_world(selection) if world is None else world
    g = world["selection"]
    pbh = _canon(_profile_subject(world, _encode(world["profile"])))
    spec = LFG_SPEC()
    if mutate is not None:
        mutate(spec)
    leaves = {eid: LFG_leaf(eid, g, spec[eid]) for eid in spec}
    approvals, evidence, expected = {}, {}, {}
    for eid in leaves:
        expected[eid], subject = LFG_expected(leaves, eid, g, pbh, None if members is None else members.get(eid, ()))
        a, e = LFG_records(leaves[eid], subject)
        approvals.update(a)
        evidence.update(e)

    def hook(context):
        context["approvals"].update(deepcopy(approvals))
        context["evidence_catalog"].update(deepcopy(evidence))
        if extra_hook is not None:
            extra_hook(context)

    kwargs, profile_subject = _profile_kwargs(world, context_hook=hook)
    po = {}
    for edge in ("E103",) + LFG_SEL_EDGES:
        if edge in world["envelopes"]:
            item = {k: deepcopy(kwargs[k]) for k in LFG_PO_KEYS}
            item.update(edge_id=edge, envelope_bytes=_encode(world["envelopes"][edge]))
            po[edge] = item
    return {"world": world, "pbh": pbh, "profile_subject": profile_subject, "leaves": leaves, "expected": expected,
            "context_bytes": kwargs["context_bytes"], "context_digest": kwargs["context_digest"], "po": po}


def LFG_item(fx, eid, po_edge=None):
    """docs['prerequisites'][eid] item (B4724-4729); profile_observation only when the leaf needs its own anchor."""
    leaf = fx["leaves"][eid]
    item = {"envelope_bytes": leaf["env_bytes"], "producer_snapshot_bytes": leaf["snap_bytes"],
            "dependency_observation": dict(leaf["docs"])}
    if po_edge is not None:
        item["profile_observation"] = dict(fx["po"][po_edge])
    return item


# name: (root, phases, requested-with-input, main profile edge, prerequisites, NOT_SELECTED legacy rows)
LFG_CALLS = {
    "api": ("api", ["api:waf-bound", "api:backend-ready"], ("E048", "E049", "E050", "E120", "E132", "E133"), "E103",
            {"E120": {"E134": None}}, ("E051",)),
    "database": ("database", ["database:compute-bound", "database:resource"], ("E011", "E121", "E125"), "E096",
                 {}, ("E031", "E032", "E085")),
    "data-streaming": ("data-streaming", ["data-streaming:compute-bound", "data-streaming:base"],
                       ("E013", "E122", "E126"), "E094", {}, ("E039", "E040", "E089")),
    "data-warehouse": ("data-warehouse", ["data-warehouse:compute-bound", "data-warehouse:base"],
                       ("E014", "E123", "E124", "E127"), "E095", {}, ("E041", "E042", "E090")),
    "egress-database": ("platform", ["platform:database-egress-bound"], ("E128",), "E103",
                        {"E128": {"E011": None, "E121": "E096", "E125": "E096"}}, ()),
    "egress-streaming": ("platform", ["platform:streaming-egress-bound"], ("E129",), "E103",
                         {"E129": {"E013": None, "E122": "E094", "E126": "E094"}}, ()),
    "egress-warehouse": ("platform", ["platform:warehouse-egress-bound", "platform:search-egress-bound"],
                         ("E130", "E131"), "E103",
                         {"E130": {"E014": None, "E123": "E095", "E124": "E095", "E127": "E095"}}, ()),
    "jfrog": ("platform-addons", ["platform-addons:prerequisites", "platform-addons:jfrog-app-bound"],
              ("E055", "E056", "E135"), "E102", {}, ("E043", "E044", "E091")),
}


def LFG_call_args(fx, name, omit=()):
    root, phases, eids, po_edge, prerequisites, _ = LFG_CALLS[name]
    eids = [e for e in eids if e not in omit]
    documents = {}
    for e in eids:
        docs = dict(fx["leaves"][e]["docs"])
        if e in prerequisites:
            docs["prerequisites"] = {k: LFG_item(fx, k, edge) for k, edge in prerequisites[e].items()}
        documents[e] = docs
    args = (root, list(phases), dict(S12), {e: fx["leaves"][e]["env_bytes"] for e in eids}, {})
    kwargs = dict(context_bytes=fx["context_bytes"], context_digest=fx["context_digest"], now=N12,
                  producer_snapshots={e: fx["leaves"][e]["snap_bytes"] for e in eids},
                  profile_observation=dict(fx["po"][po_edge]), dependency_observations=documents)
    return args, kwargs


def LFG_call_expect(fx, name):
    _, _, eids, _, _, not_selected = LFG_CALLS[name]
    expected = {e: deepcopy(fx["expected"][e]) for e in eids}
    expected.update({e: dict(LFG_NS) for e in not_selected})
    return expected


def LFG_run(test, fx, name, omit=()):
    """bind_root with the §1.5 side-effect checks (inputs deep-equal before/after; _Legacy spies stay at 0)."""
    args, kwargs = LFG_call_args(fx, name, omit)
    return _unchanged(test, lambda: B.bind_root(*args, **kwargs), args, kwargs)


# ---- Batch 12A notification / key-consumer / Helix public fixture (NT_, synthetic, non-operational) ----
NT_ACCT = S12["account_id"]
NT_REG = "ca-central-1:" + NT_ACCT + ":"
NT_OBS = "2026-12-01T12:05:00Z"   # document observed_at (<= N12, B:3546-3555)
NT_LINEAGE = {"access": "22222222-2222-4222-8222-222222222213", "kms": "22222222-2222-4222-8222-22222222220c",
              "network-protection": "22222222-2222-4222-8222-222222222204",
              "observability": "22222222-2222-4222-8222-22222222220f",
              "ops-automation": "22222222-2222-4222-8222-222222222210",
              "platform": "22222222-2222-4222-8222-222222222208"}
NT_NOTIFICATION_ROWS = ("E065", "E067", "E136", "E137", "E138", "E139", "E140")
# eid: (interface_id, version, producer phase, consumer phase, selector, input_name)  copied from B:161-194, B:240-248
NT_ROWS = {
    "E035": ("key-ref", 1, "kms:base", "ops-automation:base", "candidate_interfaces.produced.key-ref.value",
             "operations_key_ref"),
    "E065": ("telemetry-ref-v2", 2, "observability:base", "observability:signals",
             "telemetry_reference_candidate.telemetry_ref", "comparison_only"),
    "E066": ("operations-ref", 1, "ops-automation:base", "ops-automation:dispatch",
             "operations_reference_candidate.operations_ref", "comparison_only"),
    "E067": ("signal-ref", 1, "observability:signals", "ops-automation:dispatch", "signal_reference_candidate.signal_ref",
             "comparison_only"),
    "E136": ("telemetry-log-source-ref", 1, "platform:base", "observability:base", "platform.log_group_arn",
             "comparison_only"),
    "E138": ("operations-helix-transport-ref", 1, "ops-automation:base", "observability:base",
             "operations_helix_transport_candidate.transport_ref", "comparison_only"),
    "E139": ("helix-queue-ref", 1, "observability:base", "ops-automation:dispatch",
             "helix_queue_reference_candidate.queue_ref", "comparison_only"),
}


def NT_STATE(root):
    """7-key state (B:2575-2590 _egress_vault_origin); identical in registry, envelope, inventory row and documents."""
    return {"root": root, "backend_kind": "LOCAL", "state_key": "terraform.tfstate", "lineage": NT_LINEAGE[root],
            "serial": 7, "scope": dict(S12),
            "backend_identity": "local:/fixture/infra/services/dev/ca-central-1/" + root + "/terraform.tfstate"}


NT_BUS = "arn:aws:events:" + NT_REG + "event-bus/unitpf-dev-eventbus-ops"
NT_ARCHIVE = "arn:aws:events:" + NT_REG + "archive/unitpf-dev-eventbus-ops"
NT_FAULT = "arn:aws:sns:" + NT_REG + "unitpf-dev-eventbus-ops"
NT_FWD = "arn:aws:events:" + NT_REG + "rule/unitpf-dev-rule-helix-forward"
NT_DSP = "arn:aws:events:" + NT_REG + "rule/unitpf-dev-eventbus-ops/unitpf-dev-rule-helix-dispatch"
NT_ROLE = "arn:aws:iam::" + NT_ACCT + ":role/unitpf-dev-role-ops-helix-bus-forward"
NT_QNAME = {"Q": "unitpf-dev-sqs-helix", "PD": "unitpf-dev-sqs-helix-dlq", "TD": "unitpf-dev-eventbus-ops-dlq"}
NT_SQS = {lane: "arn:aws:sqs:" + NT_REG + name for lane, name in NT_QNAME.items()}
NT_KEYS = {domain: {"key_arn": "arn:aws:kms:" + NT_REG + "key/33333333-3333-4333-8333-33333333330" + str(i),
                    "alias_name": "alias/unitpf-dev-kms-" + domain}
           for i, domain in enumerate(("logs", "data", "ops", "security", "backup", "eks-secrets"), 1)}
NT_OPSKEY, NT_LOGKEY = NT_KEYS["ops"]["key_arn"], NT_KEYS["logs"]["key_arn"]
NT_LOG = "arn:aws:logs:" + NT_REG + "log-group:/unitpf-dev/platform/application"
NT_ALARM = "arn:aws:cloudwatch:" + NT_REG + "alarm:"
NT_FAULT_SOURCES = [NT_ALARM + "unitpf-dev-alarm-helix-" + n for n in ("dlq", "backlog", "errors", "permanent")]
NT_LISTINGS = ("ListArchives", "ListDeadLetterSourceQueues", "ListEventSourceMappings", "ListPipes", "ListReplays",
               "ListRules", "ListSubscriptionsByTopic", "ListTargetsByRule")
NT_UUID = "0f1e2d3c-4b5a-4968-8776-655443322110"
NT_SQS_ATTRS = ("MessageRetentionPeriod", "ReceiveMessageWaitTimeSeconds", "RedriveAllowPolicy", "RedrivePolicy",
                "SqsManagedSseEnabled", "VisibilityTimeout")
NT_TIMERS = {"Q": (185, 345600, 20), "PD": (30, 1209600, 20), "TD": (30, 1209600, 20)}  # (visibility, retention, wait)
NT_BASIS = {"sse": {"evidence_id": "EV-SSE-SRC", "generation": 3, "digest": "5" * 64},
            "rdp": {"evidence_id": "EV-RDP-ABS", "generation": 3, "digest": "7" * 64},
            "mgd": {"evidence_id": "EV-MGD-SRC", "generation": 3, "digest": "4" * 64}}


def NT_source(api, attribute, outcome, value):
    """SOURCE behaviour record for _absence_basis (B:3681-3700). Not a verifier-authenticity proof."""
    return {"subject": {"api": api, "attribute": attribute, "outcome": outcome, "generation": 3}, "scope": dict(S12),
            "class": "SOURCE", "status": "VERIFIED", "expires_at": EXPIRES12, "sha256": value,
            "verifier": "unit-source-reviewer"}


NT_SOURCE_RECORDS = {
    "EV-SSE-SRC": NT_source("sqs:GetQueueAttributes", "SqsManagedSseEnabled", "VALUE_OBSERVED", "5" * 64),
    "EV-RDP-ABS": NT_source("sqs:GetQueueAttributes", "RedrivePolicy", "ABSENCE_CONFIRMED", "7" * 64),
    "EV-MGD-SRC": NT_source("events:DescribeRule", "ManagedBy", "ABSENCE_CONFIRMED", "4" * 64)}


def NT_reader(reader_id, kind, generation):
    return {"reader_id": reader_id, "kind": kind, "producer_id": "unit-collector", "generation": generation,
            "not_before": ISSUED12, "expires_at": EXPIRES12, "status": "ACTIVE", "key_sha256": "8" * 64}


NT_READERS = {"unit-queue-reader": NT_reader("unit-queue-reader", "helix-sqs-queue-v2", 7),
              "unit-transport-reader": NT_reader("unit-transport-reader", "helix-transport-inventory", 11)}


def NT_selection(helix):
    g = deepcopy(G12)
    g["selection"]["optional"]["bmc_helix"] = helix
    return g


# ---- inventory rows and v2 profiles (B:1503-1619, B:1385-1489) ----
NT_SIGNAL = {"name": "unitpf-dev-primary-signal", "namespace": "Unit/Fixture", "metric_name": "Errors",
             "dimensions": {"Service": "unit"}, "threshold": 5, "suppressor_arn": NT_ALARM + "unitpf-dev-suppressor",
             "configuration_sha256": "c1" * 32}
NT_ADAPTER = {"delivery_mode": "bmc_helix_v2", "source_topic_arns": [], "source_event_rule_arns": [NT_DSP],
              "alarm_topic_arn": NT_FAULT, "queue_kms_key_arn": NT_OPSKEY, "table_kms_key_arn": NT_OPSKEY,
              "log_kms_key_arn": NT_LOGKEY, "destination_host": "helix.unit.example",
              "secret_metadata_sha256": "d1" * 32, "configuration_sha256": "c2" * 32}
NT_EVENTS = {"name": "unitpf-dev-eventbus-ops", "retention_days": 30, "sources": ["aws.cloudwatch"], "pipe": None,
             "configuration_sha256": "c3" * 32}
NT_OPS_EVENTS_ONLY = {"events": NT_EVENTS, "tables": None, "policy_store": None, "readback_workflow": None,
                      "maintenance": None, "developer_schedule": False}
NT_OPS_FULL = {"events": NT_EVENTS, "tables": {"approved_pitr_days": 35, "configuration_sha256": "c4" * 32},
               "policy_store": {"application_name": "unitpf-dev-policy", "environment_name": "dev",
                                "profile_name": "unit", "configuration_sha256": "c5" * 32},
               "readback_workflow": {"name": "unitpf-dev-sfn-approval-readback", "role_key": "readback",
                                     "definition_sha256": "d2" * 32, "configuration_sha256": "c6" * 32},
               "maintenance": None, "developer_schedule": False}
NT_OPS_PURPOSES_EVENTS = ["ops.event-archive", "ops.event-bus", "ops.notification-topic", "ops.transport-dlq"]
NT_OPS_PURPOSES_FULL = sorted(NT_OPS_PURPOSES_EVENTS + ["ops.readback-workflow"] +
                              ["ops.table." + k for k in ("findings", "operations", "analysis", "idempotency")])
NT_OBS_PURPOSES_HELIX = ["obs.helix.events", "obs.helix.function-logs", "obs.helix.lifecycle",
                         "obs.helix.processing-dlq"]


def NT_obs_conf(helix):
    return {"alarm_topic_design": None, "observability_signal_design": deepcopy(NT_SIGNAL),
            "event_integration_adapter": {"helix": deepcopy(NT_ADAPTER)} if helix else None, "configuration": None,
            "log_stream_forwarder": None, "cloudwatch_observability_addon": None, "amp_ingest_identity": None,
            "amp_query_identity": None, "managed_grafana": None, "log_analytics_collection": None}


def NT_row(root, conf, purposes):
    return {"root_id": root, "source_commit": C12, "source_tree": T12, "configuration_projection": deepcopy(conf),
            "configuration_projection_sha256": _canon(conf), "resource_purposes": sorted(purposes),
            "producer_state_identity": NT_STATE(root)}


def NT_profile(selection, roots, phases, access_roots, routes, rows, profile_id, firewall):
    plan = {"notification_routes": list(routes),
            "key_consumers": {name: {"source_inventory_sha256": _canon(row), "purposes": list(row["resource_purposes"])}
                              for name, row in sorted(rows.items()) if row["resource_purposes"]}}
    flags = dict(P1_FLAGS, kms_mode="customer_managed")
    flags["security.network_firewall"] = firewall
    return _p1(selection, schema_version=2, profile_id=profile_id, roots_selected=list(roots),
               identity_sources={r: ("access_root" if r in access_roots else "existing_input") for r in roots},
               backend_modes={r: "LOCAL" for r in roots}, root_modes={r: "create" for r in roots},
               selected_phases=list(phases), flags=flags, notification_key_plan=plan)


def NT_world(selection, profile, rows, routes, edge, extra_edges=()):
    inventory = _inventory(selection, roots=deepcopy(rows))
    inventory["notification_routes"] = list(routes)
    return _profile_world(selection, profile=profile, inventory=inventory, edge=edge, extra_edges=extra_edges)


def NT_pbh(world):
    """Independent profile_binding_sha256 (B:1700-1705, B:1729): canonical digest of the expected subject."""
    return _canon(_profile_subject(world, _encode(world["profile"]), _encode(world["inventory"])))


def NT_anchors(world):
    inventory_bytes = _encode(world["inventory"])
    return {"notification_inventory_sha256": _canon(world["inventory"]),
            "notification_inventory_raw_sha256": _sha(inventory_bytes)}


NT_HELIX_ROOTS = ["technology-selection", "access", "kms", "network-protection", "platform", "ops-automation",
                  "observability"]
NT_HELIX_PHASES = ["technology-selection:resolved", "access:base", "kms:base", "network-protection:selection-bound",
                   "network-protection:firewall", "platform:selection-bound", "platform:base",
                   "ops-automation:selection-bound", "ops-automation:base", "observability:selection-bound",
                   "observability:base", "observability:signals", "ops-automation:dispatch"]
NT_HELIX_CFG = {"EV-PRF-CFG-SIG": "c1" * 32, "EV-PRF-CFG-ADP": "c2" * 32, "EV-PRF-CFG-EVT": "c3" * 32}


def NT_helix_world():
    """P2 Helix profile: bmc_helix True, routes [eventbridge], adapter helix, kms customer_managed, firewall true."""
    g = NT_selection(True)
    rows = {"observability": NT_row("observability", NT_obs_conf(True), NT_OBS_PURPOSES_HELIX),
            "ops-automation": NT_row("ops-automation", {"operations_design": deepcopy(NT_OPS_EVENTS_ONLY),
                                                        "ssm_runbooks": None}, NT_OPS_PURPOSES_EVENTS)}
    profile = NT_profile(g, NT_HELIX_ROOTS, NT_HELIX_PHASES, ("observability", "ops-automation"), ["eventbridge"],
                         rows, "UNIT-A01-HELIX", True)
    return NT_world(g, profile, rows, ["eventbridge"], "E100", ("E101",))


NT_KEY_ROOTS = ["technology-selection", "kms", "ops-automation"]
NT_KEY_PHASES = ["technology-selection:resolved", "kms:base", "ops-automation:selection-bound", "ops-automation:base"]
NT_KEY_CFG = {"EV-PRF-CFG-EVT": "c3" * 32}


def NT_key_world():
    """P2 key-consumer profile for E035: ops-automation only, events design, no Helix, routes []."""
    g = NT_selection(False)
    rows = {"ops-automation": NT_row("ops-automation", {"operations_design": deepcopy(NT_OPS_EVENTS_ONLY),
                                                        "ssm_runbooks": None}, NT_OPS_PURPOSES_EVENTS)}
    profile = NT_profile(g, NT_KEY_ROOTS, NT_KEY_PHASES, (), [], rows, "UNIT-A01-KEY", False)
    return NT_world(g, profile, rows, [], "E101")


NT_OPS_ROOTS = ["technology-selection", "kms", "platform", "ops-automation", "observability"]
NT_OPS_PHASES = ["technology-selection:resolved", "kms:base", "platform:selection-bound", "platform:base",
                 "ops-automation:selection-bound", "ops-automation:base", "observability:selection-bound",
                 "observability:base", "observability:signals", "ops-automation:dispatch"]
NT_OPS_CFG = {"EV-PRF-CFG-SIG": "c1" * 32, "EV-PRF-CFG-EVT": "c3" * 32, "EV-PRF-CFG-TBL": "c4" * 32,
              "EV-PRF-CFG-POL": "c5" * 32, "EV-PRF-CFG-WFL": "c6" * 32}


def NT_ops_world():
    """P2_OPS profile for DEP-18 E067: observability + ops-automation + platform + kms, no Helix, routes []."""
    g = NT_selection(False)
    rows = {"observability": NT_row("observability", NT_obs_conf(False), []),
            "ops-automation": NT_row("ops-automation", {"operations_design": deepcopy(NT_OPS_FULL),
                                                        "ssm_runbooks": None}, NT_OPS_PURPOSES_FULL)}
    profile = NT_profile(g, NT_OPS_ROOTS, NT_OPS_PHASES, (), [], rows, "UNIT-A01-OPS", False)
    return NT_world(g, profile, rows, [], "E100", ("E101",))


# ---- context sealing: one context holds the selection, profile and dependency records ----
NT_PO_KEYS = ("edge_id", "envelope_bytes", "producer_snapshot_bytes", "profile_bytes", "profile_approval_ref",
              "profile_evidence_refs", "consumer_commit", "consumer_tree", "notification_inventory_bytes",
              "notification_inventory_raw_sha256")


def NT_seal(world, cfg, hook=None):
    """Return (profile_observation, context_bytes, context_digest) for world["edge"].

    cfg: {profile evidence ref: configuration_sha256}; each record carries the profile subject (B:1662-1668,
    B:1689-1693) so that _notification_inventory's observed() finds the configuration hash (B:1523-1525).
    """
    def add(context):
        subject = context["approvals"]["AP-PRF-A01"]["subject"]
        for ref, value in sorted(cfg.items()):
            context["evidence_catalog"][ref] = {"subject": deepcopy(subject), "scope": dict(S12), "class": "OFFLINE",
                                                "status": "VERIFIED", "expires_at": EXPIRES12, "sha256": value}
        context["gate_status"].update({"B-04": "CLOSED", "B-05": "CLOSED", "B-09": "CLOSED"})
        context["independent_readers"] = deepcopy(NT_READERS)
        context["evidence_catalog"].update(deepcopy(NT_SOURCE_RECORDS))
        for root in sorted(NT_LINEAGE):
            context["state_registry"][root] = NT_STATE(root)
        if hook is not None:
            hook(context)
    kwargs, _ = _profile_kwargs(world, context_hook=add,
                                profile_evidence_refs=sorted(["EV-PRF-A01", "EV-PRF-INV", *cfg]))
    return {k: kwargs[k] for k in NT_PO_KEYS}, kwargs["context_bytes"], kwargs["context_digest"]


def NT_other_edge(world, observation, edge):
    """Same profile observation anchored on another selection edge (the profile subject has no edge_id)."""
    return dict(observation, edge_id=edge, envelope_bytes=_encode(world["envelopes"][edge]))


def NT_leaf(eid, selection, payload, snapshot, details, fields, more=None, extra=None):
    """Envelope, snapshot and dependency_observation of one dependent leaf.

    more:  {evidence ref: sha256} also listed in the envelope (configuration receipts, readback documents).
    extra: (name, info) for key_consumer_readback / transport_readback (B:4408-4415).
    """
    interface, version, producer, consumer, selector, target = NT_ROWS[eid]
    root = producer.split(":")[0]
    output, *path = selector.split(".")
    readback = {"source_commit": C12, "source_tree": T12, "state_identity": NT_STATE(root),
                "payload_sha256": _canon(payload), "scope": dict(S12), "output_name": output, "output_path": path,
                "projection_sha256": _canon(payload), "details": deepcopy(details)}
    incoming = {"scope": dict(S12), "input_name": target, "fields": deepcopy(fields), "consumer_commit": C12,
                "consumer_tree": T12}
    snap, b_in, b_rb = _encode(snapshot), _encode(incoming), _encode(readback)
    docs = {"consumer_input_bytes": b_in, "consumer_input_raw_sha256": _sha(b_in),
            "source_readback_bytes": b_rb, "source_readback_raw_sha256": _sha(b_rb)}
    hashes = {"EV-%s-SNAP" % eid: _sha(snap), "EV-%s-IN" % eid: _sha(b_in), "EV-%s-RB" % eid: _sha(b_rb)}
    if extra is not None:
        name, info = extra
        b_x = _encode(info)
        docs.update({name + "_bytes": b_x, name + "_raw_sha256": _sha(b_x)})
        hashes["EV-%s-XRB" % eid] = _sha(b_x)
    hashes.update(more or {})
    envelope = {"schema_version": 2, "interface_id": interface, "interface_version": version,
                "producer": {"root": root, "phase": producer},
                "consumer": {"root": consumer.split(":")[0], "phase": consumer},
                "source_commit": C12, "source_tree": T12, "deployment_scope": dict(S12), "resource_scope": dict(S12),
                "state_identity": NT_STATE(root), "selection_payload_sha256": _canon(selection),
                "issued_at": ISSUED12, "expires_at": EXPIRES12, "approval_ref": "AP-" + eid,
                "evidence_refs": sorted(hashes), "readiness": {"state": "READY", "open_gates": []},
                "evidence_class": "OFFLINE", "payload": deepcopy(payload), "payload_sha256": _canon(payload)}
    return {"eid": eid, "envelope": envelope, "envelope_bytes": _encode(envelope), "snapshot_bytes": snap,
            "docs": docs, "hashes": hashes, "incoming": incoming, "details": deepcopy(details)}


def NT_doc(owner, kind, body):
    return {"schema_version": 1, "scope": dict(S12), "owner_root": owner, "source_commit": C12, "source_tree": T12,
            "state_identity": NT_STATE(owner), "observed_at": NT_OBS, "valid_until": EXPIRES12, "kind": kind,
            "body": deepcopy(body)}


def NT_info(eid, world, bodies, refs, kinds, owners, **more):
    """Readback document set (B:3530-3566). Returns (info, {document evidence ref: raw_sha256})."""
    documents = {}
    for key in sorted(bodies):
        doc = NT_doc(owners[key], kinds[key], bodies[key])
        documents[key] = {"kind": kinds[key], "raw_sha256": _canon(doc), "evidence_ref": refs[key], "document": doc}
    info = {"schema_version": 1, "scope": dict(S12), "edge_id": eid, "selection_payload_sha256": _canon(world["selection"]),
            "profile_binding_sha256": NT_pbh(world), "consumer_commit": C12, "consumer_tree": T12,
            "documents": documents}
    info.update(more)
    return info, {refs[k]: documents[k]["raw_sha256"] for k in documents}


def NT_subject(leaf, pbh, anchors=None, members=()):
    """Independent subject and READY result (B:4504-4508 identity, B:4519-4552 records)."""
    env = leaf["envelope"]
    identity = {"source_commit": C12, "source_tree": T12, "state_identity": env["state_identity"],
                "payload_sha256": env["payload_sha256"], "selection_payload_sha256": env["selection_payload_sha256"],
                "profile_binding_sha256": pbh, "consumer_commit": C12, "consumer_tree": T12,
                "snapshot_raw_sha256": _sha(leaf["snapshot_bytes"]), "input_name": leaf["incoming"]["input_name"],
                "input_sha256": _canon(leaf["incoming"]),
                "consumer_input_raw_sha256": leaf["docs"]["consumer_input_raw_sha256"],
                "source_readback_raw_sha256": leaf["docs"]["source_readback_raw_sha256"],
                "details_sha256": _canon(leaf["details"])}
    identity.update(anchors or {})
    bindings = [{"source_commit": C12, "source_tree": T12, "state_identity": m["envelope"]["state_identity"],
                 "payload_sha256": m["envelope"]["payload_sha256"], "input_sha256": _canon(m["incoming"]),
                 "edge_id": m["eid"], "approval_ref": m["envelope"]["approval_ref"]}
                for m in sorted(members, key=lambda m: m["eid"])]
    identity["prerequisite_bindings_sha256"] = _canon(bindings) if bindings else None
    kind = ("dependent-source-input-offline-v2" if leaf["eid"] in NT_NOTIFICATION_ROWS
            else "dependent-source-input-offline-v1")
    subject = dict(kind=kind, edge_id=leaf["eid"], scope=dict(S12), interface_id=env["interface_id"],
                   interface_version=env["interface_version"], producer=env["producer"], consumer=env["consumer"],
                   **identity)
    return subject, dict(status="READY_OFFLINE", activation_permitted=False, edge=leaf["eid"], **identity)


def NT_register(context, leaf, subject):
    """Approval and evidence records of one leaf. Witness leaves pass a placeholder subject: their
    records are never read, because the leaf stops (PB) or the group is incomplete before B:4766."""
    context["approvals"][leaf["envelope"]["approval_ref"]] = {"status": "APPROVED", "scope": dict(S12),
                                                              "subject": deepcopy(subject), "expires_at": EXPIRES12}
    for ref, value in sorted(leaf["hashes"].items()):
        context["evidence_catalog"][ref] = {"subject": deepcopy(subject), "scope": dict(S12), "class": "OFFLINE",
                                            "status": "VERIFIED", "expires_at": EXPIRES12, "sha256": value}


# ---- queue, topic and transport bodies (B:3664-3831, B:3604-3626, B:4167-4205) ----
def NT_entry(state, raw, value, ref, basis=None):
    return {"state": state, "value": value, "raw": raw, "requested": True, "reader": "unit-queue-reader",
            "observed_at": NT_OBS, "source_ref": ref, "absence_basis": deepcopy(basis)}


def NT_queue_policy(lane, helix=True):
    arn = NT_SQS[lane]
    deny = {"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "sqs:*", "Resource": arn,
            "Condition": {"Bool": {"aws:SecureTransport": "false"}}}
    allow = {"Sid": "HelixDispatchOnly", "Effect": "Allow", "Principal": {"Service": "events.amazonaws.com"},
             "Action": "sqs:SendMessage", "Resource": arn}
    if lane == "Q":
        return {"Version": "2012-10-17",
                "Statement": [dict(allow, Condition={"ArnEquals": {"aws:SourceArn": NT_DSP}}), deny]}
    if lane == "TD":
        deny["Condition"]["Bool"]["aws:PrincipalIsAWSService"] = "false"
        if helix:
            return {"Version": "2012-10-17",
                    "Statement": [dict(allow, Condition={"ArnEquals": {"aws:SourceArn": [NT_FWD, NT_DSP]}}), deny]}
    return {"Version": "2012-10-17", "Statement": [deny]}


def NT_queue(lane, ref, helix=True):
    """sqs-queue-v2 body; every entry's source_ref is the document's evidence ref (B:3747, B:3755)."""
    visibility, retention, wait = NT_TIMERS[lane]
    a = {"VisibilityTimeout": NT_entry("VALUE_OBSERVED", str(visibility), visibility, ref),
         "MessageRetentionPeriod": NT_entry("VALUE_OBSERVED", str(retention), retention, ref),
         "ReceiveMessageWaitTimeSeconds": NT_entry("VALUE_OBSERVED", str(wait), wait, ref),
         "SqsManagedSseEnabled": NT_entry("VALUE_OBSERVED", "false", False, ref, NT_BASIS["sse"])}
    allow = ({"redrivePermission": "byQueue", "sourceQueueArns": [NT_SQS["Q"]]} if lane == "PD"
             else {"redrivePermission": "denyAll"})
    a["RedriveAllowPolicy"] = NT_entry("VALUE_OBSERVED", json.dumps(allow), allow, ref)
    if lane == "Q":
        redrive = {"deadLetterTargetArn": NT_SQS["PD"], "maxReceiveCount": 5}
        a["RedrivePolicy"] = NT_entry("VALUE_OBSERVED", json.dumps(redrive), redrive, ref)
    else:
        a["RedrivePolicy"] = NT_entry("ABSENCE_CONFIRMED", None, None, ref, NT_BASIS["rdp"])
    return {"queue_arn": NT_SQS[lane], "queue_url": "https://sqs.ca-central-1.amazonaws.com/" + NT_ACCT + "/" + NT_QNAME[lane],
            "kms_key_arn": NT_OPSKEY, "policy": NT_queue_policy(lane, helix), "reader": "unit-queue-reader",
            "reader_generation": 7, "requested_attribute_names": list(NT_SQS_ATTRS),
            "attributes": {k: a[k] for k in NT_SQS_ATTRS}}


def NT_set_timer(queue, name, value):
    queue["attributes"][name]["raw"], queue["attributes"][name]["value"] = str(value), value


def NT_topic(arn, sources):
    """Non-primary sns-topic-v1 body exactly as _topic_contract(body, scope, False, sources) expects."""
    statements = []
    if sources:
        statements.append({"Sid": "HelixDispatchOnly", "Effect": "Allow",
                           "Principal": {"Service": "cloudwatch.amazonaws.com"}, "Action": "sns:Publish",
                           "Resource": arn, "Condition": {"ArnEquals": {"aws:SourceArn": list(sources)},
                                                          "StringEquals": {"aws:SourceAccount": NT_ACCT}}})
    statements.append({"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "sns:*",
                       "Resource": arn, "Condition": {"Bool": {"aws:SecureTransport": "false",
                                                               "aws:PrincipalIsAWSService": "false"}}})
    return {"topic_arn": arn, "kms_key_arn": NT_OPSKEY, "policy": {"Version": "2012-10-17", "Statement": statements},
            "subscriptions": [], "publishers": sorted(sources)}


def NT_target(ident, arn, role):
    return {ident: {"id": ident, "arn": arn, "role_arn": role, "dead_letter_arn": NT_SQS["TD"],
                    "retry_policy": {"maximum_event_age_in_seconds": 86400, "maximum_retry_attempts": 185},
                    "input": None, "input_path": None, "input_transformer": None}}


def NT_transport():
    """helix-transport-inventory-v2 body: the synthetic HX-07 baseline (not an independent-authority proof)."""
    return {"bus_rule_arns": [NT_DSP],
            "rule_targets_by_arn": {NT_FWD: NT_target("helix-bus", NT_BUS, NT_ROLE),
                                    NT_DSP: NT_target("helix-queue", NT_SQS["Q"], None)},
            "queue_consumers_by_arn": {NT_SQS["Q"]: [NT_UUID], NT_SQS["PD"]: [], NT_SQS["TD"]: []},
            "sns_subscriptions_by_topic_arn": {NT_FAULT: []},
            "redrive_sources_by_queue_arn": {NT_SQS["Q"]: [], NT_SQS["PD"]: [NT_SQS["Q"]], NT_SQS["TD"]: []},
            "pipe_sources_by_arn": {}, "archive_replay_authorized": False,
            "rule_managed_by": {NT_DSP: {"state": "ABSENCE_CONFIRMED", "value": None,
                                         "absence_basis": deepcopy(NT_BASIS["mgd"])}},
            "listing_complete": {n: True for n in NT_LISTINGS},
            "reader": "unit-transport-reader", "reader_generation": 11}


def NT_pb(reason):
    return {"status": "BLOCKED", "activation_permitted": False, "reason": reason}


# ---- E138 (TD) public fixture ----
NT_P138 = {"event_bus_arn": NT_BUS, "transport_dlq_arn": NT_SQS["TD"], "failure_topic_arn": NT_FAULT,
           "ops_key_arn": NT_OPSKEY}
NT_E138_REFS = {"archive": "EV-E138-ARC", "bus": "EV-E138-BUS", "dlq": "EV-E138-DLQ", "fault": "EV-E138-FLT",
                "transport": "EV-E138-TRN"}
NT_E138_KINDS = {"archive": "event-archive-v1", "bus": "event-bus-v1", "dlq": "sqs-queue-v2", "fault": "sns-topic-v1",
                 "transport": "helix-transport-inventory-v2"}


def NT_e138_bodies():
    return {"archive": {"archive_arn": NT_ARCHIVE, "source_bus_arn": NT_BUS, "kms_key_arn": NT_OPSKEY,
                        "retention_days": 30, "event_pattern": {"source": ["aws.cloudwatch"]}, "state": "ENABLED"},
            "bus": {"event_bus_arn": NT_BUS, "kms_key_arn": NT_OPSKEY, "policy": {"Version": "2012-10-17", "Statement": []},
                    "archive_arns": [NT_ARCHIVE], "rule_arns": [NT_DSP]},
            "dlq": NT_queue("TD", "EV-E138-DLQ"),
            "fault": NT_topic(NT_FAULT, NT_FAULT_SOURCES),
            "transport": NT_transport()}


def NT_e138(world, edit=None):
    bodies = NT_e138_bodies()
    if edit is not None:
        edit(bodies)
    payload = deepcopy(NT_P138)
    details = dict(payload, archive_document="archive", bus_document="bus", failure_topic_document="fault",
                   transport_dlq_document="dlq", transport_inventory_document="transport")
    info, doc_hashes = NT_info("E138", world, bodies, NT_E138_REFS, NT_E138_KINDS, {k: "ops-automation" for k in bodies})
    snapshot = {"operations_helix_transport_candidate": {"transport_ref": payload}}
    return NT_leaf("E138", world["selection"], payload, snapshot, details, payload, more=doc_hashes,
                   extra=("transport_readback", info))


def NT_bind(world, eid, leaf, cfg, observation_edge, context_edit=None, docs=None):
    """bind_edge keyword arguments for one dependent leaf (records of the leaf are registered as placeholders)."""
    def hook(context):
        NT_register(context, leaf, {"edge_id": eid})
        if context_edit is not None:
            context_edit(context)
    observation, raw, anchor = NT_seal(world, cfg, hook)
    if observation_edge != world["edge"]:
        observation = NT_other_edge(world, observation, observation_edge)
    return dict(consumer_phase=NT_ROWS[eid][3], expected_scope=dict(S12), context_bytes=raw, context_digest=anchor,
                now=N12, producer_snapshot_bytes=leaf["snapshot_bytes"], profile_observation=observation,
                dependency_observation=leaf["docs"] if docs is None else docs)


# ---- HX-04 public: absence-basis record mutation and observability:base bundle ----
def NT_drop_verifier(ref):
    def edit(context):
        del context["evidence_catalog"][ref]["verifier"]
    return edit


NT_BUNDLE_ACTIVE = ("E033", "E034", "E136", "E138", "E140")


def NT_bundle(world, leaf, context_edit=None):
    """observability:base bundle: E138 is real; E033/E034/E136/E140 are placeholder inputs that stop as PB
    inside their own leaf without raising; E035 is the cross-root prerequisite of E138 (B:5086-5097)."""
    def hook(context):
        NT_register(context, leaf, {"edge_id": "E138"})
        if context_edit is not None:
            context_edit(context)
    review, raw, anchor = NT_seal(world, NT_HELIX_CFG, hook)
    e035 = {"envelope_bytes": b"{}", "producer_snapshot_bytes": b"{}", "dependency_observation": {},
            "profile_observation": NT_other_edge(world, review, "E101")}
    envelopes = {eid: b"{}" for eid in NT_BUNDLE_ACTIVE}
    snapshots = {eid: b"{}" for eid in NT_BUNDLE_ACTIVE}
    dependency = {eid: {} for eid in NT_BUNDLE_ACTIVE}
    envelopes["E138"], snapshots["E138"] = leaf["envelope_bytes"], leaf["snapshot_bytes"]
    dependency["E138"] = dict(leaf["docs"], prerequisites={"E035": e035})
    section = {"security_observations": {}, "delivery_observations": {}, "egress_vault_observations": {},
               "dependency_observations": dependency, "profile_observation": review, "envelopes": envelopes,
               "producer_snapshots": snapshots}
    return {"context_bytes": raw, "context_digest": anchor, "consumer_commit": C12, "consumer_tree": T12,
            "roots": {"observability": section}}


# ---- E139 (Q, PD) public fixture ----
NT_FN = "arn:aws:lambda:" + NT_REG + "function:unitpf-dev-lambda-helix"
NT_FN_ROLE = "arn:aws:iam::" + NT_ACCT + ":role/unitpf-dev-role-lambda-helix"
NT_FN_LOG = "arn:aws:logs:" + NT_REG + "log-group:/aws/lambda/unitpf-dev-lambda-helix"
NT_DEDUPE = "arn:aws:dynamodb:" + NT_REG + "table/unitpf-dev-dynamodb-helix"
NT_P139 = {"events_queue_arn": NT_SQS["Q"], "processing_dlq_arn": NT_SQS["PD"], "queue_kms_key_arn": NT_OPSKEY,
           "function_arn": NT_FN, "dedupe_table_arn": NT_DEDUPE}
NT_E139_DOCS = {  # document key: (details field, kind, owner, evidence ref)
    "dispatch": ("dispatch_rule_document", "helix-rule-v1", "ops-automation", "EV-E139-DSP"),
    "dlq": ("processing_dlq_document", "sqs-queue-v2", "observability", "EV-E139-PD"),
    "forward": ("forward_rule_document", "helix-rule-v1", "ops-automation", "EV-E139-FWD"),
    "function": ("function_document", "helix-function-v1", "observability", "EV-E139-FN"),
    "logs": ("log_group_document", "logs-group-v1", "observability", "EV-E139-LOG"),
    "mapping": ("mapping_document", "helix-mapping-v1", "observability", "EV-E139-MAP"),
    "mutation": ("mutation_secret_document", "helix-secret-metadata-v1", "observability", "EV-E139-MUT"),
    "queue": ("events_queue_document", "sqs-queue-v2", "observability", "EV-E139-Q"),
    "readback": ("readback_secret_document", "helix-secret-metadata-v1", "observability", "EV-E139-RDB"),
    "role": ("forwarder_role_document", "iam-effective-v1", "observability", "EV-E139-ROLE"),
    "table": ("table_document", "dynamodb-table-v1", "observability", "EV-E139-TBL"),
    "transport": ("transport_inventory_document", "helix-transport-inventory-v2", "ops-automation", "EV-E139-TRN")}
NT_E139_RECEIPTS = {"EV-E139-MUTR": "f1" * 32, "EV-E139-RDBR": "f2" * 32}   # secret permission receipts (B:4354-4355)


def NT_pattern():
    """_helix_pattern(scope, [primary composite]) (B:4128-4133)."""
    return {"source": ["aws.cloudwatch"], "detail-type": ["CloudWatch Alarm State Change"], "account": [NT_ACCT],
            "region": ["ca-central-1"], "resources": [NT_ALARM + NT_SIGNAL["name"] + "-composite"],
            "detail": {"state": {"value": ["ALARM", "OK", "INSUFFICIENT_DATA"]}}}


def NT_secret(lane, receipt):
    return {"secret_arn": "arn:aws:secretsmanager:" + NT_REG + "secret:unitpf-dev-helix-" + lane, "key_arn": NT_OPSKEY,
            "owner_identity_sha256": "a3" * 32, "current_version_id": "v-" + lane, "version_stages": ["AWSCURRENT"],
            "credential_purpose": lane, "tenant_identity_sha256": "a4" * 32, "permission_receipt_sha256": receipt}


def NT_e139_bodies():
    transport = NT_transport()
    return {
        "dispatch": {"rule_arn": NT_DSP, "event_bus_arn": NT_BUS, "state": "DISABLED", "event_pattern": NT_pattern(),
                     "targets": deepcopy(transport["rule_targets_by_arn"][NT_DSP])},
        "dlq": NT_queue("PD", "EV-E139-PD"),
        "forward": {"rule_arn": NT_FWD, "event_bus_arn": "arn:aws:events:" + NT_REG + "event-bus/default",
                    "state": "DISABLED", "event_pattern": NT_pattern(),
                    "targets": deepcopy(transport["rule_targets_by_arn"][NT_FWD])},
        "function": {"function_arn": NT_FN, "execution_role_arn": NT_FN_ROLE, "log_group_arn": NT_FN_LOG,
                     "vpc_id": "vpc-0a0b0c0d", "subnet_ids": ["subnet-0000000a"], "security_group_ids": ["sg-0000000f"],
                     "runtime": "python3.13", "architecture": "arm64", "timeout": 30,
                     "artifact_bucket": "unitpf-dev-artifacts", "artifact_key": "helix/adapter.zip",
                     "artifact_version": "v1", "artifact_sha256": "a1" * 32, "environment_config_sha256": "a2" * 32},
        "logs": {"log_group_arn": NT_FN_LOG, "kms_key_arn": NT_LOGKEY, "retention_in_days": 30,
                 "log_group_class": "STANDARD", "deletion_protection_enabled": True},
        "mapping": {"uuid": NT_UUID, "event_source_arn": NT_SQS["Q"], "function_arn": NT_FN, "state": "Disabled",
                    "batch_size": 10, "maximum_batching_window_in_seconds": 5,
                    "function_response_types": ["ReportBatchItemFailures"], "maximum_concurrency": 2},
        "mutation": NT_secret("mutation", NT_E139_RECEIPTS["EV-E139-MUTR"]),
        "queue": NT_queue("Q", "EV-E139-Q"),
        "readback": NT_secret("readback", NT_E139_RECEIPTS["EV-E139-RDBR"]),
        "role": {"role_arn": NT_FN_ROLE, "role_id": "AROAUNITHELIX0001", "trust": {}, "inline_policies": [],
                 "attached_policies": [], "boundary_arn": None, "boundary_version": None, "boundary_document": None,
                 "effective_allowance_receipts": ["receipt-helix-role"]},
        "table": {"table_arn": NT_DEDUPE, "table_name": "unitpf-dev-dynamodb-helix",
                  "key_schema": [{"AttributeName": "event_id", "KeyType": "HASH"}], "billing_mode": "PAY_PER_REQUEST",
                  "sse_type": "KMS", "kms_key_arn": NT_OPSKEY, "sse_status": "ENABLED", "pitr_enabled": True,
                  "pitr_days": 35, "deletion_protection_enabled": True, "ttl_enabled": True, "ttl_attribute": "expires_at"},
        "transport": transport}


def NT_e139(world, edit=None):
    bodies = NT_e139_bodies()
    if edit is not None:
        edit(bodies)
    payload = deepcopy(NT_P139)
    details = dict(payload, **{field: key for key, (field, _, _, _) in NT_E139_DOCS.items()})
    info, doc_hashes = NT_info("E139", world, bodies, {k: v[3] for k, v in NT_E139_DOCS.items()},
                               {k: v[1] for k, v in NT_E139_DOCS.items()}, {k: v[2] for k, v in NT_E139_DOCS.items()})
    snapshot = {"helix_queue_reference_candidate": {"queue_ref": payload}}
    return NT_leaf("E139", world["selection"], payload, snapshot, details, payload,
                   more=dict(doc_hashes, **NT_E139_RECEIPTS), extra=("transport_readback", info))


# ---- E035 key-consumer proof fixture (_notification_keys B:3901-4092) ----
NT_E035_KINDS = {"archive": "event-archive-v1", "bus": "event-bus-v1", "dlq": "sqs-queue-v2", "grants": "kms-grants-v1",
                 "key": "kms-key-v1", "perm-archive": "iam-effective-v1", "perm-bus": "iam-effective-v1",
                 "perm-dlq": "iam-effective-v1", "perm-topic": "iam-effective-v1", "policy": "kms-policy-v1",
                 "spare": "kms-key-v1", "topic": "sns-topic-v1"}
NT_E035_OWNERS = {k: ("kms" if k in ("grants", "key", "policy", "spare") else "ops-automation") for k in NT_E035_KINDS}
NT_E035_REFS = {k: "EV-E035-" + k.upper() for k in NT_E035_KINDS}


def NT_bus_statements():
    """_notification_bus_statements(bus) (B:3593-3601), in its own order."""
    principal = {"Service": "events.amazonaws.com"}
    return [{"Sid": "B11BNotificationBusCrypto", "Effect": "Allow", "Principal": dict(principal),
             "Action": ["kms:GenerateDataKey", "kms:Decrypt"], "Resource": "*",
             "Condition": {"StringEquals": {"kms:EncryptionContext:aws:events:event-bus:arn": NT_BUS,
                                            "aws:SourceArn": NT_BUS}}},
            {"Sid": "B11BNotificationArchiveCrypto", "Effect": "Allow", "Principal": dict(principal),
             "Action": ["kms:GenerateDataKey", "kms:Decrypt", "kms:ReEncrypt*"], "Resource": "*",
             "Condition": {"StringEquals": {"kms:EncryptionContext:aws:events:event-bus:arn": NT_BUS}}},
            {"Sid": "B11BNotificationBusDescribe", "Effect": "Allow", "Principal": dict(principal),
             "Action": ["kms:DescribeKey"], "Resource": "*"}]


def NT_kms_policy(base_sid="EnableRootAccess"):
    base = {"Version": "2012-10-17", "Statement": [{"Sid": base_sid, "Effect": "Allow",
                                                    "Principal": {"AWS": "arn:aws:iam::" + NT_ACCT + ":root"},
                                                    "Action": "kms:*", "Resource": "*"}]}
    full = dict(base, Statement=base["Statement"] + NT_bus_statements())
    return {"key_arn": NT_OPSKEY, "base_policy": base, "expected_policy": deepcopy(full), "actual_policy": deepcopy(full),
            "statement_digests": sorted(_canon(s) for s in NT_bus_statements())}


def NT_permission(name):
    return {"role_arn": "arn:aws:iam::" + NT_ACCT + ":role/unitpf-dev-role-" + name, "role_id": "AROAUNIT" + name.upper(),
            "trust": {}, "inline_policies": [], "attached_policies": [], "boundary_arn": None, "boundary_version": None,
            "boundary_document": None, "effective_allowance_receipts": ["receipt-" + name]}


def NT_e035_bodies():
    return {"archive": {"archive_arn": NT_ARCHIVE, "source_bus_arn": NT_BUS, "kms_key_arn": NT_OPSKEY,
                        "retention_days": 30, "event_pattern": {"source": ["aws.cloudwatch"]}, "state": "ENABLED"},
            "bus": {"event_bus_arn": NT_BUS, "kms_key_arn": NT_OPSKEY, "policy": {"Version": "2012-10-17", "Statement": []},
                    "archive_arns": [NT_ARCHIVE], "rule_arns": []},
            "dlq": NT_queue("TD", "EV-E035-DLQ", helix=False),
            "grants": {"key_arn": NT_OPSKEY, "grants": []},
            "key": dict(NT_KEYS["ops"], key_manager="CUSTOMER", key_state="Enabled", key_spec="SYMMETRIC_DEFAULT",
                        key_usage="ENCRYPT_DECRYPT", enabled=True, rotation_enabled=True),
            "perm-archive": NT_permission("archive"), "perm-bus": NT_permission("bus"),
            "perm-dlq": NT_permission("dlq"), "perm-topic": NT_permission("topic"),
            "policy": NT_kms_policy(),
            "topic": NT_topic(NT_FAULT, [])}


def NT_e035_bindings():
    def item(arn, resource, permission):
        return {"resource_arn": arn, "key_domain": "ops", "key_arn": NT_OPSKEY, "resource_document": resource,
                "policy_document": "policy", "key_metadata_document": "key", "permission_document": permission,
                "grants_document": "grants"}
    return {"ops.event-archive": item(NT_ARCHIVE, "archive", "perm-archive"),
            "ops.event-bus": item(NT_BUS, "bus", "perm-bus"),
            "ops.notification-topic": item(NT_FAULT, "topic", "perm-topic"),
            "ops.transport-dlq": item(NT_SQS["TD"], "dlq", "perm-dlq")}


def NT_e035(world, edit=None, info_edit=None, owners=None):
    bodies, bindings = NT_e035_bodies(), NT_e035_bindings()
    if edit is not None:
        edit(bodies, bindings)
    payload = {"keys": deepcopy(NT_KEYS)}
    producer = _canon({"source_commit": C12, "source_tree": T12, "state_identity": NT_STATE("kms"),
                       "payload_sha256": _canon(payload)})
    info, doc_hashes = NT_info("E035", world, bodies, NT_E035_REFS, NT_E035_KINDS, owners or NT_E035_OWNERS,
                               producer_generation_sha256=producer, consumer_state_identity=NT_STATE("ops-automation"),
                               source_inventory_sha256=_canon(world["inventory"]["roots"]["ops-automation"]),
                               bindings=bindings)
    if info_edit is not None:
        info_edit(info)
    snapshot = {"candidate_interfaces": {"produced": {"key-ref": {"value": payload, "status": "PRODUCER_WIRED"}}}}
    return NT_leaf("E035", world["selection"], payload, snapshot, payload, payload, more=doc_hashes,
                   extra=("key_consumer_readback", info))


# ---- DEP-18 E067 READY fixture (ops-automation:dispatch) ----
NT_SM = "arn:aws:states:" + NT_REG + "stateMachine:unitpf-dev-sfn-approval-readback"
NT_TABLES = {"ops-" + k: "arn:aws:dynamodb:" + NT_REG + "table/unitpf-dev-dynamodb-ops-" + k
             for k in ("findings", "operations", "analysis", "idempotency")}


def NT_e065(world):
    payload = {"log_group_arns": [NT_LOG], "notification_routes": [], "alarm_topic_arn": None}
    details = {"notification_routes": [], "log_group_arns": [NT_LOG], "alarm_topic_arn": None, "topic_key_arn": None,
               "configuration_sha256": "e5" * 32}
    return NT_leaf("E065", world["selection"], payload, {"telemetry_reference_candidate": {"telemetry_ref": payload}},
                   details, payload, more={"EV-E065-CFG": "e5" * 32})


def NT_e136(world):
    payload = {"log_group_arns": [NT_LOG]}
    details = {"owner_root": "platform", "resource_configuration_sha256": "e6" * 32, "log_group_arn": NT_LOG}
    return NT_leaf("E136", world["selection"], payload, {"platform": {"log_group_arn": NT_LOG + ":*"}}, details,
                   payload, more={"EV-E136-RES": "e6" * 32})


def NT_e066(world):
    payload = {"event_bus_arn": NT_BUS, "state_machine_arns": [NT_SM], "tables": dict(NT_TABLES)}
    snapshot = {"operations_reference_candidate": {"operations_ref": {
        "event_bus_arn": NT_BUS, "state_machine_arns": {"approval_readback": NT_SM}, "tables": dict(NT_TABLES)}}}
    return NT_leaf("E066", world["selection"], payload, snapshot, payload, payload)


def NT_e067_details():
    name = NT_SIGNAL["name"]
    suppressor = {"arn": NT_SIGNAL["suppressor_arn"], "name": "unitpf-dev-suppressor", "owner_receipt_sha256": "e7" * 32}
    metric = {k: deepcopy(NT_SIGNAL[k]) for k in ("name", "namespace", "metric_name", "dimensions", "threshold")}
    metric.update(arn=NT_ALARM + name, period=60, evaluation_periods=3, comparison_operator="GreaterThanThreshold",
                  statistic="Sum", treat_missing_data="missing", actions_enabled=False)
    composite = {"name": name + "-composite", "arn": NT_ALARM + name + "-composite",
                 "alarm_rule": "ALARM(" + NT_ALARM + name + ")", "actions_enabled": False, "alarm_actions": [],
                 "ok_actions": [], "insufficient_data_actions": [], "actions_suppressor": suppressor["arn"],
                 "actions_suppressor_wait_period": 60, "actions_suppressor_extension_period": 60}
    return {"signal_id": "cloudwatch.composite.primary", "metric_alarm": metric, "composite_alarm": composite,
            "suppressor_alarm": suppressor, "configuration_sha256": NT_SIGNAL["configuration_sha256"],
            "notification_routes": [], "expected_sns_topic_arn": None}


def NT_e067(world, edit=None):
    details = NT_e067_details()
    if edit is not None:
        edit(details)
    payload = {"signal_ids": ["cloudwatch.composite.primary"],
               "composite_alarm_arns": [NT_ALARM + NT_SIGNAL["name"] + "-composite"]}
    return NT_leaf("E067", world["selection"], payload, {"signal_reference_candidate": {"signal_ref": payload}},
                   details, payload, more={"EV-E067-CFG": NT_SIGNAL["configuration_sha256"], "EV-E067-SUP": "e7" * 32})


def NT_dep18(world, edit67=None, prerequisites=True):
    """bind_root arguments for ops-automation:dispatch and the independent READY results of E066/E067."""
    l65, l66, l67, l136 = NT_e065(world), NT_e066(world), NT_e067(world, edit67), NT_e136(world)
    pbh, anchors = NT_pbh(world), NT_anchors(world)
    s65, _ = NT_subject(l65, pbh, anchors, [l136])
    s136, _ = NT_subject(l136, pbh, anchors)
    s66, r66 = NT_subject(l66, pbh)
    s67, r67 = NT_subject(l67, pbh, anchors, [l65, l66, l136])

    def hook(context):
        for leaf, subject in ((l65, s65), (l66, s66), (l67, s67), (l136, s136)):
            NT_register(context, leaf, subject)
    po100, raw, anchor = NT_seal(world, NT_OPS_CFG, hook)
    po101 = NT_other_edge(world, po100, "E101")
    docs67 = dict(l67["docs"])
    if prerequisites:
        docs67["prerequisites"] = {
            eid: {"envelope_bytes": leaf["envelope_bytes"], "producer_snapshot_bytes": leaf["snapshot_bytes"],
                  "dependency_observation": leaf["docs"], "profile_observation": po100}
            for eid, leaf in (("E065", l65), ("E136", l136))}
    envelopes = {"E066": l66["envelope_bytes"], "E067": l67["envelope_bytes"]}
    kwargs = dict(context_bytes=raw, context_digest=anchor, now=N12,
                  producer_snapshots={"E066": l66["snapshot_bytes"], "E067": l67["snapshot_bytes"]},
                  profile_observation=po101, dependency_observations={"E066": l66["docs"], "E067": docs67})
    return envelopes, kwargs, {"E066": r66, "E067": r67}


# ---- Batch 12A part 2 leaf kit (LF_, synthetic, non-operational; values from part 2 §1-§2) ----
LF_LINEAGE = {
    "storage": "22222222-2222-4222-8222-222222222201", "security-baseline": "22222222-2222-4222-8222-222222222202",
    "external-services": "22222222-2222-4222-8222-222222222203",
    "network-protection": "22222222-2222-4222-8222-222222222204",
    "vault-config": "22222222-2222-4222-8222-222222222205", "edge": "22222222-2222-4222-8222-222222222206",
    "network": "22222222-2222-4222-8222-222222222207", "platform": "22222222-2222-4222-8222-222222222208",
    "database": "22222222-2222-4222-8222-222222222209", "data-streaming": "22222222-2222-4222-8222-22222222220a",
    "data-warehouse": "22222222-2222-4222-8222-22222222220b", "kms": "22222222-2222-4222-8222-22222222220c",
    "artifactory": "22222222-2222-4222-8222-22222222220d", "registry": "22222222-2222-4222-8222-22222222220e",
    "observability": "22222222-2222-4222-8222-22222222220f", "ops-automation": "22222222-2222-4222-8222-222222222210",
    "api": "22222222-2222-4222-8222-222222222211", "serverless-api": "22222222-2222-4222-8222-222222222212"}
LF_ACCT = S12["account_id"]
LF_KEY = {d: "arn:aws:kms:ca-central-1:" + LF_ACCT + ":key/11111111-1111-4111-8111-11111111110" + str(i)
          for i, d in enumerate(("logs", "data", "ops", "security", "backup", "eks-secrets"), 1)}
LF_LOGS_KEY = LF_KEY["logs"]
LF_C2, LF_T2 = "c2" * 20, "d2" * 20     # second reviewed commit/tree pair (DEP-02 generation)


def LF_pb(reason):
    """PB(x) of part 2 §0 (_profile_blocked shape, B:1090), built independently."""
    return {"status": "BLOCKED", "activation_permitted": False, "reason": reason}


def LF_STATE(root):
    return {"root": root, "backend_kind": "LOCAL", "state_key": "terraform.tfstate", "lineage": LF_LINEAGE[root],
            "serial": 7, "scope": dict(S12),
            "backend_identity": "local:/fixture/infra/services/dev/ca-central-1/%s/terraform.tfstate" % root}


def LF_env(eid, interface_id, version, producer_phase, consumer_phase, payload, selection, evs, commit=C12, tree=T12):
    """Strict v2 leaf envelope (part 2 §1.2)."""
    root = producer_phase.split(":")[0]
    return {"schema_version": 2, "interface_id": interface_id, "interface_version": version,
            "producer": {"root": root, "phase": producer_phase},
            "consumer": {"root": consumer_phase.split(":")[0], "phase": consumer_phase},
            "source_commit": commit, "source_tree": tree, "deployment_scope": dict(S12), "resource_scope": dict(S12),
            "state_identity": LF_STATE(root), "selection_payload_sha256": _canon(selection),
            "issued_at": ISSUED12, "expires_at": EXPIRES12, "approval_ref": "AP-" + eid, "evidence_refs": sorted(evs),
            "readiness": {"state": "READY", "open_gates": []}, "evidence_class": "OFFLINE",
            "payload": deepcopy(payload), "payload_sha256": _canon(payload)}


def LF_world(selection, roots, phases, edge, extra_edges=(), flags=None, capabilities=None, selection_flags=None):
    """P1 profile world: _p1 base, then each root appended; selected_phases extended in the given order."""
    profile = _p1(selection)
    for root in roots:
        _with_root(profile, root)
    profile["selected_phases"].extend(phases)
    profile["flags"].update(flags or {})
    profile["capabilities"].update(capabilities or {})
    world = _profile_world(selection, profile, None, edge, extra_edges)
    world["context"]["gate_status"] = dict(LFG_GATES)
    for root in LF_LINEAGE:
        world["context"]["state_registry"][root] = LF_STATE(root)
    return world


def LF_pbh(world):
    return _canon(_profile_subject(world, _encode(world["profile"])))


def LF_seal(world, hook=None):
    """(profile_observation for world['edge'], context_bytes, context_digest)."""
    kwargs, _ = _profile_kwargs(world, context_hook=hook)
    return {k: kwargs[k] for k in LFG_PO_KEYS}, kwargs["context_bytes"], kwargs["context_digest"]


def LF_po_edge(world, observation, edge):
    return dict(observation, edge_id=edge, envelope_bytes=_encode(world["envelopes"][edge]))


def LF_register(context, approval_ref, hashes, subject):
    context["approvals"][approval_ref] = {"status": "APPROVED", "scope": dict(S12), "subject": deepcopy(subject),
                                          "expires_at": EXPIRES12}
    for ref, value in sorted(hashes.items()):
        context["evidence_catalog"][ref] = {"subject": deepcopy(subject), "scope": dict(S12), "class": "OFFLINE",
                                            "status": "VERIFIED", "expires_at": EXPIRES12, "sha256": value}


# storage edges: literal copy of B.STORAGE_EDGES (B:87-98); never read back from the module.
LF_STORAGE_ROWS = {
    "E107": ("storage-ref", "storage:base", "security-baseline:storage-bound", "storage_reference_candidate",
             "security_storage_reference"),
    "E108": ("audit-delivery-ref", "storage:base", "security-baseline:storage-bound",
             "audit_delivery_reference_candidate", "audit_storage_reference"),
    "E109": ("storage-ref", "storage:base", "backup:storage-bound", "storage_reference_candidate",
             "backup_storage_reference"),
    "E110": ("storage-ref", "storage:base", "data-streaming:storage-bound", "storage_reference_candidate",
             "streaming_storage_reference"),
    "E111": ("storage-ref", "storage:base", "data-warehouse:storage-bound", "storage_reference_candidate",
             "warehouse_storage_reference")}
LF_TRAIL_ARN = "arn:aws:cloudtrail:ca-central-1:" + LF_ACCT + ":trail/unitpf-dev-audit-trail"


def LF_payload107():
    return LFG_storage_ref()


def LF_payload108():
    return {"schema_version": 1, "status": "BLOCKED", "scope": dict(S12), "activation_permitted": False,
            "audit": {"bucket_name": "unitpf-dev-s3-audit", "bucket_arn": "arn:aws:s3:::unitpf-dev-s3-audit",
                      "encryption": "kms", "kms_key_arn": LF_LOGS_KEY, "object_lock": None,
                      "trail_arns": [LF_TRAIL_ARN], "config_source_arns": [], "s3_key_prefix": "",
                      "config_destination_compatible": True}}


def LF_storage_leaf(eid, payload, selection, pbh, commit=C12, tree=T12):
    """Envelope, snapshot, approval subject and independent READY result (B:1931-1941)."""
    name, producer, phase, output, variable = LF_STORAGE_ROWS[eid]
    snapshot = {output: deepcopy(payload)}
    snap = _encode(snapshot)
    hashes = {"EV-%s-1" % eid: _sha(snap)}
    envelope = LF_env(eid, name, 1, producer, phase, payload, selection, hashes, commit, tree)
    value = deepcopy(payload) if name == "audit-delivery-ref" else {
        k: deepcopy(payload[k]) for k in ("schema_version", "status", "scope", "buckets", "kms_domain_by_purpose")}
    identity = {"source_commit": commit, "source_tree": tree, "payload_sha256": _canon(payload),
                "state_identity": LF_STATE("storage"), "selection_payload_sha256": _canon(selection),
                "profile_binding_sha256": pbh, "consumer_commit": C12, "consumer_tree": T12,
                "input_name": variable, "input_sha256": _canon(value)}
    subject = dict(kind="storage-input-offline-v1", edge_id=eid, interface_id=name, interface_version=1,
                   producer=envelope["producer"], consumer=envelope["consumer"], scope=dict(S12),
                   snapshot_raw_sha256=_sha(snap), **identity)
    expected = dict(status="READY_OFFLINE", activation_permitted=False, edge=eid, payload=deepcopy(payload),
                    input_value=value, **identity)
    return {"eid": eid, "envelope": envelope, "env_bytes": _encode(envelope), "snap_bytes": snap, "hashes": hashes,
            "subject": subject, "expected": expected, "phase": phase}


def LF_storage_fixture(leaves, world, generation=False):
    """Register each storage leaf's records in one sealed context; returns (po, raw, anchor)."""
    def hook(context):
        for leaf in leaves:
            LF_register(context, leaf["envelope"]["approval_ref"], leaf["hashes"], leaf["subject"])
        if generation:
            context["reviewed_commits"].append(LF_C2)
            context["reviewed_commit_trees"][LF_C2] = LF_T2
    return LF_seal(world, hook)


LF_PAIR_PHASES = ["security-baseline:selection-bound", "storage:base", "security-baseline:storage-bound"]
# DEP-03 consumer worlds: eid -> (profile selection edge, roots, phases appended after the _p1 base)
LF_STORAGE_WORLDS = {
    "E109": ("E105", ("storage", "backup", "security-baseline"),
             ["security-baseline:selection-bound", "storage:base", "backup:storage-bound"]),
    "E110": ("E094", ("storage", "data-streaming"),
             ["data-streaming:selection-bound", "storage:base", "data-streaming:storage-bound"]),
    "E111": ("E095", ("storage", "data-warehouse"),
             ["data-warehouse:selection-bound", "storage:base", "data-warehouse:storage-bound"])}


def LF_selection(**changes):
    """G12 copy with selection fields replaced: keys are 'or.siem', 'and.pagerduty', 'optional.x'."""
    g = deepcopy(G12)
    for path, value in changes.items():
        group, key = path.split(".")
        g["selection"][group][key] = value
    return g


def LF_alias_profile(context, approval_ref, evidence_ref):
    """Second approval/evidence pair for the same profile subject (part 2 DEP-04: PO105 uses separate IDs)."""
    context["approvals"][approval_ref] = deepcopy(context["approvals"]["AP-PRF-A01"])
    context["evidence_catalog"][evidence_ref] = deepcopy(context["evidence_catalog"]["EV-PRF-A01"])


# ---- DEP-04 E112 audit (current PB only) ----
LF_TRAIL = {"trail_name": "unitpf-dev-audit-trail", "trail_arn": LF_TRAIL_ARN,
            "trail_bucket_arn": "arn:aws:s3:::unitpf-dev-s3-audit", "trail_kms_key_arn": LF_LOGS_KEY,
            "region": "ca-central-1", "trail_prefix": "AWSLogs/" + LF_ACCT + "/CloudTrail/", "logging_enabled": True,
            "is_organization_trail": False}
LF_AUDIT_PHASES = ["external-services:selection-bound", "security-baseline:selection-bound", "storage:base",
                   "security-baseline:storage-bound", "security-baseline:base", "security-baseline:audit-ready",
                   "external-services:audit-bound"]


def LF_dep04(trail_edit=None):
    g = LF_selection(**{"or.siem": "sumo_logic_cloud_siem"})
    world = LF_world(g, ("external-services", "security-baseline", "storage"), LF_AUDIT_PHASES, "E097", ("E105",))
    pbh = LF_pbh(world)
    l107 = LF_storage_leaf("E107", LF_payload107(), g, pbh)
    l108 = LF_storage_leaf("E108", LF_payload108(), g, pbh)
    trail = deepcopy(LF_TRAIL)
    if trail_edit is not None:
        trail_edit(trail)
    payload = {"schema_version": 1, "status": "BLOCKED", "activation_permitted": False, "scope": dict(S12),
               "trail": trail}
    snap = _encode({"audit_service_reference_candidate": payload})
    envelope = LF_env("E112", "audit-ref", 1, "security-baseline:audit-ready", "external-services:audit-bound",
                      payload, g, {"EV-E112-1": _sha(snap)})

    def hook(context):
        for leaf in (l107, l108):
            LF_register(context, leaf["envelope"]["approval_ref"], leaf["hashes"], leaf["subject"])
        LF_alias_profile(context, "AP-PRF-105", "EV-PRF-105")
    po097, raw, anchor = LF_seal(world, hook)
    po105 = dict(LF_po_edge(world, po097, "E105"), profile_approval_ref="AP-PRF-105",
                 profile_evidence_refs=["EV-PRF-105"])
    security = {"storage_envelopes": {"E107": l107["env_bytes"], "E108": l108["env_bytes"]},
                "storage_snapshots": {"E107": l107["snap_bytes"], "E108": l108["snap_bytes"]},
                "storage_profile_observation": po105}
    kwargs = dict(consumer_phase="external-services:audit-bound", expected_scope=dict(S12), context_bytes=raw,
                  context_digest=anchor, now=N12, producer_snapshot_bytes=snap, profile_observation=po097,
                  security_observation=security)
    return (lambda: bind_edge("E112", _encode(envelope), **kwargs)), (world, envelope, kwargs)


# ---- DEP-05 E113 Elastic Security Lake ----
LF_LAKE_ARN = "arn:aws:securitylake:ca-central-1:" + LF_ACCT + ":data-lake/default"
LF_SUB_ID = "33333333-3333-4333-8333-333333333301"
LF_EXTERNAL_ID = "unit-elastic-external-01"
LF_LAKE_PHASES = ["external-services:selection-bound", "security-baseline:selection-bound", "security-baseline:base",
                  "security-baseline:lake-ready", "external-services:lake-bound"]


def LF_subscriber():
    queue = "unitpf-dev-securitylake-elastic"
    return {"vendor": "elastic_security", "data_lake_arn": LF_LAKE_ARN, "subscriber_id": LF_SUB_ID,
            "subscriber_arn": "arn:aws:securitylake:ca-central-1:" + LF_ACCT + ":subscriber/" + LF_SUB_ID,
            "role_arn": "arn:aws:iam::" + LF_ACCT + ":role/unitpf-dev-securitylake-elastic",
            "s3_bucket_arn": "arn:aws:s3:::unitpf-dev-securitylake-subscriber", "source_names": ["CLOUD_TRAIL_MGMT"],
            "source_version": "2.0", "notification_mode": "SQS", "subscriber_status": "ACTIVE",
            "notification_endpoint": {"sqs_arn": "arn:aws:sqs:ca-central-1:" + LF_ACCT + ":" + queue,
                                      "sqs_url": "https://sqs.ca-central-1.amazonaws.com/" + LF_ACCT + "/" + queue},
            "access_type": "S3", "reader_account_id": LF_ACCT,
            "external_id_sha256": hashlib.sha256(LF_EXTERNAL_ID.encode("utf-8")).hexdigest()}


def LF_dep05(siem="elastic_security", sub_edit=None):
    g = LF_selection(**{"or.siem": siem})
    world = LF_world(g, ("external-services", "security-baseline"), LF_LAKE_PHASES, "E097")
    pbh = LF_pbh(world)
    sub = LF_subscriber()
    if sub_edit is not None:
        sub_edit(sub)
    lake = {"data_lake_arn": LF_LAKE_ARN,
            "organization_trail_arn": "arn:aws:cloudtrail:ca-central-1:" + LF_ACCT + ":trail/unitpf-org-trail",
            "native_sources": {"CLOUD_TRAIL_MGMT": {"source_name": "CLOUD_TRAIL_MGMT", "source_version": "2.0",
                                                    "accounts": [LF_ACCT], "regions": ["ca-central-1"]}},
            "subscriber": sub}
    payload = {"schema_version": 1, "status": "BLOCKED", "activation_permitted": False, "scope": dict(S12),
               "lake": lake}
    snap = _encode({"security_lake_reference_candidate": payload})
    readback = {"source_commit": C12, "source_tree": T12, "state_identity": LF_STATE("security-baseline"),
                "payload_sha256": _canon(payload), "scope": dict(S12), "data_lake_arn": LF_LAKE_ARN,
                "bucket_owner_account_id": LF_ACCT, "native_sources": deepcopy(lake["native_sources"]),
                "subscriber": deepcopy(sub),
                "organization_trail": {"trail_arn": lake["organization_trail_arn"], "is_organization_trail": True,
                                       "logging_enabled": True}}
    projection = {k: deepcopy(sub[k]) for k in ("subscriber_id", "subscriber_arn", "role_arn", "source_names")}
    projection.update(sub["notification_endpoint"])
    value = dict(projection, external_id=LF_EXTERNAL_ID, fleet_server_host_id="unit-fleet-host-01",
                 data_output_id="unit-elastic-output-01")
    b_in, b_rb = _encode({"elastic.security_lake": value}), _encode(readback)
    security = {"consumer_input_bytes": b_in, "consumer_input_raw_sha256": _sha(b_in),
                "lake_readback_bytes": b_rb, "lake_readback_raw_sha256": _sha(b_rb)}
    envelope = LF_env("E113", "security-lake-ref", 1, "security-baseline:lake-ready", "external-services:lake-bound",
                      payload, g, {"EV-E113-IN": _sha(b_in), "EV-E113-RB": _sha(b_rb)})
    identity = {"source_commit": C12, "source_tree": T12, "payload_sha256": _canon(payload),
                "state_identity": LF_STATE("security-baseline"), "selection_payload_sha256": _canon(g),
                "profile_binding_sha256": pbh, "consumer_commit": C12, "consumer_tree": T12,
                "snapshot_raw_sha256": _sha(snap), "input_name": "elastic.security_lake", "input_sha256": _canon(value),
                "consumer_input_raw_sha256": _sha(b_in), "lake_readback_raw_sha256": _sha(b_rb)}
    subject = dict(kind="security-lake-input-offline-v1", edge_id="E113", interface_id="security-lake-ref",
                   interface_version=1, producer=envelope["producer"], consumer=envelope["consumer"], scope=dict(S12),
                   **identity)
    po, raw, anchor = LF_seal(world, lambda c: LF_register(
        c, "AP-E113", {"EV-E113-IN": _sha(b_in), "EV-E113-RB": _sha(b_rb)}, subject))
    kwargs = dict(consumer_phase="external-services:lake-bound", expected_scope=dict(S12), context_bytes=raw,
                  context_digest=anchor, now=N12, producer_snapshot_bytes=snap, profile_observation=po,
                  security_observation=security)
    expected = dict(status="READY_OFFLINE", activation_permitted=False, edge="E113", payload=payload,
                    input_projection=projection, **identity)
    return (lambda: bind_edge("E113", _encode(envelope), **kwargs)), (world, envelope, kwargs), expected


# ---- DEP-06/07 delivery (B:2265-2541) ----
# literal copy of B.DELIVERY_EDGES (B:106-115): eid -> (interface_id, producer phase, consumer phase, output, input)
LF_DELIVERY_ROWS = {
    "E114": ("vendor-destination-ref", "external-services:configured", "observability:splunk-destination-bound",
             "vendor_destination_reference_candidate", "log_stream_forwarder.logs"),
    "E115": ("storage-ref", "storage:base", "observability:log-failure-bound", "storage_reference_candidate",
             "log_stream_forwarder.logs"),
    "E116": ("storage-ref", "storage:base", "external-services:metrics-failure-bound", "storage_reference_candidate",
             "newrelic.metric_stream"),
    "E117": ("vendor-destination-ref", "external-services:configured", "observability:pagerduty-destination-bound",
             "vendor_destination_reference_candidate", "event_integration_adapter.pagerduty.destination")}
LF_FAILURES = "arn:aws:s3:::unitpf-dev-s3-delivery-failures"
LF_TEN_SPL, LF_TEN_PD, LF_BPH, LF_KPH = "a5" * 32, "a6" * 32, "b1" * 32, "b2" * 32


def LF_failure_payload(route, prefix):
    payload = LF_payload107()
    payload["buckets"]["delivery-failures"] = {"bucket_name": "unitpf-dev-s3-delivery-failures",
                                               "bucket_arn": LF_FAILURES}
    payload["kms_domain_by_purpose"]["delivery-failures"] = "logs"
    payload["failure_delivery_bindings"] = {route: {
        "bucket_arn": LF_FAILURES, "kms_key_arn": LF_LOGS_KEY, "prefix": prefix,
        "role_arn": "arn:aws:iam::" + LF_ACCT + ":role/unitpf-dev-role-firehose-" + route}}
    return payload


def LF_grant(route, prefix):
    base = LF_FAILURES + "/" + prefix
    return {"purpose": route, "bucket_owner_account_id": LF_ACCT, "bucket_arn": LF_FAILURES, "encryption": "kms",
            "kms_key_arn": LF_LOGS_KEY, "versioning_enabled": True, "prefix": prefix,
            "authorized_role_arn": "arn:aws:iam::" + LF_ACCT + ":role/unitpf-dev-role-firehose-" + route,
            "principal_account_arn": "arn:aws:iam::" + LF_ACCT + ":root",
            "principal_condition": "ArnEquals:aws:PrincipalArn",
            "bucket_actions": ["s3:GetBucketLocation", "s3:ListBucket", "s3:ListBucketMultipartUploads"],
            "object_actions": ["s3:AbortMultipartUpload", "s3:GetObject", "s3:PutObject"],
            "object_resources": [base + "/error/*", base + "/failed/*"],
            "bucket_policy_sha256": LF_BPH, "kms_policy_sha256": LF_KPH}


def LF_delivery_leaf(eid, payload, snapshot, selection, pbh, fields, details, identity_extra, result_extra,
                     policy_hashes=False):
    """Envelope, delivery observation, approval subject and independent result (B:2383-2420)."""
    name, producer, phase, _, input_name = LF_DELIVERY_ROWS[eid]
    root = producer.split(":")[0]
    snap = _encode(snapshot)
    incoming = {"scope": dict(S12), "input_name": input_name, "fields": deepcopy(fields), "consumer_commit": C12,
                "consumer_tree": T12}
    observed = {"scope": dict(S12), "details": deepcopy(details), "source_commit": C12, "source_tree": T12,
                "state_identity": LF_STATE(root), "payload_sha256": _canon(payload)}
    b_in, b_rb = _encode(incoming), _encode(observed)
    docs = {"consumer_input_bytes": b_in, "consumer_input_raw_sha256": _sha(b_in),
            "destination_readback_bytes": b_rb, "destination_readback_raw_sha256": _sha(b_rb)}
    hashes = {"EV-%s-IN" % eid: _sha(b_in), "EV-%s-RB" % eid: _sha(b_rb)}
    if policy_hashes:
        hashes.update({"EV-%s-BPH" % eid: LF_BPH, "EV-%s-KPH" % eid: LF_KPH})
    envelope = LF_env(eid, name, 1, producer, phase, payload, selection, hashes)
    identity = {"source_commit": C12, "source_tree": T12, "state_identity": LF_STATE(root),
                "payload_sha256": _canon(payload), "selection_payload_sha256": _canon(selection),
                "snapshot_raw_sha256": _sha(snap), "input_name": input_name, "input_sha256": _canon(incoming),
                "consumer_input_raw_sha256": _sha(b_in), "destination_readback_raw_sha256": _sha(b_rb),
                "profile_binding_sha256": pbh, "consumer_commit": C12, "consumer_tree": T12}
    identity.update(identity_extra)
    subject = dict(kind="vendor-delivery-input-offline-v1", edge_id=eid, interface_id=name, interface_version=1,
                   producer=envelope["producer"], consumer=envelope["consumer"], scope=dict(S12), **identity)
    expected = dict(status="READY_OFFLINE", activation_permitted=False, edge=eid, payload=deepcopy(payload),
                    **deepcopy(result_extra), **identity)
    return {"eid": eid, "envelope": envelope, "env_bytes": _encode(envelope), "snap_bytes": snap, "docs": docs,
            "hashes": hashes, "subject": subject, "expected": expected, "phase": phase}


LF_HEC = "https://hec.unit.example:8088"
LF_SPL_SECRET = "arn:aws:secretsmanager:ca-central-1:" + LF_ACCT + ":secret:unitpf-dev/splunk-hec-token"
LF_SPL_PHASES = ["external-services:selection-bound", "external-services:configured", "storage:base",
                 "observability:selection-bound", "observability:log-failure-bound",
                 "observability:splunk-destination-bound"]


def LF_payload114():
    return {"schema_version": 1, "status": "BLOCKED", "activation_permitted": False, "scope": dict(S12),
            "vendor": "splunk", "function": "logs", "destination_kind": "splunk_hec",
            "data_contract": "splunk-hec-logs/v1", "destination_id": "unitpf_dev_logs"}


def LF_f114():
    return {"destination": "splunk", "splunk.hec_endpoint": LF_HEC, "splunk.hec_endpoint_type": "Event",
            "splunk.hec_acknowledgment_timeout": 180, "destination_secret_arn": LF_SPL_SECRET,
            "backup_bucket_arn": LF_FAILURES, "kms_key_arn": LF_LOGS_KEY}


def LF_d114():
    return {"vendor": "splunk", "function": "logs", "destination_kind": "splunk_hec",
            "tenant_identity_sha256": LF_TEN_SPL, "index_name": "unitpf_dev_logs",
            "allowed_indexes": ["unitpf_dev_logs"], "default_index": "unitpf_dev_logs", "hec_endpoint": LF_HEC,
            "hec_endpoint_type": "Event", "index_acknowledgment_enabled": True, "credential_secret_arn": LF_SPL_SECRET}


LF_FAILURE_INPUT = _canon({"destination": "splunk", "backup_bucket_arn": LF_FAILURES, "kms_key_arn": LF_LOGS_KEY})


def LF_dep06(f114_edit=None, d114_edit=None):
    g = LF_selection(**{"or.log_analytics": "splunk"})
    world = LF_world(g, ("external-services", "observability", "storage"), LF_SPL_PHASES, "E100")
    pbh = LF_pbh(world)
    f114, d114 = LF_f114(), LF_d114()
    if f114_edit is not None:
        f114_edit(f114)
    if d114_edit is not None:
        d114_edit(d114)
    p114, p115 = LF_payload114(), LF_failure_payload("logs", "logs")
    l114 = LF_delivery_leaf("E114", p114, {"vendor_destination_reference_candidate": {"splunk_logs": p114}}, g, pbh,
                            f114, d114, {"tenant_identity_sha256": LF_TEN_SPL, "failure_input_sha256": LF_FAILURE_INPUT},
                            {"input_projection": {"destination": "splunk", "index_name": "unitpf_dev_logs"}})
    l115 = LF_delivery_leaf("E115", p115, {"storage_reference_candidate": p115}, g, pbh,
                            {"backup_bucket_arn": LF_FAILURES, "kms_key_arn": LF_LOGS_KEY, "destination": "splunk"},
                            LF_grant("logs", "logs"), {"failure_purpose": "logs", "failure_input_sha256": LF_FAILURE_INPUT},
                            {"input_projection": {"backup_bucket_arn": LF_FAILURES, "kms_key_arn": LF_LOGS_KEY},
                             "failure_route": {"purpose": "logs", "prefix": "logs",
                                               "role_arn": "arn:aws:iam::" + LF_ACCT + ":role/unitpf-dev-role-firehose-logs"}},
                            policy_hashes=True)

    def hook(context):
        for leaf in (l114, l115):
            LF_register(context, leaf["envelope"]["approval_ref"], leaf["hashes"], leaf["subject"])
    po, raw, anchor = LF_seal(world, hook)
    return world, l114, l115, po, raw, anchor


def LF_delivery_edge_call(world, leaf, po, raw, anchor):
    kwargs = dict(consumer_phase=leaf["phase"], expected_scope=dict(S12), context_bytes=raw, context_digest=anchor,
                  now=N12, producer_snapshot_bytes=leaf["snap_bytes"], profile_observation=po,
                  delivery_observation=leaf["docs"])
    return (lambda: bind_edge(leaf["eid"], leaf["env_bytes"], **kwargs)), (world, kwargs)


LF_NR_PHASES = ["storage:base", "external-services:selection-bound", "external-services:metrics-failure-bound"]


def LF_dep07(region="US", f116_edit=None):
    g = LF_selection(**{"or.apm": "new_relic"})
    # _BRIDGE maps apm new_relic to observability.profile None (B:1053); the profile flag follows it.
    world = LF_world(g, ("storage", "external-services"), LF_NR_PHASES, "E097",
                     flags={"observability.profile": None})
    pbh = LF_pbh(world)
    prefix = "unitpf-dev/nr-metrics"
    payload = LF_failure_payload("nr-metrics", prefix)
    fields = {"backup_bucket_arn": LF_FAILURES, "kms_key_arn": LF_LOGS_KEY, "endpoints.newrelic_region": region}
    if f116_edit is not None:
        f116_edit(fields)
    leaf = LF_delivery_leaf("E116", payload, {"storage_reference_candidate": payload}, g, pbh, fields,
                            LF_grant("nr-metrics", prefix), {"failure_purpose": "nr-metrics"},
                            {"input_projection": {"backup_bucket_arn": LF_FAILURES, "kms_key_arn": LF_LOGS_KEY},
                             "failure_route": {"purpose": "nr-metrics", "prefix": prefix,
                                               "role_arn": "arn:aws:iam::" + LF_ACCT +
                                                           ":role/unitpf-dev-role-firehose-nr-metrics"}},
                            policy_hashes=True)
    po, raw, anchor = LF_seal(world, lambda c: LF_register(c, "AP-E116", leaf["hashes"], leaf["subject"]))
    call, inputs = LF_delivery_edge_call(world, leaf, po, raw, anchor)
    return call, inputs, leaf


# ---- DEP-08/09 egress allowlist and HashiCorp Vault (B:2543-2988) ----
# literal copy of B.EGRESS_VAULT_EDGES (B:117-122)
LF_EGRESS_ROWS = {
    "E118": ("egress-allowlist-ref", "network-protection:firewall", "observability:egress-bound",
             "egress_allowlist_reference_candidate", "event_integration_adapter.pagerduty"),
    "E119": ("hashicorp-vault-ref", "vault-config:configured", "platform-addons:vault-bound",
             "hashicorp_vault_reference_candidate", "vault-app-vso-template-contract")}
LF_CA_H, LF_CL_H, LF_CONN_H, LF_DOM_H = "ca" * 32, "cb" * 32, "cc" * 32, "dd" * 32


def LF_egress_leaf(eid, payload, selection, pbh, fields, details, identity_extra, projection, extra_hashes):
    """Envelope, egress/vault observation, approval subject and independent result (B:2822-2857)."""
    name, producer, phase, output, input_name = LF_EGRESS_ROWS[eid]
    root = producer.split(":")[0]
    snap = _encode({output: payload})
    incoming = {"scope": dict(S12), "input_name": input_name, "fields": deepcopy(fields), "consumer_commit": C12,
                "consumer_tree": T12}
    observed = {"scope": dict(S12), "details": deepcopy(details), "source_commit": C12, "source_tree": T12,
                "state_identity": LF_STATE(root), "payload_sha256": _canon(payload)}
    b_in, b_rb = _encode(incoming), _encode(observed)
    docs = {"consumer_input_bytes": b_in, "consumer_input_raw_sha256": _sha(b_in),
            "destination_readback_bytes": b_rb, "destination_readback_raw_sha256": _sha(b_rb)}
    hashes = dict({"EV-%s-IN" % eid: _sha(b_in), "EV-%s-RB" % eid: _sha(b_rb)}, **extra_hashes)
    envelope = LF_env(eid, name, 1, producer, phase, payload, selection, hashes)
    identity = {"source_commit": C12, "source_tree": T12, "state_identity": LF_STATE(root),
                "payload_sha256": _canon(payload), "selection_payload_sha256": _canon(selection),
                "snapshot_raw_sha256": _sha(snap), "input_name": input_name, "input_sha256": _canon(incoming),
                "consumer_input_raw_sha256": _sha(b_in), "destination_readback_raw_sha256": _sha(b_rb),
                "profile_binding_sha256": pbh, "consumer_commit": C12, "consumer_tree": T12}
    identity.update(identity_extra)
    subject = dict(kind="egress-vault-input-offline-v1", edge_id=eid, interface_id=name, interface_version=1,
                   producer=envelope["producer"], consumer=envelope["consumer"], scope=dict(S12), **identity)
    expected = dict(status="READY_OFFLINE", activation_permitted=False, edge=eid, payload=deepcopy(payload),
                    input_projection=deepcopy(projection), **identity)
    return {"eid": eid, "envelope": envelope, "env_bytes": _encode(envelope), "snap_bytes": snap, "docs": docs,
            "hashes": hashes, "subject": subject, "expected": expected, "phase": phase}


LF_NFW = "arn:aws:network-firewall:ca-central-1:" + LF_ACCT + ":"
LF_PD_URL = "https://events.pagerduty.com/v2/enqueue"
LF_PD_SECRET = "arn:aws:secretsmanager:ca-central-1:" + LF_ACCT + ":secret:unitpf-dev/pagerduty-routing-key"
LF_PD_PHASES = ["network-protection:selection-bound", "observability:selection-bound", "network:selection-bound",
                "network:base", "network-protection:firewall", "network-protection:ready", "network:protected-routes",
                "network:ready", "external-services:selection-bound", "external-services:configured",
                "observability:pagerduty-destination-bound", "observability:egress-bound"]


def LF_payload118(selection):
    return {"schema_version": 1, "status": "BLOCKED", "activation_permitted": False, "scope": dict(S12),
            "selection_sha256": selection["selection"]["sha256"], "vpc_id": "vpc-0a0b0c0d",
            "protected_private_azs": ["ca-central-1a"],
            "protected_private_subnets": {"app-a": {"subnet_id": "subnet-0a000001", "cidr_block": "10.0.10.0/24",
                                                    "availability_zone": "ca-central-1a"}},
            "firewall_subnet_ids_by_az": {"ca-central-1a": "subnet-0f000001"}, "direct_nat_azs": [],
            "routes": {"pagerduty": {"selection_id": "and.pagerduty=true", "domains": {
                "events.pagerduty.com": {"evidence_ref": "EV-E118-DOM-PD", "suffix_approved": False}}}},
            "allowed_domains": ["events.pagerduty.com"], "reviewed_suffixes": [],
            "rule_group_arn": LF_NFW + "stateful-rulegroup/unitpf-dev-nfw-egress-allowlist",
            "firewall_policy_arn": LF_NFW + "firewall-policy/unitpf-dev-nfw-policy-egress",
            "firewall_arn": LF_NFW + "firewall/unitpf-dev-nfw",
            "attached_policy_arn": LF_NFW + "firewall-policy/unitpf-dev-nfw-policy-egress",
            "endpoint_ids_by_az": {"ca-central-1a": "vpce-0e000001"}, "rule_order": "STRICT_ORDER",
            "target_types": ["TLS_SNI"], "stateful_default_actions": ["aws:drop_established", "aws:alert_established"],
            "stream_exception_policy": "DROP"}


def LF_paths118():
    return {"subnet-0a000001": {
        "private_route_table_id": "rtb-0a000001", "firewall_route_table_id": "rtb-0b000001",
        "nat_route_table_id": "rtb-0c000001", "nat_subnet_id": "subnet-0d000001", "nat_gateway_id": "nat-0d000001",
        "nat_ipv4_default_target": "igw-0d000001", "availability_zone": "ca-central-1a",
        "private_ipv4_default_target": "vpce-0e000001", "firewall_ipv4_default_target": "nat-0d000001",
        "nat_return_cidr": "10.0.10.0/24", "nat_return_target": "vpce-0e000001", "ipv6_default_route": None,
        "alternate_egress_targets": []}}


def LF_dep08(f117_edit=None, paths_edit=None):
    g = LF_selection(**{"and.pagerduty": True})
    world = LF_world(g, ("network", "network-protection", "observability", "external-services"), LF_PD_PHASES, "E100",
                     flags={"security.network_firewall": True})
    pbh = LF_pbh(world)
    p117 = {"schema_version": 1, "status": "BLOCKED", "activation_permitted": False, "scope": dict(S12),
            "vendor": "pagerduty", "function": "events", "destination_kind": "pagerduty_events_v2",
            "data_contract": "pagerduty-events/v2", "destination_id": "PUNITSVC01", "escalation_policy_id": "PUNITESC01"}
    f117 = {"delivery_mode": "pagerduty_v2", "endpoint_url": LF_PD_URL, "allowed_hosts": ["events.pagerduty.com"],
            "auth_header_name": "Authorization", "secret_arn": LF_PD_SECRET, "mapping_json": "{}"}
    if f117_edit is not None:
        f117_edit(f117)
    d117 = {"vendor": "pagerduty", "function": "events", "destination_kind": "pagerduty_events_v2",
            "tenant_identity_sha256": LF_TEN_PD, "service_id": "PUNITSVC01", "escalation_policy_id": "PUNITESC01",
            "integration_kind": "events_v2", "endpoint_url": LF_PD_URL, "credential_secret_arn": LF_PD_SECRET}
    l117 = LF_delivery_leaf("E117", p117, {"vendor_destination_reference_candidate": {"pagerduty_events": p117}}, g,
                            pbh, f117, d117, {"tenant_identity_sha256": LF_TEN_PD},
                            {"input_projection": {"delivery_mode": "pagerduty_v2", "service_id": "PUNITSVC01",
                                                  "escalation_policy_id": "PUNITESC01"}})
    p118 = LF_payload118(g)
    paths = LF_paths118()
    if paths_edit is not None:
        paths_edit(paths)
    inventory = _canon({k: p118[k] for k in ("routes", "allowed_domains", "reviewed_suffixes")})
    d118 = {k: deepcopy(p118[k]) for k in (
        "vpc_id", "firewall_arn", "attached_policy_arn", "rule_group_arn", "rule_order", "target_types",
        "allowed_domains", "reviewed_suffixes", "stateful_default_actions", "stream_exception_policy",
        "endpoint_ids_by_az", "firewall_subnet_ids_by_az", "protected_private_subnets")}
    d118.update(home_net_cidrs=["10.0.10.0/24"], stateless_default_actions=["aws:forward_to_sfe"],
                stateless_fragment_default_actions=["aws:forward_to_sfe"],
                rule_group_references=[{"arn": p118["rule_group_arn"], "priority": 10}], firewall_status="READY",
                endpoint_status_by_az={"ca-central-1a": "READY"}, route_paths_by_private_subnet=paths,
                domain_inventory_sha256=inventory)
    f118 = {"vpc_id": "vpc-0a0b0c0d", "subnet_ids": ["subnet-0a000001"], "allowed_hosts": ["events.pagerduty.com"],
            "delivery_mode": "pagerduty_v2", "endpoint_url": LF_PD_URL}
    l118 = LF_egress_leaf("E118", p118, g, pbh, f118, d118,
                          {"pagerduty_route_id": "pagerduty", "allowed_domains_sha256": _canon(["events.pagerduty.com"]),
                           "domain_inventory_sha256": inventory, "route_paths_sha256": _canon(paths)},
                          {"vpc_id": "vpc-0a0b0c0d", "subnet_ids": ["subnet-0a000001"],
                           "allowed_hosts": ["events.pagerduty.com"], "delivery_mode": "pagerduty_v2"},
                          {"EV-E118-INV": inventory, "EV-E118-PATH": _canon(paths)})
    review = {"kind": "o23-domain-review-v1", "scope": dict(S12), "selection_payload_sha256": _canon(g),
              "route_id": "pagerduty", "selection_id": "and.pagerduty=true", "domain": "events.pagerduty.com",
              "suffix_approved": False}

    def hook(context):
        for leaf in (l117, l118):
            LF_register(context, leaf["envelope"]["approval_ref"], leaf["hashes"], leaf["subject"])
        context["evidence_catalog"]["EV-E118-DOM-PD"] = {"subject": review, "scope": dict(S12), "class": "OFFLINE",
                                                          "status": "VERIFIED", "expires_at": EXPIRES12,
                                                          "sha256": LF_DOM_H}
    po, raw, anchor = LF_seal(world, hook)
    return world, l117, l118, po, raw, anchor


LF_VAULT_ADDRESS = "https://vault.vault.svc.cluster.local:8200"
LF_VAULT_PHASES = ["vault-config:selection-bound", "platform-addons:selection-bound", "platform:selection-bound",
                   "platform:base", "platform-addons:prerequisites", "vault-config:configured",
                   "platform-addons:vault-bound"]


def LF_dep09(dynamic=False, fields_edit=None, details_edit=None, drop_connection_hash=False):
    g = LF_selection(**{"or.secrets_management": "hashicorp_vault", "optional.vault_dynamic_credentials": dynamic})
    world = LF_world(g, ("platform", "platform-addons", "vault-config"), LF_VAULT_PHASES, "E102")
    pbh = LF_pbh(world)
    payload = {"schema_version": 1, "status": "BLOCKED", "activation_permitted": False, "scope": dict(S12),
               "selection_sha256": g["selection"]["sha256"], "vault_address": LF_VAULT_ADDRESS,
               "kubernetes_auth_path": "kubernetes", "kv_mount_path": "kv",
               "application_roles": {"unitpf-app": "unitpf-app-app"}, "database_mount_path": None,
               "database_roles": {}}
    fields = {"connection": {"address": LF_VAULT_ADDRESS, "ca_cert_secret": "vault-ca", "skip_tls_verify": False},
              "auth": {"name": "app", "namespace": "unitpf-app", "method": "kubernetes", "mount": "kubernetes",
                       "role": "unitpf-app-app", "service_account": "unitpf-application", "audiences": ["vault"]},
              "static_secret": {"name": "app-config", "namespace": "unitpf-app", "vault_auth_ref": "app", "mount": "kv",
                                "type": "kv-v2", "path": "apps/unitpf-app/config", "refresh_after": "60s",
                                "destination_name": "app-config", "create": True},
              "dynamic_secret": None}
    reference = {"namespace": "vault-secrets-operator-system", "name": "vault-ca", "key": "ca.crt",
                 "ca_bundle_sha256": LF_CA_H}
    details = {"address": LF_VAULT_ADDRESS, "ca_bundle_sha256": LF_CA_H, "ca_secret_ref": reference,
               "server_initialized": True, "server_unsealed": True, "server_tls_verified": True,
               "cluster_binding_sha256": LF_CL_H, "auth_mount": "kubernetes", "kv_mount": "kv", "kv_version": 2,
               "application_role": {"namespace": "unitpf-app", "service_account": "unitpf-application",
                                    "role": "unitpf-app-app", "audience": "vault", "policy_name": "unitpf-app-app-read",
                                    "read_path": "kv/data/apps/unitpf-app/*",
                                    "metadata_path": "kv/metadata/apps/unitpf-app/*", "read_capabilities": ["read"],
                                    "metadata_capabilities": ["read", "list"]},
               "database": None}
    extra = {"EV-E119-CA": LF_CA_H, "EV-E119-CL": LF_CL_H}
    if dynamic:
        payload.update(database_mount_path="database", database_roles={"unitpf-app-db": {
            "mount": "database", "path": "creds/unitpf-app-db", "application": "unitpf-app"}})
        fields["dynamic_secret"] = {"name": "app-db-credentials", "namespace": "unitpf-app", "vault_auth_ref": "app",
                                    "mount": "database", "path": "creds/unitpf-app-db", "renewal_percent": 67,
                                    "revoke": False, "destination_name": "app-db-credentials", "create": True,
                                    "overwrite": False, "type": "Opaque", "exclude_raw": True,
                                    "includes": ["^username$", "^password$"]}
        details["database"] = {"mount": "database", "role": "unitpf-app-db", "path": "creds/unitpf-app-db",
                               "application": "unitpf-app", "connection_name": "unitpf-app-postgres",
                               "connection_registered": True, "bootstrap_rotated": True, "role_bound": True,
                               "read_policy_path": "database/creds/unitpf-app-db", "read_capabilities": ["read"],
                               "connection_binding_sha256": LF_CONN_H}
        if drop_connection_hash:
            del details["database"]["connection_binding_sha256"]
        else:
            extra["EV-E119-CONN"] = LF_CONN_H
    if fields_edit is not None:
        fields_edit(fields)
    if details_edit is not None:
        details_edit(details)
    projection = {"vault_address": LF_VAULT_ADDRESS, "ca_secret_ref": reference, "kubernetes_auth_path": "kubernetes",
                  "kv_mount_path": "kv", "application_role": "unitpf-app-app", "application_namespace": "unitpf-app",
                  "service_account": "unitpf-application", "kv_path": "apps/unitpf-app/config",
                  "database_mount_path": "database" if dynamic else None,
                  "database_role_path": "creds/unitpf-app-db" if dynamic else None}
    leaf = LF_egress_leaf("E119", payload, g, pbh, fields, details,
                          {"ca_bundle_sha256": LF_CA_H, "ca_secret_ref_sha256": _canon(reference),
                           "cluster_binding_sha256": LF_CL_H,
                           "database_connection_binding_sha256": LF_CONN_H if dynamic else None},
                          projection, extra)
    po, raw, anchor = LF_seal(world, lambda c: LF_register(c, "AP-E119", leaf["hashes"], leaf["subject"]))
    kwargs = dict(consumer_phase=leaf["phase"], expected_scope=dict(S12), context_bytes=raw, context_digest=anchor,
                  now=N12, producer_snapshot_bytes=leaf["snap_bytes"], profile_observation=po,
                  egress_vault_observation=leaf["docs"])
    return (lambda: bind_edge("E119", leaf["env_bytes"], **kwargs)), (world, kwargs), leaf, fields


# ---- Batch 12A part 3: typed leaf-witness, ledger, notification / MWAA / operations leaves (synthetic) ----
# main selection edge per typed leaf (literal of B:3021-3023 for the leaves below; others use the world edge E103)
LF_SRC_PO = {"E121": "E096", "E125": "E096", "E122": "E094", "E126": "E094", "E123": "E095", "E124": "E095",
             "E127": "E095", "E135": "E102"}


def LF_leaf_call(fx, eid, po_edge=None, **changes):
    """Single public bind_edge of one LFG leaf (leaf-witness): returns (call, kwargs)."""
    leaf = fx["leaves"][eid]
    kwargs = dict(consumer_phase=LFG_ROWS[eid][3], expected_scope=dict(S12), context_bytes=fx["context_bytes"],
                  context_digest=fx["context_digest"], now=N12, producer_snapshot_bytes=leaf["snap_bytes"],
                  profile_observation=dict(fx["po"][po_edge or LF_SRC_PO.get(eid, "E103")]),
                  dependency_observation=dict(leaf["docs"]))
    kwargs.update(changes)
    return (lambda: B.bind_edge(eid, leaf["env_bytes"], **kwargs)), kwargs


def LF_each(*targets):
    """Apply one edit to several raw spec values (payload / snapshot / details / fields stay consistent)."""
    def apply(edit):
        for target in targets:
            edit(target)
    return apply


LF_LEGACY_LEDGER = {
    'E001': ('network-v2', 2, 'network:base', 'network-protection:dns', None, ['B-04', 'B-05', 'V-01'], 'network_v2', 'comparison_only'),
    'E002': ('network-v2', 2, 'network:base', 'network-protection:firewall', None, ['B-04', 'B-05', 'V-01'], 'network_v2', 'comparison_only'),
    'E003': ('dns-policy-ref', 1, 'network-protection:dns', 'network-protection:firewall', None, ['B-05', 'V-01'], 'dns-policy-ref', 'comparison_only'),
    'E004': ('firewall-ref', 1, 'network-protection:firewall', 'network-protection:ready', None, ['B-04', 'B-05', 'V-01'], 'firewall-ref', 'comparison_only'),
    'E005': ('firewall-readiness', 1, 'network-protection:ready', 'network:protected-routes', None, ['B-04', 'B-05', 'V-01'], 'firewall-readiness', 'comparison_only'),
    'E006': ('network-v2', 2, 'network:base', 'network:protected-routes', None, ['V-01'], 'network_v2', 'comparison_only'),
    'E007': ('network-v2', 2, 'network:base', 'network:ready', None, ['V-01'], 'network_v2', 'comparison_only'),
    'E008': ('route-readiness', 1, 'network:protected-routes', 'network:ready', 'protected_network', ['B-05', 'V-01'], 'route-readiness', 'comparison_only'),
    'E009': ('network-v1', 1, 'network:ready', 'platform:base', None, ['B-04', 'B-05', 'V-01'], 'network', 'network_reference'),
    'E010': ('network-v1', 1, 'network:ready', 'developer-access:base', None, ['B-04', 'B-05', 'V-01'], 'network', 'network_reference'),
    'E011': ('network-v2', 2, 'network:ready', 'database:resource', None, ['B-04', 'B-05', 'V-01'], 'network_v2', 'comparison_only'),
    'E012': ('network-v2', 2, 'network:ready', 'ec2-service:base', None, ['B-04', 'B-05', 'V-01'], 'network_v2', 'comparison_only'),
    'E013': ('network-v2', 2, 'network:ready', 'data-streaming:base', 'vpc_data_streaming', ['B-04', 'B-05', 'V-01'], 'network_v2', 'comparison_only'),
    'E014': ('network-v2', 2, 'network:ready', 'data-warehouse:base', 'vpc_data_warehouse', ['B-04', 'B-05', 'V-01'], 'network_v2', 'comparison_only'),
    'E015': ('key-ref', 1, 'kms:base', 'network:base', 'cmk_network_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E016': ('identity-ref', 1, 'access:base', 'network:base', 'access_network_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E017': ('key-ref', 1, 'kms:base', 'platform:base', 'cmk_platform_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E018': ('identity-ref', 1, 'access:base', 'platform:base', 'access_platform_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E019': ('key-ref', 1, 'kms:base', 'api:base', 'cmk_api_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'rest_private_integration.key_ref'),
    'E020': ('identity-ref', 1, 'access:base', 'api:base', 'access_api_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E021': ('key-ref', 1, 'kms:base', 'serverless-api:base', 'cmk_serverless_api_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E022': ('identity-ref', 1, 'access:base', 'serverless-api:base', 'access_serverless_api_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E023': ('key-ref', 1, 'kms:base', 'registry:base', 'cmk_registry_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'registry_key_ref'),
    'E024': ('identity-ref', 1, 'access:base', 'registry:base', 'access_registry_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E025': ('key-ref', 1, 'kms:base', 'security-baseline:base', 'cmk_security_baseline_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E026': ('identity-ref', 1, 'access:base', 'security-baseline:base', 'access_security_baseline_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E027': ('key-ref', 1, 'kms:base', 'network-protection:firewall', 'cmk_network_protection_firewall', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E028': ('identity-ref', 1, 'access:base', 'network-protection:firewall', 'access_network_protection_firewall', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E029': ('key-ref', 1, 'kms:base', 'edge:base', 'cmk_edge_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E030': ('identity-ref', 1, 'access:base', 'edge:base', 'access_edge_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E031': ('key-ref', 1, 'kms:base', 'database:resource', 'cmk_database_resource', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'database_key_ref'),
    'E032': ('identity-ref', 1, 'access:base', 'database:resource', 'access_database_resource', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E033': ('key-ref', 1, 'kms:base', 'observability:base', 'cmk_observability_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E034': ('identity-ref', 1, 'access:base', 'observability:base', 'access_observability_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E035': ('key-ref', 1, 'kms:base', 'ops-automation:base', 'cmk_ops_automation_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'operations_key_ref'),
    'E036': ('identity-ref', 1, 'access:base', 'ops-automation:base', 'access_ops_automation_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'operations_identity_ref'),
    'E037': ('key-ref', 1, 'kms:base', 'backup:vault', 'cmk_backup_vault', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E038': ('identity-ref', 1, 'access:base', 'backup:vault', 'access_backup_vault', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E039': ('key-ref', 1, 'kms:base', 'data-streaming:base', 'cmk_data_streaming_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'streaming_key_ref'),
    'E040': ('identity-ref', 1, 'access:base', 'data-streaming:base', 'access_data_streaming_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'streaming_identity_ref'),
    'E041': ('key-ref', 1, 'kms:base', 'data-warehouse:base', 'cmk_data_warehouse_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'warehouse_key_ref'),
    'E042': ('identity-ref', 1, 'access:base', 'data-warehouse:base', 'access_data_warehouse_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'warehouse_identity_ref'),
    'E043': ('key-ref', 1, 'kms:base', 'platform-addons:prerequisites', 'cmk_platform_addons_prerequisites', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E044': ('identity-ref', 1, 'access:base', 'platform-addons:prerequisites', 'access_platform_addons_prerequisites', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E045': ('key-ref', 1, 'kms:base', 'ec2-service:base', 'cmk_ec2_service_base', ['B-05', 'V-01'], 'candidate_interfaces.produced.key-ref.value', 'comparison_only'),
    'E046': ('identity-ref', 1, 'access:base', 'ec2-service:base', 'access_ec2_service_base', ['B-05', 'V-01'], 'service_identity_reference_candidate.identity_ref', 'comparison_only'),
    'E047': ('pki-ref', 1, 'security-baseline:base', 'security-baseline:certificate-ready', None, ['B-05', 'V-01'], 'pki_reference_candidate.pki_ref', 'comparison_only'),
    'E048': ('api-ref', 1, 'api:base', 'api:backend-ready', None, ['V-01'], 'api_reference_candidate.payload', 'comparison_only'),
    'E049': ('certificate-ref', 1, 'security-baseline:certificate-ready', 'api:backend-ready', 'backend_mtls', ['B-05', 'V-01'], 'certificate-ref', 'comparison_only'),
    'E050': ('platform-ref', 1, 'platform:base', 'api:backend-ready', 'api_eks_backend', ['B-05', 'V-01'], 'platform+private_ingress', 'rest_private_integration.private_ingress_ref'),
    'E051': ('explicit-serverless-ref', 1, 'serverless-api:base', 'api:backend-ready', 'api_explicit_serverless_dependency', ['B-05', 'V-01'], 'lambda_function_arn+lambda_function_name', 'comparison_only'),
    'E052': ('edge-ref', 1, 'edge:base', 'edge:origin-ready', None, ['V-01'], 'candidate_interfaces.produced.edge-ref.value', 'comparison_only'),
    'E053': ('api-ref', 1, 'api:backend-ready', 'edge:origin-ready', 'edge_rest_origin', ['B-05', 'V-01'], 'api_reference_candidate.payload', 'comparison_only'),
    'E054': ('certificate-ref', 1, 'security-baseline:certificate-ready', 'edge:origin-ready', 'origin_mtls', ['B-05', 'V-01'], 'certificate-ref', 'comparison_only'),
    'E055': ('platform-ref', 1, 'platform:base', 'platform-addons:prerequisites', None, ['V-01'], 'platform+private_ingress', 'comparison_only'),
    'E056': ('artifact-ref', 1, 'registry:base', 'platform-addons:prerequisites', 'addons_private_artifacts', ['B-02', 'B-03', 'B-07', 'V-01'], 'artifact_reference_candidate.locked_repositories', 'comparison_only'),
    'E057': ('bootstrap-input', 1, 'platform-addons:prerequisites', 'platform-addons:protected-bootstrap', None, ['B-02', 'B-03', 'V-01'], 'bootstrap-input', 'comparison_only'),
    'E058': ('protected-bootstrap-evidence', 1, 'platform-addons:protected-bootstrap', 'platform-addons:argo-ready', None, ['B-04', 'V-01', 'V-02'], 'protected-bootstrap-evidence', 'comparison_only'),
    'E059': ('bootstrap-readiness', 1, 'platform-addons:protected-bootstrap', 'platform-addons:workloads', None, ['V-01'], 'bootstrap-readiness', 'comparison_only'),
    'E060': ('argo-readiness', 1, 'platform-addons:argo-ready', 'platform-addons:workloads', 'managed_argo', ['V-01', 'V-02'], 'argo-readiness', 'comparison_only'),
    'E061': ('database-ref', 1, 'database:resource', 'database:protected', None, ['V-01'], 'database_connection_candidate.database', 'comparison_only'),
    'E062': ('vault-ref', 1, 'backup:vault', 'backup:association', None, ['V-01'], 'backup_reference_candidate.vault', 'comparison_only'),
    'E063': ('backup-target-ref', 1, 'database:resource', 'backup:association', 'backup_database', ['B-04', 'B-05', 'V-01'], 'database_connection_candidate.backup_target', 'comparison_only'),
    'E064': ('backup-coverage', 1, 'backup:association', 'database:protected', 'backup_database', ['B-04', 'B-05', 'V-01'], 'backup-coverage', 'comparison_only'),
    'E065': ('telemetry-ref-v2', 2, 'observability:base', 'observability:signals', None, ['V-01'], 'telemetry_reference_candidate.telemetry_ref', 'comparison_only'),
    'E066': ('operations-ref', 1, 'ops-automation:base', 'ops-automation:dispatch', None, ['V-01'], 'operations_reference_candidate.operations_ref', 'comparison_only'),
    'E067': ('signal-ref', 1, 'observability:signals', 'ops-automation:dispatch', 'ops_observability', ['B-05', 'V-01'], 'signal_reference_candidate.signal_ref', 'comparison_only'),
    'E068': ('stream-ref', 1, 'data-streaming:base', 'data-streaming:delivery', None, ['B-06', 'B-07', 'V-01'], 'streaming_connection_candidate', 'comparison_only'),
    'E069': ('data-sink-ref', 1, 'data-warehouse:base', 'data-streaming:delivery', 'stream_warehouse_sink', ['B-05', 'B-06', 'V-01'], 'warehouse_data_sink_candidate.value', 'streaming_sink_reference'),
    'E070': ('warehouse-ref', 1, 'data-warehouse:base', 'data-warehouse:mwaa-ready', None, ['B-01', 'B-04', 'B-07'], 'candidate_interfaces.produced.warehouse-ref.value', 'comparison_only'),
    'E071': ('mwaa-ref', 1, 'data-warehouse:mwaa-ready', 'data-warehouse:dag', None, ['B-01', 'V-01'], 'candidate_resources.mwaa_environment.mwaa_reference_candidate', 'comparison_only'),
    'E072': ('dbt-execution-ref', 1, 'platform-addons:workloads', 'data-warehouse:dag', 'mwaa_dbt', ['B-01', 'B-05', 'B-07', 'V-01'], 'candidate_dbt_execution.payload', 'comparison_only'),
    'E073': ('data-route-ref', 1, 'data-streaming:delivery', 'data-warehouse:dag', 'dag_stream_input', ['B-06', 'V-01'], 'streaming_connection_candidate', 'comparison_only'),
    'E074': ('backend-ref', 1, 'tfstate:bootstrap', 'network:base', 's3_network', ['V-01'], 'backend_settings', 'comparison_only'),
    'E075': ('backend-ref', 1, 'tfstate:bootstrap', 'platform:base', 's3_platform', ['V-01'], 'backend_settings', 'comparison_only'),
    'E076': ('backend-ref', 1, 'tfstate:bootstrap', 'api:base', 's3_api', ['V-01'], 'backend_settings', 'comparison_only'),
    'E077': ('backend-ref', 1, 'tfstate:bootstrap', 'serverless-api:base', 's3_serverless_api', ['V-01'], 'backend_settings', 'comparison_only'),
    'E078': ('backend-ref', 1, 'tfstate:bootstrap', 'registry:base', 's3_registry', ['V-01'], 'backend_settings', 'comparison_only'),
    'E079': ('backend-ref', 1, 'tfstate:bootstrap', 'developer-access:base', 's3_developer_access', ['V-01'], 'backend_settings', 'comparison_only'),
    'E080': ('backend-ref', 1, 'tfstate:bootstrap', 'kms:base', 's3_kms', ['V-01'], 'backend_settings', 'comparison_only'),
    'E081': ('backend-ref', 1, 'tfstate:bootstrap', 'access:base', 's3_access', ['V-01'], 'backend_settings', 'comparison_only'),
    'E082': ('backend-ref', 1, 'tfstate:bootstrap', 'security-baseline:base', 's3_security_baseline', ['V-01'], 'backend_settings', 'comparison_only'),
    'E083': ('backend-ref', 1, 'tfstate:bootstrap', 'network-protection:dns', 's3_network_protection', ['V-01'], 'backend_settings', 'comparison_only'),
    'E084': ('backend-ref', 1, 'tfstate:bootstrap', 'edge:base', 's3_edge', ['V-01'], 'backend_settings', 'comparison_only'),
    'E085': ('backend-ref', 1, 'tfstate:bootstrap', 'database:resource', 's3_database', ['V-01'], 'backend_settings', 'comparison_only'),
    'E086': ('backend-ref', 1, 'tfstate:bootstrap', 'observability:base', 's3_observability', ['V-01'], 'backend_settings', 'comparison_only'),
    'E087': ('backend-ref', 1, 'tfstate:bootstrap', 'ops-automation:base', 's3_ops_automation', ['V-01'], 'backend_settings', 'comparison_only'),
    'E088': ('backend-ref', 1, 'tfstate:bootstrap', 'backup:vault', 's3_backup', ['V-01'], 'backend_settings', 'comparison_only'),
    'E089': ('backend-ref', 1, 'tfstate:bootstrap', 'data-streaming:base', 's3_data_streaming', ['V-01'], 'backend_settings', 'comparison_only'),
    'E090': ('backend-ref', 1, 'tfstate:bootstrap', 'data-warehouse:base', 's3_data_warehouse', ['V-01'], 'backend_settings', 'comparison_only'),
    'E091': ('backend-ref', 1, 'tfstate:bootstrap', 'platform-addons:prerequisites', 's3_platform_addons', ['V-01'], 'backend_settings', 'comparison_only'),
    'E092': ('backend-ref', 1, 'tfstate:bootstrap', 'ec2-service:base', 's3_ec2_service', ['V-01'], 'backend_settings', 'comparison_only'),
}

# representative named-output projections for B._source_snapshot (part 3 §4.2; shapes only, synthetic values)
LF_PROJ_DB = {"endpoint": "unitpf-dev-db.cluster-0a1b2c3d.ca-central-1.rds.amazonaws.com", "port": 5432}
LF_PROJ_KEYS = {"keys": {"ops": {"key_arn": "arn:aws:kms:ca-central-1:246813579024:key/"
                                            "11111111-1111-4111-8111-111111111103",
                                 "alias_name": "alias/unitpf-dev-kms-ops"}}}
LF_PROJ_BUS = "arn:aws:events:ca-central-1:246813579024:event-bus/unitpf-dev-eventbus-ops"
LF_PROJ_SM = "arn:aws:states:ca-central-1:246813579024:stateMachine:unitpf-dev-approval-readback"
LF_PROJ_TBL = {"ops-findings": "arn:aws:dynamodb:ca-central-1:246813579024:table/ops-findings"}
LF_PROJ_MSK = "arn:aws:kafka:ca-central-1:246813579024:cluster/unitpf-dev-msk/0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d-1"
LF_PROJ_MW = {"dag_bucket_arn": "arn:aws:s3:::unitpf-dev-mwaa-dags",
              "environment_arn": "arn:aws:airflow:ca-central-1:246813579024:environment/unitpf-dev-mwaa",
              "execution_role_arn": "arn:aws:iam::246813579024:role/unitpf-dev-mwaa-exec"}
LF_PROJ_ING = {"nlb_arn": LFG_ELB + "loadbalancer/net/unitpf-dev-nlb/0123456789abcdef"}
LF_PROJ_PLATFORM = {"cluster_name": LFG_CLUSTER, "cluster_arn": LFG_CLUSTER_ARN, "oidc_provider_arn": LFG_OIDC}
LF_PROJ_LAMBDA = {"lambda_function_arn": "arn:aws:lambda:ca-central-1:246813579024:function:unitpf-dev-api",
                  "lambda_function_name": "unitpf-dev-api"}
LF_PROJ_REPOS = {"argocd": {"repository_arn": "arn:aws:ecr:ca-central-1:246813579024:repository/unitpf-dev/argocd"}}
LF_PROJ_BACKEND = {"bucket": "unitpf-dev-tfstate", "region": "ca-central-1", "use_lockfile": True,
                   "keys": {"database": "unitpf/dev/ca-central-1/database/terraform.tfstate"}}


def LF_projections():
    """(case, eid, snapshot, payload, expected) for B._source_snapshot (B:3270-3328)."""
    v1 = {"vpc_id": LFG_VPC, "scope": dict(S12)}
    ops = {"event_bus_arn": LF_PROJ_BUS, "state_machine_arns": {"approval_readback": LF_PROJ_SM},
           "tables": dict(LF_PROJ_TBL)}
    return [
        ("E009", "E009", {"network": v1}, v1, v1),
        ("E010", "E010", {"network": v1}, v1, v1),
        ("E031", "E031", {"candidate_interfaces": {"produced": {"key-ref": {"value": LF_PROJ_KEYS,
                                                                            "status": "PRODUCER_WIRED"}}}},
         LF_PROJ_KEYS, LF_PROJ_KEYS),
        ("E050", "E050", {"platform": LF_PROJ_PLATFORM, "private_ingress": LF_PROJ_ING}, None,
         dict(LF_PROJ_PLATFORM, private_ingress=LF_PROJ_ING)),
        ("E055", "E055", {"platform": LF_PROJ_PLATFORM, "private_ingress": LF_PROJ_ING}, None,
         dict(LF_PROJ_PLATFORM, private_ingress=LF_PROJ_ING)),
        ("E051", "E051", dict(LF_PROJ_LAMBDA), None, dict(LF_PROJ_LAMBDA)),
        ("E056", "E056", {"artifact_reference_candidate": {"locked_repositories": LF_PROJ_REPOS}},
         {"repositories": LF_PROJ_REPOS, "inventory_sha256": LFG_H("d")},
         {"repositories": LF_PROJ_REPOS, "inventory_sha256": LFG_H("d")}),
        ("E061", "E061", {"database_connection_candidate": {"database": LF_PROJ_DB}}, LF_PROJ_DB, LF_PROJ_DB),
        ("E065", "E065", {"telemetry_reference_candidate": {"telemetry_ref": {"log_group_arns": []}}}, None,
         {"log_group_arns": []}),
        ("E066", "E066", {"operations_reference_candidate": {"operations_ref": ops}}, None,
         {"event_bus_arn": LF_PROJ_BUS, "state_machine_arns": [LF_PROJ_SM], "tables": dict(LF_PROJ_TBL)}),
        ("E067", "E067", {"signal_reference_candidate": {"signal_ref": {"signal_ids": ["s1"]}}}, None,
         {"signal_ids": ["s1"]}),
        ("E068", "E068", {"streaming_connection_candidate": {"topics": ["a", "b"],
                                                             "resources": {"msk_connection": {
                                                                 "cluster_arn": LF_PROJ_MSK}}}}, None,
         {"topics": ["a", "b"], "msk_cluster_arn": LF_PROJ_MSK}),
        ("E071", "E071", {"candidate_resources": {"mwaa_environment": {"mwaa_reference_candidate": LF_PROJ_MW}}},
         None, LF_PROJ_MW),
        ("E073", "E073", {"streaming_connection_candidate": {"route_ids": ["r1", "r2"],
                                                             "route_catalog_sha256": LFG_H("c")}}, None,
         {"route_ids": ["r1", "r2"], "catalog_sha256": LFG_H("c")}),
        ("backend-ref.E085", "E085", {"backend_settings": LF_PROJ_BACKEND}, {"expected_bucket_owner": LFG_ACCT},
         {"bucket_name": "unitpf-dev-tfstate", "region": "ca-central-1", "use_lockfile": True,
          "key": "unitpf/dev/ca-central-1/database/terraform.tfstate", "expected_bucket_owner": LFG_ACCT}),
    ]


def LF_selector_negatives():
    """(case, eid, snapshot, payload, reason) for B._source_snapshot (part 3 §4.3)."""
    ops = {"event_bus_arn": LF_PROJ_BUS, "state_machine_arns": {"approval_readback": LF_PROJ_SM},
           "tables": dict(LF_PROJ_TBL)}
    return [
        ("extra_key", "E061", {"database_connection_candidate": {"database": LF_PROJ_DB}, "other": 1}, LF_PROJ_DB,
         "source-selector"),
        ("extra_nested", "E066", {"operations_reference_candidate": {"operations_ref": ops, "x": 1}}, None,
         "source-selector"),
        ("platform_extra", "E050", {"platform": LF_PROJ_PLATFORM, "private_ingress": LF_PROJ_ING, "extra": {}}, None,
         "platform-snapshot"),
        ("platform_inner_extra", "E055", {"platform": dict(LF_PROJ_PLATFORM, region="ca-central-1"),
                                          "private_ingress": LF_PROJ_ING}, None, "platform-snapshot"),
        ("lambda_extra", "E051", dict(LF_PROJ_LAMBDA, lambda_version="1"), None, "lambda-snapshot"),
        ("key_shape", "E031", {"candidate_interfaces": {"produced": {"key-ref": {
            "value": LF_PROJ_KEYS, "status": "PRODUCER_WIRED", "note": "x"}}}}, LF_PROJ_KEYS, "source-key-shape"),
        ("operations_machines", "E066", {"operations_reference_candidate": {"operations_ref": dict(
            ops, state_machine_arns={"readback": LF_PROJ_SM})}}, None, "operations-machines"),
        ("backend_keys", "E085", {"backend_settings": dict(LF_PROJ_BACKEND, keys=dict(
            LF_PROJ_BACKEND["keys"], api="unitpf/dev/ca-central-1/api/terraform.tfstate"))},
         {"expected_bucket_owner": LFG_ACCT}, "backend-source"),
    ]


# ---- DEP-18 E065 world (P2, observability + platform, routes [], no kms; part 3 §5) ----
NT_OBS_ROOTS = ["technology-selection", "platform", "observability"]
NT_OBS_PHASES = ["technology-selection:resolved", "platform:selection-bound", "platform:base",
                 "observability:selection-bound", "observability:base", "observability:signals"]
NT_OBS_CFG = {"EV-PRF-CFG-SIG": "c1" * 32}
NT_OBS_NOT_SELECTED = ("E033", "E034", "E086", "E137", "E138", "E140")


def NT_obs_world(schema_version=2):
    """P2 profile for DEP-18 E065: roots observability/platform, routes [], key_consumers {}, kms not selected.

    schema_version=1 builds the P1 variant (no inventory) used by DEP-18.E065.profile_p1."""
    g = NT_selection(False)
    if schema_version == 1:
        profile = _p1(g, roots_selected=list(NT_OBS_ROOTS),
                      identity_sources={r: "existing_input" for r in NT_OBS_ROOTS},
                      backend_modes={r: "LOCAL" for r in NT_OBS_ROOTS},
                      root_modes={r: "create" for r in NT_OBS_ROOTS}, selected_phases=list(NT_OBS_PHASES))
        return _profile_world(g, profile=profile, inventory=None, edge="E100", extra_edges=("E101",))
    rows = {"observability": NT_row("observability", NT_obs_conf(False), [])}
    profile = NT_profile(g, NT_OBS_ROOTS, NT_OBS_PHASES, (), [], rows, "UNIT-A01-OBS", False)
    profile["flags"]["kms_mode"] = P1_FLAGS["kms_mode"]
    return NT_world(g, profile, rows, [], "E100", ("E101",))


def NT_e065_leaf(world, payload_edit=None, details_edit=None):
    payload = {"log_group_arns": [NT_LOG], "notification_routes": [], "alarm_topic_arn": None}
    details = {"notification_routes": [], "log_group_arns": [NT_LOG], "alarm_topic_arn": None, "topic_key_arn": None,
               "configuration_sha256": "e5" * 32}
    if payload_edit is not None:
        payload_edit(payload)
        details.update(log_group_arns=list(payload["log_group_arns"]), alarm_topic_arn=payload["alarm_topic_arn"])
    if details_edit is not None:
        details_edit(details)
    return NT_leaf("E065", world["selection"], payload, {"telemetry_reference_candidate": {"telemetry_ref": payload}},
                   details, payload, more={"EV-E065-CFG": "e5" * 32})


def NT_e136_leaf(world, details_edit=None):
    payload = {"log_group_arns": [NT_LOG]}
    details = {"owner_root": "platform", "resource_configuration_sha256": "e6" * 32, "log_group_arn": NT_LOG}
    if details_edit is not None:
        details_edit(details)
    return NT_leaf("E136", world["selection"], payload, {"platform": {"log_group_arn": NT_LOG + ":*"}}, details,
                   payload, more={"EV-E136-RES": "e6" * 32})


def NT_obs_call(schema_version=2, e65=None, d65=None, d136=None, omit136=False, edge=None):
    """bind_root("observability", base+signals) for E065/E136; returns (call, inputs, expected READY rows)."""
    world = NT_obs_world(schema_version)
    l65, l136 = NT_e065_leaf(world, e65, d65), NT_e136_leaf(world, d136)
    ready = {}
    if schema_version == 2:
        pbh, anchors = NT_pbh(world), NT_anchors(world)
        s65, ready["E065"] = NT_subject(l65, pbh, anchors, [l136])
        s136, ready["E136"] = NT_subject(l136, pbh, anchors)

        def hook(context):
            NT_register(context, l65, s65)
            NT_register(context, l136, s136)
        po, raw, anchor = NT_seal(world, NT_OBS_CFG, hook)
    else:
        def hook(context):
            context["gate_status"].update({"B-04": "CLOSED", "B-05": "CLOSED", "B-09": "CLOSED"})
            for root in sorted(NT_LINEAGE):
                context["state_registry"][root] = NT_STATE(root)
        kwargs, _ = _profile_kwargs(world, context_hook=hook)
        po, raw, anchor = ({k: kwargs[k] for k in LFG_PO_KEYS}, kwargs["context_bytes"], kwargs["context_digest"])
    if edge is not None:
        po = NT_other_edge(world, po, edge)
    leaves = {"E065": l65} if omit136 else {"E065": l65, "E136": l136}
    envelopes = {eid: leaf["envelope_bytes"] for eid, leaf in leaves.items()}
    kwargs = dict(context_bytes=raw, context_digest=anchor, now=N12,
                  producer_snapshots={eid: leaf["snapshot_bytes"] for eid, leaf in leaves.items()},
                  profile_observation=po, dependency_observations={eid: leaf["docs"] for eid, leaf in leaves.items()})
    call = lambda: bind_root("observability", ["observability:base", "observability:signals"], dict(S12), envelopes,
                             {}, **kwargs)
    return call, (world, envelopes, kwargs), ready


# ---- DEP-20 E066 single edge (P2_OPS of part 8; part 3 §5 DEP-20) ----
def NT_ops_variant(design_edit=None, purposes=None, owner_pair=None):
    """NT_ops_world with one operations_design / owner-row change; purposes and key_consumers kept consistent."""
    g = NT_selection(False)
    design = deepcopy(NT_OPS_FULL)
    if design_edit is not None:
        design_edit(design)
    ops = NT_row("ops-automation", {"operations_design": design, "ssm_runbooks": None},
                 NT_OPS_PURPOSES_FULL if purposes is None else purposes)
    if owner_pair is not None:
        ops["source_commit"], ops["source_tree"] = owner_pair
    rows = {"observability": NT_row("observability", NT_obs_conf(False), []), "ops-automation": ops}
    profile = NT_profile(g, NT_OPS_ROOTS, NT_OPS_PHASES, (), [], rows, "UNIT-A01-OPS", False)
    return NT_world(g, profile, rows, [], "E100", ("E101",))


def NT_e066_leaf(world, snapshot_map=None, machines=None):
    sm = [NT_SM] if machines is None else list(machines)
    payload = {"event_bus_arn": NT_BUS, "state_machine_arns": sm, "tables": dict(NT_TABLES)}
    mapping = {"approval_readback": sm[0]} if snapshot_map is None else snapshot_map
    snapshot = {"operations_reference_candidate": {"operations_ref": {
        "event_bus_arn": NT_BUS, "state_machine_arns": mapping, "tables": dict(NT_TABLES)}}}
    return NT_leaf("E066", world["selection"], payload, snapshot, payload, payload)


def NT_e066_call(world=None, snapshot_map=None, machines=None, edge="E101", extra_reviewed=None):
    world = NT_ops_world() if world is None else world
    leaf = NT_e066_leaf(world, snapshot_map, machines)
    subject, ready = NT_subject(leaf, NT_pbh(world))

    def hook(context):
        if extra_reviewed is not None:
            commit, tree = extra_reviewed
            context["reviewed_commits"].append(commit)
            context["reviewed_commit_trees"][commit] = tree
        NT_register(context, leaf, subject)
    po100, raw, anchor = NT_seal(world, NT_OPS_CFG, hook)
    po = po100 if edge == "E100" else NT_other_edge(world, po100, edge)
    kwargs = dict(consumer_phase="ops-automation:dispatch", expected_scope=dict(S12), context_bytes=raw,
                  context_digest=anchor, now=N12, producer_snapshot_bytes=leaf["snapshot_bytes"],
                  profile_observation=po, dependency_observation=leaf["docs"])
    return (lambda: bind_edge("E066", leaf["envelope_bytes"], **kwargs)), (world, kwargs), ready


# ---- DEP-19 E071 MWAA owner fixture and the E071 + E072 world (parts 3 §5 and 7 §7) ----
LFG_MWAA_PHASES = ["technology-selection:resolved", "artifactory:selection-bound", "data-warehouse:selection-bound",
                   "data-warehouse:mwaa-ready", "platform-addons:selection-bound", "platform-addons:workloads",
                   "data-warehouse:dag"]


def LFG_mwaa_world():
    profile = _p1(G12)
    _with_root(profile, "data-warehouse")
    _with_root(profile, "platform-addons")
    profile["selected_phases"] = list(LFG_MWAA_PHASES)
    world = _profile_world(G12, profile, None, "E095")
    world["context"]["gate_status"] = dict(LFG_GATES)
    for root in LFG_LINEAGE:
        world["context"]["state_registry"][root] = LFG_STATE(root)
    return world


LF71_OWNER = "135792468013"
LF71_BUCKET = "arn:aws:s3:::unitpf-dev-mwaa-dags"
LF71_EXEC = "arn:aws:iam::%s:role/unitpf-dev-mwaa-exec" % LFG_ACCT
LF71_ENV = "arn:aws:airflow:ca-central-1:%s:environment/unitpf-dev-mwaa" % LFG_ACCT
LF71_MW = {"dag_bucket_arn": LF71_BUCKET, "environment_arn": LF71_ENV, "execution_role_arn": LF71_EXEC}
LF71_DAG, LF71_STARTUP, LF71_REQ = "dags", "startup/startup.sh", "requirements/requirements.txt"
LF71_FILES = ("warehouse_dbt.py", "warehouse_dbt_discovery.py", "warehouse_dbt_deployment.py")
LF71_CODE = ["%s/%s" % (LF71_DAG, f) for f in LF71_FILES]
LF71_PKG = LF71_DAG + "/warehouse-dbt.package.json"
LF71_PROT = {"deny_insecure_transport": True, "block_public_acls": True, "ignore_public_acls": True,
             "block_public_policy": True, "restrict_public_buckets": True, "versioning": "Enabled",
             "object_ownership": "BucketOwnerEnforced", "encryption": "AES256", "deletion_protected": True}
LF71_OWN_REFS = ["EV-E071-OWN-REQ", "EV-E071-OWN-PLAN", "EV-E071-OWN-RCPT", "EV-E071-OWN-RB"]


def LF71_roles():
    return {"Code": "arn:aws:iam::%s:role/unitpf-dev-dag-code-writer" % LFG_ACCT,
            "Trust": "arn:aws:iam::%s:role/unitpf-dev-dag-trust-writer" % LFG_ACCT,
            "Package": "arn:aws:iam::%s:role/unitpf-dev-dag-package-writer" % LFG_ACCT}


def LF71_objects():
    return {k: {"version_id": "v1-%02d-immutable" % i, "sha256": LFG_H("%x" % (i + 1))}
            for i, k in enumerate([*LF71_CODE, LF71_STARTUP, LF71_REQ, LF71_PKG])}


def LF_E071_FIXTURE(pbh, roles_edit=None, objects_edit=None, statements_edit=None, receipt_edit=None,
                    snapshot_edit=None, own_edit=None):
    """E071 leaf with its external MWAA bucket-owner documents (B:4779-4890), values of part 3 §5 DEP-19.

    Every edit changes one raw value before the dependent bytes, raw hashes and records are derived."""
    roles, objects = LF71_roles(), LF71_objects()
    if roles_edit is not None:
        roles_edit(roles)
    if objects_edit is not None:
        objects_edit(objects)
    dest = {"Code": ["%s/%s" % (LF71_BUCKET, p) for p in LF71_CODE], "Trust": ["%s/%s" % (LF71_BUCKET, LF71_STARTUP)],
            "Package": ["%s/%s" % (LF71_BUCKET, LF71_PKG)]}
    deny = {"Effect": "Deny", "Principal": "*"}
    required = [dict(deny, Sid="RejectUnassignedDagPublisher", Action="s3:PutObject",
                     Resource="%s/%s/*" % (LF71_BUCKET, LF71_DAG),
                     Condition={"ArnNotEquals": {"aws:PrincipalArn": [roles["Code"], roles["Package"]]}}),
                dict(deny, Sid="RejectRemovalAndReplication",
                     Resource=["%s/%s/*" % (LF71_BUCKET, LF71_DAG), *dest["Trust"]],
                     Action=["s3:DeleteObject", "s3:DeleteObjectVersion", "s3:ReplicateObject",
                             "s3:ReplicateDelete"])]
    ident = {}
    for name, objs in dest.items():
        principal = {"aws:PrincipalArn": roles[name]}
        required += [dict(deny, Sid="Reject%sWritesOutsideExactObjects" % name, Action="s3:*", NotResource=objs,
                          Condition={"ArnEquals": principal}),
                     dict(deny, Sid="RejectOther%sPublishers" % name, Action="s3:PutObject", Resource=objs,
                          Condition={"ArnNotEquals": principal}),
                     dict(deny, Sid="%sPutOnly" % name, NotAction="s3:PutObject", Resource=objs,
                          Condition={"ArnEquals": principal})]
        ident[roles[name]] = {"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Action": "s3:PutObject", "Resource": objs},
            {"Effect": "Deny", "Action": "s3:*", "NotResource": objs},
            {"Effect": "Deny", "NotAction": "s3:PutObject", "Resource": "*"}]}
    tls = {"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "s3:*",
           "Resource": [LF71_BUCKET, LF71_BUCKET + "/*"], "Condition": {"Bool": {"aws:SecureTransport": "false"}}}
    statements = [tls, *required]
    if statements_edit is not None:
        statements_edit(statements)
    applied = json.dumps({"Version": "2012-10-17", "Statement": statements}, sort_keys=True)
    plan = {"schema": "warehouse-dbt-publication-plan-v1", "scope": dict(S12), "source_bucket_arn": LF71_BUCKET,
            "dag_s3_path": LF71_DAG, "startup_script_s3_path": LF71_STARTUP, "package_s3_key": LF71_PKG,
            "package_local_path": "/usr/local/airflow/dags/warehouse-dbt.package.json", "writer_roles": roles,
            "destinations": dest,
            "code_sha256": {f: objects["%s/%s" % (LF71_DAG, f)]["sha256"] for f in LF71_FILES},
            "bucket_policy": {"Version": "2012-10-17", "Statement": statements[1:]},
            "writer_identity_policies": ident}
    plan_b = _encode(plan)
    request = {"schema": "mwaa-external-bucket-owner-v1", "bucket_arn": LF71_BUCKET, "owner_account_id": LF71_OWNER,
               "deployment_scope": dict(S12), "publication_plan_sha256": _sha(plan_b), "writer_roles": roles,
               "execution_role_arn": LF71_EXEC, "objects": objects, "dag_s3_path": LF71_DAG,
               "required_protections": dict(LF71_PROT)}
    request_b = _encode(request)
    receipt = {"subject": deepcopy(request), "status": "APPLIED_APPROVED", "approval_ref": "AP-E071-OWN",
               "observed_current_objects": deepcopy(objects), "observed_protections": dict(LF71_PROT),
               "checked_at": "2026-12-01T12:00:00Z", "valid_until": "2026-12-01T12:20:00Z",
               "applied_policy_json": applied, "applied_policy_sha256": hashlib.sha256(applied.encode()).hexdigest()}
    if receipt_edit is not None:
        receipt_edit(receipt)
    receipt_b = _encode(receipt)
    owner_readback = {"source_commit": C12, "source_tree": T12, "state_identity": LFG_STATE("data-warehouse"),
                      "payload_sha256": _canon(LF71_MW), "scope": dict(S12), "environment_arn": LF71_ENV,
                      "bucket_arn": LF71_BUCKET, "owner_account_id": LF71_OWNER, "execution_role_arn": LF71_EXEC,
                      "owner_request_raw_sha256": _sha(request_b), "approved_external_owner_receipt_sha256":
                      _sha(receipt_b), "publication_plan_raw_sha256": _sha(plan_b), "current_objects":
                      deepcopy(objects), "current_protections": dict(LF71_PROT),
                      "applied_policy_sha256": receipt["applied_policy_sha256"],
                      "requirements_s3_path": LF71_REQ,
                      "startup_script_s3_object_version": objects[LF71_STARTUP]["version_id"],
                      "requirements_s3_object_version": objects[LF71_REQ]["version_id"]}
    owner_readback_b = _encode(owner_readback)
    # E071 body: envelope, snapshot, consumer input and source readback (part 1 §1.4 shape)
    name, version, producer, consumer, _, _, selector, target = LF_LEGACY_LEDGER["E071"]
    snapshot = {"candidate_resources": {"mwaa_environment": {"mwaa_reference_candidate": deepcopy(LF71_MW)}}}
    if snapshot_edit is not None:
        snapshot_edit(snapshot)
    state = LFG_STATE("data-warehouse")
    party = lambda phase: {"root": phase.split(":")[0], "phase": phase}
    envelope = {"schema_version": 2, "interface_id": name, "interface_version": version, "producer": party(producer),
                "consumer": party(consumer), "source_commit": C12, "source_tree": T12,
                "deployment_scope": dict(S12), "resource_scope": dict(S12), "state_identity": deepcopy(state),
                "selection_payload_sha256": _canon(G12), "issued_at": ISSUED12, "expires_at": EXPIRES12,
                "approval_ref": "AP-E071", "evidence_refs": ["EV-E071-SNAP", "EV-E071-IN", "EV-E071-RB"],
                "readiness": {"state": "READY", "open_gates": []}, "evidence_class": "OFFLINE",
                "payload": deepcopy(LF71_MW), "payload_sha256": _canon(LF71_MW)}
    output, *path = selector.split(".")
    readback = {"source_commit": C12, "source_tree": T12, "state_identity": deepcopy(state),
                "payload_sha256": _canon(LF71_MW), "scope": dict(S12), "output_name": output, "output_path": path,
                "projection_sha256": _canon(LF71_MW), "details": deepcopy(LF71_MW)}
    consumer_input = {"scope": dict(S12), "input_name": target, "fields": deepcopy(LF71_MW), "consumer_commit": C12,
                      "consumer_tree": T12}
    snap_b, in_b, rb_b = _encode(snapshot), _encode(consumer_input), _encode(readback)
    docs = {"consumer_input_bytes": in_b, "consumer_input_raw_sha256": _sha(in_b),
            "source_readback_bytes": rb_b, "source_readback_raw_sha256": _sha(rb_b)}
    own = {"owner_request_bytes": request_b, "owner_request_raw_sha256": _sha(request_b),
           "publication_plan_bytes": plan_b, "publication_plan_raw_sha256": _sha(plan_b),
           "owner_receipt_bytes": receipt_b, "owner_receipt_raw_sha256": _sha(receipt_b),
           "owner_readback_bytes": owner_readback_b, "owner_readback_raw_sha256": _sha(owner_readback_b),
           "owner_approval_ref": "AP-E071-OWN", "owner_evidence_refs": list(LF71_OWN_REFS)}
    raw = {"request": _sha(request_b), "plan": _sha(plan_b), "receipt": _sha(receipt_b),
           "readback": _sha(owner_readback_b)}
    if own_edit is not None:
        own_edit(own, docs)
    docs["mwaa_owner_observation"] = own
    owner_subject = {"source_commit": C12, "source_tree": T12, "state_identity": deepcopy(state),
                     "payload_sha256": _canon(LF71_MW), "kind": "mwaa-external-owner-offline-v1", "scope": dict(S12),
                     "edge_id": "E071", "bucket_arn": LF71_BUCKET, "owner_account_id": LF71_OWNER,
                     "owner_request_raw_sha256": raw["request"], "publication_plan_raw_sha256": raw["plan"],
                     "owner_receipt_raw_sha256": raw["receipt"], "owner_readback_raw_sha256": raw["readback"],
                     "interface_id": name, "interface_version": version, "producer": party(producer),
                     "consumer": party(consumer), "selection_payload_sha256": _canon(G12),
                     "profile_binding_sha256": pbh, "consumer_commit": C12, "consumer_tree": T12}
    identity = {"source_commit": C12, "source_tree": T12, "state_identity": deepcopy(state),
                "payload_sha256": _canon(LF71_MW), "selection_payload_sha256": _canon(G12),
                "profile_binding_sha256": pbh, "consumer_commit": C12, "consumer_tree": T12,
                "snapshot_raw_sha256": _sha(snap_b), "input_name": target, "input_sha256": _canon(consumer_input),
                "consumer_input_raw_sha256": _sha(in_b), "source_readback_raw_sha256": _sha(rb_b),
                "details_sha256": _canon(LF71_MW), "mwaa_owner_binding_sha256": _canon(owner_subject),
                "owner_approval_ref": "AP-E071-OWN", "owner_evidence_refs": sorted(LF71_OWN_REFS),
                "owner_request_raw_sha256": raw["request"], "publication_plan_raw_sha256": raw["plan"],
                "owner_receipt_raw_sha256": raw["receipt"], "owner_readback_raw_sha256": raw["readback"],
                "prerequisite_bindings_sha256": None}
    subject = dict(kind="dependent-source-input-offline-v1", edge_id="E071", scope=dict(S12), interface_id=name,
                   interface_version=version, producer=party(producer), consumer=party(consumer), **deepcopy(identity))
    record = lambda subj, value: {"subject": deepcopy(subj), "scope": dict(S12), "class": "OFFLINE",
                                  "status": "VERIFIED", "expires_at": EXPIRES12, "sha256": value}
    approvals = {"AP-E071": {"status": "APPROVED", "scope": dict(S12), "subject": deepcopy(subject),
                             "expires_at": EXPIRES12},
                 "AP-E071-OWN": {"status": "APPROVED", "scope": dict(S12), "subject": deepcopy(owner_subject),
                                 "expires_at": EXPIRES12}}
    evidence = {"EV-E071-SNAP": record(subject, _sha(snap_b)), "EV-E071-IN": record(subject, _sha(in_b)),
                "EV-E071-RB": record(subject, _sha(rb_b))}
    evidence.update({ref: record(owner_subject, raw[key])
                     for ref, key in zip(LF71_OWN_REFS, ("request", "plan", "receipt", "readback"))})
    expected = dict(status="READY_OFFLINE", activation_permitted=False, edge="E071", **identity)
    return {"env_bytes": _encode(envelope), "snap_bytes": snap_b, "docs": docs, "approvals": approvals,
            "evidence": evidence, "expected": expected}


def LF_e071_call(**edits):
    """Single public bind_edge of E071 in LFG_mwaa_world (main selection edge E095)."""
    world = LFG_mwaa_world()
    pbh = _canon(_profile_subject(world, _encode(world["profile"])))
    e71 = LF_E071_FIXTURE(pbh, **edits)

    def add71(context):
        context["approvals"].update(deepcopy(e71["approvals"]))
        context["evidence_catalog"].update(deepcopy(e71["evidence"]))
    fx = LFG_build(world=world, extra_hook=add71)
    kwargs = dict(consumer_phase="data-warehouse:dag", expected_scope=dict(S12), context_bytes=fx["context_bytes"],
                  context_digest=fx["context_digest"], now=N12, producer_snapshot_bytes=e71["snap_bytes"],
                  profile_observation=dict(fx["po"]["E095"]), dependency_observation=deepcopy(e71["docs"]))
    return (lambda: B.bind_edge("E071", e71["env_bytes"], **kwargs)), kwargs, e71, fx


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
        with self.subTest(case_id="BND-01.catalog_raw_identity"):
            world = _sel_world()
            world["context"]["catalog_anchors"]["infra/catalog/interfaces/contracts.json"]["raw_sha256"] = "0" * 64
            kwargs = _edge_kwargs(world)
            envelope = _encode(world["envelope"])
            _refused(self, "catalog-raw-identity", lambda: bind_edge("E093", envelope, **kwargs), world, kwargs)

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
# Constructed (DUET-12A-R1..R4): case_ids BND-01..14, PRF-01..04, DEP-01..20 and HX-01..08.
# BND-15/16 carry no case_id in this file. What stays held is listed in each class docstring
# ("Held / not implemented"): BND-16 actor positive; DEP-04 normal audit route; DEP-17 full
# traversal / teardown (12B); DEP-18 / DEP-20 helix-feedback (B:4593-4594); E033/E035 key-consumer
# positive, DEP-18 signal-topic / telemetry-key and Helix E138/E139 group READY (B:4092);
# DEP-20 p1_profile; HX-04 authenticity positive; HX-07 independent-authority positive.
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
    """Generation, catalog and bundle checks of the binder (BND).

    Implemented: BND-02, BND-03, BND-05, BND-08 (wrapped generation-input-invalid), BND-13, BND-14 with an
    A01-local bundle fixture; BND-01 catalog raw identity is a subTest of DraftBindings.
    Held / not implemented: BND-16 actor positive (held, decided).
    Tests: NOT EXECUTED (written without running; Runtime NOT VERIFIED; Activation BLOCKED)."""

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

    def test_bnd_02(self):
        """BND-02 strict E093 generation (part 1 §2.2)."""
        world = _sel_world()
        kwargs = _edge_kwargs(world)
        envelope, snapshot = _encode(world["envelope"]), kwargs["producer_snapshot_bytes"]
        expected = {"status": "READY_OFFLINE", "edge": "E093", "payload": G12, "activation_permitted": False,
                    "source_commit": C12, "source_tree": T12, "payload_sha256": _canon(G12), "state_identity": SEL_STATE}
        with self.subTest(case_id="BND-02.bind_edge"):
            result = _unchanged(self, lambda: bind_edge("E093", envelope, **kwargs), world, kwargs)
            self.assertEqual(result, expected)
            self.assertIs(result["activation_permitted"], False)
        with self.subTest(case_id="BND-02.bind_producer_output"):
            output_kwargs = {k: v for k, v in kwargs.items() if k != "producer_snapshot_bytes"}
            self.assertEqual(_unchanged(self, lambda: bind_producer_output("E093", snapshot, envelope, **output_kwargs),
                                        world, output_kwargs), expected)
        with self.subTest(case_id="BND-02.selection_payload_digest_added"):
            world = _sel_world()
            world["envelope"]["selection_payload_sha256"] = _canon(G12)
            kwargs = _edge_kwargs(world)
            envelope = _encode(world["envelope"])
            _refused(self, "generation-envelope", lambda: bind_edge("E093", envelope, **kwargs), world, kwargs)

    def test_bnd_05(self):
        """BND-05 reviewed source commit/tree identity (part 1 §2.3)."""
        with self.subTest(case_id="BND-05.reviewed_c_t"):
            world = _sel_world()
            kwargs = _edge_kwargs(world)
            result = _unchanged(self, lambda: bind_edge("E093", _encode(world["envelope"]), **kwargs), world, kwargs)
            self.assertEqual(result["status"], "READY_OFFLINE")
            self.assertEqual(result["source_tree"], T12)

        def tree_other_hex(world):
            world["envelope"]["source_tree"] = "1" * 40

        def tree_absent(world):
            del world["envelope"]["source_tree"]

        def tree_null(world):
            world["envelope"]["source_tree"] = None

        def tree_map_missing(world):
            world["context"]["reviewed_commit_trees"] = {}

        def unknown_commit(world):
            world["envelope"]["source_commit"] = "2" * 40

        def approved_tree_only(world):
            world["context"]["approvals"]["AP-SEL-093"]["subject"]["source_tree"] = "1" * 40

        cases = (("BND-05.tree_other_hex", tree_other_hex, "unreviewed-source-tree"),
                 ("BND-05.tree_absent", tree_absent, "unreviewed-source-tree"),
                 ("BND-05.tree_null", tree_null, "schema-or-clock"),
                 ("BND-05.tree_map_missing", tree_map_missing, "unreviewed-source-tree"),
                 ("BND-05.unknown_commit", unknown_commit, "unreviewed-producer"),
                 ("BND-05.approved_tree_only", approved_tree_only, "approval-scope-or-freshness"))
        for case_id, change, reason in cases:
            with self.subTest(case_id=case_id):
                world = _sel_world()
                change(world)
                kwargs = _edge_kwargs(world)
                _refused(self, reason, lambda: bind_edge("E093", _encode(world["envelope"]), **kwargs), world, kwargs)

    def test_bnd_08(self):
        """BND-08 named producer output: legacy KEEP and strict E093 (part 1 §2.4)."""
        raw = self.raw()
        args = dict(consumer_phase="database:protected", expected_scope=self.scope, context_bytes=raw,
                    context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
        with self.subTest(case_id="BND-08.legacy_empty"):
            self.assertEqual(bind_producer_output("E061", {}, self.env, **args),
                             {"status": "BLOCKED", "reason": "producer-output-missing"})
        with self.subTest(case_id="BND-08.legacy_other_ignored"):
            outcome = bind_producer_output("E061", {"database-ref": self.env["payload"], "other": "ignored"}, self.env, **args)
            self.assertEqual(outcome, {"status": "READY_OFFLINE", "edge": "E061", "payload": self.env["payload"]})
        with self.subTest(case_id="BND-08.legacy_identity"):
            self.assertReason("producer-output-identity", bind_producer_output, "E061",
                              {"database-ref": dict(self.env["payload"], port=4444)}, self.env, **args)

        def strict(world):
            kwargs = {k: v for k, v in _edge_kwargs(world).items() if k != "producer_snapshot_bytes"}
            return _encode(world["snapshot"]), _encode(world["envelope"]), kwargs

        with self.subTest(case_id="BND-08.strict_ready"):
            world = _sel_world()
            outputs, envelope, kwargs = strict(world)
            self.assertEqual(_unchanged(self, lambda: bind_producer_output("E093", outputs, envelope, **kwargs),
                                        world, kwargs),
                             {"status": "READY_OFFLINE", "edge": "E093", "payload": G12, "activation_permitted": False,
                              "source_commit": C12, "source_tree": T12, "payload_sha256": _canon(G12),
                              "state_identity": SEL_STATE})
        with self.subTest(case_id="BND-08.strict_none"):
            world = _sel_world()
            _, envelope, kwargs = strict(world)
            self.assertEqual(_unchanged(self, lambda: bind_producer_output("E093", None, envelope, **kwargs),
                                        world, kwargs),
                             {"status": "BLOCKED", "reason": "producer-output-missing"})

        def wrong_key(world):
            world["snapshot"] = {"technology_selection_reference": deepcopy(G12)}

        def extra_key(world):
            world["snapshot"]["extra"] = 1

        def wrapped(world):
            world["snapshot"] = {"selection_reference_candidate": {"value": deepcopy(G12)}}

        def other_valid_selection(world):
            world["snapshot"]["selection_reference_candidate"]["selection"]["and"]["kustomize"] = True

        cases = (("BND-08.strict_wrong_key", wrong_key, "snapshot-shape"),
                 ("BND-08.strict_extra_key", extra_key, "snapshot-shape"),
                 ("BND-08.strict_wrapped", wrapped, "generation-input-invalid"),
                 ("BND-08.strict_other_valid_selection", other_valid_selection, "producer-output-identity"))
        for case_id, change, reason in cases:
            with self.subTest(case_id=case_id):
                world = _sel_world()
                change(world)
                outputs, envelope, kwargs = strict(world)
                _refused(self, reason, lambda: bind_producer_output("E093", outputs, envelope, **kwargs), world, kwargs)

    def test_bnd_13(self):
        """BND-13 selection profile consumer identity and selection anchor (part 1 §2.5)."""
        with self.subTest(case_id="BND-13.p1_bound"):
            world = _profile_world()
            kwargs, subject = _profile_kwargs(world)
            result = _unchanged(self, lambda: B.bind_selection_profile(**kwargs), world, kwargs)
            self.assertEqual(result["status"], "PROFILE_BOUND_OFFLINE")
            self.assertIs(result["activation_permitted"], False)
            self.assertEqual((result["consumer_commit"], result["consumer_tree"]), (C12, T12))
            self.assertEqual(result["selection_payload_sha256"], _canon(G12))
            self.assertEqual(result["profile_binding_sha256"], _canon(subject))
        with self.subTest(case_id="BND-13.consumer_tree"):
            world = _profile_world()
            kwargs, _ = _profile_kwargs(world, consumer_tree="1" * 40)
            _refused(self, "profile-consumer-tree", lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        with self.subTest(case_id="BND-13.profile_selection_hash"):
            world = _profile_world()
            world["profile"]["selection_payload_sha256"] = "0" * 64
            kwargs, _ = _profile_kwargs(world)
            _refused(self, "selection-profile-identity", lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        with self.subTest(case_id="BND-13.anchor_payload_hash"):
            world = _profile_world()
            kwargs, _ = _profile_kwargs(
                world, context_hook=lambda c: c["selection_anchors"][_canon(S12)].update(payload_sha256="0" * 64))
            _refused(self, "selection-anchor", lambda: B.bind_selection_profile(**kwargs), world, kwargs)

        def rekey(c):
            c["selection_anchors"] = {"0" * 64: c["selection_anchors"][_canon(S12)]}

        with self.subTest(case_id="BND-13.anchor_key"):
            world = _profile_world()
            kwargs, _ = _profile_kwargs(world, context_hook=rekey)
            _refused(self, "selection-anchor", lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        with self.subTest(case_id="BND-13.consumer_unreviewed"):
            world = _profile_world()
            kwargs, _ = _profile_kwargs(world, consumer_commit="2" * 40)
            self.assertEqual(_unchanged(self, lambda: B.bind_selection_profile(**kwargs), world, kwargs),
                             {"status": "BLOCKED", "activation_permitted": False,
                              "reason": "profile-consumer-unreviewed"})

    def test_bnd_14(self):
        """BND-14 root readiness: legacy KEEP and strict handoff bundle (part 1 §2.10)."""
        raw = self.raw()
        args = dict(context_bytes=raw, context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
        with self.subTest(case_id="BND-14.legacy_root"):
            result = bind_root("database", ["database:protected"], self.scope, {"E061": self.env},
                               {"backup_database": False}, **args)
            self.assertEqual(result["E061"], {"status": "READY_OFFLINE", "edge": "E061", "payload": self.env["payload"]})
            self.assertEqual(result["E064"], {"status": "NOT_SELECTED"})
        with self.subTest(case_id="BND-14.legacy_unexpected_root_envelope"):
            self.assertReason("unexpected-root-envelope", bind_root, "database", ["database:protected"], self.scope,
                              {"E011": self.env}, {}, **args)

        refused = {"status": "BLOCKED", "activation_permitted": False, "reason": "bundle-observation-refused"}

        def single():
            world = _profile_world()
            kwargs, subject = _profile_kwargs(world)
            review = {k: kwargs[k] for k in REVIEW_KEYS}
            observation = {"context_bytes": kwargs["context_bytes"], "context_digest": kwargs["context_digest"],
                           "consumer_commit": C12, "consumer_tree": T12,
                           "roots": {"artifactory": _bundle_section(review)}}
            return world, subject, review, observation, {"artifactory": ["artifactory:selection-bound"]}

        def two(serial=None):
            profile = _with_root(_p1(profile_id="UNIT-A01-BUNDLE"), "data-streaming", "data-streaming:selection-bound")
            world = _profile_world(profile=profile, extra_edges=("E094",))
            if serial is not None:
                world["envelopes"]["E094"]["state_identity"]["serial"] = serial
            kwargs, subject = _profile_kwargs(world)
            review_a = {k: kwargs[k] for k in REVIEW_KEYS}
            review_d = dict(review_a, edge_id="E094", envelope_bytes=_encode(world["envelopes"]["E094"]))
            observation = {"context_bytes": kwargs["context_bytes"], "context_digest": kwargs["context_digest"],
                           "consumer_commit": C12, "consumer_tree": T12,
                           "roots": {"artifactory": _bundle_section(review_a),
                                     "data-streaming": _bundle_section(review_d)}}
            phases = {"artifactory": ["artifactory:selection-bound"],
                      "data-streaming": ["data-streaming:selection-bound"]}
            return world, subject, review_a, review_d, observation, phases

        def bundle(observation, phases):
            return B.bind_handoff_bundle(expected_scope=dict(S12), root_phases=phases, observation=observation, now=N12)

        with self.subTest(case_id="BND-14.bundle_single_root"):
            world, subject, review, observation, phases = single()
            result = _unchanged(self, lambda: bundle(observation, phases), world, observation, phases)
            body = {"kind": "dependent-handoff-bundle-offline-v1", "scope": S12, "root_phases": phases,
                    "edges": {"E093": _bundle_identity(world["envelope"], review, G12)},
                    "blockers": ["B10_OPERATION_AUTHORIZATION_PENDING"] + BASE_PROFILE_BLOCKERS,
                    "profile_binding_sha256": _canon(subject), "profile_sha256": _canon(world["profile"]),
                    "selection_payload_sha256": _canon(G12), "consumer_commit": C12, "consumer_tree": T12}
            self.assertEqual(result, dict(body, status="BUNDLE_BOUND_OFFLINE", activation_permitted=False,
                                          bundle_sha256=_canon(body),
                                          projections={"E093": {"technology_selection_reference": G12}}, comparisons={},
                                          reserved_refs=["AP-PRF-A01", "AP-SEL-093", "EV-PRF-A01", "EV-SEL-093"]))
        with self.subTest(case_id="BND-14.bundle_two_roots"):
            world, subject, review_a, review_d, observation, phases = two()
            result = _unchanged(self, lambda: bundle(observation, phases), world, observation, phases)
            body = {"kind": "dependent-handoff-bundle-offline-v1", "scope": S12, "root_phases": phases,
                    "edges": {"E093": _bundle_identity(world["envelopes"]["E093"], review_a, G12),
                              "E094": _bundle_identity(world["envelopes"]["E094"], review_d, G12)},
                    "blockers": ["B10_OPERATION_AUTHORIZATION_PENDING"] + BASE_PROFILE_BLOCKERS,
                    "profile_binding_sha256": _canon(subject), "profile_sha256": _canon(world["profile"]),
                    "selection_payload_sha256": _canon(G12), "consumer_commit": C12, "consumer_tree": T12}
            self.assertEqual(result, dict(body, status="BUNDLE_BOUND_OFFLINE", activation_permitted=False,
                                          bundle_sha256=_canon(body),
                                          projections={"E093": {"technology_selection_reference": G12},
                                                       "E094": {"technology_selection_reference": G12}},
                                          comparisons={},
                                          reserved_refs=["AP-PRF-A01", "AP-SEL-093", "AP-SEL-094", "EV-PRF-A01",
                                                         "EV-SEL-093", "EV-SEL-094"]))
        with self.subTest(case_id="BND-14.bundle_unexpected_edge"):
            world, _, review, observation, phases = single()
            self.assertEqual(bundle(deepcopy(observation), phases)["status"], "BUNDLE_BOUND_OFFLINE")
            section = observation["roots"]["artifactory"]
            section["envelopes"]["E094"] = review["envelope_bytes"]
            section["producer_snapshots"]["E094"] = review["producer_snapshot_bytes"]
            self.assertEqual(_unchanged(self, lambda: bundle(observation, phases), world, observation, phases), refused)
        with self.subTest(case_id="BND-14.bundle_sibling_serial"):
            _, _, _, _, observation, phases = two()
            self.assertEqual(bundle(observation, phases)["status"], "BUNDLE_BOUND_OFFLINE")
            world, _, _, _, observation, phases = two(serial=8)
            self.assertEqual(_unchanged(self, lambda: bundle(observation, phases), world, observation, phases), refused)


class BinderProfileCases(unittest.TestCase):
    """Selection profile checks: PRF-01, PRF-02, PRF-04 through bind_selection_profile with fixed P1/P2
    fixtures, and the PRF-03 direct part (_predicate_status with test-local inputs).
    Tests: NOT EXECUTED (written without running; Runtime NOT VERIFIED; Activation BLOCKED)."""

    ROOTS = {"network": {}, "platform": {}, "observability": {}, "ops-automation": {}, "registry": {}}
    PROPERTIES = {"flags": {"properties": {"observability.profile": {"enum": ["cloudwatch", "datadog", None]}}},
                  "identity_sources": {"additionalProperties": {"enum": ["sso", "oidc", "PENDING"]}},
                  "backend_modes": {"additionalProperties": {"enum": ["LOCAL", "S3"]}}}
    CAPABILITIES = {"key_consumers": {"observability": "OPEN", "ops-automation": "OPEN", "platform": "OPEN",
                                      "registry": "NEW_PURPOSES_ONLY registry-signing"}}
    ROUTES = {"helix": {}, "pagerduty": {}}

    def setUp(self):
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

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

    def p1_result(self, world, **expected):
        kwargs, subject = _profile_kwargs(world)
        result = _unchanged(self, lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        self.assertEqual(result["status"], "PROFILE_BOUND_OFFLINE")
        self.assertIs(result["activation_permitted"], False)
        return result, subject

    def test_prf_01(self):
        """PRF-01 public P1 profile binding (part 1 §2.7); ledger literals are copied constants."""
        with self.subTest(case_id="PRF-01.ledger_counts"):
            self.assertEqual(sum(name.startswith("access_") for name in PREDICATE_GATES), 16)
            self.assertEqual(sum(name.startswith("s3_") for name in PREDICATE_GATES), 19)
            self.assertEqual(sum(name.startswith("cmk_") for name in PREDICATE_GATES), 16)
            self.assertEqual(len(PREDICATE_GATES), 71)
            self.assertEqual(len(EDGE_LEDGER), 140)
        with self.subTest(case_id="PRF-01.p1_bound"):
            world = _profile_world()
            kwargs, subject = _profile_kwargs(world)
            result = _unchanged(self, lambda: B.bind_selection_profile(**kwargs), world, kwargs)
            self.assertEqual(result, {
                "status": "PROFILE_BOUND_OFFLINE", "activation_permitted": False,
                "profile_binding_sha256": _canon(subject), "profile_sha256": _canon(world["profile"]),
                "selection_payload_sha256": _canon(G12), "consumer_commit": C12, "consumer_tree": T12,
                "legacy_projection": LEGACY_P1, "roots_selected": ["technology-selection", "artifactory"],
                "selected_phases": ["technology-selection:resolved", "artifactory:selection-bound"],
                "capabilities": P1_CAPABILITIES, "predicates": _p1_predicates(), "edges": _p1_edges(),
                "blockers": BASE_PROFILE_BLOCKERS})
        datadog = deepcopy(G12)
        datadog["selection"]["or"]["apm"] = "datadog"
        with self.subTest(case_id="PRF-01.alternate_datadog"):
            world = _profile_world(datadog, profile=_p1(datadog, flags=dict(P1_FLAGS, **{"observability.profile": "datadog"})))
            result, _ = self.p1_result(world)
            self.assertEqual(result["legacy_projection"],
                             {"observability_profile": "datadog", "observability_profile_supported": True,
                              "observability_amp": False, "database_engine": "rds"})
            self.assertEqual(result["blockers"],
                             ["B10_PROFILE_ACTIVATION_PENDING", "M2A_PENDING", "O23_ROUTE_CONTEXT_REQUIRED",
                              "Q3_ACTIVATION_PENDING", "VPC_FIREWALL_DISABLED_ROUTE_BLOCKED"])
            self.assertEqual(result["predicates"], _p1_predicates())
            self.assertEqual(result["edges"], _p1_edges())
        with self.subTest(case_id="PRF-01.flag_mismatch"):
            world = _profile_world(datadog, profile=_p1(datadog))
            kwargs, _ = _profile_kwargs(world)
            _refused(self, "selection-profile-flag-mismatch", lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        with self.subTest(case_id="PRF-01.duplicate_phase"):
            world = _profile_world()
            world["profile"]["selected_phases"].append("artifactory:selection-bound")
            kwargs, _ = _profile_kwargs(world)
            _refused(self, "generation-input-invalid", lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        with self.subTest(case_id="PRF-01.duplicate_phase_private"):
            edges, _, roots = catalog()[:3]
            profile = _p1()
            profile["selected_phases"].append("artifactory:selection-bound")
            _refused(self, "selection-profile-inventory", lambda: B._profile_inventory(profile, edges, roots, "E093"),
                     profile)
        with self.subTest(case_id="PRF-01.phase_order"):
            world = _profile_world()
            world["profile"]["selected_phases"] = ["artifactory:selection-bound", "technology-selection:resolved"]
            kwargs, _ = _profile_kwargs(world)
            _refused(self, "selection-phase-order", lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        for environment in ("stg", "prod"):
            with self.subTest(case_id="PRF-01.environment_" + environment):
                world = _profile_world()
                kwargs, _ = _profile_kwargs(world, expected_scope=dict(S12, environment=environment))
                self.assertEqual(_unchanged(self, lambda: B.bind_selection_profile(**kwargs), world, kwargs),
                                 {"status": "BLOCKED", "activation_permitted": False,
                                  "reason": "selection-environment-unregistered"})

    def test_prf_02(self):
        """PRF-02 P2 minimal independent profile with notification inventory (part 1 §2.8)."""
        with self.subTest(case_id="PRF-02.p2_bound"):
            world = _profile_world(profile=_p2(), inventory=_inventory())
            kwargs, subject = _profile_kwargs(world)
            inventory_bytes = kwargs["notification_inventory_bytes"]
            result = _unchanged(self, lambda: B.bind_selection_profile(**kwargs), world, kwargs)
            self.assertEqual(result, {
                "status": "PROFILE_BOUND_OFFLINE", "activation_permitted": False,
                "profile_binding_sha256": _canon(subject), "profile_sha256": _canon(world["profile"]),
                "selection_payload_sha256": _canon(G12), "consumer_commit": C12, "consumer_tree": T12,
                "legacy_projection": LEGACY_P1, "roots_selected": ["technology-selection", "artifactory"],
                "selected_phases": ["technology-selection:resolved", "artifactory:selection-bound"],
                "capabilities": P1_CAPABILITIES, "predicates": _p1_predicates(version=2), "edges": _p1_edges(),
                "blockers": BASE_PROFILE_BLOCKERS,
                "notification_inventory_raw_sha256": _sha(inventory_bytes),
                "notification_inventory_sha256": _canon(world["inventory"]),
                "notification_key_plan": {"notification_routes": [], "key_consumers": {}}})
        with self.subTest(case_id="PRF-02.v2_inventory_none"):
            world = _profile_world(profile=_p2(), inventory=_inventory())
            kwargs, _ = _profile_kwargs(world, notification_inventory_bytes=None)
            _refused(self, "profile-inventory", lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        with self.subTest(case_id="PRF-02.v1_inventory_explicit"):
            world = _profile_world()
            kwargs, _ = _profile_kwargs(world, notification_inventory_bytes=_encode(_inventory()),
                                        notification_inventory_raw_sha256=_sha(_encode(_inventory())))
            _refused(self, "unexpected-notification-inventory", lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        cases = (
            ("PRF-02.inventory_evidence_missing",
             dict(context_hook=lambda c: c["evidence_catalog"]["EV-PRF-INV"].update(sha256="0" * 64)),
             "profile-inventory-evidence"),
            ("PRF-02.inventory_evidence_ref_dropped", dict(profile_evidence_refs=["EV-PRF-A01"]),
             "profile-inventory-evidence"),
            ("PRF-02.refs_reuse_approval", dict(profile_approval_ref="AP-SEL-093"), "profile-refs"),
            ("PRF-02.refs_reuse_evidence", dict(profile_evidence_refs=["EV-SEL-093", "EV-PRF-INV"]), "profile-refs"))
        for case_id, changes, reason in cases:
            with self.subTest(case_id=case_id):
                world = _profile_world(profile=_p2(), inventory=_inventory())
                kwargs, _ = _profile_kwargs(world, **changes)
                _refused(self, reason, lambda: B.bind_selection_profile(**kwargs), world, kwargs)
        with self.subTest(case_id="PRF-02.inventory_extra_root"):
            world = _profile_world(profile=_p2(), inventory=_inventory())
            world["inventory"]["roots"] = {"observability": {}}
            kwargs, _ = _profile_kwargs(world)
            _refused(self, "notification-roots", lambda: B.bind_selection_profile(**kwargs), world, kwargs)

    def test_prf_04(self):
        """PRF-04 public edge/predicate/blocker dispositions bound through E093 (part 1 §2.9)."""
        with self.subTest(case_id="PRF-04.inactive_consumer"):
            result, _ = self.p1_result(_profile_world())
            self.assertEqual(result["edges"]["E094"], {"status": "INACTIVE_CONSUMER", "predicate_status": "TRUE",
                                                       "gates": ["V-01"]})
            self.assertEqual(result["edges"]["E031"], {"status": "INACTIVE_CONSUMER", "predicate_status": "FALSE",
                                                       "gates": ["B-05", "V-01"]})
        database = _with_root(_p1(), "database", "database:selection-bound", "database:protected")
        result, _ = self.p1_result(_profile_world(profile=database))
        with self.subTest(case_id="PRF-04.missing_producer"):
            self.assertEqual(result["edges"]["E061"], {"status": "BLOCKED_MISSING_PRODUCER",
                                                       "predicate_status": "TRUE", "gates": ["V-01"]})
            self.assertEqual(result["edges"]["E096"], {"status": "REQUIRED_SELECTED", "predicate_status": "TRUE",
                                                       "gates": ["V-01"]})
            self.assertEqual(result["blockers"],
                             ["B10_PROFILE_ACTIVATION_PENDING", "DEPENDENCY_PRODUCER_MISSING",
                              "DEPENDENT_INTERFACE_BINDING_PENDING", "M2A_PENDING", "Q3_ACTIVATION_PENDING"])
        with self.subTest(case_id="PRF-04.false_not_selected"):
            self.assertEqual(result["edges"]["E064"], {"status": "NOT_SELECTED", "predicate_status": "FALSE",
                                                       "gates": ["B-04", "B-05", "V-01"]})
            self.assertEqual(result["predicates"]["backup_database"],
                             {"status": "FALSE", "reasons": [], "gates": ["B-04", "B-05"]})

        companion_blockers = ["B10_PROFILE_ACTIVATION_PENDING", "DEPENDENCY_SOURCE_COMPANION_PENDING",
                              "DEPENDENT_INTERFACE_BINDING_PENDING", "M2A_PENDING", "Q3_ACTIVATION_PENDING"]

        def observability_world(version):
            phases = ("observability", "observability:selection-bound", "observability:base", "observability:signals")
            if version == 2:
                profile = _with_root(_p2(), *phases)
                row = {"root_id": "observability", "source_commit": C12, "source_tree": T12,
                       "configuration_projection": dict(OBS_CONF), "configuration_projection_sha256": _canon(OBS_CONF),
                       "resource_purposes": [], "producer_state_identity": dict(OBS_STATE)}
                world = _profile_world(profile=profile, inventory=_inventory(roots={"observability": row}))
            else:
                world = _profile_world(profile=_with_root(_p1(), *phases))
            world["context"]["state_registry"]["observability"] = dict(OBS_STATE)
            return world

        with self.subTest(case_id="PRF-04.notification_companion_missing"):
            result, _ = self.p1_result(observability_world(2))
            self.assertEqual(result["edges"]["E065"], {"status": "BLOCKED_PREDICATE", "predicate_status": "BLOCKED",
                                                       "gates": ["V-01"]})
            self.assertEqual(result["edges"]["E100"], {"status": "REQUIRED_SELECTED", "predicate_status": "TRUE",
                                                       "gates": list(EDGE_LEDGER["E100"][1])})
            for eid in ("E033", "E034", "E086", "E136", "E137", "E138", "E140"):
                self.assertEqual(result["edges"][eid], {"status": "NOT_SELECTED", "predicate_status": "FALSE",
                                                        "gates": list(EDGE_LEDGER[eid][1])}, eid)
            self.assertEqual(result["blockers"], companion_blockers)
        with self.subTest(case_id="PRF-04.notification_v1_not_current"):
            result, _ = self.p1_result(observability_world(1))
            self.assertEqual(result["edges"]["E065"], {"status": "BLOCKED_PREDICATE", "predicate_status": "BLOCKED",
                                                       "gates": ["V-01"]})
            self.assertEqual(result["blockers"], companion_blockers)

        argo_blockers = ["B10_PROFILE_ACTIVATION_PENDING", "DEPENDENCY_EVIDENCE_GATE_PENDING",
                         "DEPENDENCY_PRODUCER_MISSING", "DEPENDENT_INTERFACE_BINDING_PENDING", "M2A_PENDING",
                         "Q3_ACTIVATION_PENDING"]
        flux = deepcopy(G12)
        flux["selection"]["or"]["gitops"] = "flux_cd"
        for case_id, selection in (("PRF-04.e060_argo", G12), ("PRF-04.e060_flux", flux)):
            with self.subTest(case_id=case_id):
                profile = _with_root(_p1(selection), "platform-addons", "platform-addons:selection-bound",
                                     "platform-addons:argo-ready", "platform-addons:workloads")
                result, _ = self.p1_result(_profile_world(selection, profile=profile))
                if selection is G12:
                    self.assertEqual(result["edges"]["E060"], {"status": "REQUIRED_SELECTED", "predicate_status": "TRUE",
                                                               "gates": ["V-01", "V-02"]})
                    self.assertEqual(result["predicates"]["managed_argo"],
                                     {"status": "TRUE", "reasons": [], "gates": ["V-02"]})
                else:
                    self.assertEqual(result["edges"]["E060"], {"status": "NOT_SELECTED", "predicate_status": "FALSE",
                                                               "gates": ["V-01", "V-02"]})
                    self.assertEqual(result["predicates"]["managed_argo"]["status"], "FALSE")
                self.assertEqual(result["blockers"], argo_blockers)


class BinderLeafCases(_Legacy, unittest.TestCase):
    """Dependent and selection leaves of the binder through the public entry points, plus helper checks.

    Implemented: DEP-01..DEP-16 (leaf-witness, single mutations, DEP-10..14/16 group READY_OFFLINE),
    DEP-17 (92-row ledger, named-output projections, selector refusals), DEP-18 (E065 and E067 READY,
    refusals), DEP-19 (E071 owner receipt, E071+E072 group, dependency-reference-reuse; sibling is E072
    because E073 dag_stream_input never evaluates TRUE, B:1345-1347), DEP-20 (E066), KEY-E035 witness and
    refusals.
    Held / not implemented:
    - DEP-18 helix-feedback and DEP-20 helix-feedback: held (contract gap) at B:4593-4594; no input can make
      the E138 failure topic equal the E065 alarm topic (B:1546-1548 and B:4290-4300 refuse first).
    - E033/E035 key-consumer positive (COMPARED), DEP-18 signal-topic refusal and telemetry-key, Helix
      E138/E139 group READY and the Helix _source_consistency checks (helix-operations-generation B:4589,
      helix-bus-key B:4590, helix-bus B:4592, helix-queues B:4599, helix-resource-generation B:4612,
      helix-dispatch B:4624): held (contract gap) at `_notification_keys` B:4092. Witnesses (PB) and
      refusals are written.
    - DEP-04 normal audit route (stays PB audit-complementary-route-pending) and DEP-17 full edge
      traversal / teardown (12B): held, decided.
    - DEP-20 p1_profile: not implemented; no spec basis, and it would pin the P1 skip of the
      operations-dependency checks (B:4468, B:4483-4486).
    Tests: NOT EXECUTED (written without running; Runtime NOT VERIFIED; Activation BLOCKED)."""

    def test_dep_17(self):
        """E001-E092 ledger (92 literal rows), representative named-output projections and selector refusals.

        Full edge traversal and teardown stay with 12B (held, decided)."""
        edges = catalog()[0]
        for eid, (interface, producer, consumer, predicate) in LEGACY_WITNESSES.items():
            with self.subTest(case_id="DEP-17.ledger", edge=eid):
                self.assertEqual((edges[eid]["interface_id"], edges[eid]["producer"], edges[eid]["consumer"],
                                  edges[eid]["required_when"]), (interface, producer, consumer, predicate))
        for eid, row in LF_LEGACY_LEDGER.items():
            interface, version, producer, consumer, predicate, gates, selector, target = row
            with self.subTest(case_id="DEP-17.ledger", edge=eid):
                self.assertEqual((edges[eid]["interface_id"], edges[eid]["producer"], edges[eid]["consumer"],
                                  edges[eid]["required_when"], sorted(edges[eid]["evidence_gate_ids"])),
                                 (interface, producer, consumer, predicate, gates))
                source = B._SOURCE_ROWS[eid]
                self.assertEqual((source[0], source[1], source[2], source[3], source[5], source[7]),
                                 (interface, version, producer, consumer, selector, target))
        with self.subTest(case_id="DEP-17.ledger_register"):
            self.assertEqual(len(LF_LEGACY_LEDGER), 92)
            self.assertEqual(set(LF_LEGACY_LEDGER), set(B.LEGACY_SOURCE_REGISTER))
        for eid in ("E065", "E067"):
            with self.subTest(case_id="DEP-17.notification_override", edge=eid):
                self.assertEqual(B.LEGACY_SOURCE_REGISTER[eid][4], "SOURCE_CONTRACT_PENDING")
                self.assertEqual(B._SOURCE_ROWS[eid][4], "NAMED_PROJECTION")
        raw = self.raw()
        args = dict(consumer_phase="database:protected", expected_scope=self.scope, context_bytes=raw,
                    context_digest=hashlib.sha256(raw).hexdigest(), now=self.now)
        with self.subTest(case_id="DEP-17.e061_named_output"):
            self.assertEqual(bind_producer_output("E061", {"database-ref": self.env["payload"]}, self.env, **args),
                             {"status": "READY_OFFLINE", "edge": "E061", "payload": self.env["payload"]})
        for case, eid, snapshot, payload, expected in LF_projections():
            with self.subTest(case_id="DEP-17.projection." + case):
                raw_snapshot, envelope_payload = _encode(snapshot), deepcopy(expected if payload is None else payload)
                self.assertEqual(_unchanged(self, lambda: B._source_snapshot(eid, raw_snapshot, envelope_payload),
                                            envelope_payload), expected)
        with self.subTest(case_id="DEP-17.projection.none"):
            self.assertIsNone(B._source_snapshot("E061", _encode({}), LF_PROJ_DB))
            unwired = {"candidate_interfaces": {"produced": {"key-ref": {"value": LF_PROJ_KEYS,
                                                                         "status": "CANDIDATE"}}}}
            self.assertIsNone(B._source_snapshot("E031", _encode(unwired), LF_PROJ_KEYS))
        for case, eid, snapshot, payload, reason in LF_selector_negatives():
            with self.subTest(case_id="DEP-17/selector/" + case):
                raw_snapshot, envelope_payload = _encode(snapshot), deepcopy(payload)
                _refused(self, reason, lambda: B._source_snapshot(eid, raw_snapshot, envelope_payload),
                         envelope_payload)

    def _leaf_witness(self, fx, eid, expected=None):
        call, kwargs = LF_leaf_call(fx, eid)
        self.assertEqual(_unchanged(self, call, kwargs), LF_pb("dependency-group-incomplete")
                         if expected is None else expected)

    def _leaf_refusals(self, eid, prefix, refusals, **build):
        """Each row: (case, BE reason or PB dict, mutate(spec) or None, extra_hook or None)."""
        for case, outcome, mutate, hook in refusals:
            with self.subTest(case_id="%s/%s/%s" % (prefix, eid, case)):
                fy = LFG_build(mutate=mutate, extra_hook=hook, **build)
                call, kwargs = LF_leaf_call(fy, eid)
                if isinstance(outcome, dict):
                    self.assertEqual(_unchanged(self, call, kwargs), outcome)
                else:
                    _refused(self, outcome, call, kwargs)

    def test_dep_10(self):
        """E120 regional WAF (edge:base -> api:waf-bound): leaf-witness, single mutations and group READY."""
        fx = LFG_build()
        with self.subTest(case_id="DEP-10/E120/leaf_witness"):
            self._leaf_witness(fx, "E120")
        acl = LFG_ACL.replace(":regional/", ":global/")

        def global_acl(spec):
            s = spec["E120"]
            LF_each(s["payload"], s["snapshot"]["waf_reference_candidate"], s["fields"])(
                lambda t: t.update(regional_waf_acl_arn=acl))
            s["details"]["acl_arn"] = acl
        self._leaf_refusals("E120", "DEP-10", (
            ("global_acl", "regional-waf", global_acl, None),
            ("owner_readback_only", "dependency-readback",
             lambda s: s["E120"]["details"].update(owner_account_id=LF71_OWNER), None),
            ("truststore_latest", "truststore-version",
             lambda s: s["E120"]["origin"].update(truststore_version="latest"), None),
            ("custom_origin_false", "custom-origin", lambda s: s["E120"]["origin"].update(custom_origin=False), None),
            ("snapshot_extra_key", "source-selector", lambda s: s["E120"]["snapshot"].update(other={}), None)))
        with self.subTest(case_id="DEP-10/E120/no_companion_profile"):
            world = LFG_world()
            world["profile"]["flags"]["api.v7_backend"] = "none"     # api_eks_backend FALSE -> E133 not selected
            fy = LFG_build(world=world)
            self._leaf_witness(fy, "E120", LF_pb("dependency-profile-incomplete"))
        with self.subTest(case_id="DEP-10/group_ready"):
            self.assertEqual(_canon(fx["profile_subject"]), fx["pbh"])
            result = LFG_run(self, fx, "api")
            self.assertEqual(result, LFG_call_expect(fx, "api"))
            self.assertEqual(result["E120"]["input_value"], {"scope": S12, "regional_waf_acl_arn": LFG_ACL})
            self.assertEqual(result["E120"]["prerequisite_bindings_sha256"],
                             LFG_bindings_sha(fx["leaves"], ("E050", "E132", "E133", "E134")))
            self.assertNotIn("E134", result)

        def origin(spec):                       # focus: E132 origin only (E120 keeps ver-01)
            spec["E132"]["origin"]["truststore_version"] = "ver-02"
            spec["E132"]["details"]["truststore_version"] = "ver-02"   # keeps B3222 readback equal
        with self.subTest(case_id="DEP-10/group_origin_binding"):
            fy = LFG_build(mutate=origin)
            args, kwargs = LFG_call_args(fy, "api")
            _refused(self, "origin-binding", lambda: B.bind_root(*args, **kwargs), args, kwargs)

    def test_dep_11(self):
        """E121-E124 network capacity / endpoint: leaf-witness, single mutations and group READY."""
        fx = LFG_build()
        for eid in ("E121", "E122", "E123", "E124"):
            with self.subTest(case_id="DEP-11/%s/leaf_witness" % eid):
                self._leaf_witness(fx, eid)

        def row123(edit):
            def mutate(spec):
                s = spec["E123"]
                LF_each(s["payload"]["subnets"], s["snapshot"]["network_subnet_capacity_candidate"]["subnets"],
                        s["fields"]["subnets"])(lambda rows: edit(rows["warehouse/wh-a"]))
                s["details"]["subnet_records_sha256"] = _canon(s["payload"]["subnets"])
            return mutate

        def ep124(edit):
            def mutate(spec):
                s = spec["E124"]
                LF_each(s["payload"], s["snapshot"]["network_endpoint_connection_candidate"], s["fields"])(
                    lambda ep: edit(ep["connection"]))
            return mutate
        incomplete = LF_pb("dependency-source-incomplete")
        self._leaf_refusals("E121", "DEP-11", (
            ("tier_public", "capacity-tier",
             lambda s: s["E121"]["details"].update(selected_subnet_keys=["public/public-a"]), None),))
        self._leaf_refusals("E122", "DEP-11", (
            ("tier_database", "capacity-tier",
             lambda s: s["E122"]["details"].update(selected_subnet_keys=["database/db-a"]), None),))
        self._leaf_refusals("E123", "DEP-11", (
            ("not_within_ceiling", incomplete, row123(lambda r: r.update(planning_status="unassessed")), None),
            ("remaining_lt_required", incomplete,
             row123(lambda r: r.update(planned_remaining_ipv4=5, required_free_ipv4=6)), None)))
        self._leaf_refusals("E124", "DEP-11", (
            ("observed_route", "endpoint-route",
             ep124(lambda c: c["gateway"]["s3"].update(observed_route_table_ids=["rtb-000000a1"])), None),
            ("gateway_policy_legacy", incomplete, ep124(lambda c: c["gateway"]["s3"].update(policy_mode="legacy")),
             None),
            ("interface_service_default", incomplete,
             ep124(lambda c: c["interface"]["sts"].update(policy_mode="service_default",
                                                          configured_policy_sha256=None)), None),
            ("review_digest", "endpoint-review",
             lambda s: s["E124"]["details"].update(verified_endpoint_ids=["vpce-0000000a"]), None)))
        for name in ("database", "data-streaming", "data-warehouse"):
            with self.subTest(case_id="DEP-11/group_ready/" + name):
                self.assertEqual(LFG_run(self, fx, name), LFG_call_expect(fx, name))

        def zone(spec):                         # focus: E011 private-a AZ-ID only
            for nv2 in (spec["E011"]["payload"], spec["E011"]["snapshot"]["network_v2"],
                        spec["E011"]["details"], spec["E011"]["fields"]):
                nv2["subnet_az_ids"]["private"]["private-a"] = "cac1-az3"
        with self.subTest(case_id="DEP-11/group_capacity_zone"):
            fy = LFG_build(mutate=zone)
            args, kwargs = LFG_call_args(fy, "database")
            _refused(self, "capacity-zone", lambda: B.bind_root(*args, **kwargs), args, kwargs)

        def endpoint(spec):                     # focus: E014 gateway endpoint id only
            for nv2 in (spec["E014"]["payload"], spec["E014"]["snapshot"]["network_v2"],
                        spec["E014"]["details"], spec["E014"]["fields"]):
                nv2["endpoint_ids"]["gateway"]["s3"] = "vpce-0000000f"
        with self.subTest(case_id="DEP-11/group_endpoint_id"):
            fy = LFG_build(mutate=endpoint)
            args, kwargs = LFG_call_args(fy, "data-warehouse")
            _refused(self, "endpoint-id", lambda: B.bind_root(*args, **kwargs), args, kwargs)

    def test_dep_12(self):
        """E125-E127 compute-ref: leaf-witness, single mutations and group READY."""
        fx = LFG_build()
        self.assertNotIn("status", fx["leaves"]["E125"]["fields"])          # B3236-3237
        for eid in ("E125", "E126", "E127"):
            with self.subTest(case_id="DEP-12/%s/leaf_witness" % eid):
                self._leaf_witness(fx, eid)
        name2 = LFG_CLUSTER + "2"
        arn2 = LFG_CLUSTER_ARN.replace("/" + LFG_CLUSTER, "/" + name2)

        def cluster(spec):
            s = spec["E125"]
            LF_each(s["payload"], s["snapshot"]["compute_reference_candidate"], s["fields"])(
                lambda t: t.update(cluster_name=name2, cluster_arn=arn2))
            s["details"]["cluster_arn"] = arn2
        self._leaf_refusals("E125", "DEP-12", (
            ("cluster_name", "compute-cluster", cluster, None),
            ("readback_vpc", "dependency-readback", lambda s: s["E125"]["details"].update(vpc_id="vpc-0e0e0e0e"), None),
            ("status_in_fields", "dependency-input-mismatch", lambda s: s["E125"]["fields"].update(status="BLOCKED"),
             None)))
        self._leaf_refusals("E127", "DEP-12", (
            ("readback_owner", "dependency-readback",
             lambda s: s["E127"]["details"].update(node_security_group_owner_account_id=LF71_OWNER), None),))
        with self.subTest(case_id="DEP-12/E126/no_msk"):
            g = deepcopy(LFG_G)
            g["selection"]["or"]["event_streaming"] = "self_managed_kafka"
            self._leaf_witness(LFG_build(selection=g), "E126", LF_pb("dependency-profile-incomplete"))
        for name, eid in (("database", "E125"), ("data-streaming", "E126"), ("data-warehouse", "E127")):
            with self.subTest(case_id="DEP-12/group_ready/" + eid):
                result = LFG_run(self, fx, name)
                self.assertEqual(result, LFG_call_expect(fx, name))
                self.assertEqual(result[eid], fx["expected"][eid])
        self.assertNotIn("status", fx["expected"]["E125"]["input_value"])      # B3236-3237

        def compute(spec):                      # focus: E125 vpc only (payload/snapshot/readback/fields)
            for target in (spec["E125"]["payload"], spec["E125"]["snapshot"]["compute_reference_candidate"],
                           spec["E125"]["details"], spec["E125"]["fields"]):
                target["vpc_id"] = "vpc-0e0e0e0e"
        with self.subTest(case_id="DEP-12/group_compute_network"):
            fy = LFG_build(mutate=compute)
            args, kwargs = LFG_call_args(fy, "database")
            _refused(self, "compute-network", lambda: B.bind_root(*args, **kwargs), args, kwargs)

    def test_dep_13(self):
        """E128-E131 boundary refs: leaf-witness, single mutations and group READY (companions as prerequisites)."""
        fx = LFG_build()
        for eid in ("E128", "E129", "E130", "E131"):
            with self.subTest(case_id="DEP-13/%s/leaf_witness" % eid):
                self._leaf_witness(fx, eid)
        lane = {"port": 443, "protocol": "tcp", "tls_required": True}

        def leaf(eid, key, edit):
            def mutate(spec):
                s = spec[eid]
                LF_each(s["payload"], s["snapshot"][key], s["fields"])(edit)
            return mutate

        def purpose(spec):
            leaf("E131", "search_boundary_reference_candidate", lambda t: t["boundaries"].pop("ai-vector"))(spec)
            spec["E131"]["details"] = LFG_boundary_details(["sg-000000d3"], {"a4-data": lane})

        def overlap(spec):
            leaf("E128", "database_boundary_reference_candidate", lambda t: t.update(security_group_id=LFG_NODE_SG))(spec)
            spec["E128"]["details"] = LFG_boundary_details(
                [LFG_NODE_SG], spec["E128"]["payload"]["client_tls_contract"])
        self._leaf_refusals("E128", "DEP-13", (
            ("engine", "database-engine",
             leaf("E128", "database_boundary_reference_candidate", lambda t: t.update(engine="aurora_postgresql")),
             None),
            ("dest_overlap", "boundary-transport", overlap, None)))
        self._leaf_refusals("E129", "DEP-13", (
            ("transport_digest", "boundary-transport", lambda s: s["E129"]["details"].update(
                transport_contract_sha256=_canon({"port": 9092, "protocol": "tcp", "tls_required": True})), None),))
        self._leaf_refusals("E130", "DEP-13", (
            ("ca_source", "generation-input-invalid",
             leaf("E130", "warehouse_boundary_reference_candidate",
                  lambda t: t["client_tls_contract"].update(ca_source="AWS RDS regional CA bundle")), None),))
        self._leaf_refusals("E131", "DEP-13", (
            ("purpose", "search-boundaries", purpose, None),
            ("emr_equals_node", "search-sources",
             leaf("E131", "search_boundary_reference_candidate",
                  lambda t: t["boundaries"]["a4-data"]["approved_source_security_group_ids"].update(emr=LFG_NODE_SG)),
             None)))
        for name in ("egress-database", "egress-streaming", "egress-warehouse"):
            with self.subTest(case_id="DEP-13/group_ready/" + name):
                self.assertEqual(LFG_run(self, fx, name), LFG_call_expect(fx, name))

        def reverse(spec):                      # focus: E128 node security group (kept consistent inside the leaf)
            for target in (spec["E128"]["payload"], spec["E128"]["snapshot"]["database_boundary_reference_candidate"],
                           spec["E128"]["fields"]):
                target["approved_source_security_group_ids"]["eks-node"] = "sg-0000000f"
            spec["E128"]["details"]["node_security_group_id"] = "sg-0000000f"
        with self.subTest(case_id="DEP-13/group_reverse_compute"):
            fy = LFG_build(mutate=reverse)
            args, kwargs = LFG_call_args(fy, "egress-database")
            _refused(self, "reverse-compute-generation", lambda: B.bind_root(*args, **kwargs), args, kwargs)

        with self.subTest(case_id="DEP-13/prerequisite_anchor"):
            args, kwargs = LFG_call_args(fx, "egress-database")
            del kwargs["dependency_observations"]["E128"]["prerequisites"]["E121"]["profile_observation"]
            _refused(self, "dependency-order", lambda: B.bind_root(*args, **kwargs), args, kwargs)

    def test_dep_14(self):
        """E132 mTLS truststore storage-ref and E133 network-v2 VPC link: leaf-witness, mutations, group READY."""
        fx = LFG_build()
        for eid in ("E132", "E133"):
            with self.subTest(case_id="DEP-14/%s/leaf_witness" % eid):
                self._leaf_witness(fx, eid)

        def latest(spec):
            spec["E132"]["origin"]["truststore_version"] = "latest"
            spec["E132"]["details"]["truststore_version"] = "latest"

        def nv2(edit, digest=False):
            def mutate(spec):
                s = spec["E133"]
                LF_each(s["payload"], s["snapshot"]["network_v2"], s["fields"])(edit)
                if digest:
                    s["details"]["subnet_az_ids_sha256"] = _canon(s["payload"]["subnet_az_ids"])
            return mutate
        self._leaf_refusals("E132", "DEP-14", (
            ("version_latest", "truststore-version", latest, None),
            ("versioning_false", "dependency-readback",
             lambda s: s["E132"]["details"].update(versioning_enabled=False), None)))
        self._leaf_refusals("E133", "DEP-14", (
            ("same_az", "api-link", nv2(lambda t: t["subnet_az_ids"]["private"].update({"private-b": "cac1-az1"}),
                                        digest=True), None),
            ("public_overlap", "api-link", nv2(lambda t: t["public_subnet_ids"].update({"public-a": "subnet-000000b1"})),
             None),
            ("one_key", "api-link", lambda s: s["E133"]["details"].update(approved_vpc_link_subnet_keys=["private-a"]),
             None)))
        with self.subTest(case_id="DEP-14/group_ready"):
            result = LFG_run(self, fx, "api")
            self.assertEqual(result, LFG_call_expect(fx, "api"))
            self.assertEqual(result["E132"], fx["expected"]["E132"])
            self.assertEqual(result["E133"], fx["expected"]["E133"])

        def placement(spec):                    # focus: E050 private_ingress private-b only
            for target in (spec["E050"]["payload"]["private_ingress"], spec["E050"]["snapshot"]["private_ingress"],
                           spec["E050"]["details"]["private_ingress"], spec["E050"]["fields"]):
                target["private_subnet_ids"]["private-b"] = "subnet-000000b2"
        with self.subTest(case_id="DEP-14/group_link_placement"):
            fy = LFG_build(mutate=placement)
            args, kwargs = LFG_call_args(fy, "api")
            _refused(self, "link-placement", lambda: B.bind_root(*args, **kwargs), args, kwargs)

        with self.subTest(case_id="DEP-14/group_companion_missing"):
            result = LFG_run(self, fx, "api", omit=("E133",))
            blocked = {"status": "BLOCKED", "activation_permitted": False, "reason": "dependency-group-incomplete"}
            self.assertEqual(result, {"E048": blocked, "E049": blocked, "E050": blocked, "E051": dict(LFG_NS),
                                      "E120": blocked, "E132": blocked,
                                      "E133": {"status": "BLOCKED", "activation_permitted": False,
                                               "reason": "dependency-observation-missing"}})

        def no_truststore(spec):
            for target in (spec["E132"]["payload"], spec["E132"]["snapshot"]["storage_reference_candidate"]):
                del target["buckets"]["mtls-truststore"]
                del target["kms_domain_by_purpose"]["mtls-truststore"]
        fy = LFG_build(mutate=no_truststore)
        leaf = fy["leaves"]["E132"]
        with self.subTest(case_id="DEP-14/E132/no_truststore_bucket"):
            kwargs = dict(consumer_phase="api:waf-bound", expected_scope=dict(S12), context_bytes=fy["context_bytes"],
                          context_digest=fy["context_digest"], now=N12, producer_snapshot_bytes=leaf["snap_bytes"],
                          profile_observation=dict(fy["po"]["E103"]), dependency_observation=dict(leaf["docs"]))
            _refused(self, "generation-input-invalid", lambda: B.bind_edge("E132", leaf["env_bytes"], **kwargs), kwargs)
        with self.subTest(case_id="DEP-14/E132/no_truststore_bucket_inventory_helper"):
            payload = LFG_storage_ref()
            del payload["buckets"]["mtls-truststore"]
            del payload["kms_domain_by_purpose"]["mtls-truststore"]
            _refused(self, "storage-purpose-inventory",
                     lambda: B._inventory_payload(payload, "unitpf-dev", "246813579024"), payload)
            only_bucket = LFG_storage_ref()
            del only_bucket["buckets"]["mtls-truststore"]
            _refused(self, "storage-purpose-inventory",
                     lambda: B._inventory_payload(only_bucket, "unitpf-dev", "246813579024"), only_bucket)

    def test_dep_15(self):
        """E134 key-ref (kms:base -> storage:base): no companion, single bind_edge is READY_OFFLINE."""
        self.assertNotIn("E134", B._SOURCE_GROUPS)
        fx = LFG_build()
        with self.subTest(case_id="DEP-15/E134/ready"):
            call, kwargs = LF_leaf_call(fx, "E134")
            result = _unchanged(self, call, kwargs)
            self.assertEqual(result, fx["expected"]["E134"])
            self.assertIsNone(result["prerequisite_bindings_sha256"])
            self.assertEqual(result["input_value"], fx["leaves"]["E134"]["fields"])

        def keys(edit, verified=False):
            def mutate(spec):
                s = spec["E134"]
                LF_each(s["payload"]["keys"],
                        s["snapshot"]["candidate_interfaces"]["produced"]["key-ref"]["value"]["keys"],
                        s["fields"]["keys"])(edit)
                s["details"]["key_inventory_sha256"] = _canon(s["payload"]["keys"])
                if verified:
                    s["details"]["verified_key_arns"] = sorted(k["key_arn"] for k in s["payload"]["keys"].values())
            return mutate

        def drop_rb(context):
            context["evidence_catalog"].pop("EV-E134-RB")

        def reuse(context):
            catalog_ = context["evidence_catalog"]
            catalog_["EV-E134-IN"]["sha256"] = catalog_["EV-E134-SNAP"]["sha256"]
        self._leaf_refusals("E134", "DEP-15", (
            ("alias", "key-alias", keys(lambda k: k["ops"].update(alias_name="alias/unitpf-dev-kms-operations")), None),
            ("duplicate_arn", "duplicate-source-key",
             keys(lambda k: k["backup"].update(key_arn=k["data"]["key_arn"]), verified=True), None),
            ("not_wired", LF_pb("dependency-output-missing"),
             lambda s: s["E134"]["snapshot"]["candidate_interfaces"]["produced"]["key-ref"].update(status="CANDIDATE"),
             None),
            ("readback_owner", "dependency-readback",
             lambda s: s["E134"]["details"].update(owner_account_id=LF71_OWNER), None),
            ("evidence_missing", LF_pb("dependency-record-missing"), None, drop_rb),
            ("reused_evidence", "dependency-reused-evidence", None, reuse)))

    def test_dep_16(self):
        """E135 JFrog artifact (artifactory -> platform-addons:jfrog-app-bound): leaf-witness, mutations, group."""
        fx = LFG_build()
        with self.subTest(case_id="DEP-16/E135/leaf_witness"):
            self._leaf_witness(fx, "E135")
        base = "art.unit.example/unitpf-dev-docker-local/"
        digest = "@sha256:" + LFG_H("a")

        def worker(spec):
            s = spec["E135"]
            s["details"].update(purpose="worker", image_ref=base + "worker" + digest)
            s["fields"].update(purpose="worker", repository=base + "worker", image_ref=base + "worker" + digest)

        def local(spec):
            s = spec["E135"]
            LF_each(s["payload"], s["snapshot"]["artifactory_repositories_candidate"]["candidate"])(
                lambda t: t.update(local="unitpf-dev-docker"))
            s["details"]["repository_keys_sha256"] = _canon(s["payload"])
        tagged = base + "synthetic-app:1.0"
        self._leaf_refusals("E135", "DEP-16", (
            ("tag", "application-image", lambda s: (s["E135"]["details"].update(image_ref=tagged),
                                                    s["E135"]["fields"].update(image_ref=tagged)), None),
            ("purpose", "application-repository", worker, None),
            ("local_name", "application-repository", local, None),
            ("tenant_hash", "delivery-hash", lambda s: s["E135"]["details"].update(tenant_identity_sha256="ABC"),
             None)))
        with self.subTest(case_id="DEP-16/group_ready"):
            result = LFG_run(self, fx, "jfrog")
            self.assertEqual(result, LFG_call_expect(fx, "jfrog"))
            self.assertEqual(result["E135"]["input_value"]["repository"],
                             "art.unit.example/unitpf-dev-docker-local/synthetic-app")
        with self.subTest(case_id="DEP-16/group_companion_missing"):
            result = LFG_run(self, fx, "jfrog", omit=("E056",))
            blocked = {"status": "BLOCKED", "activation_permitted": False, "reason": "dependency-group-incomplete"}
            self.assertEqual(result, {"E043": dict(LFG_NS), "E044": dict(LFG_NS), "E091": dict(LFG_NS),
                                      "E055": blocked, "E135": blocked,
                                      "E056": {"status": "BLOCKED", "activation_permitted": False,
                                               "reason": "dependency-observation-missing"}})
        fz = LFG_build(selection=G12)
        leaf = fz["leaves"]["E135"]
        call = dict(consumer_phase="platform-addons:jfrog-app-bound", expected_scope=dict(S12),
                    context_bytes=fz["context_bytes"], context_digest=fz["context_digest"], now=N12,
                    profile_observation=dict(fz["po"]["E102"]))
        with self.subTest(case_id="DEP-16/E135/not_jfrog_with_input"):
            kwargs = dict(call, producer_snapshot_bytes=leaf["snap_bytes"], dependency_observation=dict(leaf["docs"]))
            _refused(self, "unexpected-jfrog-input", lambda: B.bind_edge("E135", leaf["env_bytes"], **kwargs), kwargs)
        with self.subTest(case_id="DEP-16/E135/not_jfrog_no_input"):
            kwargs = dict(call, producer_snapshot_bytes=None, dependency_observation=None)
            self.assertEqual(_unchanged(self, lambda: B.bind_edge("E135", None, **kwargs), kwargs),
                             {"status": "BLOCKED", "activation_permitted": False,
                              "reason": "dependency-profile-incomplete"})

    def test_dep_01(self):
        """Selection edges E093-E106 (14 consumers) through _selection_edge (B:495-512) and _bind."""
        edges = sorted(SELECTION_CONSUMERS)
        for index, eid in enumerate(edges):
            world = _sel_world(edge=eid)
            kwargs = _edge_kwargs(world)
            call = lambda: bind_edge(eid, _encode(world["envelope"]), **kwargs)
            with self.subTest(case_id="DEP-01/%s/ready" % eid):
                self.assertEqual(_unchanged(self, call, world, kwargs),
                                 {"status": "READY_OFFLINE", "edge": eid, "payload": world["selection"],
                                  "activation_permitted": False, "source_commit": C12, "source_tree": T12,
                                  "payload_sha256": _canon(world["selection"]), "state_identity": SEL_STATE})
            other = SELECTION_CONSUMERS[edges[(index + 1) % len(edges)]]
            with self.subTest(case_id="DEP-01/%s/consumer_phase" % eid):
                changed = _edge_kwargs(world, consumer_phase=other)
                _refused(self, "wrong-consumer-phase",
                         lambda: bind_edge(eid, _encode(world["envelope"]), **changed), world, changed)
            with self.subTest(case_id="DEP-01/%s/snapshot_none" % eid):
                changed = _edge_kwargs(world, producer_snapshot_bytes=None)
                self.assertEqual(_unchanged(self, lambda: bind_edge(eid, _encode(world["envelope"]), **changed),
                                            world, changed),
                                 {"status": "BLOCKED", "reason": "producer-output-missing"})

    def test_dep_02(self):
        """Storage E107/E108 group via bind_root("security-baseline", ["security-baseline:storage-bound"])."""
        def build(generation=False):
            g = deepcopy(G12)
            world = LF_world(g, ("storage", "security-baseline"), LF_PAIR_PHASES, "E105")
            pbh = LF_pbh(world)
            l107 = LF_storage_leaf("E107", LF_payload107(), g, pbh)
            l108 = (LF_storage_leaf("E108", LF_payload108(), g, pbh, LF_C2, LF_T2) if generation
                    else LF_storage_leaf("E108", LF_payload108(), g, pbh))
            po, raw, anchor = LF_storage_fixture([l107, l108], world, generation)
            return world, l107, l108, po, raw, anchor

        def root_call(world, l107, l108, po, raw, anchor, snapshots=None):
            kwargs = dict(context_bytes=raw, context_digest=anchor, now=N12, profile_observation=po,
                          producer_snapshots=snapshots if snapshots is not None else
                          {"E107": l107["snap_bytes"], "E108": l108["snap_bytes"]})
            envelopes = {"E107": l107["env_bytes"], "E108": l108["env_bytes"]}
            call = lambda: bind_root("security-baseline", ["security-baseline:storage-bound"], dict(S12), envelopes,
                                     {}, **kwargs)
            return call, (world, envelopes, kwargs)

        with self.subTest(case_id="DEP-02/group/ready"):
            world, l107, l108, po, raw, anchor = build()
            call, inputs = root_call(world, l107, l108, po, raw, anchor)
            result = _unchanged(self, call, *inputs)
            self.assertEqual(result, {"E107": l107["expected"], "E108": l108["expected"]})
            self.assertNotIn("failure_delivery_bindings", result["E107"]["input_value"])
        with self.subTest(case_id="DEP-02/E108/snapshot_none"):
            world, l107, l108, po, raw, anchor = build()
            call, inputs = root_call(world, l107, l108, po, raw, anchor, {"E107": l107["snap_bytes"]})
            self.assertEqual(_unchanged(self, call, *inputs),
                             {"E107": LF_pb("storage-group-incomplete"), "E108": LF_pb("storage-group-incomplete")})
        with self.subTest(case_id="DEP-02/E107/standalone"):
            world, l107, l108, po, raw, anchor = build()
            kwargs = dict(consumer_phase="security-baseline:storage-bound", expected_scope=dict(S12), context_bytes=raw,
                          context_digest=anchor, now=N12, producer_snapshot_bytes=l107["snap_bytes"],
                          profile_observation=po)
            self.assertEqual(_unchanged(self, lambda: bind_edge("E107", l107["env_bytes"], **kwargs), world, kwargs),
                             LF_pb("storage-group-required"))
        with self.subTest(case_id="DEP-02/E108/generation"):
            # Single focus: E108 alone moves to the second reviewed commit/tree pair (records resealed to match).
            world, l107, l108, po, raw, anchor = build(generation=True)
            call, inputs = root_call(world, l107, l108, po, raw, anchor)
            _refused(self, "storage-group-generation", call, *inputs)

    def test_dep_03(self):
        """Storage E109/E110/E111 single leaves (no pair replacement, B:560)."""
        for eid, (edge, roots, phases) in sorted(LF_STORAGE_WORLDS.items()):
            def build(edit=None):
                g = deepcopy(G12)
                world = LF_world(g, roots, phases, edge)
                payload = LF_payload107()
                if edit is not None:
                    edit(payload)
                leaf = LF_storage_leaf(eid, payload, g, LF_pbh(world))
                po, raw, anchor = LF_storage_fixture([leaf], world)
                kwargs = dict(consumer_phase=leaf["phase"], expected_scope=dict(S12), context_bytes=raw,
                              context_digest=anchor, now=N12, producer_snapshot_bytes=leaf["snap_bytes"],
                              profile_observation=po)
                return (lambda: bind_edge(eid, leaf["env_bytes"], **kwargs)), (world, kwargs), leaf

            with self.subTest(case_id="DEP-03/%s/ready" % eid):
                call, inputs, leaf = build()
                self.assertEqual(_unchanged(self, call, *inputs), leaf["expected"])
            with self.subTest(case_id="DEP-03/%s/bucket_purpose" % eid):
                # Single focus: buckets["app-data"] takes another purpose's name; snapshot/payload/subject resealed.
                call, inputs, _ = build(lambda p: p["buckets"].update({"app-data": {
                    "bucket_name": "unitpf-dev-s3-data-raw", "bucket_arn": "arn:aws:s3:::unitpf-dev-s3-data-raw"}}))
                _refused(self, "storage-bucket-identity", call, *inputs)

    def test_dep_04(self):
        """E112 audit: current PB only. The normal route stays held (settled: disjoint source contract pending)."""
        with self.subTest(case_id="DEP-04/E112/current"):
            call, inputs = LF_dep04()
            self.assertEqual(_unchanged(self, call, *inputs), LF_pb("audit-complementary-route-pending"))
        with self.subTest(case_id="DEP-04/E112/logging_false"):
            call, inputs = LF_dep04(lambda t: t.update(logging_enabled=False))
            self.assertEqual(_unchanged(self, call, *inputs), LF_pb("audit-logging-disabled"))
        other = "arn:aws:cloudtrail:ca-central-1:" + LF_ACCT + ":trail/unitpf-dev-other-trail"
        refusals = (
            ("DEP-04/E112/trail_name", "account-trail-identity",
             lambda t: t.update(trail_name="unitpf-dev-other-trail", trail_arn=other)),
            ("DEP-04/E112/trail_prefix_account", "account-trail-identity",
             lambda t: t.update(trail_prefix="AWSLogs/135792468013/CloudTrail/")),
            ("DEP-04/E112/org_trail", "account-trail-identity", lambda t: t.update(is_organization_trail=True)),
            # part 0 §6.3: an account change inside the trail ARN stops earlier at same_scope_arns (B:2215-2216).
            ("DEP-04/E112/trail_arn_account", "security-output-identity",
             lambda t: t.update(trail_arn="arn:aws:cloudtrail:ca-central-1:135792468013:trail/unitpf-dev-audit-trail")),
        )
        for case_id, reason, edit in refusals:
            with self.subTest(case_id=case_id):
                call, inputs = LF_dep04(edit)
                _refused(self, reason, call, *inputs)

    def test_dep_05(self):
        """E113 Elastic Security Lake through _lake_comparison (B:2129-2168)."""
        with self.subTest(case_id="DEP-05/E113/ready"):
            call, inputs, expected = LF_dep05()
            result = _unchanged(self, call, *inputs)
            self.assertEqual(result, expected)
            self.assertNotIn(LF_EXTERNAL_ID, json.dumps(result))
        with self.subTest(case_id="DEP-05/E113/queue_url_name"):
            call, inputs, _ = LF_dep05(sub_edit=lambda s: s["notification_endpoint"].update(
                sqs_url="https://sqs.ca-central-1.amazonaws.com/" + LF_ACCT + "/unitpf-dev-securitylake-other"))
            _refused(self, "security-queue-identity", call, *inputs)
        with self.subTest(case_id="DEP-05/E113/not_active"):
            call, inputs, _ = LF_dep05(sub_edit=lambda s: s.update(subscriber_status="PENDING"))
            self.assertEqual(_unchanged(self, call, *inputs), LF_pb("security-lake-subscriber-not-active"))
        with self.subTest(case_id="DEP-05/E113/vendor_subscriber"):
            call, inputs, _ = LF_dep05(sub_edit=lambda s: s.update(vendor="splunk_enterprise_security"))
            self.assertEqual(_unchanged(self, call, *inputs), LF_pb("security-vendor-lane-unsupported"))
        with self.subTest(case_id="DEP-05/E113/vendor_selection"):
            call, inputs, _ = LF_dep05(siem="splunk_enterprise_security")
            self.assertEqual(_unchanged(self, call, *inputs), LF_pb("security-vendor-lane-unsupported"))

    def test_dep_06(self):
        """E114/E115 Splunk log group through bind_root("observability", ...) and _delivery_group."""
        phases = ["observability:splunk-destination-bound", "observability:log-failure-bound"]
        with self.subTest(case_id="DEP-06/group/ready"):
            world, l114, l115, po, raw, anchor = LF_dep06()
            envelopes = {"E114": l114["env_bytes"], "E115": l115["env_bytes"]}
            kwargs = dict(context_bytes=raw, context_digest=anchor, now=N12, profile_observation=po,
                          producer_snapshots={"E114": l114["snap_bytes"], "E115": l115["snap_bytes"]},
                          delivery_observations={"E114": l114["docs"], "E115": l115["docs"]})
            result = _unchanged(self, lambda: bind_root("observability", phases, dict(S12), envelopes, {}, **kwargs),
                                world, envelopes, kwargs)
            self.assertEqual(result, {"E114": l114["expected"], "E115": l115["expected"]})
            self.assertNotIn("_destination", result["E114"])
        with self.subTest(case_id="DEP-06/E114/pair_missing"):
            world, l114, l115, po, raw, anchor = LF_dep06()
            envelopes = {"E114": l114["env_bytes"]}
            kwargs = dict(context_bytes=raw, context_digest=anchor, now=N12, profile_observation=po,
                          producer_snapshots={"E114": l114["snap_bytes"]}, delivery_observations={"E114": l114["docs"]})
            self.assertEqual(_unchanged(self, lambda: bind_root("observability", phases[:1], dict(S12), envelopes, {},
                                                                **kwargs), world, envelopes, kwargs),
                             {"E114": LF_pb("delivery-group-required")})
        with self.subTest(case_id="DEP-06/E114/standalone"):
            world, l114, l115, po, raw, anchor = LF_dep06()
            call, inputs = LF_delivery_edge_call(world, l114, po, raw, anchor)
            self.assertEqual(_unchanged(self, call, *inputs), LF_pb("delivery-group-required"))
        with self.subTest(case_id="DEP-06/E114/timeout_179"):
            world, l114, l115, po, raw, anchor = LF_dep06(f114_edit=lambda f: f.update(
                {"splunk.hec_acknowledgment_timeout": 179}))
            call, inputs = LF_delivery_edge_call(world, l114, po, raw, anchor)
            _refused(self, "delivery-log-input", call, *inputs)
        with self.subTest(case_id="DEP-06/E114/readback_index"):
            world, l114, l115, po, raw, anchor = LF_dep06(d114_edit=lambda d: d.update(default_index="unitpf_dev_other"))
            call, inputs = LF_delivery_edge_call(world, l114, po, raw, anchor)
            _refused(self, "delivery-vendor-readback", call, *inputs)

    def test_dep_07(self):
        """E116 New Relic metrics failure route (no _destination, so READY is returned as is)."""
        for region in ("US", "EU"):
            with self.subTest(case_id="DEP-07/E116/ready_" + region):
                call, inputs, leaf = LF_dep07(region)
                result = _unchanged(self, call, *inputs)
                self.assertEqual(result, leaf["expected"])
                route = result["payload"]["failure_delivery_bindings"]["nr-metrics"]
                self.assertEqual(result["failure_route"]["purpose"], "nr-metrics")
                self.assertEqual(result["input_projection"], {"backup_bucket_arn": route["bucket_arn"],
                                                              "kms_key_arn": route["kms_key_arn"]})
        with self.subTest(case_id="DEP-07/E116/region_XX"):
            call, inputs, _ = LF_dep07("XX")
            _refused(self, "delivery-metrics-region", call, *inputs)
        with self.subTest(case_id="DEP-07/E116/logs_fields"):
            call, inputs, _ = LF_dep07("US", lambda f: f.update(destination="splunk"))
            _refused(self, "delivery-failure-input", call, *inputs)

    def test_dep_08(self):
        """E117/E118 PagerDuty and O23 egress group (bind_root, _egress_vault_group)."""
        phases = ["observability:pagerduty-destination-bound", "observability:egress-bound"]

        def group(fixture):
            world, l117, l118, po, raw, anchor = fixture
            envelopes = {"E117": l117["env_bytes"], "E118": l118["env_bytes"]}
            kwargs = dict(context_bytes=raw, context_digest=anchor, now=N12, profile_observation=po,
                          producer_snapshots={"E117": l117["snap_bytes"], "E118": l118["snap_bytes"]},
                          delivery_observations={"E117": l117["docs"]}, egress_vault_observations={"E118": l118["docs"]})
            return (lambda: bind_root("observability", phases, dict(S12), envelopes, {}, **kwargs)), (world, envelopes,
                                                                                                     kwargs)

        def e118(fixture):
            world, _, l118, po, raw, anchor = fixture
            kwargs = dict(consumer_phase=l118["phase"], expected_scope=dict(S12), context_bytes=raw,
                          context_digest=anchor, now=N12, producer_snapshot_bytes=l118["snap_bytes"],
                          profile_observation=po, egress_vault_observation=l118["docs"])
            return (lambda: bind_edge("E118", l118["env_bytes"], **kwargs)), (world, kwargs)

        with self.subTest(case_id="DEP-08/group/ready"):
            fixture = LF_dep08()
            call, inputs = group(fixture)
            self.assertEqual(_unchanged(self, call, *inputs), {"E117": fixture[1]["expected"],
                                                               "E118": fixture[2]["expected"]})
        with self.subTest(case_id="DEP-08/E118/standalone"):
            call, inputs = e118(LF_dep08())
            self.assertEqual(_unchanged(self, call, *inputs), LF_pb("egress-vendor-group-required"))
        with self.subTest(case_id="DEP-08/E117/endpoint"):
            call, inputs = group(LF_dep08(f117_edit=lambda f: f.update(endpoint_url=LF_PD_URL + "/x")))
            _refused(self, "delivery-event-input", call, *inputs)
        with self.subTest(case_id="DEP-08/E118/private_target"):
            call, inputs = e118(LF_dep08(paths_edit=lambda p: p["subnet-0a000001"].update(
                private_ipv4_default_target="vpce-0e000002")))
            _refused(self, "egress-route-path", call, *inputs)

    def test_dep_09(self):
        """E119 HashiCorp Vault static (A) and dynamic (B) application contracts."""
        with self.subTest(case_id="DEP-09/E119/static_ready"):
            call, inputs, leaf, fields = LF_dep09()
            self.assertIs(fields["connection"]["skip_tls_verify"], False)
            self.assertEqual(_unchanged(self, call, *inputs), leaf["expected"])
        with self.subTest(case_id="DEP-09/E119/dynamic_ready"):
            call, inputs, leaf, _ = LF_dep09(dynamic=True)
            self.assertEqual(_unchanged(self, call, *inputs), leaf["expected"])
        with self.subTest(case_id="DEP-09/E119/db_binding_missing"):
            call, inputs, _, _ = LF_dep09(dynamic=True, drop_connection_hash=True)
            self.assertEqual(_unchanged(self, call, *inputs), LF_pb("egress-vault-readback-missing"))
        with self.subTest(case_id="DEP-09/E119/static_template"):
            call, inputs, _, _ = LF_dep09(fields_edit=lambda f: f["static_secret"].update(refresh_after="30s"))
            _refused(self, "vault-template-contract", call, *inputs)

    def test_key_consumer_e035(self):
        """The E035 key proof reaches only the proof-complete witness (PB notification-effective-key-authority-
        required). _notification_keys B:4092 is always False for the reachable purpose set (held, contract gap G-KEY)."""
        def run(edit=None, info_edit=None, owners=None, strip_readback=False):
            world = NT_key_world()
            leaf = NT_e035(world, edit, info_edit, owners)
            docs = None
            if strip_readback:
                docs = {k: v for k, v in leaf["docs"].items() if not k.startswith("key_consumer_readback")}
            kwargs = NT_bind(world, "E035", leaf, NT_KEY_CFG, "E101", docs=docs)
            return (lambda: bind_edge("E035", leaf["envelope_bytes"], **kwargs)), (world, leaf, kwargs)

        with self.subTest(case_id="KEY-E035.proof_complete_witness"):
            call, inputs = run()
            self.assertEqual(_unchanged(self, call, *inputs), NT_pb("notification-effective-key-authority-required"))
        with self.subTest(case_id="KEY-E035.readback_missing"):
            call, inputs = run(strip_readback=True)
            self.assertEqual(_unchanged(self, call, *inputs), NT_pb("notification-readback-required"))
        grant = {"grant_id": "g-1", "grantee_principal": "arn:aws:iam::" + NT_ACCT + ":role/unitpf-dev-role-x",
                 "retiring_principal": None, "operations": ["Decrypt"],
                 "constraints": {"EncryptionContextSubset": {"aws:dynamodb:tableName": "unitpf-dev-dynamodb-ops-findings",
                                                             "aws:dynamodb:subscriberId": NT_ACCT}}}
        refusals = (
            ("KEY-E035.key_set_inventory", "notification-key-set",
             dict(info_edit=lambda i: i.update(source_inventory_sha256="0" * 64))),
            ("KEY-E035.key_set_generation", "notification-key-set",
             dict(info_edit=lambda i: i.update(producer_generation_sha256="0" * 64))),
            ("KEY-E035.key_set_bindings", "notification-key-set", dict(edit=lambda b, k: k.pop("ops.event-archive"))),
            ("KEY-E035.consumer_domain", "consumer-domain",
             dict(edit=lambda b, k: k["ops.event-bus"].update(key_domain="logs"))),
            ("KEY-E035.resource_arn_reuse", "consumer-domain",
             dict(edit=lambda b, k: k["ops.event-bus"].update(resource_arn=NT_ARCHIVE))),
            ("KEY-E035.document_owner", "consumer-document-owner",
             dict(owners=dict(NT_E035_OWNERS, key="ops-automation"))),
            ("KEY-E035.key_rotation", "security-mismatch", dict(edit=lambda b, k: b["key"].update(rotation_enabled=False))),
            ("KEY-E035.policy_key", "consumer-key", dict(edit=lambda b, k: b["policy"].update(key_arn=NT_LOGKEY))),
            ("KEY-E035.policy_version", "consumer-policy-format",
             dict(edit=lambda b, k: b["policy"]["base_policy"].update(Version="2008-10-17"))),
            ("KEY-E035.grants_key", "consumer-key-grants", dict(edit=lambda b, k: b["grants"].update(key_arn=NT_LOGKEY))),
            ("KEY-E035.statement_digests", "consumer-key-statements",
             dict(edit=lambda b, k: b["policy"].update(statement_digests=[]))),
            ("KEY-E035.sid_duplicate", "consumer-sid",
             dict(edit=lambda b, k: b.update(policy=NT_kms_policy(base_sid="B11BNotificationBusCrypto")))),
            ("KEY-E035.bus_archive_list", "consumer-bus", dict(edit=lambda b, k: b["bus"].update(archive_arns=[]))),
            ("KEY-E035.archive_state", "consumer-archive", dict(edit=lambda b, k: b["archive"].update(state="DISABLED"))),
            ("KEY-E035.bus_key", "consumer-bus-key", dict(edit=lambda b, k: b["bus"].update(kms_key_arn=NT_LOGKEY))),
            ("KEY-E035.topic_key", "consumer-resource-key",
             dict(edit=lambda b, k: b["topic"].update(kms_key_arn=NT_LOGKEY))),
            ("KEY-E035.topic_publishers", "notification-publishers",
             dict(edit=lambda b, k: b["topic"].update(publishers=[NT_ALARM + "unitpf-dev-other"]))),
            ("KEY-E035.topic_subscription", "security-mismatch",
             dict(edit=lambda b, k: b["topic"].update(subscriptions=["arn:aws:sqs:" + NT_REG + "unitpf-dev-listener"]))),
            ("KEY-E035.permission_ref_reuse", "consumer-permission-reuse",
             dict(edit=lambda b, k: k["ops.event-bus"].update(permission_document="perm-archive"))),
            ("KEY-E035.permission_empty", "consumer-effective-permission",
             dict(edit=lambda b, k: b["perm-bus"].update(effective_allowance_receipts=[]))),
            ("KEY-E035.permission_identical", "consumer-permission-reuse",
             dict(edit=lambda b, k: b.update({"perm-bus": deepcopy(b["perm-archive"])}))),
            ("KEY-E035.expected_policy", "security-mismatch",
             dict(edit=lambda b, k: b["policy"]["expected_policy"]["Statement"].pop())),
            ("KEY-E035.grant_present", "consumer-table-grant",
             dict(edit=lambda b, k: b["grants"].update(grants=[deepcopy(grant)]))),
            ("KEY-E035.unreferenced", "unreferenced-key-document",
             dict(edit=lambda b, k: b.update(spare=deepcopy(b["key"])))),
        )
        for case_id, reason, change in refusals:
            with self.subTest(case_id=case_id):
                call, inputs = run(**change)
                _refused(self, reason, call, *inputs)

    def test_dep_18_e067(self):
        """E067 READY through bind_root("ops-automation", ["ops-automation:dispatch"]) with E065/E136 as
        prerequisites. The signal-topic refusal and telemetry-key are held (contract gap, B:4092)."""
        not_selected = {"status": "NOT_SELECTED", "activation_permitted": False}

        def run(edit67=None, prerequisites=True):
            world = NT_ops_world()
            envelopes, kwargs, ready = NT_dep18(world, edit67, prerequisites)
            call = lambda: bind_root("ops-automation", ["ops-automation:dispatch"], dict(S12), envelopes, {}, **kwargs)
            return call, (world, envelopes, kwargs), ready

        with self.subTest(case_id="DEP-18.E067.ready"):
            call, inputs, ready = run()
            self.assertEqual(_unchanged(self, call, *inputs),
                             {"E066": ready["E066"], "E067": ready["E067"], "E139": not_selected})
            self.assertIsNone(ready["E066"]["prerequisite_bindings_sha256"])
            self.assertNotIn("notification_inventory_sha256", ready["E066"])
            self.assertNotIn("input_value", ready["E067"])
        with self.subTest(case_id="DEP-18.E067.companion_missing"):
            call, inputs, _ = run(prerequisites=False)
            self.assertEqual(_unchanged(self, call, *inputs),
                             {"E066": NT_pb("dependency-group-incomplete"), "E067": NT_pb("dependency-group-incomplete"),
                              "E139": not_selected})
        refusals = (
            ("DEP-18.E067.notification_config", "notification-config",
             lambda d: d.update(signal_id="cloudwatch.composite.secondary")),
            ("DEP-18.E067.signal_actions", "signal-actions",
             lambda d: d.update(expected_sns_topic_arn="arn:aws:sns:" + NT_REG + "unitpf-dev-alarms")),
            ("DEP-18.E067.suppressor_receipt", "signal-suppressor",
             lambda d: d["suppressor_alarm"].update(owner_receipt_sha256="e8" * 32)),
            ("DEP-18.E067.composite_rule", "security-mismatch",
             lambda d: d["composite_alarm"].update(alarm_rule="ALARM(" + NT_ALARM + "unitpf-dev-other)")),
        )
        for case_id, reason, edit67 in refusals:
            with self.subTest(case_id=case_id):
                call, inputs, _ = run(edit67)
                _refused(self, reason, call, *inputs)

    def test_dep_18(self):
        """E065 telemetry-ref-v2 with E136 through bind_root("observability", base+signals), P2, routes [].

        Held: helix-feedback (contract gap, B:4593-4594 unreachable: B:1546-1548 and B:4290-4300 refuse first);
        signal-topic / telemetry-key need the E033 key-consumer proof (fixture size, B:4092)."""
        for eid in ("E065", "E067"):
            with self.subTest(case_id="DEP-18.override", edge=eid):
                self.assertEqual(B._SOURCE_ROWS[eid], B._NOTIFICATION_ROWS[eid])
                self.assertEqual(B._SOURCE_ROWS[eid][4], "NAMED_PROJECTION")
        not_selected = {eid: {"status": "NOT_SELECTED", "activation_permitted": False} for eid in NT_OBS_NOT_SELECTED}
        with self.subTest(case_id="DEP-18.E065.ready"):
            call, inputs, ready = NT_obs_call()
            result = _unchanged(self, call, *inputs)
            self.assertEqual(result, dict(not_selected, E065=ready["E065"], E136=ready["E136"]))
            self.assertIsNone(ready["E136"]["prerequisite_bindings_sha256"])
            self.assertIsNotNone(ready["E065"]["prerequisite_bindings_sha256"])
            self.assertIn("notification_inventory_sha256", ready["E065"])
            self.assertNotIn("input_value", ready["E065"])
        with self.subTest(case_id="DEP-18.E065.companion_missing"):
            call, inputs, _ = NT_obs_call(omit136=True)
            result = _unchanged(self, call, *inputs)
            self.assertEqual(result["E065"], NT_pb("dependency-group-incomplete"))
            self.assertEqual(result["E136"], NT_pb("dependency-observation-missing"))
        with self.subTest(case_id="DEP-18.E065.profile_p1"):
            call, inputs, _ = NT_obs_call(schema_version=1)
            result = _unchanged(self, call, *inputs)
            self.assertEqual((result["E065"], result["E136"]), (NT_pb("dependency-profile-incomplete"),
                                                                NT_pb("dependency-profile-incomplete")))
        log2 = NT_LOG.rsplit("/", 1)[0] + "/worker"
        topic = "arn:aws:sns:" + NT_REG + "unitpf-dev-alarms"
        refusals = (
            ("DEP-18.E065.log_union", "telemetry-union", dict(e65=lambda p: p.update(log_group_arns=[log2]))),
            ("DEP-18.E065.routes_mismatch", "security-mismatch",
             dict(d65=lambda d: d.update(notification_routes=["sns"]))),
            ("DEP-18.E065.topic_without_sns", "alarm-topic", dict(e65=lambda p: p.update(alarm_topic_arn=topic))),
            ("DEP-18.E136.log_owner", "log-owner", dict(d136=lambda d: d.update(owner_root="serverless-api"))),
            ("DEP-18.E065.anchor", "dependency-order", dict(edge="E101")),
        )
        for case_id, reason, change in refusals:
            with self.subTest(case_id=case_id):
                call, inputs, _ = NT_obs_call(**change)
                _refused(self, reason, call, *inputs)

    def test_dep_19(self):
        """E071 MWAA ref with the external bucket-owner receipt (B:4779-4890), single edge and E071+E072 group.

        Sibling for dependency-reference-reuse is E072: E073 (dag_stream_input) cannot be COMPARED because the
        route predicate never returns TRUE (B:1345-1347). This records the configuration; it is not a hold."""
        with self.subTest(case_id="DEP-19/E071/ready"):
            call, kwargs, e71, _ = LF_e071_call()
            result = _unchanged(self, call, kwargs)
            self.assertEqual(result, e71["expected"])
            self.assertNotIn("input_value", result)
            self.assertIsNone(result["prerequisite_bindings_sha256"])
        invalid, missing = LF_pb("mwaa-owner-receipt-invalid"), LF_pb("mwaa-owner-receipt-missing")
        pending = LF_pb("mwaa-source-contract-pending")

        def sid(statements):
            for statement in statements:
                if statement.get("Sid") == "RejectOtherTrustPublishers":
                    statement["Sid"] = "TrustPutOnly"
        cases = (
            ("snapshot_none", pending, {}, lambda k: k.update(producer_snapshot_bytes=None)),
            ("snapshot_empty", pending, dict(snapshot_edit=lambda s: s["candidate_resources"]["mwaa_environment"]
                                             .update(mwaa_reference_candidate={})), None),
            ("owner_none", missing, {}, lambda k: k["dependency_observation"].pop("mwaa_owner_observation")),
            ("owner_key_none", missing, dict(own_edit=lambda o, d: o.update(owner_readback_bytes=None)), None),
            ("sid_missing", invalid, dict(statements_edit=lambda st: st[0].pop("Sid")), None),
            ("sid_duplicate", invalid, dict(statements_edit=sid), None),
            ("role_same", invalid, dict(roles_edit=lambda r: r.update(Trust=r["Code"])), None),
            ("version_latest", invalid, dict(objects_edit=lambda o: o[LF71_STARTUP].update(version_id="latest")),
             None),
            ("hash_nonhex", invalid, dict(objects_edit=lambda o: o[LF71_REQ].update(sha256="ZZ")), None),
            ("expired", invalid, dict(receipt_edit=lambda r: r.update(valid_until="2026-12-01T12:10:00Z")), None),
            ("policy_hash", invalid, dict(receipt_edit=lambda r: r.update(applied_policy_sha256=LFG_H("9"))), None),
            ("owner_evidence_missing", missing,
             dict(own_edit=lambda o, d: o["owner_evidence_refs"].remove("EV-E071-OWN-RB")), None),
            ("owner_reuse", invalid, dict(own_edit=lambda o, d: o["owner_evidence_refs"].append("EV-E071-SNAP")),
             None),
            ("owner_profile_reuse", invalid,
             dict(receipt_edit=lambda r: r.update(approval_ref="AP-PRF-A01"),
                  own_edit=lambda o, d: o.update(owner_approval_ref="AP-PRF-A01")), None),
            ("hash_collision", invalid, dict(own_edit=lambda o, d: o.update(
                owner_request_bytes=d["consumer_input_bytes"],
                owner_request_raw_sha256=d["consumer_input_raw_sha256"])), None),
        )
        for case, expected, edits, kwargs_edit in cases:
            with self.subTest(case_id="DEP-19/E071/" + case):
                call, kwargs, _, _ = LF_e071_call(**edits)
                if kwargs_edit is not None:
                    kwargs_edit(kwargs)
                self.assertEqual(_unchanged(self, call, kwargs), expected)
        pbh = _canon(_profile_subject(LFG_mwaa_world(), _encode(LFG_mwaa_world()["profile"])))
        e71 = LF_E071_FIXTURE(pbh)

        def add71(context):
            context["approvals"].update(deepcopy(e71["approvals"]))
            context["evidence_catalog"].update(deepcopy(e71["evidence"]))

        def group(fx):
            l72 = fx["leaves"]["E072"]
            args = ("data-warehouse", ["data-warehouse:dag"], dict(S12),
                    {"E071": e71["env_bytes"], "E072": l72["env_bytes"]}, {})
            kwargs = dict(context_bytes=fx["context_bytes"], context_digest=fx["context_digest"], now=N12,
                          producer_snapshots={"E071": e71["snap_bytes"], "E072": l72["snap_bytes"]},
                          profile_observation=dict(fx["po"]["E095"]),
                          dependency_observations={"E071": deepcopy(e71["docs"]), "E072": dict(l72["docs"])})
            return args, kwargs

        fx = LFG_build(world=LFG_mwaa_world(), extra_hook=add71)
        with self.subTest(case_id="DEP-19/group_ready"):
            self.assertEqual(fx["pbh"], pbh)
            args, kwargs = group(fx)
            result = _unchanged(self, lambda: B.bind_root(*args, **kwargs), args, kwargs)
            self.assertEqual(result, {"E071": e71["expected"], "E072": fx["expected"]["E072"], "E073": dict(LFG_NS)})
        for ref in ("EV-E071-OWN-RB", "EV-E071-SNAP"):
            def reuse(spec, ref=ref):
                spec["E072"]["extra_refs"] = [ref]
            with self.subTest(case_id="DEP-19/dependency_reference_reuse/" + ref):
                fy = LFG_build(world=LFG_mwaa_world(), mutate=reuse, extra_hook=add71)
                args, kwargs = group(fy)
                _refused(self, "dependency-reference-reuse", lambda: B.bind_root(*args, **kwargs), args, kwargs)

    def test_dep_20(self):
        """E066 operations-ref (ops-automation:base -> ops-automation:dispatch), P2_OPS, single edge.

        Held: DEP-20 p1_profile is not implemented (no spec basis; it would pin the P1 skip of the
        operations-dependency checks, B:4468, B:4483-4486). helix-feedback / helix-bus: see DEP-18."""
        with self.subTest(case_id="DEP-20/E066/ready"):
            call, inputs, ready = NT_e066_call()
            result = _unchanged(self, call, *inputs)
            self.assertEqual(result, ready)
            self.assertIsNone(result["prerequisite_bindings_sha256"])
            self.assertNotIn("notification_inventory_sha256", result)
            self.assertNotIn("notification_inventory_raw_sha256", result)
            self.assertNotIn("input_value", result)
        without_events = sorted(set(NT_OPS_PURPOSES_FULL) - set(NT_OPS_PURPOSES_EVENTS))
        refusals = (
            ("machines_alias", "operations-machines", dict(snapshot_map={"readback": NT_SM})),
            ("ops_design_null", "operations-dependencies",
             dict(world=NT_ops_variant(lambda d: d.update(policy_store=None)))),
            ("ops_events_null", "operations-dependencies",
             dict(world=NT_ops_variant(lambda d: d.update(events=None), purposes=without_events))),
            ("anchor_e100", "notification-anchor", dict(edge="E100")),
            ("owner_generation", "notification-owner",
             dict(world=NT_ops_variant(owner_pair=(LF_C2, LF_T2)), extra_reviewed=(LF_C2, LF_T2))),
            ("state_machine_arn", "source-service-arn",
             dict(machines=["arn:aws:states:ca-central-1:246813579024:activity:x"])),
        )
        for case, reason, change in refusals:
            with self.subTest(case_id="DEP-20/E066/" + case):
                call, inputs, _ = NT_e066_call(**change)
                _refused(self, reason, call, *inputs)


# ---- Batch 12A part 4: Helix queue / transport helper fixture (HX_, synthetic, non-operational) ----
HX_ACCT = "246813579024"
HX_QN, HX_PDN, HX_TDN = "unitpf-dev-sqs-helix", "unitpf-dev-sqs-helix-dlq", "unitpf-dev-eventbus-ops-dlq"
HX_URL = lambda n: "https://sqs.ca-central-1.amazonaws.com/%s/%s" % (HX_ACCT, n)
HX_ARN = lambda n: "arn:aws:sqs:ca-central-1:%s:%s" % (HX_ACCT, n)
HX_FWD = "arn:aws:events:ca-central-1:%s:rule/unitpf-dev-rule-helix-forward" % HX_ACCT
HX_DSP = "arn:aws:events:ca-central-1:%s:rule/unitpf-dev-eventbus-ops/unitpf-dev-rule-helix-dispatch" % HX_ACCT
HX_BUSA = "arn:aws:events:ca-central-1:%s:event-bus/unitpf-dev-eventbus-ops" % HX_ACCT
HX_FAULT = "arn:aws:sns:ca-central-1:%s:unitpf-dev-eventbus-ops" % HX_ACCT
HX_ROLE = "arn:aws:iam::%s:role/unitpf-dev-role-ops-helix-bus-forward" % HX_ACCT
HX_OBS_AT, HX_SRC = "2026-12-01T12:05:00Z", "EV-QUEUE-OBS"
HX_NAMES = ("MessageRetentionPeriod", "ReceiveMessageWaitTimeSeconds", "RedriveAllowPolicy", "RedrivePolicy",
            "SqsManagedSseEnabled", "VisibilityTimeout")
HX_LANE = {"Q": HX_QN, "PD": HX_PDN, "TD": HX_TDN}
HX_B_SSE = {"evidence_id": "EV-SSE-SRC", "generation": 3, "digest": LFG_H("5")}     # SSE VALUE_OBSERVED
HX_B_SSEA = {"evidence_id": "EV-SSE-ABS", "generation": 3, "digest": LFG_H("6")}    # SSE ABSENCE_CONFIRMED
HX_B_RDPA = {"evidence_id": "EV-RDP-ABS", "generation": 3, "digest": LFG_H("7")}    # RedrivePolicy ABSENCE (PD/TD)
HX_UUID = "0f1e2d3c-4b5a-4968-8776-655443322110"
HX_RETRY = {"MaximumEventAgeInSeconds": 86400, "MaximumRetryAttempts": 185}


def HX_policy(lane):
    """Expected queue policy literal (same form as B:3779-3792, written independently)."""
    arn = HX_ARN(HX_LANE[lane])
    deny = {"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "sqs:*", "Resource": arn,
            "Condition": {"Bool": {"aws:SecureTransport": "false"}}}
    allow = lambda src: {"Sid": "HelixDispatchOnly", "Effect": "Allow", "Principal": {"Service": "events.amazonaws.com"},
                         "Action": "sqs:SendMessage", "Resource": arn, "Condition": {"ArnEquals": {"aws:SourceArn": src}}}
    if lane == "Q":
        statements = [allow(HX_DSP), deny]
    elif lane == "TD":
        deny["Condition"]["Bool"]["aws:PrincipalIsAWSService"] = "false"
        statements = [allow([HX_FWD, HX_DSP]), deny]
    else:
        statements = [deny]
    return {"Version": "2012-10-17", "Statement": statements}


def HX_ent(state, raw, value, basis=None):
    return {"state": state, "value": value, "raw": raw, "requested": True, "reader": "unit-queue-reader",
            "observed_at": HX_OBS_AT, "source_ref": HX_SRC, "absence_basis": deepcopy(basis)}


def HX_body(lane, sse="value"):
    timers = {"Q": (185, 345600, 20), "PD": (30, 1209600, 20), "TD": (30, 1209600, 20)}[lane]
    a = {"VisibilityTimeout": HX_ent("VALUE_OBSERVED", str(timers[0]), timers[0]),
         "MessageRetentionPeriod": HX_ent("VALUE_OBSERVED", str(timers[1]), timers[1]),
         "ReceiveMessageWaitTimeSeconds": HX_ent("VALUE_OBSERVED", str(timers[2]), timers[2])}
    allow = ({"redrivePermission": "byQueue", "sourceQueueArns": [HX_ARN(HX_QN)]} if lane == "PD"
             else {"redrivePermission": "denyAll"})
    a["RedriveAllowPolicy"] = HX_ent("VALUE_OBSERVED", json.dumps(allow), allow)
    if lane == "Q":
        redrive = {"deadLetterTargetArn": HX_ARN(HX_PDN), "maxReceiveCount": 5}
        a["RedrivePolicy"] = HX_ent("VALUE_OBSERVED", json.dumps(redrive), redrive)
    else:
        a["RedrivePolicy"] = HX_ent("ABSENCE_CONFIRMED", None, None, HX_B_RDPA)
    a["SqsManagedSseEnabled"] = (HX_ent("VALUE_OBSERVED", "false", False, HX_B_SSE) if sse == "value"
                                 else HX_ent("ABSENCE_CONFIRMED", None, None, HX_B_SSEA))
    name = HX_LANE[lane]
    return {"queue_arn": HX_ARN(name), "queue_url": HX_URL(name),
            "kms_key_arn": "arn:aws:kms:ca-central-1:%s:key/11111111-1111-4111-8111-111111111103" % HX_ACCT,
            "policy": HX_policy(lane), "reader": "unit-queue-reader", "reader_generation": 7,
            "requested_attribute_names": list(HX_NAMES), "attributes": {k: a[k] for k in HX_NAMES}}


def HX_v1_body():
    """Historical sqs-queue-v1 body with the Q baseline values (B:3839-3888 never returns True)."""
    return {"queue_arn": HX_ARN(HX_QN), "queue_url": HX_URL(HX_QN), "sqs_managed_sse_enabled": False,
            "policy": HX_policy("Q"), "redrive_policy": {"deadLetterTargetArn": HX_ARN(HX_PDN), "maxReceiveCount": 5},
            "redrive_allow_policy": {"redrivePermission": "denyAll"}, "visibility_timeout_seconds": 185,
            "message_retention_seconds": 345600, "receive_wait_time_seconds": 20}


def HX_rec(api, attribute, outcome, digest):
    return {"subject": {"api": api, "attribute": attribute, "outcome": outcome, "generation": 3},
            "scope": dict(S12), "class": "SOURCE", "status": "VERIFIED", "expires_at": EXPIRES12, "sha256": digest,
            "verifier": "unit-source-reviewer"}


def HX_READER(rid, kind, generation):
    return {"reader_id": rid, "kind": kind, "producer_id": "unit-collector", "generation": generation,
            "not_before": ISSUED12, "expires_at": EXPIRES12, "status": "ACTIVE", "key_sha256": LFG_H("8")}


def HX_ctx():
    """Keys the helpers read (helper calls do not pass _anchored, so no full context schema is needed)."""
    return {"independent_readers": {
                "unit-queue-reader": HX_READER("unit-queue-reader", "helix-sqs-queue-v2", 7),
                "unit-transport-reader": HX_READER("unit-transport-reader", "helix-transport-inventory", 11)},
            "evidence_catalog": {
                HX_SRC: {"sha256": LFG_H("9")},
                "EV-SSE-SRC": HX_rec("sqs:GetQueueAttributes", "SqsManagedSseEnabled", "VALUE_OBSERVED", LFG_H("5")),
                "EV-SSE-ABS": HX_rec("sqs:GetQueueAttributes", "SqsManagedSseEnabled", "ABSENCE_CONFIRMED",
                                     LFG_H("6")),
                "EV-RDP-ABS": HX_rec("sqs:GetQueueAttributes", "RedrivePolicy", "ABSENCE_CONFIRMED", LFG_H("7")),
                "EV-MGD-SRC": HX_rec("events:DescribeRule", "ManagedBy", "ABSENCE_CONFIRMED", LFG_H("4"))}}


def HX_transport_responses(next_token=False, managed_by=None):
    """Ordered (aws args, pre-set response) of R.transport_body for the three Helix queues (HX-06 1-14)."""
    fwd = {"Targets": [{"Id": "helix-bus", "Arn": HX_BUSA, "RoleArn": HX_ROLE,
                        "DeadLetterConfig": {"Arn": HX_ARN(HX_TDN)}, "RetryPolicy": dict(HX_RETRY)}]}
    if next_token:
        fwd["NextToken"] = "t1"
    rows = [
        (("events", "list-rules", "--event-bus-name", "unitpf-dev-eventbus-ops"), {"Rules": [{"Arn": HX_DSP}]}),
        (("events", "describe-rule", "--name", "unitpf-dev-rule-helix-dispatch", "--event-bus-name",
          "unitpf-dev-eventbus-ops"), {} if managed_by is None else {"ManagedBy": managed_by}),
        (("events", "list-targets-by-rule", "--rule", "unitpf-dev-rule-helix-forward", "--event-bus-name", "default"),
         fwd),
        (("events", "list-targets-by-rule", "--rule", "unitpf-dev-rule-helix-dispatch", "--event-bus-name",
          "unitpf-dev-eventbus-ops"),
         {"Targets": [{"Id": "helix-queue", "Arn": HX_ARN(HX_QN), "DeadLetterConfig": {"Arn": HX_ARN(HX_TDN)},
                       "RetryPolicy": dict(HX_RETRY)}]})]
    sources = {HX_QN: [], HX_PDN: [HX_URL(HX_QN)], HX_TDN: []}
    for name in (HX_QN, HX_PDN, HX_TDN):
        rows.append((("lambda", "list-event-source-mappings", "--event-source-arn", HX_ARN(name)),
                     {"EventSourceMappings": [{"UUID": HX_UUID}] if name == HX_QN else []}))
        rows.append((("sqs", "list-dead-letter-source-queues", "--queue-url", HX_URL(name)),
                     {"queueUrls": list(sources[name])}))
    rows += [(("sns", "list-subscriptions-by-topic", "--topic-arn", HX_FAULT), {"Subscriptions": []}),
             (("pipes", "list-pipes"), {"Pipes": []}),
             (("events", "list-archives", "--name-prefix", "unitpf-dev-eventbus-ops"), {"Archives": []}),
             (("events", "list-replays", "--name-prefix", "unitpf-dev-eventbus-ops"), {"Replays": []})]
    return rows


def HX_target(tid, arn, role):
    return {"id": tid, "arn": arn, "role_arn": role, "dead_letter_arn": HX_ARN(HX_TDN),
            "retry_policy": {"maximum_event_age_in_seconds": 86400, "maximum_retry_attempts": 185},
            "input": None, "input_path": None, "input_transformer": None}


def HX_transport_expected(reader="unit-transport-reader", generation=11):
    return {"bus_rule_arns": [HX_DSP],
            "rule_targets_by_arn": {HX_FWD: {"helix-bus": HX_target("helix-bus", HX_BUSA, HX_ROLE)},
                                    HX_DSP: {"helix-queue": HX_target("helix-queue", HX_ARN(HX_QN), None)}},
            "queue_consumers_by_arn": {HX_ARN(HX_QN): [HX_UUID], HX_ARN(HX_PDN): [], HX_ARN(HX_TDN): []},
            "sns_subscriptions_by_topic_arn": {HX_FAULT: []},
            "redrive_sources_by_queue_arn": {HX_ARN(HX_QN): [], HX_ARN(HX_PDN): [HX_ARN(HX_QN)], HX_ARN(HX_TDN): []},
            "pipe_sources_by_arn": {}, "archive_replay_authorized": None,
            "rule_managed_by": {HX_DSP: {"state": "ABSENCE_CONFIRMED", "value": None, "absence_basis": None}},
            "listing_complete": {n: True for n in ("ListArchives", "ListDeadLetterSourceQueues",
                                                   "ListEventSourceMappings", "ListPipes", "ListReplays",
                                                   "ListRules", "ListSubscriptionsByTopic", "ListTargetsByRule")},
            "reader": reader, "reader_generation": generation}


def HX_T7():
    """Synthetic transport (HX-07): the collector shape with fixture-supplied replay and ManagedBy basis."""
    transport = HX_transport_expected()
    transport["archive_replay_authorized"] = False
    transport["rule_managed_by"][HX_DSP] = {"state": "ABSENCE_CONFIRMED", "value": None,
                                            "absence_basis": {"evidence_id": "EV-MGD-SRC", "generation": 3,
                                                              "digest": LFG_H("4")}}
    return transport


HX_PBH = LFG_H("f")


def HX_documents(doc_edit=None, info_edit=None):
    """(eid, info, data, bound, scope, now, context, inventory) for B._notification_documents (HX-03 entry B)."""
    state = NT_STATE("observability")
    doc = {"schema_version": 1, "scope": dict(S12), "owner_root": "observability", "source_commit": C12,
           "source_tree": T12, "state_identity": deepcopy(state), "observed_at": HX_OBS_AT,
           "valid_until": EXPIRES12, "kind": "sqs-queue-v2", "body": HX_body("Q")}
    if doc_edit is not None:
        doc_edit(doc)
    info = {"schema_version": 1, "scope": dict(S12), "edge_id": "E139", "selection_payload_sha256": _canon(G12),
            "profile_binding_sha256": HX_PBH, "consumer_commit": C12, "consumer_tree": T12,
            "documents": {"q": {"kind": "sqs-queue-v2", "raw_sha256": _canon(doc), "evidence_ref": HX_SRC,
                                "document": deepcopy(doc)}}}
    if info_edit is not None:
        info_edit(info)
    data = {"evidence_refs": [HX_SRC], "producer": {"root": "observability"}, "source_commit": C12,
            "source_tree": T12, "state_identity": deepcopy(state)}
    bound = {"selection_payload_sha256": _canon(G12), "profile_binding_sha256": HX_PBH, "consumer_commit": C12,
             "consumer_tree": T12}
    context = HX_ctx()
    context.update(reviewed_commits=[C12], reviewed_commit_trees={C12: T12},
                   state_registry={"observability": deepcopy(state)})
    context["evidence_catalog"][HX_SRC]["sha256"] = _canon(doc)
    return ("E139", info, data, bound, dict(S12), N12, context, {"roots": {}}), doc


def _collector():
    spec = importlib.util.spec_from_file_location(
        "_a01_helix_queue_reader", Path(__file__).resolve().parents[2] / "cicd/readers/helix_queue_reader.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BinderHelixCases(unittest.TestCase):
    """Helix queue / transport checks with pre-set read responses in place of R.aws (no CLI, no AWS).

    Implemented: HX-01 (queue v2 helper and public E138 / E139 refusals), HX-02, HX-03 (reader registry and
    document generation), HX-04 refusals, the verifier_missing current behaviour and the public refusals,
    HX-05, HX-06 (collector plus B6 registry check), HX-07 refusals with a fixture-consistency witness, HX-08.
    Held / not implemented:
    - HX-04 authenticity positive (verifier independence, signatures) and HX-07 independent-authority
      positive (replay non-approval by an independent authority): held, decided. Reader-registry acceptance
      is not proof of forgery resistance (key_sha256 is not a signature).
    - Helix E138/E139 group READY: held (contract gap) at `_notification_keys` B:4092.
    Tests: NOT EXECUTED (written without running; Runtime NOT VERIFIED; Activation BLOCKED)."""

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

    # ---- part 4 helpers ----
    def qc(self, body, lane, helix=True, context=None):
        ctx = HX_ctx() if context is None else context
        return lambda: B._queue_contract(body, dict(S12), lane, helix, context=ctx, now=N12)

    def qc_refused(self, reason, body, lane, context=None):
        _refused(self, reason, self.qc(body, lane, context=context), body)

    def collect(self, responses, reader="unit-transport-reader", generation=11):
        """R.transport_body with a pre-set response per call; asserts the exact call sequence."""
        calls, answers = [], list(responses)

        def read(*args):
            calls.append(args)
            expected_args, response = answers.pop(0)
            self.assertEqual(args, expected_args)
            return deepcopy(response)

        with mock.patch.object(self.R, "aws", read):
            body = self.R.transport_body("unitpf-dev-eventbus-ops", [HX_FWD, HX_DSP],
                                         [HX_URL(HX_QN), HX_URL(HX_PDN), HX_URL(HX_TDN)], [HX_FAULT],
                                         "unitpf-dev-eventbus-ops", reader, generation)
        self.assertEqual(calls, [args for args, _ in responses])
        return body

    def test_hx_01(self):
        """Queue v2 contract (Q / PD / TD) through B._queue_contract (B:3796-3838).

        A True result is a helper comparison pass on synthetic observations, not an operational acceptance."""
        for lane in ("Q", "PD", "TD"):
            for sse in ("value", "absent"):
                with self.subTest(case_id="HX-01/positive/%s/%s" % (lane, sse)):
                    body = HX_body(lane, sse)
                    self.assertIs(_unchanged(self, self.qc(body, lane), body), True)

        def attr(lane, name, raw, value, state="VALUE_OBSERVED", basis=None):
            body = HX_body(lane)
            body["attributes"][name] = HX_ent(state, raw, value, basis)
            return body
        redrive4 = {"deadLetterTargetArn": HX_ARN(HX_PDN), "maxReceiveCount": 4}
        redrive_td = {"deadLetterTargetArn": HX_ARN(HX_TDN), "maxReceiveCount": 5}
        allow_td = {"redrivePermission": "byQueue", "sourceQueueArns": [HX_ARN(HX_TDN)]}
        json_mismatch = attr("Q", "RedrivePolicy", json.dumps(dict(redrive4, maxReceiveCount=5)), redrive4)
        td_policy = HX_body("TD")
        td_policy["policy"]["Statement"][0]["Condition"]["ArnEquals"]["aws:SourceArn"] = HX_DSP
        identity = HX_body("Q")
        identity["queue_url"] = HX_URL(HX_PDN)
        refusals = (
            ("HX-01/Q/timer_plus1", "security-mismatch", attr("Q", "VisibilityTimeout", "186", 186), "Q"),
            ("HX-01/PD/timer_plus1", "security-mismatch",
             attr("PD", "MessageRetentionPeriod", "1209601", 1209601), "PD"),
            ("HX-01/Q/raw_padded", "queue-timer-raw", attr("Q", "VisibilityTimeout", "0185", 185), "Q"),
            ("HX-01/Q/value_bool", "queue-timer-raw", attr("Q", "VisibilityTimeout", "185", True), "Q"),
            ("HX-01/PD/allow_target", "security-mismatch",
             attr("PD", "RedriveAllowPolicy", json.dumps(allow_td), allow_td), "PD"),
            ("HX-01/Q/json_mismatch", "queue-json-raw", json_mismatch, "Q"),
            ("HX-01/Q/redrive_value", "security-mismatch",
             attr("Q", "RedrivePolicy", json.dumps(redrive4), redrive4), "Q"),
            ("HX-01/PD/redrive_present", "queue-additional-redrive",
             attr("PD", "RedrivePolicy", json.dumps(redrive_td), redrive_td), "PD"),
            ("HX-01/TD/policy", "security-mismatch", td_policy, "TD"),
            ("HX-01/Q/identity", "queue-identity", identity, "Q"),
        )
        for case_id, reason, body, lane in refusals:
            with self.subTest(case_id=case_id):
                self.qc_refused(reason, body, lane)
        with self.subTest(case_id="HX-01/TD/non_helix"):
            body = HX_body("TD")
            body["policy"]["Statement"] = body["policy"]["Statement"][1:]          # no HelixDispatchOnly
            self.assertIs(_unchanged(self, self.qc(body, "TD", helix=False), body), False)
        with self.subTest(case_id="HX-01/v1_historical"):
            body = HX_v1_body()
            self.assertIs(_unchanged(self, self.qc(body, "Q"), body), False)

    def test_hx_02(self):
        """SSE returned / omitted, absence basis and observation shape (B:3686-3764, B:3815-3818)."""
        with self.subTest(case_id="HX-02/positive/returned_false"):
            self.assertIs(self.qc(HX_body("Q", "value"), "Q")(), True)
        with self.subTest(case_id="HX-02/positive/omitted"):
            self.assertIs(self.qc(HX_body("Q", "absent"), "Q")(), True)

        def edit(sse, change):
            body = HX_body("Q", sse)
            change(body)
            return body
        sse = lambda body: body["attributes"]["SqsManagedSseEnabled"]
        every = lambda key, value: lambda body: [entry.update({key: value}) for entry in body["attributes"].values()]
        refusals = (
            ("HX-02/returned/basis_none", "absence-basis-required",
             edit("value", lambda b: sse(b).update(absence_basis=None))),
            ("HX-02/omitted/basis_none", "absence-basis-required",
             edit("absent", lambda b: sse(b).update(absence_basis=None))),
            ("HX-02/returned/value_none", "queue-sse-raw", edit("value", lambda b: sse(b).update(value=None))),
            ("HX-02/returned/raw_bad", "queue-sse-raw", edit("value", lambda b: sse(b).update(raw="False"))),
            ("HX-02/returned/true", "queue-sse", edit("value", lambda b: sse(b).update(raw="true", value=True))),
            ("HX-02/absence_with_raw", "queue-absence", edit("absent", lambda b: sse(b).update(raw="false"))),
            ("HX-02/absence_non_absent_name", "queue-absence", edit("value", lambda b: b["attributes"].update(
                VisibilityTimeout=HX_ent("ABSENCE_CONFIRMED", None, None, HX_B_SSE)))),
            ("HX-02/unobtainable", "queue-attribute-observation", edit("value", lambda b: b["attributes"].update(
                MessageRetentionPeriod=HX_ent("UNOBTAINABLE", None, None)))),
            ("HX-02/not_requested", "queue-attribute-observation",
             edit("absent", lambda b: sse(b).update(requested=False))),
            ("HX-02/names_order", "queue-requested-names", edit("value", lambda b: b.update(
                requested_attribute_names=["VisibilityTimeout"] + [n for n in HX_NAMES if n != "VisibilityTimeout"]))),
            ("HX-02/population", "queue-attribute-population",
             edit("value", lambda b: b["attributes"].pop("RedriveAllowPolicy"))),
            ("HX-02/basis_unexpected", "absence-basis-unexpected",
             edit("value", lambda b: b["attributes"]["VisibilityTimeout"].update(absence_basis=dict(HX_B_SSE)))),
            ("HX-02/source_unknown", "queue-observation-source", edit("value", every("source_ref", "EV-UNKNOWN"))),
            ("HX-02/observed_future", "queue-observation-source",
             edit("value", every("observed_at", "2026-12-01T12:11:00Z"))),
            ("HX-02/entry_mismatch", "queue-attribute-observation",
             edit("value", lambda b: sse(b).update(observed_at="2026-12-01T12:04:00Z"))),
            ("HX-02/entry_extra_key", "security-fields",
             edit("value", lambda b: b["attributes"]["VisibilityTimeout"].update(note=1))),
        )
        for case_id, reason, body in refusals:
            with self.subTest(case_id=case_id):
                self.qc_refused(reason, body, "Q")

    def test_hx_03(self):
        """Independent reader registry (B:3664-3678) and notification document generation (B:3530-3566).

        Registry acceptance checks a fixed roster entry; key_sha256 is not a signature and acceptance is not
        evidence of forgery resistance."""
        with self.subTest(case_id="HX-03/positive"):
            self.assertIs(self.qc(HX_body("Q"), "Q")(), True)

        def roster(change):
            ctx = HX_ctx()
            change(ctx["independent_readers"]["unit-queue-reader"])
            return ctx
        state = "independent-reader-state"
        ctx_cases = (
            ("HX-03/generation_8", state, roster(lambda r: r.update(generation=8))),
            ("HX-03/revoked", state, roster(lambda r: r.update(status="REVOKED"))),
            ("HX-03/kind", state, roster(lambda r: r.update(kind="helix-transport-inventory"))),
            ("HX-03/self_produced", state, roster(lambda r: r.update(producer_id="unit-queue-reader"))),
            ("HX-03/expires_eq_now", state, roster(lambda r: r.update(expires_at="2026-12-01T12:10:00Z"))),
            ("HX-03/not_before_future", state, roster(lambda r: r.update(not_before="2026-12-01T12:11:00Z"))),
            ("HX-03/reader_id_mismatch", state, roster(lambda r: r.update(reader_id="unit-other-reader"))),
        )
        for case_id, reason, ctx in ctx_cases:
            with self.subTest(case_id=case_id):
                self.qc_refused(reason, HX_body("Q"), "Q", context=ctx)
        for case_id, generation in (("HX-03/body_gen_true", True), ("HX-03/body_gen_str", "7")):
            with self.subTest(case_id=case_id):
                body = HX_body("Q")
                body["reader_generation"] = generation
                self.qc_refused(state, body, "Q")
        with self.subTest(case_id="HX-03/unknown_reader"):
            body = HX_body("Q")
            body["reader"] = "unit-other-reader"
            self.qc_refused("independent-reader", body, "Q")
        with self.subTest(case_id="HX-03/no_registry"):
            ctx = HX_ctx()
            del ctx["independent_readers"]
            self.qc_refused("independent-reader", HX_body("Q"), "Q", context=ctx)
        with self.subTest(case_id="HX-03/document_positive"):
            args, doc = HX_documents()
            self.assertEqual(_unchanged(self, lambda: B._notification_documents(*args), args), ({"q": doc}, [HX_SRC]))
        documents = (
            ("HX-03/doc_future", dict(doc_edit=lambda d: d.update(observed_at="2026-12-01T12:11:00Z"))),
            ("HX-03/doc_valid_until_now", dict(doc_edit=lambda d: d.update(valid_until="2026-12-01T12:10:00Z"))),
            ("HX-03/doc_digest", dict(info_edit=lambda i: i["documents"]["q"].update(raw_sha256=LFG_H("0")))),
        )
        for case_id, change in documents:
            with self.subTest(case_id=case_id):
                args, _ = HX_documents(**change)
                _refused(self, "notification-document-generation", lambda: B._notification_documents(*args), args)

    def test_hx_04(self):
        """Absence basis record refusals and the current verifier behaviour (B:3681-3700).

        The synthetic baseline is not a positive for verifier independence or signatures: HX-04 authenticity
        stays held (decided). verifier_missing pins the present KeyError only; it is not a contract reason."""
        with self.subTest(case_id="HX-04/baseline"):
            self.assertIs(self.qc(HX_body("Q"), "Q")(), True)
            self.assertIsNone(B._absence_basis(dict(HX_B_SSE), "sqs:GetQueueAttributes", "SqsManagedSseEnabled",
                                               "VALUE_OBSERVED", (HX_ctx(), N12, dict(S12), "unit-queue-reader")))

        def record(change):
            ctx = HX_ctx()
            change(ctx["evidence_catalog"])
            return ctx
        sse = lambda catalog_: catalog_["EV-SSE-SRC"]
        cases = (
            ("HX-04/digest", "absence-basis-record", record(lambda c: sse(c).update(sha256=LFG_H("0")))),
            ("HX-04/scope", "absence-basis-record",
             record(lambda c: sse(c)["scope"].update(account_id=LF71_OWNER))),
            ("HX-04/status", "absence-basis-record", record(lambda c: sse(c).update(status="REVOKED"))),
            ("HX-04/class", "absence-basis-record", record(lambda c: sse(c).update({"class": "OFFLINE"}))),
            ("HX-04/expired", "absence-basis-record",
             record(lambda c: sse(c).update(expires_at="2026-12-01T12:10:00Z"))),
            ("HX-04/verifier_eq_reader", "absence-basis-record",
             record(lambda c: sse(c).update(verifier="unit-queue-reader"))),
            ("HX-04/missing_record", "absence-basis-record", record(lambda c: c.pop("EV-SSE-SRC"))),
            ("HX-04/subject_generation", "security-mismatch",
             record(lambda c: sse(c)["subject"].update(generation=4))),
            ("HX-04/subject_api", "security-mismatch",
             record(lambda c: sse(c)["subject"].update(api="sqs:GetQueueUrl"))),
            ("HX-04/subject_attribute", "security-mismatch",
             record(lambda c: sse(c)["subject"].update(attribute="RedrivePolicy"))),
            ("HX-04/subject_outcome", "security-mismatch",
             record(lambda c: sse(c)["subject"].update(outcome="ABSENCE_CONFIRMED"))),
        )
        for case_id, reason, ctx in cases:
            with self.subTest(case_id=case_id):
                self.qc_refused(reason, HX_body("Q"), "Q", context=ctx)
        for case_id, reason, change in (
                ("HX-04/basis_shape_id", "absence-basis-shape", {"evidence_id": "ev-sse"}),
                ("HX-04/basis_shape_gen", "absence-basis-shape", {"generation": 0}),
                ("HX-04/basis_shape_gen_bool", "absence-basis-shape", {"generation": True}),
                ("HX-04/basis_extra", "security-fields", {"note": 1})):
            with self.subTest(case_id=case_id):
                body = HX_body("Q")
                body["attributes"]["SqsManagedSseEnabled"]["absence_basis"].update(change)
                self.qc_refused(reason, body, "Q")
        with self.subTest(case_id="HX-04/verifier_missing"):
            ctx = record(lambda c: sse(c).pop("verifier"))
            with self.assertRaises(KeyError) as caught:
                self.qc(HX_body("Q"), "Q", context=ctx)()
            self.assertEqual(caught.exception.args, ("verifier",))

    def test_hx_06(self):
        """Collector R.transport_body with pre-set responses, then the B6 registry check in B._helix_transport.

        The collector output is not an approval: archive_replay_authorized stays None and no ManagedBy basis
        is produced, so the binder refuses it."""
        with self.subTest(case_id="HX-06/collect"):
            transport = self.collect(HX_transport_responses())
            self.assertEqual(transport, HX_transport_expected())
            self.assertIsNone(transport["archive_replay_authorized"])
            self.assertIsNone(transport["rule_managed_by"][HX_DSP]["absence_basis"])
        with self.subTest(case_id="HX-06/collector_output_not_approval"):
            transport = self.collect(HX_transport_responses())
            _refused(self, "absence-basis-required", lambda: B._helix_transport(dict(S12), transport, HX_ctx(), N12),
                     transport)
        with self.subTest(case_id="HX-06/continuation_token"):
            transport = self.collect(HX_transport_responses(next_token=True))
            self.assertIs(transport["listing_complete"]["ListTargetsByRule"], False)
            _refused(self, "security-mismatch", lambda: B._helix_transport(dict(S12), transport, HX_ctx(), N12),
                     transport)
        with self.subTest(case_id="HX-06/managed_by_value"):
            transport = self.collect(HX_transport_responses(managed_by="events.amazonaws.com"))
            self.assertEqual(transport["rule_managed_by"][HX_DSP],
                             {"state": "VALUE_OBSERVED", "value": "events.amazonaws.com", "absence_basis": None})
            _refused(self, "helix-managed-rule", lambda: B._helix_transport(dict(S12), transport, HX_ctx(), N12),
                     transport)
        registry = (
            ("HX-06/registry_generation", "independent-reader-state", lambda r: r.update(generation=12)),
            ("HX-06/registry_kind", "independent-reader-state", lambda r: r.update(kind="helix-sqs-queue-v2")),
        )
        for case_id, reason, change in registry:
            with self.subTest(case_id=case_id):
                transport = self.collect(HX_transport_responses())
                ctx = HX_ctx()
                change(ctx["independent_readers"]["unit-transport-reader"])
                _refused(self, reason, lambda: B._helix_transport(dict(S12), transport, ctx, N12), transport, ctx)
        with self.subTest(case_id="HX-06/unknown_reader"):
            transport = self.collect(HX_transport_responses(), reader="unit-x-reader")
            _refused(self, "independent-reader", lambda: B._helix_transport(dict(S12), transport, HX_ctx(), N12),
                     transport)

    def test_hx_07(self):
        """B._helix_transport refusals (B:4141-4205) against a synthetic transport.

        baseline_witness only shows the fixture is consistent: archive_replay_authorized=False is a fixture value,
        not an independent authority's decision (HX-07 independent-authority positive stays held, decided)."""
        with self.subTest(case_id="HX-07/baseline_witness"):
            transport = HX_T7()
            self.assertIsNone(_unchanged(self, lambda: B._helix_transport(dict(S12), transport, HX_ctx(), N12),
                                         transport))
        basis = {"evidence_id": "EV-MGD-SRC", "generation": 3, "digest": LFG_H("4")}
        other_rule = "arn:aws:events:ca-central-1:%s:rule/unitpf-dev-eventbus-ops/unitpf-dev-rule-other" % HX_ACCT

        def fwd(t):
            return t["rule_targets_by_arn"][HX_FWD]["helix-bus"]

        def dsp(t):
            return t["rule_targets_by_arn"][HX_DSP]["helix-queue"]
        cases = (
            ("managed_value", "helix-managed-rule", lambda t: t["rule_managed_by"].update({HX_DSP: {
                "state": "VALUE_OBSERVED", "value": "events.amazonaws.com", "absence_basis": None}})),
            ("pagination", "security-mismatch", lambda t: t["listing_complete"].update(ListRules=False)),
            ("ownership_population", "helix-rule-ownership-population", lambda t: t["rule_managed_by"].update(
                {HX_FWD: {"state": "ABSENCE_CONFIRMED", "value": None, "absence_basis": dict(basis)}})),
            ("extra_bus_rule", "helix-application-rules", lambda t: (
                t.update(bus_rule_arns=[HX_DSP, other_rule]),
                t["rule_managed_by"].update({other_rule: {"state": "ABSENCE_CONFIRMED", "value": None,
                                                          "absence_basis": dict(basis)}}))),
            ("basis_none", "absence-basis-required", lambda t: t["rule_managed_by"][HX_DSP].update(absence_basis=None)),
            ("retry_age_bool", "helix-retry-policy-range",
             lambda t: fwd(t)["retry_policy"].update(maximum_event_age_in_seconds=True)),
            ("retry_age_range", "helix-retry-policy-range",
             lambda t: fwd(t)["retry_policy"].update(maximum_event_age_in_seconds=86401)),
            ("retry_attempts_range", "helix-retry-policy-range",
             lambda t: dsp(t)["retry_policy"].update(maximum_retry_attempts=186)),
            ("retry_attempts_negative", "helix-retry-policy-range",
             lambda t: dsp(t)["retry_policy"].update(maximum_retry_attempts=-1)),
            ("retry_in_range_diff", "security-mismatch",
             lambda t: fwd(t)["retry_policy"].update(maximum_event_age_in_seconds=3600)),
            ("retry_shape", "helix-retry-policy-shape", lambda t: fwd(t)["retry_policy"].pop("maximum_retry_attempts")),
            ("target_shape", "helix-target-shape", lambda t: dsp(t).pop("retry_policy")),
            ("target_population", "helix-target-population",
             lambda t: t["rule_targets_by_arn"].update({HX_FWD: []})),
            ("consumer_population", "helix-consumer-population",
             lambda t: t["queue_consumers_by_arn"].pop(HX_ARN(HX_TDN))),
            ("consumer_id", "helix-consumer-id",
             lambda t: t["queue_consumers_by_arn"].update({HX_ARN(HX_QN): [HX_UUID, HX_UUID]})),
            ("replay_none", "security-mismatch", lambda t: t.update(archive_replay_authorized=None)),
            ("redrive_map", "security-mismatch",
             lambda t: t["redrive_sources_by_queue_arn"].update({HX_ARN(HX_PDN): []})),
            ("forward_role", "security-mismatch", lambda t: fwd(t).update(role_arn=None)),
            ("reader_generation", "independent-reader-state", lambda t: t.update(reader_generation=12)),
        )
        for case, reason, change in cases:
            with self.subTest(case_id="HX-07/" + case):
                transport = HX_T7()
                change(transport)
                _refused(self, reason, lambda: B._helix_transport(dict(S12), transport, HX_ctx(), N12), transport)

    def test_hx_08(self):
        """R.main(argv) argument validation and propagation (no CLI process, no AWS; R.aws is a pre-set fake).

        This does not claim that queue_body / transport_body validate arguments themselves."""
        base = ["--reader-id", "unit-queue-reader", "--reader-generation", "7", "--source-ref", HX_SRC,
                "--queue-url", HX_URL(HX_QN), "--bus-name", "unitpf-dev-eventbus-ops", "--rule-arn", HX_FWD,
                "--rule-arn", HX_DSP, "--topic-arn", HX_FAULT, "--archive-name", "unitpf-dev-eventbus-ops"]

        def replace(flag, value):
            argv = list(base)
            argv[argv.index(flag) + 1] = value
            return argv
        without = [a for i, a in enumerate(base) if a != "--reader-generation" and
                   (i == 0 or base[i - 1] != "--reader-generation")]
        abbreviated = ["--reader-gen" if a == "--reader-generation" else a for a in base]
        refused = (("HX-08/generation_zero", replace("--reader-generation", "0")),
                   ("HX-08/generation_missing", without),
                   ("HX-08/generation_non_int", replace("--reader-generation", "seven")),
                   ("HX-08/reader_id_bad", replace("--reader-id", "UQ")),
                   ("HX-08/abbrev_refused", abbreviated))
        for case_id, argv in refused:
            with self.subTest(case_id=case_id):
                calls, out, err = [], io.StringIO(), io.StringIO()
                with mock.patch.object(self.R, "aws", lambda *a: calls.append(a)), \
                        contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    with self.assertRaises(SystemExit) as caught:
                        self.R.main(argv)
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual((calls, out.getvalue()), ([], ""))

        class FixedClock:
            @staticmethod
            def now(tz=None):
                return datetime(2026, 12, 1, 12, 5, tzinfo=timezone.utc)
        queue_identity = {"Attributes": {"QueueArn": HX_ARN(HX_QN), "Policy": json.dumps(HX_policy("Q"))}}
        queue_values = {"Attributes": {"MessageRetentionPeriod": "345600", "ReceiveMessageWaitTimeSeconds": "20",
                                       "RedriveAllowPolicy": '{"redrivePermission":"denyAll"}',
                                       "RedrivePolicy": json.dumps({"deadLetterTargetArn": HX_ARN(HX_PDN),
                                                                    "maxReceiveCount": 5}),
                                       "SqsManagedSseEnabled": "false", "VisibilityTimeout": "185"}}
        transport = [row for row in HX_transport_responses()
                     if not (row[0][0] in ("lambda", "sqs") and HX_QN + "-dlq" in row[0][-1])
                     and not (row[0][0] in ("lambda", "sqs") and HX_TDN in row[0][-1])]
        responses = [(("sqs", "get-queue-attributes", "--queue-url", HX_URL(HX_QN), "--attribute-names", "QueueArn",
                       "KmsMasterKeyId", "Policy"), queue_identity),
                     (("sqs", "get-queue-attributes", "--queue-url", HX_URL(HX_QN), "--attribute-names", *HX_NAMES),
                      queue_values)] + transport
        with self.subTest(case_id="HX-08/valid"):
            self.assertEqual(len(responses), 12)
            calls, answers, out = [], list(responses), io.StringIO()

            def read(*args):
                calls.append(args)
                expected_args, response = answers.pop(0)
                self.assertEqual(args, expected_args)
                return deepcopy(response)
            with mock.patch.object(self.R, "aws", read), mock.patch.object(self.R, "datetime", FixedClock), \
                    contextlib.redirect_stdout(out):
                self.R.main(base)
            self.assertEqual(calls, [args for args, _ in responses])
            text = out.getvalue()
            output = json.loads(text)
            self.assertEqual(text, json.dumps(output, indent=2, sort_keys=True) + "\n")
            queue = output["queues"][HX_ARN(HX_QN)]
            self.assertEqual((queue["reader_generation"], output["transport"]["reader_generation"]), (7, 7))
            self.assertIs(type(queue["reader_generation"]), int)
            self.assertEqual((queue["reader"], output["transport"]["reader"]), ("unit-queue-reader",) * 2)
            self.assertRegex(output["observed_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
            self.assertEqual(output["observed_at"], HX_OBS_AT)
            for entry in queue["attributes"].values():
                self.assertEqual((entry["observed_at"], entry["source_ref"]), (output["observed_at"], HX_SRC))

    def test_hx_01_public_e138(self):
        """Public E138 is a witness that every leaf check passes, shown by PB(dependency-group-incomplete).
        Helix group READY is unreachable because of the contract gap at _notification_keys B:4092 (G-KEY).
        The transport is synthetic and is not proof of an independent authority."""
        def run(edit=None, observation_edge="E100", strip_readback=False):
            world = NT_helix_world()
            leaf = NT_e138(world, edit)
            docs = None
            if strip_readback:
                docs = {k: v for k, v in leaf["docs"].items() if not k.startswith("transport_readback")}
            kwargs = NT_bind(world, "E138", leaf, NT_HELIX_CFG, observation_edge, docs=docs)
            return (lambda: bind_edge("E138", leaf["envelope_bytes"], **kwargs)), (world, leaf, kwargs)

        with self.subTest(case_id="HX-01.public.E138.witness"):
            call, inputs = run()
            self.assertEqual(_unchanged(self, call, *inputs), NT_pb("dependency-group-incomplete"))
        with self.subTest(case_id="HX-01.public.E138.td_timer_plus1"):
            call, inputs = run(lambda b: NT_set_timer(b["dlq"], "VisibilityTimeout", 31))
            _refused(self, "security-mismatch", call, *inputs)
        with self.subTest(case_id="HX-01.public.E138.td_retention_plus1"):
            call, inputs = run(lambda b: NT_set_timer(b["dlq"], "MessageRetentionPeriod", 1209601))
            _refused(self, "security-mismatch", call, *inputs)

        def redrive_present(b):
            r = {"deadLetterTargetArn": NT_SQS["PD"], "maxReceiveCount": 5}
            b["dlq"]["attributes"]["RedrivePolicy"] = NT_entry("VALUE_OBSERVED", json.dumps(r), r, "EV-E138-DLQ")
        with self.subTest(case_id="HX-01.public.E138.td_redrive_present"):
            call, inputs = run(redrive_present)
            _refused(self, "queue-additional-redrive", call, *inputs)
        with self.subTest(case_id="HX-01.public.E138.td_reader_generation"):
            call, inputs = run(lambda b: b["dlq"].update(reader_generation=8))
            _refused(self, "independent-reader-state", call, *inputs)
        with self.subTest(case_id="HX-01.public.E138.replay_none"):
            call, inputs = run(lambda b: b["transport"].update(archive_replay_authorized=None))
            _refused(self, "security-mismatch", call, *inputs)
        with self.subTest(case_id="HX-01.public.E138.bus_rule"):
            call, inputs = run(lambda b: b["bus"].update(rule_arns=[NT_FWD]))
            _refused(self, "helix-bus-identity", call, *inputs)
        with self.subTest(case_id="HX-01.public.E138.dlq_key"):
            call, inputs = run(lambda b: b["dlq"].update(kms_key_arn=NT_LOGKEY))
            _refused(self, "helix-transport", call, *inputs)
        with self.subTest(case_id="HX-01.public.E138.readback_missing"):
            call, inputs = run(strip_readback=True)
            self.assertEqual(_unchanged(self, call, *inputs), NT_pb("notification-readback-required"))
        with self.subTest(case_id="HX-01.public.E138.anchor_e101"):
            call, inputs = run(observation_edge="E101")
            _refused(self, "dependency-order", call, *inputs)

    def test_hx_04_public(self):
        """HX-04 public pins only the current refusal. Verifier independence and signatures are a separate
        contract (SOURCE_GAP, held and decided). No assert treats a missing verifier as success."""
        def run(context_edit=None):
            world = NT_helix_world()
            leaf = NT_e138(world)
            kwargs = NT_bind(world, "E138", leaf, NT_HELIX_CFG, "E100", context_edit=context_edit)
            return (lambda: bind_edge("E138", leaf["envelope_bytes"], **kwargs)), (world, leaf, kwargs)

        with self.subTest(case_id="HX-04.public.baseline"):
            call, inputs = run()
            self.assertEqual(_unchanged(self, call, *inputs), NT_pb("dependency-group-incomplete"))
        with self.subTest(case_id="HX-04.public.sse_verifier_missing"):
            call, inputs = run(NT_drop_verifier("EV-SSE-SRC"))
            _refused(self, "generation-input-invalid", call, *inputs)
        with self.subTest(case_id="HX-04.public.mgd_verifier_missing"):
            call, inputs = run(NT_drop_verifier("EV-MGD-SRC"))
            _refused(self, "generation-input-invalid", call, *inputs)
        with self.subTest(case_id="HX-04.public.sse_verifier_reader"):
            call, inputs = run(lambda c: c["evidence_catalog"]["EV-SSE-SRC"].update(verifier="unit-queue-reader"))
            _refused(self, "absence-basis-record", call, *inputs)
        with self.subTest(case_id="HX-04.public.sse_record_missing"):
            call, inputs = run(lambda c: c["evidence_catalog"].pop("EV-SSE-SRC"))
            _refused(self, "absence-basis-record", call, *inputs)

        phases = {"observability": ["observability:base"]}
        with self.subTest(case_id="HX-04.bundle.baseline"):
            world = NT_helix_world()
            leaf = NT_e138(world)
            observation = NT_bundle(world, leaf)
            self.assertEqual(_unchanged(self, lambda: B.bind_handoff_bundle(expected_scope=dict(S12), root_phases=phases,
                                                                            observation=observation, now=N12),
                                        world, leaf, observation, phases), NT_pb("bundle-edge-blocked"))
        with self.subTest(case_id="HX-04.bundle.sse_verifier_missing"):
            world = NT_helix_world()
            leaf = NT_e138(world)
            observation = NT_bundle(world, leaf, NT_drop_verifier("EV-SSE-SRC"))
            self.assertEqual(_unchanged(self, lambda: B.bind_handoff_bundle(expected_scope=dict(S12), root_phases=phases,
                                                                            observation=observation, now=N12),
                                        world, leaf, observation, phases), NT_pb("bundle-observation-refused"))

    def test_hx_01_public_e139(self):
        """Public E139 witness (Q and PD queue contracts); not an operational pass (G-KEY, B:4092)."""
        def run(edit=None, strip_readback=False):
            world = NT_helix_world()
            leaf = NT_e139(world, edit)
            docs = None
            if strip_readback:
                docs = {k: v for k, v in leaf["docs"].items() if not k.startswith("transport_readback")}
            kwargs = NT_bind(world, "E139", leaf, NT_HELIX_CFG, "E101", docs=docs)
            return (lambda: bind_edge("E139", leaf["envelope_bytes"], **kwargs)), (world, leaf, kwargs)

        with self.subTest(case_id="HX-01.public.E139.witness"):
            call, inputs = run()
            self.assertEqual(_unchanged(self, call, *inputs), NT_pb("dependency-group-incomplete"))
        with self.subTest(case_id="HX-01.public.E139.q_timer_plus1"):
            call, inputs = run(lambda b: NT_set_timer(b["queue"], "VisibilityTimeout", 186))
            _refused(self, "security-mismatch", call, *inputs)

        def pd_allow_target(b):
            p = {"redrivePermission": "byQueue", "sourceQueueArns": [NT_SQS["TD"]]}
            b["dlq"]["attributes"]["RedriveAllowPolicy"].update(raw=json.dumps(p), value=p)
        with self.subTest(case_id="HX-01.public.E139.pd_allow_target"):
            call, inputs = run(pd_allow_target)
            _refused(self, "security-mismatch", call, *inputs)
        with self.subTest(case_id="HX-01.public.E139.consumer_uuid"):
            call, inputs = run(lambda b: b["transport"]["queue_consumers_by_arn"].update(
                {NT_SQS["Q"]: ["1f1e2d3c-4b5a-4968-8776-655443322110"]}))
            _refused(self, "helix-consumer", call, *inputs)
        with self.subTest(case_id="HX-01.public.E139.table_protection"):
            call, inputs = run(lambda b: b["table"].update(deletion_protection_enabled=False))
            _refused(self, "helix-queue", call, *inputs)
        with self.subTest(case_id="HX-01.public.E139.secret_stage"):
            call, inputs = run(lambda b: b["mutation"].update(version_stages=["AWSPREVIOUS"]))
            _refused(self, "helix-credential", call, *inputs)
        with self.subTest(case_id="HX-01.public.E139.rule_enabled"):
            call, inputs = run(lambda b: b["forward"].update(state="ENABLED"))
            _refused(self, "helix-rule-identity", call, *inputs)
        with self.subTest(case_id="HX-01.public.E139.readback_missing"):
            call, inputs = run(strip_readback=True)
            self.assertEqual(_unchanged(self, call, *inputs), NT_pb("notification-readback-required"))


# ---- Batch 12B: graph integration (DEP-17 full traversal and teardown, extended inventory, legacy roots) ----
# Copied constants from the fixed source 6196d7c (infra/catalog/dependencies.json, interfaces/contracts.json,
# directories.json, root_catalog.json). Expectations are never read back from catalog() or B.* for comparison.
IG_REPO = Path(__file__).resolve().parents[2]
IG_SCOPE = dict(project="sample", environment="dev", partition="aws", account_id="000000000000", region="ca-central-1")
IG_NOW = datetime(2026, 12, 1, 12, 10, tzinfo=timezone.utc)
IG_COMMIT = "a" * 40
IG_LINEAGE = "00000000-0000-0000-0000-000000000000"
IG_OTHER_LINEAGE = "11111111-1111-1111-1111-111111111111"
IG_GATES = ("B-01", "B-02", "B-03", "B-04", "B-05", "B-06", "B-07", "V-01", "V-02")
IG_TEARDOWN = "CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"
IG_SCOPE_BINDING = "SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION"
IG_INVENTORY_ONLY = ("artifactory", "cost-guardrails", "external-services", "storage", "technology-selection",
                     "vault-config")
IG_LEGACY_ROOTS = ("tfstate", "network", "platform", "api", "serverless-api", "registry", "developer-access")
IG_INT00_BLOB = "dbb46086b6023eb4224d812080791d55cdc5b323"
IG_REQUEST = {  # route -> (refusal for a wrong consumer phase, blocked reason when every input is None)
    "DEPENDENT": ("dependency-request", "dependency-context-missing"),
    "STORAGE": ("storage-request", "storage-observation-missing"),
    "SECURITY": ("security-request", "security-observation-missing"),
    "DELIVERY": ("delivery-request", "delivery-observation-missing"),
    "EGRESS_VAULT": ("egress-vault-request", "egress-vault-observation-missing"),
}
IG_ROUTES = {
    'LEGACY_BIND': (  # 90
        'E001', 'E002', 'E003', 'E004', 'E005', 'E006', 'E007', 'E008', 'E009', 'E010',
        'E011', 'E012', 'E013', 'E014', 'E015', 'E016', 'E017', 'E018', 'E019', 'E020',
        'E021', 'E022', 'E023', 'E024', 'E025', 'E026', 'E027', 'E028', 'E029', 'E030',
        'E031', 'E032', 'E033', 'E034', 'E035', 'E036', 'E037', 'E038', 'E039', 'E040',
        'E041', 'E042', 'E043', 'E044', 'E045', 'E046', 'E047', 'E048', 'E049', 'E050',
        'E051', 'E052', 'E053', 'E054', 'E055', 'E056', 'E057', 'E058', 'E059', 'E060',
        'E061', 'E062', 'E063', 'E064', 'E066', 'E068', 'E069', 'E070', 'E071', 'E072',
        'E073', 'E074', 'E075', 'E076', 'E077', 'E078', 'E079', 'E080', 'E081', 'E082',
        'E083', 'E084', 'E085', 'E086', 'E087', 'E088', 'E089', 'E090', 'E091', 'E092',
    ),
    'DEPENDENT': (  # 23
        'E065', 'E067', 'E120', 'E121', 'E122', 'E123', 'E124', 'E125', 'E126', 'E127',
        'E128', 'E129', 'E130', 'E131', 'E132', 'E133', 'E134', 'E135', 'E136', 'E137',
        'E138', 'E139', 'E140',
    ),
    'SELECTION': (  # 14
        'E093', 'E094', 'E095', 'E096', 'E097', 'E098', 'E099', 'E100', 'E101', 'E102',
        'E103', 'E104', 'E105', 'E106',
    ),
    'STORAGE': (  # 5
        'E107', 'E108', 'E109', 'E110', 'E111',
    ),
    'DELIVERY': (  # 4
        'E114', 'E115', 'E116', 'E117',
    ),
    'SECURITY': (  # 2
        'E112', 'E113',
    ),
    'EGRESS_VAULT': (  # 2
        'E118', 'E119',
    ),
}
IG_NON_LEGACY_CONSUMERS = {  # 50 copied constants (dependencies.json at 6196d7c)
    'E065': 'observability:signals', 'E067': 'ops-automation:dispatch', 'E093': 'artifactory:selection-bound',
    'E094': 'data-streaming:selection-bound', 'E095': 'data-warehouse:selection-bound', 'E096': 'database:selection-bound',
    'E097': 'external-services:selection-bound', 'E098': 'network-protection:selection-bound', 'E099': 'network:selection-bound',
    'E100': 'observability:selection-bound', 'E101': 'ops-automation:selection-bound', 'E102': 'platform-addons:selection-bound',
    'E103': 'platform:selection-bound', 'E104': 'registry:selection-bound', 'E105': 'security-baseline:selection-bound',
    'E106': 'vault-config:selection-bound', 'E107': 'security-baseline:storage-bound', 'E108': 'security-baseline:storage-bound',
    'E109': 'backup:storage-bound', 'E110': 'data-streaming:storage-bound', 'E111': 'data-warehouse:storage-bound',
    'E112': 'external-services:audit-bound', 'E113': 'external-services:lake-bound', 'E114': 'observability:splunk-destination-bound',
    'E115': 'observability:log-failure-bound', 'E116': 'external-services:metrics-failure-bound', 'E117': 'observability:pagerduty-destination-bound',
    'E118': 'observability:egress-bound', 'E119': 'platform-addons:vault-bound', 'E120': 'api:waf-bound',
    'E121': 'database:resource', 'E122': 'data-streaming:base', 'E123': 'data-warehouse:base',
    'E124': 'data-warehouse:base', 'E125': 'database:compute-bound', 'E126': 'data-streaming:compute-bound',
    'E127': 'data-warehouse:compute-bound', 'E128': 'platform:database-egress-bound', 'E129': 'platform:streaming-egress-bound',
    'E130': 'platform:warehouse-egress-bound', 'E131': 'platform:search-egress-bound', 'E132': 'api:waf-bound',
    'E133': 'api:backend-ready', 'E134': 'storage:base', 'E135': 'platform-addons:jfrog-app-bound',
    'E136': 'observability:base', 'E137': 'observability:base', 'E138': 'observability:base',
    'E139': 'ops-automation:dispatch', 'E140': 'observability:base',
}
IG_PURE_PHASES = {  # 29 consumer phases whose incoming edges are all legacy _bind edges (70 edges)
    'access:base': ('E081',),
    'api:base': ('E019', 'E020', 'E076'),
    'backup:association': ('E062', 'E063'),
    'backup:vault': ('E037', 'E038', 'E088'),
    'data-streaming:delivery': ('E068', 'E069'),
    'data-warehouse:dag': ('E071', 'E072', 'E073'),
    'data-warehouse:mwaa-ready': ('E070',),
    'database:protected': ('E061', 'E064'),
    'developer-access:base': ('E010', 'E079'),
    'ec2-service:base': ('E012', 'E045', 'E046', 'E092'),
    'edge:base': ('E029', 'E030', 'E084'),
    'edge:origin-ready': ('E052', 'E053', 'E054'),
    'kms:base': ('E080',),
    'network-protection:dns': ('E001', 'E083'),
    'network-protection:firewall': ('E002', 'E003', 'E027', 'E028'),
    'network-protection:ready': ('E004',),
    'network:base': ('E015', 'E016', 'E074'),
    'network:protected-routes': ('E005', 'E006'),
    'network:ready': ('E007', 'E008'),
    'ops-automation:base': ('E035', 'E036', 'E087'),
    'platform-addons:argo-ready': ('E058',),
    'platform-addons:prerequisites': ('E043', 'E044', 'E055', 'E056', 'E091'),
    'platform-addons:protected-bootstrap': ('E057',),
    'platform-addons:workloads': ('E059', 'E060'),
    'platform:base': ('E009', 'E017', 'E018', 'E075'),
    'registry:base': ('E023', 'E024', 'E078'),
    'security-baseline:base': ('E025', 'E026', 'E082'),
    'security-baseline:certificate-ready': ('E047',),
    'serverless-api:base': ('E021', 'E022', 'E077'),
}
IG_PHASES = (  # 79
    'access:base', 'api:backend-ready', 'api:base', 'api:waf-bound',
    'artifactory:repositories-ready', 'artifactory:selection-bound', 'backup:association', 'backup:storage-bound',
    'backup:vault', 'data-streaming:base', 'data-streaming:compute-bound', 'data-streaming:delivery',
    'data-streaming:selection-bound', 'data-streaming:storage-bound', 'data-warehouse:base', 'data-warehouse:compute-bound',
    'data-warehouse:dag', 'data-warehouse:mwaa-ready', 'data-warehouse:selection-bound', 'data-warehouse:storage-bound',
    'database:compute-bound', 'database:protected', 'database:resource', 'database:selection-bound',
    'developer-access:base', 'ec2-service:base', 'edge:base', 'edge:origin-ready',
    'external-services:audit-bound', 'external-services:configured', 'external-services:lake-bound', 'external-services:metrics-failure-bound',
    'external-services:selection-bound', 'kms:base', 'network-protection:dns', 'network-protection:firewall',
    'network-protection:ready', 'network-protection:selection-bound', 'network:base', 'network:protected-routes',
    'network:ready', 'network:selection-bound', 'observability:base', 'observability:egress-bound',
    'observability:log-failure-bound', 'observability:pagerduty-destination-bound', 'observability:selection-bound', 'observability:signals',
    'observability:splunk-destination-bound', 'ops-automation:base', 'ops-automation:dispatch', 'ops-automation:selection-bound',
    'platform-addons:argo-ready', 'platform-addons:jfrog-app-bound', 'platform-addons:prerequisites', 'platform-addons:protected-bootstrap',
    'platform-addons:selection-bound', 'platform-addons:vault-bound', 'platform-addons:workloads', 'platform:base',
    'platform:database-egress-bound', 'platform:search-egress-bound', 'platform:selection-bound', 'platform:streaming-egress-bound',
    'platform:warehouse-egress-bound', 'registry:base', 'registry:selection-bound', 'security-baseline:audit-ready',
    'security-baseline:base', 'security-baseline:certificate-ready', 'security-baseline:lake-ready', 'security-baseline:selection-bound',
    'security-baseline:storage-bound', 'serverless-api:base', 'storage:base', 'technology-selection:resolved',
    'tfstate:bootstrap', 'vault-config:configured', 'vault-config:selection-bound',
)
IG_ADDED_PHASES = (  # 42 = IG_PHASES minus the 37 phases of directories.json
    'api:waf-bound', 'artifactory:repositories-ready', 'artifactory:selection-bound', 'backup:storage-bound',
    'data-streaming:compute-bound', 'data-streaming:selection-bound', 'data-streaming:storage-bound', 'data-warehouse:compute-bound',
    'data-warehouse:selection-bound', 'data-warehouse:storage-bound', 'database:compute-bound', 'database:selection-bound',
    'external-services:audit-bound', 'external-services:configured', 'external-services:lake-bound', 'external-services:metrics-failure-bound',
    'external-services:selection-bound', 'network-protection:selection-bound', 'network:selection-bound', 'observability:egress-bound',
    'observability:log-failure-bound', 'observability:pagerduty-destination-bound', 'observability:selection-bound', 'observability:splunk-destination-bound',
    'ops-automation:selection-bound', 'platform-addons:jfrog-app-bound', 'platform-addons:selection-bound', 'platform-addons:vault-bound',
    'platform:database-egress-bound', 'platform:search-egress-bound', 'platform:selection-bound', 'platform:streaming-egress-bound',
    'platform:warehouse-egress-bound', 'registry:selection-bound', 'security-baseline:audit-ready', 'security-baseline:lake-ready',
    'security-baseline:selection-bound', 'security-baseline:storage-bound', 'storage:base', 'technology-selection:resolved',
    'vault-config:configured', 'vault-config:selection-bound',
)
IG_ROOT_TWO_CYCLES = frozenset({  # 8 root pairs with edges both ways (phase graph stays acyclic)
    ('api', 'edge'), ('backup', 'database'), ('data-streaming', 'data-warehouse'),
    ('data-streaming', 'platform'), ('data-warehouse', 'platform'), ('database', 'platform'),
    ('network', 'network-protection'), ('observability', 'ops-automation'),
})
IG_SHARED_PREDICATES = {'api_eks_backend': 2, 'backup_database': 2, 'vpc_data_streaming': 2, 'vpc_data_warehouse': 3}
IG_PAYLOADS = {  # 31 schema-valid synthetic payloads (DEV scope account 000000000000); inputs, not expectations
    'api-ref':
        {'rest_api_id': 'a1b2c3d4e5', 'stage_name': 'dev'},
    'argo-readiness':
        {'capability_arn': 'arn:aws:eks:ca-central-1:000000000000:capability/sample-dev-eks/argocd/unit',
         'capability_generation': 1,
         'capability_type': 'ARGOCD',
         'evidence_refs': ['EV-INT-ARGO'],
         'namespace': 'argocd',
         'projects': ['sample-dev'],
         'reader_id': 'unit-argo-reader'},
    'artifact-ref':
        {'inventory_sha256': '1111111111111111111111111111111111111111111111111111111111111111',
         'repositories': {'argocd': {'repository_arn': 'arn:aws:ecr:ca-central-1:000000000000:repository/sample/argocd',
                                     'repository_url': '000000000000.dkr.ecr.ca-central-1.amazonaws.com/sample/argocd'}}},
    'backend-ref':
        {'bucket_name': 'sample-dev-tfstate',
         'expected_bucket_owner': '000000000000',
         'key': 'sample/dev/ca-central-1/network/terraform.tfstate',
         'region': 'ca-central-1',
         'use_lockfile': True},
    'backup-coverage':
        {'plan_id': 'sample-dev-plan', 'selection_id': 'sample-dev-selection', 'state': 'COVERED'},
    'backup-target-ref':
        {'backup_mode': 'native', 'resource_arn': 'arn:aws:rds:ca-central-1:000000000000:db:sample-db'},
    'bootstrap-input':
        {'bundle_sha256': '2222222222222222222222222222222222222222222222222222222222222222',
         'cluster_arn': 'arn:aws:eks:ca-central-1:000000000000:cluster/sample-dev-eks',
         'inventory_sha256': '3333333333333333333333333333333333333333333333333333333333333333'},
    'bootstrap-readiness':
        {'evidence_refs': ['EV-INT-BOOT'], 'state': 'READY'},
    'certificate-ref':
        {'certificate_arn': 'arn:aws:acm:ca-central-1:000000000000:certificate/11111111-2222-4333-8444-555555555555',
         'certificate_parameter_name': '/sample/dev/ca-central-1/pki/backend-client-certificate-arn',
         'parameter_version': 1,
         'state': 'READY'},
    'data-route-ref':
        {'catalog_sha256': '4444444444444444444444444444444444444444444444444444444444444444',
         'route_ids': ['stream_to_warehouse']},
    'data-sink-ref':
        {'bucket_arn': 'arn:aws:s3:::sample-dev-stream-sink',
         'copy_role_arn': 'arn:aws:iam::000000000000:role/sample-dev-copy',
         'prefix': 'stream/'},
    'database-ref':
        {'db_identifier': 'sample-db',
         'endpoint': 'example.rds.amazonaws.com',
         'engine': 'rds_postgres',
         'master_secret_arn': 'arn:aws:secretsmanager:ca-central-1:000000000000:secret:sample',
         'port': 5432},
    'dbt-execution-ref':
        {'image_digest': 'sha256:5555555555555555555555555555555555555555555555555555555555555555',
         'namespace': 'data-dbt',
         'role_arn': 'arn:aws:iam::000000000000:role/sample-dev-dbt',
         'service_account': 'dbt-runner'},
    'dns-policy-ref':
        {'association_mode': 'ENFORCE', 'rule_group_ids': ['rslvr-frg-0123456789abcdef0']},
    'edge-ref':
        {'distribution_arn': 'arn:aws:cloudfront::000000000000:distribution/E1ABCDEFGH2',
         'distribution_id': 'E1ABCDEFGH2'},
    'explicit-serverless-ref':
        {'lambda_function_arn': 'arn:aws:lambda:ca-central-1:000000000000:function:sample-dev-api',
         'lambda_function_name': 'sample-dev-api'},
    'firewall-readiness':
        {'firewall_arn': 'arn:aws:network-firewall:ca-central-1:000000000000:firewall/sample-dev-nfw',
         'logging_ready': True,
         'policy_sha256': '6666666666666666666666666666666666666666666666666666666666666666',
         'ready_az_ids': ['cac1-az1']},
    'firewall-ref':
        {'endpoint_ids_by_az_id': {'cac1-az1': 'vpce-0123456789abcdef0'},
         'firewall_arn': 'arn:aws:network-firewall:ca-central-1:000000000000:firewall/sample-dev-nfw',
         'policy_arn': 'arn:aws:network-firewall:ca-central-1:000000000000:firewall-policy/sample-dev-policy',
         'subnet_ids_by_az_id': {'cac1-az1': 'subnet-0123456789abcdef0'}},
    'identity-ref':
        {'permission_boundary_arn': 'arn:aws:iam::000000000000:policy/sample-dev-boundary',
         'roles': {'consumer': 'arn:aws:iam::000000000000:role/sample-dev-consumer'}},
    'key-ref':
        {'keys': {'data': {'alias_name': 'alias/sample-dev-data',
                           'key_arn': 'arn:aws:kms:ca-central-1:000000000000:key/11111111-2222-4333-8444-555555555555'}}},
    'mwaa-ref':
        {'dag_bucket_arn': 'arn:aws:s3:::sample-dev-dags',
         'environment_arn': 'arn:aws:airflow:ca-central-1:000000000000:environment/sample-dev-mwaa',
         'execution_role_arn': 'arn:aws:iam::000000000000:role/sample-dev-mwaa'},
    'network-v1':
        {'endpoint_ids': {},
         'interface_version': 1,
         'internet_gateway_id': None,
         'nat_eips_by_az': {},
         'nat_gateway_ids_by_az': {},
         'private_route_table_id': None,
         'private_route_table_ids_by_az': {},
         'private_route_table_ids_by_subnet': {},
         'private_subnet_ids': {'a': 'subnet-0123456789abcdef0'},
         'public_route_table_id': None,
         'public_subnet_ids': {'a': 'subnet-0123456789abcdef1'},
         'routing_mode': 'per_az',
         'scope': {'account_id': '000000000000', 'environment': 'dev', 'partition': 'aws', 'region': 'ca-central-1'},
         'subnet_azs': {},
         'vpc_cidr': '10.20.0.0/16',
         'vpc_id': 'vpc-0123456789abcdef0'},
    'network-v2':
        {'endpoint_ids': {'gateway': {'s3': 'vpce-0123456789abcdef1'}, 'interface': {}},
         'interface_version': 2,
         'internet_gateway_id': 'igw-0123456789abcdef0',
         'nat_eips_by_az': {},
         'nat_gateway_ids_by_az': {'ca-central-1a': 'nat-0123456789abcdef0'},
         'private_route_table_id': None,
         'private_route_table_ids_by_az': {'ca-central-1a': 'rtb-0123456789abcdef0'},
         'private_route_table_ids_by_subnet': {'a': 'rtb-0123456789abcdef0'},
         'private_subnet_ids': {'a': 'subnet-0123456789abcdef0'},
         'public_route_table_id': 'rtb-0123456789abcdef1',
         'public_subnet_ids': {'a': 'subnet-0123456789abcdef1'},
         'routing_mode': 'per_az',
         'scope': {'account_id': '000000000000',
                   'environment': 'dev',
                   'partition': 'aws',
                   'project': 'sample',
                   'region': 'ca-central-1'},
         'subnet_az_ids': {'private': {'a': 'cac1-az1'}, 'public': {'a': 'cac1-az1'}},
         'subnet_azs': {'private': {'a': 'ca-central-1a'}, 'public': {'a': 'ca-central-1a'}},
         'vpc_cidr': '10.20.0.0/16',
         'vpc_id': 'vpc-0123456789abcdef0'},
    'operations-ref':
        {'event_bus_arn': 'arn:aws:events:ca-central-1:000000000000:event-bus/sample-dev-ops',
         'state_machine_arns': ['arn:aws:states:ca-central-1:000000000000:stateMachine:sample-dev-readback'],
         'tables': {'ops-findings': 'arn:aws:dynamodb:ca-central-1:000000000000:table/sample-dev-ops-findings'}},
    'pki-ref':
        {'certificate_parameter_name': '/sample/dev/ca-central-1/pki/backend-client-certificate-arn',
         'root_ca_arn': 'arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/11111111-2222-4333-8444-555555555551',
         'subordinate_ca_arn': 'arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/11111111-2222-4333-8444-555555555552'},
    'platform-ref':
        {'cluster_arn': 'arn:aws:eks:ca-central-1:000000000000:cluster/sample-dev-eks',
         'cluster_name': 'sample-dev-eks',
         'oidc_provider_arn': 'arn:aws:iam::000000000000:oidc-provider/oidc.eks.ca-central-1.amazonaws.com/id/UNIT',
         'private_ingress': {}},
    'protected-bootstrap-evidence':
        {'admission_policies': ['sample-dev-admission'],
         'bindings': ['sample-dev-binding'],
         'evidence_refs': ['EV-INT-PBE'],
         'rbac_sha256': '7777777777777777777777777777777777777777777777777777777777777777'},
    'route-readiness':
        {'activation_phase': 'VERIFIED',
         'direct_nat_route_present': False,
         'protected_route_table_ids_by_az_id': {'cac1-az1': 'rtb-0123456789abcdef0'}},
    'stream-ref':
        {'msk_cluster_arn': 'arn:aws:kafka:ca-central-1:000000000000:cluster/sample-dev-msk/11111111-2222-4333-8444-555555555555-1',
         'topics': ['events']},
    'vault-ref':
        {'vault_arn': 'arn:aws:backup:ca-central-1:000000000000:backup-vault:sample-dev-vault',
         'vault_lock_mode': 'governance'},
    'warehouse-ref':
        {'namespace_arn': 'arn:aws:redshift-serverless:ca-central-1:000000000000:namespace/11111111-2222-4333-8444-555555555555',
         'workgroup_arn': 'arn:aws:redshift-serverless:ca-central-1:000000000000:workgroup/11111111-2222-4333-8444-555555555556',
         'workgroup_name': 'sample-dev-wg'},
}


def IG_envelope(eid, payload=None):
    interface, version, producer, consumer = LF_LEGACY_LEDGER[eid][:4]
    payload = deepcopy(IG_PAYLOADS[interface] if payload is None else payload)
    root = producer.split(":", 1)[0]
    return dict(schema_version=2, interface_id=interface, interface_version=version,
                producer={"root": root, "phase": producer},
                consumer={"root": consumer.split(":", 1)[0], "phase": consumer},
                deployment_scope=dict(IG_SCOPE), resource_scope=dict(IG_SCOPE), source_commit=IG_COMMIT,
                payload_sha256=_canon(payload),
                state_identity=dict(root=root, backend_kind="LOCAL", state_key=root + "/terraform.tfstate",
                                    lineage=IG_LINEAGE),
                issued_at="2026-12-01T12:00:00Z", expires_at="2026-12-01T12:20:00Z",
                approval_ref="AP-INT-" + eid, evidence_refs=["EV-INT-" + eid],
                readiness={"state": "READY", "open_gates": []}, evidence_class="OFFLINE", payload=payload)


def IG_subject(envelope):
    return {key: deepcopy(envelope[key])
            for key in ("interface_id", "producer", "consumer", "source_commit", "payload_sha256")}


def IG_context(envelopes):
    approvals, evidence, states = {}, {}, {}
    for eid in sorted(envelopes):
        envelope = envelopes[eid]
        valid = {"subject": IG_subject(envelope), "scope": dict(IG_SCOPE), "expires_at": "2026-12-01T12:20:00Z"}
        approvals[envelope["approval_ref"]] = dict(deepcopy(valid), status="APPROVED")
        evidence[envelope["evidence_refs"][0]] = dict(deepcopy(valid), status="VERIFIED", sha256="b" * 64,
                                                      **{"class": "OFFLINE"})
        states[envelope["state_identity"]["root"]] = deepcopy(envelope["state_identity"])
    return dict(context_id="TC-INT-GRAPH", source="GIT_OBJECT_READBACK", retrieved_at="2026-12-01T12:05:00Z",
                now="2026-12-01T12:06:00Z", approvals=approvals, evidence_catalog=evidence,
                gate_status={gate: "CLOSED" for gate in IG_GATES}, state_registry=states,
                reviewed_commits=[IG_COMMIT], catalog_anchors=deepcopy(CATALOG_ANCHORS12))


def IG_raw(context):
    raw = json.dumps(dict(context, context_sha256=_canon(context)), sort_keys=True).encode("utf-8")
    return raw, _sha(raw)


def IG_ready(eid):
    return {"status": "READY_OFFLINE", "edge": eid, "payload": deepcopy(IG_PAYLOADS[LF_LEGACY_LEDGER[eid][0]])}


def IG_call(eid, envelope, context, *, consumer=None, predicate="auto", scope=None):
    raw, raw_sha = IG_raw(context)
    if predicate == "auto":
        predicate = True if LF_LEGACY_LEDGER[eid][4] else None
    return lambda: bind_edge(eid, envelope, consumer_phase=LF_LEGACY_LEDGER[eid][3] if consumer is None else consumer,
                             expected_scope=dict(IG_SCOPE) if scope is None else scope, context_bytes=raw,
                             context_digest=raw_sha, predicate_value=predicate, now=IG_NOW)


def IG_json(relative):
    return json.loads((IG_REPO / relative).read_text(encoding="utf-8"))


def IG_order(edges):
    """Kahn order of the phase graph; returns None when a cycle remains (property check, not an expectation)."""
    successors, indegree = {}, {}
    for row in edges.values():
        successors.setdefault(row["producer"], set()).add(row["consumer"])
        indegree.setdefault(row["producer"], 0)
        indegree[row["consumer"]] = indegree.get(row["consumer"], 0) + 1
    ready, order = sorted(p for p, n in indegree.items() if n == 0), []
    while ready:
        phase = ready.pop(0)
        order.append(phase)
        for nxt in sorted(successors.get(phase, ())):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
        ready.sort()
    return order if len(order) == len(indegree) else None


class BinderGraphIntegrationCases(_Legacy, unittest.TestCase):
    """Batch 12B graph integration through the public binder entry points (bind_edge, bind_root).

    Implemented: INT-G15 (whole graph: 140 edges, 79 phases, acyclic, predicates, constant edge contract),
    INT-RT (route partition 90/23/14/5/4/2/2, 113-key register, request-shape refusals of the 50 dedicated
    edges, unknown edge), DEP-17 full traversal of the 90 legacy _bind edges (positive READY_OFFLINE and
    single mutations), DEP-17 teardown (constant teardown_rule and a reverse order that retires every consumer
    before its producer), INT-R (29 legacy-only consumer phases through bind_root, edge independence),
    INT-X (historic 20 roots / 37 phases kept separate from the current 26 roots / 79 phases; INT-00 bytes),
    INT-I13 (Splunk ES / Sumo CSE / Datadog SIEM stay SECURITY_LAKE_VENDOR_ROUTE_PENDING; Elastic needs lake-bound).
    Held / not implemented (decided, Batch 12B RC1): a teardown evaluator does not exist in Source (PC-1), so
    no test asserts retention-before-retire behaviour; positives of the 50 dedicated edges stay with the 12A
    cases DEP-01..DEP-20, PRF-01..04, HX-01..08 (no duplicate); 12A holds (B:4092, B:4593-4594, E073 route,
    DEP-04 normal route, DEP-20 p1) are unchanged; native SIEM positives NAT-SPL/SUM/DD have no Source route
    (PC-7) and vendor transport positives stay with the verification phase.
    Tests: NOT EXECUTED (written without running; Runtime NOT VERIFIED; Activation BLOCKED)."""

    def test_int_graph_inventory(self):
        """INT-G15: the current graph as one inventory (copied literals, no expectation from catalog())."""
        edges = catalog()[0]
        dependencies = IG_json("infra/catalog/dependencies.json")
        contracts = IG_json("infra/catalog/interfaces/contracts.json")
        with self.subTest(case_id="INT-G15.edge_ids"):
            self.assertEqual(set(edges), {"E%03d" % i for i in range(1, 141)})
            self.assertEqual(len(dependencies["phase_edges"]), 140)
        phases = sorted({row[role] for row in edges.values() for role in ("producer", "consumer")})
        with self.subTest(case_id="INT-G15.phases"):
            self.assertEqual(tuple(phases), IG_PHASES)
            schema = contracts["interface_envelope_v2_schema"]["properties"]
            for role in ("producer", "consumer"):
                self.assertEqual(set(schema[role]["properties"]["phase"]["enum"]), set(IG_PHASES))
        with self.subTest(case_id="INT-G15.acyclic"):
            self.assertIsNotNone(IG_order(edges))
            self.assertEqual([eid for eid, row in edges.items() if row["producer"] == row["consumer"]], [])
        with self.subTest(case_id="INT-G15.root_two_cycles"):
            pairs = {(row["producer"].split(":")[0], row["consumer"].split(":")[0]) for row in edges.values()}
            self.assertEqual({(a, b) for a, b in pairs if a < b and (b, a) in pairs}, set(IG_ROOT_TWO_CYCLES))
        with self.subTest(case_id="INT-G15.predicates"):
            used = {}
            for row in edges.values():
                if row["required_when"] is not None:
                    used[row["required_when"]] = used.get(row["required_when"], 0) + 1
            self.assertEqual(len(dependencies["predicates"]), 71)
            self.assertEqual(set(used), set(dependencies["predicates"]))
            self.assertEqual({k: v for k, v in used.items() if v > 1}, IG_SHARED_PREDICATES)
        for eid in sorted(edges):
            with self.subTest(case_id="INT-G15.edge_contract", edge=eid):
                row = edges[eid]
                self.assertEqual((row["graph"], row["on_missing"], row["readiness"], row["scope_binding"]),
                                 ("deploy", "BLOCK", "VERIFIED_FOR_EXECUTION_CLASS", IG_SCOPE_BINDING))

    def test_dep_17_teardown(self):
        """DEP-17 teardown: constant rule on all 140 edges and a reverse order retiring consumers first.

        Retention-before-retire behaviour has no evaluator in Source (PC-1, held); only the static contract and
        the existence of a reverse order are asserted."""
        edges = catalog()[0]
        for eid in sorted(edges):
            with self.subTest(case_id="DEP-17.teardown_rule", edge=eid):
                self.assertEqual(edges[eid]["teardown_rule"], IG_TEARDOWN)
        order = IG_order(edges)
        self.assertIsNotNone(order)
        retire = {phase: index for index, phase in enumerate(reversed(order))}
        for eid in sorted(edges):
            with self.subTest(case_id="DEP-17.teardown_order", edge=eid):
                self.assertLess(retire[edges[eid]["consumer"]], retire[edges[eid]["producer"]])

    def test_int_route_partition(self):
        """INT-RT: every edge has exactly one binder route; dedicated routes refuse a wrong request shape."""
        routes = {
            "LEGACY_BIND": set(B.LEGACY_SOURCE_REGISTER) - set(B._NOTIFICATION_ROWS),
            "DEPENDENT": set(B.DEPENDENT_SOURCE_EDGES) | set(B._NOTIFICATION_ROWS),
            "SELECTION": set(B.SELECTION_EDGES), "STORAGE": set(B.STORAGE_EDGES),
            "DELIVERY": set(B.DELIVERY_EDGES), "SECURITY": set(B.SECURITY_EDGES),
            "EGRESS_VAULT": set(B.EGRESS_VAULT_EDGES),
        }
        with self.subTest(case_id="INT-RT.partition"):
            self.assertEqual({k: sorted(v) for k, v in routes.items()},
                             {k: sorted(v) for k, v in IG_ROUTES.items()})
            self.assertEqual(sum(len(v) for v in IG_ROUTES.values()), 140)
            self.assertEqual(set().union(*map(set, IG_ROUTES.values())), {"E%03d" % i for i in range(1, 141)})
        with self.subTest(case_id="INT-RT.register"):
            register = IG_json("infra/catalog/interfaces/contracts.json")["source_binding_register"]
            self.assertEqual(set(register), {"E%03d" % i for i in range(1, 141)} - {"E%03d" % i for i in range(93, 120)})
            self.assertEqual(len(register), 113)
        for eid in ("E000", "E141", "e001", "E01"):
            with self.subTest(case_id="INT-RT.unknown_edge", edge=eid):
                _refused(self, "unknown-edge", lambda: bind_edge(eid, None, consumer_phase="network:base",
                         expected_scope=dict(IG_SCOPE), context_bytes=None, context_digest=None, now=IG_NOW))
        for route, (wrong, missing) in sorted(IG_REQUEST.items()):
            for eid in IG_ROUTES[route]:
                consumer = IG_NON_LEGACY_CONSUMERS[eid]
                common = dict(expected_scope=dict(IG_SCOPE), context_bytes=None, context_digest=None, now=IG_NOW)
                with self.subTest(case_id="INT-RT.wrong_consumer", edge=eid):
                    _refused(self, wrong, lambda: bind_edge(eid, None, consumer_phase="tfstate:bootstrap", **common))
                with self.subTest(case_id="INT-RT.inputs_missing", edge=eid):
                    self.assertEqual(bind_edge(eid, None, consumer_phase=consumer, **common),
                                     {"status": "BLOCKED", "activation_permitted": False, "reason": missing})
                if route == "DEPENDENT":
                    with self.subTest(case_id="INT-RT.unexpected_dependency_argument", edge=eid):
                        _refused(self, "unexpected-dependency-argument", lambda: bind_edge(
                            eid, None, consumer_phase=consumer, security_observation={}, **common))
                else:
                    with self.subTest(case_id="INT-RT.unexpected_predicate", edge=eid):
                        _refused(self, wrong, lambda: bind_edge(eid, None, consumer_phase=consumer,
                                                                predicate_value=True, **common))
        for eid in IG_ROUTES["SELECTION"]:
            consumer = IG_NON_LEGACY_CONSUMERS[eid]
            common = dict(consumer_phase=consumer, expected_scope=dict(IG_SCOPE), now=IG_NOW)
            with self.subTest(case_id="INT-RT.selection_predicate", edge=eid):
                _refused(self, "unexpected-predicate", lambda: bind_edge(
                    eid, None, context_bytes=None, context_digest=None, predicate_value=True, **common))
            with self.subTest(case_id="INT-RT.selection_envelope_missing", edge=eid):
                self.assertEqual(bind_edge(eid, None, context_bytes=None, context_digest=None, **common),
                                 {"status": "BLOCKED", "reason": "envelope-missing"})
            with self.subTest(case_id="INT-RT.selection_context_missing", edge=eid):
                self.assertEqual(bind_edge(eid, b"{}", context_bytes=None, context_digest=None, **common),
                                 {"status": "BLOCKED", "reason": "independent-context-missing"})
            with self.subTest(case_id="INT-RT.selection_snapshot_missing", edge=eid):
                self.assertEqual(bind_edge(eid, b"{}", context_bytes=b"{}", context_digest="0" * 64, **common),
                                 {"status": "BLOCKED", "reason": "producer-output-missing"})

    def test_dep_17_traversal(self):
        """DEP-17 full traversal of the 90 legacy _bind edges: READY_OFFLINE, then one mutation at a time."""
        for eid in IG_ROUTES["LEGACY_BIND"]:
            producer, predicate, gates = LF_LEGACY_LEDGER[eid][2], LF_LEGACY_LEDGER[eid][4], LF_LEGACY_LEDGER[eid][5]
            root = producer.split(":", 1)[0]

            def world():
                envelope = IG_envelope(eid)
                return envelope, IG_context({eid: envelope})

            envelope, context = world()
            with self.subTest(case_id="DEP-17.traverse.ready", edge=eid):
                self.assertEqual(_unchanged(self, IG_call(eid, envelope, context), envelope, context), IG_ready(eid))
            envelope, context = world()
            with self.subTest(case_id="DEP-17.traverse.wrong_consumer", edge=eid):
                _refused(self, "wrong-consumer-phase", IG_call(eid, envelope, context, consumer="tfstate:bootstrap"),
                         envelope, context)
            envelope, context = world()
            envelope["producer"] = deepcopy(envelope["consumer"])
            with self.subTest(case_id="DEP-17.traverse.wrong_producer", edge=eid):
                _refused(self, "wrong-producer", IG_call(eid, envelope, context), envelope, context)
            envelope, context = world()
            with self.subTest(case_id="DEP-17.traverse.scope", edge=eid):
                _refused(self, "scope-mismatch", IG_call(eid, envelope, context,
                         scope=dict(IG_SCOPE, account_id="111111111111")), envelope, context)
            envelope, context = world()
            context["gate_status"][gates[0]] = "OPEN"
            with self.subTest(case_id="DEP-17.traverse.gate_open", edge=eid):
                self.assertEqual(_unchanged(self, IG_call(eid, envelope, context), envelope, context),
                                 {"status": "BLOCKED", "reason": "readiness", "gates": [gates[0]]})
            envelope, context = world()
            context["state_registry"][root]["lineage"] = IG_OTHER_LINEAGE
            with self.subTest(case_id="DEP-17.traverse.state_changed", edge=eid):
                _refused(self, "state-identity-changed", IG_call(eid, envelope, context), envelope, context)
            envelope, context = world()
            del context["state_registry"][root]
            with self.subTest(case_id="DEP-17.traverse.state_missing", edge=eid):
                self.assertEqual(_unchanged(self, IG_call(eid, envelope, context), envelope, context),
                                 {"status": "BLOCKED", "reason": "state-identity-missing"})
            envelope, context = world()
            envelope["payload_sha256"] = "0" * 64
            with self.subTest(case_id="DEP-17.traverse.payload_digest", edge=eid):
                _refused(self, "payload-digest", IG_call(eid, envelope, context), envelope, context)
            envelope, context = world()
            context["approvals"]["AP-INT-" + eid]["subject"]["payload_sha256"] = "0" * 64
            with self.subTest(case_id="DEP-17.traverse.approval_subject", edge=eid):
                _refused(self, "approval-scope-or-freshness", IG_call(eid, envelope, context), envelope, context)
            envelope, context = world()
            del context["approvals"]["AP-INT-" + eid]
            with self.subTest(case_id="DEP-17.traverse.approval_missing", edge=eid):
                self.assertEqual(_unchanged(self, IG_call(eid, envelope, context), envelope, context),
                                 {"status": "BLOCKED", "reason": "approval-or-evidence-missing"})
            envelope, context = world()
            if predicate is None:
                with self.subTest(case_id="DEP-17.traverse.unexpected_predicate", edge=eid):
                    _refused(self, "unexpected-predicate", IG_call(eid, envelope, context, predicate=True),
                             envelope, context)
                continue
            with self.subTest(case_id="DEP-17.traverse.predicate_unresolved", edge=eid):
                self.assertEqual(_unchanged(self, IG_call(eid, envelope, context, predicate=None), envelope, context),
                                 {"status": "BLOCKED", "reason": "predicate-unresolved"})
            with self.subTest(case_id="DEP-17.traverse.not_selected", edge=eid):
                self.assertEqual(_unchanged(self, IG_call(eid, None, context, predicate=False), context),
                                 {"status": "NOT_SELECTED"})
            with self.subTest(case_id="DEP-17.traverse.inactive_with_envelope", edge=eid):
                _refused(self, "inactive-edge-has-envelope", IG_call(eid, envelope, context, predicate=False),
                         envelope, context)
            with self.subTest(case_id="DEP-17.traverse.predicate_type", edge=eid):
                _refused(self, "invalid-predicate", IG_call(eid, envelope, context, predicate="true"),
                         envelope, context)

    def test_int_legacy_roots(self):
        """INT-R: each legacy-only consumer phase binds all of its incoming edges in one bind_root call."""
        for phase, eids in IG_PURE_PHASES.items():
            root = phase.split(":", 1)[0]

            def world(drop=(), off=()):
                envelopes = {e: IG_envelope(e) for e in eids if e not in drop}
                context = IG_context({e: IG_envelope(e) for e in eids})
                predicates = {LF_LEGACY_LEDGER[e][4]: e not in off for e in eids if LF_LEGACY_LEDGER[e][4]}
                raw, raw_sha = IG_raw(context)
                call = lambda: bind_root(root, [phase], dict(IG_SCOPE), envelopes, predicates, context_bytes=raw,
                                         context_digest=raw_sha, now=IG_NOW)
                return call, envelopes, predicates

            expected = {e: IG_ready(e) for e in eids}
            call, envelopes, predicates = world()
            with self.subTest(case_id="INT-R.ready", phase=phase):
                self.assertEqual(_unchanged(self, call, envelopes, predicates), expected)
            first = eids[0]
            call, envelopes, predicates = world(drop=(first,))
            with self.subTest(case_id="INT-R.independent", phase=phase):
                self.assertEqual(_unchanged(self, call, envelopes, predicates),
                                 dict(expected, **{first: {"status": "BLOCKED", "reason": "envelope-missing"}}))
            conditional = [e for e in eids if LF_LEGACY_LEDGER[e][4]]
            if conditional:
                call, envelopes, predicates = world(drop=(conditional[0],), off=(conditional[0],))
                with self.subTest(case_id="INT-R.not_selected", phase=phase):
                    self.assertEqual(_unchanged(self, call, envelopes, predicates),
                                     dict(expected, **{conditional[0]: {"status": "NOT_SELECTED"}}))
            call, envelopes, predicates = world()
            envelopes["E140"] = {}
            with self.subTest(case_id="INT-R.unexpected_envelope", phase=phase):
                _refused(self, "unexpected-root-envelope", call, envelopes, predicates)
        raw, raw_sha = IG_raw(IG_context({}))
        with self.subTest(case_id="INT-R.unknown_root_phase"):
            _refused(self, "unknown-root-phase", lambda: bind_root("platform", ["network:base"], dict(IG_SCOPE), {}, {},
                     context_bytes=raw, context_digest=raw_sha, now=IG_NOW))
        with self.subTest(case_id="INT-R.duplicate_phase"):
            _refused(self, "invalid-root-selection", lambda: bind_root("network", ["network:base", "network:base"],
                     dict(IG_SCOPE), {}, {}, context_bytes=raw, context_digest=raw_sha, now=IG_NOW))

    def test_int_inventory_split(self):
        """INT-X: historic 20 roots / 37 phases (directories.json, INT-00) stay separate from 26 / 79."""
        directories = IG_json("infra/catalog/directories.json")
        roots = IG_json("scripts/local-workflow/root_catalog.json")["roots"]
        historic_roots = {row["root_id"] for row in directories["roots"]}
        historic_phases = {row["root_id"] + ":" + p for row in directories["roots"] for p in row.get("phases", [])}
        with self.subTest(case_id="INT-X.roots"):
            self.assertEqual(len(directories["roots"]), 20)
            self.assertEqual({row["root_id"] for row in roots} - historic_roots, set(IG_INVENTORY_ONLY))
            self.assertEqual(historic_roots - {row["root_id"] for row in roots}, set())
            self.assertEqual({row["root_id"] for row in roots if row["legacy"] is True}, set(IG_LEGACY_ROOTS))
            for row in roots:
                if row["root_id"] in IG_INVENTORY_ONLY:
                    self.assertEqual(row["backend_modes"], ["LOCAL"])
        with self.subTest(case_id="INT-X.phases"):
            self.assertEqual(len(historic_phases), 37)
            self.assertEqual(historic_phases - set(IG_PHASES), set())
            self.assertEqual(tuple(sorted(set(IG_PHASES) - historic_phases)), IG_ADDED_PHASES)
            self.assertEqual([p for p in IG_PHASES if p.startswith("cost-guardrails:")], [])
        with self.subTest(case_id="INT-X.int00_witness_bytes"):
            raw = (IG_REPO / "infra/modules/context/tests/test_int00_contracts.py").read_bytes()
            self.assertEqual(hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest(), IG_INT00_BLOB)

    def test_int_siem_vendor_route_pending(self):
        """INT-I13: SIEM lanes without a Source route stay fail-closed in the public profile binding."""
        expected = {"unselected": (False, False), "elastic_security": (False, True),
                    "splunk_enterprise_security": (True, False), "sumo_logic_cloud_siem": (True, False),
                    "datadog_cloud_siem": (True, False)}
        for siem, (vendor_pending, lake_phase) in expected.items():
            selection = LF_selection(**{"or.siem": siem})
            profile = _with_root(_p1(selection), "external-services", "external-services:selection-bound")
            world = _profile_world(selection=selection, profile=profile)
            kwargs, _ = _profile_kwargs(world)
            with self.subTest(case_id="INT-I13.profile_blockers", siem=siem):
                result = _unchanged(self, lambda: B.bind_selection_profile(**kwargs), world, kwargs)
                self.assertEqual((result["status"], result["activation_permitted"]), ("PROFILE_BOUND_OFFLINE", False))
                self.assertEqual("SECURITY_LAKE_VENDOR_ROUTE_PENDING" in result["blockers"], vendor_pending)
                self.assertEqual("SECURITY_LAKE_BINDING_PHASE_REQUIRED" in result["blockers"], lake_phase)
                self.assertEqual("O23_ROUTE_CONTEXT_REQUIRED" in result["blockers"], siem != "unselected")
