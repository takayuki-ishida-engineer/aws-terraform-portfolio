"""Batch 12A N07: trusted handoff host boundary and state guard (SA03; written, not run).

Fixtures are test-local. Production code runs unmodified. TrustedHandoff and StateGuard
build an N07 sandbox under a private HOME base (0700, never /tmp): byte-identical copies
of preflight, handoff, run, the binder, its catalogs and the pinned vendor files (SHA-256
asserted against the originals), loaded as the sys.modules preflight / handoff / run, with
an isolated journal ledger and approval store. Git and the Terraform / AWS CLI are reached
only through a read-only command port that returns a fixed commit, tree, blob and
tracked / ignored answer (and, for ST-04 and HOF-17, fixed CLI stdout); it never returns a target
check, binder, CAS, claim, clock comparison or OS lock result. Readers return
independently built observations; N07Authority returns only pre-built raw approvals from
a fixed table and never builds one for an unknown subject. The sandbox copies' `datetime`
name is replaced by a fixed-clock subclass (clock input port only); no guard, validator,
authority or claim is replaced or issued. os.replace and os.fsync are wrapped only as
pass-throughs that count calls or fail at exactly one stated place (HOF-12, HOF-14). The
Terraform CLI boundary of current_state is a fake child process that never runs a binary;
every other subprocess, socket and URL opener is a forbidden boundary. Unmet platform
prerequisites (Linux, /proc/self/fd, safe HOME ancestors) fail the test; they are never
skipped.

Implemented: HOF-01..07 (HOF-05 including inactive_non_null), HOF-08 (negative part and
positive; public_host_none reaches the trusted_host_required refusal, shown by side
effects against a sentinel control), HOF-09 (non-issuer negatives), HOF-10..16, HOF-17
(negative part: non-null legacy selection or dependency, duplicate lower-precedence
assignment, disallowed environment, null legacy inputs pass; public legacy network positive,
CLI positive and refusals through handoff_network, PC-4), HOF-18 (legacy and
inventory-only root table, CI marker rc 1), ST-01 (negative and positive readback through
current_state), ST-02 (_initialized workspace and backend metadata), ST-03 (P._safe_bytes
private readback), ST-04 (runtime binding, sealed plan and the apply_authorized_plan
chain), ST-05 (two-worker location-keyed advisory lock), ST-06 (separate approval stores).

Held / not implemented: HOF-09 real issuer verification (outside the host); ST-01
serial upper bound; the HOF-07 owner (uid) variant needs chown, so only the mode half of
H:298-299 is exercised (setuid bit) and the uid condition is unverified;
R.read_owner_approval refusal (approval_unreadable) is not constructed. HOF-11 and ST-05
claim same-host flock / O_EXCL exclusion only, never a distributed guarantee; ST-06 claims
no persistent runtime single-use.
Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
"""
import base64
import contextlib
import copy
import datetime
import errno
import fcntl
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import pickle
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
import uuid
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import handoff as H  # noqa: E402
import preflight as P  # noqa: E402
import run as R  # noqa: E402

LEGACY = ("api", "developer-access", "network", "platform", "registry", "serverless-api", "tfstate")
INVENTORY_ONLY = ("artifactory", "cost-guardrails", "external-services", "storage", "technology-selection",
                  "vault-config")
LINEAGE = "8d2f1c3e-5a6b-4c7d-9e8f-0a1b2c3d4e5f"
BACKEND = {"bucket": "orion-dev-s3-tfstate", "key": "orion/dev/ca-central-1/network/terraform.tfstate",
           "region": "ca-central-1", "use_lockfile": True, "encrypt": True}


# ---------------------------------------------------------------------------------------------
# N07 sandbox fixtures (part 6 section 1, part 9 section 2). Fixed literals only.
# ---------------------------------------------------------------------------------------------
N07_SCOPE = {"project": "unitpf", "environment": "dev", "partition": "aws", "account_id": "246813579024",
             "region": "ca-central-1"}
N07_C = "0aee43f2f66ff8886e169af9e85a2919ceaed80f"   # SA02 section 3 C (fixed commit)
N07_T = "bc9f7d0bf7c1ad686bbdcffc18b0088075e8493b"   # SA02 section 3 T (fixed tree)
N07_UTC = datetime.timezone.utc
N07_NOW = datetime.datetime(2026, 12, 1, 12, 10, tzinfo=N07_UTC)
N07_STAMP = datetime.datetime(2026, 12, 1, 12, 8, tzinfo=N07_UTC)   # reader-declared now
N07_REF = "technology_selection_reference"
N07_LOCAL = "local.auto.tfvars"
N07_PRODUCER = {"root": "technology-selection", "phase": "technology-selection:resolved"}
N07_EDGES = {"network": "E099", "registry": "E104", "artifactory": "E093"}


