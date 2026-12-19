"""Batch 12A N06: security runtime comparison (SA03; written, not run).

Independent, test-local fixtures only (no N04 import). Scope orion / 204860975312 is
synthetic. Leaf rows call each comparison of scripts/ci/draft_interface_binding.py with a
fixed source, review and current document. World() builds one complete bound handoff
bundle (B:5002-5155: E113 external-services:lake-bound and E026 security-baseline:base
active, E025/E082 NOT_SELECTED) from catalog anchors read here; the public
bind_handoff_bundle, bind_security_runtime and bind_elastic_detection then run on it as
they are. Every digest, subject and expected result is computed here from fixture bytes,
never by calling the function under test and never recomputed from a mutated candidate
(variants re-issue their own approval and evidence). Nothing is mocked except that every
subprocess, socket and URL opener is a forbidden boundary.

Still held (reported, not PASS): SEC-02 and SEC-07 policy-body evaluation (native side,
A08/A09); native SIEM lanes other than Elastic (NAT-SPL/SUM/DD); vendor transport
positives. Signer or reader identity, revocation delivery and live services are not proven.
Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import draft_interface_binding as B  # noqa: E402

ROOT = HERE.parents[1]
SCOPE = {"project": "orion", "environment": "dev", "partition": "aws", "account_id": "204860975312",
         "region": "ca-central-1"}
ACCOUNT = SCOPE["account_id"]
NOW = datetime(2026, 12, 1, 12, 10, tzinfo=timezone.utc)
EXPIRES = "2026-12-01T12:20:00Z"
C, T1 = "a" * 40, "b" * 40
REFUSED = {"status": "BLOCKED", "activation_permitted": False, "reason": "security-comparison-refused"}


def H(marker):
    """Fixed raw SHA-256 of a non-secret purpose marker (domain separated, never a placeholder)."""
    return hashlib.sha256(marker.encode("ascii")).hexdigest()


def HC(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def role(name):
    return "arn:aws:iam::" + ACCOUNT + ":role/orion-dev-role-" + name


BOUNDARY = "arn:aws:iam::" + ACCOUNT + ":policy/orion-dev-policy-boundary"


def service_fixture(purpose, resource, principals, operator=None, arns=None, managed=None):
    """(role, source, current) for _sec_service from fixed literals."""
    name = "orion-dev-role-" + purpose.replace("_", "-")
    arn = "arn:aws:iam::" + ACCOUNT + ":role/" + name
    conditions = {"StringEquals": {"aws:SourceAccount": ACCOUNT}}
    if operator:
        conditions[operator] = {"aws:SourceArn": arns}
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "sts:AssumeRole",
                                                      "Principal": {"Service": principals}, "Condition": conditions}]}
    meta = {"role_arn": arn, "role_name": name, "permissions_boundary_arn": BOUNDARY, "resource_name": resource,
            "trust_policy_sha256": HC(trust)}
    if managed is None:
        if purpose == "ops_helix_bus_forward":
            sha = HC({"Version": "2012-10-17", "Statement": [{
                "Sid": "PutHelixEvents", "Effect": "Allow", "Action": ["events:PutEvents"],
                "Resource": ["arn:aws:events:ca-central-1:" + ACCOUNT + ":event-bus/orion-dev-eventbus-ops"]}]})
        else:
            sha = H("inline-policy:" + purpose)
        permissions = {"role_arn": arn, "policy_sha256": sha, "config_inventory_policy_arn": None}
        inline, managed_ = {"orion-dev-policy-" + purpose.replace("_", "-") + "-runtime": sha}, {}
    else:
        permissions = {"role_arn": arn, "policy_sha256": None,
                       "config_inventory_policy_arn": "arn:aws:iam::aws:policy/service-role/AWS_ConfigRole"}
        inline, managed_ = {}, managed
    source = {"role_metadata": meta, "boundary_policy_version": "v1", "boundary_policy_sha256": H("boundary-policy"),
              "boundary_receipt_sha256": H("boundary-receipt"), "identity_ref": {"permission_boundary_arn": BOUNDARY},
              "permissions": permissions}
    current = {"role_name": name, "role_arn": arn, "trust": trust, "managed": managed_, "inline": inline,
               "boundary_arn": BOUNDARY, "default_version": "v1", "document_sha256": H("boundary-policy"),
               "receipt_sha256": H("boundary-receipt")}
    return arn, source, current


def helix_fixture():
    return service_fixture("ops_helix_bus_forward", "orion-dev-rule-helix-forward", ["events.amazonaws.com"],
                           "ArnEquals", ["arn:aws:events:ca-central-1:" + ACCOUNT + ":rule/orion-dev-rule-helix-forward"])


CONFIG_MANAGED = {"AWS_ConfigRole": {"arn": "arn:aws:iam::aws:policy/service-role/AWS_ConfigRole",
                                     "default_version": "v3", "document_sha256": H("aws-config-role-v3")}}


def config_fixture():
    return service_fixture("config_recorder", None, ["config.amazonaws.com"], "ArnLike",
                           ["arn:aws:config:ca-central-1:" + ACCOUNT + ":*"], managed=deepcopy(CONFIG_MANAGED))


def firehose_fixture():
    return service_fixture("firehose_msk_source", "orion-dev-firehose-msk", ["firehose.amazonaws.com"], "ArnEquals",
                           ["arn:aws:firehose:ca-central-1:" + ACCOUNT + ":deliverystream/orion-dev-firehose-msk"])


DELIVERIES = {
    "datadog-agent": {"purpose": "datadog-agent", "namespace": "datadog",
                      "service_account": "orion-datadog-agent-secret-sync"},
    "datadog-relay": {"purpose": "datadog-relay", "namespace": "orion-observability",
                      "service_account": "orion-datadog-relay-secret-sync"},
}
KEY = "arn:aws:kms:ca-central-1:" + ACCOUNT + ":key/1234abcd-12ab-34cd-56ef-1234567890ab"


def pod_fixture(purpose, suffix, association_id, key=None):
    delivery = DELIVERIES[purpose]
    ns, sa = delivery["namespace"], delivery["service_account"]
    name = "orion/vendor/" + purpose
    secret = "arn:aws:secretsmanager:ca-central-1:" + ACCOUNT + ":secret:" + name + "-" + suffix
    arn = role("vendor-" + purpose)
    tags = {"aws:RequestTag/eks-cluster-arn": "arn:aws:eks:ca-central-1:" + ACCOUNT + ":cluster/orion-dev-eks",
            "aws:RequestTag/eks-cluster-name": "orion-dev-eks", "aws:RequestTag/kubernetes-namespace": ns,
            "aws:RequestTag/kubernetes-service-account": sa}
    statements = [{"Sid": "ReadApplicationSecrets", "Effect": "Allow", "Resource": [secret],
                   "Action": ["secretsmanager:DescribeSecret", "secretsmanager:GetSecretValue"]}]
    if key:
        statements.append({"Sid": "DecryptSecretsViaSecretsManager1", "Effect": "Allow", "Action": ["kms:Decrypt"],
                           "Resource": [key], "Condition": {"StringEquals": {
                               "kms:ViaService": "secretsmanager.ca-central-1.amazonaws.com",
                               "kms:EncryptionContext:SecretARN": [secret]}}})
    details = {"secret_name": name, "secret_arn": secret, "key_arn": key,
               "key_custody": "CUSTOMER_MANAGED" if key else "AWS_MANAGED",
               "association": {"association_id": association_id, "role_arn": arn, "cluster": "orion-dev-eks",
                               "namespace": ns, "service_account": sa, "disable_session_tags": False},
               "role": arn,
               "trust": {"Version": "2012-10-17", "Statement": [{
                   "Sid": "EksPodIdentityForOneServiceAccount", "Effect": "Allow",
                   "Principal": {"Service": "pods.eks.amazonaws.com"}, "Action": ["sts:AssumeRole", "sts:TagSession"],
                   "Condition": {"StringEquals": tags}}]},
               "inline": {"orion-dev-policy-vendor-" + purpose: {"Version": "2012-10-17", "Statement": statements}},
               "managed": {}}
    return delivery, details


# ---------------------------------------------------------------------------------------------
# SEC-03 role generation population (_sec_identities B:5539-5590), fixed config / emr fixtures.
# ---------------------------------------------------------------------------------------------
PRINCIPALS = {"config_recorder": ["config.amazonaws.com"], "emr_serverless": ["emr-serverless.amazonaws.com"]}


def identity_population(roles):
    """(payloads, docs, selected) for _sec_identities: one shared identity-ref candidate (E026)."""
    fixtures = {"config_recorder": config_fixture(),
                "emr_serverless": service_fixture("emr_serverless", None, ["emr-serverless.amazonaws.com"])}
    payload = {"permission_boundary_arn": BOUNDARY, "roles": roles}
    candidate = {"schema_version": 1, "status": "BLOCKED", "scope": SCOPE, "activation_permitted": False,
                 "identity_ref": payload,
                 "role_metadata": {p: fixtures[p][1]["role_metadata"] for p in roles},
                 "existing_role_requests": {}, "boundary_policy_version": "v1",
                 "boundary_policy_sha256": H("boundary-policy"), "boundary_receipt_sha256": H("boundary-receipt"),
                 "service_identity_expected_names": {
                     p: {"role_name": fixtures[p][1]["role_metadata"]["role_name"], "principals": PRINCIPALS[p]}
                     for p in roles}}
    docs = {p: ({"service_identity_reference_candidate": deepcopy(candidate),
                 "permissions": fixtures[p][1]["permissions"]}, fixtures[p][2]) for p in roles}
    return {"E026": payload}, docs, {p: {} for p in roles}


# ---------------------------------------------------------------------------------------------
# Complete bound handoff bundle (SA03 S-fixture, B:5002-5155). Built here only; no N04 import.
# ---------------------------------------------------------------------------------------------
SRC_COMMIT = "0aee43f2f66ff8886e169af9e85a2919ceaed80f"
SRC_TREE = "bc9f7d0bf7c1ad686bbdcffc18b0088075e8493b"
ISSUED, RETRIEVED, RECORDED = "2026-12-01T12:00:00Z", "2026-12-01T12:05:00Z", "2026-12-01T12:06:00Z"
READY = {"state": "READY", "open_gates": []}
TS_PRODUCER = {"root": "technology-selection", "phase": "technology-selection:resolved"}
CATALOG_FILES = ("infra/catalog/interfaces/contracts.json", "infra/catalog/dependencies.json",
                 "scripts/local-workflow/root_catalog.json")
PROFILE_FILES = ("infra/catalog/capabilities.json", "infra/catalog/profiles/contracts.json")
ROOT_PHASES = {"external-services": ["external-services:lake-bound"],
               "security-baseline": ["security-baseline:base"]}
BLOCKERS = ["B10_OPERATION_AUTHORIZATION_PENDING", "B10_PROFILE_ACTIVATION_PENDING",
            "DEPENDENT_INTERFACE_BINDING_PENDING", "M2A_PENDING", "O23_ROUTE_CONTEXT_REQUIRED",
            "Q3_ACTIVATION_PENDING", "VPC_FIREWALL_DISABLED_ROUTE_BLOCKED"]
STREAM = "logs-amazon_security_lake.event-orion_dev"
SUBSCRIBER_ID = "5a1c0e2b-7d3f-4b6a-9c8d-0e1f2a3b4c5d"
EXTERNAL_ID = "orion-dev-elastic-lake-external-id-0001"
LAKE_PREFIX = "arn:aws:securitylake:ca-central-1:" + ACCOUNT + ":"
SQS_ARN = "arn:aws:sqs:ca-central-1:" + ACCOUNT + ":orion-dev-sqs-security-lake"
SQS_URL = "https://sqs.ca-central-1.amazonaws.com/" + ACCOUNT + "/orion-dev-sqs-security-lake"

SELECTION = {"cloud_provider": "aws", "scope": SCOPE, "selection": {
    "interface_version": 1, "environment": "dev",
    "or": {"apm": "cloudwatch_application_signals", "log_analytics": "unselected",
           "gitops": "eks_argocd_capability", "artifact_registry": "amazon_ecr", "event_streaming": "amazon_msk",
           "metrics_storage": "self_managed_prometheus", "visualization": "self_managed_grafana",
           "secrets_management": "aws_secrets_manager", "relational_database": "rds_postgresql",
           "ai_search": "unselected", "siem": "elastic_security"},
    "and": {"opentelemetry_adot": True, "prometheus_collector": True, "kustomize": False, "sonarqube": False,
            "trivy": True, "pagerduty": False},
    "optional": {"vault_dynamic_credentials": False, "solarwinds_observability": False, "bmc_helix": False},
    "sha256": H("selection-design")}}

PROFILE_FLAGS = {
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

CAPS_FIELDS = ("data_stream.dataset", "data_stream.namespace", "ocsf.metadata.product.name",
               "ocsf.metadata.product.vendor_name", "ocsf.class_uid", "event.kind", "cloud.region",
               "ocsf.actor.user.type", "ocsf.api.operation", "ocsf.api.service.name",
               "ocsf.metadata.product.feature.name", "cloud.account.id", "ocsf.unmapped.recipientAccountId")
COMMON_KQL = ('data_stream.dataset:"amazon_security_lake.event" and data_stream.namespace:"orion_dev" and '
              'ocsf.metadata.product.name:"CloudTrail" and ocsf.metadata.product.vendor_name:"AWS" and '
              'ocsf.metadata.product.feature.name:"Management" and not event.kind:"pipeline_error" and '
              'cloud.region:"ca-central-1" and (cloud.account.id:"204860975312" or (not cloud.account.id:* and '
              'ocsf.unmapped.recipientAccountId:"204860975312"))')
RULE_INTENTS = {
    "root_usage": ("AWS root user activity",
                   'ocsf.class_uid:("6003" or "3001" or "3002") and ocsf.actor.user.type:"Root" and '
                   'ocsf.api.operation:* and not ocsf.api.operation:"ConsoleLogin"', "high", 73),
    "trail_tamper": ("CloudTrail logging stopped or deleted",
                     'ocsf.class_uid:"6003" and ocsf.api.service.name:"cloudtrail.amazonaws.com" and '
                     'ocsf.api.operation:("StopLogging" or "DeleteTrail" or "UpdateTrail")', "critical", 99),
    "kms_deletion": ("KMS key scheduled for deletion",
                     'ocsf.class_uid:"6003" and ocsf.api.service.name:"kms.amazonaws.com" and '
                     'ocsf.api.operation:"ScheduleKeyDeletion"', "high", 73)}
SAMPLE_ROWS = (
    {"cls": "6003", "name": "StopLogging", "source": "cloudtrail.amazonaws.com"},      # included 6003
    {},                                                                                # included 3001
    {"cls": "3002", "name": "GetSessionToken", "source": "sts.amazonaws.com",
     "actor_account": "305971086423"},                                                 # included 3002, cross-account
    {"recipient": "305971086423"},                                                     # only account
    {"region": "us-east-1"},                                                           # only region
    {"category": "Data"},                                                              # only category
    {"kind": "pipeline_error"},                                                        # only pipeline
    {"name": ""},                                                                      # only operation
    {"cls": "3002", "name": "ConsoleLogin", "source": "signin.amazonaws.com"},         # only login
    {"actor_type": "IAMUser"},                                                         # only actor
)


def raw_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def RS(raw):
    return hashlib.sha256(raw).hexdigest()


def raw_identity(value):
    """Observation identity of SA03 (bytes -> {"raw_sha256"}), written here from the contract."""
    if type(value) is bytes:
        return {"raw_sha256": RS(value)}
    if type(value) is dict:
        return {k: raw_identity(v) for k, v in value.items()}
    if type(value) is list:
        return [raw_identity(v) for v in value]
    return value


def file_anchor(path):
    raw = (ROOT / path).read_bytes()
    return {"raw_sha256": RS(raw), "canonical_sha256": HC(json.loads(raw.decode("utf-8")))}


def pick(value, names):
    return {k: value[k] for k in names.split()}


def tf_state(root, serial, lineage):
    return {"root": root, "backend_kind": "LOCAL", "state_key": "terraform.tfstate", "lineage": lineage,
            "serial": serial, "scope": SCOPE,
            "backend_identity": "local:/fixture/infra/services/dev/ca-central-1/" + root + "/terraform.tfstate"}


STATE_TS = tf_state("technology-selection", 7, "12345678-1234-4123-8123-1234567890ab")
STATE_SB = tf_state("security-baseline", 11, "22345678-1234-4123-8123-1234567890ab")
STATE_AC = tf_state("access", 3, "32345678-1234-4123-8123-1234567890ab")


def profile_fixture(selection_sha):
    roots = ["technology-selection", "access", "security-baseline", "external-services"]
    return {"schema_version": 1, "profile_id": "N06-SEC-01", "scope": SCOPE, "selection_payload_sha256": selection_sha,
            "security_profile": "baseline", "roots_selected": roots,
            "capabilities": {"automated_operations": False, "core": True, "data_platform": False, "edge": False,
                             "pki": False, "search_analytics": False, "security_baseline": True,
                             "streaming_platform": False},
            "flags": dict(PROFILE_FLAGS),
            "identity_sources": {r: ("access_root" if r == "security-baseline" else "existing_input") for r in roots},
            "backend_modes": {r: "LOCAL" for r in roots}, "root_modes": {r: "create" for r in roots},
            "selected_phases": ["technology-selection:resolved", "access:base", "external-services:selection-bound",
                                "security-baseline:selection-bound", "security-baseline:base",
                                "security-baseline:lake-ready", "external-services:lake-bound"],
            "routes": []}


def lake_candidate():
    subscriber = {"vendor": "elastic_security", "data_lake_arn": LAKE_PREFIX + "data-lake/default",
                  "subscriber_id": SUBSCRIBER_ID, "subscriber_arn": LAKE_PREFIX + "subscriber/" + SUBSCRIBER_ID,
                  "role_arn": role("security-lake-subscriber"),
                  "s3_bucket_arn": "arn:aws:s3:::aws-security-data-lake-ca-central-1-orion",
                  "source_names": ["CLOUD_TRAIL_MGMT"], "source_version": "2.0", "notification_mode": "SQS",
                  "subscriber_status": "ACTIVE", "notification_endpoint": {"sqs_arn": SQS_ARN, "sqs_url": SQS_URL},
                  "access_type": "S3", "reader_account_id": ACCOUNT,
                  "external_id_sha256": RS(EXTERNAL_ID.encode("utf-8"))}
    lake = {"data_lake_arn": LAKE_PREFIX + "data-lake/default",
            "organization_trail_arn": "arn:aws:cloudtrail:ca-central-1:" + ACCOUNT + ":trail/orion-dev-org-trail",
            "native_sources": {"CLOUD_TRAIL_MGMT": {"source_name": "CLOUD_TRAIL_MGMT", "source_version": "2.0",
                                                    "accounts": [ACCOUNT], "regions": ["ca-central-1"]}},
            "subscriber": subscriber}
    return {"schema_version": 1, "status": "BLOCKED", "activation_permitted": False, "scope": SCOPE, "lake": lake}


def envelope(interface_id, producer, consumer, state, payload, approval_ref, evidence_refs, selection_sha=None):
    value = {"schema_version": 2, "interface_id": interface_id, "interface_version": 1, "producer": producer,
             "consumer": consumer, "deployment_scope": SCOPE, "resource_scope": SCOPE, "source_commit": SRC_COMMIT,
             "source_tree": SRC_TREE, "payload_sha256": HC(payload), "state_identity": state, "issued_at": ISSUED,
             "expires_at": EXPIRES, "approval_ref": approval_ref, "evidence_refs": evidence_refs,
             "readiness": READY, "evidence_class": "OFFLINE", "payload": payload}
    if selection_sha is not None:
        value["selection_payload_sha256"] = selection_sha
    return raw_json(value)


def elastic_sample(n, recipient=ACCOUNT, actor_account=ACCOUNT, actor_type="Root", category="Management",
                   name="CreateUser", source="iam.amazonaws.com", region="ca-central-1", cls="3001", kind="event"):
    event_id = "n06-elastic-event-%02d" % n
    src = {"event_id": event_id, "recipient_account_id": recipient, "actor_account_id": actor_account,
           "actor_type": actor_type, "event_category": category, "event_name": name, "event_source": source,
           "aws_region": region, "source_class": cls}
    idx = {"event_id": event_id, "cloud_account_id": recipient, "unmapped_recipient_account_id": None,
           "actor_account_id": actor_account, "actor_type": actor_type, "product_name": "CloudTrail",
           "product_vendor": "AWS", "management_feature": category, "operation": name, "service_name": source,
           "region": region, "class_uid": cls, "event_kind": kind, "dataset": "amazon_security_lake.event",
           "namespace": "orion_dev"}
    return {"sample_id": "N06-SAMPLE-%02d" % n,
            "source_record_document": {"identity": src, "raw_sha256": H("elastic-sample-source-%02d" % n)},
            "indexed_record_document": {"identity": idx, "raw_sha256": H("elastic-sample-indexed-%02d" % n)},
            "source_identity": src, "normalized_identity": idx}


def elastic_rules(stream):
    rules = {}
    for key, (title, clause, severity, risk) in RULE_INTENTS.items():
        rules[key] = {"rule_id": "orion-dev-" + key.replace("_", "-"),
                      "rule_owner_sha256": H("elastic-rule-owner-" + key), "index": [stream], "language": "kuery",
                      "query_sha256": RS((COMMON_KQL + " and " + clause).encode()), "enabled": False,
                      "interval": "5m", "from": "now-15m", "max_signals": 100, "severity": severity,
                      "risk_score": risk, "type": "query", "to": "now", "name": title + " (orion-dev)",
                      "description": "Security Lake OCSF CloudTrail detection for orion-dev (Terraform managed).",
                      "author": ["orion platform team"],
                      "tags": ["cloudtrail", "dev", "ocsf", "orion", "security-lake"]}
    return rules


class World:
    """One complete bound bundle and its downstream security / elastic documents.

    Parameters only change downstream documents; each variant issues its own approval and evidence.
    """

    def __init__(self, stream=STREAM, elastic_tag="ELA", elastic_expires=EXPIRES,
                 security_review_ref="EV-SEC-REVIEW"):
        self.approvals, self.evidence = {}, {}
        self.selection_sha = HC(SELECTION)
        self.profile = profile_fixture(self.selection_sha)
        self.profile_bytes = raw_json(self.profile)
        self.selection_snapshot = raw_json({"selection_reference_candidate": SELECTION})
        self.profile_subject = {
            "kind": "selection-profile-offline-v1", "scope": SCOPE, "profile_id": self.profile["profile_id"],
            "profile_raw_sha256": RS(self.profile_bytes), "profile_sha256": HC(self.profile),
            "selection_payload_sha256": self.selection_sha, "producer_commit": SRC_COMMIT,
            "producer_tree": SRC_TREE, "state_identity": STATE_TS, "consumer_commit": SRC_COMMIT,
            "consumer_tree": SRC_TREE, "catalog_anchors": {path: file_anchor(path) for path in PROFILE_FILES}}
        self.profile_binding = HC(self.profile_subject)
        self.issue("AP-PRF-N06", self.profile_subject)
        self.issue("EV-PRF-N06", self.profile_subject, RS(self.profile_bytes))
        self.reviews, self.anchors = {}, {}
        self.add_selection("E097", "external-services")
        self.add_selection("E105", "security-baseline")
        self.add_lake()
        self.add_identity()
        self.add_bundle()
        self.add_security(security_review_ref)
        self.add_elastic(stream, elastic_tag, elastic_expires)
        self.seal()

    def issue(self, ref, subject, sha=None, expires=EXPIRES):
        if sha is None:
            self.approvals[ref] = {"status": "APPROVED", "scope": SCOPE, "subject": subject, "expires_at": expires}
        else:
            self.evidence[ref] = {"subject": subject, "scope": SCOPE, "class": "OFFLINE", "status": "VERIFIED",
                                  "expires_at": expires, "sha256": sha}

    def add_selection(self, edge_id, root):
        tag = edge_id[1:]
        consumer = {"root": root, "phase": root + ":selection-bound"}
        approval_ref, evidence_ref = "AP-SEL-" + tag, "EV-SEL-" + tag
        raw = envelope("selection-ref", TS_PRODUCER, consumer, STATE_TS, SELECTION, approval_ref, [evidence_ref])
        subject = {"interface_id": "selection-ref", "producer": TS_PRODUCER, "consumer": consumer,
                   "source_commit": SRC_COMMIT, "payload_sha256": self.selection_sha, "edge_id": edge_id,
                   "interface_version": 1, "scope": SCOPE, "state_identity": STATE_TS, "source_tree": SRC_TREE}
        self.issue(approval_ref, subject)
        self.issue(evidence_ref, subject, RS(raw))
        self.reviews[edge_id] = {"edge_id": edge_id, "envelope_bytes": raw,
                                 "producer_snapshot_bytes": self.selection_snapshot,
                                 "profile_bytes": self.profile_bytes, "profile_approval_ref": "AP-PRF-N06",
                                 "profile_evidence_refs": ["EV-PRF-N06"], "consumer_commit": SRC_COMMIT,
                                 "consumer_tree": SRC_TREE}
        self.anchors[edge_id] = {"source_commit": SRC_COMMIT, "source_tree": SRC_TREE, "state_identity": STATE_TS,
                                 "envelope_raw_sha256": RS(raw), "snapshot_raw_sha256": RS(self.selection_snapshot),
                                 "observation_sha256": HC({}), "interface_id": "selection-ref",
                                 "interface_version": 1, "producer": TS_PRODUCER, "consumer": consumer,
                                 "payload_sha256": self.selection_sha, "approval_ref": approval_ref,
                                 "evidence_refs": [evidence_ref]}

    def add_lake(self):
        candidate = lake_candidate()
        lake, subscriber = candidate["lake"], candidate["lake"]["subscriber"]
        producer = {"root": "security-baseline", "phase": "security-baseline:lake-ready"}
        consumer = {"root": "external-services", "phase": "external-services:lake-bound"}
        refs = ["EV-LAKE-113-INPUT", "EV-LAKE-113-READBACK"]
        self.lake_envelope = envelope("security-lake-ref", producer, consumer, STATE_SB, candidate, "AP-LAKE-113",
                                      refs, self.selection_sha)
        self.lake_snapshot = raw_json({"security_lake_reference_candidate": candidate})
        value = {"subscriber_id": SUBSCRIBER_ID, "subscriber_arn": subscriber["subscriber_arn"],
                 "role_arn": subscriber["role_arn"], "source_names": ["CLOUD_TRAIL_MGMT"], "sqs_arn": SQS_ARN,
                 "sqs_url": SQS_URL, "external_id": EXTERNAL_ID, "fleet_server_host_id": "orion-dev-fleet-server",
                 "data_output_id": "orion-dev-security-lake-output"}
        self.lake_input = {"elastic.security_lake": value}
        source = {"source_commit": SRC_COMMIT, "source_tree": SRC_TREE, "state_identity": STATE_SB,
                  "payload_sha256": HC(candidate)}
        readback = dict(source, scope=SCOPE, data_lake_arn=lake["data_lake_arn"], bucket_owner_account_id=ACCOUNT,
                        native_sources=lake["native_sources"], subscriber=subscriber,
                        organization_trail={"trail_arn": lake["organization_trail_arn"],
                                            "is_organization_trail": True, "logging_enabled": True})
        input_bytes, readback_bytes = raw_json(self.lake_input), raw_json(readback)
        self.lake_observation = {"consumer_input_bytes": input_bytes, "consumer_input_raw_sha256": RS(input_bytes),
                                 "lake_readback_bytes": readback_bytes,
                                 "lake_readback_raw_sha256": RS(readback_bytes)}
        identity = dict(source, selection_payload_sha256=self.selection_sha,
                        profile_binding_sha256=self.profile_binding, consumer_commit=SRC_COMMIT,
                        consumer_tree=SRC_TREE, snapshot_raw_sha256=RS(self.lake_snapshot),
                        input_name="elastic.security_lake", input_sha256=HC(value),
                        consumer_input_raw_sha256=RS(input_bytes), lake_readback_raw_sha256=RS(readback_bytes))
        subject = dict(kind="security-lake-input-offline-v1", edge_id="E113", interface_id="security-lake-ref",
                       interface_version=1, producer=producer, consumer=consumer, scope=SCOPE, **identity)
        self.issue("AP-LAKE-113", subject)
        self.issue("EV-LAKE-113-INPUT", subject, RS(input_bytes))
        self.issue("EV-LAKE-113-READBACK", subject, RS(readback_bytes))
        self.e113 = dict(source, envelope_raw_sha256=RS(self.lake_envelope),
                         observation_sha256=HC(raw_identity(self.lake_observation)),
                         interface_id="security-lake-ref", interface_version=1, producer=producer,
                         consumer=consumer, approval_ref="AP-LAKE-113", evidence_refs=sorted(refs))
        self.e113.update({k: v for k, v in identity.items() if k.endswith("_sha256") or k == "input_name"})
        self.e113.update(status="READY_OFFLINE", selection_anchor=self.anchors["E097"],
                         profile_observation_sha256=HC(raw_identity(self.reviews["E097"])))

    def add_identity(self):
        payload = {"permission_boundary_arn": BOUNDARY, "roles": {"config_recorder": role("config-recorder")}}
        self.identity_payload = payload
        producer = {"root": "access", "phase": "access:base"}
        consumer = {"root": "security-baseline", "phase": "security-baseline:base"}
        refs = ["EV-ID-026-SNAPSHOT", "EV-ID-026-INPUT", "EV-ID-026-READBACK"]
        self.identity_envelope = envelope("identity-ref", producer, consumer, STATE_AC, payload, "AP-ID-026", refs,
                                          self.selection_sha)
        self.identity_snapshot = raw_json({"service_identity_reference_candidate": {"identity_ref": payload}})
        source = {"source_commit": SRC_COMMIT, "source_tree": SRC_TREE, "state_identity": STATE_AC,
                  "payload_sha256": HC(payload)}
        incoming = {"scope": SCOPE, "input_name": "comparison_only", "fields": payload,
                    "consumer_commit": SRC_COMMIT, "consumer_tree": SRC_TREE}
        readback = dict(source, scope=SCOPE, output_name="service_identity_reference_candidate",
                        output_path=["identity_ref"], projection_sha256=HC(payload), details=payload)
        input_bytes, readback_bytes = raw_json(incoming), raw_json(readback)
        self.identity_observation = {"consumer_input_bytes": input_bytes,
                                     "consumer_input_raw_sha256": RS(input_bytes),
                                     "source_readback_bytes": readback_bytes,
                                     "source_readback_raw_sha256": RS(readback_bytes)}
        identity = dict(source, selection_payload_sha256=self.selection_sha,
                        profile_binding_sha256=self.profile_binding, consumer_commit=SRC_COMMIT,
                        consumer_tree=SRC_TREE, snapshot_raw_sha256=RS(self.identity_snapshot),
                        input_name="comparison_only", input_sha256=HC(incoming),
                        consumer_input_raw_sha256=RS(input_bytes), source_readback_raw_sha256=RS(readback_bytes),
                        details_sha256=HC(payload), prerequisite_bindings_sha256=None)
        subject = dict(kind="dependent-source-input-offline-v1", edge_id="E026", scope=SCOPE,
                       interface_id="identity-ref", interface_version=1, producer=producer, consumer=consumer,
                       **identity)
        self.issue("AP-ID-026", subject)
        self.issue("EV-ID-026-SNAPSHOT", subject, RS(self.identity_snapshot))
        self.issue("EV-ID-026-INPUT", subject, RS(input_bytes))
        self.issue("EV-ID-026-READBACK", subject, RS(readback_bytes))
        self.e026 = dict(source, envelope_raw_sha256=RS(self.identity_envelope),
                         observation_sha256=HC(raw_identity(self.identity_observation)),
                         interface_id="identity-ref", interface_version=1, producer=producer, consumer=consumer,
                         approval_ref="AP-ID-026", evidence_refs=sorted(refs))
        self.e026.update({k: v for k, v in identity.items() if k.endswith("_sha256") or k == "input_name"})
        self.e026.update(status="READY_OFFLINE", selection_anchor=self.anchors["E105"],
                         profile_observation_sha256=HC(raw_identity(self.reviews["E105"])))

    def add_bundle(self):
        def inactive(interface_id, producer):
            return {"status": "NOT_SELECTED", "interface_version": 1, "interface_id": interface_id,
                    "producer": producer, "consumer": "security-baseline:base"}

        self.bundle_body = {"kind": "dependent-handoff-bundle-offline-v1", "scope": SCOPE,
                            "root_phases": deepcopy(ROOT_PHASES),
                            "edges": {"E025": inactive("key-ref", "kms:base"), "E026": self.e026,
                                      "E082": inactive("backend-ref", "tfstate:bootstrap"), "E113": self.e113},
                            "blockers": list(BLOCKERS), "profile_binding_sha256": self.profile_binding,
                            "profile_sha256": HC(self.profile), "selection_payload_sha256": self.selection_sha,
                            "consumer_commit": SRC_COMMIT, "consumer_tree": SRC_TREE}
        self.bundle_sha = HC(self.bundle_body)
        self.bundle_refs = sorted(["AP-PRF-N06", "EV-PRF-N06", "AP-SEL-097", "EV-SEL-097", "AP-SEL-105",
                                   "EV-SEL-105", "AP-LAKE-113", "EV-LAKE-113-INPUT", "EV-LAKE-113-READBACK",
                                   "AP-ID-026", "EV-ID-026-SNAPSHOT", "EV-ID-026-INPUT", "EV-ID-026-READBACK"])
        self.expected_bundle = dict(deepcopy(self.bundle_body), status="BUNDLE_BOUND_OFFLINE",
                                    activation_permitted=False, bundle_sha256=self.bundle_sha, projections={},
                                    comparisons={}, reserved_refs=self.bundle_refs)

    def add_security(self, review_ref):
        _, source, current = config_fixture()
        meta = source["role_metadata"]
        candidate = {"schema_version": 1, "status": "BLOCKED", "scope": SCOPE, "activation_permitted": False,
                     "identity_ref": self.identity_payload, "role_metadata": {"config_recorder": meta},
                     "existing_role_requests": {}, "boundary_policy_version": "v1",
                     "boundary_policy_sha256": H("boundary-policy"), "boundary_receipt_sha256": H("boundary-receipt"),
                     "service_identity_expected_names": {"config_recorder": {
                         "role_name": meta["role_name"], "principals": ["config.amazonaws.com"]}}}
        generations = {key: HC(pick(record, "source_commit source_tree state_identity payload_sha256"))
                       for key, record in (("E026", self.e026), ("E105", self.anchors["E105"]),
                                           ("E113", self.e113), ("E097", self.anchors["E097"]))}

        def lane(kind, details, ref):
            raw = json.dumps({"kind": kind, "purpose": "config_recorder", "producer_generation_sha256": generations,
                              "details": details}, sort_keys=True, separators=(",", ":"))
            return {"raw": raw, "raw_sha256": RS(raw.encode("utf-8")), "evidence_ref": ref}

        lanes = {"source": lane("source", {"service_identity_reference_candidate": candidate,
                                           "permissions": source["permissions"]}, "EV-SEC-SOURCE")}
        lanes["review"] = lane("review", {"source_sha256": lanes["source"]["raw_sha256"], "expected": current},
                               review_ref)
        lanes["current"] = lane("current", current, "EV-SEC-CURRENT")
        identity = {"scope": SCOPE, "consumer_commit": SRC_COMMIT, "consumer_tree": SRC_TREE,
                    "bundle_sha256": self.bundle_sha, "profile_binding_sha256": self.profile_binding,
                    "selection_payload_sha256": self.selection_sha}
        self.security_doc = dict(identity, version=1, identity_readbacks={"config_recorder": lanes},
                                 credential_readbacks={})
        self.security_bytes = raw_json(self.security_doc)
        self.security_sha = RS(self.security_bytes)
        subject = dict(identity, kind="security-runtime-offline-v1", security_observation_raw_sha256=self.security_sha,
                       security_observation_sha256=HC(self.security_doc), purpose_ids=["config_recorder"],
                       producer_generation_sha256=generations)
        self.issue("AP-SEC-1", subject)
        self.issue("EV-SEC-COVER", subject, self.security_sha)
        lane_refs = {}
        for name in ("source", "review", "current"):
            lane_refs.setdefault(lanes[name]["evidence_ref"], lanes[name]["raw_sha256"])
        for ref, sha in lane_refs.items():
            self.issue(ref, subject, sha)
        self.security_evidence = ["EV-SEC-COVER", *lane_refs]
        self.expected_security = dict(identity, purpose_ids=["config_recorder"],
                                      security_observation_sha256=HC(self.security_doc),
                                      status="SECURITY_BOUND_OFFLINE", activation_permitted=False,
                                      blockers=list(BLOCKERS),
                                      reserved_refs=sorted(["AP-SEC-1", *self.security_evidence]))

    def add_elastic(self, stream_name, tag, expires):
        lake = lake_candidate()["lake"]
        caps = {field: {"type": "keyword", "searchable": True, "aggregatable": True} for field in CAPS_FIELDS}
        pipeline = {"pipeline_id": "logs-amazon_security_lake.event-2.10.1",
                    "processors_sha256": H("elastic-pipeline-processors")}
        population = {"scope": SCOPE, "source_names": ["CLOUD_TRAIL_MGMT"], "native_sources": lake["native_sources"],
                      "source_schema_version": "1.1.0"}
        samples = [elastic_sample(n, **row) for n, row in enumerate(SAMPLE_ROWS, 1)]
        review = {"population_sha256": HC(population), "samples_sha256": HC(samples),
                  "coverage_basis": "three intents and seven single-exclusion negatives",
                  "recipient_branches": ["primary"],
                  "complete_primary_mapping_sha256": H("elastic-complete-primary-mapping")}
        identity = {"scope": SCOPE, "consumer_commit": SRC_COMMIT, "consumer_tree": SRC_TREE,
                    "selection_payload_sha256": self.selection_sha, "profile_binding_sha256": self.profile_binding,
                    "lake_binding_sha256": HC(self.e113)}
        mapping = {"schema_version": 1, "kind": "elastic-cloudtrail-mapping-observation-v1", "scope": SCOPE,
                   "lake_binding_sha256": identity["lake_binding_sha256"], "package_version": "2.10.1",
                   "source_schema_version": "1.1.0", "source_population_document": population,
                   "field_caps_document": caps, "pipeline_document": pipeline, "mapping_samples": samples,
                   "coverage_review_document": review,
                   "management_feature_field": "ocsf.metadata.product.feature.name",
                   "management_feature_value": "Management", "recipient_field": "cloud.account.id",
                   "recipient_fallback_field": "ocsf.unmapped.recipientAccountId"}
        tenant = {"deployment_id": "orion-dev-elastic-0001",
                  "origin": "https://orion-dev.es.ca-central-1.aws.elastic-cloud.com", "space_id": "orion-dev"}
        package = {"name": "amazon_security_lake", "version": "2.10.1",
                   "installed_package_sha256": H("elastic-installed-package"),
                   "default_pipeline_sha256": HC(pipeline), "template_sha256": H("elastic-index-template")}
        stream = {"name": stream_name, "index_template_name": "logs-amazon_security_lake.event",
                  "default_pipeline": "logs-amazon_security_lake.event-2.10.1", "field_caps_sha256": HC(caps)}
        value = self.lake_input["elastic.security_lake"]
        transport = {k: v for k, v in value.items() if k != "external_id"}
        transport.update(external_id_sha256=RS(EXTERNAL_ID.encode("utf-8")), agent_policy_id="orion-dev-security-lake",
                         integration_policy_id="orion-dev-security-lake-integration", namespace="orion_dev",
                         parquet_decode=True, preserve_duplicate_custom_fields=True,
                         parser_sha256=H("elastic-parquet-parser"))
        rules = elastic_rules(STREAM)
        expected_mapping = {"management_feature_field": "ocsf.metadata.product.feature.name",
                            "management_feature_value": "Management", "recipient_field": "cloud.account.id",
                            "recipient_fallback_field": "ocsf.unmapped.recipientAccountId",
                            "source_schema_version": "1.1.0", "normalized_samples_sha256": HC(samples),
                            "coverage_review_sha256": HC(review)}
        self.detection_doc = dict(identity, tenant=tenant, package=package, transport=transport, stream=stream,
                                  mapping=expected_mapping, rule_set=rules)
        self.detection_bytes, self.mapping_bytes = raw_json(self.detection_doc), raw_json(mapping)
        subject = dict(identity, kind="elastic-security-detection-offline-v1",
                       mapping_raw_sha256=RS(self.mapping_bytes), mapping_sha256=HC(mapping),
                       detection_raw_sha256=RS(self.detection_bytes), detection_sha256=HC(self.detection_doc))
        hashes = {"DETECTION": RS(self.detection_bytes), "MAPPING": RS(self.mapping_bytes), "TENANT": HC(tenant),
                  "TRANSPORT": HC(transport), "PACKAGE": package["installed_package_sha256"],
                  "PIPELINE": HC(pipeline), "TEMPLATE": package["template_sha256"], "FIELD-CAPS": HC(caps),
                  "PARSER": transport["parser_sha256"], "RULE-SET": HC(rules)}
        for n, sample in enumerate(samples, 1):
            hashes["SAMPLE-%02d-SOURCE" % n] = HC(sample["source_record_document"])
            hashes["SAMPLE-%02d-INDEXED" % n] = HC(sample["indexed_record_document"])
        hashes["COVERAGE-REVIEW"] = HC(review)
        hashes["PRIMARY-MAPPING"] = review["complete_primary_mapping_sha256"]
        for key in RULE_INTENTS:
            hashes["OWNER-" + key.upper().replace("_", "-")] = rules[key]["rule_owner_sha256"]
        self.elastic_approval = "AP-" + tag + "-1"
        self.issue(self.elastic_approval, subject, expires=expires)
        self.elastic_evidence = []
        for name, sha in hashes.items():
            self.issue("EV-" + tag + "-" + name, subject, sha)
            self.elastic_evidence.append("EV-" + tag + "-" + name)
        self.expected_elastic = dict(subject, status="SECURITY_BOUND_OFFLINE", activation_permitted=False,
                                     blockers=list(BLOCKERS))

    def seal(self):
        context = {"context_id": "TC-N06-SECURITY", "source": "GIT_OBJECT_READBACK", "retrieved_at": RETRIEVED,
                   "now": RECORDED, "evidence_catalog": self.evidence, "approvals": self.approvals,
                   "gate_status": {"B-04": "CLOSED", "B-05": "CLOSED", "V-01": "CLOSED"},
                   "state_registry": {"technology-selection": STATE_TS, "security-baseline": STATE_SB,
                                      "access": STATE_AC},
                   "reviewed_commits": [SRC_COMMIT], "reviewed_commit_trees": {SRC_COMMIT: SRC_TREE},
                   "catalog_anchors": {path: file_anchor(path) for path in CATALOG_FILES},
                   "selection_anchors": {HC(SCOPE): {"scope": SCOPE, "producer": TS_PRODUCER,
                                                     "source_commit": SRC_COMMIT, "source_tree": SRC_TREE,
                                                     "payload_sha256": self.selection_sha,
                                                     "state_identity": STATE_TS}}}
        context["context_sha256"] = HC(context)
        raw = raw_json(context)

        def section(review, envelopes, snapshots, **families):
            value = {"profile_observation": review, "envelopes": envelopes, "producer_snapshots": snapshots,
                     "security_observations": {}, "delivery_observations": {}, "egress_vault_observations": {},
                     "dependency_observations": {}}
            value.update(families)
            return value

        self.observation = {
            "context_bytes": raw, "context_digest": RS(raw), "consumer_commit": SRC_COMMIT, "consumer_tree": SRC_TREE,
            "roots": {
                "external-services": section(self.reviews["E097"], {"E113": self.lake_envelope},
                                             {"E113": self.lake_snapshot},
                                             security_observations={"E113": self.lake_observation}),
                "security-baseline": section(self.reviews["E105"], {"E026": self.identity_envelope},
                                             {"E026": self.identity_snapshot},
                                             dependency_observations={"E026": self.identity_observation})}}


class SecurityRuntime(unittest.TestCase):
    def setUp(self):
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def assertReason(self, reason, call, *args):
        with self.assertRaises(B.BindingError) as caught:
            call(*args)
        self.assertEqual(str(caught.exception), reason)

    def test_sec_01(self):
        arn, source, current = helix_fixture()
        with self.subTest(case_id="SEC-01.helix_service"):
            self.assertIsNone(B._sec_service(SCOPE, "ops_helix_bus_forward", arn, source, current))
        with self.subTest(case_id="SEC-01.role_metadata_arn"):
            changed = deepcopy(source)
            changed["role_metadata"]["role_arn"] = role("other")
            self.assertReason("security-mismatch", B._sec_service, SCOPE, "ops_helix_bus_forward", arn, changed, current)
        with self.subTest(case_id="SEC-01.role_argument"):
            self.assertReason("security-role", B._sec_service, SCOPE, "ops_helix_bus_forward", role("other"),
                              source, current)
        with self.subTest(case_id="SEC-01.helix_rule_source"):
            changed = deepcopy(source)
            changed["role_metadata"]["resource_name"] = "orion-dev-rule-other"
            self.assertReason("helix-role-source", B._sec_service, SCOPE, "ops_helix_bus_forward", arn, changed, current)
        with self.subTest(case_id="SEC-01.boundary_version"):
            changed = deepcopy(source)
            changed["boundary_policy_version"] = "1"
            self.assertReason("security-policy-version", B._sec_service, SCOPE, "ops_helix_bus_forward", arn,
                              changed, current)
        with self.subTest(case_id="SEC-01.source_fields"):
            changed = deepcopy(source)
            del changed["boundary_receipt_sha256"]
            self.assertReason("security-fields", B._sec_service, SCOPE, "ops_helix_bus_forward", arn, changed, current)
        with self.subTest(case_id="SEC-01.placeholder_hash"):
            changed, now_current = deepcopy(source), deepcopy(current)
            changed["boundary_policy_sha256"] = now_current["document_sha256"] = "0" * 64
            self.assertReason("security-placeholder", B._sec_service, SCOPE, "ops_helix_bus_forward", arn, changed,
                              now_current)

    def test_sec_02(self):
        """Negative part: exact managed inventory and the fixed Helix PutEvents policy."""
        arn, source, current = config_fixture()
        with self.subTest(case_id="SEC-02.config_role_positive"):
            self.assertIsNone(B._sec_service(SCOPE, "config_recorder", arn, source, current))
        with self.subTest(case_id="SEC-02.managed_extra"):
            changed = deepcopy(current)
            changed["managed"]["Extra"] = {"arn": "arn:aws:iam::aws:policy/Extra", "default_version": "v1",
                                           "document_sha256": H("extra-policy")}
            self.assertReason("security-mismatch", B._sec_service, SCOPE, "config_recorder", arn, source, changed)
        with self.subTest(case_id="SEC-02.helix_policy_other"):
            arn, source, current = helix_fixture()
            changed_source, changed_current = deepcopy(source), deepcopy(current)
            changed_source["permissions"]["policy_sha256"] = H("other-helix-policy")
            changed_current["inline"] = {"orion-dev-policy-ops-helix-bus-forward-runtime": H("other-helix-policy")}
            self.assertReason("helix-forward-only", B._sec_service, SCOPE, "ops_helix_bus_forward", arn,
                              changed_source, changed_current)

    def test_sec_03(self):
        arn, source, current = firehose_fixture()
        with self.subTest(case_id="SEC-03.firehose_positive"):
            self.assertIsNone(B._sec_service(SCOPE, "firehose_msk_source", arn, source, current))
        with self.subTest(case_id="SEC-03.principal"):
            changed = deepcopy(current)
            changed["trust"]["Statement"][0]["Principal"]["Service"] = ["events.amazonaws.com"]
            self.assertReason("security-mismatch", B._sec_service, SCOPE, "firehose_msk_source", arn, source, changed)
        with self.subTest(case_id="SEC-03.source_account"):
            changed = deepcopy(current)
            changed["trust"]["Statement"][0]["Condition"]["StringEquals"]["aws:SourceAccount"] = "888888888888"
            self.assertReason("security-mismatch", B._sec_service, SCOPE, "firehose_msk_source", arn, source, changed)
        emr = service_fixture("emr_serverless", None, ["emr-serverless.amazonaws.com"])
        with self.subTest(case_id="SEC-03.emr_no_source_arn"):
            self.assertIsNone(B._sec_service(SCOPE, "emr_serverless", *emr))
        with self.subTest(case_id="SEC-03.emr_resource"):
            changed = deepcopy(emr[1])
            changed["role_metadata"]["resource_name"] = "orion-dev-emr"
            self.assertReason("security-resource", B._sec_service, SCOPE, "emr_serverless", emr[0], changed, emr[2])

    def test_sec_03_role_generation(self):
        """SEC-03 role half: _sec_identities (B:5539-5590) over the E026 identity-ref population."""
        cfg_role, emr_role = role("config-recorder"), role("emr-serverless")
        with self.subTest(case_id="SEC-03.identity_roles_distinct"):
            payloads, docs, selected = identity_population({"config_recorder": cfg_role, "emr_serverless": emr_role})
            before = deepcopy((payloads, docs, selected))
            seen = set()
            self.assertIsNone(B._sec_identities(payloads, docs, selected, SCOPE, {}, seen))
            self.assertEqual(seen, {cfg_role.lower(), emr_role.lower()})
            self.assertEqual((payloads, docs, selected), before)
        with self.subTest(case_id="SEC-03.role_reuse"):
            payloads, docs, selected = identity_population({"config_recorder": cfg_role, "emr_serverless": cfg_role})
            before = deepcopy((payloads, docs, selected))
            seen = set()
            self.assertReason("security-role-generation", B._sec_identities, payloads, docs, selected, SCOPE, {}, seen)
            self.assertEqual(seen, {cfg_role.lower()})
            self.assertEqual((payloads, docs, selected), before)

    def test_sec_04(self):
        agent = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1")
        relay = pod_fixture("datadog-relay", "XyZ789", "a-datadogrelay1")
        with self.subTest(case_id="SEC-04.two_datadog_deliveries"):
            seen = set()
            self.assertIsNone(B._sec_pod(SCOPE, *agent, seen))
            self.assertIsNone(B._sec_pod(SCOPE, *relay, seen))
            self.assertEqual(len(seen), 6)
        with self.subTest(case_id="SEC-04.association_namespace"):
            delivery, details = deepcopy(agent)
            details["association"]["namespace"] = "orion-observability"
            self.assertReason("security-mismatch", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-04.secret_reuse"):
            seen = set()
            B._sec_pod(SCOPE, *agent, seen)
            delivery, details = deepcopy(relay)
            details["secret_name"], details["secret_arn"] = agent[1]["secret_name"], agent[1]["secret_arn"]
            details["inline"]["orion-dev-policy-vendor-datadog-relay"]["Statement"][0]["Resource"] = [agent[1]["secret_arn"]]
            self.assertReason("security-reuse", B._sec_pod, SCOPE, delivery, details, seen)
        with self.subTest(case_id="SEC-04.association_reuse"):
            seen = set()
            B._sec_pod(SCOPE, *agent, seen)
            delivery, details = deepcopy(relay)
            details["association"]["association_id"] = "a-datadogagent1"
            self.assertReason("security-reuse", B._sec_pod, SCOPE, delivery, details, seen)
        with self.subTest(case_id="SEC-04.database_action"):
            delivery, details = deepcopy(agent)
            details["inline"]["orion-dev-policy-vendor-datadog-agent"]["Statement"][0]["Action"].append("rds-db:connect")
            self.assertReason("security-mismatch", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-04.rds_secret_name"):
            delivery, details = deepcopy(agent)
            details["secret_name"] = "rds!db-orion"
            self.assertReason("security-secret", B._sec_pod, SCOPE, delivery, details, set())

    def test_sec_05(self):
        cmk = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1", KEY)
        with self.subTest(case_id="SEC-05.customer_managed"):
            self.assertIsNone(B._sec_pod(SCOPE, *cmk, set()))
        with self.subTest(case_id="SEC-05.aws_managed_no_grant"):
            delivery, details = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1")
            self.assertEqual(len(details["inline"]["orion-dev-policy-vendor-datadog-agent"]["Statement"]), 1)
            self.assertIsNone(B._sec_pod(SCOPE, delivery, details, set()))
        with self.subTest(case_id="SEC-05.encryption_context"):
            delivery, details = deepcopy(cmk)
            condition = details["inline"]["orion-dev-policy-vendor-datadog-agent"]["Statement"][1]["Condition"]
            condition["StringEquals"]["kms:EncryptionContext:SecretARN"] = [
                "arn:aws:secretsmanager:ca-central-1:" + ACCOUNT + ":secret:orion/vendor/other-AbC123"]
            self.assertReason("security-mismatch", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-05.custody_mismatch"):
            delivery, details = deepcopy(cmk)
            details["key_custody"] = "AWS_MANAGED"
            self.assertReason("security-cmk", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-05.managed_custody"):
            delivery, details = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1")
            details["key_custody"] = "CUSTOMER_MANAGED"
            self.assertReason("security-managed-key", B._sec_pod, SCOPE, delivery, details, set())

    def test_sec_06(self):
        payload = {"scope": SCOPE, "application_roles": {"orion-app": "orion-app-app"}, "database_roles": {},
                   "database_mount_path": None, "vault_address": "https://vault.vault.svc.cluster.local:8200",
                   "kubernetes_auth_path": "kubernetes", "kv_mount_path": "kv"}
        fields = {"connection": {"address": "https://vault.vault.svc.cluster.local:8200", "ca_cert_secret": "vault-ca",
                                 "skip_tls_verify": False},
                  "auth": {"name": "app", "namespace": "orion-app", "method": "kubernetes", "mount": "kubernetes",
                           "role": "orion-app-app", "service_account": "orion-application", "audiences": ["vault"]},
                  "static_secret": {"name": "app-config", "namespace": "orion-app", "vault_auth_ref": "app",
                                    "mount": "kv", "type": "kv-v2", "path": "apps/orion-app/config",
                                    "refresh_after": "60s", "destination_name": "app-config", "create": True},
                  "dynamic_secret": None}
        reference = {"namespace": "vault-secrets-operator-system", "name": "vault-ca", "key": "ca.crt",
                     "ca_bundle_sha256": H("vault-ca-bundle")}
        details = {"address": "https://vault.vault.svc.cluster.local:8200", "ca_bundle_sha256": H("vault-ca-bundle"),
                   "ca_secret_ref": reference, "server_initialized": True, "server_unsealed": True,
                   "server_tls_verified": True, "cluster_binding_sha256": H("vault-cluster-binding"),
                   "auth_mount": "kubernetes", "kv_mount": "kv", "kv_version": 2,
                   "application_role": {"namespace": "orion-app", "service_account": "orion-application",
                                        "role": "orion-app-app", "audience": "vault", "policy_name": "orion-app-app-read",
                                        "read_path": "kv/data/apps/orion-app/*",
                                        "metadata_path": "kv/metadata/apps/orion-app/*", "read_capabilities": ["read"],
                                        "metadata_capabilities": ["read", "list"]},
                   "database": None}
        expected = {"vault_address": "https://vault.vault.svc.cluster.local:8200", "ca_secret_ref": reference,
                    "kubernetes_auth_path": "kubernetes", "kv_mount_path": "kv", "application_role": "orion-app-app",
                    "application_namespace": "orion-app", "service_account": "orion-application",
                    "kv_path": "apps/orion-app/config", "database_mount_path": None, "database_role_path": None}
        static = {"optional": {"vault_dynamic_credentials": False}}
        dynamic = {"optional": {"vault_dynamic_credentials": True}}
        with self.subTest(case_id="SEC-06.vault_static_iam"):
            identity, hashes = {}, []
            self.assertEqual(B._vault_application(payload, static, fields, details, identity, hashes), expected)
            self.assertEqual(hashes, [H("vault-ca-bundle"), H("vault-cluster-binding")])
        dyn_payload = dict(payload, database_mount_path="database", database_roles={
            "orion-app-db": {"mount": "database", "path": "creds/orion-app-db", "application": "orion-app"}})
        dyn_fields = dict(fields, dynamic_secret={
            "name": "app-db-credentials", "namespace": "orion-app", "vault_auth_ref": "app", "mount": "database",
            "path": "creds/orion-app-db", "renewal_percent": 67, "revoke": False, "destination_name": "app-db-credentials",
            "create": True, "overwrite": False, "type": "Opaque", "exclude_raw": True,
            "includes": ["^username$", "^password$"]})
        dyn_details = dict(details, database={
            "mount": "database", "role": "orion-app-db", "path": "creds/orion-app-db", "application": "orion-app",
            "connection_name": "orion-app-postgres", "connection_registered": True, "bootstrap_rotated": True,
            "role_bound": True, "read_policy_path": "database/creds/orion-app-db", "read_capabilities": ["read"],
            "connection_binding_sha256": H("vault-database-connection")})
        with self.subTest(case_id="SEC-06.vault_dynamic_role"):
            identity, hashes = {}, []
            self.assertEqual(B._vault_application(dyn_payload, dynamic, dyn_fields, dyn_details, identity, hashes),
                             dict(expected, database_mount_path="database", database_role_path="creds/orion-app-db"))
            self.assertEqual(identity["database_connection_binding_sha256"], H("vault-database-connection"))
        with self.subTest(case_id="SEC-06.static_with_database_roles"):
            self.assertReason("vault-static-only", B._vault_application, dyn_payload, static, fields, details, {}, [])
        with self.subTest(case_id="SEC-06.dynamic_other_role"):
            other = deepcopy(dyn_fields)
            other["dynamic_secret"]["path"] = "creds/orion-other-db"
            self.assertReason("vault-role-binding", B._vault_application, dyn_payload, dynamic, other, dyn_details, {}, [])
        spec = importlib.util.spec_from_file_location(
            "_n06_resolve_delivery", ROOT / "kubernetes/gitops/alternatives/credential-delivery/resolve_delivery.py")
        resolver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(resolver)
        catalog = json.loads((ROOT / "kubernetes/gitops/alternatives/credential-delivery/"
                              "vendor-csi-sync.parameters.json").read_text(encoding="utf-8"))
        selection = {"interface_version": 1, "environment": "dev",
                     "or": {"apm": "cloudwatch_application_signals", "siem": "unselected",
                            "secrets_management": "aws_secrets_manager", "relational_database": "rds_postgresql"},
                     "and": {"pagerduty": False},
                     "optional": {"solarwinds_observability": False, "vault_dynamic_credentials": False}}
        with self.subTest(case_id="SEC-06.secrets_manager_iam"):
            plan = resolver.resolve_delivery(selection=selection, scope=SCOPE, route_context={}, catalog=catalog)
            self.assertEqual((plan["backend"], plan["database_auth_mode"]), ("aws_secrets_manager", "iam"))
        with self.subTest(case_id="SEC-06.dynamic_on_aws_lane"):
            changed = deepcopy(selection)
            changed["optional"]["vault_dynamic_credentials"] = True
            with self.assertRaises(ValueError) as caught:
                resolver.resolve_delivery(selection=changed, scope=SCOPE, route_context={}, catalog=catalog)
            self.assertEqual(str(caught.exception), "DYNAMIC_REQUIRES_VAULT")

    def test_sec_07(self):
        """Negative part (vendor Pod KMS only, not CodeBuild): a foreign SecretARN in the encryption context."""
        delivery, details = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1", KEY)
        condition = details["inline"]["orion-dev-policy-vendor-datadog-agent"]["Statement"][1]["Condition"]
        condition["StringEquals"]["kms:EncryptionContext:SecretARN"] = [
            "arn:aws:secretsmanager:ca-central-1:888888888888:secret:orion/vendor/datadog-agent-AbC123"]
        self.assertReason("security-mismatch", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-07.foreign_key"):
            delivery, details = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1",
                                            "arn:aws:kms:ca-central-1:888888888888:key/1234abcd-12ab-34cd-56ef-1234567890ab")
            self.assertReason("storage-logs-key", B._sec_pod, SCOPE, delivery, details, set())

    def records_fixture(self):
        generations = {"E036": H("generation-e036")}
        identity = {"scope": SCOPE, "consumer_commit": C, "consumer_tree": T1, "bundle_sha256": H("bundle"),
                    "profile_binding_sha256": H("profile-binding"), "selection_payload_sha256": H("selection-payload")}
        current = {"role": role("ops-helix-bus-forward"), "default_version": "v1"}
        source_raw = json.dumps({"kind": "source", "purpose": "ops_helix_bus_forward",
                                 "producer_generation_sha256": generations, "details": {"candidate": "v1"}})
        review_raw = json.dumps({"kind": "review", "purpose": "ops_helix_bus_forward",
                                 "producer_generation_sha256": generations,
                                 "details": {"source_sha256": hashlib.sha256(source_raw.encode()).hexdigest(),
                                             "expected": current}})
        current_raw = json.dumps({"kind": "current", "purpose": "ops_helix_bus_forward",
                                  "producer_generation_sha256": generations, "details": current})
        lanes = {"source": (source_raw, "EV-SEC-SOURCE"), "review": (review_raw, "EV-SEC-REVIEW"),
                 "current": (current_raw, "EV-SEC-CURRENT")}
        entry = {lane: {"raw": raw, "raw_sha256": hashlib.sha256(raw.encode()).hexdigest(), "evidence_ref": ref}
                 for lane, (raw, ref) in lanes.items()}
        doc = dict(identity, version=1, identity_readbacks={"ops_helix_bus_forward": entry}, credential_readbacks={})
        raw_sha = H("security-observation-raw")
        subject = dict(identity, kind="security-runtime-offline-v1", security_observation_raw_sha256=raw_sha,
                       security_observation_sha256=HC(doc), purpose_ids=["ops_helix_bus_forward"],
                       producer_generation_sha256=generations)
        record = {"scope": SCOPE, "subject": subject, "expires_at": EXPIRES}
        evidence = {"EV-SEC-COVER": dict(record, status="VERIFIED", sha256=raw_sha, **{"class": "OFFLINE"})}
        for raw, ref in lanes.values():
            evidence[ref] = dict(record, status="VERIFIED", sha256=hashlib.sha256(raw.encode()).hexdigest(),
                                 **{"class": "OFFLINE"})
        context = {"approvals": {"AP-SEC-1": dict(record, status="APPROVED")}, "evidence_catalog": evidence}
        bundle = dict(identity, reserved_refs=["AP-BUNDLE-1", "EV-BUNDLE-1"])
        refs = ["EV-SEC-COVER", "EV-SEC-SOURCE", "EV-SEC-REVIEW", "EV-SEC-CURRENT"]
        return dict(context=context, bundle=bundle, doc=doc, raw_sha=raw_sha, refs=refs, generations=generations,
                    identity=identity, current=current)

    def call_records(self, f):
        return B._sec_records(f["context"], f["bundle"], NOW, f["doc"], f["raw_sha"], "AP-SEC-1", f["refs"],
                              f["generations"])

    def test_sec_08(self):
        f = self.records_fixture()
        with self.subTest(case_id="SEC-08.separated_lanes"):
            result, summary = self.call_records(f)
            self.assertEqual(result, {"ops_helix_bus_forward": ({"candidate": "v1"}, f["current"])})
            self.assertEqual(summary, dict(f["identity"], purpose_ids=["ops_helix_bus_forward"],
                                           security_observation_sha256=HC(f["doc"])))
        with self.subTest(case_id="SEC-08.expiry_equals_now"):
            changed = self.records_fixture()
            changed["context"]["approvals"]["AP-SEC-1"]["expires_at"] = "2026-12-01T12:10:00Z"
            self.assertReason("security-subject", self.call_records, changed)
        with self.subTest(case_id="SEC-08.unused_evidence"):
            changed = self.records_fixture()
            record = deepcopy(changed["context"]["evidence_catalog"]["EV-SEC-CURRENT"])
            changed["context"]["evidence_catalog"]["EV-SEC-EXTRA"] = dict(record, sha256=H("unreferenced-evidence"))
            changed["refs"] = changed["refs"] + ["EV-SEC-EXTRA"]
            self.assertReason("security-unused-evidence", self.call_records, changed)
        with self.subTest(case_id="SEC-08.raw_digest"):
            changed = self.records_fixture()
            changed["doc"]["identity_readbacks"]["ops_helix_bus_forward"]["current"]["raw_sha256"] = H("other-raw")
            self.assertReason("security-readback-anchor", self.call_records, changed)
        with self.subTest(case_id="SEC-08.reserved_reference"):
            changed = self.records_fixture()
            changed["bundle"]["reserved_refs"] = ["AP-BUNDLE-1", "EV-SEC-COVER"]
            self.assertReason("security-reference-reuse", self.call_records, changed)
        with self.subTest(case_id="SEC-08.coverage_missing"):
            changed = self.records_fixture()
            changed["context"]["evidence_catalog"]["EV-SEC-COVER"]["sha256"] = H("not-the-observation")
            self.assertReason("security-coverage", self.call_records, changed)
        with self.subTest(case_id="SEC-08.not_offline"):
            changed = self.records_fixture()
            changed["context"]["evidence_catalog"]["EV-SEC-CURRENT"]["class"] = "LIVE"
            self.assertReason("security-evidence", self.call_records, changed)
        observation_bytes = json.dumps(f["doc"]).encode("utf-8")
        public = dict(expected_scope=SCOPE, root_phases={}, observation={}, now=NOW,
                      security_observation_bytes=observation_bytes,
                      security_observation_sha256=hashlib.sha256(observation_bytes).hexdigest(),
                      approval_ref="AP-SEC-1", evidence_refs=f["refs"])
        for case, changes in (("unbound_bundle", {}), ("naive_now", {"now": datetime(2026, 12, 1, 12, 10)}),
                              ("oversized", {"security_observation_bytes": b" " * 4_000_001})):
            with self.subTest(case_id="SEC-08.public." + case):
                self.assertEqual(B.bind_security_runtime(**dict(public, **changes)), REFUSED)

    def test_sec_08_bound_bundle(self):
        """Complete bound bundle (B:5002-5155) and the public SECURITY_BOUND_OFFLINE row (B:5627-5676)."""
        world = World()
        with self.subTest(case_id="SEC-08.bundle_leaf"):
            before = deepcopy(world.observation)
            self.assertEqual(B._bind_bundle(SCOPE, deepcopy(ROOT_PHASES), world.observation, NOW),
                             world.expected_bundle)
            self.assertEqual(world.observation, before)
        with self.subTest(case_id="SEC-08.bundle_prerequisite"):
            before = deepcopy(world.observation)
            self.assertEqual(B.bind_handoff_bundle(expected_scope=SCOPE, root_phases=deepcopy(ROOT_PHASES),
                                                   observation=world.observation, now=NOW), world.expected_bundle)
            self.assertEqual(world.observation, before)
        public = dict(expected_scope=SCOPE, root_phases=deepcopy(ROOT_PHASES), observation=world.observation, now=NOW,
                      security_observation_bytes=world.security_bytes,
                      security_observation_sha256=world.security_sha, approval_ref="AP-SEC-1",
                      evidence_refs=list(world.security_evidence))
        with self.subTest(case_id="SEC-08.public.bound_offline"):
            before = deepcopy(world.observation)
            self.assertEqual(B.bind_security_runtime(**public), world.expected_security)
            self.assertEqual(world.observation, before)
        with self.subTest(case_id="SEC-08.public.lane_ref_reuse"):
            reuse = World(security_review_ref="EV-SEC-SOURCE")
            self.assertEqual(reuse.security_evidence, ["EV-SEC-COVER", "EV-SEC-SOURCE", "EV-SEC-CURRENT"])
            self.assertEqual(B.bind_security_runtime(**dict(
                public, root_phases=deepcopy(ROOT_PHASES), observation=reuse.observation,
                security_observation_bytes=reuse.security_bytes, security_observation_sha256=reuse.security_sha,
                evidence_refs=list(reuse.security_evidence))), REFUSED)

    def domains_fixture(self, pagerduty=True, domain="events.pagerduty.com"):
        selection_sha = H("selection-payload")
        data = {"payload": {"scope": SCOPE, "allowed_domains": [domain], "reviewed_suffixes": [],
                            "routes": {"pd": {"selection_id": "and.pagerduty=true",
                                              "domains": {domain: {"evidence_ref": "EV-DOMAIN-1",
                                                                   "suffix_approved": False}}}}},
                "selection_payload_sha256": selection_sha, "approval_ref": "AP-EGRESS-1", "evidence_refs": ["EV-EGRESS-1"]}
        selection = {"or": {"apm": "cloudwatch_application_signals", "siem": "unselected"},
                     "and": {"pagerduty": pagerduty}, "optional": {"bmc_helix": False}}
        observation = {"envelope_bytes": json.dumps({"approval_ref": "AP-ENVELOPE-1",
                                                     "evidence_refs": ["EV-ENVELOPE-1"]}).encode("utf-8"),
                       "profile_approval_ref": "AP-PROFILE-1", "profile_evidence_refs": ["EV-PROFILE-1"]}
        subject = {"kind": "o23-domain-review-v1", "scope": SCOPE, "selection_payload_sha256": selection_sha,
                   "route_id": "pd", "selection_id": "and.pagerduty=true", "domain": domain, "suffix_approved": False}
        context = {"evidence_catalog": {"EV-DOMAIN-1": {"class": "OFFLINE", "status": "VERIFIED", "scope": SCOPE,
                                                        "expires_at": EXPIRES, "subject": subject,
                                                        "sha256": H("o23-domain-review")}}}
        return data, selection, context, observation

    def test_rt_01(self):
        data, selection, context, observation = self.domains_fixture()
        with self.subTest(case_id="RT-01.pagerduty_review"):
            self.assertEqual(B._o23_domains(data, selection, context, observation, NOW), "pd")
        with self.subTest(case_id="RT-01.review_scope"):
            changed = deepcopy(context)
            changed["evidence_catalog"]["EV-DOMAIN-1"]["scope"] = dict(SCOPE, account_id="888888888888")
            self.assertReason("egress-domain-review", B._o23_domains, data, selection, changed, observation, NOW)
        with self.subTest(case_id="RT-01.review_expired"):
            changed = deepcopy(context)
            changed["evidence_catalog"]["EV-DOMAIN-1"]["expires_at"] = "2026-12-01T12:10:00Z"
            self.assertReason("egress-domain-review", B._o23_domains, data, selection, changed, observation, NOW)
        with self.subTest(case_id="RT-01.review_missing"):
            self.assertIsNone(B._o23_domains(data, selection, {"evidence_catalog": {}}, observation, NOW))
        with self.subTest(case_id="RT-01.inventory"):
            changed = deepcopy(data)
            changed["payload"]["allowed_domains"] = []
            self.assertReason("egress-domain-inventory", B._o23_domains, changed, selection, context, observation, NOW)

    def test_rt_02(self):
        subnet, az = "subnet-0123456789abcdef0", "ca-central-1a"
        private = {subnet: {"subnet_id": subnet, "cidr_block": "10.0.0.0/20", "availability_zone": az}}
        payload = {"endpoint_ids_by_az": {az: "vpce-0123456789abcdef0"},
                   "firewall_subnet_ids_by_az": {az: "subnet-0fedcba9876543210"}}
        path = {"private_route_table_id": "rtb-0123456789abcdef0", "firewall_route_table_id": "rtb-1123456789abcdef0",
                "nat_route_table_id": "rtb-2123456789abcdef0", "nat_subnet_id": "subnet-1fedcba9876543210",
                "nat_gateway_id": "nat-0123456789abcdef0", "nat_ipv4_default_target": "igw-0123456789abcdef0",
                "availability_zone": az, "private_ipv4_default_target": "vpce-0123456789abcdef0",
                "firewall_ipv4_default_target": "nat-0123456789abcdef0", "nat_return_cidr": "10.0.0.0/20",
                "nat_return_target": "vpce-0123456789abcdef0", "ipv6_default_route": None,
                "alternate_egress_targets": []}
        with self.subTest(case_id="RT-02.full_path"):
            self.assertIs(B._o23_paths({subnet: path}, private, payload), True)
        with self.subTest(case_id="RT-02.empty"):
            self.assertIs(B._o23_paths({}, private, payload), False)
        variants = {"private_target_kind": ("private_ipv4_default_target", "nat-0123456789abcdef0"),
                    "ipv6_default_route": ("ipv6_default_route", "eigw-0123456789abcdef0"),
                    "alternate_egress": ("alternate_egress_targets", ["igw-0123456789abcdef0"])}
        for case, (field, value) in variants.items():
            with self.subTest(case_id="RT-02." + case):
                self.assertReason("egress-route-path", B._o23_paths, {subnet: dict(path, **{field: value})},
                                  private, payload)
        with self.subTest(case_id="RT-02.route_table_id_type"):
            self.assertReason("egress-route-id", B._o23_paths,
                              {subnet: dict(path, private_route_table_id="tgw-0123456789abcdef0")}, private, payload)
        with self.subTest(case_id="RT-02.unknown_subnet"):
            self.assertReason("egress-route-inventory", B._o23_paths, {"subnet-9999999999abcdef0": path}, private,
                              payload)

    def test_rt_03(self):
        """PagerDuty exact-host lane (the Helix single-host lane is _helix_egress, not constructed here)."""
        with self.subTest(case_id="RT-03.other_domain"):
            data, selection, context, observation = self.domains_fixture(domain="events.eu.pagerduty.com")
            self.assertReason("egress-pagerduty-domain", B._o23_domains, data, selection, context, observation, NOW)
        with self.subTest(case_id="RT-03.not_selected"):
            data, selection, context, observation = self.domains_fixture(pagerduty=False)
            self.assertReason("egress-route-selection", B._o23_domains, data, selection, context, observation, NOW)

    def registry_fixture(self, lane):
        repos = {"registry-auth": {
            "repository_url": ACCOUNT + ".dkr.ecr.ca-central-1.amazonaws.com/orion-dev-ecr-registry-auth"}}
        payloads = {"E056": {"repositories": repos}}
        if lane == "amazon_ecr":
            doc = {"lane": lane, "inventory_sha256": HC(repos), "pull_config": {"auths": {}},
                   "node_read_sha256": H("ecr-node-read"), "public_fallback": False}
            return doc, {}, payloads
        payloads["E135"] = {"local": "orion-dev-docker-local"}
        application = {"artifactory_host": "artifacts.example.invalid"}
        names = ("cluster_issuer provider_mapping readonly_group tls_ca tls_readback o23_fqdn firewall_route "
                 "bootstrap_ownership policy_namespace private_image").split()
        doc = {"lane": lane, "application": application, "inventory_sha256": HC(repos),
               "domain": "artifacts.example.invalid", "path": "/access/api/v1/oidc/token", "direct_nat": False,
               "public_fallback": False, "group_permissions": ["read"], "repository": "orion-dev-docker-local",
               "ttl_seconds": 3600, "subject": "system:serviceaccount:orion-registry-auth:registry-pull-refresher",
               "destinations": [{"namespace": n, "name": "orion-registry-pull"}
                                for n in ("orion-app", "orion-data", "cosign-system")],
               "issuer": "https://oidc.eks.ca-central-1.amazonaws.com/id/EXAMPLE0123456789",
               "audience": "artifactory", "provider": "orion-dev-eks", "read_group": "orion-readers",
               "policy_controller_namespace": "cosign-system",
               "image": repos["registry-auth"]["repository_url"] + "@sha256:" + H("registry-auth-image"),
               "attestation": {name: H("attestation:" + name) for name in names}}
        return doc, {"comparisons": {"E135": application}}, payloads

    def test_rt_04(self):
        doc, bundle, payloads = self.registry_fixture("jfrog_artifactory")
        with self.subTest(case_id="RT-04.jfrog_lane"):
            self.assertIsNone(B._sec_registry(SCOPE, "jfrog_artifactory", doc, bundle, payloads))
        with self.subTest(case_id="RT-04.ttl"):
            self.assertReason("security-mismatch", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, ttl_seconds=3599), bundle, payloads)
        with self.subTest(case_id="RT-04.issuer_form"):
            self.assertReason("security-oidc", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, issuer="https://issuer.example.invalid"), bundle, payloads)
        with self.subTest(case_id="RT-04.policy_namespace"):
            self.assertReason("security-registry-target", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, policy_controller_namespace="orion-registry-auth"), bundle, payloads)
        with self.subTest(case_id="RT-04.image_repository"):
            other = ACCOUNT + ".dkr.ecr.ca-central-1.amazonaws.com/orion-dev-ecr-other@sha256:" + H("registry-auth-image")
            self.assertReason("security-private-image", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, image=other), bundle, payloads)
        with self.subTest(case_id="RT-04.attestation_missing"):
            changed = deepcopy(doc)
            del changed["attestation"]["private_image"]
            self.assertReason("security-fields", B._sec_registry, SCOPE, "jfrog_artifactory", changed, bundle, payloads)

    def test_rt_05(self):
        doc, bundle, payloads = self.registry_fixture("amazon_ecr")
        with self.subTest(case_id="RT-05.ecr_lane"):
            self.assertIsNone(B._sec_registry(SCOPE, "amazon_ecr", doc, bundle, payloads))
        with self.subTest(case_id="RT-05.e135_added"):
            self.assertReason("security-ecr-exclusive", B._sec_registry, SCOPE, "amazon_ecr", doc, bundle,
                              dict(payloads, E135={"local": "orion-dev-docker-local"}))
        with self.subTest(case_id="RT-05.pull_config"):
            self.assertReason("security-mismatch", B._sec_registry, SCOPE, "amazon_ecr",
                              dict(doc, pull_config={"auths": {"x.example.invalid": {}}}), bundle, payloads)

    def test_rt_08(self):
        """Python part only (selector exclusivity); CodeBuild permissions are the native A08/A09 lane."""
        doc, bundle, payloads = self.registry_fixture("jfrog_artifactory")
        with self.subTest(case_id="RT-08.jfrog_without_e135"):
            self.assertReason("security-registry", B._sec_registry, SCOPE, "jfrog_artifactory", doc, bundle,
                              {"E056": payloads["E056"]})
        with self.subTest(case_id="RT-08.direct_nat"):
            self.assertReason("security-mismatch", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, direct_nat=True), bundle, payloads)
        ecr, ecr_bundle, ecr_payloads = self.registry_fixture("amazon_ecr")
        with self.subTest(case_id="RT-08.ecr_public_fallback"):
            self.assertReason("security-mismatch", B._sec_registry, SCOPE, "amazon_ecr",
                              dict(ecr, public_fallback=True), ecr_bundle, ecr_payloads)

    def elastic(self, world, evidence_refs=None):
        return B.bind_elastic_detection(
            expected_scope=SCOPE, root_phases=deepcopy(ROOT_PHASES), observation=world.observation, now=NOW,
            detection_bytes=world.detection_bytes, mapping_bytes=world.mapping_bytes,
            approval_ref=world.elastic_approval,
            evidence_refs=list(world.elastic_evidence) if evidence_refs is None else evidence_refs)

    def test_native_elastic_e113(self):
        """NAT-ELA (B:5852-5915): bound E113 positive and three single-difference refusals."""
        with self.subTest(case_id="NAT-ELA.unbound_transport"):
            with self.assertRaises(B.BindingError) as caught:
                B.bind_elastic_detection(expected_scope=SCOPE, root_phases={}, observation={}, now=NOW,
                                         detection_bytes=b"{}", mapping_bytes=b"{}", approval_ref="AP-ELASTIC-1",
                                         evidence_refs=["EV-ELASTIC-1"])
            self.assertEqual(str(caught.exception), "elastic-transport")
        world = World()
        with self.subTest(case_id="NAT-ELA.positive"):
            before = deepcopy(world.observation)
            self.assertEqual(self.elastic(world), world.expected_elastic)
            self.assertEqual(world.observation, before)
        with self.subTest(case_id="NAT-ELA.stream_namespace"):
            variant = World(stream="logs-amazon_security_lake.event-orion_stg", elastic_tag="ELX")
            self.assertReason("elastic-index", self.elastic, variant)
        with self.subTest(case_id="NAT-ELA.review_expiry"):
            expired = World(elastic_expires="2026-12-01T12:10:00Z")
            self.assertReason("elastic-expiry", self.elastic, expired)
        with self.subTest(case_id="NAT-ELA.rule_owner_missing"):
            refs = [ref for ref in world.elastic_evidence if ref != "EV-ELA-OWNER-TRAIL-TAMPER"]
            self.assertEqual(len(refs), len(world.elastic_evidence) - 1)
            self.assertReason("elastic-owner", self.elastic, world, refs)


if __name__ == "__main__":
    unittest.main()