def n07_json(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def n07_canon(v):
    return hashlib.sha256(n07_json(v)).hexdigest()


def n07_sha(raw):
    return hashlib.sha256(raw).hexdigest()


N07_STATE = {"root": "technology-selection", "backend_kind": "LOCAL", "state_key": "terraform.tfstate",
             "backend_identity": "local:/fixture/infra/services/dev/ca-central-1/technology-selection/terraform.tfstate",
             "scope": N07_SCOPE, "serial": 7, "lineage": "12345678-1234-4123-8123-1234567890ab"}
N07_G = {"cloud_provider": "aws", "scope": N07_SCOPE, "selection": {
    "interface_version": 1, "environment": "dev",
    "or": {"apm": "cloudwatch_application_signals", "log_analytics": "unselected", "gitops": "eks_argocd_capability",
           "artifact_registry": "amazon_ecr", "event_streaming": "amazon_msk", "metrics_storage": "self_managed_prometheus",
           "visualization": "self_managed_grafana", "secrets_management": "aws_secrets_manager",
           "relational_database": "rds_postgresql", "ai_search": "unselected", "siem": "unselected"},
    "and": {"opentelemetry_adot": True, "prometheus_collector": True, "kustomize": False, "sonarqube": False,
            "trivy": True, "pagerduty": False},
    "optional": {"vault_dynamic_credentials": False, "solarwinds_observability": False, "bmc_helix": False},
    "sha256": hashlib.sha256(b"N07-selection-design").hexdigest()}}   # SA02 fixed synthetic design hash
N07_SNAPSHOT = n07_json({"selection_reference_candidate": N07_G})
N07_ANCHORS = {   # context.catalog_anchors (binder CATALOG_PATHS)
    "infra/catalog/interfaces/contracts.json": {
        "raw_sha256": "9f6672179b9125ba1c5a673e417749e176cd980d1842a70f95f2ee0e58ce80bd",
        "canonical_sha256": "342cca9f4e0f671b90b38c7c6dc4b0e598748d57ad869d2337fa95383c1fb038"},
    "infra/catalog/dependencies.json": {
        "raw_sha256": "74df4c0608bd6e901b5c4c8de8038a239d394a87136aec812d85b68244af1429",
        "canonical_sha256": "cbbc1a181490942c357f6b3de1b51381fa5e41a8b2eaf28591c4529d8e1e4897"},
    "scripts/local-workflow/root_catalog.json": {
        "raw_sha256": "b894720214ed7a995c13d90098b1685797d22f0f698ff009a36a20caa8551b9d",
        "canonical_sha256": "cff183fe5b8258ae611d1ce5460711f95b716d8bed5346bd230c3d888d40b573"}}
N07_PROFILE_ANCHORS = {
    "infra/catalog/capabilities.json": {
        "raw_sha256": "9165e272100c4f59356252e9db92ca2fe21db37880a624806fb6d6fa6a248ee3",
        "canonical_sha256": "13c9a453bc7b20a8e5591710c39f5917cb3f9dd0c7611c5005846b41f2c5f8d1"},
    "infra/catalog/profiles/contracts.json": {
        "raw_sha256": "cc3d27c8b613d7adc9d6608e58be4ffdbd8b957f92591d769cf55ab99dc0d351",
        "canonical_sha256": "9fb6950da2c24cea02fc361139c5a10cea65e4c8b8e035c96e441da735c7b91f"}}


def n07_envelope(root, *, state=None, payload=None):
    num = N07_EDGES[root][1:]
    payload = N07_G if payload is None else payload
    return {"schema_version": 2, "interface_id": "selection-ref", "interface_version": 1, "producer": N07_PRODUCER,
            "consumer": {"root": root, "phase": root + ":selection-bound"}, "source_commit": N07_C, "source_tree": N07_T,
            "deployment_scope": N07_SCOPE, "resource_scope": N07_SCOPE,
            "state_identity": N07_STATE if state is None else state,
            "issued_at": "2026-12-01T12:00:00Z", "expires_at": "2026-12-01T12:20:00Z",
            "approval_ref": "AP-SEL-" + num, "evidence_refs": ["EV-SEL-" + num],
            "readiness": {"state": "READY", "open_gates": []}, "evidence_class": "OFFLINE",
            "payload": payload, "payload_sha256": n07_canon(payload)}


def n07_edge_subject(root):   # B:655-671 upgraded subject
    return {"interface_id": "selection-ref", "producer": N07_PRODUCER,
            "consumer": {"root": root, "phase": root + ":selection-bound"},
            "source_commit": N07_C, "payload_sha256": n07_canon(N07_G), "edge_id": N07_EDGES[root],
            "interface_version": 1, "scope": N07_SCOPE, "state_identity": N07_STATE, "source_tree": N07_T}


N07_ENV = {r: n07_json(n07_envelope(r)) for r in N07_EDGES}   # envelope bytes per edge
N07_FLAGS = {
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
N07_PROFILE = {
    "schema_version": 1, "profile_id": "UNIT-N07", "scope": N07_SCOPE, "selection_payload_sha256": n07_canon(N07_G),
    "security_profile": "baseline", "roots_selected": ["technology-selection", "artifactory"],
    "capabilities": {"automated_operations": False, "core": True, "data_platform": False, "edge": False, "pki": False,
                     "search_analytics": False, "security_baseline": False, "streaming_platform": False},
    "flags": N07_FLAGS,
    "identity_sources": {"technology-selection": "existing_input", "artifactory": "existing_input"},
    "backend_modes": {"technology-selection": "LOCAL", "artifactory": "LOCAL"},
    "root_modes": {"technology-selection": "create", "artifactory": "create"},
    "selected_phases": ["technology-selection:resolved", "artifactory:selection-bound"], "routes": []}
N07_PROFILE_BYTES = n07_json(N07_PROFILE)
N07_PSUBJECT = {
    "kind": "selection-profile-offline-v1", "scope": N07_SCOPE, "profile_id": "UNIT-N07",
    "profile_raw_sha256": n07_sha(N07_PROFILE_BYTES), "profile_sha256": n07_canon(N07_PROFILE),
    "selection_payload_sha256": n07_canon(N07_G), "producer_commit": N07_C, "producer_tree": N07_T,
    "state_identity": N07_STATE, "consumer_commit": N07_C, "consumer_tree": N07_T,
    "catalog_anchors": N07_PROFILE_ANCHORS}


def n07_context(*, retrieved_at="2026-12-01T12:05:00Z", now="2026-12-01T12:06:00Z"):
    approvals = {"AP-SEL-" + N07_EDGES[r][1:]: {"status": "APPROVED", "scope": N07_SCOPE, "subject": n07_edge_subject(r),
                                               "expires_at": "2026-12-01T12:20:00Z"} for r in N07_EDGES}
    evidence = {"EV-SEL-" + N07_EDGES[r][1:]: {"subject": n07_edge_subject(r), "scope": N07_SCOPE, "class": "OFFLINE",
                                              "status": "VERIFIED", "expires_at": "2026-12-01T12:20:00Z",
                                              "sha256": n07_sha(N07_ENV[r])} for r in N07_EDGES}
    approvals["AP-PRF-N07"] = {"status": "APPROVED", "scope": N07_SCOPE, "subject": N07_PSUBJECT,
                               "expires_at": "2026-12-01T12:20:00Z"}
    evidence["EV-PRF-N07"] = {"subject": N07_PSUBJECT, "scope": N07_SCOPE, "class": "OFFLINE", "status": "VERIFIED",
                              "expires_at": "2026-12-01T12:20:00Z", "sha256": n07_sha(N07_PROFILE_BYTES)}
    doc = {"context_id": "TC-N07-UNIT", "source": "GIT_OBJECT_READBACK", "retrieved_at": retrieved_at, "now": now,
           "evidence_catalog": evidence, "approvals": approvals, "gate_status": {"V-01": "CLOSED"},
           "state_registry": {"technology-selection": N07_STATE}, "reviewed_commits": [N07_C],
           "reviewed_commit_trees": {N07_C: N07_T}, "catalog_anchors": N07_ANCHORS,
           "selection_anchors": {n07_canon(N07_SCOPE): {"scope": N07_SCOPE, "producer": N07_PRODUCER,
                                                        "source_commit": N07_C, "source_tree": N07_T,
                                                        "payload_sha256": n07_canon(N07_G),
                                                        "state_identity": N07_STATE}}}
    doc["context_sha256"] = n07_canon(doc)
    raw = n07_json(doc)
    return raw, n07_sha(raw)


N07_CTX, N07_CTX_DIGEST = n07_context()

# Part 9 (HOF-05.inactive_non_null): derived profile, context and bundle; P1-N07 itself is unchanged.
N07_H05_PROFILE = dict(N07_PROFILE, profile_id="UNIT-N07-H05",
                       roots_selected=["technology-selection", "registry"],
                       identity_sources={"technology-selection": "existing_input", "registry": "existing_input"},
                       backend_modes={"technology-selection": "LOCAL", "registry": "LOCAL"},
                       root_modes={"technology-selection": "create", "registry": "create"},
                       selected_phases=["technology-selection:resolved", "registry:selection-bound", "registry:base"])
N07_H05_PROFILE_BYTES = n07_json(N07_H05_PROFILE)
N07_H05_PSUBJECT = dict(N07_PSUBJECT, profile_id="UNIT-N07-H05",
                        profile_raw_sha256=n07_sha(N07_H05_PROFILE_BYTES), profile_sha256=n07_canon(N07_H05_PROFILE))


def n07_context_h05():
    doc = json.loads(N07_CTX.decode("utf-8"))
    del doc["context_sha256"]
    doc["approvals"]["AP-PRF-N07R"] = {"status": "APPROVED", "scope": N07_SCOPE, "subject": N07_H05_PSUBJECT,
                                       "expires_at": "2026-12-01T12:20:00Z"}
    doc["evidence_catalog"]["EV-PRF-N07R"] = {"subject": N07_H05_PSUBJECT, "scope": N07_SCOPE, "class": "OFFLINE",
                                              "status": "VERIFIED", "expires_at": "2026-12-01T12:20:00Z",
                                              "sha256": n07_sha(N07_H05_PROFILE_BYTES)}
    doc["context_sha256"] = n07_canon(doc)
    raw = n07_json(doc)
    return raw, n07_sha(raw)


N07_H05_CTX, N07_H05_CTX_DIGEST = n07_context_h05()


def n07_bundle_h05():
    review = {"edge_id": "E104", "envelope_bytes": N07_ENV["registry"], "producer_snapshot_bytes": N07_SNAPSHOT,
              "profile_bytes": N07_H05_PROFILE_BYTES, "profile_approval_ref": "AP-PRF-N07R",
              "profile_evidence_refs": ["EV-PRF-N07R"], "consumer_commit": N07_C, "consumer_tree": N07_T}
    return {"context_bytes": N07_H05_CTX, "context_digest": N07_H05_CTX_DIGEST, "consumer_commit": N07_C,
            "consumer_tree": N07_T,
            "roots": {"registry": {"profile_observation": review, "envelopes": {"E104": N07_ENV["registry"]},
                                   "producer_snapshots": {"E104": N07_SNAPSHOT}, "security_observations": {},
                                   "delivery_observations": {}, "egress_vault_observations": {},
                                   "dependency_observations": {}}}}


N07_H05_REQ = (("registry", ("registry:selection-bound", "registry:base")),)
N07_H05_PHASES = {"registry": ["registry:selection-bound", "registry:base"]}
N07_H05_KEYREF = {"key_arn": "arn:aws:kms:ca-central-1:246813579024:key/n07-registry",
                  "alias": "alias/unitpf-dev-registry"}


def n07_h05_local(fx, variant):
    base = fx.pre["registry"]   # b'# registry local (fixture)\nproject = "unitpf"\naws_account_id = "246813579024"\n'
    if variant == "stale":
        return base + ("registry_key_ref = " + json.dumps(N07_H05_KEYREF, indent=2, sort_keys=True) + "\n").encode()
    if variant == "null":
        return base + b"registry_key_ref = null\n"
    if variant == "absent":
        return base
    raise AssertionError(variant)


# Target fixture bytes (part 6 section 1.7), staged expectation computed independently (H:255-276).
N07_PRE = {"network": b'project = "unitpf"\naws_account_id = "246813579024"\n',
           "registry": b'# registry local (fixture)\nproject = "unitpf"\naws_account_id = "246813579024"\n',
           "artifactory": b'project = "unitpf"\nselection_account_id = "246813579024"\n'}
N07_BASE = {"network": b'# network tracked baseline (fixture)\nfixture_label = "network"\n',
            "registry": b'# registry tracked baseline (fixture)\nfixture_label = "registry"\n',
            "artifactory": b'# artifactory tracked baseline (fixture)\nfixture_label = "artifactory"\n'}
N07_RENDER = N07_REF + " = " + json.dumps(N07_G, indent=2, sort_keys=True, allow_nan=False)
N07_POST = {r: N07_PRE[r] + (N07_RENDER + "\n").encode() for r in N07_PRE}
N07_SERVICES = "infra/services/dev/ca-central-1/"
N07_FIXTURE_ROOTS = ("network", "registry", "artifactory", "technology-selection", "tfstate")
N07_VENDOR_FILES = ("LICENSE", "fastjsonschema/__init__.py", "fastjsonschema/__main__.py",
                    "fastjsonschema/draft04.py", "fastjsonschema/draft06.py", "fastjsonschema/draft07.py",
                    "fastjsonschema/exceptions.py", "fastjsonschema/generator.py", "fastjsonschema/indent.py",
                    "fastjsonschema/ref_resolver.py", "fastjsonschema/version.py")
N07_COPIES = ("scripts/local-workflow/preflight.py", "scripts/local-workflow/handoff.py",
              "scripts/local-workflow/run.py", "scripts/local-workflow/root_catalog.json",
              "scripts/ci/draft_interface_binding.py", "scripts/ci/integration_catalog.py",
              "kubernetes/dependencies.lock.json",
              *("kubernetes/vendor/fastjsonschema/" + name for name in N07_VENDOR_FILES),
              "infra/catalog/interfaces/contracts.json", "infra/catalog/dependencies.json",
              "infra/catalog/capabilities.json", "infra/catalog/profiles/contracts.json",
              "cicd/promotion/selection_contract.py")
N07_CATALOG_RAW = {path: anchor["raw_sha256"] for path, anchor in (*N07_ANCHORS.items(), *N07_PROFILE_ANCHORS.items())}
N07_D_REQ = (("artifactory", ("artifactory:selection-bound",)),)
N07_D_PHASES = {"artifactory": ["artifactory:selection-bound"]}
N07_WINDOW = (datetime.datetime(2026, 12, 1, 12, 9, tzinfo=N07_UTC), datetime.datetime(2026, 12, 1, 12, 20, tzinfo=N07_UTC))
N07_S_SUMMARY_TARGETS = [{"root": "network", "edge_id": "E099"}, {"root": "registry", "edge_id": "E104"}]


def n07_inventory(root):
    """Canonical inventory of the loaded variable files (independent of H:369 _loaded)."""
    names = sorted(p.name for p in root.iterdir() if p.name in ("terraform.tfvars", "terraform.tfvars.json")
                   or p.name.endswith((".auto.tfvars", ".auto.tfvars.json")))
    return n07_canon({name: n07_sha((root / name).read_bytes()) for name in names})


def n07_subject_s(fx, op, names=("network", "registry")):
    targets = [{"root": n, "edge_id": N07_EDGES[n], "input": N07_REF, "preimage_sha256": n07_sha(fx.pre_now[n]),
                "postimage_sha256": n07_sha(fx.post[n]), "input_inventory_sha256": fx.inventory(fx.roots[n])}
               for n in names]
    return {"purpose": "selection-handoff-offline", "operation_id": op, "targets": targets, "scope": N07_SCOPE,
            "consumer_commit": N07_C, "consumer_tree": N07_T, "producer": N07_PRODUCER, "source_commit": N07_C,
            "source_tree": N07_T, "state_identity": N07_STATE, "payload_sha256": n07_canon(N07_G)}


def n07_subject_d(fx, op):
    rec = {"source_commit": N07_C, "source_tree": N07_T, "state_identity": N07_STATE,
           "envelope_raw_sha256": n07_sha(N07_ENV["artifactory"]), "snapshot_raw_sha256": n07_sha(N07_SNAPSHOT),
           "observation_sha256": n07_canon({}), "interface_id": "selection-ref", "interface_version": 1,
           "producer": N07_PRODUCER, "consumer": {"root": "artifactory", "phase": "artifactory:selection-bound"},
           "payload_sha256": n07_canon(N07_G), "approval_ref": "AP-SEL-093", "evidence_refs": ["EV-SEL-093"]}
    raw_identity = {"edge_id": "E093", "envelope_bytes": {"raw_sha256": n07_sha(N07_ENV["artifactory"])},
                    "producer_snapshot_bytes": {"raw_sha256": n07_sha(N07_SNAPSHOT)},
                    "profile_bytes": {"raw_sha256": n07_sha(N07_PROFILE_BYTES)}, "profile_approval_ref": "AP-PRF-N07",
                    "profile_evidence_refs": ["EV-PRF-N07"], "consumer_commit": N07_C, "consumer_tree": N07_T}
    identity = dict(rec, status="READY_OFFLINE", selection_anchor=rec, profile_observation_sha256=n07_canon(raw_identity),
                    input_name=N07_REF, projection_sha256={N07_REF: n07_canon(N07_G)})
    common = {"profile_binding_sha256": n07_canon(N07_PSUBJECT), "profile_sha256": n07_canon(N07_PROFILE),
              "selection_payload_sha256": n07_canon(N07_G), "consumer_commit": N07_C, "consumer_tree": N07_T}
    body = dict(kind="dependent-handoff-bundle-offline-v1", scope=N07_SCOPE,
                root_phases={"artifactory": ["artifactory:selection-bound"]}, edges={"E093": identity},
                blockers=["B10_OPERATION_AUTHORIZATION_PENDING", "B10_PROFILE_ACTIVATION_PENDING",
                          "M2A_PENDING", "Q3_ACTIVATION_PENDING"], **common)
    pre, post = fx.pre_now["artifactory"], fx.post["artifactory"]
    art = fx.roots["artifactory"]
    base = (art / "terraform.tfvars").read_bytes()
    before = {N07_REF: {"present": pre == post, "value": copy.deepcopy(N07_G) if pre == post else None}}
    after = {N07_REF: {"present": True, "value": copy.deepcopy(N07_G)}}
    meta = {"assignments": [{"edge_id": "E093", "path": [N07_REF], "projection_sha256": n07_canon(N07_G)}],
            "preimage_sha256": n07_sha(pre), "postimage_sha256": n07_sha(post),
            "input_inventory_sha256": n07_canon({N07_LOCAL: n07_sha(pre), "terraform.tfvars": n07_sha(base)}),
            "post_inventory_sha256": n07_canon({N07_LOCAL: n07_sha(post), "terraform.tfvars": n07_sha(base)}),
            "effective_values_sha256": n07_canon(before), "proposed_values_sha256": n07_canon(after)}
    return dict(purpose="dependent-handoff-offline-v1", operation_id=op, targets=[dict(root="artifactory", **meta)],
                scope=N07_SCOPE, consumer_commit=N07_C, consumer_tree=N07_T, selection_payload_sha256=n07_canon(N07_G),
                profile_binding_sha256=common["profile_binding_sha256"], profile_sha256=common["profile_sha256"],
                bundle_sha256=n07_canon(body), root_phases={"artifactory": ["artifactory:selection-bound"]},
                edges={"E093": identity})


class N07FixedClock(datetime.datetime):
    """Clock input port for the sandbox handoff and run copies only."""

    @classmethod
    def now(cls, tz=None):
        value = datetime.datetime(2026, 12, 1, 12, 10, tzinfo=datetime.timezone.utc)
        return value if tz is not None else value.replace(tzinfo=None)


class N07CommandPort:
    """Read-only Git port (and an optional ST-04 CLI handler). Returns fixed answers only."""

    def __init__(self, test, repo, blobs, tracked):
        self.test, self.repo, self.blobs, self.tracked = test, repo, blobs, set(tracked)
        self.log, self.not_ignored, self.terraform = [], set(), None   # terraform: ST-04 handler

    def __call__(self, argv, *args, **kwargs):
        argv = list(argv)
        text = bool(kwargs.get("text"))

        def out(rc, data=""):
            stdout = data if text else data.encode() if isinstance(data, str) else data
            return subprocess.CompletedProcess(argv, rc, stdout, "" if text else b"")
        if argv[0] == "git":
            if argv[1] == "-C":
                where, rest = Path(argv[2]), argv[3:]
            else:
                where, rest = Path(kwargs["cwd"]), argv[1:]
            self.log.append((str(where), tuple(rest)))
            inside = where.resolve() == self.repo or where.resolve().is_relative_to(self.repo)
            if not inside:
                return out(128)
            if rest == ["rev-parse", "--show-toplevel"]:
                return out(0, str(self.repo) + "\n")
            if rest == ["status", "--porcelain", "--untracked-files=normal"]:
                return out(0, "")
            if rest == ["rev-parse", "HEAD"]:
                return out(0, N07_C + "\n")
            if rest == ["rev-parse", "HEAD^{tree}"]:
                return out(0, N07_T + "\n")
            if rest[:3] == ["ls-files", "--error-unmatch", "--"]:
                return out(0 if rest[3] in self.tracked else 1)
            if rest[:3] == ["check-ignore", "-q", "--"]:
                rel = rest[3]
                ignored = (rel.endswith((".tfvars", ".tfvars.json", ".tfplan", ".tfstate"))
                           and rel not in self.tracked and rel not in self.not_ignored)
                return out(0 if ignored else 1)
            if rest[:2] == ["cat-file", "blob"] and rest[2].startswith(N07_C + ":"):
                rel = rest[2][len(N07_C) + 1:]
                return out(0, self.blobs[rel]) if rel in self.blobs else out(128)
        if self.terraform is not None:
            handled = self.terraform(argv, kwargs)
            if handled is not None:
                return handled
        self.test.violations.append("subprocess.run:" + " ".join(map(str, argv[:3])))
        return out(97)


class N07SelectionReader:
    """read_observation(ordered_root_tuple): independent acquisition from fixed fixture values."""

    def __init__(self, fx):
        self.fx, self.calls, self.hooks, self.mutate = fx, [], {}, None

    def __call__(self, names):
        self.calls.append(tuple(names))
        hook = self.hooks.get(len(self.calls))
        if hook:
            hook()   # file change or raise
        inputs = {}
        for n in names:
            root = self.fx.roots[n]
            raw = (root / N07_LOCAL).read_bytes()
            if N07_REF.encode() not in raw:
                effective = None
            elif raw == self.fx.post[n]:
                effective = copy.deepcopy(N07_G)
            else:
                raise AssertionError("unexpected target bytes: " + n)
            inputs[n] = {"scope": dict(N07_SCOPE), "local_sha256": n07_sha(raw),
                         "input_inventory_sha256": self.fx.inventory(root), "effective_reference": effective}
        obs = {"context_bytes": self.fx.ctx, "context_digest": self.fx.ctx_digest, "now": N07_STAMP,
               "envelopes": {N07_EDGES[n]: self.fx.env[n] for n in names}, "producer_snapshot_bytes": self.fx.snapshot,
               "consumer_commit": N07_C, "consumer_tree": N07_T, "target_inputs": inputs}
        return self.mutate(obs) if self.mutate else obs


class N07DependentReader:
    """read_observation(request) for the artifactory dependent route."""

    def __init__(self, fx):
        self.fx, self.calls, self.hooks, self.mutate = fx, [], {}, None

    def __call__(self, request):
        self.calls.append(request)
        hook = self.hooks.get(len(self.calls))
        if hook:
            hook()
        root = self.fx.roots["artifactory"]
        raw = (root / N07_LOCAL).read_bytes()
        if N07_REF.encode() not in raw:
            current = {"present": False, "value": None}
        elif raw == self.fx.post["artifactory"]:
            current = {"present": True, "value": copy.deepcopy(N07_G)}
        else:
            raise AssertionError("unexpected target bytes: artifactory")
        obs = {"bundle_observation": self.fx.bundle(), "now": N07_STAMP, "target_inputs": {"artifactory": {
            "scope": dict(N07_SCOPE), "local_sha256": n07_sha(raw), "input_inventory_sha256": self.fx.inventory(root),
            "effective_values": {N07_REF: current},
            "proposed_values": {N07_REF: {"present": True, "value": copy.deepcopy(N07_G)}}}}}
        return self.mutate(obs) if self.mutate else obs


class N07InactiveReader:
    """read_observation(request) for HOF-05.inactive_non_null only (registry, part 9 section 2.4)."""

    def __init__(self, fx):
        self.fx, self.calls = fx, []

    def __call__(self, request):
        self.calls.append(request)
        root = self.fx.roots["registry"]
        raw = (root / N07_LOCAL).read_bytes()
        if N07_REF.encode() in raw:
            raise AssertionError("unexpected target bytes: registry")
        return {"bundle_observation": n07_bundle_h05(), "now": N07_STAMP, "target_inputs": {"registry": {
            "scope": dict(N07_SCOPE), "local_sha256": n07_sha(raw), "input_inventory_sha256": self.fx.inventory(root),
            "effective_values": {N07_REF: {"present": False, "value": None}},
            "proposed_values": {N07_REF: {"present": True, "value": copy.deepcopy(N07_G)}}}}}


class N07Authority:
    """Returns only pre-built raw approvals looked up from a fixed table. Never builds one for an unknown subject."""

    def __init__(self):
        self.table, self.calls, self.override = {}, 0, None

    def prebuilt(self, subject, approval_id, *, issued="2026-12-01T12:09:00Z", expires="2026-12-01T12:20:00Z",
                 status="APPROVED", subject_doc=None, extra=None, anchor=None):
        doc = {"approval_id": approval_id, "status": status, "subject": subject if subject_doc is None else subject_doc,
               "issued_at": issued, "expires_at": expires}
        doc.update(extra or {})
        raw = n07_json(doc)
        self.table[n07_canon(subject)] = (raw, n07_sha(raw) if anchor is None else anchor)
        return raw

    def __call__(self, subject):
        self.calls += 1
        if self.override and self.calls >= self.override[0]:
            return self.override[1]
        return self.table[n07_canon(subject)]   # unknown subject: KeyError (never issued)


class N07StateCliSequence:
    """Terraform state pull boundary for ST-04: one FakeStateCli child per call, in order."""

    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), []

    def __call__(self, argv, **kwargs):
        cli = FakeStateCli(self.outputs[len(self.calls)])
        self.calls.append((list(argv), kwargs.get("cwd")))
        return cli(argv, **kwargs)


class N07Fixture:
    """Sandbox handle (part 6 section 1.11)."""

    def __init__(self, test, sp, sh, sr, repo, roots, ledger, approvals, port):
        self.test, self.P, self.H, self.R = test, sp, sh, sr
        self.repo, self.roots, self.ledger, self.approvals, self.port = repo, roots, ledger, approvals, port
        self.pre, self.post, self.pre_now = dict(N07_PRE), dict(N07_POST), dict(N07_PRE)
        self.ctx, self.ctx_digest, self.env, self.snapshot = N07_CTX, N07_CTX_DIGEST, dict(N07_ENV), N07_SNAPSHOT

    def binder(self):
        return self.H._binder()

    def inventory(self, root):
        return n07_inventory(root)

    def write_local(self, name, raw):
        path = self.roots[name] / N07_LOCAL
        path.write_bytes(raw)
        path.chmod(0o600)
        self.pre_now[name] = raw

    def append_local(self, name, extra):
        path = self.roots[name] / N07_LOCAL
        with open(path, "ab") as stream:
            stream.write(extra)
        self.pre_now[name] = path.read_bytes()

    def bundle(self):
        review = {"edge_id": "E093", "envelope_bytes": self.env["artifactory"], "producer_snapshot_bytes": N07_SNAPSHOT,
                  "profile_bytes": N07_PROFILE_BYTES, "profile_approval_ref": "AP-PRF-N07",
                  "profile_evidence_refs": ["EV-PRF-N07"], "consumer_commit": N07_C, "consumer_tree": N07_T}
        return {"context_bytes": N07_CTX, "context_digest": N07_CTX_DIGEST, "consumer_commit": N07_C,
                "consumer_tree": N07_T,
                "roots": {"artifactory": {"profile_observation": review, "envelopes": {"E093": self.env["artifactory"]},
                                          "producer_snapshots": {"E093": N07_SNAPSHOT}, "security_observations": {},
                                          "delivery_observations": {}, "egress_vault_observations": {},
                                          "dependency_observations": {}}}}

    def host(self, reader, authority):
        fd = os.open(self.ledger, os.O_RDONLY | os.O_DIRECTORY)
        try:
            host = self.H.TrustedHandoffHost(read_observation=reader, read_approval=authority, directory_fd=fd,
                                             directory_path=str(self.ledger))
        finally:
            os.close(fd)
        self.test.addCleanup(host.close)
        return host

    def ledger_names(self):
        return sorted(os.listdir(self.ledger))

    def claim_names(self, approval_id, op):
        return ["ap-" + n07_sha(approval_id.encode()), "op-" + n07_sha(op.encode())]

    def expected_record(self, approval_id, op, subject, raw):
        return n07_json({"schema_version": 1, "approval_id": approval_id, "operation_sha256": n07_sha(op.encode()),
                         "subject_sha256": n07_canon(subject), "authorization_sha256": n07_sha(raw),
                         "consumed_at": "2026-12-01T12:10:00Z"})

    def snapshot_tree(self):
        tree = {}
        for root in self.roots.values():
            for path in sorted(root.iterdir()):
                info = path.lstat()
                data = path.read_bytes() if stat.S_ISREG(info.st_mode) else None
                tree[path] = (data, info.st_ino, info.st_mtime_ns, info.st_mode, info.st_nlink)
        return tree


# HOF-04 / HOF-05 api and registry fixtures (part 6 HOF-04), used with the real H._stage_dependent.
N07_API_HEAD = '# api local (fixture)\nproject = "unitpf"\naws_account_id = "246813579024"\n'
N07_RPI_BEFORE = {"backend_hostname": "api.internal.unitpf.invalid", "key_ref": None, "private_ingress_ref": None}
N07_RPI_TEXT = ('rest_private_integration = {\n  "backend_hostname": "api.internal.unitpf.invalid",\n'
                '  "key_ref": null,\n  "private_ingress_ref": null\n}')
N07_API_TAIL = '\n# trailing comment kept\n'
N07_BASE_API = b'# api tracked baseline (fixture)\nfixture_label = "api"\n'
N07_KEYREF = {"key_arn": "arn:aws:kms:ca-central-1:246813579024:key/n07-fixture", "alias": "alias/unitpf-dev-api"}
N07_INGREF = {"listener_arn": "arn:aws:elasticloadbalancing:ca-central-1:246813579024:listener/net/n07/1/2",
              "port": 443}
N07_RPI_AFTER = dict(N07_RPI_BEFORE, key_ref=N07_KEYREF, private_ingress_ref=N07_INGREF)
N07_LOCAL_REG = b'project = "unitpf"\naws_account_id = "246813579024"\n'
# HOF-17 public legacy network path fixtures (PC-4): platform and developer-access legacy roots
# beside the N07 network root, and the Terraform v1 output answered through the command port.
N17_TARGETS = ("platform", "developer-access")
N17_LOCALS = {"platform": b'project = "unitpf"\naws_account_id = "246813579024"\n'
                          b'bootstrap_admin_role_arn = "arn:aws:iam::246813579024:role/unitpf-dev-bootstrap"\n',
              "developer-access": b'# developer-access local (fixture)\nproject = "unitpf"\n'
                                  b'aws_account_id = "246813579024"\n'}
N17_OUTPUT = {"interface_version": 1, "routing_mode": "per_az", "vpc_id": "vpc-0a1b2c3d4e5f60718",
              "scope": {"account_id": "246813579024", "environment": "dev", "partition": "aws",
                        "region": "ca-central-1"}}
N17_RENDER = ("network_reference = " + json.dumps(N17_OUTPUT, indent=2, sort_keys=True, allow_nan=False)
              + "\n").encode()
N17_WORKSTATION = "hand-off runs only on the operator's workstation."
N17_SCOPE_REFUSED = "Refused: legacy network v1 scope or interface mismatch; v2 requires separate binding."
N17_SELECTION = b'technology_selection_reference = {"interface_version": 1}\n'


def n07_rpi(value):
    return "rest_private_integration = " + json.dumps(value, indent=2, sort_keys=True)


def n07_api_local(assignment, crlf=False):
    text = N07_API_HEAD + assignment + N07_API_TAIL
    return (text.replace("\n", "\r\n") if crlf else text).encode()


def n07_stage_input(local, base, effective, proposed):
    files = {"local.auto.tfvars": local, "terraform.tfvars": base}
    observed = {"scope": dict(N07_SCOPE), "local_sha256": n07_sha(local),
                "input_inventory_sha256": n07_canon({"local.auto.tfvars": n07_sha(local),
                                                     "terraform.tfvars": n07_sha(base)}),
                "effective_values": copy.deepcopy(effective), "proposed_values": copy.deepcopy(proposed)}
    return files, H._assignments(local.decode()), observed


# ST-04 / ST-06 runtime binding fixture (part 6 section 4).
N07_OPG = "guard-000000000000400080000000000000a4"
N07_OBS = {"root": "tfstate", "action": "apply", "purpose": "root", "operation_id": N07_OPG, "scope": dict(N07_SCOPE),
           "backend_kind": "LOCAL",
           "backend_identity": "local:/fixture/infra/services/dev/ca-central-1/tfstate/terraform.tfstate",
           "state_presence": "PRESENT", "state_lineage": "7af0cb42-0034-4e5b-8d87-0e8334c870ce", "state_serial": 7,
           "plan_sha256": "1" * 64, "effective_input_sha256": "2" * 64, "provider_lock_sha256": "3" * 64,
           "source_commit": N07_C, "source_tree": N07_T, "addresses_sha256": "4" * 64}
N07_APPROVAL = dict(N07_OBS, approval_id="AP-ST04-001", approver="fixture-owner", status="APPROVED",
                    issued_at="2026-12-01T12:00:00Z", expires_at="2026-12-01T12:20:00Z")


class Offline(unittest.TestCase):
    def setUp(self):
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def assertRejected(self, reason, call, *args, **kwargs):
        with self.assertRaises(P.PreflightError) as caught:
            call(*args, **kwargs)
        self.assertEqual(str(caught.exception), reason)

    def temporary(self, parent=None):
        handle = tempfile.TemporaryDirectory(dir=parent)
        self.addCleanup(handle.cleanup)
        return Path(handle.name).resolve()

    def private_base(self):
        """A test directory whose ancestors are owner/root only and not group/world writable."""
        base = self.temporary(Path.home().resolve())
        base.chmod(0o700)
        return base

    @staticmethod
    def write(path, text, mode=0o600):
        path.write_text(text, encoding="utf-8")
        path.chmod(mode)
        return path


class N07Sandbox:
    """N07 sandbox harness (part 6 sections 1.2-1.11), mixed into Offline subclasses only.

    Byte-identical copies of the production modules are loaded from a private sandbox
    repository. The sandbox copies' `datetime` name is replaced by a fixed-clock subclass
    (clock input port only); no guard, validator, authority or claim is replaced or issued.
    """

    def require_n07_platform(self):
        self.assertTrue(sys.platform.startswith("linux"), "N07 requires Linux (procfd/flock/memfd)")
        self.assertTrue(os.path.isdir("/proc/self/fd"), "N07 requires /proc/self/fd")
        home = Path.home().resolve()
        self.assertFalse(any(home == b or home.is_relative_to(b) for b in
                             (Path("/tmp"), Path("/var/tmp"), Path("/run"), Path("/dev"))), "HOME base forbidden")
        for part in (*reversed(home.parents), home):
            info = part.stat()
            self.assertIn(info.st_uid, (0, os.getuid()), f"ancestor owner {part}")
            self.assertFalse(info.st_mode & 0o022, f"ancestor group/world writable {part}")
        self.assertFalse(home.is_relative_to(P.REPOSITORY) or P.REPOSITORY.is_relative_to(home / "__n07__"),
                         "HOME must not be inside the repository")

    @staticmethod
    def n07_mkdir(path):
        path.mkdir(mode=0o700)
        path.chmod(0o700)

    def n07_tree(self, top, path):
        """Create every missing directory between top and path, each with an explicit 0700."""
        missing = []
        while path != top and not path.exists():
            missing.append(path)
            path = path.parent
        for item in reversed(missing):
            self.n07_mkdir(item)

    @staticmethod
    def n07_put(path, raw, mode=0o600):
        path.write_bytes(raw)
        path.chmod(mode)
        return path

    def n07(self):
        base = self.private_base()
        repo, ledger, approvals = base / "repo", base / "ledger", base / "approvals"
        for item in (repo, ledger, approvals):
            self.n07_mkdir(item)
        for rel in N07_COPIES:
            orig, dest = P.REPOSITORY / rel, repo / rel
            self.n07_tree(repo, dest.parent)
            shutil.copyfile(orig, dest)
            dest.chmod(0o600)
            self.assertEqual(n07_sha(dest.read_bytes()), n07_sha(orig.read_bytes()), rel)
        for rel, raw_sha in N07_CATALOG_RAW.items():
            self.assertEqual(n07_sha((repo / rel).read_bytes()), raw_sha, rel)
        roots = {}
        for name in N07_FIXTURE_ROOTS:
            roots[name] = repo / N07_SERVICES / name
            self.n07_tree(repo, roots[name])
        for name in N07_PRE:
            self.n07_put(roots[name] / N07_LOCAL, N07_PRE[name])
            self.n07_put(roots[name] / "terraform.tfvars", N07_BASE[name])
        tracked = {N07_SERVICES + r + "/terraform.tfvars" for r in N07_PRE}
        blobs = {N07_SERVICES + r + "/terraform.tfvars": N07_BASE[r] for r in N07_PRE}
        port = N07CommandPort(self, repo.resolve(), blobs, tracked)
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        home = str(Path.home().resolve())                       # read before the environment patch
        stack.enter_context(mock.patch.dict(os.environ, {"PATH": "/usr/bin:/bin", "HOME": home, "LANG": "C.UTF-8"},
                                            clear=True))
        stack.enter_context(mock.patch.object(sys, "path", list(sys.path)))
        stack.enter_context(mock.patch.object(sys, "dont_write_bytecode", True))
        stack.enter_context(mock.patch.dict(sys.modules))
        for name in list(sys.modules):
            if name in ("preflight", "handoff", "run", "integration_catalog", "_handoff_binding",
                        "_draft_binding_selection_contract") or name == "fastjsonschema" \
                    or name.startswith("fastjsonschema."):
                sys.modules.pop(name)
        stack.enter_context(mock.patch("subprocess.run", port))

        def load(name):
            path = (repo / "scripts/local-workflow" / (name + ".py")).resolve(strict=True)
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
            return module
        sp = load("preflight")
        sh = load("handoff")
        sr = load("run")
        self.assertEqual(sp.REPOSITORY, repo.resolve())
        self.assertIs(sh.preflight, sp)
        self.assertIs(sr.handoff, sh)
        stack.enter_context(mock.patch.object(sh, "datetime", N07FixedClock))
        stack.enter_context(mock.patch.object(sr, "datetime", N07FixedClock))
        return N07Fixture(self, sp, sh, sr, repo.resolve(), roots, ledger, approvals, port)

    # -- assert helpers (part 6 section 1.11) ---------------------------------------------------
    def assertSandboxRejected(self, fx, reason, call, *args, **kwargs):
        with self.assertRaises(fx.P.PreflightError) as caught:
            call(*args, **kwargs)
        self.assertEqual(str(caught.exception), reason)

    def assertNoOperationFiles(self, fx):
        for root in fx.roots.values():
            names = os.listdir(root)
            self.assertNotIn("dev-local.guard.tfplan", names)
            self.assertNotIn("dev-local.tfplan", names)
            self.assertFalse([n for n in names if n.startswith(".handoff-")])

    def assertClaimed(self, fx, approval_id, op, subject, raw):
        names = fx.claim_names(approval_id, op)
        self.assertEqual(fx.ledger_names(), sorted(["journal.lock", *names]))
        for n in names:
            p = fx.ledger / n
            st = p.lstat()
            self.assertEqual(p.read_bytes(), fx.expected_record(approval_id, op, subject, raw))
            self.assertEqual((stat.S_IMODE(st.st_mode), st.st_nlink, st.st_uid), (0o600, 1, os.getuid()))

    def assertUntouched(self, fx, before):
        self.assertEqual(fx.snapshot_tree(), before)
        self.assertEqual(fx.ledger_names(), [])
        self.assertNoOperationFiles(fx)

    # -- call helpers (part 6 section 3, common rules) ------------------------------------------
    @staticmethod
    def s_prepare(fx, reader, root_ids=("network", "registry")):
        return fx.H.prepare_selection_handoff(root_ids=list(root_ids), expected_scope=dict(N07_SCOPE),
                                              read_observation=reader)

    @staticmethod
    def d_prepare(fx, reader, root_phases=None):
        return fx.H.prepare_dependent_handoff(root_phases=dict(N07_D_PHASES) if root_phases is None else root_phases,
                                              expected_scope=dict(N07_SCOPE), read_observation=reader)

    @staticmethod
    def s_call(fx, X, op, reader=None):
        return fx.H.materialize_selection_handoff(
            root_ids=["network", "registry"], expected_scope=dict(N07_SCOPE),
            read_observation=X.read_observation if reader is None else reader,
            consume_authorization=X.consume_authorization, operation_id=op, trusted_host=X)

    @staticmethod
    def d_call(fx, X, op):
        return fx.H.materialize_dependent_handoff(
            root_phases={"artifactory": ["artifactory:selection-bound"]}, expected_scope=dict(N07_SCOPE),
            read_observation=X.read_observation, consume_authorization=X.consume_authorization, operation_id=op,
            trusted_host=X)

    def pin_s(self, fx, reason, reader):
        self.assertSandboxRejected(fx, reason, fx.H._observe, ("network", "registry"), dict(N07_SCOPE), reader)

    def pin_s_binding(self, fx, reason, reader):
        with self.assertRaises(fx.binder().BindingError) as caught:
            fx.H._observe(("network", "registry"), dict(N07_SCOPE), reader)
        self.assertEqual(caught.exception.args[0], reason)

    def pin_d(self, fx, reason, reader):
        self.assertSandboxRejected(fx, reason, fx.H._dependent_prepare, N07_D_REQ, dict(N07_SCOPE), reader,
                                   fx.H._operation_roots(N07_D_REQ))

    @staticmethod
    def n07_attempt(fx, X, op):
        """Public prepare plus the real host _consume_plan (the materialize claim path), no target write."""
        with contextlib.ExitStack() as st:
            X._begin(st, X.read_observation, X.consume_authorization)
            plan = fx.H.prepare_selection_handoff(root_ids=["network", "registry"], expected_scope=dict(N07_SCOPE),
                                                  read_observation=X.read_observation)
            return X._consume_plan(plan, op)

    @staticmethod
    def fsync_spy():
        """Pass-through to the real os.fsync, or one stated failure. Use as mock.patch.object(os, "fsync", spy)."""
        real_fsync, fsync_log, fault = os.fsync, [], {"match": None, "done": False}

        def spy(fd):
            target = os.readlink(f"/proc/self/fd/{fd}")
            fsync_log.append(target)
            if fault["match"] and not fault["done"] and fault["match"](fd, target):
                fault["done"] = True
                raise OSError(errno.EIO, "n07 injected fault")
            return real_fsync(fd)
        return spy, fsync_log, fault

    def n07_s_positive(self, fx, op="op-n07-s-001", approval_id="AP-N07-S-001"):
        """HOF-02.S.positive (reused by HOF-08.positive, HOF-13.S.positive and HOF-16.output_clean)."""
        reader, authority = N07SelectionReader(fx), N07Authority()
        X = fx.host(reader, authority)
        subject = n07_subject_s(fx, op)
        raw = authority.prebuilt(subject, approval_id)
        before = fx.snapshot_tree()
        written = {fx.roots[n] / N07_LOCAL for n in ("network", "registry")}
        with mock.patch.object(os, "replace", side_effect=os.replace) as replace:
            result = self.s_call(fx, X, op)
        self.assertEqual(result, {"status": "MATERIALIZED_OFFLINE", "targets": N07_S_SUMMARY_TARGETS,
                                  "activation_permitted": False})
        for name in ("network", "registry"):
            path = fx.roots[name] / N07_LOCAL
            info = path.lstat()
            self.assertEqual(path.read_bytes(), fx.post[name])
            self.assertEqual((stat.S_IMODE(info.st_mode), info.st_nlink), (0o600, 1))
        after = fx.snapshot_tree()
        self.assertEqual({p: v[:2] for p, v in after.items() if p not in written},
                         {p: v[:2] for p, v in before.items() if p not in written})
        self.assertEqual(replace.call_count, 2)
        self.assertClaimed(fx, approval_id, op, subject, raw)
        self.assertNoOperationFiles(fx)
        self.assertEqual(len(reader.calls), 4)
        return result

    def n07_d_positive(self, fx, op="op-n07-d-001", approval_id="AP-N07-D-001"):
        """HOF-02.D.positive (reused by HOF-16.output_clean)."""
        dreader, authority = N07DependentReader(fx), N07Authority()
        X = fx.host(dreader, authority)
        subject = n07_subject_d(fx, op)
        raw = authority.prebuilt(subject, approval_id)
        with mock.patch.object(os, "replace", side_effect=os.replace) as replace:
            result = self.d_call(fx, X, op)
        self.assertEqual(result, {"status": "MATERIALIZED_OFFLINE", "operation_id": op, "targets": ["artifactory"],
                                  "activation_permitted": False})
        self.assertEqual((fx.roots["artifactory"] / N07_LOCAL).read_bytes(), fx.post["artifactory"])
        self.assertEqual(replace.call_count, 1)
        self.assertClaimed(fx, approval_id, op, subject, raw)
        self.assertNoOperationFiles(fx)
        self.assertEqual(len(dreader.calls), 4)
        return result


class TrustedHandoff(N07Sandbox, Offline):
    """HOF-01..18 (part 6 sections 2-3, part 9).

    Held / not implemented: HOF-09 real issuer verification
    (outside the host); the HOF-07 owner (uid) variant (needs chown; only the mode half of
    H:298-299 is exercised through the setuid bit, the uid condition is unverified).
    """

    def n07_h05_fx(self, variant):
        """Part 9 section 2.6: kms and access roots exist so _roots passes for the registry request."""
        self.require_n07_platform()
        fx = self.n07()
        for name in ("kms", "access"):
            d = fx.repo / "infra/services/dev/ca-central-1" / name
            d.mkdir(mode=0o700)
            d.chmod(0o700)
            fx.roots[name] = d
        if variant != "absent":
            fx.write_local("registry", n07_h05_local(fx, variant))
        return fx, N07InactiveReader(fx)

    def test_hof_01(self):
        """S and D prepare: summary, independent subject, private plan, no side effects."""
        self.require_n07_platform()
        with self.subTest(case_id="HOF-01.S.summary"):
            fx = self.n07()
            reader = N07SelectionReader(fx)
            before = fx.snapshot_tree()
            plan = self.s_prepare(fx, reader, ("registry", "network"))
            self.assertEqual(plan.summary, {"status": "STAGED_OFFLINE", "targets": N07_S_SUMMARY_TARGETS,
                                            "activation_permitted": False})
            self.assertEqual(reader.calls, [("network", "registry")])
            self.assertEqual(n07_canon(plan.subject("op-n07-s-001")), n07_canon(n07_subject_s(fx, "op-n07-s-001")))
            with self.assertRaises(TypeError) as caught:
                pickle.dumps(plan)
            self.assertEqual(str(caught.exception), "private_selection_plan")
            self.assertUntouched(fx, before)
            self.assertNotIn("EV-", json.dumps(plan.summary))
        with self.subTest(case_id="HOF-01.S.snapshot_str"):
            fx = self.n07()
            reader = N07SelectionReader(fx)
            reader.mutate = lambda o: dict(o, producer_snapshot_bytes=o["producer_snapshot_bytes"].decode())
            before = fx.snapshot_tree()
            self.assertSandboxRejected(fx, "selection_preparation_blocked", self.s_prepare, fx, reader)
            self.pin_s(fx, "observation_inventory", reader)
            self.assertUntouched(fx, before)
        with self.subTest(case_id="HOF-01.D.summary"):
            fx = self.n07()
            dreader = N07DependentReader(fx)
            before = fx.snapshot_tree()
            plan = self.d_prepare(fx, dreader)
            self.assertEqual(plan.summary, {"status": "STAGED_OFFLINE",
                                            "targets": [{"root": "artifactory", "edges": ["E093"]}],
                                            "activation_permitted": False})
            self.assertEqual(n07_canon(plan.subject("op-n07-d-001")), n07_canon(n07_subject_d(fx, "op-n07-d-001")))
            with self.assertRaises(TypeError) as caught:
                pickle.dumps(plan)
            self.assertEqual(str(caught.exception), "private_selection_plan")
            self.assertUntouched(fx, before)
            self.assertNotIn("EV-", json.dumps(plan.summary))
        with self.subTest(case_id="HOF-01.D.target_inputs_missing"):
            fx = self.n07()
            dreader = N07DependentReader(fx)
            dreader.mutate = lambda o: dict(o, target_inputs={})
            before = fx.snapshot_tree()
            self.assertSandboxRejected(fx, "dependent_preparation_blocked", self.d_prepare, fx, dreader)
            self.pin_d(fx, "dependent_targets", dreader)
            self.assertUntouched(fx, before)

    def test_hof_02(self):
        """Real host bound methods passed to the public materialize entries."""
        self.require_n07_platform()
        with self.subTest(case_id="HOF-02.S.positive"):
            self.n07_s_positive(self.n07())
        with self.subTest(case_id="HOF-02.S.preimage_other_approval"):
            fx = self.n07()
            reader, authority = N07SelectionReader(fx), N07Authority()
            X = fx.host(reader, authority)
            subject = n07_subject_s(fx, "op-n07-s-001")
            bad = copy.deepcopy(subject)
            bad["targets"][0]["preimage_sha256"] = "0" * 64
            authority.prebuilt(subject, "AP-N07-S-002", subject_doc=bad)
            before = fx.snapshot_tree()
            self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X, "op-n07-s-001")
            self.assertUntouched(fx, before)
        with self.subTest(case_id="HOF-02.D.positive"):
            self.n07_d_positive(self.n07())
        with self.subTest(case_id="HOF-02.D.preimage_other_approval"):
            fx = self.n07()
            dreader, authority = N07DependentReader(fx), N07Authority()
            X = fx.host(dreader, authority)
            subject = n07_subject_d(fx, "op-n07-d-001")
            bad = copy.deepcopy(subject)
            bad["targets"][0]["preimage_sha256"] = "0" * 64
            authority.prebuilt(subject, "AP-N07-D-002", subject_doc=bad)
            before = fx.snapshot_tree()
            self.assertSandboxRejected(fx, "dependent_materialization_blocked", self.d_call, fx, X, "op-n07-d-001")
            self.assertUntouched(fx, before)

    def test_hof_03(self):
        """A staged result identical to the preimage is a no-op; a repeated call is refused by the journal."""
        self.require_n07_platform()
        fx = self.n07()
        for name in ("network", "registry"):
            fx.write_local(name, fx.post[name])
        reader, authority = N07SelectionReader(fx), N07Authority()
        X = fx.host(reader, authority)
        op = "op-n07-s-003"
        subject = n07_subject_s(fx, op)
        raw = authority.prebuilt(subject, "AP-N07-S-003")
        locals_ = [fx.roots[n] / N07_LOCAL for n in ("network", "registry")]

        def stamp():
            return [(p.read_bytes(), p.stat().st_ino, p.stat().st_mtime_ns) for p in locals_]
        first = stamp()
        with self.subTest(case_id="HOF-03.S.idempotent"):
            with mock.patch.object(os, "replace", side_effect=os.replace) as replace:
                result = self.s_call(fx, X, op)
            self.assertEqual(result, {"status": "MATERIALIZED_OFFLINE", "targets": N07_S_SUMMARY_TARGETS,
                                      "activation_permitted": False})
            self.assertEqual(replace.call_count, 0)
            self.assertEqual(stamp(), first)
            self.assertEqual(len(reader.calls), 2)
            self.assertClaimed(fx, "AP-N07-S-003", op, subject, raw)
        with self.subTest(case_id="HOF-03.S.recall_same"):
            records = {n: (fx.ledger / n).read_bytes() for n in fx.claim_names("AP-N07-S-003", op)}
            self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X, op)
            self.assertEqual(stamp(), first)
            self.assertEqual(fx.ledger_names(), sorted(["journal.lock", *records]))
            self.assertEqual({n: (fx.ledger / n).read_bytes() for n in records}, records)
        dfx = self.n07()
        dfx.write_local("artifactory", dfx.post["artifactory"])
        dreader, dauthority = N07DependentReader(dfx), N07Authority()
        DX = dfx.host(dreader, dauthority)
        dop = "op-n07-d-003"
        dsubject = n07_subject_d(dfx, dop)
        draw = dauthority.prebuilt(dsubject, "AP-N07-D-003")
        target = dfx.roots["artifactory"] / N07_LOCAL
        dfirst = (target.read_bytes(), target.stat().st_ino, target.stat().st_mtime_ns)
        with self.subTest(case_id="HOF-03.D.idempotent"):
            with mock.patch.object(os, "replace", side_effect=os.replace) as replace:
                result = self.d_call(dfx, DX, dop)
            self.assertEqual(result, {"status": "MATERIALIZED_OFFLINE", "operation_id": dop,
                                      "targets": ["artifactory"], "activation_permitted": False})
            self.assertEqual(replace.call_count, 0)
            self.assertEqual((target.read_bytes(), target.stat().st_ino, target.stat().st_mtime_ns), dfirst)
            self.assertEqual(len(dreader.calls), 3)
            self.assertClaimed(dfx, "AP-N07-D-003", dop, dsubject, draw)
        with self.subTest(case_id="HOF-03.D.recall_same"):
            records = {n: (dfx.ledger / n).read_bytes() for n in dfx.claim_names("AP-N07-D-003", dop)}
            self.assertSandboxRejected(dfx, "dependent_materialization_blocked", self.d_call, dfx, DX, dop)
            self.assertEqual((target.read_bytes(), target.stat().st_ino, target.stat().st_mtime_ns), dfirst)
            self.assertEqual(dfx.ledger_names(), sorted(["journal.lock", *records]))
            self.assertEqual({n: (dfx.ledger / n).read_bytes() for n in records}, records)

    def test_hof_04(self):
        """Direct real H._stage_dependent (pure; no REPO, no subprocess): nested and top-level paths."""
        self.require_n07_platform()
        nested = {("rest_private_integration", "key_ref"): ("E019", N07_KEYREF),
                  ("rest_private_integration", "private_ingress_ref"): ("E050", N07_INGREF)}
        before_rpi = {"rest_private_integration": {"present": True, "value": N07_RPI_BEFORE}}
        after_rpi = {"rest_private_integration": {"present": True, "value": N07_RPI_AFTER}}
        with self.subTest(case_id="HOF-04.nested_lf"):
            local = n07_api_local(N07_RPI_TEXT)
            files, items, observed = n07_stage_input(local, N07_BASE_API, before_rpi, after_rpi)
            staged, meta = H._stage_dependent(files, items, nested, observed, {}, dict(N07_SCOPE))
            self.assertEqual(staged, (N07_API_HEAD + n07_rpi(N07_RPI_AFTER) + N07_API_TAIL).encode())
            self.assertTrue(staged.startswith(N07_API_HEAD.encode()) and staged.endswith(N07_API_TAIL.encode()))
            self.assertEqual(meta["assignments"], [
                {"edge_id": "E019", "path": ["rest_private_integration", "key_ref"],
                 "projection_sha256": n07_canon(N07_KEYREF)},
                {"edge_id": "E050", "path": ["rest_private_integration", "private_ingress_ref"],
                 "projection_sha256": n07_canon(N07_INGREF)}])
            self.assertEqual(meta["preimage_sha256"], n07_sha(local))
            self.assertEqual(meta["postimage_sha256"], n07_sha(staged))
            self.assertEqual(meta["effective_values_sha256"], n07_canon(observed["effective_values"]))
            self.assertEqual(meta["proposed_values_sha256"], n07_canon(observed["proposed_values"]))
            self.assertEqual(meta["post_inventory_sha256"],
                             n07_canon({"local.auto.tfvars": n07_sha(staged), "terraform.tfvars": n07_sha(N07_BASE_API)}))
        with self.subTest(case_id="HOF-04.nested_crlf"):
            local = n07_api_local(N07_RPI_TEXT, crlf=True)
            files, items, observed = n07_stage_input(local, N07_BASE_API, before_rpi, after_rpi)
            staged, meta = H._stage_dependent(files, items, nested, observed, {}, dict(N07_SCOPE))
            self.assertEqual(staged, n07_api_local(n07_rpi(N07_RPI_AFTER), crlf=True))
            self.assertTrue(all(staged[i - 1:i] == b"\r" for i in range(len(staged)) if staged[i:i + 1] == b"\n"))
        top = {("registry_key_ref",): ("E023", N07_KEYREF)}
        top_before = {"registry_key_ref": {"present": False, "value": None}}
        top_after = {"registry_key_ref": {"present": True, "value": N07_KEYREF}}
        with self.subTest(case_id="HOF-04.toplevel_lf"):
            files, items, observed = n07_stage_input(N07_LOCAL_REG, N07_BASE["registry"], top_before, top_after)
            staged, meta = H._stage_dependent(files, items, top, observed, {}, dict(N07_SCOPE))
            self.assertEqual(staged, N07_LOCAL_REG + ("registry_key_ref = " +
                                                      json.dumps(N07_KEYREF, indent=2, sort_keys=True) + "\n").encode())
        with self.subTest(case_id="HOF-04.toplevel_crlf"):
            local = N07_LOCAL_REG.replace(b"\n", b"\r\n")
            files, items, observed = n07_stage_input(local, N07_BASE["registry"], top_before, top_after)
            staged, meta = H._stage_dependent(files, items, top, observed, {}, dict(N07_SCOPE))
            self.assertEqual(staged, local + ("registry_key_ref = " + json.dumps(N07_KEYREF, indent=2, sort_keys=True)
                                              .replace("\n", "\r\n") + "\r\n").encode())
        with self.subTest(case_id="HOF-04.parent_list"):
            local = n07_api_local("rest_private_integration = [1]")
            files, items, observed = n07_stage_input(
                local, N07_BASE_API, {"rest_private_integration": {"present": True, "value": [1]}}, after_rpi)
            self.assertRejected("dependent_structure", H._stage_dependent, files, items, nested, observed, {},
                                dict(N07_SCOPE))
        with self.subTest(case_id="HOF-04.parent_null"):
            rpi = dict(N07_RPI_BEFORE, origin_domain=None)
            local = n07_api_local(n07_rpi(rpi))
            value = {"rest_private_integration": {"present": True, "value": rpi}}
            files, items, observed = n07_stage_input(local, N07_BASE_API, value, value)
            self.assertRejected("dependent_parent", H._stage_dependent, files, items,
                                {("rest_private_integration", "origin_domain", "storage_ref"):
                                 ("E132", {"bucket": "unitpf-dev-mtls"})},
                                observed, {}, dict(N07_SCOPE))

    def test_hof_05(self):
        """Only approved targets are projected; inactive_non_null is the part 9 construction."""
        self.require_n07_platform()
        before_rpi = {"rest_private_integration": {"present": True, "value": N07_RPI_BEFORE}}
        after_rpi = {"rest_private_integration": {"present": True, "value": N07_RPI_AFTER}}
        with self.subTest(case_id="HOF-05.S.unknown_root"):
            fx = self.n07()
            reader = N07SelectionReader(fx)
            self.assertSandboxRejected(fx, "selection_preparation_blocked", self.s_prepare, fx, reader,
                                       ("network", "unknown-root"))
            self.assertSandboxRejected(fx, "selection_targets", fx.H._request, ["network", "unknown-root"],
                                       dict(N07_SCOPE))
            self.assertEqual(reader.calls, [])
        with self.subTest(case_id="HOF-05.D.unknown_root"):
            fx = self.n07()
            dreader = N07DependentReader(fx)
            self.assertSandboxRejected(fx, "dependent_preparation_blocked", self.d_prepare, fx, dreader,
                                       {"unknown-root": ["unknown-root:base"]})
            self.assertSandboxRejected(fx, "dependent_roots", fx.H._dependent_request,
                                       {"unknown-root": ["unknown-root:base"]}, dict(N07_SCOPE))
        with self.subTest(case_id="HOF-05.overlap"):
            files, items, observed = n07_stage_input(n07_api_local(N07_RPI_TEXT), N07_BASE_API, before_rpi,
                                                     after_rpi)
            self.assertRejected("dependent_overlap", H._stage_dependent, files, items,
                                {("rest_private_integration",): ("E050", N07_RPI_AFTER),
                                 ("rest_private_integration", "key_ref"): ("E019", N07_KEYREF)},
                                observed, {}, dict(N07_SCOPE))
        with self.subTest(case_id="HOF-05.non_literal"):
            files, items, observed = n07_stage_input(n07_api_local(N07_RPI_TEXT), N07_BASE_API, before_rpi,
                                                     after_rpi)
            self.assertRejected("dependent_literal", H._stage_dependent, files, items,
                                {("rest_private_integration", "key_ref"): ("E019", {"key_arn": "${var.key}"})},
                                observed, {}, dict(N07_SCOPE))
        with self.subTest(case_id="HOF-05.unknown_parent_field"):
            rpi = dict(N07_RPI_BEFORE, unknown_field=1)
            files, items, observed = n07_stage_input(
                n07_api_local(n07_rpi(rpi)), N07_BASE_API,
                {"rest_private_integration": {"present": True, "value": rpi}}, after_rpi)
            self.assertRejected("dependent_structure", H._stage_dependent, files, items,
                                {("rest_private_integration", "key_ref"): ("E019", N07_KEYREF),
                                 ("rest_private_integration", "private_ingress_ref"): ("E050", N07_INGREF)},
                                observed, {}, dict(N07_SCOPE))
        with self.subTest(case_id="HOF-05.append_allowed"):
            files, items, observed = n07_stage_input(
                N07_LOCAL_REG, N07_BASE["registry"], {"registry_key_ref": {"present": False, "value": None}},
                {"registry_key_ref": {"present": True, "value": N07_KEYREF}})
            staged, _ = H._stage_dependent(files, items, {("registry_key_ref",): ("E023", N07_KEYREF)}, observed, {},
                                           dict(N07_SCOPE))
            self.assertEqual(staged, N07_LOCAL_REG + ("registry_key_ref = " +
                                                      json.dumps(N07_KEYREF, indent=2, sort_keys=True) + "\n").encode())
        with self.subTest(case_id="HOF-05.inactive_non_null.profile"):
            fx, reader = self.n07_h05_fx("stale")
            binder = fx.binder()
            review = n07_bundle_h05()["roots"]["registry"]["profile_observation"]
            p = binder.bind_selection_profile(expected_scope=dict(N07_SCOPE), context_bytes=N07_H05_CTX,
                                              context_digest=N07_H05_CTX_DIGEST, now=N07_STAMP, **review)
            self.assertEqual((p["status"], p["activation_permitted"]), ("PROFILE_BOUND_OFFLINE", False))
            for edge, gates in (("E023", ["B-05", "V-01"]), ("E024", ["B-05", "V-01"]), ("E078", ["V-01"])):
                self.assertEqual(p["edges"][edge], {"status": "NOT_SELECTED", "predicate_status": "FALSE",
                                                    "gates": gates})
            self.assertEqual(p["edges"]["E104"], {"status": "REQUIRED_SELECTED", "predicate_status": "TRUE",
                                                  "gates": ["V-01"]})
            for key in ("cmk_registry_base", "access_registry_base", "s3_registry"):
                self.assertEqual(p["predicates"][key]["status"], "FALSE")
            self.assertEqual(p["selected_phases"],
                             ["technology-selection:resolved", "registry:selection-bound", "registry:base"])
        with self.subTest(case_id="HOF-05.inactive_non_null.bundle"):
            fx, reader = self.n07_h05_fx("stale")
            b = fx.binder().bind_handoff_bundle(expected_scope=dict(N07_SCOPE), root_phases=N07_H05_PHASES,
                                                observation=n07_bundle_h05(), now=N07_STAMP)
            self.assertEqual((b["status"], b["activation_permitted"]), ("BUNDLE_BOUND_OFFLINE", False))
            self.assertEqual((b["consumer_commit"], b["consumer_tree"]), (N07_C, N07_T))
            self.assertEqual(b["root_phases"], {"registry": ["registry:selection-bound", "registry:base"]})
            self.assertEqual(sorted(b["edges"]), ["E023", "E024", "E078", "E104"])
            self.assertEqual(b["edges"]["E023"], {"status": "NOT_SELECTED", "interface_version": 1,
                                                  "interface_id": "key-ref", "producer": "kms:base",
                                                  "consumer": "registry:base"})
            self.assertEqual(b["edges"]["E024"], {"status": "NOT_SELECTED", "interface_version": 1,
                                                  "interface_id": "identity-ref", "producer": "access:base",
                                                  "consumer": "registry:base"})
            self.assertEqual(b["edges"]["E078"], {"status": "NOT_SELECTED", "interface_version": 1,
                                                  "interface_id": "backend-ref", "producer": "tfstate:bootstrap",
                                                  "consumer": "registry:base"})
            e104 = b["edges"]["E104"]
            self.assertEqual((e104["status"], e104["consumer"], e104["input_name"], e104["approval_ref"]),
                             ("READY_OFFLINE", {"root": "registry", "phase": "registry:selection-bound"},
                              "technology_selection_reference", "AP-SEL-104"))
            self.assertEqual(b["projections"], {"E104": {"technology_selection_reference": N07_G}})
            self.assertEqual(b["reserved_refs"], ["AP-PRF-N07R", "AP-SEL-104", "EV-PRF-N07R", "EV-SEL-104"])
            self.assertEqual(b["blockers"], ["B10_OPERATION_AUTHORIZATION_PENDING", "B10_PROFILE_ACTIVATION_PENDING",
                                             "M2A_PENDING", "Q3_ACTIVATION_PENDING"])
        with self.subTest(case_id="HOF-05.inactive_non_null"):
            fx, reader = self.n07_h05_fx("stale")
            roots = fx.H._operation_roots(N07_H05_REQ)
            self.assertEqual(sorted(roots), ["access", "kms", "registry", "technology-selection", "tfstate"])
            before = fx.snapshot_tree()
            self.assertSandboxRejected(fx, "dependent_preparation_blocked", fx.H.prepare_dependent_handoff,
                                       root_phases=N07_H05_PHASES, expected_scope=dict(N07_SCOPE),
                                       read_observation=reader)
            self.assertEqual(reader.calls, [N07_H05_REQ])
            self.assertSandboxRejected(fx, "dependent_stale_assignment", fx.H._dependent_prepare,
                                       N07_H05_REQ, dict(N07_SCOPE), reader, roots)
            self.assertEqual(len(reader.calls), 2)
            self.assertEqual(fx.snapshot_tree(), before)
            self.assertEqual((fx.roots["registry"] / N07_LOCAL).read_bytes(), n07_h05_local(fx, "stale"))
            self.assertEqual(fx.ledger_names(), [])
            self.assertNoOperationFiles(fx)
        for variant in ("null", "absent"):
            with self.subTest(case_id="HOF-05.inactive_non_null.control_" + variant):
                fx, reader = self.n07_h05_fx(variant)
                before = fx.snapshot_tree()
                plan = fx.H.prepare_dependent_handoff(root_phases=N07_H05_PHASES, expected_scope=dict(N07_SCOPE),
                                                      read_observation=reader)
                self.assertEqual(plan.summary, {"status": "STAGED_OFFLINE",
                                                "targets": [{"root": "registry", "edges": ["E104"]}],
                                                "activation_permitted": False})
                self.assertEqual(reader.calls, [N07_H05_REQ])
                with self.assertRaises(TypeError) as caught:
                    pickle.dumps(plan)
                self.assertEqual(str(caught.exception), "private_selection_plan")
                self.assertEqual(fx.snapshot_tree(), before)
                self.assertEqual(fx.ledger_names(), [])
                self.assertNoOperationFiles(fx)
        with self.subTest(case_id="HOF-05.inactive_non_null.materialize"):
            fx, reader = self.n07_h05_fx("stale")
            authority = N07Authority()            # empty table: a call would be a KeyError, never an issue
            X = fx.host(reader, authority)
            fx.port.log.clear()
            before = fx.snapshot_tree()
            self.assertSandboxRejected(fx, "dependent_materialization_blocked", fx.H.materialize_dependent_handoff,
                                       root_phases=N07_H05_PHASES, expected_scope=dict(N07_SCOPE),
                                       read_observation=X.read_observation,
                                       consume_authorization=X.consume_authorization, operation_id="op-n07-h05-001",
                                       trusted_host=X)
            self.assertEqual(len(reader.calls), 1)
            self.assertEqual(authority.calls, 0)
            self.assertEqual(fx.ledger_names(), [])
            rests = [rest for _, rest in fx.port.log]
            for r in ("access", "kms", "registry", "technology-selection", "tfstate"):
                self.assertIn(("check-ignore", "-q", "--", f"infra/services/dev/ca-central-1/{r}/dev-local.guard.tfplan"),
                              rests)
            self.assertNoOperationFiles(fx)
            self.assertEqual(fx.snapshot_tree(), before)

    def test_hof_06(self):
        """Current value null, proposed non-null; each variant changes exactly one point."""
        self.require_n07_platform()
        g2 = copy.deepcopy(N07_G)
        g2["selection"]["and"]["trivy"] = False

        def put(*path_and_value):
            *path, value = path_and_value

            def mutate(o):
                node = o
                for key in path[:-1]:
                    node = node[key]
                node[path[-1]] = value
                return o
            return mutate

        def inventory_extra(fx):
            root = fx.roots["network"]
            return n07_canon({"local.auto.tfvars": n07_sha(fx.pre["network"]),
                              "terraform.tfvars": n07_sha((root / "terraform.tfvars").read_bytes()),
                              "z.auto.tfvars": "0" * 64})
        s_cases = (
            ("effective_proposed", lambda fx: put("target_inputs", "network", "effective_reference",
                                                  copy.deepcopy(N07_G)), "effective_reference", False),
            ("scope", lambda fx: put("target_inputs", "network", "scope",
                                     dict(N07_SCOPE, account_id="135792468024")), "target_inputs", False),
            ("commit", lambda fx: put("consumer_commit", "1" * 40), "source_changed", False),
            ("tree", lambda fx: put("consumer_tree", "2" * 40), "source_changed", False),
            ("state_serial", lambda fx: put("envelopes", "E104", n07_json(n07_envelope(
                "registry", state=dict(N07_STATE, serial=8)))), "state-identity-changed", True),
            ("selection", lambda fx: put("producer_snapshot_bytes", n07_json({"selection_reference_candidate": g2})),
             "producer-output-identity", True),
            ("inventory", lambda fx: put("target_inputs", "network", "input_inventory_sha256", inventory_extra(fx)),
             "target_inputs", False),
        )
        for case, build, reason, binding in s_cases:
            with self.subTest(case_id="HOF-06.S." + case):
                fx = self.n07()
                reader = N07SelectionReader(fx)
                reader.mutate = build(fx)
                before = fx.snapshot_tree()
                self.assertSandboxRejected(fx, "selection_preparation_blocked", self.s_prepare, fx, reader)
                if binding:
                    self.pin_s_binding(fx, reason, reader)
                else:
                    self.pin_s(fx, reason, reader)
                self.assertUntouched(fx, before)
        d_cases = (
            ("effective_values", put("target_inputs", "artifactory", "effective_values",
                                     {N07_REF: {"present": True, "value": copy.deepcopy(N07_G)}}), "dependent_preimage"),
            ("proposed_values", put("target_inputs", "artifactory", "proposed_values",
                                    {N07_REF: {"present": True, "value": g2}}), "dependent_proposed"),
            ("profile", put("bundle_observation", "roots", "artifactory", "profile_observation", "profile_bytes",
                            n07_json(dict(N07_PROFILE, profile_id="UNIT-N07B"))), "dependent_bundle"),
        )
        for case, mutate, reason in d_cases:
            with self.subTest(case_id="HOF-06.D." + case):
                fx = self.n07()
                dreader = N07DependentReader(fx)
                dreader.mutate = mutate
                before = fx.snapshot_tree()
                self.assertSandboxRejected(fx, "dependent_preparation_blocked", self.d_prepare, fx, dreader)
                self.pin_d(fx, reason, dreader)
                self.assertUntouched(fx, before)

    def test_hof_07(self):
        """Target visibility and strict read; the positive is HOF-01.S.summary."""
        self.require_n07_platform()
        rel = N07_SERVICES + "network/local.auto.tfvars"

        def mode_0644(fx, local):
            os.chmod(local, 0o644)

        def hardlink(fx, local):
            os.link(local, fx.repo.parent / "hl")

        def symlink(fx, local):
            other = self.n07_put(fx.repo.parent / "elsewhere.tfvars", local.read_bytes())
            local.unlink()
            local.symlink_to(other)

        def setuid_bit(fx, local):
            os.chmod(local, 0o4600)

        def baseline_drift(fx, local):
            with open(local.parent / "terraform.tfvars", "ab") as stream:
                stream.write(b"# drift\n")

        def extra_override(fx, local):
            self.n07_put(local.parent / "z.auto.tfvars", b'fixture_extra = "x"\n')

        def feature_scope(fx, local):
            raw = b'project = "unitpf"\n'
            self.n07_put(local.parent / "features.auto.tfvars", raw)
            fx.port.tracked.add(N07_SERVICES + "network/features.auto.tfvars")
            fx.port.blobs[N07_SERVICES + "network/features.auto.tfvars"] = raw

        def local_tracked(fx, local):
            fx.port.tracked.add(rel)

        def local_not_ignored(fx, local):
            fx.port.not_ignored.add(rel)
        cases = (("mode_0644", mode_0644, "selection_permissions"), ("hardlink", hardlink, "selection_permissions"),
                 ("symlink", symlink, "unsafe_input"), ("setuid_bit", setuid_bit, "assignment_owner"),
                 ("baseline_drift", baseline_drift, "baseline_changed"),
                 ("extra_override", extra_override, "selection_input_inventory"),
                 ("feature_scope", feature_scope, "feature_scope"), ("local_tracked", local_tracked, "local_visibility"),
                 ("local_not_ignored", local_not_ignored, "local_visibility"))
        for case, change, reason in cases:
            with self.subTest(case_id="HOF-07." + case):
                fx = self.n07()
                change(fx, fx.roots["network"] / N07_LOCAL)
                reader = N07SelectionReader(fx)
                before = fx.snapshot_tree()
                self.assertSandboxRejected(fx, "selection_preparation_blocked", self.s_prepare, fx, reader)
                self.pin_s(fx, reason, reader)
                self.assertUntouched(fx, before)

    def test_hof_08(self):
        """Host capability negatives, the public host=None refusal (R-4) with its control, and the positive."""
        def reader(*args, **kwargs):
            calls.append("read")

        def consumer(*args, **kwargs):
            calls.append("consume")

        calls = []
        base = self.private_base()
        fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        with self.subTest(case_id="HOF-08.same_callback"):
            self.assertRejected("host_capabilities", H.TrustedHandoffHost, read_observation=reader,
                                read_approval=reader, directory_fd=fd, directory_path=str(base))
        with self.subTest(case_id="HOF-08.not_callable"):
            self.assertRejected("host_capabilities", H.TrustedHandoffHost, read_observation=reader,
                                read_approval=None, directory_fd=fd, directory_path=str(base))
        with self.subTest(case_id="HOF-08.tmp_location"):
            self.assertRejected("host_location", H.TrustedHandoffHost, read_observation=reader,
                                read_approval=consumer, directory_fd=fd, directory_path="/tmp/orion-ledger")
        with self.subTest(case_id="HOF-08.repository_location"):
            self.assertRejected("host_location", H.TrustedHandoffHost, read_observation=reader,
                                read_approval=consumer, directory_fd=fd,
                                directory_path=str(P.REPOSITORY / "scripts"))
        self.require_n07_platform()
        with self.subTest(case_id="HOF-08.public_host_none"):
            # Every check before H:1153 passes (part 6 section 2.2); the refusal is shown by side effects.
            fx = self.n07()
            sreader, authority = N07SelectionReader(fx), N07Authority()
            X = fx.host(sreader, authority)
            before = fx.snapshot_tree()
            fx.port.log.clear()
            self.assertSandboxRejected(fx, "selection_materialization_blocked", fx.H.materialize_selection_handoff,
                                       root_ids=["network", "registry"], expected_scope=dict(N07_SCOPE),
                                       read_observation=X.read_observation,
                                       consume_authorization=X.consume_authorization,
                                       operation_id="op-n07-hof08-none", trusted_host=None)
            self.assertEqual(fx.port.log, [(str(fx.roots[n]), ("rev-parse", "--show-toplevel"))
                                           for n in ("network", "registry", "technology-selection")])
            self.assertEqual(sreader.calls, [])
            self.assertEqual(authority.calls, 0)
            self.assertEqual(fx.ledger_names(), [])
            self.assertNoOperationFiles(fx)
            self.assertEqual(fx.snapshot_tree(), before)
        with self.subTest(case_id="HOF-08.public_host_control"):
            fx = self.n07()
            sreader, authority = N07SelectionReader(fx), N07Authority()
            X = fx.host(sreader, authority)

            def sentinel():
                raise RuntimeError("n07-sentinel")
            sreader.hooks[1] = sentinel
            fx.port.log.clear()
            self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X,
                                       "op-n07-hof08-none")
            self.assertEqual(sreader.calls, [("network", "registry")])
            rests = [rest for _, rest in fx.port.log]
            for r in ("network", "registry", "technology-selection"):
                self.assertIn(("check-ignore", "-q", "--", f"infra/services/dev/ca-central-1/{r}/dev-local.guard.tfplan"),
                              rests)
            self.assertNoOperationFiles(fx)
            self.assertEqual(fx.ledger_names(), [])
            self.assertEqual(authority.calls, 0)
        with self.subTest(case_id="HOF-08.positive"):
            self.n07_s_positive(self.n07())
        for case in ("other_instance_reader", "plain_callable"):
            with self.subTest(case_id="HOF-08." + case):
                fx = self.n07()
                sreader, authority = N07SelectionReader(fx), N07Authority()
                X = fx.host(sreader, authority)
                if case == "other_instance_reader":
                    foreign = fx.host(N07SelectionReader(fx), N07Authority()).read_observation
                else:
                    def foreign(request):
                        return sreader(request)
                before = fx.snapshot_tree()
                self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X,
                                           "op-n07-s-001", reader=foreign)
                with contextlib.ExitStack() as st:
                    self.assertSandboxRejected(fx, "host_callback", X._begin, st, foreign, X.consume_authorization)
                self.assertEqual(sreader.calls, [])
                self.assertUntouched(fx, before)
        self.assertEqual(calls, [])

    def test_hof_09(self):
        """One authority difference per variant; the public result is always selection_materialization_blocked."""
        self.require_n07_platform()
        cases = (
            ("subject", "AP-N07-09-SUB", lambda subj: {"subject_doc": dict(subj, operation_id="op-other")}),
            ("anchor", "AP-N07-09-ANC", lambda subj: {"anchor": "0" * 64}),
            ("reserved_id", "AP-SEL-099", lambda subj: {}),
            ("future_issued", "AP-N07-09-FUT", lambda subj: {"issued": "2026-12-01T12:11:00Z"}),
            ("now_eq_expiry", "AP-N07-09-EXP", lambda subj: {"issued": "2026-12-01T12:00:00Z",
                                                             "expires": "2026-12-01T12:10:00Z"}),
            ("ttl_0", "AP-N07-09-TT0", lambda subj: {"issued": "2026-12-01T12:10:00Z",
                                                     "expires": "2026-12-01T12:10:00Z"}),
            ("ttl_901", "AP-N07-09-T901", lambda subj: {"issued": "2026-12-01T12:05:00Z",
                                                        "expires": "2026-12-01T12:20:01Z"}),
            ("context_31min", "AP-N07-09-CTX", lambda subj: {}),
            ("revoked", "AP-N07-09-RVK", lambda subj: {"status": "REVOKED"}),
            ("extra_issuer", "AP-N07-09-ISS", lambda subj: {"extra": {"issuer": "fixture-issuer"}}),
            ("revoked_after_claim", "AP-N07-09-REV", lambda subj: {}),
        )
        for number, (case, approval_id, options) in enumerate(cases, start=1):
            with self.subTest(case_id="HOF-09." + case):
                fx = self.n07()
                if case == "context_31min":
                    fx.ctx, fx.ctx_digest = n07_context(retrieved_at="2026-12-01T11:39:00Z")
                sreader, authority = N07SelectionReader(fx), N07Authority()
                X = fx.host(sreader, authority)
                op = f"op-n07-09-{number}"
                subj = n07_subject_s(fx, op)
                raw = authority.prebuilt(subj, approval_id, **options(subj))
                if case == "revoked_after_claim":
                    raw_r = n07_json(dict(json.loads(raw), status="REVOKED"))
                    authority.override = (4, (raw_r, n07_sha(raw_r)))
                before = fx.snapshot_tree()
                self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X, op)
                self.assertEqual(fx.snapshot_tree(), before)
                self.assertNoOperationFiles(fx)
                if case == "revoked_after_claim":
                    self.assertClaimed(fx, approval_id, op, subj, raw)
                    self.assertEqual(len(sreader.calls), 1)
                    for name in ("network", "registry"):
                        self.assertEqual((fx.roots[name] / N07_LOCAL).read_bytes(), fx.pre[name])
                else:
                    self.assertEqual(fx.ledger_names(), [])

    def test_hof_10(self):
        """Sequential reuse refusal through the public prepare and the real host _consume_plan."""
        self.require_n07_platform()
        fx = self.n07()
        sreader, authority = N07SelectionReader(fx), N07Authority()
        X = fx.host(sreader, authority)
        before = fx.snapshot_tree()

        def build(op, approval_id):
            authority.table.clear()
            return authority.prebuilt(n07_subject_s(fx, op), approval_id)
        with self.subTest(case_id="HOF-10.attempt_1"):
            raw_1 = build("op-X", "AP-N07-10-A")
            self.assertEqual(self.n07_attempt(fx, X, "op-X"), N07_WINDOW)
        for number, op, approval_id in ((2, "op-Y", "AP-N07-10-A"), (3, "op-X", "AP-N07-10-B"),
                                        (4, "op-X", "AP-N07-10-A")):
            with self.subTest(case_id=f"HOF-10.attempt_{number}"):
                build(op, approval_id)
                self.assertSandboxRejected(fx, "journal_refused", self.n07_attempt, fx, X, op)
        self.assertClaimed(fx, "AP-N07-10-A", "op-X", n07_subject_s(fx, "op-X"), raw_1)
        self.assertEqual(fx.snapshot_tree(), before)

    def test_hof_11(self):
        """Two hosts on one ledger claim concurrently: exactly one wins (same-host flock / O_EXCL only)."""
        self.require_n07_platform()
        fx = self.n07()
        auth = N07Authority()
        X1 = fx.host(N07SelectionReader(fx), auth)
        X2 = fx.host(N07SelectionReader(fx), auth)
        subject = n07_subject_s(fx, "op-n07-11")
        raw = auth.prebuilt(subject, "AP-N07-11")
        before = fx.snapshot_tree()
        with contextlib.ExitStack() as s1, contextlib.ExitStack() as s2:
            plans = []
            for host, st in ((X1, s1), (X2, s2)):
                host._begin(st, host.read_observation, host.consume_authorization)
                plans.append(fx.H.prepare_selection_handoff(root_ids=["network", "registry"],
                                                            expected_scope=dict(N07_SCOPE),
                                                            read_observation=host.read_observation))
            barrier = threading.Barrier(2)
            results = {}

            def work(key, host, plan):
                barrier.wait(timeout=5)
                try:
                    results[key] = ("ok", host._consume_plan(plan, "op-n07-11"))
                except BaseException as exc:
                    results[key] = ("err", type(exc), str(exc))
            threads = [threading.Thread(target=work, args=(k, h, p))
                       for k, h, p in (("a", X1, plans[0]), ("b", X2, plans[1]))]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=10)
            self.assertFalse(any(t.is_alive() for t in threads))
        self.assertEqual(sorted(v[0] for v in results.values()), ["err", "ok"])
        for value in results.values():
            if value[0] == "ok":
                self.assertEqual(value[1], N07_WINDOW)
            else:
                self.assertEqual(value[1:], (fx.P.Rejected, "journal_refused"))
        self.assertClaimed(fx, "AP-N07-11", "op-n07-11", subject, raw)
        ap, op = (fx.ledger / n for n in fx.claim_names("AP-N07-11", "op-n07-11"))
        self.assertNotEqual(ap.stat().st_ino, op.stat().st_ino)
        self.assertEqual(fx.snapshot_tree(), before)

    def test_hof_12(self):
        """Journal durability order and single-point fault injection (no retry, no recovery)."""
        self.require_n07_platform()
        op = "op-n07-12"

        def setup():
            fx = self.n07()
            sreader, authority = N07SelectionReader(fx), N07Authority()
            X = fx.host(sreader, authority)
            subj = n07_subject_s(fx, op)
            raw = authority.prebuilt(subj, "AP-N07-12")
            return fx, X, subj, raw

        def records_match(fx, subj, raw):
            names = fx.claim_names("AP-N07-12", op)
            self.assertEqual(fx.ledger_names(), sorted(["journal.lock", *names]))
            for n in names:
                self.assertEqual((fx.ledger / n).read_bytes(), fx.expected_record("AP-N07-12", op, subj, raw))
        with self.subTest(case_id="HOF-12.order"):
            fx, X, subj, raw = setup()
            spy, fsync_log, fault = self.fsync_spy()
            with mock.patch.object(os, "fsync", spy):
                self.assertEqual(self.n07_attempt(fx, X, op), N07_WINDOW)
            ap, opn = fx.claim_names("AP-N07-12", op)
            self.assertEqual(fsync_log, [str(fx.ledger / ap), str(fx.ledger / opn), str(fx.ledger)])
            self.assertClaimed(fx, "AP-N07-12", op, subj, raw)
        with self.subTest(case_id="HOF-12.lock_mode"):
            fx, X, subj, raw = setup()
            self.n07_put(fx.ledger / "journal.lock", b"", 0o644)
            self.assertSandboxRejected(fx, "journal_refused", self.n07_attempt, fx, X, op)
            self.assertEqual(fx.ledger_names(), ["journal.lock"])
        with self.subTest(case_id="HOF-12.dir_fsync_fault"):
            fx, X, subj, raw = setup()
            before = fx.snapshot_tree()
            spy, fsync_log, fault = self.fsync_spy()
            fault["match"] = lambda fd, t: t == str(fx.ledger)
            with mock.patch.object(os, "fsync", spy):
                self.assertSandboxRejected(fx, "journal_ambiguous", self.n07_attempt, fx, X, op)
            records_match(fx, subj, raw)
            self.assertEqual(fx.snapshot_tree(), before)
        with self.subTest(case_id="HOF-12.op_fsync_fault"):
            fx, X, subj, raw = setup()
            spy, fsync_log, fault = self.fsync_spy()
            fault["match"] = lambda fd, t: t.endswith("/op-" + n07_sha(b"op-n07-12"))
            with mock.patch.object(os, "fsync", spy):
                self.assertSandboxRejected(fx, "journal_ambiguous", self.n07_attempt, fx, X, op)
            records_match(fx, subj, raw)
        with self.subTest(case_id="HOF-12.public_dir_fault"):
            fx, X, subj, raw = setup()
            spy, fsync_log, fault = self.fsync_spy()
            fault["match"] = lambda fd, t: t == str(fx.ledger)
            with mock.patch.object(os, "fsync", spy):
                self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X, op)
            records_match(fx, subj, raw)
            for name in ("network", "registry"):
                self.assertEqual((fx.roots[name] / N07_LOCAL).read_bytes(), fx.pre[name])
            self.assertNoOperationFiles(fx)

    def test_hof_13(self):
        """The effective input changes after the claim and before the first CAS."""
        self.require_n07_platform()
        with self.subTest(case_id="HOF-13.S.positive"):
            self.n07_s_positive(self.n07())
        with self.subTest(case_id="HOF-13.S.changed"):
            fx = self.n07()
            sreader, authority = N07SelectionReader(fx), N07Authority()
            X = fx.host(sreader, authority)
            subj = n07_subject_s(fx, "op-n07-s-001")
            raw = authority.prebuilt(subj, "AP-N07-S-001")
            sreader.hooks[2] = lambda: fx.append_local("network", b"# other actor\n")
            self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X, "op-n07-s-001")
            network = (fx.roots["network"] / N07_LOCAL).read_bytes()
            self.assertEqual(network, fx.pre["network"] + b"# other actor\n")
            self.assertNotIn(N07_REF.encode(), network)
            self.assertEqual((fx.roots["registry"] / N07_LOCAL).read_bytes(), fx.pre["registry"])
            self.assertNoOperationFiles(fx)
            self.assertClaimed(fx, "AP-N07-S-001", "op-n07-s-001", subj, raw)
        with self.subTest(case_id="HOF-13.D.changed"):
            fx = self.n07()
            dreader, authority = N07DependentReader(fx), N07Authority()
            X = fx.host(dreader, authority)
            subj = n07_subject_d(fx, "op-n07-d-001")
            raw = authority.prebuilt(subj, "AP-N07-D-001")
            dreader.hooks[2] = lambda: fx.append_local("artifactory", b"# other actor\n")
            self.assertSandboxRejected(fx, "dependent_materialization_blocked", self.d_call, fx, X, "op-n07-d-001")
            self.assertEqual((fx.roots["artifactory"] / N07_LOCAL).read_bytes(),
                             fx.pre["artifactory"] + b"# other actor\n")
            self.assertNoOperationFiles(fx)
            self.assertClaimed(fx, "AP-N07-D-001", "op-n07-d-001", subj, raw)

    def test_hof_14(self):
        """The second of two roots becomes indeterminate; the result is a dict, never a rollback or replay."""
        self.require_n07_platform()

        def setup():
            fx = self.n07()
            sreader, authority = N07SelectionReader(fx), N07Authority()
            X = fx.host(sreader, authority)
            subj = n07_subject_s(fx, "op-n07-s-001")
            raw = authority.prebuilt(subj, "AP-N07-S-001")
            return fx, sreader, X, subj, raw

        def boom():
            raise RuntimeError("n07")
        network = {"root": "network", "edge_id": "E099"}
        registry = {"root": "registry", "edge_id": "E104"}
        with self.subTest(case_id="HOF-14.second_dir_fsync"):
            fx, sreader, X, subj, raw = setup()
            spy, fsync_log, fault = self.fsync_spy()
            fault["match"] = lambda fd, t: stat.S_ISDIR(os.fstat(fd).st_mode) and os.path.samestat(
                os.fstat(fd), os.stat(fx.roots["registry"]))
            with mock.patch.object(os, "fsync", spy):
                result = self.s_call(fx, X, "op-n07-s-001")
            self.assertEqual(result, {"status": "BLOCKED_PARTIAL", "completed": [network], "ambiguous": [registry],
                                      "activation_permitted": False})
            self.assertEqual((fx.roots["network"] / N07_LOCAL).read_bytes(), fx.post["network"])
            self.assertEqual(os.listdir(fx.roots["technology-selection"]), [])
            self.assertClaimed(fx, "AP-N07-S-001", "op-n07-s-001", subj, raw)
            self.assertNoOperationFiles(fx)
        with self.subTest(case_id="HOF-14.rebind_before_second"):
            fx, sreader, X, subj, raw = setup()
            sreader.hooks[3] = boom
            result = self.s_call(fx, X, "op-n07-s-001")
            self.assertEqual((result["status"], result["completed"], result["ambiguous"]),
                             ("BLOCKED_PARTIAL", [network], []))
            self.assertEqual((fx.roots["network"] / N07_LOCAL).read_bytes(), fx.post["network"])
            self.assertNoOperationFiles(fx)
        with self.subTest(case_id="HOF-14.final_rebind"):
            fx, sreader, X, subj, raw = setup()
            sreader.hooks[4] = boom
            result = self.s_call(fx, X, "op-n07-s-001")
            self.assertEqual((result["status"], result["completed"], result["ambiguous"]),
                             ("BLOCKED_PARTIAL", [network, registry], []))
            for name in ("network", "registry"):
                self.assertEqual((fx.roots[name] / N07_LOCAL).read_bytes(), fx.post[name])
            self.assertNoOperationFiles(fx)

    def test_hof_15(self):
        """R:87-162 operation marker: a foreign marker or plan is never touched."""
        self.require_n07_platform()
        for case, name, raw in (("foreign_marker", "dev-local.guard.tfplan", b"foreign\n"),
                                ("existing_plan", "dev-local.tfplan", b"plan\n")):
            with self.subTest(case_id="HOF-15." + case):
                fx = self.n07()
                sreader, authority = N07SelectionReader(fx), N07Authority()
                X = fx.host(sreader, authority)
                path = self.n07_put(fx.roots["network"] / name, raw)
                ino = path.stat().st_ino
                self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X,
                                           "op-n07-s-001")
                self.assertEqual(sreader.calls, [])
                self.assertEqual(fx.ledger_names(), [])
                self.assertEqual((path.read_bytes(), path.stat().st_ino), (raw, ino))
                for other, root in fx.roots.items():
                    if other != "network":
                        self.assertNotIn("dev-local.guard.tfplan", os.listdir(root))
        with self.subTest(case_id="HOF-15.marker_replaced"):
            fx = self.n07()
            sreader, authority = N07SelectionReader(fx), N07Authority()
            X = fx.host(sreader, authority)
            m = fx.roots["network"] / "dev-local.guard.tfplan"
            sreader.hooks[1] = lambda: (os.unlink(m), m.write_bytes(b"replaced\n"), os.chmod(m, 0o600))
            self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X, "op-n07-s-001")
            self.assertEqual(len(sreader.calls), 1)
            self.assertEqual(fx.ledger_names(), [])
            self.assertEqual(m.read_bytes(), b"replaced\n")
            for other in ("registry", "technology-selection"):
                self.assertNotIn("dev-local.guard.tfplan", os.listdir(fx.roots[other]))

    def test_hof_16(self):
        """Complete inventory and mutual identity of references."""
        self.require_n07_platform()

        def drop(*path):
            def mutate(o):
                node = o
                for key in path[:-1]:
                    node = node[key]
                del node[path[-1]]
                return o
            return mutate
        for case, mutate, reason in (("missing_target", drop("target_inputs", "registry"), "observation_inventory"),
                                     ("missing_field", drop("consumer_tree"), "observation_fields")):
            with self.subTest(case_id="HOF-16.S." + case):
                fx = self.n07()
                sreader = N07SelectionReader(fx)
                sreader.mutate = mutate
                before = fx.snapshot_tree()
                self.assertSandboxRejected(fx, "selection_preparation_blocked", self.s_prepare, fx, sreader)
                self.pin_s(fx, reason, sreader)
                self.assertUntouched(fx, before)
        for case, approval_id in (("reserved_approval_ref", "AP-SEL-099"), ("evidence_ref_as_approval", "EV-SEL-099")):
            with self.subTest(case_id="HOF-16.S." + case):
                fx = self.n07()
                sreader, authority = N07SelectionReader(fx), N07Authority()
                X = fx.host(sreader, authority)
                authority.prebuilt(n07_subject_s(fx, "op-n07-s-001"), approval_id)
                self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X,
                                           "op-n07-s-001")
                self.assertEqual(fx.ledger_names(), [])
        with self.subTest(case_id="HOF-16.D.bundle_reserved"):
            fx = self.n07()
            dreader, authority = N07DependentReader(fx), N07Authority()
            X = fx.host(dreader, authority)
            authority.prebuilt(n07_subject_d(fx, "op-n07-d-001"), "AP-PRF-N07")
            self.assertSandboxRejected(fx, "dependent_materialization_blocked", self.d_call, fx, X, "op-n07-d-001")
            self.assertEqual(fx.ledger_names(), [])
        with self.subTest(case_id="HOF-16.output_clean"):
            fx = self.n07()
            summary = self.s_prepare(fx, N07SelectionReader(fx)).summary
            values = (self.n07_s_positive(self.n07()), self.n07_d_positive(self.n07()), summary)
            for value in values:
                self.assertNotIn("EV-", json.dumps(value))

    def test_hof_17(self):
        """Negative part (preflight legacy guards). The public legacy network path is test_hof_17_network_public."""
        cases = {
            "selection_null": ("network", {"terraform.tfvars": "technology_selection_reference = null\n"}, None),
            "selection_object": ("network", {"terraform.tfvars":
                                             'technology_selection_reference = {"interface_version": 1}\n'},
                                 "legacy_selection_not_authorized"),
            "selection_json": ("platform", {"terraform.tfvars.json":
                                            '{"technology_selection_reference": {"interface_version": 1}}'},
                               "legacy_selection_not_authorized"),
            "selection_duplicate": ("registry", {"terraform.tfvars": "technology_selection_reference = null\n",
                                                 "z.auto.tfvars": "technology_selection_reference = null\n"},
                                    "legacy_selection_not_authorized"),
        }
        for case, (root_name, files, expected) in cases.items():
            with self.subTest(case_id="HOF-17." + case):
                root = self.temporary()
                for name, text in files.items():
                    self.write(root / name, text, 0o644)
                before = {name: (root / name).read_bytes() for name in files}
                if expected is None:
                    self.assertIsNone(P.require_legacy_selection_absent(root_name, root, {}))
                else:
                    self.assertRejected(expected, P.require_legacy_selection_absent, root_name, root, {})
                self.assertEqual({name: (root / name).read_bytes() for name in files}, before)
        dependent = {
            "dependency_null": ('registry_key_ref = null\n', None),
            "dependency_value": ('registry_key_ref = "orion-dev-kms-registry"\n', "legacy_dependency_not_authorized"),
        }
        for case, (text, expected) in dependent.items():
            with self.subTest(case_id="HOF-17." + case):
                root = self.temporary()
                self.write(root / "terraform.tfvars", text, 0o644)
                if expected is None:
                    self.assertIsNone(P.require_legacy_dependent_absent("registry", root, {}))
                else:
                    self.assertRejected(expected, P.require_legacy_dependent_absent, "registry", root, {})
        with self.subTest(case_id="HOF-17.environment_override"):
            root = self.temporary()
            self.write(root / "terraform.tfvars", "technology_selection_reference = null\n", 0o644)
            self.assertRejected("terraform_environment_override:AWS_PROFILE", P.require_legacy_selection_absent,
                                "network", root, {"AWS_PROFILE": "operator"})

    # -- HOF-17 public legacy network path (PC-4) -----------------------------------------------
    def n17(self, *, locals_=None, tracked=None, output=None, code=0):
        """N07 sandbox plus the platform and developer-access legacy roots.

        locals_ / tracked replace one root's local.auto.tfvars / terraform.tfvars bytes
        (False: no local file). Only `terraform -chdir=<network> output -json network`
        is answered, through the command port; every other CLI call stays a violation.
        """
        fx = self.n07()
        for name in N17_TARGETS:
            root = fx.repo / N07_SERVICES / name
            self.n07_tree(fx.repo, root)
            fx.roots[name] = root
            base = (tracked or {}).get(name, ("# " + name + " tracked baseline (fixture)\nfixture_label = \""
                                              + name + "\"\n").encode())
            self.n07_put(root / "terraform.tfvars", base)
            rel = N07_SERVICES + name + "/terraform.tfvars"
            fx.port.tracked.add(rel)
            fx.port.blobs[rel] = base
            raw = (locals_ or {}).get(name, N17_LOCALS[name])
            if raw is not False:
                self.n07_put(root / N07_LOCAL, raw)
        calls, value = [], N17_OUTPUT if output is None else output
        expected = ["terraform", "-chdir=" + str(fx.P.SERVICES / "network"), "output", "-json", "network"]

        def terraform(argv, kwargs):
            if argv != expected:
                return None
            calls.append(dict(kwargs["env"]))
            if code:
                return subprocess.CompletedProcess(argv, code, "", "Error: No outputs found")
            return subprocess.CompletedProcess(argv, 0, json.dumps(value), "")
        fx.port.terraform = terraform
        return fx, calls

    @staticmethod
    def n17_env(extra=None):
        return {"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "LANG": "C.UTF-8", **(extra or {})}

    @staticmethod
    def n17_call(fx, env, out):
        # The public signature used by the GUARD-01 callers (test_local_workflow HandoffTests).
        return fx.H.handoff_network("terraform", fx.P.SERVICES, env, out)

    @staticmethod
    def n17_locals(fx):
        return {name: (fx.roots[name] / N07_LOCAL).read_bytes() for name in N17_TARGETS}

    def test_hof_17_network_public(self):
        """HOF-17 positive and refusals through the public legacy handoff_network (PC-4).

        No trusted host, approval or journal takes part in the legacy network path: it keeps
        the workstation refusal, the guarded plan markers of network, platform and
        developer-access, the legacy selection / dependency guards before the read and before
        every write, the v1 scope and account checks of every target before any write, the
        unchanged-source check and the preimage CAS write.
        """
        with self.subTest(case_id="HOF-17.network_public_positive"):
            fx, calls = self.n17()
            pre = self.n17_locals(fx)
            network = {n: (fx.roots["network"] / n).read_bytes() for n in (N07_LOCAL, "terraform.tfvars")}
            messages = []
            self.assertEqual(self.n17_call(fx, self.n17_env(), messages.append), 0)
            self.assertEqual(messages, ["Wrote network_reference for platform",
                                        "Wrote network_reference for developer-access"])
            self.assertEqual(self.n17_locals(fx), {name: pre[name] + N17_RENDER for name in N17_TARGETS})
            for name in N17_TARGETS:
                info = (fx.roots[name] / N07_LOCAL).lstat()
                self.assertEqual((stat.S_IMODE(info.st_mode), info.st_nlink, info.st_uid), (0o600, 1, os.getuid()))
            self.assertEqual({n: (fx.roots["network"] / n).read_bytes() for n in (N07_LOCAL, "terraform.tfvars")},
                             network)
            self.assertEqual(calls, [{"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "LANG": "C.UTF-8",
                                      "TF_INPUT": "false"}])
            self.assertEqual((fx.ledger_names(), sorted(os.listdir(fx.approvals))), ([], []))
            self.assertNoOperationFiles(fx)
        with self.subTest(case_id="HOF-17.network_cli_positive"):
            fx, calls = self.n17()
            pre = self.n17_locals(fx)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(fx.H.main(["network"]), 0)
            self.assertEqual(stdout.getvalue(), "Wrote network_reference for platform\n"
                                                "Wrote network_reference for developer-access\n")
            self.assertEqual(self.n17_locals(fx), {name: pre[name] + N17_RENDER for name in N17_TARGETS})
            self.assertEqual(len(calls), 1)
            self.assertEqual(fx.ledger_names(), [])
            self.assertNoOperationFiles(fx)
        workstation = {
            "ci": ({"CI": "true"}, "live_refused_in_ci"),
            "github_actions": ({"GITHUB_ACTIONS": "true"}, "live_refused_in_ci"),
            "cloud_session": ({"CLAUDE_CODE_REMOTE": "true"}, "live_refused_in_cloud_session"),
            "placeholder_credentials": ({"AWS_ACCESS_KEY_ID": "proxy-injected"},
                                        "live_refused_placeholder_credentials"),
            "endpoint_override": ({"AWS_ENDPOINT_URL": "http://127.0.0.1:4566"}, "live_refused_endpoint_override"),
        }
        for case, (extra, code) in workstation.items():
            with self.subTest(case_id="HOF-17.network_" + case):
                fx, calls = self.n17()
                before, log = fx.snapshot_tree(), list(fx.port.log)
                messages = []
                self.assertEqual(self.n17_call(fx, self.n17_env(extra), messages.append), 1)
                self.assertEqual(messages, ["Refused (" + code + "): " + N17_WORKSTATION])
                self.assertEqual((calls, fx.port.log), ([], log))      # refused before any Git or CLI read
                self.assertUntouched(fx, before)
        other = b'project = "unitpf"\naws_account_id = "135792468024"\n'
        refused = {
            "routing_mode": ({"output": dict(N17_OUTPUT, routing_mode="single")}, N17_SCOPE_REFUSED),
            "interface_version": ({"output": dict(N17_OUTPUT, interface_version=2)}, N17_SCOPE_REFUSED),
            "placeholder_account": ({"output": dict(N17_OUTPUT, scope=dict(N17_OUTPUT["scope"],
                                                                           account_id="123456789012"))},
                                    N17_SCOPE_REFUSED),
            "other_account": ({"locals_": {"developer-access": other}},
                              "Refused for developer-access: the network output belongs to another account than "
                              "aws_account_id"),
            "local_missing": ({"locals_": {"developer-access": False}},
                              "Refused for developer-access: local_tfvars_missing (copy local.auto.tfvars.example "
                              "first)"),
            "local_not_ignored": ({}, "Refused for platform: local_tfvars_not_ignored (copy local.auto.tfvars.example "
                                      "first)"),
        }
        for case, (kwargs, line) in refused.items():
            with self.subTest(case_id="HOF-17.network_" + case):
                fx, calls = self.n17(**kwargs)
                if case == "local_not_ignored":
                    fx.port.not_ignored.add(N07_SERVICES + "platform/" + N07_LOCAL)
                before = fx.snapshot_tree()
                messages = []
                self.assertEqual(self.n17_call(fx, self.n17_env(), messages.append), 1)
                self.assertEqual(messages, [line])      # every target is checked before any write
                self.assertEqual(len(calls), 1)
                self.assertUntouched(fx, before)
        blocked = {
            "selection_platform": ({"tracked": {"platform": N17_SELECTION}}, 0),
            "dependency_platform": ({"tracked": {"platform": b'database_egress_reference = "unitpf-dev-db"\n'}}, 0),
            "terraform_output_failed": ({"code": 1}, 1),
        }
        for case, (kwargs, reads) in blocked.items():
            with self.subTest(case_id="HOF-17.network_" + case):
                fx, calls = self.n17(**kwargs)
                before = fx.snapshot_tree()
                messages = []
                self.assertSandboxRejected(fx, "network_handoff_blocked", self.n17_call, fx, self.n17_env(),
                                           messages.append)
                self.assertEqual((messages, len(calls)), ([], reads))
                self.assertUntouched(fx, before)
        with self.subTest(case_id="HOF-17.network_guard_before_each_write"):
            fx, calls = self.n17()
            pre = self.n17_locals(fx)
            messages = []

            def out(line):
                # Test-side change through the public out callback: a non-null legacy selection
                # appears in platform after its write and before the developer-access write.
                messages.append(line)
                if line == "Wrote network_reference for platform":
                    self.n07_put(fx.roots["platform"] / "terraform.tfvars", N17_SELECTION)
            self.assertSandboxRejected(fx, "network_handoff_blocked", self.n17_call, fx, self.n17_env(), out)
            self.assertEqual(messages, ["Wrote network_reference for platform"])
            self.assertEqual(self.n17_locals(fx), {"platform": pre["platform"] + N17_RENDER,
                                                   "developer-access": pre["developer-access"]})
            self.assertEqual(len(calls), 1)
            self.assertEqual(fx.ledger_names(), [])
            self.assertNoOperationFiles(fx)

    def test_hof_18(self):
        services = self.temporary()
        for name in LEGACY:
            with self.subTest(case_id="HOF-18.legacy", root=name):
                self.assertEqual(P.root_directory(name, services), Path(services) / name)
        for name in INVENTORY_ONLY + ("kms", "data-warehouse"):
            with self.subTest(case_id="HOF-18.not_legacy", root=name):
                self.assertRejected("unknown_root:" + name, P.root_directory, name, services)
        self.assertEqual((P.LEGACY_IDS, P.INVENTORY_ONLY), (frozenset(LEGACY), frozenset(INVENTORY_ONLY)))
        with self.subTest(case_id="HOF-18.ci_marker"):
            lines = []
            confirm = mock.Mock(side_effect=AssertionError("confirm must not be called"))
            self.assertEqual(R.run("network", "plan", terraform="/nonexistent/terraform", aws="/nonexistent/aws",
                                   services=services, env={"GITHUB_ACTIONS": "true"}, confirm=confirm,
                                   out=lines.append), 1)
            self.assertEqual(lines, ["Refused (live_refused_in_ci): real AWS operations run only from the "
                                     "operator's workstation."])
            confirm.assert_not_called()
            self.assertEqual(list(services.iterdir()), [])


class FakeStateCli:
    """Terraform CLI boundary only: records argv and returns fixed stdout and exit code."""

    def __init__(self, stdout, code=0):
        self.stdout_bytes, self.code, self.calls = stdout, code, []

    def __call__(self, argv, **kwargs):
        self.calls.append((list(argv), kwargs["cwd"]))
        owner = self

        class Child:
            def __init__(self):
                self.stdout = owner.stream()

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def wait(self):
                return owner.code

            def kill(self):
                pass
        return Child()

    def stream(self):
        if isinstance(self.stdout_bytes, int):
            size = self.stdout_bytes

            class Large:
                def read(self, limit):
                    return b" " * min(limit, size)
            return Large()
        return io.BytesIO(self.stdout_bytes)


class StateGuard(N07Sandbox, Offline):
    """ST-01..06 (part 6 section 4 for ST-04..06).

    Held / not implemented: ST-01 serial upper bound; R.read_owner_approval refusal
    (approval_unreadable) is not constructed. ST-05 claims location-keyed same-host advisory
    locking only; ST-06 claims no persistent runtime single-use.
    """

    def root(self, backend=None, workspace=None, state=None, metadata=True):
        root = self.private_base() / "network"
        root.mkdir(mode=0o700)
        if backend is not None or workspace is not None:
            data = root / ".terraform"
            data.mkdir(mode=0o700)
            if workspace is not None:
                self.write(data / "environment", workspace)
            if metadata:
                config = dict(backend) if backend else {"path": None, "workspace_dir": None}
                self.write(data / "terraform.tfstate", json.dumps(
                    {"version": 3, "backend": {"type": "s3" if backend else "local", "config": config}}))
        if state is not None:
            self.write(root / "terraform.tfstate", state)
        return root

    def pull(self, root, backend, stdout, code=0):
        cli = FakeStateCli(stdout, code)
        with mock.patch("subprocess.Popen", cli):
            result = P.current_state(root, "/opt/fake/terraform", {}, backend)
        self.assertEqual(cli.calls, [(["/opt/fake/terraform", "state", "pull"], root)])
        return result

    def state(self, **fields):
        return json.dumps(dict({"version": 4, "lineage": LINEAGE, "serial": 7}, **fields)).encode()

    def test_st_01(self):
        with self.subTest(case_id="ST-01.local_present"):
            root = self.root(state=self.state().decode())
            self.assertEqual(self.pull(root, None, self.state()), ("PRESENT", LINEAGE, 7))
        with self.subTest(case_id="ST-01.s3_present"):
            root = self.root(backend=BACKEND)
            self.assertEqual(self.pull(root, BACKEND, self.state()), ("PRESENT", LINEAGE, 7))
        with self.subTest(case_id="ST-01.local_absent"):
            self.assertEqual(self.pull(self.root(), None, b""), ("ABSENT", None, None))
        failures = {
            "s3_empty": (lambda: self.root(backend=BACKEND), BACKEND, b"", 0),
            "local_existing_empty": (lambda: self.root(state=self.state().decode()), None, b"", 0),
            "nonzero_exit": (self.root, None, self.state(), 1),
            "duplicate_field": (self.root, None, b'{"lineage":"' + LINEAGE.encode() + b'","serial":7,"serial":8}', 0),
            "bool_serial": (self.root, None, self.state(serial=True), 0),
            "negative_serial": (self.root, None, self.state(serial=-1), 0),
            "float_serial": (self.root, None, b'{"lineage":"' + LINEAGE.encode() + b'","serial":7.5}', 0),
            "zero_lineage": (self.root, None, self.state(lineage="00000000-0000-0000-0000-000000000000"), 0),
            "noncanonical_lineage": (self.root, None, self.state(lineage=LINEAGE.upper()), 0),
            "oversized": (self.root, None, (64 << 20) + 1, 0),
        }
        for case, (make, backend, stdout, code) in failures.items():
            with self.subTest(case_id="ST-01." + case):
                root = make()
                self.assertRejected("state_readback_failed", self.pull, root, backend, stdout, code)

    def test_st_02(self):
        with self.subTest(case_id="ST-02.local_default"):
            root = self.root(workspace="default\n", backend={})
            result = P._initialized(root, None)
            self.assertEqual(len(result), 5)
            self.assertIsNotNone(result[1])
            self.assertIsNotNone(result[2])
            self.assertIsNone(result[4])
        with self.subTest(case_id="ST-02.s3_metadata"):
            root = self.root(backend=BACKEND, workspace="default")
            self.assertIsNotNone(P._initialized(root, BACKEND)[2])
        with self.subTest(case_id="ST-02.s3_key_changed"):
            root = self.root(backend=dict(BACKEND, key="orion/dev/ca-central-1/platform/terraform.tfstate"))
            self.assertRejected("backend_metadata_mismatch", P._initialized, root, BACKEND)
        with self.subTest(case_id="ST-02.s3_type_changed"):
            root = self.root(backend=dict(BACKEND, encrypt="true"))
            self.assertRejected("backend_metadata_mismatch", P._initialized, root, BACKEND)
        with self.subTest(case_id="ST-02.nondefault_workspace"):
            root = self.root(backend=BACKEND, workspace="staging")
            self.assertRejected("nondefault_workspace", P._initialized, root, BACKEND)
        with self.subTest(case_id="ST-02.metadata_missing"):
            root = self.root(workspace="default", metadata=False)
            self.assertRejected("backend_metadata_missing", P._initialized, root, BACKEND)
        with self.subTest(case_id="ST-02.unreviewed_override"):
            root = self.root(backend=dict(BACKEND, profile="operator"))
            self.assertRejected("backend_override", P._initialized, root, BACKEND)

    def test_st_03(self):
        base = self.private_base()
        approval = self.write(base / "approval.json", '{"approval_id":"AP-ST-03"}')
        with self.subTest(case_id="ST-03.private_positive"):
            raw, identity = P._safe_bytes(approval, 4096, private=True)
            self.assertEqual(raw, b'{"approval_id":"AP-ST-03"}')
            self.assertEqual(identity[2], len(raw))
        with self.subTest(case_id="ST-03.mode_0644"):
            other = self.write(base / "wide.json", "{}", 0o644)
            self.assertRejected("unsafe_readback", P._safe_bytes, other, 4096, private=True)
            self.assertEqual(P._safe_bytes(other, 4096)[0], b"{}")
        with self.subTest(case_id="ST-03.symlink"):
            link = base / "link.json"
            link.symlink_to(approval)
            self.assertRejected("unsafe_readback", P._safe_bytes, link, 4096, private=True)
        with self.subTest(case_id="ST-03.hardlink"):
            linked = self.write(base / "hard.json", "{}")
            os.link(linked, base / "hard-2.json")
            self.assertRejected("unsafe_readback", P._safe_bytes, linked, 4096, private=True)
        with self.subTest(case_id="ST-03.oversized"):
            self.assertRejected("unsafe_readback", P._safe_bytes, approval, 8, private=True)
        with self.subTest(case_id="ST-03.duplicate_key"):
            duplicate = self.write(base / "duplicate.json", '{"a":1,"a":2}')
            raw, _ = P._safe_bytes(duplicate, 4096, private=True)
            self.assertRejected("private_json", P._private_json, raw)
        with self.subTest(case_id="ST-03.missing"):
            self.assertRejected("missing_private_file", P._safe_bytes, base / "absent.json", 4096, private=True)
            self.assertEqual(P._safe_bytes(base / "absent.json", 4096), (None, None))
        with self.subTest(case_id="ST-03.unsafe_parent"):
            parent = base / "shared"
            parent.mkdir()
            self.write(parent / "approval.json", "{}")
            parent.chmod(0o777)
            self.addCleanup(parent.chmod, 0o700)
            self.assertRejected("unsafe_directory", P._safe_bytes, parent / "approval.json", 4096, private=True)

    def st04_chain(self, case):
        """ST-04 (3): sandbox SR.apply_authorized_plan through the command port, Popen state pull and fixed uuid."""
        fx = self.n07()
        root = fx.roots["tfstate"]
        lineage = "7af0cb42-0034-4e5b-8d87-0e8334c870ce"
        state7 = n07_json({"version": 4, "lineage": lineage, "serial": 7, "resources": [], "outputs": {}})
        lock = b"fixture-lock\n"
        (root / "variables.tf").write_bytes(b'variable "aws_account_id" {}\nvariable "project" {}\n')
        self.n07_put(root / N07_LOCAL, b'project = "unitpf"\naws_account_id = "246813579024"\n')
        self.n07_put(root / "terraform.tfstate", state7)
        self.n07_put(root / ".terraform.lock.hcl", lock)
        plan = root / "dev-local.tfplan"
        with zipfile.ZipFile(plan, "w", zipfile.ZIP_STORED) as archive:
            archive.writestr("tfplan", b"n07-plan\n")
            archive.writestr("tfstate", state7)
            archive.writestr("tfstate-prev", n07_json({"version": 4, "lineage": "", "serial": 0, "resources": [],
                                                       "outputs": {}}))
            archive.writestr(".terraform.lock.hcl", lock)
        plan.chmod(0o600)
        plan_sha = n07_sha(plan.read_bytes())
        identity = "local:" + str((root / "terraform.tfstate").resolve())
        self.assertTrue(re.fullmatch(r"local:[A-Za-z0-9._/-]{1,240}", identity), "IDENTITY prerequisite")
        values = {"aws_account_id": "246813579024", "project": "unitpf"}
        obs4 = {"root": "tfstate", "action": "apply", "purpose": "root", "operation_id": N07_OPG,
                "scope": dict(N07_SCOPE), "backend_kind": "LOCAL", "backend_identity": identity,
                "state_presence": "PRESENT", "state_lineage": lineage, "state_serial": 7, "plan_sha256": plan_sha,
                "effective_input_sha256": n07_canon(values), "provider_lock_sha256": n07_sha(lock),
                "source_commit": N07_C, "source_tree": N07_T,
                "addresses_sha256": n07_canon(["terraform_data.fixture"])}
        expires = "2026-12-01T12:10:00Z" if case == "apply_expiry" else "2026-12-01T12:20:00Z"
        approval4 = dict(obs4, approval_id="AP-ST04-002", approver="fixture-owner", status="APPROVED",
                         issued_at="2026-12-01T12:00:00Z", expires_at=expires)
        self.n07_put(fx.approvals / "st04.json", n07_json(approval4))
        anchor4 = n07_canon(approval4)
        locked = ("tfstate", "246813579024", "LOCAL", identity)
        env = {"PATH": "/usr/bin:/bin", "HOME": str(Path.home().resolve()), "LANG": "C.UTF-8"}
        tf_bin, aws_bin = "/fixture/bin/terraform", "/fixture/bin/aws"
        show = {"errored": False, "complete": True, "applyable": True,
                "variables": {"aws_account_id": {"value": "246813579024"}, "project": {"value": "unitpf"}},
                "resource_changes": [{"mode": "managed", "address": "terraform_data.fixture",
                                      "change": {"actions": ["create"]}}]}
        dispatch = []

        def tf(argv, kw):
            def done(rc, out=""):
                return subprocess.CompletedProcess(argv, rc, out, "")
            if argv[:3] == [tf_bin, "console", "-no-color"]:
                self.assertEqual(kw["input"], 'base64encode(jsonencode({"aws_account_id" = var.aws_account_id, '
                                              '"project" = var.project}))\n')
                return done(0, '"' + base64.b64encode(json.dumps(values).encode()).decode() + '"\n')
            if argv[:3] == [tf_bin, "show", "-json"]:
                return done(0, json.dumps(show))
            if argv == [aws_bin, "sts", "get-caller-identity", "--region", "ca-central-1", "--output", "json"]:
                return done(0, '{"Account": "246813579024"}')
            if argv[0] == tf_bin and argv[1] == "-chdir=" + str(root) and argv[2:4] == ["apply", "-input=false"]:
                fd = kw["pass_fds"][0]
                self.assertEqual(argv[4], f"/proc/self/fd/{fd}")
                dispatch.append((fcntl.fcntl(fd, fx.R.F_GET_SEALS) & fx.R.REQUIRED_PLAN_SEALS,
                                 os.pread(fd, 1 << 20, 0)))
                return subprocess.CompletedProcess(argv, 0)
            return None
        fx.port.terraform = tf
        third = n07_json(dict(json.loads(state7), serial=8)) if case == "apply_state_changed" else state7
        seq = N07StateCliSequence([state7, state7, third])
        messages = []

        def confirm(prompt):
            if prompt.startswith("Path to independently approved binding JSON"):
                return str(fx.approvals / "st04.json")
            if prompt.startswith("Owner-provided canonical approval SHA-256"):
                return anchor4
            raise AssertionError("unexpected prompt")

        def out(msg):
            messages.append(msg)
            if case == "apply_plan_changed" and msg == "STATE_BINDING_VERIFIED":
                with open(plan, "ab") as stream:
                    stream.write(b"\0")

        def call():
            return fx.R.apply_authorized_plan("tfstate", root, "apply", plan, tf_bin, aws_bin, env, confirm, out,
                                              locked)
        with mock.patch("subprocess.Popen", seq), \
                mock.patch.object(fx.R.uuid, "uuid4", return_value=uuid.UUID("00000000-0000-4000-8000-0000000000a4")):
            if case == "apply_positive":
                self.assertIsNone(call())
                self.assertEqual(len(dispatch), 1)
                self.assertEqual(dispatch[0], (fx.R.REQUIRED_PLAN_SEALS, plan.read_bytes()))
                prefix = "Binding receipt for independent Owner approval: "
                self.assertTrue(messages[0].startswith(prefix))
                self.assertEqual(json.loads(messages[0][len(prefix):]), obs4)
                self.assertEqual(messages[1], "STATE_BINDING_VERIFIED")
                self.assertEqual(len(seq.calls), 3)
            else:
                reason = {"apply_state_changed": "state_changed_before_dispatch",
                          "apply_plan_changed": "saved_plan_changed_after_approval",
                          "apply_expiry": "approval_expired_before_dispatch"}[case]
                self.assertSandboxRejected(fx, reason, call)
                self.assertEqual(dispatch, [])

    def test_st_04(self):
        """Runtime binding (real R), sealed plan (real R) and the sandbox apply_authorized_plan chain."""
        self.require_n07_platform()
        with self.subTest(case_id="ST-04.binding_verified"):
            self.assertEqual(R.verify_runtime_binding(approval=dict(N07_APPROVAL), anchor=n07_canon(N07_APPROVAL),
                                                      observed=dict(N07_OBS), initial=dict(N07_OBS), now=N07_NOW),
                             "STATE_BINDING_VERIFIED")
        with self.subTest(case_id="ST-04.binding_expiry_boundary"):
            approval = dict(N07_APPROVAL, expires_at="2026-12-01T12:10:00Z")
            self.assertEqual(R.verify_runtime_binding(approval=approval, anchor=n07_canon(approval),
                                                      observed=dict(N07_OBS), initial=dict(N07_OBS), now=N07_NOW),
                             "STATE_BINDING_VERIFIED")
        with self.subTest(case_id="ST-04.binding_readback_changed"):
            self.assertRejected("plan_readback_changed", R.verify_runtime_binding, approval=dict(N07_APPROVAL),
                                anchor=n07_canon(N07_APPROVAL), observed=dict(N07_OBS, state_serial=8),
                                initial=dict(N07_OBS), now=N07_NOW)
        base = self.private_base()
        raw = b"PK-n07-sealed-plan"

        def enter(path, digest):
            with R.sealed_plan(path, digest):
                pass
        with self.subTest(case_id="ST-04.sealed_positive"):
            plan = N07Sandbox.n07_put(base / "plan.bin", raw)
            with R.sealed_plan(plan, n07_sha(raw)) as fd:
                self.assertEqual(fcntl.fcntl(fd, R.F_GET_SEALS) & R.REQUIRED_PLAN_SEALS, R.REQUIRED_PLAN_SEALS)
                self.assertEqual(os.pread(fd, len(raw) + 1, 0), raw)
                with self.assertRaises(PermissionError):
                    os.write(fd, b"x")
        with self.subTest(case_id="ST-04.sealed_digest"):
            plan = N07Sandbox.n07_put(base / "plan.bin", raw)
            self.assertRejected("saved_plan_changed_after_approval", enter, plan, "0" * 64)
        with self.subTest(case_id="ST-04.sealed_mode"):
            plan = N07Sandbox.n07_put(base / "plan.bin", raw, 0o644)
            self.assertRejected("unsafe_private_plan", enter, plan, n07_sha(raw))
        for case in ("apply_positive", "apply_state_changed", "apply_plan_changed", "apply_expiry"):
            with self.subTest(case_id="ST-04." + case):
                self.st04_chain(case)

    def test_st_05(self):
        """Real OS advisory lock keyed by storage location, two workers (not a Terraform lock)."""
        self.require_n07_platform()
        base = self.private_base()
        locks, root_a, root_b = base / "locks", base / "rootA", base / "rootB"
        for item in (locks, root_a, root_b):
            N07Sandbox.n07_mkdir(item)
        (base / "alias").symlink_to(root_a)
        backend = {"bucket": "unitpf-dev-s3-tfstate", "key": "unitpf/dev/ca-central-1/network/terraform.tfstate",
                   "region": "ca-central-1", "use_lockfile": True, "encrypt": True}

        def lock_name(*key):
            return n07_canon(list(key)) + ".lock"
        local_a = lock_name("LOCAL", str((root_a / "terraform.tfstate").resolve()))
        local_b = lock_name("LOCAL", str((root_b / "terraform.tfstate").resolve()))

        def race(args_a, args_b, *, expect_both):
            start = threading.Barrier(2)
            inside = threading.Barrier(2) if expect_both else None
            after = threading.Barrier(2)
            entered, errors = [], []

            def work(name, args):
                start.wait(timeout=5)
                try:
                    with R.owned_state_slots(*args):
                        entered.append(name)
                        if inside:
                            inside.wait(timeout=5)     # both are inside the section at the same time
                        else:
                            after.wait(timeout=5)      # hold until the loser's attempt has finished
                except (OSError, P.PreflightError) as exc:
                    errors.append((name, type(exc).__name__))
                    if not inside:
                        after.wait(timeout=5)
            threads = [threading.Thread(target=work, args=("a", args_a)),
                       threading.Thread(target=work, args=("b", args_b))]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=10)
            self.assertFalse(any(t.is_alive() for t in threads))
            return entered, errors
        with self.subTest(case_id="ST-05.local_same"):
            entered, errors = race((root_a, None, locks), (root_a, None, locks), expect_both=False)
            self.assertEqual((len(entered), len(errors)), (1, 1))
            self.assertEqual(os.listdir(locks), [local_a])
        with self.subTest(case_id="ST-05.alias"):
            entered, errors = race((root_a, None, locks), (base / "alias", None, locks), expect_both=False)
            self.assertEqual((len(entered), len(errors)), (1, 1))
            self.assertEqual(os.listdir(locks), [local_a])
        with self.subTest(case_id="ST-05.s3_shared"):
            entered, errors = race((root_a, backend, locks), (root_b, backend, locks), expect_both=False)
            self.assertEqual((len(entered), len(errors)), (1, 1))
            self.assertEqual(sorted(os.listdir(locks)),
                             sorted([local_a, local_b, lock_name("S3", backend["bucket"], backend["key"])]))
        with self.subTest(case_id="ST-05.different_slots"):
            entered, errors = race((root_a, None, locks), (root_b, None, locks), expect_both=True)
            self.assertEqual((sorted(entered), errors), (["a", "b"], []))

    def test_st_06(self):
        """The handoff host approval store and the runtime binding store stay separate."""
        self.require_n07_platform()
        with self.subTest(case_id="ST-06.h_purpose_to_runtime"):
            approval = dict(N07_APPROVAL, purpose="selection-handoff-offline")
            self.assertRejected("binding_purpose", R.verify_runtime_binding, approval=approval,
                                anchor=n07_canon(approval), observed=dict(N07_OBS), initial=dict(N07_OBS),
                                now=N07_NOW)
        for case in ("runtime_doc_to_host", "root_purpose_subject"):
            with self.subTest(case_id="ST-06." + case):
                fx = self.n07()
                sreader, authority = N07SelectionReader(fx), N07Authority()
                X = fx.host(sreader, authority)
                subj = n07_subject_s(fx, "op-n07-s-001")
                if case == "runtime_doc_to_host":
                    doc = n07_json(N07_APPROVAL)
                    authority.table[n07_canon(subj)] = (doc, n07_sha(doc))
                else:
                    authority.prebuilt(subj, "AP-N07-06-ROOT", subject_doc=dict(subj, purpose="root"))
                self.assertSandboxRejected(fx, "selection_materialization_blocked", self.s_call, fx, X,
                                           "op-n07-s-001")
                self.assertEqual(fx.ledger_names(), [])
        with self.subTest(case_id="ST-06.runtime_no_persistent_claim"):
            base = self.private_base()
            before = sorted(os.listdir(base))
            for _ in range(2):
                self.assertEqual(R.verify_runtime_binding(approval=dict(N07_APPROVAL), anchor=n07_canon(N07_APPROVAL),
                                                          observed=dict(N07_OBS), initial=dict(N07_OBS), now=N07_NOW),
                                 "STATE_BINDING_VERIFIED")
            self.assertEqual(sorted(os.listdir(base)), before)


if __name__ == "__main__":
    unittest.main()
