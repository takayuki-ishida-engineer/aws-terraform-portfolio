"""Binding of handoff bundles for selection_contract, using the read-only INT-00 schemas.

This extends the functions of scripts/ci/draft_interface_binding.py, which stays a separate file for the
contract tests. The registered catalogs do not hold the later edges yet, so every binding that
needs them is refused until they are adopted.

The adapter caller supplies independently obtained bytes and the expected context
digest. This performs no Terraform, network, state or credential operations.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from functools import lru_cache, wraps
import importlib.util
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import sys

from integration_catalog import CatalogError, strict_json

ROOT = Path(__file__).resolve().parents[2]
VENDOR = ROOT / "kubernetes/vendor/fastjsonschema"
PIN = strict_json((ROOT / "kubernetes/dependencies.lock.json").read_text())["fastjsonschema"]["files"]
if not all(hashlib.sha256((VENDOR / path).read_bytes()).hexdigest() == expected for path, expected in PIN.items()):
    raise ValueError("fastjsonschema-integrity")
sys.path.insert(0, str(VENDOR))
import fastjsonschema


class BindingError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise BindingError(reason)


def digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def instant(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


@lru_cache(maxsize=1)
def catalog():
    return _compile(*(strict_json((ROOT / path).read_text(encoding="utf-8")) for path in CATALOG_PATHS))


_PRIMARY_SIGNAL = "cloudwatch.composite.primary"
_SIGNAL_REGISTRY = {'cloudwatch.composite.primary': {'owner': 'observability', 'phase': 'observability:signals', 'fu': 'O2', 'kind': 'cloudwatch-composite', 'metric_resource_address': 'module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this["candidate"]', 'composite_resource_address': 'module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this["candidate"]', 'r5_refs': ['B194', 'B195', 'B198']}}


def _compile(contracts, dependencies, inventory):
    require(contracts.get("signal_contracts_v1") == _SIGNAL_REGISTRY, "primary-signal-registry")
    payloads = {**contracts["interface_payload_schemas"],
                "network-v1": contracts["network_v1_schema"], "network-v2": contracts["network_v2_schema"]}
    edges = {row["edge_id"]: row for row in dependencies["phase_edges"]}
    if "E062" in edges:
        edges["E062"] = dict(edges["E062"], prod_payload_binding=contracts.get("e062_prod_offline_binding"))
    return (
        edges,
        {item["interface_id"]: item["version"] for item in contracts["interfaces"]},
        {row["root_id"]: row for row in inventory["roots"]},
        fastjsonschema.compile(contracts["interface_envelope_v2_schema"], use_default=False),
        fastjsonschema.compile(contracts["interface_trusted_context_schema"], use_default=False),
        {name: fastjsonschema.compile(schema, use_default=False) for name, schema in payloads.items()},
    )


def same_scope_arns(value, scope):
    """Reject a payload ARN pointing to a different account or region."""
    if isinstance(value, dict):
        return all(same_scope_arns(item, scope) for item in value.values())
    if isinstance(value, list):
        return all(same_scope_arns(item, scope) for item in value)
    if isinstance(value, str) and value.startswith("arn:"):
        fields = value.split(":", 5)
        return (len(fields) == 6 and fields[1] == scope["partition"]
                and fields[3] in ("", scope["region"])
                and fields[4] in ("", scope["account_id"]))
    return True


CATALOG_PATHS = ("infra/catalog/interfaces/contracts.json", "infra/catalog/dependencies.json",
                 "scripts/local-workflow/root_catalog.json")
SELECTION_EDGES = frozenset(f"E{i:03}" for i in range(93, 107))
# Interface, producer phase, consumer phase, named output, exact consumer input.
STORAGE_EDGES = {
    "E107": ("storage-ref", "storage:base", "security-baseline:storage-bound",
             "storage_reference_candidate", "security_storage_reference"),
    "E108": ("audit-delivery-ref", "storage:base", "security-baseline:storage-bound",
             "audit_delivery_reference_candidate", "audit_storage_reference"),
    "E109": ("storage-ref", "storage:base", "backup:storage-bound",
             "storage_reference_candidate", "backup_storage_reference"),
    "E110": ("storage-ref", "storage:base", "data-streaming:storage-bound",
             "storage_reference_candidate", "streaming_storage_reference"),
    "E111": ("storage-ref", "storage:base", "data-warehouse:storage-bound",
             "storage_reference_candidate", "warehouse_storage_reference"),
}
SECURITY_EDGES = {
    "E112": ("audit-ref", "security-baseline:audit-ready", "external-services:audit-bound",
             "audit_service_reference_candidate", "sumologic.cloudtrail"),
    "E113": ("security-lake-ref", "security-baseline:lake-ready", "external-services:lake-bound",
             "security_lake_reference_candidate", "elastic.security_lake"),
}
_VENDOR_OUTPUT = "vendor_destination_reference_candidate"
DELIVERY_EDGES = {
    "E114": ("vendor-destination-ref", "external-services:configured", "observability:splunk-destination-bound",
             _VENDOR_OUTPUT, "log_stream_forwarder.logs"),
    "E115": ("storage-ref", "storage:base", "observability:log-failure-bound",
             "storage_reference_candidate", "log_stream_forwarder.logs"),
    "E116": ("storage-ref", "storage:base", "external-services:metrics-failure-bound",
             "storage_reference_candidate", "newrelic.metric_stream"),
    "E117": ("vendor-destination-ref", "external-services:configured", "observability:pagerduty-destination-bound",
             _VENDOR_OUTPUT, "event_integration_adapter.pagerduty.destination"),
}
_DELIVERY_KEYS = {"E114": "splunk_logs", "E115": "logs", "E116": "nr-metrics", "E117": "pagerduty_events"}
EGRESS_VAULT_EDGES = {
    "E118": ("egress-allowlist-ref", "network-protection:firewall", "observability:egress-bound",
             "egress_allowlist_reference_candidate", "event_integration_adapter.pagerduty"),
    "E119": ("hashicorp-vault-ref", "vault-config:configured", "platform-addons:vault-bound",
             "hashicorp_vault_reference_candidate", "vault-app-vso-template-contract"),
}
_EGRESS_CHAIN = ("network:base", "network-protection:firewall", "network-protection:ready",
                 "network:protected-routes", "network:ready", "observability:egress-bound")
_VAULT_CHAIN = ("platform:base", "platform-addons:prerequisites", "vault-config:configured",
                "platform-addons:vault-bound")
# Fixed selector, projection and consumer metadata are never evaluated as expressions.
LEGACY_SOURCE_REGISTER = {
    "E001": ("network-v2", 2, "network:base", "network-protection:dns", "NAMED_PROJECTION", "network_v2", "network-v2", "comparison_only", None, ["B-04","B-05","V-01"]),
    "E002": ("network-v2", 2, "network:base", "network-protection:firewall", "NAMED_PROJECTION", "network_v2", "network-v2", "comparison_only", None, ["B-04","B-05","V-01"]),
    "E003": ("dns-policy-ref", 1, "network-protection:dns", "network-protection:firewall", "INDEPENDENT_READBACK", "dns-policy-ref", "dns-policy-ref", "comparison_only", None, ["B-05","V-01"]),
    "E004": ("firewall-ref", 1, "network-protection:firewall", "network-protection:ready", "INDEPENDENT_READBACK", "firewall-ref", "firewall-ref", "comparison_only", None, ["B-04","B-05","V-01"]),
    "E005": ("firewall-readiness", 1, "network-protection:ready", "network:protected-routes", "INDEPENDENT_READBACK", "firewall-readiness", "firewall-readiness", "comparison_only", None, ["B-04","B-05","V-01"]),
    "E006": ("network-v2", 2, "network:base", "network:protected-routes", "NAMED_PROJECTION", "network_v2", "network-v2", "comparison_only", None, ["V-01"]),
    "E007": ("network-v2", 2, "network:base", "network:ready", "NAMED_PROJECTION", "network_v2", "network-v2", "comparison_only", None, ["V-01"]),
    "E008": ("route-readiness", 1, "network:protected-routes", "network:ready", "INDEPENDENT_READBACK", "route-readiness", "route-readiness", "comparison_only", "protected_network", ["B-05","V-01"]),
    "E009": ("network-v1", 1, "network:ready", "platform:base", "NAMED_PROJECTION", "network", "network-v1", "network_reference", None, ["B-04","B-05","V-01"]),
    "E010": ("network-v1", 1, "network:ready", "developer-access:base", "NAMED_PROJECTION", "network", "network-v1", "network_reference", None, ["B-04","B-05","V-01"]),
    "E011": ("network-v2", 2, "network:ready", "database:resource", "NAMED_PROJECTION", "network_v2", "network-v2", "comparison_only", None, ["B-04","B-05","V-01"]),
    "E012": ("network-v2", 2, "network:ready", "ec2-service:base", "NAMED_PROJECTION", "network_v2", "network-v2", "comparison_only", None, ["B-04","B-05","V-01"]),
    "E013": ("network-v2", 2, "network:ready", "data-streaming:base", "NAMED_PROJECTION", "network_v2", "network-v2", "comparison_only", "vpc_data_streaming", ["B-04","B-05","V-01"]),
    "E014": ("network-v2", 2, "network:ready", "data-warehouse:base", "NAMED_PROJECTION", "network_v2", "network-v2", "comparison_only", "vpc_data_warehouse", ["B-04","B-05","V-01"]),
    "E015": ("key-ref", 1, "kms:base", "network:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_network_base", ["B-05","V-01"]),
    "E016": ("identity-ref", 1, "access:base", "network:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_network_base", ["B-05","V-01"]),
    "E017": ("key-ref", 1, "kms:base", "platform:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_platform_base", ["B-05","V-01"]),
    "E018": ("identity-ref", 1, "access:base", "platform:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_platform_base", ["B-05","V-01"]),
    "E019": ("key-ref", 1, "kms:base", "api:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "rest_private_integration.key_ref", "cmk_api_base", ["B-05","V-01"]),
    "E020": ("identity-ref", 1, "access:base", "api:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_api_base", ["B-05","V-01"]),
    "E021": ("key-ref", 1, "kms:base", "serverless-api:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_serverless_api_base", ["B-05","V-01"]),
    "E022": ("identity-ref", 1, "access:base", "serverless-api:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_serverless_api_base", ["B-05","V-01"]),
    "E023": ("key-ref", 1, "kms:base", "registry:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "registry_key_ref", "cmk_registry_base", ["B-05","V-01"]),
    "E024": ("identity-ref", 1, "access:base", "registry:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_registry_base", ["B-05","V-01"]),
    "E025": ("key-ref", 1, "kms:base", "security-baseline:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_security_baseline_base", ["B-05","V-01"]),
    "E026": ("identity-ref", 1, "access:base", "security-baseline:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_security_baseline_base", ["B-05","V-01"]),
    "E027": ("key-ref", 1, "kms:base", "network-protection:firewall", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_network_protection_firewall", ["B-05","V-01"]),
    "E028": ("identity-ref", 1, "access:base", "network-protection:firewall", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_network_protection_firewall", ["B-05","V-01"]),
    "E029": ("key-ref", 1, "kms:base", "edge:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_edge_base", ["B-05","V-01"]),
    "E030": ("identity-ref", 1, "access:base", "edge:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_edge_base", ["B-05","V-01"]),
    "E031": ("key-ref", 1, "kms:base", "database:resource", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "database_key_ref", "cmk_database_resource", ["B-05","V-01"]),
    "E032": ("identity-ref", 1, "access:base", "database:resource", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_database_resource", ["B-05","V-01"]),
    "E033": ("key-ref", 1, "kms:base", "observability:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_observability_base", ["B-05","V-01"]),
    "E034": ("identity-ref", 1, "access:base", "observability:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_observability_base", ["B-05","V-01"]),
    "E035": ("key-ref", 1, "kms:base", "ops-automation:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "operations_key_ref", "cmk_ops_automation_base", ["B-05","V-01"]),
    "E036": ("identity-ref", 1, "access:base", "ops-automation:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "operations_identity_ref", "access_ops_automation_base", ["B-05","V-01"]),
    "E037": ("key-ref", 1, "kms:base", "backup:vault", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_backup_vault", ["B-05","V-01"]),
    "E038": ("identity-ref", 1, "access:base", "backup:vault", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_backup_vault", ["B-05","V-01"]),
    "E039": ("key-ref", 1, "kms:base", "data-streaming:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "streaming_key_ref", "cmk_data_streaming_base", ["B-05","V-01"]),
    "E040": ("identity-ref", 1, "access:base", "data-streaming:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "streaming_identity_ref", "access_data_streaming_base", ["B-05","V-01"]),
    "E041": ("key-ref", 1, "kms:base", "data-warehouse:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "warehouse_key_ref", "cmk_data_warehouse_base", ["B-05","V-01"]),
    "E042": ("identity-ref", 1, "access:base", "data-warehouse:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "warehouse_identity_ref", "access_data_warehouse_base", ["B-05","V-01"]),
    "E043": ("key-ref", 1, "kms:base", "platform-addons:prerequisites", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_platform_addons_prerequisites", ["B-05","V-01"]),
    "E044": ("identity-ref", 1, "access:base", "platform-addons:prerequisites", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_platform_addons_prerequisites", ["B-05","V-01"]),
    "E045": ("key-ref", 1, "kms:base", "ec2-service:base", "NAMED_PROJECTION", "candidate_interfaces.produced.key-ref.value", "key-ref", "comparison_only", "cmk_ec2_service_base", ["B-05","V-01"]),
    "E046": ("identity-ref", 1, "access:base", "ec2-service:base", "NAMED_PROJECTION", "service_identity_reference_candidate.identity_ref", "identity-ref", "comparison_only", "access_ec2_service_base", ["B-05","V-01"]),
    "E047": ("pki-ref", 1, "security-baseline:base", "security-baseline:certificate-ready", "NAMED_PROJECTION", "pki_reference_candidate.pki_ref", "pki-ref", "comparison_only", None, ["B-05","V-01"]),
    "E048": ("api-ref", 1, "api:base", "api:backend-ready", "NAMED_PROJECTION", "api_reference_candidate.payload", "api-ref", "comparison_only", None, ["V-01"]),
    "E049": ("certificate-ref", 1, "security-baseline:certificate-ready", "api:backend-ready", "INDEPENDENT_READBACK", "certificate-ref", "certificate-ref", "comparison_only", "backend_mtls", ["B-05","V-01"]),
    "E050": ("platform-ref", 1, "platform:base", "api:backend-ready", "NAMED_PROJECTION", "platform+private_ingress", "platform-ref", "rest_private_integration.private_ingress_ref", "api_eks_backend", ["B-05","V-01"]),
    "E051": ("explicit-serverless-ref", 1, "serverless-api:base", "api:backend-ready", "NAMED_PROJECTION", "lambda_function_arn+lambda_function_name", "explicit-serverless-ref", "comparison_only", "api_explicit_serverless_dependency", ["B-05","V-01"]),
    "E052": ("edge-ref", 1, "edge:base", "edge:origin-ready", "NAMED_PROJECTION", "candidate_interfaces.produced.edge-ref.value", "edge-ref", "comparison_only", None, ["V-01"]),
    "E053": ("api-ref", 1, "api:backend-ready", "edge:origin-ready", "NAMED_PROJECTION", "api_reference_candidate.payload", "api-ref", "comparison_only", "edge_rest_origin", ["B-05","V-01"]),
    "E054": ("certificate-ref", 1, "security-baseline:certificate-ready", "edge:origin-ready", "INDEPENDENT_READBACK", "certificate-ref", "certificate-ref", "comparison_only", "origin_mtls", ["B-05","V-01"]),
    "E055": ("platform-ref", 1, "platform:base", "platform-addons:prerequisites", "NAMED_PROJECTION", "platform+private_ingress", "platform-ref", "comparison_only", None, ["V-01"]),
    "E056": ("artifact-ref", 1, "registry:base", "platform-addons:prerequisites", "NAMED_PROJECTION", "artifact_reference_candidate.locked_repositories", "artifact-ref", "comparison_only", "addons_private_artifacts", ["B-02","B-03","B-07","V-01"]),
    "E057": ("bootstrap-input", 1, "platform-addons:prerequisites", "platform-addons:protected-bootstrap", "INDEPENDENT_READBACK", "bootstrap-input", "bootstrap-input", "comparison_only", None, ["B-02","B-03","V-01"]),
    "E058": ("protected-bootstrap-evidence", 1, "platform-addons:protected-bootstrap", "platform-addons:argo-ready", "INDEPENDENT_READBACK", "protected-bootstrap-evidence", "protected-bootstrap-evidence", "comparison_only", None, ["B-04","V-01","V-02"]),
    "E059": ("bootstrap-readiness", 1, "platform-addons:protected-bootstrap", "platform-addons:workloads", "INDEPENDENT_READBACK", "bootstrap-readiness", "bootstrap-readiness", "comparison_only", None, ["V-01"]),
    "E060": ("argo-readiness", 2, "platform-addons:argo-ready", "platform-addons:workloads", "INDEPENDENT_READBACK", "argo-readiness", "argo-readiness", "comparison_only", "managed_argo", ["V-01","V-02"]),
    "E061": ("database-ref", 1, "database:resource", "database:protected", "NAMED_PROJECTION", "database_connection_candidate.database", "database-ref", "comparison_only", None, ["V-01"]),
    "E062": ("vault-ref", 1, "backup:vault", "backup:association", "NAMED_PROJECTION", "backup_reference_candidate.vault", "vault-ref", "comparison_only", None, ["V-01"]),
    "E063": ("backup-target-ref", 1, "database:resource", "backup:association", "NAMED_PROJECTION", "database_connection_candidate.backup_target", "backup-target-ref", "comparison_only", "backup_database", ["B-04","B-05","V-01"]),
    "E064": ("backup-coverage", 1, "backup:association", "database:protected", "INDEPENDENT_READBACK", "backup-coverage", "backup-coverage", "comparison_only", "backup_database", ["B-04","B-05","V-01"]),
    "E065": ("telemetry-ref", 1, "observability:base", "observability:signals", "SOURCE_CONTRACT_PENDING", "telemetry-ref", "telemetry-ref", "comparison_only", None, ["V-01"]),
    "E066": ("operations-ref", 1, "ops-automation:base", "ops-automation:dispatch", "NAMED_PROJECTION", "operations_reference_candidate.operations_ref", "operations-ref", "comparison_only", None, ["V-01"]),
    "E067": ("signal-ref", 1, "observability:signals", "ops-automation:dispatch", "SOURCE_CONTRACT_PENDING", "signal-ref", "signal-ref", "comparison_only", "ops_observability", ["B-05","V-01"]),
    "E068": ("stream-ref", 1, "data-streaming:base", "data-streaming:delivery", "NAMED_PROJECTION", "streaming_connection_candidate", "stream-ref", "comparison_only", None, ["B-06","B-07","V-01"]),
    "E069": ("data-sink-ref", 1, "data-warehouse:base", "data-streaming:delivery", "NAMED_PROJECTION", "warehouse_data_sink_candidate.value", "data-sink-ref", "streaming_sink_reference", "stream_warehouse_sink", ["B-05","B-06","V-01"]),
    "E070": ("warehouse-ref", 1, "data-warehouse:base", "data-warehouse:mwaa-ready", "NAMED_PROJECTION", "candidate_interfaces.produced.warehouse-ref.value", "warehouse-ref", "comparison_only", None, ["B-01","B-04","B-07"]),
    "E071": ("mwaa-ref", 1, "data-warehouse:mwaa-ready", "data-warehouse:dag", "NAMED_PROJECTION", "candidate_resources.mwaa_environment.mwaa_reference_candidate", "mwaa-ref", "comparison_only", None, ["B-01","V-01"]),
    "E072": ("dbt-execution-ref", 1, "platform-addons:workloads", "data-warehouse:dag", "NAMED_PROJECTION", "candidate_dbt_execution.payload", "dbt-execution-ref", "comparison_only", "mwaa_dbt", ["B-01","B-05","B-07","V-01"]),
    "E073": ("data-route-ref", 1, "data-streaming:delivery", "data-warehouse:dag", "NAMED_PROJECTION", "streaming_connection_candidate", "data-route-ref", "comparison_only", "dag_stream_input", ["B-06","V-01"]),
    "E074": ("backend-ref", 1, "tfstate:bootstrap", "network:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_network", ["V-01"]),
    "E075": ("backend-ref", 1, "tfstate:bootstrap", "platform:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_platform", ["V-01"]),
    "E076": ("backend-ref", 1, "tfstate:bootstrap", "api:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_api", ["V-01"]),
    "E077": ("backend-ref", 1, "tfstate:bootstrap", "serverless-api:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_serverless_api", ["V-01"]),
    "E078": ("backend-ref", 1, "tfstate:bootstrap", "registry:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_registry", ["V-01"]),
    "E079": ("backend-ref", 1, "tfstate:bootstrap", "developer-access:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_developer_access", ["V-01"]),
    "E080": ("backend-ref", 1, "tfstate:bootstrap", "kms:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_kms", ["V-01"]),
    "E081": ("backend-ref", 1, "tfstate:bootstrap", "access:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_access", ["V-01"]),
    "E082": ("backend-ref", 1, "tfstate:bootstrap", "security-baseline:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_security_baseline", ["V-01"]),
    "E083": ("backend-ref", 1, "tfstate:bootstrap", "network-protection:dns", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_network_protection", ["V-01"]),
    "E084": ("backend-ref", 1, "tfstate:bootstrap", "edge:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_edge", ["V-01"]),
    "E085": ("backend-ref", 1, "tfstate:bootstrap", "database:resource", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_database", ["V-01"]),
    "E086": ("backend-ref", 1, "tfstate:bootstrap", "observability:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_observability", ["V-01"]),
    "E087": ("backend-ref", 1, "tfstate:bootstrap", "ops-automation:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_ops_automation", ["V-01"]),
    "E088": ("backend-ref", 1, "tfstate:bootstrap", "backup:vault", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_backup", ["V-01"]),
    "E089": ("backend-ref", 1, "tfstate:bootstrap", "data-streaming:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_data_streaming", ["V-01"]),
    "E090": ("backend-ref", 1, "tfstate:bootstrap", "data-warehouse:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_data_warehouse", ["V-01"]),
    "E091": ("backend-ref", 1, "tfstate:bootstrap", "platform-addons:prerequisites", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_platform_addons", ["V-01"]),
    "E092": ("backend-ref", 1, "tfstate:bootstrap", "ec2-service:base", "INDEPENDENT_READBACK", "backend_settings", "backend-ref", "comparison_only", "s3_ec2_service", ["V-01"]),
}
DEPENDENT_SOURCE_EDGES = {
    "E120": ("waf-ref", 1, "edge:base", "api:waf-bound", "INDEPENDENT_READBACK", "waf_reference_candidate", "rest_private_integration.waf_ref", "rest_private_integration.waf_ref", None, ["V-01","B-05","B-04"]),
    "E121": ("network-capacity-ref", 1, "network:ready", "database:resource", "INDEPENDENT_READBACK", "network_subnet_capacity_candidate", "database_network_reference", "database_network_reference", None, ["V-01","B-05"]),
    "E122": ("network-capacity-ref", 1, "network:ready", "data-streaming:base", "INDEPENDENT_READBACK", "network_subnet_capacity_candidate", "streaming_network_reference", "streaming_network_reference", "vpc_data_streaming", ["V-01","B-05"]),
    "E123": ("network-capacity-ref", 1, "network:ready", "data-warehouse:base", "INDEPENDENT_READBACK", "network_subnet_capacity_candidate", "warehouse_network_reference", "warehouse_network_reference", "vpc_data_warehouse", ["V-01","B-05"]),
    "E124": ("network-endpoint-ref", 1, "network:ready", "data-warehouse:base", "INDEPENDENT_READBACK", "network_endpoint_connection_candidate", "warehouse_endpoint_reference", "warehouse_endpoint_reference", "vpc_data_warehouse", ["V-01","B-05","B-04"]),
    "E125": ("compute-ref", 1, "platform:base", "database:compute-bound", "INDEPENDENT_READBACK", "compute_reference_candidate", "database_compute_reference", "database_compute_reference", None, ["V-01","B-05"]),
    "E126": ("compute-ref", 1, "platform:base", "data-streaming:compute-bound", "INDEPENDENT_READBACK", "compute_reference_candidate", "streaming_compute_reference", "streaming_compute_reference", None, ["V-01","B-05"]),
    "E127": ("compute-ref", 1, "platform:base", "data-warehouse:compute-bound", "INDEPENDENT_READBACK", "compute_reference_candidate", "warehouse_compute_reference", "warehouse_compute_reference", None, ["V-01","B-05"]),
    "E128": ("database-boundary-ref", 1, "database:resource", "platform:database-egress-bound", "INDEPENDENT_READBACK", "database_boundary_reference_candidate", "database_egress_reference", "database_egress_reference", None, ["V-01","B-05","B-04"]),
    "E129": ("streaming-boundary-ref", 1, "data-streaming:base", "platform:streaming-egress-bound", "INDEPENDENT_READBACK", "streaming_boundary_reference_candidate", "streaming_egress_reference", "streaming_egress_reference", None, ["V-01","B-05","B-04"]),
    "E130": ("warehouse-boundary-ref", 1, "data-warehouse:base", "platform:warehouse-egress-bound", "INDEPENDENT_READBACK", "warehouse_boundary_reference_candidate", "warehouse_egress_reference", "warehouse_egress_reference", None, ["V-01","B-05","B-04"]),
    "E131": ("search-boundary-ref", 1, "data-warehouse:base", "platform:search-egress-bound", "INDEPENDENT_READBACK", "search_boundary_reference_candidate", "search_egress_reference", "search_egress_reference", None, ["V-01","B-05","B-04"]),
    "E132": ("storage-ref", 1, "storage:base", "api:waf-bound", "INDEPENDENT_READBACK", "storage_reference_candidate", "rest_private_integration.origin_domain.storage_ref", "rest_private_integration.origin_domain.storage_ref", None, ["V-01","B-05"]),
    "E133": ("network-v2", 2, "network:ready", "api:backend-ready", "INDEPENDENT_READBACK", "network_v2", "rest_private_integration.network_ref", "rest_private_integration.network_ref", "api_eks_backend", ["V-01","B-05","B-04"]),
    "E134": ("key-ref", 1, "kms:base", "storage:base", "INDEPENDENT_READBACK", "candidate_interfaces.produced.key-ref.value", "s3_inventory.key_ref", "s3_inventory.key_ref", None, ["V-01","B-05"]),
    "E135": ("jfrog-artifact-ref", 1, "artifactory:repositories-ready", "platform-addons:jfrog-app-bound", "INDEPENDENT_READBACK", "artifactory_repositories_candidate.candidate", "application_repository (synthetic-app/dbt)", "application_repository (synthetic-app/dbt)", None, ["V-01","B-05","B-09"]),
}
_NOTIFICATION_ROWS = {
    "E065": ("telemetry-ref-v2", 2, "observability:base", "observability:signals", "NAMED_PROJECTION", "telemetry_reference_candidate.telemetry_ref", "telemetry-ref-v2", "comparison_only", None, ["V-01"]),
    "E136": ("telemetry-log-source-ref", 1, "platform:base", "observability:base", "NAMED_PROJECTION", "platform.log_group_arn", "telemetry-log-source-ref", "comparison_only", "platform_observability_logs", ["V-01"]),
    "E137": ("telemetry-log-source-ref", 1, "serverless-api:base", "observability:base", "NAMED_PROJECTION", "telemetry_log_groups_candidate.log_group_arns", "telemetry-log-source-ref", "comparison_only", "serverless_observability_logs", ["V-01"]),
    "E138": ("operations-helix-transport-ref", 1, "ops-automation:base", "observability:base", "NAMED_PROJECTION", "operations_helix_transport_candidate.transport_ref", "operations-helix-transport-ref", "comparison_only", "helix_operations_transport", ["B-05","V-01"]),
    "E139": ("helix-queue-ref", 1, "observability:base", "ops-automation:dispatch", "NAMED_PROJECTION", "helix_queue_reference_candidate.queue_ref", "helix-queue-ref", "comparison_only", "helix_adapter_dispatch", ["B-05","V-01"]),
    "E140": ("helix-egress-allowlist-ref", 1, "network-protection:firewall", "observability:base", "NAMED_PROJECTION", "egress_allowlist_reference_candidate", "helix-egress-allowlist-ref", "comparison_only", "helix_o23_route", ["V-01","B-05","B-04","B-09"]),
    "E067": ("signal-ref", 1, "observability:signals", "ops-automation:dispatch", "NAMED_PROJECTION", "signal_reference_candidate.signal_ref", "signal-ref", "comparison_only", "ops_observability", ["B-05","V-01"]),
}
DEPENDENT_SOURCE_EDGES.update({k: v for k, v in _NOTIFICATION_ROWS.items() if k >= "E136"})
_SOURCE_ROWS = {**LEGACY_SOURCE_REGISTER, **DEPENDENT_SOURCE_EDGES, **_NOTIFICATION_ROWS}
_NOTIFICATION_DESCRIPTORS = [
    {
        "interface_id": "telemetry-ref-v2",
        "version": 2,
        "schema": "interface-envelope-v2 + interface-payloads.telemetry-ref-v2",
        "status": "SPECIFIED_SOURCE_CANDIDATE",
        "producer_output": "telemetry_reference_candidate"
    },
    {
        "interface_id": "telemetry-log-source-ref",
        "version": 1,
        "schema": "interface-envelope-v2 + interface-payloads.telemetry-log-source-ref",
        "status": "SPECIFIED_SOURCE_CANDIDATE",
        "producer_outputs": {
            "E136": "platform",
            "E137": "telemetry_log_groups_candidate"
        }
    },
    {
        "interface_id": "operations-helix-transport-ref",
        "version": 1,
        "schema": "interface-envelope-v2 + interface-payloads.operations-helix-transport-ref",
        "status": "SPECIFIED_SOURCE_CANDIDATE",
        "producer_output": "operations_helix_transport_candidate"
    },
    {
        "interface_id": "helix-queue-ref",
        "version": 1,
        "schema": "interface-envelope-v2 + interface-payloads.helix-queue-ref",
        "status": "SPECIFIED_SOURCE_CANDIDATE",
        "producer_output": "helix_queue_reference_candidate"
    },
    {
        "interface_id": "helix-egress-allowlist-ref",
        "version": 1,
        "schema": "interface-envelope-v2 + interface-payloads.helix-egress-allowlist-ref",
        "status": "SPECIFIED_SOURCE_CANDIDATE",
        "producer_output": "egress_allowlist_reference_candidate"
    }
]
_NOTIFICATION_INPUTS = frozenset(("notification_inventory_bytes", "notification_inventory_raw_sha256"))
_MISSING = object()
GENERATION_EDGES = (frozenset(DEPENDENT_SOURCE_EDGES) | frozenset(_NOTIFICATION_ROWS) | SELECTION_EDGES | frozenset(STORAGE_EDGES) | frozenset(SECURITY_EDGES)
                    | frozenset(DELIVERY_EDGES) | frozenset(EGRESS_VAULT_EDGES))
_STORAGE_PHASES = frozenset(row[2] for row in STORAGE_EDGES.values())
_STORAGE_PAIR = frozenset(("E107", "E108"))
_STORAGE_SELECTION = {"E107": "E105", "E108": "E105", "E110": "E094", "E111": "E095"}
STATE_EXTENSIONS = {"scope", "serial", "backend_identity"}
PRODUCER = {"root": "technology-selection", "phase": "technology-selection:resolved"}
OUTPUT = "selection_reference_candidate"


def _e062_interface(edge_id, edge, scope):
    # Select only from the protected edge and externally supplied expected scope.
    if edge_id != "E062":
        return edge["interface_id"]
    require(isinstance(scope, dict) and scope.get("environment") in ("dev", "stg", "prod"), "e062-scope")
    if scope["environment"] != "prod":
        return edge["interface_id"]
    spec = {"environment":"prod", "partition":"aws", "region":"ca-central-1",
            "interface_id":"vault-ref-prod-nolock-v2", "interface_version":2, "evidence_class":"OFFLINE"}
    require(edge.get("interface_id") == "vault-ref" and edge.get("prod_payload_binding") == spec
            and all(scope.get(k) == spec[k] for k in ("environment", "partition", "region")), "e062-scope-or-binding")
    return spec["interface_id"]


def _generation(edge_id):
    require(type(edge_id) is str and re.fullmatch(r"E[0-9]{3}", edge_id)
            and "E001" <= edge_id <= "E140", "unknown-edge")
    return edge_id in GENERATION_EDGES


def _boundary(function):
    @wraps(function)
    def guarded(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except BindingError:
            raise
        except Exception:
            raise BindingError("generation-input-invalid") from None
    return guarded


def _strict(raw, limit):
    require(type(raw) is bytes and len(raw) <= limit, "invalid-raw-input")
    try:
        value = strict_json(raw.decode("utf-8"))
        # Reject float tokens including integral-looking floats and overflow.
        pending = [value]
        while pending:
            item = pending.pop()
            if type(item) is float:
                raise ValueError
            if isinstance(item, dict):
                pending.extend(item.values())
            elif isinstance(item, list):
                pending.extend(item)
        return value
    except Exception:
        raise BindingError("invalid-generation-json") from None


def _file(relative):
    path = ROOT
    for part in relative.split("/"):
        path = path / part
        require(not path.is_symlink(), "unsafe-source-path")
    require(path.is_file(), "missing-source-file")
    return path


@_boundary
def _anchored(context_bytes, context_digest):
    require(type(context_bytes) is bytes and len(context_bytes) <= 4_000_000, "context-size")
    require(type(context_digest) is str and re.fullmatch("[0-9a-f]{64}", context_digest)
            and hashlib.sha256(context_bytes).hexdigest() == context_digest, "independent-context-digest")
    context = _strict(context_bytes, 4_000_000)
    anchors = context.get("catalog_anchors")
    require(type(anchors) is dict and set(anchors) == set(CATALOG_PATHS), "catalog-anchors")
    documents = []
    for name in CATALOG_PATHS:
        anchor = anchors[name]
        with _file(name).open("rb") as stream:
            raw = stream.read(4_000_001)
        require(len(raw) <= 4_000_000 and hashlib.sha256(raw).hexdigest() == anchor["raw_sha256"],
                "catalog-raw-identity")
        doc = strict_json(raw.decode("utf-8"))
        require(digest(doc) == anchor["canonical_sha256"], "catalog-canonical-identity")
        documents.append(doc)
    require(anchors[CATALOG_PATHS[2]] == {
        "raw_sha256": "b894720214ed7a995c13d90098b1685797d22f0f698ff009a36a20caa8551b9d",
        "canonical_sha256": "cff183fe5b8258ae611d1ce5460711f95b716d8bed5346bd230c3d888d40b573",
    }, "root-catalog-identity")
    require(len({r["edge_id"] for r in documents[1]["phase_edges"]}) == 140
            and len({d["interface_id"] for d in documents[0]["interfaces"]}) == 55
            and len(documents[0]["interface_payload_schemas"]) == 53
            and len(documents[0]["source_binding_register"]) == len(_SOURCE_ROWS) == 113, "catalog-unique")
    compiled = _compile(*documents)
    compiled[4](context)
    require(digest({k: v for k, v in context.items() if k != "context_sha256"}) == context["context_sha256"],
            "context-self-digest")
    edges, versions, roots = compiled[:3]
    require(len(documents[1]["phase_edges"]) == 140 and set(edges) == {f"E{i:03}" for i in range(1, 141)}
            and len(documents[1]["predicates"]) == 71 and len(roots) == len(documents[2]["roots"]) == 26
            and len(versions) == len(documents[0]["interfaces"]) == 55 and versions["selection-ref"] == 1,
            "catalog-inventory")
    for key, (name, producer, consumer, output, _) in SECURITY_EDGES.items():
        descriptor = next(row for row in documents[0]["interfaces"] if row["interface_id"] == name)
        require(type(versions[name]) is int and versions[name] == 1 and descriptor["producer_output"] == output
                and {eid for eid, row in edges.items() if row["interface_id"] == name} == {key},
                "security-interface-inventory")
        require(edges[key] == dict(edge_id=key, interface_id=name, producer=producer, consumer=consumer,
                graph="deploy", required_when=None, evidence_gate_ids=["V-01", "B-05", "B-04"],
                evidence_gate_ids_rc01=["V01", "B05", "B04"], on_missing="BLOCK",
                readiness="VERIFIED_FOR_EXECUTION_CLASS", scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
                teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"),
                "security-edge-contract")
    for key, (name, producer, consumer, output, _) in EGRESS_VAULT_EDGES.items():
        descriptor = next(row for row in documents[0]["interfaces"] if row["interface_id"] == name)
        require(type(versions[name]) is int and descriptor == dict(
            interface_id=name, version=1, schema="interface-envelope-v2 + interface-payloads." + name,
            status="SPECIFIED_SOURCE_CANDIDATE", producer_output=output)
            and {eid for eid, row in edges.items() if row["interface_id"] == name} == {key},
            "egress-vault-interface")
        gates = ["V-01", "B-05", "B-04", "B-09"] if key == "E118" else ["V-01", "B-05", "V-02"]
        require(edges[key] == dict(edge_id=key, interface_id=name, producer=producer, consumer=consumer,
                graph="deploy", required_when=None, evidence_gate_ids=gates,
                evidence_gate_ids_rc01=[gate.replace("-", "") for gate in gates], on_missing="BLOCK",
                readiness="VERIFIED_FOR_EXECUTION_CLASS", scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
                teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"),
                "egress-vault-edge")
    vendor = "vendor-destination-ref"
    descriptor = next(row for row in documents[0]["interfaces"] if row["interface_id"] == vendor)
    require(type(versions[vendor]) is int and descriptor == dict(
        interface_id=vendor, version=1, schema="interface-envelope-v2 + interface-payloads.vendor-destination-ref",
        status="SPECIFIED_SOURCE_CANDIDATE", producer_output=_VENDOR_OUTPUT)
        and {eid for eid, row in edges.items() if row["interface_id"] == vendor} == {"E114", "E117"},
        "delivery-interface-inventory")
    for key, (name, producer, consumer, _, _) in DELIVERY_EDGES.items():
        gates = ["V-01", "B-05"] + (["B-09"] if name == vendor else [])
        require(edges[key] == dict(edge_id=key, interface_id=name, producer=producer, consumer=consumer,
                graph="deploy", required_when=None, evidence_gate_ids=gates,
                evidence_gate_ids_rc01=[gate.replace("-", "") for gate in gates], on_missing="BLOCK",
                readiness="VERIFIED_FOR_EXECUTION_CLASS", scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
                teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"),
                "delivery-edge-contract")
    _source_inventory(documents[0], edges, versions)
    storage_sources = {**STORAGE_EDGES, **DELIVERY_EDGES,
                       "E132": ("storage-ref", "storage:base", "api:waf-bound", "storage_reference_candidate", None)}
    for name in ("storage-ref", "audit-delivery-ref"):
        expected = {key for key, row in storage_sources.items() if row[0] == name}
        require(type(versions[name]) is int and versions[name] == 1
                and {key for key, edge in edges.items() if edge["interface_id"] == name} == expected,
                "storage-interface-inventory")
        descriptor = next(row for row in documents[0]["interfaces"] if row["interface_id"] == name)
        require(all(descriptor["producer_output"] == storage_sources[key][3] for key in expected),
                "storage-output-contract")
    for key, (name, producer, consumer, _, _) in STORAGE_EDGES.items():
        require(edges[key] == dict(edge_id=key, interface_id=name, producer=producer, consumer=consumer,
                graph="deploy", required_when=None, evidence_gate_ids=["V-01", "B-05"],
                evidence_gate_ids_rc01=["V01", "B05"], on_missing="BLOCK", readiness="VERIFIED_FOR_EXECUTION_CLASS",
                scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
                teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"),
                "storage-edge-contract")
    require({key for key, edge in edges.items() if edge["interface_id"] == "selection-ref"} == SELECTION_EDGES
            and len({edges[key]["consumer"] for key in SELECTION_EDGES}) == 14, "selection-inventory")
    for key in SELECTION_EDGES:
        edge = edges[key]
        require(edge["producer"] == PRODUCER["phase"] and edge["required_when"] is None
                and edge["consumer"].endswith(":selection-bound") and edge["evidence_gate_ids"] == ["V-01"],
                "selection-edge")
    return compiled, context


def _selection_validator():
    path = _file("cicd/promotion/selection_contract.py")
    spec = importlib.util.spec_from_file_location("_draft_binding_selection_contract", path)
    module = importlib.util.module_from_spec(spec)
    # Execute the fixed source without generating bytecode files.
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module.validate_selection_reference


def _generation_identity(envelope, context, scope, snapshot):
    require(type(envelope["schema_version"]) is int and envelope["schema_version"] == 2
            and type(envelope["interface_version"]) is int and envelope["interface_version"] == 1
            and envelope["producer"] == PRODUCER and "selection_payload_sha256" not in envelope,
            "generation-envelope")
    commit, tree = envelope["source_commit"], envelope.get("source_tree")
    require(type(tree) is str and re.fullmatch("[0-9a-f]{40}", tree)
            and context.get("reviewed_commit_trees", {}).get(commit) == tree, "unreviewed-source-tree")
    payload = envelope["payload"]
    validate = _selection_validator()
    validate(payload, expected_scope=scope)
    require(type(snapshot) is dict and set(snapshot) == {OUTPUT}, "snapshot-shape")
    validate(snapshot[OUTPUT], expected_scope=scope)
    require(snapshot[OUTPUT] == payload and digest(snapshot[OUTPUT]) == envelope["payload_sha256"],
            "producer-output-identity")
    require(scope["environment"] == "dev", "producer-environment-unregistered")
    state = envelope["state_identity"]
    require(state["backend_kind"] == "LOCAL" and state["state_key"] == "terraform.tfstate"
            and state.get("scope") == scope and type(state.get("serial")) is int and state["serial"] >= 0
            and re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", state["lineage"] or ""),
            "generation-state")
    backend = state.get("backend_identity", "")
    require(len(backend) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/technology-selection/terraform\.tfstate",
        backend) and not {".", ".."}.intersection(backend.split("/")), "local-state-slot")
    require(context["state_registry"][PRODUCER["root"]] == state, "generation-state-mismatch")
    anchor = context.get("selection_anchors", {}).get(digest(scope))
    require(anchor == dict(scope=scope, producer=PRODUCER, source_commit=commit, source_tree=tree,
                           payload_sha256=envelope["payload_sha256"], state_identity=state), "selection-anchor")
    refs = envelope["evidence_refs"]
    require(len(refs) == len(set(refs)), "duplicate-evidence")


@_boundary
def _selection_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                    predicate_value, now, producer_snapshot_bytes, authenticated=None):
    require(predicate_value is None, "unexpected-predicate")
    if envelope is None:
        return {"status": "BLOCKED", "reason": "envelope-missing"}
    if context_bytes is None or context_digest is None:
        return {"status": "BLOCKED", "reason": "independent-context-missing"}
    if producer_snapshot_bytes is None:
        return {"status": "BLOCKED", "reason": "producer-output-missing"}
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    data = _strict(envelope, 4_000_000)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    if type(data) is dict and "readiness" not in data:
        return {"status": "BLOCKED", "reason": "readiness"}
    require(isinstance(now, datetime) and now.utcoffset() is not None, "trusted-clock")
    return _bind(edge_id, data, consumer_phase=consumer_phase, expected_scope=expected_scope,
                 context_bytes=context_bytes, context_digest=context_digest, predicate_value=None, now=now,
                 compiled=compiled, generation_context=context, snapshot=snapshot)


def _network_projection(edge_id, envelope, context, scope, proof, now):
    """Bind a network payload to its project. False means that a v1 payload came without its binding (network_v1_rule)."""
    if envelope["interface_id"] == "network-v2":
        require(envelope["payload"]["scope"] == scope, "network-scope")
    if edge_id not in ("E009", "E010"):
        require(proof is None, "unexpected-network-binding")
        return True
    if proof is None:
        return False
    require(isinstance(proof, dict) and set(proof) == {"network_v2", "receipt", "evidence_ref"}, "network-proof")
    ref = proof["evidence_ref"]
    require(isinstance(ref, str) and ref in envelope["evidence_refs"], "network-proof-ref")
    # The verified evidence record of the trusted context pins the receipt.
    bound = compose_network_v1_binding(envelope["payload"], proof["network_v2"], proof["receipt"],
                                       expected_receipt_digest=context["evidence_catalog"][ref]["sha256"],
                                       expected_scope=scope, now=now)
    require(bound["state_identity"] == envelope["state_identity"]
            and bound["source_commit"] == envelope["source_commit"], "network-origin")
    return True


def bind_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes,
              context_digest, predicate_value=None, now, producer_snapshot_bytes=None, profile_observation=None,
              security_observation=None, delivery_observation=None, egress_vault_observation=None,
              dependency_observation=None, network_binding=None):
    generation = _generation(edge_id)
    require(network_binding is None or edge_id in ("E009", "E010"), "unexpected-network-binding")
    if edge_id in _NOTIFICATION_ROWS or edge_id in DEPENDENT_SOURCE_EDGES or (edge_id in LEGACY_SOURCE_REGISTER and
            (profile_observation is not None or dependency_observation is not None)):
        require(network_binding is None, "unexpected-network-binding")  # its source readback holds the binding
        require(security_observation is delivery_observation is egress_vault_observation is None,
                "unexpected-dependency-argument")
        require(predicate_value is None and consumer_phase == _SOURCE_ROWS[edge_id][3], "dependency-request")
        return _dependent_source_edge({edge_id}, {edge_id: envelope}, {edge_id: producer_snapshot_bytes},
                                      {edge_id: dependency_observation}, profile_observation, expected_scope,
                                      context_bytes, context_digest, now)[edge_id]
    require(dependency_observation is None, "unexpected-dependency-observation")
    if edge_id in EGRESS_VAULT_EDGES:
        require(security_observation is None and delivery_observation is None, "unexpected-observation")
        result = _egress_vault_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                                    context_bytes=context_bytes, context_digest=context_digest, now=now,
                                    producer_snapshot_bytes=producer_snapshot_bytes, predicate_value=predicate_value,
                                    profile_observation=profile_observation, egress_vault_observation=egress_vault_observation)
        if edge_id == "E118" and result["status"] == "READY_OFFLINE":
            return _profile_blocked("egress-vendor-group-required")
        return result
    require(egress_vault_observation is None, "unexpected-egress-vault-observation")
    if edge_id in DELIVERY_EDGES:
        require(security_observation is None, "unexpected-security-observation")
        result = _delivery_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                                context_bytes=context_bytes, context_digest=context_digest, now=now,
                                producer_snapshot_bytes=producer_snapshot_bytes, predicate_value=predicate_value,
                                profile_observation=profile_observation, delivery_observation=delivery_observation)
        if result.pop("_destination", None) == "splunk":
            return _profile_blocked("delivery-group-required")
        return result
    require(delivery_observation is None, "unexpected-delivery-observation")
    if edge_id in SECURITY_EDGES:
        return _security_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                              context_bytes=context_bytes, context_digest=context_digest, now=now,
                              producer_snapshot_bytes=producer_snapshot_bytes, predicate_value=predicate_value,
                              profile_observation=profile_observation, security_observation=security_observation)
    require(security_observation is None, "unexpected-security-observation")
    if edge_id in STORAGE_EDGES:
        result = _storage_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                               context_bytes=context_bytes, context_digest=context_digest, now=now,
                               producer_snapshot_bytes=producer_snapshot_bytes, predicate_value=predicate_value,
                               profile_observation=profile_observation)
        if edge_id in _STORAGE_PAIR and result["status"] == "READY_OFFLINE":
            return _profile_blocked("storage-group-required")
        return result
    require(profile_observation is None, "unexpected-profile-observation")
    if generation:
        return _selection_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                               context_bytes=context_bytes, context_digest=context_digest, now=now,
                               predicate_value=predicate_value, producer_snapshot_bytes=producer_snapshot_bytes)
    require(producer_snapshot_bytes is None, "unexpected-snapshot")
    result = _bind(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                   context_bytes=context_bytes, context_digest=context_digest, predicate_value=predicate_value,
                   now=now, compiled=catalog(), network_binding=network_binding)
    if (edge_id == "E062" and isinstance(expected_scope, dict) and expected_scope.get("environment") == "prod"
            and result["status"] == "READY_OFFLINE"):
        return {"status":"BLOCKED", "reason":"e062-producer-output-required"}
    return result


def _bind(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
          predicate_value, now, compiled, generation_context=None, snapshot=None, network_binding=None):
    edges, versions, roots, check_envelope, check_context, payloads = compiled
    upgraded = generation_context is not None
    require(edge_id not in DEPENDENT_SOURCE_EDGES and edge_id not in EGRESS_VAULT_EDGES and edge_id not in DELIVERY_EDGES and edge_id not in SECURITY_EDGES and edge_id not in STORAGE_EDGES and upgraded == (edge_id in SELECTION_EDGES), "generation-binding-not-registered")
    if not upgraded and isinstance(envelope, dict):
        state = envelope.get("state_identity")
        require(not {"source_tree", "selection_payload_sha256"}.intersection(envelope)
                and not (isinstance(state, dict) and STATE_EXTENSIONS.intersection(state)),
                "generation-binding-not-registered")
    require(edge_id in edges, "unknown-edge")
    edge = edges[edge_id]
    require(edge["consumer"] == consumer_phase, "wrong-consumer-phase")
    if edge["required_when"]:
        if predicate_value is None:
            return {"status": "BLOCKED", "reason": "predicate-unresolved"}
        require(type(predicate_value) is bool, "invalid-predicate")
        if not predicate_value:
            require(envelope is None, "inactive-edge-has-envelope")
            return {"status": "NOT_SELECTED"}
    else:
        require(predicate_value is None, "unexpected-predicate")
    if envelope is None:
        return {"status": "BLOCKED", "reason": "envelope-missing"}
    if context_bytes is None or context_digest is None:
        return {"status": "BLOCKED", "reason": "independent-context-missing"}
    require(isinstance(context_bytes, bytes) and len(context_bytes) <= 4_000_000, "context-size")
    require(hashlib.sha256(context_bytes).hexdigest() == context_digest, "independent-context-digest")
    try:
        context = generation_context
        if not upgraded:
            context = strict_json(context_bytes.decode("utf-8"))
            check_context(context)
        check_envelope(envelope)
        inner = dict(context)
        expected_inner = inner.pop("context_sha256")
        require(digest(inner) == expected_inner, "context-self-digest")
        start, end = instant(envelope["issued_at"]), instant(envelope["expires_at"])
        retrieval, recorded_now = instant(context["retrieved_at"]), instant(context["now"])
    except (fastjsonschema.JsonSchemaException, UnicodeError, ValueError) as exc:
        if isinstance(exc, BindingError):
            raise
        raise BindingError("schema-or-clock") from None
    require(now.tzinfo is not None and retrieval <= recorded_now <= now
            and now - retrieval <= timedelta(minutes=30) and start <= now < end, "stale-or-future-input")
    name = _e062_interface(edge_id, edge, expected_scope)
    if name == "vault-ref-prod-nolock-v2":
        require(versions.get(name) == 2, "e062-interface-version")
    require(name in payloads and name in versions, "unavailable-interface-schema")
    require((envelope["interface_id"], envelope["interface_version"]) == (name, versions[name]), "wrong-interface")
    for role in ("producer", "consumer"):
        phase = edge[role]
        require(envelope[role] == {"root": phase.split(":", 1)[0], "phase": phase}, "wrong-" + role)
    scope = envelope["deployment_scope"]
    require(scope == expected_scope == envelope["resource_scope"], "scope-mismatch")
    require(envelope["evidence_class"] == "OFFLINE", "offline-evidence-required")
    require(envelope["source_commit"] in context["reviewed_commits"], "unreviewed-producer")
    try:
        payloads[name](envelope["payload"])
    except fastjsonschema.JsonSchemaException as exc:
        raise BindingError("payload-schema") from None
    require(digest(envelope["payload"]) == envelope["payload_sha256"], "payload-digest")
    require(same_scope_arns(envelope["payload"], scope), "foreign-payload-arn")
    state = envelope["state_identity"]
    root = envelope["producer"]["root"]
    require(state["root"] == root and state["backend_kind"] in roots[root]["backend_modes"], "state-owner")
    if state["backend_kind"] == "S3":
        require(state["state_key"] == roots[root]["s3_key_template"].format(**scope), "state-key")
    else:
        require(re.fullmatch(r"[a-z0-9_-]+(?:/[a-z0-9_-]+)*/terraform\.tfstate|terraform\.tfstate",
                             state["state_key"]) is not None, "state-key")
    known_state = context["state_registry"].get(root)
    if known_state is None:
        return {"status": "BLOCKED", "reason": "state-identity-missing"}
    require(all(known_state.get(key) == value for key, value in state.items()), "state-identity-changed")
    if upgraded:
        _generation_identity(envelope, context, scope, snapshot)
    pending = sorted(g for g in edge["evidence_gate_ids"] if context["gate_status"].get(g) != "CLOSED")
    if pending or envelope["readiness"] != {"state": "READY", "open_gates": []}:
        return {"status": "BLOCKED", "reason": "readiness", "gates": pending}
    require(state["lineage"] is not None, "absent-state-not-ready")
    subject = {"interface_id": name, "producer": envelope["producer"], "consumer": envelope["consumer"],
               "source_commit": envelope["source_commit"], "payload_sha256": envelope["payload_sha256"]}
    if upgraded:
        subject.update(edge_id=edge_id, interface_version=envelope["interface_version"], scope=scope,
                       state_identity=state, source_tree=envelope["source_tree"])
    approval = context["approvals"].get(envelope["approval_ref"])
    if approval is None or not envelope["evidence_refs"]:
        return {"status": "BLOCKED", "reason": "approval-or-evidence-missing"}
    require(approval["status"] == "APPROVED" and approval["scope"] == scope and approval["subject"] == subject
            and instant(approval["expires_at"]) > now, "approval-scope-or-freshness")
    for ref in envelope["evidence_refs"]:
        item = context["evidence_catalog"].get(ref)
        require(item is not None and item["status"] == "VERIFIED" and item["scope"] == scope
                and item["class"] == "OFFLINE" and item["subject"] == subject and instant(item["expires_at"]) > now,
                "evidence-scope-or-freshness")
    if not _network_projection(edge_id, envelope, context, scope, network_binding, now):
        return {"status": "BLOCKED", "reason": "network-binding-missing"}
    result = {"status": "READY_OFFLINE", "edge": edge_id, "payload": envelope["payload"]}
    if upgraded:
        result.update(activation_permitted=False, source_commit=envelope["source_commit"],
                      source_tree=envelope["source_tree"], payload_sha256=envelope["payload_sha256"],
                      state_identity=state)
    return result


def bind_root(root, phases, scope, envelopes, predicates, *, context_bytes, context_digest, now,
              producer_snapshots=None, profile_observation=None, security_observations=None, delivery_observations=None,
              egress_vault_observations=None, dependency_observations=None, network_bindings=None):
    """Resolve the entire requested phase set against a single inventory."""
    require(type(root) is str and isinstance(phases, (list, tuple)) and all(type(p) is str for p in phases)
            and len(phases) == len(set(phases)) > 0, "invalid-root-selection")
    storage = _STORAGE_PHASES.intersection(phases)
    requested = {eid for eid, row in SECURITY_EDGES.items() if row[2] in phases}
    security = {} if security_observations is None else security_observations
    require(type(security) is dict and set(security) <= requested and (requested or security_observations is None),
            "unexpected-security-observation")
    delivery = {eid for eid, row in DELIVERY_EDGES.items() if row[2] in phases}
    observations = {} if delivery_observations is None else delivery_observations
    require(type(observations) is dict and set(observations) <= delivery
            and (delivery or delivery_observations is None), "unexpected-delivery-observation")
    inbound = {eid for eid, row in EGRESS_VAULT_EDGES.items() if row[2] in phases}
    reviews = {} if egress_vault_observations is None else egress_vault_observations
    require(type(reviews) is dict and set(reviews) <= inbound and (inbound or egress_vault_observations is None),
            "unexpected-egress-vault-observation")
    dependencies = {eid for eid, row in DEPENDENT_SOURCE_EDGES.items() if row[3] in phases}
    dependencies.update(eid for eid, row in _NOTIFICATION_ROWS.items() if row[3] in phases)
    if dependencies or profile_observation is not None or dependency_observations is not None:
        dependencies.update(eid for eid, row in LEGACY_SOURCE_REGISTER.items() if row[3] in phases)
    documents = {} if dependency_observations is None else dependency_observations
    require(type(documents) is dict and set(documents) <= dependencies
            and (dependencies or dependency_observations is None), "unexpected-dependency-observation")
    require(profile_observation is None or storage or requested or delivery or inbound or dependencies, "unexpected-profile-observation")
    anchored_phase = inbound or any(row[1] in phases for row in EGRESS_VAULT_EDGES.values())
    anchored_phase = anchored_phase or dependencies or any(row[2] in phases for row in DEPENDENT_SOURCE_EDGES.values())
    selected = anchored_phase or delivery or "external-services:configured" in phases or requested or any(row[1] in phases for row in SECURITY_EDGES.values()) or storage or "storage:base" in phases or any(
        p.endswith(":selection-bound") or p == PRODUCER["phase"] for p in phases)
    authenticated = None
    if selected:
        if dependencies and (context_bytes is None or context_digest is None):
            return {eid: _profile_blocked("dependency-context-missing") for eid, row in _SOURCE_ROWS.items()
                    if row[3] in phases}
        require(context_bytes is not None and context_digest is not None, "independent-context-missing")
        authenticated = _anchored(context_bytes, context_digest)
        compiled = authenticated[0]
    else:
        compiled = catalog()
    edges, _, roots, *_ = compiled
    require(root in roots, "invalid-root-selection")
    known = {row["consumer"] for row in edges.values()} | {row["producer"] for row in edges.values()}
    require(all(phase in known and phase.split(":", 1)[0] == root for phase in phases), "unknown-root-phase")
    incoming = {edge: row for edge, row in edges.items() if row["consumer"] in phases}
    require(isinstance(envelopes, dict) and set(envelopes) <= incoming.keys(), "unexpected-root-envelope")
    proofs = {} if network_bindings is None else network_bindings
    require(isinstance(proofs, dict) and set(proofs) <= ((incoming.keys() & {"E009", "E010"}) - dependencies),
            "unexpected-network-binding")
    candidates = {row["required_when"] for row in incoming.values() if row["required_when"]}
    require(isinstance(predicates, dict) and set(predicates) <= candidates, "unexpected-root-predicate")
    snapshots = {} if producer_snapshots is None else producer_snapshots
    require(isinstance(snapshots, dict) and set(snapshots) <= (incoming.keys() & (GENERATION_EDGES | dependencies)),
            "unexpected-root-snapshot")
    results = {}
    if dependencies:
        require(not any(incoming[e]["required_when"] in predicates for e in dependencies), "dependency-predicate")
        results = _dependent_source_edge(dependencies, envelopes, snapshots, documents, profile_observation, scope,
                                         context_bytes, context_digest, now, authenticated)
    for edge, row in incoming.items():
        if edge in dependencies:
            continue
        params = dict(consumer_phase=row["consumer"], expected_scope=scope, context_bytes=context_bytes,
                      context_digest=context_digest, predicate_value=predicates.get(row["required_when"]), now=now)
        if edge in EGRESS_VAULT_EDGES:
            require(authenticated is not None, "egress-vault-catalog-required")
            results[edge] = _egress_vault_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                               producer_snapshot_bytes=snapshots.get(edge),
                                               profile_observation=profile_observation,
                                               egress_vault_observation=reviews.get(edge))
        elif edge in DELIVERY_EDGES:
            require(authenticated is not None, "delivery-catalog-required")
            results[edge] = _delivery_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                           producer_snapshot_bytes=snapshots.get(edge),
                                           profile_observation=profile_observation,
                                           delivery_observation=observations.get(edge))
        elif edge in SECURITY_EDGES:
            require(authenticated is not None, "security-catalog-required")
            results[edge] = _security_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                           producer_snapshot_bytes=snapshots.get(edge),
                                           profile_observation=profile_observation,
                                           security_observation=security.get(edge))
        elif edge in STORAGE_EDGES:
            require(authenticated is not None, "storage-catalog-required")
            results[edge] = _storage_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                          profile_observation=profile_observation,
                                          producer_snapshot_bytes=snapshots.get(edge))
        elif _generation(edge):
            require(authenticated is not None, "selection-catalog-required")
            results[edge] = _selection_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                            producer_snapshot_bytes=snapshots.get(edge))
        else:
            results[edge] = _bind(edge, envelopes.get(edge), **params, compiled=compiled,
                                  network_binding=proofs.get(edge))
    if inbound:
        _egress_vault_group(results, inbound, envelopes, observations, reviews)
    if delivery:
        _delivery_group(results, delivery, envelopes)
    if storage:
        _storage_group(results, envelopes)
    if requested and any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for edge in requested:
            if results[edge]["status"] == "READY_OFFLINE":
                results[edge] = _profile_blocked("security-group-incomplete")
    if inbound and any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for edge in inbound:
            if results[edge]["status"] == "READY_OFFLINE":
                results[edge] = _profile_blocked("egress-vault-group-incomplete")
    if dependencies and any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for eid in dependencies:
            if results[eid]["status"] == "READY_OFFLINE":
                results[eid] = _profile_blocked("dependency-group-incomplete")
    return results


def bind_producer_output(edge_id, outputs, envelope, **binding_context):
    """Bind a schema-scoped Terraform output snapshot, with no state access.

    Output data is untrusted and can only corroborate an independently verified
    envelope. Other outputs are ignored and are never returned.
    """
    if edge_id in _NOTIFICATION_ROWS or edge_id in DEPENDENT_SOURCE_EDGES or (edge_id in LEGACY_SOURCE_REGISTER and (
            binding_context.get("profile_observation") is not None or binding_context.get("dependency_observation") is not None)):
        require(set(binding_context) <= {"consumer_phase", "expected_scope", "context_bytes", "context_digest",
                "predicate_value", "now", "profile_observation", "dependency_observation"}, "unexpected-dependency-argument")
        return bind_edge(edge_id, envelope, producer_snapshot_bytes=outputs, **binding_context)
    require(binding_context.get("dependency_observation") is None, "unexpected-dependency-observation")
    if edge_id in EGRESS_VAULT_EDGES:
        require(set(binding_context) <= {"consumer_phase", "expected_scope", "context_bytes", "context_digest",
                                         "predicate_value", "now", "profile_observation", "egress_vault_observation"},
                "unexpected-egress-vault-argument")
        return bind_edge(edge_id, envelope, producer_snapshot_bytes=outputs, **binding_context)
    require(binding_context.get("egress_vault_observation") is None, "unexpected-egress-vault-observation")
    if edge_id in DELIVERY_EDGES:
        require(set(binding_context) <= {"consumer_phase", "expected_scope", "context_bytes", "context_digest",
                                         "predicate_value", "now", "profile_observation", "delivery_observation"},
                "unexpected-delivery-argument")
    else:
        require(binding_context.get("delivery_observation") is None, "unexpected-delivery-observation")
    if edge_id not in SECURITY_EDGES:
        require(binding_context.get("security_observation") is None, "unexpected-security-observation")
    if edge_id not in STORAGE_EDGES and edge_id not in SECURITY_EDGES and edge_id not in DELIVERY_EDGES:
        require(binding_context.get("profile_observation") is None, "unexpected-profile-observation")
    if _generation(edge_id):
        require("producer_snapshot_bytes" not in binding_context, "unexpected-snapshot")
        return bind_edge(edge_id, envelope, producer_snapshot_bytes=outputs, **binding_context)
    registered_view = catalog()
    edges, *_ = registered_view
    require(edge_id in edges, "unknown-edge")
    require(isinstance(outputs, dict), "output-snapshot")
    name = _e062_interface(edge_id, edges[edge_id], binding_context.get("expected_scope"))
    if name not in outputs or outputs[name] is None:
        return {"status": "BLOCKED", "reason": "producer-output-missing"}
    if name == "vault-ref-prod-nolock-v2":
        require(set(binding_context) <= {"consumer_phase", "expected_scope", "context_bytes", "context_digest",
                                         "predicate_value", "now"}, "unexpected-binding-argument")
        receipt = _bind(edge_id, envelope, **{"predicate_value": None, **binding_context}, compiled=registered_view)
    else:
        receipt = bind_edge(edge_id, envelope, **binding_context)
    if receipt["status"] != "READY_OFFLINE":
        return receipt
    require(digest(outputs[name]) == envelope["payload_sha256"], "producer-output-identity")
    return receipt


def bind_regional_rest_origin(snapshots, envelopes, *, expected_scope, context_bytes, context_digest, now):
    """Resolve the three reviewed edges for the REST origin with mTLS selected.

    The result contains reference metadata only. It cannot select policies,
    configure DNS, fetch a certificate value, or activate a distribution.
    """
    required = {"E052": None, "E053": True, "E054": True}
    require(isinstance(snapshots, dict) and isinstance(envelopes, dict)
            and set(snapshots) <= required.keys() and set(envelopes) <= required.keys(), "origin-edge-inventory")
    edges, *_ = catalog()
    blocked, verified = {}, {}
    for edge_id, selected in required.items():
        outcome = bind_producer_output(
            edge_id, snapshots.get(edge_id, {}), envelopes.get(edge_id),
            consumer_phase="edge:origin-ready", expected_scope=expected_scope,
            context_bytes=context_bytes, context_digest=context_digest, predicate_value=selected, now=now,
        )
        if outcome["status"] == "READY_OFFLINE":
            verified[edges[edge_id]["interface_id"]] = outcome["payload"]
        else:
            blocked[edge_id] = outcome["reason"]
    if blocked:
        return {"status": "BLOCKED", "edges": blocked}
    return _regional_origin_metadata(verified, expected_scope)


def _regional_origin_metadata(verified, expected_scope):
    distribution = verified["edge-ref"]
    rest = verified["api-ref"]
    certificate = verified["certificate-ref"]
    account, region = expected_scope["account_id"], expected_scope["region"]
    require(distribution["distribution_arn"]
            == f"arn:aws:cloudfront::{account}:distribution/{distribution['distribution_id']}", "origin-distribution-identity")
    require(bool(rest.get("authorizer_id")), "origin-rest-authorizer-required")
    parameter = "/{project}/{environment}/{region}/pki/backend-client-certificate-arn".format(**expected_scope)
    require(certificate["certificate_parameter_name"] == parameter, "origin-certificate-parameter-scope")
    if certificate["state"] != "READY" or not certificate.get("certificate_arn"):
        return {"status": "BLOCKED", "edges": {"E054": "certificate-not-initialized"}}
    require(re.fullmatch(rf"arn:aws:acm:{region}:{account}:certificate/[0-9a-f]{{8}}-(?:[0-9a-f]{{4}}-){{3}}[0-9a-f]{{12}}",
                         certificate["certificate_arn"]) is not None, "origin-certificate-service")
    certificate_id = certificate["certificate_arn"].rsplit("/", 1)[1]
    if certificate_id == "00000000-0000-0000-0000-000000000000":
        return {"status": "BLOCKED", "edges": {"E054": "certificate-not-initialized"}}
    return {"status": "READY_OFFLINE", "activation": "DRAFT_ONLY", "distribution_id": distribution["distribution_id"],
            "rest_api_id": rest["rest_api_id"], "stage_name": rest["stage_name"], "authorizer_id": rest["authorizer_id"],
            "certificate_parameter_name": parameter, "certificate_parameter_version": certificate["parameter_version"]}


def compose_network_v1_binding(v1, v2, raw_receipt, *, expected_receipt_digest, expected_scope, now):
    """Compose the nonsecret v1/v2 projection from an independently pinned receipt."""
    require(isinstance(raw_receipt, bytes) and len(raw_receipt) <= 128_000, "network-receipt-size")
    require(hashlib.sha256(raw_receipt).hexdigest() == expected_receipt_digest, "network-receipt-digest")
    _, _, _, _, _, payloads = catalog()
    contracts = strict_json((ROOT / "infra/catalog/interfaces/contracts.json").read_text(encoding="utf-8"))
    try:
        payloads["network-v1"](v1)
        payloads["network-v2"](v2)
        receipt = strict_json(raw_receipt.decode("utf-8"))
        require(isinstance(receipt, dict) and set(receipt) == {
            "deployment_scope", "state_identity", "source_commit", "issued_at", "expires_at",
            "v1_payload_sha256", "v2_payload_sha256", "evidence_refs", "readiness",
        }, "network-receipt-shape")
        require(v2["scope"] == expected_scope == receipt["deployment_scope"] and
                v1["scope"] == {k: v for k, v in expected_scope.items() if k != "project"}, "network-scope")
        require(receipt["v1_payload_sha256"] == digest(v1) and receipt["v2_payload_sha256"] == digest(v2),
                "network-payload-digests")
        require(all(v1[k] == v2[k] for k in v1 if k not in ("interface_version", "scope")),
                "network-legacy-projection")
        require(now.tzinfo is not None and instant(receipt["issued_at"]) <= now < instant(receipt["expires_at"]),
                "network-receipt-clock")
        state = receipt["state_identity"]
        if state["backend_kind"] == "S3":
            require(state["state_key"] == "{project}/{environment}/{region}/network/terraform.tfstate".format(**expected_scope), "network-state-key")
        require(state["root"] == "network" and state["lineage"] is not None
                and receipt["readiness"] == "READY" and bool(receipt["evidence_refs"]), "network-evidence")
        bindings = {}
        seen_subnets = set()
        for side in ("private", "public"):
            ids, names, zones = v2[f"{side}_subnet_ids"], v2["subnet_azs"][side], v2["subnet_az_ids"][side]
            require(set(ids) == set(names) == set(zones), "network-subnet-inventory")
            if side == "private":
                require(set(ids) == set(v1["private_route_table_ids_by_subnet"]), "network-private-table-inventory")
            for key, subnet in ids.items():
                require(key not in bindings and subnet not in seen_subnets, "network-duplicate-subnet")
                seen_subnets.add(subnet)
                require(names[key].startswith(expected_scope["region"]), "network-az-scope")
                if side == "private":
                    table = v1["private_route_table_ids_by_subnet"][key]
                    require(table == v1["private_route_table_ids_by_az"].get(names[key]), "network-private-table-scope")
                else:
                    table = v1["public_route_table_id"]
                bindings[key] = {"tier": side, "subnet_id": subnet, "az_name": names[key], "az_id": zones[key],
                                 "route_table_id": table}
        value = {"schema_version": 1, **receipt, "vpc_id": v1["vpc_id"], "subnet_bindings": bindings}
        fastjsonschema.compile(contracts["network_v1_binding_schema"], use_default=False)(value)
    except (fastjsonschema.JsonSchemaException, KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, BindingError):
            raise
        raise BindingError("network-binding-schema") from exc
    return value


# Fixed design, separated from site/identity/retention values supplied by an operator.
KMS_KEY = r"key/[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"
B05_PROFILES = {
    "S1": ({"key_spec": "SYMMETRIC_DEFAULT", "key_origin": "AWS_KMS", "rotate": True, "deletion_days": 30},
           {"key_ref": ("kms", KMS_KEY), "administrator": ("iam", r"role/[A-Za-z0-9+=,.@_/-]+")}),
    "C4": ({"integration": "HTTP_PROXY", "connection_type": "VPC_LINK", "insecure_skip_verification": False,
            "disable_execute_api_endpoint": True},
           {"target": ("elasticloadbalancing", r"loadbalancer/net/[a-zA-Z0-9-]+/[a-f0-9]{16}"),
            "origin_host": (None, r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}")}),
    "O3": ({"condition": "attribute_not_exists(PK)", "approval_ttl": False, "audit_ttl": False},
           {"table": ("dynamodb", r"table/[A-Za-z0-9_.-]{3,255}"), "key_ref": ("kms", KMS_KEY)}),
    "O5": ({"timezone": "America/Toronto", "state": "DISABLED", "target_kind": "standalone-ec2",
            "start": "cron(0 8 ? * MON-FRI *)", "stop": "cron(0 19 ? * MON-FRI *)"},
           {"instance": ("ec2", r"instance/i-[a-f0-9]{17}"), "role": ("iam", r"role/[A-Za-z0-9+=,.@_/-]+")}),
    "O6": ({"existing_resources": "READ_ONLY", "allow_dual_continuous_writer": False},
           {"recovery_key": ("kms", KMS_KEY),
            "source": ("rds", r"db:[a-zA-Z][a-zA-Z0-9-]*"), "retention_days": (None, None)}),
    "A4": ({"access_mode": "IAM_FGAC", "internal_user_database": False, "require_https": True,
            "private": True, "encrypted": True},
           {"master": ("iam", r"role/[A-Za-z0-9+=,.@_/-]+"), "application": ("iam", r"role/[A-Za-z0-9+=,.@_/-]+"),
            "vpc_endpoint": ("ec2", r"vpc-endpoint/vpce-[a-f0-9]{17}"),
            "key_ref": ("kms", KMS_KEY)}),
}


def bind_b05_profile(fu, scope, inputs, *, review_bytes, review_sha256, now):
    """Compile the bounded OFFLINE slice from separately pinned operator readback."""
    require(fu in B05_PROFILES, "b05-unknown-slice")
    design, required_inputs = B05_PROFILES[fu]
    require(isinstance(scope, dict) and set(scope) == {"partition", "account_id", "region", "environment", "project"}
            and scope["partition"] == "aws" and scope["environment"] == "dev" and scope["region"] == "ca-central-1"
            and isinstance(scope["account_id"], str) and re.fullmatch(r"[0-9]{12}", scope["account_id"])
            and isinstance(scope["project"], str) and re.fullmatch(r"[a-z][a-z0-9-]{1,31}", scope["project"]),
            "b05-scope")
    if inputs is None or review_bytes is None or review_sha256 is None:
        return {"status": "BLOCKED", "reason": "b05-operator-or-review-missing"}
    require(isinstance(inputs, dict) and set(inputs) == set(required_inputs), "b05-operator-inputs")
    for field, (service, pattern) in required_inputs.items():
        value = inputs[field]
        if field == "retention_days":
            require(type(value) is int and value > 0, "b05-retention")
            continue
        prefix = ""
        if service:
            region = "" if service == "iam" else scope["region"]
            prefix = f"arn:{scope['partition']}:{service}:{region}:{scope['account_id']}:"
        require(isinstance(value, str) and value.startswith(prefix) and re.fullmatch(pattern, value[len(prefix):]),
                "b05-input-identity:" + field)
    if fu == "A4":
        require(inputs["master"] != inputs["application"], "b05-role-distinction")
    require(isinstance(review_bytes, bytes) and len(review_bytes) < 32768
            and hashlib.sha256(review_bytes).hexdigest() == review_sha256, "b05-protected-digest")
    try:
        review = strict_json(review_bytes.decode())
        require(isinstance(review, dict) and set(review) == {"schema", "decision", "fu", "scope",
                "status", "issued_at", "expires_at", "design_sha256", "operator_inputs_sha256", "unresolved"},
                "b05-protected-record")
        require(review["schema"] == "b05-operator-readback-v1" and review["fu"] == fu
                and review["scope"] == scope and review["design_sha256"] == digest(design)
                and review["operator_inputs_sha256"] == digest(inputs), "b05-review-subject")
        require(now.tzinfo is not None and instant(review["issued_at"]) <= now < instant(review["expires_at"]),
                "b05-review-expiry")
    except (TypeError, UnicodeError, ValueError) as exc:
        if isinstance(exc, BindingError):
            raise
        raise BindingError("b05-review-format") from exc
    if review["status"] != "VERIFIED_OFFLINE" or review["unresolved"] != []:
        return {"status": "BLOCKED", "reason": "b05-review-open"}
    require(isinstance(review["decision"], str) and re.fullmatch(r"OD-[A-Z0-9-]+", review["decision"]),
            "b05-review-decision")
    return {"status": "BOUND_OFFLINE", "activation": "BLOCKED", "design": dict(design),
            "operator_inputs": dict(inputs)}


def bind_effective_b05(fu, scope, inputs, *, review_bytes, review_sha256, now,
                       observation_bytes, observation_sha256):
    """Require a distinct service observation before calling a slice effectively bound."""
    profile = bind_b05_profile(fu, scope, inputs, review_bytes=review_bytes, review_sha256=review_sha256, now=now)
    if profile["status"] != "BOUND_OFFLINE":
        return profile
    require(isinstance(observation_bytes, bytes) and len(observation_bytes) <= 32768
            and hashlib.sha256(observation_bytes).hexdigest() == observation_sha256,
            "b05-observation-digest")
    observed = strict_json(observation_bytes.decode("utf-8"))
    expected = {key: profile["operator_inputs"][key] for key, (service, _) in B05_PROFILES[fu][1].items() if service}
    require(isinstance(observed, dict) and set(observed) == {"fu","scope","issued_at","expires_at","review_sha256",
            "effective_design","effective_inputs","resource_identities","existing_mutation","unresolved"},
            "b05-observation-shape")
    require(observed["fu"] == fu and observed["scope"] == scope and observed["review_sha256"] == review_sha256
            and observed["effective_design"] == profile["design"]
            and digest(observed["effective_design"]) == digest(profile["design"])
            and digest(observed["effective_inputs"]) == digest(inputs)
            and observed["resource_identities"] == expected and observed["existing_mutation"] is False,
            "b05-effective-binding")
    require(instant(observed["issued_at"]) <= now < instant(observed["expires_at"])
            and observed["unresolved"] == [], "b05-observation-open")
    return profile | {"status":"EFFECTIVE_OFFLINE", "observation_sha256":observation_sha256}


# Selected profiles are independent observations. Legacy predicate dispatch and
# the original three catalog anchors deliberately remain separate.
_PROFILE_PATHS = ("infra/catalog/capabilities.json", "infra/catalog/profiles/contracts.json")
_INVENTORY_ONLY = frozenset(("artifactory", "cost-guardrails", "external-services", "storage",
                             "technology-selection", "vault-config"))
_PROFILE_SUBJECT = frozenset(("kind", "scope", "profile_id", "profile_raw_sha256", "profile_sha256",
                              "selection_payload_sha256", "producer_commit", "producer_tree", "state_identity",
                              "consumer_commit", "consumer_tree", "catalog_anchors"))
_BRIDGE = {
    "schema_version": 1,
    "interface_id": "selection-ref",
    "interface_version": 1,
    "authority": "reviewed-scoped-selection-and-independent-profile",
    "derived_assertions": {
        "observability.profile": {
            "selector": "apm",
            "values": {
                "cloudwatch_application_signals": "aws_native",
                "datadog": "datadog",
                "dynatrace": None,
                "new_relic": None,
                "splunk_observability_cloud": None,
                "splunk_appdynamics": None
            },
            "unsupported": "BLOCK_LEGACY_PROFILE"
        },
        "observability.amp": {
            "selector": "metrics_storage",
            "values": {
                "amazon_managed_prometheus": True,
                "self_managed_prometheus": False
            }
        },
        "database.engine": {
            "selector": "relational_database",
            "values": {
                "rds_postgresql": "rds",
                "aurora_postgresql": "aurora"
            }
        }
    },
    "independent_flags": [
        "data.opensearch",
        "security.network_firewall"
    ],
    "selected_predicate_overrides": {
        "managed_argo": {
            "edge_id": "E060",
            "selector": "gitops",
            "equals": "eks_argocd_capability"
        }
    },
    "activation_permitted": False,
    "status": "SOURCE_CONTRACT_ONLY_NO_EXECUTION_AUTHORITY"
}


def _profile_blocked(reason):
    return {"status": "BLOCKED", "activation_permitted": False, "reason": reason}


def _profile_catalog(path, anchor):
    require(type(anchor) is dict and set(anchor) == {"raw_sha256", "canonical_sha256"}
            and all(type(v) is str and re.fullmatch("[0-9a-f]{64}", v) for v in anchor.values()),
            "profile-catalog-anchor")
    with _file(path).open("rb") as stream:
        raw = stream.read(4_000_001)
    require(len(raw) <= 4_000_000 and hashlib.sha256(raw).hexdigest() == anchor["raw_sha256"],
            "profile-catalog-raw")
    document = _strict(raw, 4_000_000)
    require(digest(document) == anchor["canonical_sha256"], "profile-catalog-canonical")
    return document


def _enum_member(value, options):
    return any(type(value) is type(option) and value == option for option in options)


def _profile_shape(profile, catalog, capabilities, scope, payload_digest):
    schema = catalog["selection_profile_v%d_schema" % profile["schema_version"]]
    fastjsonschema.compile(schema, use_default=False)(profile)
    require(type(profile["schema_version"]) is int and profile["schema_version"] in (1, 2)
            and profile["scope"] == scope and profile["selection_payload_sha256"] == payload_digest
            and profile["profile_id"] not in {item["profile_id"] for item in catalog["profiles"]},
            "selection-profile-identity")
    flags = profile["flags"]
    definitions = schema["properties"]["flags"]["properties"]
    require(len(flags) == 28 and flags.keys() == definitions.keys() == capabilities["flags"].keys()
            and all(_enum_member(value, definitions[key]["enum"]) and
                    (value is not None or key == "observability.profile") for key, value in flags.items()),
            "selection-profile-flags")
    groups = profile["capabilities"]
    require(len(groups) == 8 and set(groups) == set(capabilities["capability_groups"]) - {"rule"}
            and all(type(v) is bool for v in groups.values()), "selection-profile-capabilities")
    require(set(catalog["route_catalog_selection"]) == {"stream_to_dag", "stream_to_warehouse"}
            and set(profile["routes"]) <= catalog["route_catalog_selection"].keys(), "selection-profile-routes")


def _profile_inventory(profile, edges, roots, edge_id):
    enabled = set(profile["roots_selected"])
    phases = profile["selected_phases"]
    known = {edge[role] for edge in edges.values() for role in ("producer", "consumer")}
    require(len(enabled) == len(profile["roots_selected"]) and enabled <= roots.keys()
            and PRODUCER["root"] in enabled and PRODUCER["phase"] in phases
            and len(set(phases)) == len(phases) and set(phases) <= known
            and {phase.split(":")[0] for phase in phases} == enabled
            and edges[edge_id]["consumer"] in phases, "selection-profile-inventory")
    for field in ("identity_sources", "root_modes", "backend_modes"):
        require(set(profile[field]) == enabled, "selection-profile-root-map")
    for root in enabled:
        mode = profile["backend_modes"][root]
        require(profile["root_modes"][root] in ("create", "existing") and mode in roots[root]["backend_modes"],
                "selection-profile-mode")
        if root in _INVENTORY_ONLY:
            require(mode == "LOCAL" and profile["identity_sources"][root] == "existing_input",
                    "selection-inventory-root")
    for edge in SELECTION_EDGES:
        phase = edges[edge]["consumer"]
        root = phase.split(":")[0]
        if root in enabled:
            require(phase in phases and phases.index(PRODUCER["phase"]) < phases.index(phase)
                    and not any(p.startswith(root + ":") for p in phases[:phases.index(phase)]),
                    "selection-phase-order")
    for phase in _STORAGE_PHASES.intersection(phases):
        root = phase.split(":")[0]
        earlier = phases[:phases.index(phase)]
        require(("storage:base" not in phases or "storage:base" in earlier)
                and all(p == root + ":selection-bound" for p in earlier if p.startswith(root + ":")),
                "storage-phase-order")
    for eid, (_, producer, consumer, _, _) in SECURITY_EDGES.items():
        if producer in phases:
            before = phases[:phases.index(producer)]
            require("security-baseline:base" in before
                    and (eid != "E112" or "security-baseline:storage-bound" in before), "security-producer-order")
        if consumer in phases:
            before = phases[:phases.index(consumer)]
            require("external-services:selection-bound" in before and (producer not in phases or producer in before),
                    "security-consumer-order")
    configured = "external-services:configured"
    if configured in phases:
        before = phases[:phases.index(configured)]
        require("external-services:selection-bound" in before and all(
            p not in phases or p in before for p in ("external-services:audit-bound",
            "external-services:lake-bound", "external-services:metrics-failure-bound")), "delivery-producer-order")
    for eid, (_, producer, consumer, _, _) in DELIVERY_EDGES.items():
        if consumer not in phases:
            continue
        before = phases[:phases.index(consumer)]
        root = consumer.split(":")[0]
        require(root + ":selection-bound" in before and (producer not in phases or producer in before)
                and (root != "observability" or not {"observability:base", "observability:signals"}.intersection(before))
                and (eid != "E114" or DELIVERY_EDGES["E115"][2] in before), "delivery-consumer-order")

    def ordered(chain):
        indices = [phases.index(p) for p in chain if p in phases]
        require(indices == sorted(indices), "egress-vault-phase-order")

    if "observability:egress-bound" in phases:
        ordered(_EGRESS_CHAIN)
        ordered(("network-protection:selection-bound", "network-protection:firewall"))
        ordered(("external-services:configured", "observability:pagerduty-destination-bound",
                 "observability:egress-bound"))
        for later in ("observability:base", "observability:signals"):
            ordered(("observability:selection-bound", "observability:egress-bound", later))
    if "vault-config:configured" in phases or "platform-addons:vault-bound" in phases:
        ordered(_VAULT_CHAIN + ("platform-addons:workloads",))
        ordered(("vault-config:selection-bound", "vault-config:configured"))
        ordered(("platform-addons:selection-bound", "platform-addons:vault-bound"))
    for key, row in DEPENDENT_SOURCE_EDGES.items():
        if key not in _NOTIFICATION_ROWS:
            ordered(row[2:4])
    for compute, target, reverse in (("E125", "E121", "E128"), ("E126", "E122", "E129"),
                                     ("E127", "E123", "E130"), ("E127", "E123", "E131")):
        ordered(("platform:base", _SOURCE_ROWS[compute][3], _SOURCE_ROWS[target][3], _SOURCE_ROWS[reverse][3]))
    ordered(("api:waf-bound", "api:backend-ready", "edge:origin-ready"))
    ordered(("artifactory:selection-bound", "artifactory:repositories-ready",
             "platform-addons:jfrog-app-bound", "platform-addons:workloads"))
    for row in edges.values():
        if row["producer"] == "storage:base":
            ordered(("storage:base", row["consumer"]))


def _legacy_projection(profile, selection, bridge):
    derived = {}
    for key, rule in bridge["derived_assertions"].items():
        value = rule["values"][selection["or"][rule["selector"]]]
        actual = profile["flags"][key]
        require(type(actual) is type(value) and actual == value, "selection-profile-flag-mismatch")
        derived[key] = value
    return dict(observability_profile=derived["observability.profile"],
                observability_profile_supported=derived["observability.profile"] is not None,
                observability_amp=derived["observability.amp"], database_engine=derived["database.engine"])


def _profile_constraints(profile, selection, legacy, gates):
    flags, caps = profile["flags"], profile["capabilities"]
    roots = set(profile["roots_selected"])
    strict = profile["security_profile"] == "strict"
    firewall = flags["security.network_firewall"]
    blockers = {"Q3_ACTIVATION_PENDING", "B10_PROFILE_ACTIVATION_PENDING", "M2A_PENDING"}
    if strict:
        require(firewall and flags["security.macie"] and flags["security.cluster_signature_verification"]
                and flags["kms_mode"] == "customer_managed", "PV-01")
    if flags["security.exposure_findings_automation"]:
        require(flags["security.securityhub_unified"], "PV-02")
        blockers.add("D10_APPROVAL_PENDING")
    if flags["edge.origin_mtls"]:
        require(flags["edge.cloudfront"] and caps["pki"], "PV-03")
    require(not flags["certificate.origin_mtls_automation"] or flags["edge.origin_mtls"], "PV-04")
    require(not flags["certificate.p0_03_rotation"] or caps["pki"], "PV-05")
    if "observability" in roots:
        if not legacy["observability_profile_supported"]:
            blockers.add("LEGACY_OBSERVABILITY_PROFILE_UNSUPPORTED")
        if legacy["observability_profile"] == "datadog":
            if not firewall:
                blockers.add("LEGACY_DATADOG_FIREWALL_REQUIRED")
            if gates.get("B-09") != "CLOSED":
                blockers.add("B09_PENDING")
    require(flags["k8s.network_policy_mode"] == "np1" and not flags["k8s.vpc_cni_network_policy"], "PV-07")
    baseline = "rds" if profile["scope"]["environment"] == "dev" else "aurora"
    if "database" in roots and legacy["database_engine"] != baseline:
        blockers.add("DATABASE_ENGINE_TRANSITION_REVIEW_REQUIRED")
    if flags["api.v7_backend"] == "private_nlb":
        require(caps["pki"] and "platform" in roots, "PV-09")
    if flags["api.v7_backend"] == "lambda":
        require("serverless-api" in roots, "PV-10")
        blockers.add("EXPLICIT_SERVERLESS_REF_APPROVAL_PENDING")
    if flags["backup.vault_lock_mode"] == "compliance":
        require(strict, "PV-11")
        blockers.add("D13_APPROVAL_PENDING")
    require(not flags["backup.air_gapped_vault"] or strict, "PV-12")
    investigations = flags["observability.investigations"]
    if investigations == "OWNER_DECISION_PENDING":
        blockers.add("INVESTIGATIONS_OWNER_DECISION_PENDING")
    elif investigations is True:
        blockers.add("INVESTIGATIONS_REGION_CAPABILITY_PENDING")
    require((not flags["data.glue_data_quality"] or caps["data_platform"])
            and flags["data.opensearch"] is caps["search_analytics"]
            and flags["compute.ec2_service"] is ("ec2-service" in roots), "PV-14")
    if flags["edge.cloudfront"]:
        require(caps["edge"], "PV-15")
        blockers.add("EDGE_TYPED_REGION_EXCEPTION_PENDING")
    if flags["ebs_csi_persistence"]:
        blockers.add("EBS_SCOPE_APPROVAL_PENDING")

    # Potential VPC routes still need independent transport and firewall evidence.
    choices, optional = selection["or"], selection["optional"]
    route_roots = {"external-services", "network", "network-protection", "observability", "registry",
                   "artifactory", "ops-automation", "platform-addons"}
    if roots & route_roots and (choices["apm"] != "cloudwatch_application_signals"
            or choices["log_analytics"] in ("splunk", "elastic_stack") or choices["ai_search"] == "elasticsearch"
            or choices["siem"] != "unselected" or choices["artifact_registry"] == "jfrog_artifactory"
            or selection["and"]["pagerduty"] or optional["bmc_helix"] or optional["solarwinds_observability"]):
        blockers.add("O23_ROUTE_CONTEXT_REQUIRED")
        if not firewall:
            blockers.add("VPC_FIREWALL_DISABLED_ROUTE_BLOCKED")
    return blockers


def _predicate_status(expression, profile, roots, properties, capabilities, routes):
    """Evaluate every child, even when a false sibling determines the result."""
    reasons = set()
    remaining = 1024

    def pending(reason):
        reasons.add(reason)
        return "BLOCKED"

    def truth(value):
        require(type(value) is bool, "predicate-boolean")
        return "TRUE" if value else "FALSE"

    def evaluate(node, depth):
        nonlocal remaining
        remaining -= 1
        require(depth <= 32 and remaining >= 0 and type(node) is dict and len(node) == 1, "predicate-grammar")
        op, arg = next(iter(node.items()))
        if op == "all":
            require(type(arg) is list and arg, "predicate-all")
            statuses = [evaluate(item, depth + 1) for item in arg]
            if "FALSE" in statuses:
                return "FALSE"
            return "BLOCKED" if "BLOCKED" in statuses else "TRUE"
        if op == "eq":
            require(type(arg) is list and len(arg) == 2 and type(arg[0]) is str, "predicate-eq")
            name, expected = arg
            kind, separator, key = name.partition(":")
            require(separator and expected is not None, "predicate-key")
            if kind == "flag":
                require(key in profile["flags"], "predicate-flag")
                options = properties["flags"]["properties"][key]["enum"]
                actual = profile["flags"][key]
            else:
                require(kind in ("identity_source", "backend_mode") and key in roots, "predicate-root-field")
                field = kind + "s"
                options = properties[field]["additionalProperties"]["enum"]
                actual = profile[field].get(key)
            require(_enum_member(expected, options), "predicate-value")
            if actual is None:
                return pending("LEGACY_OBSERVABILITY_PROFILE_UNSUPPORTED" if kind == "flag"
                               else "ROOT_ASSERTION_MISSING")
            if actual in ("OWNER_DECISION_PENDING", "PENDING", "OPEN", "BLOCKED"):
                return pending("PROFILE_ASSERTION_PENDING")
            return truth(type(actual) is type(expected) and actual == expected)
        require(type(arg) is str, "predicate-atom")
        if op == "sel":
            require(arg in roots, "predicate-root")
            return truth(arg in profile["roots_selected"])
        if op == "cap":
            require(arg != "rule" and arg in profile["capabilities"], "predicate-capability")
            return truth(profile["capabilities"][arg])
        if op == "route":
            require(arg in routes, "predicate-route")
            return pending("TYPED_ROUTE_EVIDENCE_PENDING") if arg in profile["routes"] else "FALSE"
        if op == "approved":
            require(arg == "IFC:explicit-serverless-ref", "predicate-approval")
            return pending("INTERFACE_APPROVAL_PENDING")
        if op == "key_consumer":
            matrix = capabilities["key_consumers"]
            require(arg in roots and arg in matrix and arg != "$comment", "predicate-key-consumer")
            if profile["schema_version"] == 2 and arg in ("observability", "ops-automation"):
                return truth(arg in profile["notification_key_plan"]["key_consumers"])
            if arg == "registry":
                require(matrix[arg].startswith("NEW_PURPOSES_ONLY "), "predicate-registry")
                reasons.add("REGISTRY_NEW_PURPOSES_ONLY")
            else:
                require(matrix[arg] == "OPEN", "predicate-key-contract")
            return pending("TYPED_KEY_CONSUMER_PENDING")
        raise BindingError("predicate-operator")

    status = evaluate(expression, 1)
    return status, sorted(reasons)


def _profile_gates(gates):
    require(type(gates) is list and len(set(gates)) == len(gates)
            and all(type(g) is str and re.fullmatch(r"B-0[1-9]|V-0[12]|VL-01", g) for g in gates),
            "predicate-gates")
    return list(gates)


def _delivery_selected(eid, selection):
    logs = selection["or"]["log_analytics"]
    if eid == "E114":
        return logs == "splunk"
    if eid == "E115":
        return logs in ("splunk", "amazon_opensearch")
    if eid == "E116":
        return selection["or"]["apm"] == "new_relic"
    return eid == "E117" and selection["and"]["pagerduty"] is True


def _dispositions(profile, selection, compiled, context, capabilities, catalog, blockers):
    edges, _, roots = compiled[:3]
    path = CATALOG_PATHS[1]
    dependencies = _profile_catalog(path, context["catalog_anchors"][path])
    rows, predicates = dependencies["phase_edges"], dependencies["predicates"]
    require(len(rows) == 140 and set(edges) == {f"E{i:03}" for i in range(1, 141)}
            and digest({row["edge_id"]: row for row in rows}) == digest(edges)
            and type(predicates) is dict and len(predicates) == 71, "profile-dependencies")
    override = capabilities["selection_bridge"]["selected_predicate_overrides"]["managed_argo"]
    argo = edges[override["edge_id"]]
    require(argo["required_when"] == "managed_argo" and argo["interface_id"] == "argo-readiness"
            and argo["producer"] == "platform-addons:argo-ready"
            and argo["consumer"] == "platform-addons:workloads"
            and argo["evidence_gate_ids"] == ["V-01", "V-02"]
            and predicates["managed_argo"]["expr"] == {"sel": "platform-addons"}, "managed-argo-contract")
    results = {}
    current = profile["schema_version"] == 2
    helix = selection["optional"]["bmc_helix"] is True
    routes = profile.get("notification_key_plan", {}).get("notification_routes", [])
    helix_ready = (current and "eventbridge" in routes and profile["flags"]["security.network_firewall"] is True
                   and profile["flags"]["kms_mode"] == "customer_managed"
                   and {"access:base", "kms:base", "network-protection:firewall", "observability:selection-bound",
                        "ops-automation:selection-bound", "observability:base", "ops-automation:base",
                        "observability:signals", "ops-automation:dispatch"} <= set(profile["selected_phases"])
                   and all(profile["identity_sources"][root] == "access_root" for root in ("observability", "ops-automation")))
    if helix and not helix_ready:
        blockers.add("HELIX_NOTIFICATION_PREREQUISITES_PENDING")
    for name, row in sorted(predicates.items()):
        status, reasons = _predicate_status(row["expr"], profile, roots,
                                           catalog["selection_profile_v1_schema"]["properties"],
                                           capabilities, catalog["route_catalog_selection"])
        if name in ("helix_operations_transport", "helix_adapter_dispatch", "helix_o23_route"):
            status = "FALSE" if not helix else status if helix_ready and status == "TRUE" else "BLOCKED"
        if name == "managed_argo" and selection["or"][override["selector"]] != override["equals"]:
            status = "FALSE"
        results[name] = dict(status=status, reasons=reasons, gates=_profile_gates(row["gates"]))

    phases = set(profile["selected_phases"])
    pagerduty = selection["and"]["pagerduty"] is True
    vault = selection["or"]["secrets_management"] == "hashicorp_vault"
    if (pagerduty and phases.intersection({"observability:base", "observability:signals"})
            and "observability:egress-bound" not in phases):
        blockers.add("O23_EGRESS_BINDING_PENDING")
    if vault and "platform-addons:workloads" in phases and "platform-addons:vault-bound" not in phases:
        blockers.add("VAULT_APP_BINDING_PENDING")
    missing_pair = (selection["or"]["log_analytics"] == "splunk"
                    and DELIVERY_EDGES["E115"][2] in phases and DELIVERY_EDGES["E114"][2] not in phases)
    disposition = {}
    for eid, edge in sorted(edges.items()):
        name = edge["required_when"]
        require(name is None or name in results, "unknown-profile-predicate")
        condition = "TRUE" if name is None else results[name]["status"]
        gates = _profile_gates(edge["evidence_gate_ids"])
        if missing_pair and eid in ("E114", "E115"):
            condition = "BLOCKED"
            status = "BLOCKED_PREDICATE"
            blockers.add("DELIVERY_SELECTION_MISMATCH")
        elif edge["consumer"] not in phases:
            status = "INACTIVE_CONSUMER"
        elif eid in EGRESS_VAULT_EDGES and (
                (eid == "E118" and (not pagerduty or profile["flags"]["security.network_firewall"] is not True))
                or (eid == "E119" and not vault)):
            condition = "BLOCKED"
            status = "BLOCKED_PREDICATE"
            if (eid == "E118" and not pagerduty) or (eid == "E119" and not vault):
                blockers.add("EGRESS_VAULT_SELECTION_MISMATCH")
            if eid == "E118" and profile["flags"]["security.network_firewall"] is not True:
                blockers.add("O23_FIREWALL_REQUIRED")
        elif eid in DELIVERY_EDGES and not _delivery_selected(eid, selection):
            condition = "BLOCKED"
            status = "BLOCKED_PREDICATE"
            blockers.add("DELIVERY_SELECTION_MISMATCH")
        elif condition == "FALSE":
            status = "NOT_SELECTED"
        elif condition == "BLOCKED":
            status = "BLOCKED_PREDICATE"
            blockers.add("DEPENDENCY_PREDICATE_PENDING")
        else:
            if edge["producer"] not in phases:
                status = "BLOCKED_MISSING_PRODUCER"
                blockers.add("DEPENDENCY_PRODUCER_MISSING")
            else:
                status = "REQUIRED_SELECTED"
            if eid not in SELECTION_EDGES:
                blockers.add("DEPENDENT_INTERFACE_BINDING_PENDING")
            if any(context["gate_status"].get(gate) != "CLOSED" for gate in gates):
                blockers.add("DEPENDENCY_EVIDENCE_GATE_PENDING")
        disposition[eid] = dict(status=status, predicate_status=condition, gates=gates)
    if selection["or"]["artifact_registry"] == "jfrog_artifactory" and "platform-addons:workloads" in phases:
        if "platform-addons:jfrog-app-bound" not in phases:
            blockers.add("JFROG_APPLICATION_BINDING_PENDING")
    selected = {k for k, row in disposition.items() if row["status"] == "REQUIRED_SELECTED"}
    for eid in set(DEPENDENT_SOURCE_EDGES) | set(_NOTIFICATION_ROWS):
        row = disposition[eid]
        if row["status"] != "REQUIRED_SELECTED":
            continue
        companions = _source_companions(eid, profile)
        if (not _source_selected(eid, profile, selection) or not companions <= selected
                or (eid in _NOTIFICATION_ROWS and not current)
                or (eid in ("E065", "E067", "E139") and not selected.intersection({"E136", "E137"}))
                or (eid == "E067" and helix and not helix_ready)):
            row.update(status="BLOCKED_PREDICATE", predicate_status="BLOCKED")
            blockers.add("DEPENDENCY_SOURCE_COMPANION_PENDING")
    return results, disposition


def _profile_inputs_for_version(observation):
    version = _strict(observation["profile_bytes"], 131072)["schema_version"]
    require(type(version) is int and version in (1, 2), "profile-version")
    if version == 1:
        return _PROFILE_INPUTS
    raw = observation["notification_inventory_bytes"]
    require(type(raw) is bytes and 0 < len(raw) <= 4_000_000
            and hashlib.sha256(raw).hexdigest() == _sec_hash(observation["notification_inventory_raw_sha256"]),
            "profile-inventory-anchor")
    return _PROFILE_INPUTS | _NOTIFICATION_INPUTS


def _notification_inventory(profile, selection, inventory, context, evidence, commit, tree):
    _sec_shape(inventory, "schema_version scope selection_payload_sha256 consumer_commit consumer_tree notification_routes roots")
    _sec_limits(inventory)
    scope = profile["scope"]
    plan = profile["notification_key_plan"]
    routes = plan["notification_routes"]
    helix = selection["optional"]["bmc_helix"]
    require(type(inventory["schema_version"]) is int and inventory["schema_version"] == 1
            and inventory["scope"] == scope and inventory["selection_payload_sha256"] == profile["selection_payload_sha256"]
            and (inventory["consumer_commit"], inventory["consumer_tree"]) == (commit, tree)
            and inventory["notification_routes"] == routes == sorted(set(routes))
            and scope["account_id"] not in ("000000000000", "123456789012", "111122223333")
            and scope["project"] not in ("project", "myproj"), "notification-inventory")
    require(set(routes) <= {"sns", "eventbridge"}, "notification-route-kind")
    roots = inventory["roots"]
    require(roots.keys() == {"observability", "ops-automation"}.intersection(profile["roots_selected"])
            and (not routes or "observability" in roots), "notification-roots")
    consumers = {}
    hashes = {record["sha256"] for record in evidence}

    def observed(item, fields):
        _sec_shape(item, fields + " configuration_sha256")
        require(_sec_hash(item["configuration_sha256"]) in hashes, "configuration-evidence")

    for name, row in roots.items():
        _sec_shape(row, "root_id source_commit source_tree configuration_projection configuration_projection_sha256 "
                   "resource_purposes producer_state_identity")
        conf = row["configuration_projection"]
        require(row["root_id"] == name and row["source_commit"] in context["reviewed_commits"]
                and context["reviewed_commit_trees"][row["source_commit"]] == row["source_tree"]
                and row["producer_state_identity"]["backend_kind"] == "LOCAL"
                and digest(context["state_registry"][name]) == digest(row["producer_state_identity"])
                and digest(conf) == row["configuration_projection_sha256"], "notification-generation")
        purposes = set()
        if name == "observability":
            optional = "cloudwatch_observability_addon amp_ingest_identity amp_query_identity managed_grafana log_analytics_collection"
            _sec_shape(conf, "alarm_topic_design observability_signal_design event_integration_adapter configuration "
                       "log_stream_forwarder " + optional)
            topic, signal = conf["alarm_topic_design"], conf["observability_signal_design"]
            require((topic is not None) == ("sns" in routes), "notification-topic")
            if topic is not None:
                observed(topic, "topic_name signal_id")
                require(topic["signal_id"] == _PRIMARY_SIGNAL and signal is not None
                        and type(topic["topic_name"]) is str and 1 <= len(topic["topic_name"]) <= 80
                        and topic["topic_name"] != scope["project"] + "-dev-eventbus-ops", "notification-topic-owner")
                require(re.fullmatch(re.escape(scope["project"]) + r"-dev-[A-Za-z0-9_-]{1,220}",
                                     topic["topic_name"]), "notification-topic-name")
                purposes.add("obs.alarm-topic")
            if signal is not None:
                observed(signal, "name namespace metric_name dimensions threshold suppressor_arn")
                require(signal["name"].startswith(scope["project"] + "-dev-") and signal["namespace"]
                        and signal["metric_name"] and type(signal["dimensions"]) is dict
                        and type(signal["threshold"]) is int, "notification-metric")
                dimensions = signal["dimensions"]
                labels = [signal["namespace"], signal["metric_name"], *dimensions, *dimensions.values()]
                alarm = "arn:aws:cloudwatch:ca-central-1:" + scope["account_id"] + ":alarm:"
                require(len(dimensions) <= 30 and all(type(v) is str and re.fullmatch(r"[!-~][ -~]{0,254}", v)
                                                      for v in labels)
                        and re.fullmatch(re.escape(scope["project"]) + r"-dev-[A-Za-z0-9_-]{1,220}", signal["name"])
                        and len(alarm + signal["name"] + "-composite") <= 255, "notification-signal-shape")
                suppressor = signal["suppressor_arn"]
                require(type(suppressor) is str
                        and re.fullmatch(re.escape(alarm) + r"[A-Za-z0-9_.-]{1,255}", suppressor)
                        and suppressor not in (alarm + signal["name"], alarm + signal["name"] + "-composite"),
                        "notification-suppressor-design")
                if helix:
                    require(not set(_fault_sources(scope)).intersection({alarm + signal["name"],
                                alarm + signal["name"] + "-composite", suppressor}), "signal-fault-publisher-overlap")
            adapters = conf["event_integration_adapter"]
            if adapters is None:
                adapters = {}
            require(type(adapters) is dict and ("helix" in adapters) == helix, "notification-adapter")
            if set(adapters) - {"helix"} or any(conf[k] is not None for k in optional.split()) or (
                    conf["configuration"] is not None or conf["log_stream_forwarder"] not in (None, {})):
                return False
            if helix:
                adapter = adapters["helix"]
                observed(adapter, "delivery_mode source_topic_arns source_event_rule_arns alarm_topic_arn queue_kms_key_arn "
                         "table_kms_key_arn log_kms_key_arn destination_host secret_metadata_sha256")
                require(adapter["delivery_mode"] == "bmc_helix_v2" and adapter["source_topic_arns"] == []
                        and adapter["source_event_rule_arns"] == [_helix_rules(scope)[1]] and signal is not None, "helix-source")
                purposes.update(("obs.helix.events", "obs.helix.processing-dlq", "obs.helix.lifecycle", "obs.helix.function-logs"))
        else:
            _sec_shape(conf, "operations_design ssm_runbooks")
            if conf["ssm_runbooks"] is not None:
                return False
            ops = conf["operations_design"]
            if ops is not None:
                _sec_shape(ops, "events tables policy_store readback_workflow maintenance developer_schedule")
                require(type(ops["developer_schedule"]) is bool, "notification-schedule")
                if ops["developer_schedule"] or ops["maintenance"] is not None:
                    return False
                if ops["events"] is not None:
                    observed(ops["events"], "name retention_days sources pipe")
                    if ops["events"]["pipe"] is not None:
                        return False
                    purposes.update(("ops.event-bus", "ops.event-archive", "ops.transport-dlq", "ops.notification-topic"))
                if ops["tables"] is not None:
                    observed(ops["tables"], "approved_pitr_days")
                    purposes.update("ops.table." + key for key in ("findings", "operations", "analysis", "idempotency"))
                if ops["policy_store"] is not None:
                    observed(ops["policy_store"], "application_name environment_name profile_name")
                if ops["readback_workflow"] is not None:
                    observed(ops["readback_workflow"], "name role_key definition_sha256")
                    purposes.add("ops.readback-workflow")
        require(row["resource_purposes"] == sorted(purposes), "notification-purposes")
        if purposes:
            if profile["flags"]["kms_mode"] != "customer_managed" or "kms" not in profile["roots_selected"]:
                return False
            consumers[name] = dict(source_inventory_sha256=digest(row), purposes=sorted(purposes))
    if helix:
        require("eventbridge" in routes and "ops.notification-topic" in consumers["ops-automation"]["purposes"]
                and "obs.helix.events" in consumers["observability"]["purposes"], "helix-routing")
    _sec_exact(plan["key_consumers"], consumers)
    return True


@_boundary
def bind_selection_profile(*, expected_scope, edge_id, envelope_bytes, producer_snapshot_bytes,
                           context_bytes, context_digest, profile_bytes, profile_approval_ref,
                           profile_evidence_refs, consumer_commit, consumer_tree, now,
                           notification_inventory_bytes=_MISSING, notification_inventory_raw_sha256=_MISSING):
    """Compare an independently acquired profile and selection. No execution or receipt."""
    require(type(edge_id) is str and edge_id in SELECTION_EDGES, "profile-edge")
    if any(value is None for value in (envelope_bytes, producer_snapshot_bytes, context_bytes, context_digest,
                                       profile_bytes, profile_approval_ref, profile_evidence_refs,
                                       consumer_commit, consumer_tree, now)):
        return _profile_blocked("profile-observation-missing")
    require(type(expected_scope) is dict and isinstance(now, datetime) and now.utcoffset() is not None,
            "profile-scope-clock")
    if expected_scope.get("environment") in ("stg", "prod"):
        return _profile_blocked("selection-environment-unregistered")
    compiled, context = _anchored(context_bytes, context_digest)
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30),
            "profile-clock")
    phase = compiled[0][edge_id]["consumer"]
    binding = bind_edge(edge_id, envelope_bytes, consumer_phase=phase, expected_scope=expected_scope,
                        context_bytes=context_bytes, context_digest=context_digest, predicate_value=None,
                        now=now, producer_snapshot_bytes=producer_snapshot_bytes)
    if binding["status"] == "BLOCKED":
        return _profile_blocked("selection-binding-blocked")
    payload = binding["payload"]
    require(binding["status"] == "READY_OFFLINE" and binding["activation_permitted"] is False
            and binding["edge"] == edge_id and binding["payload_sha256"] == digest(payload)
            and payload["scope"] == expected_scope and expected_scope["environment"] == "dev",
            "profile-selection-binding")
    require(all(type(value) is str and re.fullmatch("[0-9a-f]{40}", value)
                for value in (consumer_commit, consumer_tree)), "profile-consumer-source")
    if consumer_commit not in context["reviewed_commits"] or consumer_commit not in context["reviewed_commit_trees"]:
        return _profile_blocked("profile-consumer-unreviewed")
    require(context["reviewed_commit_trees"][consumer_commit] == consumer_tree, "profile-consumer-tree")

    envelope = _strict(envelope_bytes, 4_000_000)
    require(type(profile_evidence_refs) is list and 1 <= len(profile_evidence_refs) <= 128, "profile-evidence")
    refs = [profile_approval_ref, *profile_evidence_refs]
    require(all(type(r) is str and 0 < len(r) <= 128 and r.isprintable() for r in refs)
            and len(refs) == len(set(refs))
            and set(refs).isdisjoint([envelope["approval_ref"], *envelope["evidence_refs"]]), "profile-refs")
    approval = context["approvals"].get(profile_approval_ref)
    evidence = [context["evidence_catalog"].get(ref) for ref in profile_evidence_refs]
    if approval is None or any(record is None for record in evidence):
        return _profile_blocked("profile-record-missing")
    require(approval["status"] == "APPROVED" and all(record["class"] == "OFFLINE"
            and record["status"] == "VERIFIED" and re.fullmatch("[0-9a-f]{64}", record["sha256"])
            for record in evidence), "profile-record-status")
    subject = approval["subject"]
    profile = _strict(profile_bytes, 131072)
    version = profile["schema_version"]
    require(type(version) is int and version in (1, 2), "profile-version")
    inventory, extra = None, {}
    if version == 2:
        inventory_bytes = notification_inventory_bytes
        require(type(inventory_bytes) is bytes and 0 < len(inventory_bytes) <= 4_000_000
                and hashlib.sha256(inventory_bytes).hexdigest() == _sec_hash(notification_inventory_raw_sha256),
                "profile-inventory")
        inventory = _strict(inventory_bytes, 4_000_000)
        extra = dict(notification_inventory_raw_sha256=notification_inventory_raw_sha256,
                     notification_inventory_sha256=digest(inventory))
        hashes = [record["sha256"] for record in evidence]
        profile_hash = hashlib.sha256(profile_bytes).hexdigest()
        require(profile_hash != notification_inventory_raw_sha256
                and hashes.count(profile_hash) == hashes.count(notification_inventory_raw_sha256) == 1,
                "profile-inventory-evidence")
    else:
        require(notification_inventory_bytes is notification_inventory_raw_sha256 is _MISSING, "unexpected-notification-inventory")
    require(type(subject) is dict and set(subject) == _PROFILE_SUBJECT | set(extra)
            and subject["kind"] == f"selection-profile-offline-v{version}", "profile-subject")
    for record in (approval, *evidence):
        require(record["scope"] == expected_scope and instant(record["expires_at"]) > now
                and digest(record["subject"]) == digest(subject), "profile-record-binding")
    anchors = subject["catalog_anchors"]
    require(type(anchors) is dict and set(anchors) == set(_PROFILE_PATHS), "profile-anchors")
    capabilities, catalog = (_profile_catalog(path, anchors[path]) for path in _PROFILE_PATHS)
    bridge = capabilities["selection_bridge"]
    require(digest(bridge) == digest(_BRIDGE), "profile-bridge")
    _profile_shape(profile, catalog, capabilities, expected_scope, binding["payload_sha256"])
    expected = dict(kind=subject["kind"], **extra, scope=expected_scope, profile_id=profile["profile_id"],
                    profile_raw_sha256=hashlib.sha256(profile_bytes).hexdigest(), profile_sha256=digest(profile),
                    selection_payload_sha256=binding["payload_sha256"], producer_commit=binding["source_commit"],
                    producer_tree=binding["source_tree"], state_identity=binding["state_identity"],
                    consumer_commit=consumer_commit, consumer_tree=consumer_tree, catalog_anchors=anchors)
    require(digest(expected) == digest(subject), "profile-subject-mismatch")
    selection = payload["selection"]
    legacy = _legacy_projection(profile, selection, bridge)
    _profile_inventory(profile, compiled[0], compiled[2], edge_id)
    blockers = _profile_constraints(profile, selection, legacy, context["gate_status"])
    if "external-services" in profile["roots_selected"]:
        siem = selection["or"]["siem"]
        if siem == "elastic_security" and "external-services:lake-bound" not in profile["selected_phases"]:
            blockers.add("SECURITY_LAKE_BINDING_PHASE_REQUIRED")
        if siem in ("splunk_enterprise_security", "sumo_logic_cloud_siem", "datadog_cloud_siem"):
            blockers.add("SECURITY_LAKE_VENDOR_ROUTE_PENDING")
        if "external-services:audit-bound" in profile["selected_phases"]:
            blockers.add("SUMO_COMPLEMENTARY_SOURCE_DISJOINT_EVIDENCE_PENDING")
    if version == 2:
        if not _notification_inventory(profile, selection, inventory, context, evidence, consumer_commit, consumer_tree):
            return _profile_blocked("TYPED_KEY_CONSUMER_UNSUPPORTED")
        extra.update(notification_key_plan=deepcopy(profile["notification_key_plan"]))
    predicates, edges = _dispositions(profile, selection, compiled, context, capabilities, catalog, blockers)
    return dict(status="PROFILE_BOUND_OFFLINE", activation_permitted=False,
                profile_binding_sha256=digest(expected), profile_sha256=expected["profile_sha256"],
                selection_payload_sha256=binding["payload_sha256"], consumer_commit=consumer_commit,
                consumer_tree=consumer_tree, legacy_projection=legacy, roots_selected=list(profile["roots_selected"]),
                selected_phases=list(profile["selected_phases"]), capabilities=dict(profile["capabilities"]),
                predicates=predicates, edges=edges, blockers=sorted(blockers), **extra)


# Storage outputs describe configuration only. The independent observer must
# establish actual ownership, policy, source and state generation provenance.
_STORAGE_DOMAINS = {"audit": "logs", "app-data": "data", "data-raw": "data", "data-processed": "data",
                    "data-artifacts": "data", "mtls-truststore": "security"}
_UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
_PROFILE_INPUTS = frozenset(("edge_id", "envelope_bytes", "producer_snapshot_bytes", "profile_bytes",
                             "profile_approval_ref", "profile_evidence_refs", "consumer_commit", "consumer_tree"))


def _storage_bucket(bucket, prefix, purpose):
    name = bucket["bucket_name"]
    require(name == prefix + "-s3-" + purpose and bucket["bucket_arn"] == "arn:aws:s3:::" + name,
            "storage-bucket-identity")


def _storage_key(arn, account):
    require(re.fullmatch("arn:aws:kms:ca-central-1:" + account + ":key/" + _UUID, arn), "storage-logs-key")


def _inventory_payload(payload, prefix, account):
    buckets = payload["buckets"]
    failures = payload["failure_delivery_bindings"]
    domains = dict(_STORAGE_DOMAINS)
    if failures:
        domains["delivery-failures"] = "logs"
    require(payload["kms_domain_by_purpose"] == domains and set(buckets) == set(domains) | {"access-logs"},
            "storage-purpose-inventory")
    for purpose, bucket in buckets.items():
        _storage_bucket(bucket, prefix, purpose)
    require(all(len({item[key] for item in buckets.values()}) == len(buckets)
                for key in ("bucket_name", "bucket_arn")), "storage-duplicate-bucket")
    require(set(failures) <= {"logs", "siem", "nr-metrics"}
            and len({item["kms_key_arn"] for item in failures.values()}) <= 1
            and len({item["role_arn"] for item in failures.values()}) == len(failures), "storage-failure-routes")
    for route, item in failures.items():
        _storage_key(item["kms_key_arn"], account)
        require(item["bucket_arn"] == buckets["delivery-failures"]["bucket_arn"]
                and item["role_arn"] == f"arn:aws:iam::{account}:role/{prefix}-role-firehose-{route}"
                and item["prefix"] == (prefix + "/nr-metrics" if route == "nr-metrics" else route),
                "storage-failure-destination")


def _audit_payload(payload, prefix, account):
    audit = payload["audit"]
    _storage_bucket(audit, prefix, "audit")
    _storage_key(audit["kms_key_arn"], account)
    lock = audit["object_lock"]
    if lock is not None:
        require(type(lock["days"]) is int and lock["days"] >= 1 and payload["scope"]["environment"] != "dev",
                "audit-retention")
    require(payload["activation_permitted"] is False and audit["config_destination_compatible"] is (lock is None)
            and audit["encryption"] == "kms" and audit["s3_key_prefix"] == "", "audit-configuration")
    require(audit["config_source_arns"] in ([], [f"arn:aws:config:ca-central-1:{account}:*"]),
            "audit-config-source")
    trails = audit["trail_arns"]
    require(trails == sorted(set(trails)) and len(trails) <= 128, "audit-trail-inventory")
    for arn in trails:
        match = re.fullmatch(f"arn:aws:cloudtrail:ca-central-1:{account}:trail/"
                             r"([A-Za-z0-9][A-Za-z0-9._-]{1,126}[A-Za-z0-9])", arn)
        require(match and not re.search(r"[._-]{2}", match[1])
                and not re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", match[1]), "audit-trail-name")


def _storage_projection(name, payload, scope, validators):
    validators[name](payload)
    require(type(payload["schema_version"]) is int and payload["schema_version"] == 1
            and payload["status"] == "BLOCKED" and payload["scope"] == scope
            and same_scope_arns(payload, scope), "storage-payload")
    prefix = scope["project"] + "-" + scope["environment"]
    if name == "audit-delivery-ref":
        _audit_payload(payload, prefix, scope["account_id"])
        return deepcopy(payload)
    _inventory_payload(payload, prefix, scope["account_id"])
    return {key: deepcopy(payload[key]) for key in
            ("schema_version", "status", "scope", "buckets", "kms_domain_by_purpose")}


def _storage_origin(data, scope, context):
    commit, tree = data["source_commit"], data["source_tree"]
    require(all(type(v) is str and re.fullmatch("[0-9a-f]{40}", v) for v in (commit, tree))
            and commit in context["reviewed_commits"] and context["reviewed_commit_trees"].get(commit) == tree,
            "storage-source")
    state = data["state_identity"]
    require(set(state) == {"root", "backend_kind", "state_key", "lineage", "serial", "scope", "backend_identity"}
            and state["root"] == "storage" and state["backend_kind"] == "LOCAL"
            and state["state_key"] == "terraform.tfstate" and state["scope"] == scope
            and re.fullmatch(_UUID, state["lineage"] or "")
            and type(state["serial"]) is int and state["serial"] >= 0, "storage-state")
    slot = state["backend_identity"]
    require(len(slot) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/storage/terraform\.tfstate", slot)
        and not {".", ".."}.intersection(slot.split("/")), "storage-backend")
    require(digest(context["state_registry"].get("storage")) == digest(state), "storage-state-registry")


def _storage_refs(data):
    refs = [data["approval_ref"], *data["evidence_refs"]]
    require(2 <= len(refs) <= 129 and all(type(v) is str and 0 < len(v) <= 128 and v.isprintable() for v in refs)
            and len(set(refs)) == len(refs), "storage-refs")
    return set(refs)


def _storage_records(data, observation, context, subject, now):
    selected = _strict(observation["envelope_bytes"], 4_000_000)
    reserved = {observation["profile_approval_ref"], *observation["profile_evidence_refs"],
                selected["approval_ref"], *selected["evidence_refs"]}
    require(_storage_refs(data).isdisjoint(reserved), "storage-reference-reuse")
    approval = context["approvals"].get(data["approval_ref"])
    evidence = [context["evidence_catalog"].get(ref) for ref in data["evidence_refs"]]
    for record in (approval, *evidence):
        if record is None:
            continue
        require(record["scope"] == subject["scope"] and digest(record["subject"]) == digest(subject)
                and instant(record["expires_at"]) > now, "storage-record-binding")
        if record is approval:
            require(record["status"] == "APPROVED", "storage-approval")
        else:
            require(record["class"] == "OFFLINE" and record["status"] == "VERIFIED"
                    and re.fullmatch("[0-9a-f]{64}", record["sha256"]), "storage-evidence")
    return approval is not None and all(record is not None for record in evidence)


def _storage_profile(edge_id, phase, observation, scope, context_bytes, context_digest, now):
    require(type(observation) is dict and set(observation) == _profile_inputs_for_version(observation)
            and observation["edge_id"] in SELECTION_EDGES
            and (edge_id == "E109" or observation["edge_id"] == _STORAGE_SELECTION[edge_id])
            and all(type(observation[k]) is bytes for k in ("envelope_bytes", "producer_snapshot_bytes", "profile_bytes"))
            and type(observation["profile_evidence_refs"]) is list
            and all(type(observation[k]) is str for k in ("profile_approval_ref", "consumer_commit", "consumer_tree")),
            "storage-profile-observation")
    profile = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                     now=now, **observation)
    if profile["status"] == "BLOCKED":
        return None
    row = profile["edges"][edge_id]
    require(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False
            and {"storage", phase.split(":")[0]} <= set(profile["roots_selected"])
            and {"storage:base", phase} <= set(profile["selected_phases"])
            and row["status"] == "REQUIRED_SELECTED" and row["predicate_status"] == "TRUE",
            "storage-profile-phase")
    return profile


@_boundary
def _storage_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                  predicate_value, now, producer_snapshot_bytes, profile_observation, authenticated=None):
    """Compare a named output and its projected input, never authorize a write."""
    name, producer, phase, output, variable = STORAGE_EDGES[edge_id]
    require(predicate_value is None and phase == consumer_phase, "storage-request")
    if envelope is None or context_bytes is None or context_digest is None or producer_snapshot_bytes is None:
        return _profile_blocked("storage-observation-missing")
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    data = _strict(envelope, 4_000_000)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    require(type(snapshot) is dict and set(snapshot) <= {output}, "storage-snapshot")
    candidate = snapshot.get(output)
    if candidate is None or candidate == {}:
        return _profile_blocked("storage-output-missing")
    require(type(candidate) is dict, "storage-output-shape")
    if (name == "storage-ref" and candidate.get("buckets") == {}) or (
            name == "audit-delivery-ref" and "audit" in candidate and candidate["audit"] is None):
        return _profile_blocked("storage-output-empty")
    require(type(data) is dict, "storage-envelope")
    if any(key not in data for key in ("approval_ref", "evidence_refs", "readiness")):
        return _profile_blocked("storage-readiness-missing")
    compiled[3](data)
    scope = expected_scope
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == 1
            and data["interface_id"] == name and data["producer"] == {"root": "storage", "phase": producer}
            and data["consumer"] == {"root": phase.split(":")[0], "phase": phase}
            and data["deployment_scope"] == data["resource_scope"] == scope
            and scope["region"] == "ca-central-1" and scope["partition"] == "aws"
            and data["evidence_class"] == "OFFLINE", "storage-envelope-binding")
    require(isinstance(now, datetime) and now.utcoffset() is not None, "storage-clock")
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30)
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "storage-freshness")
    payload = data["payload"]
    require(candidate == payload and digest(candidate) == digest(payload) == data["payload_sha256"],
            "storage-snapshot-identity")
    # Canonical identity includes types. Validate the same observed value for both sources.
    value = _storage_projection(name, payload, scope, compiled[5])
    if scope["environment"] != "dev":
        return _profile_blocked("storage-environment-unregistered")
    _storage_origin(data, scope, context)
    selection = data["selection_payload_sha256"]
    require(re.fullmatch("[0-9a-f]{64}", selection)
            and selection == context["selection_anchors"][digest(scope)]["payload_sha256"], "storage-selection")
    if profile_observation is None:
        return _profile_blocked("storage-profile-missing")
    profile = _storage_profile(edge_id, phase, profile_observation, scope, context_bytes, context_digest, now)
    if profile is None:
        return _profile_blocked("storage-profile-blocked")
    require(selection == profile["selection_payload_sha256"], "storage-selection-generation")
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(g) != "CLOSED" for g in compiled[0][edge_id]["evidence_gate_ids"])):
        return _profile_blocked("storage-readiness")
    if not data["evidence_refs"]:
        return _profile_blocked("storage-evidence-missing")
    identity = {k: data[k] for k in ("source_commit", "source_tree", "payload_sha256",
                                     "state_identity", "selection_payload_sha256")}
    identity.update({k: profile[k] for k in ("profile_binding_sha256", "consumer_commit", "consumer_tree")})
    identity.update(input_name=variable, input_sha256=digest(value))
    subject = dict(kind="storage-input-offline-v1", edge_id=edge_id, interface_id=name, interface_version=1,
                   producer=data["producer"], consumer=data["consumer"], scope=scope,
                   snapshot_raw_sha256=hashlib.sha256(producer_snapshot_bytes).hexdigest(), **identity)
    if not _storage_records(data, profile_observation, context, subject, now):
        return _profile_blocked("storage-record-missing")
    return dict(status="READY_OFFLINE", activation_permitted=False, edge=edge_id, payload=payload,
                input_value=value, **identity)


@_boundary
def _storage_group(results, envelopes):
    """Do not release either security input in isolation or across generations."""
    if _STORAGE_PAIR.intersection(results):
        if any(results[edge]["status"] != "READY_OFFLINE" for edge in _STORAGE_PAIR):
            for edge in _STORAGE_PAIR:
                results[edge] = _profile_blocked("storage-group-incomplete")
            return
        inventory, delivery = results["E107"], results["E108"]
        require(all(digest(inventory[key]) == digest(delivery[key]) for key in (
            "source_commit", "source_tree", "state_identity", "selection_payload_sha256",
            "profile_binding_sha256", "consumer_commit", "consumer_tree")), "storage-group-generation")
        storage, audit = inventory["payload"], delivery["payload"]["audit"]
        require(storage["scope"] == delivery["payload"]["scope"]
                and all(storage["buckets"]["audit"][k] == audit[k] for k in ("bucket_name", "bucket_arn"))
                and all(item["kms_key_arn"] == audit["kms_key_arn"]
                        for item in storage["failure_delivery_bindings"].values()), "storage-group-audit")
        first, second = (_storage_refs(_strict(envelopes[e], 4_000_000)) for e in ("E107", "E108"))
        require(first.isdisjoint(second), "storage-group-reference-reuse")

    # A mixed request must not expose projections while a required sibling is blocked.
    if any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for edge in results.keys() & STORAGE_EDGES.keys():
            if results[edge]["status"] == "READY_OFFLINE":
                results[edge] = _profile_blocked("storage-group-incomplete")


# These comparisons consume independent observations only. They never acquire
# state, enable logging, register a subscriber or authorize vendor ingestion.
def _security_origin(data, scope, context):
    commit, tree = data["source_commit"], data["source_tree"]
    require(all(type(v) is str and re.fullmatch("[0-9a-f]{40}", v) for v in (commit, tree))
            and commit in context["reviewed_commits"] and context["reviewed_commit_trees"].get(commit) == tree,
            "security-source")
    state = data["state_identity"]
    require(set(state) == {"root", "backend_kind", "state_key", "lineage", "serial", "scope", "backend_identity"}
            and state["root"] == "security-baseline" and state["backend_kind"] == "LOCAL"
            and state["state_key"] == "terraform.tfstate" and state["scope"] == scope
            and re.fullmatch(_UUID, state["lineage"] or "")
            and type(state["serial"]) is int and state["serial"] >= 0, "security-state")
    slot = state["backend_identity"]
    require(len(slot) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/security-baseline/terraform\.tfstate", slot)
        and not {".", ".."}.intersection(slot.split("/")), "security-state-slot")
    require(digest(context["state_registry"]["security-baseline"]) == digest(state), "security-state-registry")


def _security_profile_input(observation, eid):
    require(type(observation) is dict and set(observation) == _profile_inputs_for_version(observation) and observation["edge_id"] == eid
            and all(type(observation[k]) is bytes for k in ("envelope_bytes", "producer_snapshot_bytes", "profile_bytes"))
            and type(observation["profile_evidence_refs"]) is list
            and all(type(observation[k]) is str for k in ("profile_approval_ref", "consumer_commit", "consumer_tree")),
            "security-profile-input")


def _security_profile(edge_id, observation, scope, context_bytes, context_digest, now):
    _security_profile_input(observation, "E097")
    profile = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                     now=now, **observation)
    if profile["status"] == "BLOCKED":
        return None, None
    require(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False,
            "security-profile")
    _, producer, consumer, _, _ = SECURITY_EDGES[edge_id]
    row = profile["edges"][edge_id]
    if not ({"external-services", "security-baseline"} <= set(profile["roots_selected"])
            and {producer, consumer} <= set(profile["selected_phases"])
            and row["status"] == "REQUIRED_SELECTED" and row["predicate_status"] == "TRUE"):
        return None, None
    reference = _strict(observation["producer_snapshot_bytes"], 131072)[OUTPUT]
    _selection_validator()(reference, expected_scope=scope)
    require(digest(reference) == profile["selection_payload_sha256"], "security-selection")
    return profile, reference["selection"]["or"]["siem"]


def _account_trail(scope):
    name = f'{scope["project"]}-{scope["environment"]}-audit-trail'
    return name, f'arn:aws:cloudtrail:ca-central-1:{scope["account_id"]}:trail/{name}'


def _audit_service(trail, scope, profile, observation, security, context_bytes, context_digest, now):
    account = scope["account_id"]
    name, arn = _account_trail(scope)
    require(trail["trail_name"] == name and trail["trail_arn"] == arn
            and trail["region"] == scope["region"] and type(trail["logging_enabled"]) is bool
            and trail["is_organization_trail"] is False
            and trail["trail_bucket_arn"] == f'arn:aws:s3:::{scope["project"]}-{scope["environment"]}-s3-audit'
            and trail["trail_prefix"] == f"AWSLogs/{account}/CloudTrail/", "account-trail-identity")
    _storage_key(trail["trail_kms_key_arn"], account)
    require(type(security) is dict and set(security) == {
        "storage_envelopes", "storage_snapshots", "storage_profile_observation"}, "audit-storage-observation")
    envelopes, snapshots = security["storage_envelopes"], security["storage_snapshots"]
    upstream = security["storage_profile_observation"]
    _security_profile_input(upstream, "E105")
    for records, limit in ((envelopes, 4_000_000), (snapshots, 131072)):
        require(type(records) is dict and set(records) == _STORAGE_PAIR
                and all(type(raw) is bytes and len(raw) <= limit for raw in records.values()), "audit-storage-pair")
    bound = bind_root("security-baseline", ["security-baseline:storage-bound"], scope, envelopes, {},
                      context_bytes=context_bytes, context_digest=context_digest, now=now,
                      producer_snapshots=snapshots, profile_observation=upstream)
    if any(bound[key]["status"] != "READY_OFFLINE" for key in _STORAGE_PAIR):
        return _profile_blocked("audit-storage-incomplete")
    for result in bound.values():
        require(result["activation_permitted"] is False and all(result[k] == profile[k] for k in (
            "profile_binding_sha256", "selection_payload_sha256", "consumer_commit", "consumer_tree")),
            "audit-storage-profile")
    used = {observation["profile_approval_ref"], *observation["profile_evidence_refs"],
            upstream["profile_approval_ref"], *upstream["profile_evidence_refs"]}
    for raw in (observation["envelope_bytes"], upstream["envelope_bytes"], *envelopes.values()):
        refs = _storage_refs(_strict(raw, 4_000_000))
        require(used.isdisjoint(refs), "audit-reference-reuse")
        used.update(refs)
    bucket = bound["E107"]["payload"]["buckets"]["audit"]
    audit = bound["E108"]["payload"]["audit"]
    require(bucket["bucket_arn"] == audit["bucket_arn"] == trail["trail_bucket_arn"]
            and bucket["bucket_name"] == audit["bucket_name"] and audit["s3_key_prefix"] == ""
            and audit["kms_key_arn"] == trail["trail_kms_key_arn"] and arn in audit["trail_arns"],
            "audit-delivery-mismatch")
    # sumologic.cloudtrail would map bucket_arn, prefix and kms_key_arn from
    # this trail. The broad account prefix cannot establish disjoint coverage.
    return _profile_blocked("audit-complementary-route-pending" if trail["logging_enabled"]
                            else "audit-logging-disabled")


def _lake_identity(lake, scope):
    account = scope["account_id"]
    subscriber = lake["subscriber"]
    prefix = f"arn:aws:securitylake:ca-central-1:{account}:"
    lake_arn = lake["data_lake_arn"]
    base = prefix + "data-lake/"
    require(lake_arn == subscriber["data_lake_arn"] and lake_arn.startswith(base)
            and all(part not in ("", ".", "..") for part in lake_arn[len(base):].split("/")), "security-lake-arn")
    org = lake["organization_trail_arn"]
    require(org.startswith(f"arn:aws:cloudtrail:ca-central-1:{account}:trail/")
            and org != _account_trail(scope)[1], "organization-trail")
    sources = lake["native_sources"]
    for key, source in sources.items():
        require(source["source_name"] == key and source["accounts"] == [account]
                and source["regions"] == [scope["region"]], "security-native-source")
    names = subscriber["source_names"]
    require(names == sorted(set(names)) and set(names) <= sources.keys()
            and subscriber["subscriber_arn"] == prefix + "subscriber/" + subscriber["subscriber_id"]
            and subscriber["reader_account_id"] == account
            and subscriber["role_arn"].startswith(f"arn:aws:iam::{account}:role/"), "security-subscriber")
    bucket = subscriber["s3_bucket_arn"].split(":::")[1]
    purposes = set(_STORAGE_DOMAINS) | {"access-logs", "delivery-failures"}
    require(".." not in bucket and not re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", bucket)
            and bucket not in {f'{scope["project"]}-{scope["environment"]}-s3-{p}' for p in purposes},
            "security-lake-bucket")
    endpoint = subscriber["notification_endpoint"]
    queue = endpoint["sqs_arn"].rsplit(":", 1)[1]
    require(endpoint["sqs_arn"] == f"arn:aws:sqs:ca-central-1:{account}:{queue}"
            and endpoint["sqs_url"] == f"https://sqs.ca-central-1.amazonaws.com/{account}/{queue}",
            "security-queue-identity")


def _lake_document(observation, field):
    raw = observation[field + "_bytes"]
    expected = observation[field + "_raw_sha256"]
    require(type(raw) is bytes and len(raw) <= 131072 and type(expected) is str
            and re.fullmatch("[0-9a-f]{64}", expected) and hashlib.sha256(raw).hexdigest() == expected,
            "security-observation-digest")
    return _strict(raw, 131072)


def _elastic_input(subscriber, wrapper):
    require(type(wrapper) is dict and set(wrapper) == {"elastic.security_lake"}, "security-consumer-wrapper")
    value = wrapper["elastic.security_lake"]
    projection = {key: deepcopy(subscriber[key]) for key in ("subscriber_id", "subscriber_arn", "role_arn", "source_names")}
    projection.update(subscriber["notification_endpoint"])
    require(type(value) is dict and set(value) == set(projection) | {"external_id", "fleet_server_host_id", "data_output_id"}
            and all(value[k] == v for k, v in projection.items()), "security-consumer-identity")
    external = value["external_id"]
    require(type(external) is str and re.fullmatch(r"[A-Za-z0-9_+=,.@:/-]{2,1224}", external)
            and hashlib.sha256(external.encode("utf-8")).hexdigest() == subscriber["external_id_sha256"],
            "security-reader-identity")
    for key in ("fleet_server_host_id", "data_output_id"):
        identifier = value[key]
        require(type(identifier) is str and re.fullmatch(r"[A-Za-z0-9._-]{1,255}", identifier)
                and ".." not in identifier and identifier.lower() not in {
                    ".", "_all", "_any", "_default", "default", "fleet-default-output",
                    "fleet-default-fleet-server-host"}, "security-dedicated-fleet")
    return projection, digest(value)


def _lake_comparison(data, snapshot, profile, observation, security, context, now):
    lake = data["payload"]["lake"]
    subscriber = lake["subscriber"]
    scope = data["deployment_scope"]
    if subscriber["vendor"] != "elastic_security":
        return _profile_blocked("security-vendor-lane-unsupported")
    if subscriber["subscriber_status"] != "ACTIVE":
        return _profile_blocked("security-lake-subscriber-not-active")
    require("CLOUD_TRAIL_MGMT" in subscriber["source_names"], "security-management-source")
    require(type(security) is dict and set(security) == {
        "consumer_input_bytes", "consumer_input_raw_sha256", "lake_readback_bytes", "lake_readback_raw_sha256"},
        "security-observations")
    raw_input, raw_lake = security["consumer_input_raw_sha256"], security["lake_readback_raw_sha256"]
    require(raw_input != raw_lake, "security-observation-reuse")
    readback = _lake_document(security, "lake_readback")
    observed = {k: data[k] for k in ("source_commit", "source_tree", "state_identity", "payload_sha256")}
    observed.update(scope=scope, data_lake_arn=lake["data_lake_arn"], bucket_owner_account_id=scope["account_id"],
                    native_sources=lake["native_sources"], subscriber=subscriber,
                    organization_trail=dict(trail_arn=lake["organization_trail_arn"],
                                            is_organization_trail=True, logging_enabled=True))
    require(digest(readback) == digest(observed), "security-lake-readback")
    projection, input_hash = _elastic_input(subscriber, _lake_document(security, "consumer_input"))
    identity = {k: data[k] for k in ("source_commit", "source_tree", "payload_sha256",
                                     "state_identity", "selection_payload_sha256")}
    identity.update({k: profile[k] for k in ("profile_binding_sha256", "consumer_commit", "consumer_tree")})
    identity.update(snapshot_raw_sha256=hashlib.sha256(snapshot).hexdigest(),
                    input_name="elastic.security_lake", input_sha256=input_hash,
                    consumer_input_raw_sha256=raw_input, lake_readback_raw_sha256=raw_lake)
    subject = dict(kind="security-lake-input-offline-v1", edge_id="E113", interface_id="security-lake-ref",
                   interface_version=1, producer=data["producer"], consumer=data["consumer"], scope=scope, **identity)
    # Same independently anchored record checks as storage, with two distinct
    # additional evidence identities for the effective input and lake readback.
    if not data["evidence_refs"] or not _storage_records(data, observation, context, subject, now):
        return _profile_blocked("security-record-missing")
    hashes = {context["evidence_catalog"][ref]["sha256"] for ref in data["evidence_refs"]}
    if not {raw_input, raw_lake} <= hashes:
        return _profile_blocked("security-evidence-incomplete")
    return dict(status="READY_OFFLINE", activation_permitted=False, edge="E113", payload=deepcopy(data["payload"]),
                input_projection=projection, **deepcopy(identity))


@_boundary
def _security_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                   predicate_value, now, producer_snapshot_bytes, profile_observation, security_observation,
                   authenticated=None):
    name, producer, phase, output, _ = SECURITY_EDGES[edge_id]
    require(consumer_phase == phase and predicate_value is None, "security-request")
    if any(item is None for item in (context_bytes, context_digest, envelope, producer_snapshot_bytes,
                                     profile_observation, now)):
        return _profile_blocked("security-observation-missing")
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    require(type(snapshot) is dict and set(snapshot) <= {output}, "security-snapshot")
    candidate = snapshot.get(output)
    if candidate is None or candidate == {}:
        return _profile_blocked("security-output-missing")
    key = "trail" if edge_id == "E112" else "lake"
    require(type(candidate) is dict and set(candidate) == {
        "schema_version", "status", "activation_permitted", "scope", key}, "security-candidate")
    scope = expected_scope
    require(type(candidate["schema_version"]) is int and candidate["schema_version"] == 1
            and candidate["scope"] == scope and candidate["status"] == "BLOCKED"
            and candidate["activation_permitted"] is False and scope["partition"] == "aws"
            and scope["account_id"] != "000000000000", "security-candidate-scope")
    if scope["environment"] != "dev" or scope["region"] != "ca-central-1":
        return _profile_blocked("security-scope-unregistered")
    resource = candidate[key]
    if resource is None or resource == {}:
        return _profile_blocked("security-resource-missing")
    if edge_id == "E113":
        require(type(resource) is dict and set(resource) == {
            "data_lake_arn", "organization_trail_arn", "native_sources", "subscriber"}, "security-lake-shape")
        if resource["subscriber"] is None or resource["subscriber"] == {}:
            return _profile_blocked("security-subscriber-missing")
    data = _strict(envelope, 4_000_000)
    require(type(data) is dict, "security-envelope")
    if any(k not in data for k in ("readiness", "approval_ref", "evidence_refs")):
        return _profile_blocked("security-readiness-missing")
    compiled[3](data)
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == 1
            and data["interface_id"] == name and data["evidence_class"] == "OFFLINE"
            and data["producer"] == {"root": "security-baseline", "phase": producer}
            and data["consumer"] == {"root": "external-services", "phase": phase}
            and data["deployment_scope"] == data["resource_scope"] == scope, "security-envelope-identity")
    payload = data["payload"]
    require(candidate == payload and digest(candidate) == digest(payload) == data["payload_sha256"]
            and same_scope_arns(payload, scope), "security-output-identity")
    compiled[5][name](payload)
    if edge_id == "E113":
        _lake_identity(resource, scope)
    require(isinstance(now, datetime) and now.utcoffset() is not None, "security-clock")
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30)
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "security-freshness")
    if "security-baseline" not in context["state_registry"]:
        return _profile_blocked("security-state-missing")
    _security_origin(data, scope, context)
    profile, siem = _security_profile(edge_id, profile_observation, scope, context_bytes, context_digest, now)
    if profile is None:
        return _profile_blocked("security-profile-incomplete")
    require(re.fullmatch("[0-9a-f]{64}", data["selection_payload_sha256"])
            and data["selection_payload_sha256"] == profile["selection_payload_sha256"]
            == context["selection_anchors"][digest(scope)]["payload_sha256"], "security-selection-generation")
    if siem != ("sumo_logic_cloud_siem" if edge_id == "E112" else "elastic_security"):
        return _profile_blocked("security-vendor-lane-unsupported")
    if security_observation is None:
        return _profile_blocked("security-observation-missing")
    if edge_id == "E112":
        return _audit_service(resource, scope, profile, profile_observation, security_observation,
                              context_bytes, context_digest, now)
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(gate) != "CLOSED" for gate in compiled[0][edge_id]["evidence_gate_ids"])):
        return _profile_blocked("security-readiness")
    return _lake_comparison(data, producer_snapshot_bytes, profile, profile_observation, security_observation,
                            context, now)


def _vendor_origin(data, scope, context):
    commit, tree = data["source_commit"], data["source_tree"]
    require(all(type(v) is str and re.fullmatch("[0-9a-f]{40}", v) for v in (commit, tree))
            and commit in context["reviewed_commits"] and context["reviewed_commit_trees"].get(commit) == tree,
            "vendor-source")
    state = data["state_identity"]
    require(set(state) == {"root", "backend_kind", "state_key", "lineage", "serial", "scope", "backend_identity"}
            and state["root"] == "external-services" and state["backend_kind"] == "LOCAL"
            and state["state_key"] == "terraform.tfstate" and state["scope"] == scope
            and re.fullmatch(_UUID, state["lineage"] or "")
            and type(state["serial"]) is int and state["serial"] >= 0, "vendor-state")
    slot = state["backend_identity"]
    require(len(slot) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/external-services/terraform\.tfstate", slot)
        and not {".", ".."}.intersection(slot.split("/")), "vendor-backend")
    require(digest(context["state_registry"].get("external-services")) == digest(state), "vendor-state-registry")


def _delivery_profile(eid, observation, scope, context_bytes, context_digest, now, selection_hash):
    _security_profile_input(observation, "E097" if eid == "E116" else "E100")
    profile = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                     now=now, **observation)
    if profile["status"] == "BLOCKED":
        return None, None
    require(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False
            and profile["selection_payload_sha256"] == selection_hash, "delivery-profile")
    _, producer, consumer, _, _ = DELIVERY_EDGES[eid]
    row = profile["edges"][eid]
    if not ({producer.split(":")[0], consumer.split(":")[0]} <= set(profile["roots_selected"])
            and {producer, consumer} <= set(profile["selected_phases"])
            and row["status"] == "REQUIRED_SELECTED" and row["predicate_status"] == "TRUE"):
        return None, None
    reference = _strict(observation["producer_snapshot_bytes"], 131072)[OUTPUT]
    _selection_validator()(reference, expected_scope=scope)
    require(digest(reference) == selection_hash, "delivery-selection-generation")
    selection = reference["selection"]
    if not _delivery_selected(eid, selection):
        return None, None
    return profile, selection


def _credential_reference(arn, account):
    prefix = "arn:aws:secretsmanager:ca-central-1:" + account + ":secret:"
    require(type(arn) is str and arn.startswith(prefix)
            and re.fullmatch(r"[A-Za-z0-9/_+=.@-]{1,256}", arn[len(prefix):])
            and not {".", ".."}.intersection(arn[len(prefix):].split("/")), "delivery-credential-reference")


def _hec_origin(value):
    match = re.fullmatch(r"https://([a-z0-9.-]{3,253})(?::([0-9]{1,5}))?/?", value)
    require(match is not None, "delivery-origin")
    host, port = match.groups()
    labels = host.split(".")
    require(len(labels) >= 2 and labels[-1] != "localhost"
            and not re.fullmatch(r"(?:[0-9]+|0x[0-9a-f]+)", labels[-1])
            and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)
            and (port is None or 1 <= int(port) <= 65535), "delivery-origin")


def _delivery_hash(value):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "delivery-hash")
    return value


def _vendor_input(eid, payload, fields, details, identity):
    scope = payload["scope"]
    account = scope["account_id"]
    tenant = _delivery_hash(details["tenant_identity_sha256"])
    identity["tenant_identity_sha256"] = tenant
    expected = {key: payload[key] for key in ("vendor", "function", "destination_kind")}
    expected["tenant_identity_sha256"] = tenant
    if eid == "E114":
        require(set(fields) == {"destination", "splunk.hec_endpoint", "splunk.hec_endpoint_type",
                "splunk.hec_acknowledgment_timeout", "destination_secret_arn", "backup_bucket_arn", "kms_key_arn"},
                "delivery-log-fields")
        timeout = fields["splunk.hec_acknowledgment_timeout"]
        require(fields["destination"] == "splunk" and type(timeout) is int and 180 <= timeout <= 600
                and fields["splunk.hec_endpoint_type"] in ("Raw", "Event")
                and fields["backup_bucket_arn"] == "arn:aws:s3:::" + scope["project"] + "-dev-s3-delivery-failures",
                "delivery-log-input")
        _storage_key(fields["kms_key_arn"], account)
        _hec_origin(fields["splunk.hec_endpoint"])
        _credential_reference(fields["destination_secret_arn"], account)
        index = payload["destination_id"]
        expected.update(index_name=index, allowed_indexes=[index], default_index=index,
                        hec_endpoint=fields["splunk.hec_endpoint"], hec_endpoint_type=fields["splunk.hec_endpoint_type"],
                        index_acknowledgment_enabled=True, credential_secret_arn=fields["destination_secret_arn"])
        projection = dict(destination="splunk", index_name=index)
    else:
        endpoint = "https://events.pagerduty.com/v2/enqueue"
        require(set(fields) == {"delivery_mode", "endpoint_url", "allowed_hosts", "auth_header_name",
                                "secret_arn", "mapping_json"}
                and fields["delivery_mode"] == "pagerduty_v2" and fields["endpoint_url"] == endpoint
                and fields["allowed_hosts"] == ["events.pagerduty.com"] and fields["auth_header_name"] == "Authorization"
                and type(fields["mapping_json"]) is str and _strict(fields["mapping_json"].encode("utf-8"), 64) == {},
                "delivery-event-input")
        _credential_reference(fields["secret_arn"], account)
        projection = dict(delivery_mode="pagerduty_v2", service_id=payload["destination_id"],
                          escalation_policy_id=payload["escalation_policy_id"])
        expected.update(service_id=projection["service_id"], escalation_policy_id=projection["escalation_policy_id"],
                        integration_kind="events_v2", endpoint_url=endpoint, credential_secret_arn=fields["secret_arn"])
    require(digest(details) == digest(expected), "delivery-vendor-readback")
    return dict(input_projection=projection)


def _failure_input(eid, payload, selection, fields, details, identity, hashes):
    purpose = _DELIVERY_KEYS[eid]
    route = payload["failure_delivery_bindings"][purpose]
    account = payload["scope"]["account_id"]
    projection = dict(backup_bucket_arn=route["bucket_arn"], kms_key_arn=route["kms_key_arn"])
    if eid == "E115":
        destination = "splunk" if selection["or"]["log_analytics"] == "splunk" else "opensearchserverless"
        expected = dict(projection, destination=destination)
    else:
        region = fields["endpoints.newrelic_region"]
        require(region in ("US", "EU"), "delivery-metrics-region")
        expected = {**projection, "endpoints.newrelic_region": region}
    require(digest(fields) == digest(expected), "delivery-failure-input")
    bucket_hash = _delivery_hash(details["bucket_policy_sha256"])
    kms_hash = _delivery_hash(details["kms_policy_sha256"])
    hashes.extend((bucket_hash, kms_hash))
    base = route["bucket_arn"] + "/" + route["prefix"]
    grant = dict(purpose=purpose, bucket_owner_account_id=account, bucket_arn=route["bucket_arn"],
                 encryption="kms", kms_key_arn=route["kms_key_arn"], versioning_enabled=True,
                 prefix=route["prefix"], authorized_role_arn=route["role_arn"],
                 principal_account_arn=f"arn:aws:iam::{account}:root", principal_condition="ArnEquals:aws:PrincipalArn",
                 bucket_actions=["s3:GetBucketLocation", "s3:ListBucket", "s3:ListBucketMultipartUploads"],
                 object_actions=["s3:AbortMultipartUpload", "s3:GetObject", "s3:PutObject"],
                 object_resources=[base + "/error/*", base + "/failed/*"],
                 bucket_policy_sha256=bucket_hash, kms_policy_sha256=kms_hash)
    require(digest(details) == digest(grant), "delivery-failure-readback")
    identity["failure_purpose"] = purpose
    return dict(input_projection=projection,
                failure_route=dict(purpose=purpose, prefix=route["prefix"], role_arn=route["role_arn"]))


def _delivery_comparison(eid, data, snapshot, profile, selection, observation, documents, context, now):
    name, _, _, _, input_name = DELIVERY_EDGES[eid]
    scope = data["payload"]["scope"]
    incoming = _lake_document(documents, "consumer_input")
    observed = _lake_document(documents, "destination_readback")
    require(type(incoming) is dict and type(incoming["fields"]) is dict
            and type(observed) is dict and type(observed["details"]) is dict, "delivery-documents")
    fields, details = incoming["fields"], observed["details"]
    origin = {k: data[k] for k in ("source_commit", "source_tree", "state_identity", "payload_sha256")}
    require(digest(incoming) == digest(dict(scope=scope, input_name=input_name, fields=fields,
            consumer_commit=profile["consumer_commit"], consumer_tree=profile["consumer_tree"]))
            and digest(observed) == digest(dict(scope=scope, details=details, **origin)), "delivery-generation")
    hashes = [documents["consumer_input_raw_sha256"], documents["destination_readback_raw_sha256"]]
    # The input digest covers only the named observed subset, never whole tfvars.
    identity = dict(origin, selection_payload_sha256=data["selection_payload_sha256"],
                    snapshot_raw_sha256=hashlib.sha256(snapshot).hexdigest(), input_name=input_name,
                    input_sha256=digest(incoming), consumer_input_raw_sha256=hashes[0],
                    destination_readback_raw_sha256=hashes[1])
    identity.update({k: profile[k] for k in ("profile_binding_sha256", "consumer_commit", "consumer_tree")})
    if name == "storage-ref":
        result = _failure_input(eid, data["payload"], selection, fields, details, identity, hashes)
    else:
        result = _vendor_input(eid, data["payload"], fields, details, identity)
    if eid in ("E114", "E115"):
        identity["failure_input_sha256"] = digest({key: fields[key] for key in (
            "destination", "backup_bucket_arn", "kms_key_arn")})
        result["_destination"] = fields["destination"]
    require(len(set(hashes)) == len(hashes), "delivery-observation-reuse")
    subject = dict(kind="vendor-delivery-input-offline-v1", edge_id=eid, interface_id=name, interface_version=1,
                   producer=data["producer"], consumer=data["consumer"], scope=scope, **identity)
    if not _storage_records(data, observation, context, subject, now):
        return _profile_blocked("delivery-record-missing")
    evidence = [context["evidence_catalog"][ref]["sha256"] for ref in data["evidence_refs"]]
    require(len(set(evidence)) == len(evidence), "delivery-evidence-reuse")
    if not set(hashes) <= set(evidence):
        return _profile_blocked("delivery-evidence-incomplete")
    return deepcopy(dict(status="READY_OFFLINE", activation_permitted=False, edge=eid,
                         payload=data["payload"], **result, **identity))


@_boundary
def _delivery_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                   predicate_value, now, producer_snapshot_bytes, profile_observation, delivery_observation,
                   authenticated=None):
    name, producer, phase, output, _ = DELIVERY_EDGES[edge_id]
    require(consumer_phase == phase and predicate_value is None, "delivery-request")
    missing = _profile_blocked("delivery-observation-missing")
    if any(item is None for item in (context_bytes, context_digest, envelope, producer_snapshot_bytes,
                                     profile_observation, delivery_observation, now)):
        return missing
    require(isinstance(now, datetime), "delivery-clock")
    if now.utcoffset() is None:
        return missing
    keys = {"consumer_input_bytes", "consumer_input_raw_sha256",
            "destination_readback_bytes", "destination_readback_raw_sha256"}
    require(type(delivery_observation) is dict and set(delivery_observation) <= keys
            and type(profile_observation) is dict and set(profile_observation) <= (_PROFILE_INPUTS | _NOTIFICATION_INPUTS),
            "delivery-observation-shape")
    if (any(delivery_observation.get(k) is None for k in keys)
            or any(profile_observation.get(k) is None for k in _PROFILE_INPUTS)):
        return missing
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    require(type(snapshot) is dict and set(snapshot) <= {output}, "delivery-snapshot")
    candidate = snapshot.get(output)
    if candidate is None or candidate == {}:
        return missing
    key = _DELIVERY_KEYS[edge_id]
    require(type(candidate) is dict, "delivery-output")
    if name == "storage-ref":
        if candidate.get("buckets") == {}:
            return missing
    else:
        require(set(candidate) == {key}, "delivery-output-lane")
        candidate = candidate[key]
        if candidate is None or candidate == {}:
            return missing
    data = _strict(envelope, 4_000_000)
    require(type(data) is dict, "delivery-envelope")
    if any(data.get(k) is None for k in ("readiness", "approval_ref", "evidence_refs", "state_identity")):
        return missing
    if data["evidence_refs"] == []:
        return missing
    compiled[3](data)
    scope = expected_scope
    root = producer.split(":")[0]
    payload = data["payload"]
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == 1
            and data["interface_id"] == name and data["evidence_class"] == "OFFLINE"
            and data["producer"] == {"root": root, "phase": producer}
            and data["consumer"] == {"root": phase.split(":")[0], "phase": phase}
            and type(scope) is dict and set(scope) == {"project", "environment", "partition", "account_id", "region"}
            and scope == data["deployment_scope"] == data["resource_scope"] == payload["scope"]
            and scope["partition"] == "aws" and scope["region"] == "ca-central-1"
            and scope["account_id"] != "000000000000", "delivery-envelope-identity")
    require(digest(candidate) == digest(payload) == data["payload_sha256"]
            and same_scope_arns(payload, scope), "delivery-payload-identity")
    if name == "storage-ref":
        _storage_projection(name, payload, scope, compiled[5])
        if key not in payload["failure_delivery_bindings"]:
            return _profile_blocked("delivery-route-missing")
    else:
        compiled[5][name](payload)
        require(type(payload["schema_version"]) is int and payload["activation_permitted"] is False
                and payload["status"] == "BLOCKED", "delivery-candidate")
        if edge_id == "E114":
            index = (scope["project"] + "_" + scope["environment"]).replace("-", "_") + "_logs"
            require(payload["vendor"] == "splunk" and payload["destination_id"] == index
                    and re.fullmatch("[a-z][a-z0-9_]{0,63}", index), "delivery-index")
        else:
            require(payload["vendor"] == "pagerduty" and all(re.fullmatch("[A-Za-z0-9_-]{1,64}", payload[k])
                    for k in ("destination_id", "escalation_policy_id")), "delivery-service")
    if scope["environment"] != "dev":
        return _profile_blocked("delivery-scope-unregistered")
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30)
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "delivery-freshness")
    if root not in context["state_registry"] or digest(scope) not in context.get("selection_anchors", {}):
        return missing
    if name == "storage-ref":
        _storage_origin(data, scope, context)
    else:
        _vendor_origin(data, scope, context)
    selected = _delivery_hash(data["selection_payload_sha256"])
    require(selected == context["selection_anchors"][digest(scope)]["payload_sha256"], "delivery-selection-anchor")
    profile, selection = _delivery_profile(edge_id, profile_observation, scope, context_bytes, context_digest,
                                           now, selected)
    if profile is None:
        return _profile_blocked("delivery-selection-mismatch")
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(g) != "CLOSED" for g in compiled[0][edge_id]["evidence_gate_ids"])):
        return _profile_blocked("delivery-readiness")
    return _delivery_comparison(edge_id, data, producer_snapshot_bytes, profile, selection,
                                profile_observation, delivery_observation, context, now)


@_boundary
def _delivery_group(results, requested, envelopes):
    destinations = {eid: results[eid].pop("_destination", None) for eid in requested}
    pair = {"E114", "E115"}
    if "E114" in requested or destinations.get("E115") == "splunk":
        require(destinations.get("E115") != "opensearchserverless", "delivery-group-destination")
        if not pair <= requested or any(results[e]["status"] != "READY_OFFLINE" for e in pair):
            for eid in pair & requested:
                if results[eid]["status"] == "READY_OFFLINE":
                    results[eid] = _profile_blocked("delivery-group-required")
        else:
            logs, failure = results["E114"], results["E115"]
            require(logs["payload"]["scope"] == failure["payload"]["scope"]
                    and all(logs[k] == failure[k] for k in ("profile_binding_sha256", "selection_payload_sha256",
                            "consumer_commit", "consumer_tree", "failure_input_sha256")), "delivery-group-generation")
            first, second = (_storage_refs(_strict(envelopes[e], 4_000_000)) for e in ("E114", "E115"))
            require(first.isdisjoint(second), "delivery-group-reference-reuse")
    if any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for eid in requested:
            if results[eid]["status"] == "READY_OFFLINE":
                results[eid] = _profile_blocked("delivery-group-incomplete")


def _egress_vault_profile(eid, observation, scope, context_bytes, context_digest, now, selected):
    _security_profile_input(observation, "E100" if eid == "E118" else "E102")
    profile = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                     now=now, **observation)
    if profile["status"] == "BLOCKED":
        return None, None
    require(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False
            and profile["selection_payload_sha256"] == selected, "egress-vault-profile")
    raw = _strict(observation["profile_bytes"], 131072)
    reference = _strict(observation["producer_snapshot_bytes"], 131072)[OUTPUT]
    _selection_validator()(reference, expected_scope=scope)
    require(digest(reference) == selected and digest(raw) == profile["profile_sha256"], "egress-vault-generation")
    selection = reference["selection"]
    if eid == "E118":
        phases = set(_EGRESS_CHAIN) | {"network-protection:selection-bound", "observability:selection-bound",
                                      "external-services:configured", "observability:pagerduty-destination-bound"}
        enabled = selection["and"]["pagerduty"] is True and raw["flags"]["security.network_firewall"] is True
        sibling = "E117"
    else:
        phases = set(_VAULT_CHAIN) | {"vault-config:selection-bound", "platform-addons:selection-bound"}
        enabled = selection["or"]["secrets_management"] == "hashicorp_vault"
        sibling = "E055"
    root = EGRESS_VAULT_EDGES[eid][1].split(":")[0]
    if not (enabled and phases <= set(profile["selected_phases"])
            and {p.split(":")[0] for p in phases} <= set(profile["roots_selected"])
            and raw["backend_modes"][root] == "LOCAL"
            and all(profile["edges"][key]["status"] == "REQUIRED_SELECTED"
                    and profile["edges"][key]["predicate_status"] == "TRUE" for key in (eid, sibling))):
        return None, None
    return profile, selection


def _egress_vault_origin(data, scope, context, root):
    commit, tree = data["source_commit"], data["source_tree"]
    require(all(re.fullmatch("[0-9a-f]{40}", v) for v in (commit, tree))
            and commit in context["reviewed_commits"] and context["reviewed_commit_trees"].get(commit) == tree,
            "egress-vault-source")
    state = data["state_identity"]
    require(set(state) == {"root", "backend_kind", "state_key", "lineage", "serial", "scope", "backend_identity"}
            and state["root"] == root and state["backend_kind"] == "LOCAL"
            and state["state_key"] == "terraform.tfstate" and state["scope"] == scope
            and re.fullmatch(_UUID, state["lineage"]) and type(state["serial"]) is int and state["serial"] >= 0,
            "egress-vault-state")
    slot = state["backend_identity"]
    require(len(slot) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/" + root + r"/terraform\.tfstate", slot)
        and not {".", ".."}.intersection(slot.split("/"))
        and digest(context["state_registry"][root]) == digest(state), "egress-vault-backend")


def _o23_domains(data, selection, context, observation, now, expected="and.pagerduty=true"):
    payload = data["payload"]
    selected = {"or." + key + "=" + value for key, value in selection["or"].items() if type(value) is str}
    selected.update(group + "." + key + "=true" for group in ("and", "optional")
                    for key, value in selection[group].items() if value is True)
    envelope = _strict(observation["envelope_bytes"], 4_000_000)
    refs = _storage_refs(data) | {observation["profile_approval_ref"], *observation["profile_evidence_refs"],
                                  envelope["approval_ref"], *envelope["evidence_refs"]}
    domains, suffixes, routes = set(), set(), []
    complete = True
    helix = "optional.bmc_helix=true"
    require(1 <= len(payload["routes"]) <= 128, "egress-route-bound")
    require(sum(r["selection_id"] == helix for r in payload["routes"].values()) == int(helix in selected),
            "helix-route-count")
    for route_id, route in payload["routes"].items():
        selector = route["selection_id"]
        require(selector in selected, "egress-route-selection")
        require(1 <= len(route["domains"]) <= 128 and (selector != helix or
                (len(route["domains"]) == 1 and not next(iter(route["domains"])).startswith("."))), "route-host")
        if selector == expected:
            routes.append(route_id)
            if expected == "optional.bmc_helix=true":
                require(len(route["domains"]) == 1 and not next(iter(route["domains"])).startswith("."), "helix-host")
        if selector == "and.pagerduty=true":
            require(set(route["domains"]) == {"events.pagerduty.com"}, "egress-pagerduty-domain")
        for domain, review in route["domains"].items():
            ref = review["evidence_ref"]
            suffix = domain.startswith(".")
            require(type(ref) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,127}", ref)
                    and len(domain.removeprefix(".")) <= 253, "domain-review-bound")
            require(domain not in domains and ref not in refs and review["suffix_approved"] is suffix
                    and re.fullmatch(r"[.]?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}", domain),
                    "egress-domain")
            domains.add(domain)
            require(len(domains) <= 256, "egress-domain-population")
            refs.add(ref)
            if suffix:
                suffixes.add(domain)
            record = context["evidence_catalog"].get(ref)
            if record is None:
                complete = False
                continue
            subject = dict(kind="o23-domain-review-v1", scope=payload["scope"],
                           selection_payload_sha256=data["selection_payload_sha256"], route_id=route_id,
                           selection_id=selector, domain=domain, suffix_approved=suffix)
            require(record["class"] == "OFFLINE" and record["status"] == "VERIFIED"
                    and record["scope"] == payload["scope"] and instant(record["expires_at"]) > now
                    and digest(record["subject"]) == digest(subject), "egress-domain-review")
            _delivery_hash(record["sha256"])
    require(sorted(domains) == payload["allowed_domains"] and sorted(suffixes) == payload["reviewed_suffixes"],
            "egress-domain-inventory")
    return routes[0] if complete and len(routes) == 1 else None


def _o23_network(payload):
    scope = payload["scope"]
    arn = "arn:aws:network-firewall:ca-central-1:" + scope["account_id"] + ":"
    prefix = scope["project"] + "-dev-nfw-"
    require(payload["rule_group_arn"] == arn + "stateful-rulegroup/" + prefix + "egress-allowlist"
            and payload["firewall_policy_arn"] == payload["attached_policy_arn"] == arn + "firewall-policy/" + prefix + "policy-egress"
            and re.fullmatch(arn + "firewall/[A-Za-z0-9_-]{1,128}", payload["firewall_arn"]), "egress-attachment")
    azs = set(payload["protected_private_azs"])
    direct = set(payload["direct_nat_azs"])
    firewalls, endpoints = payload["firewall_subnet_ids_by_az"], payload["endpoint_ids_by_az"]
    require(sorted(azs) == payload["protected_private_azs"] and sorted(direct) == payload["direct_nat_azs"]
            and azs.isdisjoint(direct) and azs <= firewalls.keys()
            and len(set(firewalls.values())) == len(firewalls)
            and len(set(endpoints.values())) == len(endpoints), "egress-zones")
    private, networks = {}, []
    for item in payload["protected_private_subnets"].values():
        subnet = item["subnet_id"]
        network = ipaddress.IPv4Network(item["cidr_block"], strict=True)
        require(str(network) == item["cidr_block"] and 16 <= network.prefixlen <= 28
                and not any(network.overlaps(other) for other in networks)
                and subnet not in private and subnet not in firewalls.values(), "egress-private-network")
        private[subnet] = item
        networks.append(network)
    require({v["availability_zone"] for v in private.values()} == azs, "egress-private-zones")
    return private if set(endpoints) == azs else None


def _o23_paths(paths, private, payload):
    require(type(paths) is dict and paths.keys() <= private.keys(), "egress-route-inventory")
    if not private or not paths:
        return False
    owners, private_tables, gateways = {}, {}, set()
    by_zone = {}
    for subnet, path in paths.items():
        az = private[subnet]["availability_zone"]
        endpoint = payload["endpoint_ids_by_az"][az]
        observed = {}
        for field, prefix in (("private_route_table_id", "rtb"), ("firewall_route_table_id", "rtb"),
                              ("nat_route_table_id", "rtb"), ("nat_subnet_id", "subnet"),
                              ("nat_gateway_id", "nat"), ("nat_ipv4_default_target", "igw")):
            observed[field] = path[field]
            require(re.fullmatch(prefix + "-([0-9a-f]{8}|[0-9a-f]{17})", path[field]), "egress-route-id")
        require(private_tables.setdefault(az, path["private_route_table_id"]) == path["private_route_table_id"],
                "zone-private-table")
        gateways.add(path["nat_ipv4_default_target"])
        require(len(gateways) == 1, "single-igw")
        for field in ("private_route_table_id", "firewall_route_table_id", "nat_route_table_id"):
            require(owners.setdefault(path[field], (az, field)) == (az, field), "route-table-owner")
        require(len({v for k, v in observed.items() if k.endswith("route_table_id")}) == 3
                and observed["nat_subnet_id"] not in private
                and observed["nat_subnet_id"] not in payload["firewall_subnet_ids_by_az"].values(), "egress-route-tables")
        placement = tuple(observed[k] for k in ("nat_gateway_id", "nat_subnet_id", "firewall_route_table_id",
                                                "nat_route_table_id"))
        require(by_zone.setdefault(az, placement) == placement
                and all(all(a != b for a, b in zip(placement, other)) for zone, other in by_zone.items() if zone != az),
                "egress-nat-placement")
        expected = dict(observed, availability_zone=az, private_ipv4_default_target=endpoint,
                        firewall_ipv4_default_target=observed["nat_gateway_id"],
                        nat_return_cidr=private[subnet]["cidr_block"], nat_return_target=endpoint,
                        ipv6_default_route=None, alternate_egress_targets=[])
        require(digest(path) == digest(expected), "egress-route-path")
    return paths.keys() == private.keys()


def _o23_input(data, selection, context, observation, now, fields, details, identity, hashes):
    payload = data["payload"]
    private = _o23_network(payload)
    route = _o23_domains(data, selection, context, observation, now)
    if not private or route is None:
        return None
    subnets = fields["subnet_ids"]
    require(type(subnets) is list and 1 <= len(subnets) <= 64 and sorted(set(subnets)) == subnets
            and set(subnets) <= private.keys(), "egress-adapter-placement")
    projection = dict(vpc_id=payload["vpc_id"], subnet_ids=subnets, allowed_hosts=["events.pagerduty.com"],
                      delivery_mode="pagerduty_v2")
    require(digest(fields) == digest(dict(projection, endpoint_url="https://events.pagerduty.com/v2/enqueue")),
            "egress-adapter")
    paths = details.get("route_paths_by_private_subnet")
    if paths is None or not _o23_paths(paths, private, payload):
        return None
    inventory = digest({k: payload[k] for k in ("routes", "allowed_domains", "reviewed_suffixes")})
    expected = {k: payload[k] for k in (
        "vpc_id", "firewall_arn", "attached_policy_arn", "rule_group_arn", "rule_order", "target_types",
        "allowed_domains", "reviewed_suffixes", "stateful_default_actions", "stream_exception_policy",
        "endpoint_ids_by_az", "firewall_subnet_ids_by_az", "protected_private_subnets")}
    expected.update(home_net_cidrs=sorted(v["cidr_block"] for v in private.values()),
                    stateless_default_actions=["aws:forward_to_sfe"], stateless_fragment_default_actions=["aws:forward_to_sfe"],
                    rule_group_references=[dict(arn=payload["rule_group_arn"], priority=10)], firewall_status="READY",
                    endpoint_status_by_az={az: "READY" for az in payload["endpoint_ids_by_az"]},
                    route_paths_by_private_subnet=paths, domain_inventory_sha256=inventory)
    require(digest(details) == digest(expected), "egress-readback")
    identity.update(pagerduty_route_id=route, allowed_domains_sha256=digest(payload["allowed_domains"]),
                    domain_inventory_sha256=inventory, route_paths_sha256=digest(paths))
    hashes.extend((inventory, identity["route_paths_sha256"]))
    return projection


def _vault_application(payload, selection, fields, details, identity, hashes):
    project = payload["scope"]["project"]
    namespace, account = project + "-app", project + "-application"
    roles, databases = payload["application_roles"], payload["database_roles"]
    reserved = {"default", "kube-system", "kube-public", "kube-node-lease", "vault",
                "vault-secrets-operator-system", "flux-system"}
    require(reserved.isdisjoint(roles) and all(
        re.fullmatch("[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?", ns) and role == ns + "-app"
        for ns, role in roles.items()), "vault-application-roles")
    for key, item in databases.items():
        require(re.fullmatch("[a-z][a-z0-9-]{1,62}", key) and not key.endswith("-")
                and item["path"] == "creds/" + key and item["mount"] == "database"
                and item["application"] in roles, "vault-database-role")
    if namespace not in roles:
        return None
    dynamic = selection["optional"]["vault_dynamic_credentials"]
    mount = payload["database_mount_path"]
    if not dynamic:
        require(mount is None and not databases, "vault-static-only")
    elif mount != "database" or not any(item["application"] == namespace for item in databases.values()):
        return None

    role = roles[namespace]
    address = payload["vault_address"]
    kv_path = "apps/" + namespace + "/config"
    path = connection_hash = dynamic_input = database = None
    if dynamic:
        if fields.get("dynamic_secret") is None or details.get("database") is None:
            return None
        path = fields["dynamic_secret"]["path"]
        require(re.fullmatch("creds/[a-z][a-z0-9-]{1,62}", path), "vault-role-path")
        key = path.split("/")[1]
        require(databases.get(key) == dict(mount=mount, path=path, application=namespace), "vault-role-binding")
        dynamic_input = dict(name="app-db-credentials", namespace=namespace, vault_auth_ref="app",
                             mount=mount, path=path, renewal_percent=67, revoke=False,
                             destination_name="app-db-credentials", create=True, overwrite=False,
                             type="Opaque", exclude_raw=True, includes=["^username$", "^password$"])
        db = details["database"]
        if any(db.get(k) is None for k in ("connection_binding_sha256", "connection_name",
                                            "connection_registered", "bootstrap_rotated", "role_bound")):
            return None
        connection_hash = _delivery_hash(db["connection_binding_sha256"])
        require(re.fullmatch("[a-z][a-z0-9-]{1,62}", db["connection_name"]), "vault-connection")
        database = dict(mount=mount, role=key, path=path, application=namespace, connection_name=db["connection_name"],
                        connection_registered=True, bootstrap_rotated=True, role_bound=True,
                        read_policy_path="database/" + path, read_capabilities=["read"],
                        connection_binding_sha256=connection_hash)
        hashes.append(connection_hash)
    connection = dict(address=address, ca_cert_secret="vault-ca", skip_tls_verify=False)
    auth = dict(name="app", namespace=namespace, method="kubernetes", mount=payload["kubernetes_auth_path"],
                role=role, service_account=account, audiences=["vault"])
    static = dict(name="app-config", namespace=namespace, vault_auth_ref="app", mount=payload["kv_mount_path"],
                  type="kv-v2", path=kv_path, refresh_after="60s", destination_name="app-config", create=True)
    require(digest(fields) == digest(dict(connection=connection, auth=auth, static_secret=static,
                                          dynamic_secret=dynamic_input)), "vault-template-contract")
    if any(details.get(k) is None for k in ("ca_bundle_sha256", "ca_secret_ref", "cluster_binding_sha256",
                                            "server_initialized", "server_unsealed", "server_tls_verified",
                                            "application_role")):
        return None
    ca = _delivery_hash(details["ca_bundle_sha256"])
    cluster = _delivery_hash(details["cluster_binding_sha256"])
    reference = dict(namespace="vault-secrets-operator-system", name="vault-ca", key="ca.crt", ca_bundle_sha256=ca)
    application = dict(namespace=namespace, service_account=account, role=role, audience="vault",
                       policy_name=namespace + "-app-read", read_path="kv/data/apps/" + namespace + "/*",
                       metadata_path="kv/metadata/apps/" + namespace + "/*", read_capabilities=["read"],
                       metadata_capabilities=["read", "list"])
    expected = dict(address=address, ca_bundle_sha256=ca, ca_secret_ref=reference, server_initialized=True,
                    server_unsealed=True, server_tls_verified=True, cluster_binding_sha256=cluster,
                    auth_mount="kubernetes", kv_mount="kv", kv_version=2, application_role=application, database=database)
    require(digest(details) == digest(expected), "vault-runtime-readback")
    identity.update(ca_bundle_sha256=ca, ca_secret_ref_sha256=digest(reference), cluster_binding_sha256=cluster,
                    database_connection_binding_sha256=connection_hash)
    hashes.extend((ca, cluster))
    return dict(vault_address=address, ca_secret_ref=reference, kubernetes_auth_path=payload["kubernetes_auth_path"],
                kv_mount_path=payload["kv_mount_path"], application_role=role, application_namespace=namespace,
                service_account=account, kv_path=kv_path, database_mount_path=mount, database_role_path=path)


def _egress_vault_comparison(eid, data, snapshot, profile, selection, observation, documents, context, now):
    name, _, _, _, input_name = EGRESS_VAULT_EDGES[eid]
    scope = data["payload"]["scope"]
    incoming = _lake_document(documents, "consumer_input")
    observed = _lake_document(documents, "destination_readback")
    require(type(incoming) is dict and type(incoming["fields"]) is dict
            and type(observed) is dict and type(observed["details"]) is dict, "egress-vault-documents")
    fields, details = incoming["fields"], observed["details"]
    origin = {k: data[k] for k in ("source_commit", "source_tree", "state_identity", "payload_sha256")}
    require(digest(incoming) == digest(dict(scope=scope, input_name=input_name, fields=fields,
            consumer_commit=profile["consumer_commit"], consumer_tree=profile["consumer_tree"]))
            and digest(observed) == digest(dict(scope=scope, details=details, **origin)), "egress-vault-generation")
    hashes = [documents["consumer_input_raw_sha256"], documents["destination_readback_raw_sha256"]]
    # The input digest covers only the named observed subset, never whole tfvars.
    identity = dict(origin, selection_payload_sha256=data["selection_payload_sha256"],
                    snapshot_raw_sha256=hashlib.sha256(snapshot).hexdigest(), input_name=input_name,
                    input_sha256=digest(incoming), consumer_input_raw_sha256=hashes[0],
                    destination_readback_raw_sha256=hashes[1])
    identity.update({k: profile[k] for k in ("profile_binding_sha256", "consumer_commit", "consumer_tree")})
    if eid == "E118":
        projection = _o23_input(data, selection, context, observation, now, fields, details, identity, hashes)
    else:
        projection = _vault_application(data["payload"], selection, fields, details, identity, hashes)
    if projection is None:
        return _profile_blocked("egress-vault-readback-missing")
    require(len(set(hashes)) == len(hashes), "egress-vault-observation-reuse")
    subject = dict(kind="egress-vault-input-offline-v1", edge_id=eid, interface_id=name, interface_version=1,
                   producer=data["producer"], consumer=data["consumer"], scope=scope, **identity)
    if not _storage_records(data, observation, context, subject, now):
        return _profile_blocked("egress-vault-record-missing")
    evidence = [context["evidence_catalog"][ref]["sha256"] for ref in data["evidence_refs"]]
    require(len(set(evidence)) == len(evidence), "egress-vault-evidence-reuse")
    if not set(hashes) <= set(evidence):
        return _profile_blocked("egress-vault-evidence-incomplete")
    return deepcopy(dict(status="READY_OFFLINE", activation_permitted=False, edge=eid,
                         payload=data["payload"], input_projection=projection, **identity))


def _candidate_strings(value):
    # Reject non-ASCII and control characters, including final newlines in anchored patterns.
    if type(value) is dict:
        for key, item in value.items():
            _candidate_strings(key)
            _candidate_strings(item)
    elif type(value) is list:
        for item in value:
            _candidate_strings(item)
    elif type(value) is str:
        require(re.fullmatch("[ -~]+", value), "egress-vault-string")


@_boundary
def _egress_vault_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                       predicate_value, now, producer_snapshot_bytes, profile_observation, egress_vault_observation,
                       authenticated=None):
    name, producer, phase, output, _ = EGRESS_VAULT_EDGES[edge_id]
    require(consumer_phase == phase and predicate_value is None, "egress-vault-request")
    missing = _profile_blocked("egress-vault-observation-missing")
    documents = egress_vault_observation
    if any(item is None for item in (context_bytes, context_digest, envelope, producer_snapshot_bytes,
                                     profile_observation, documents, now)):
        return missing
    keys = {"consumer_input_bytes", "consumer_input_raw_sha256",
            "destination_readback_bytes", "destination_readback_raw_sha256"}
    require(type(documents) is dict and set(documents) <= keys
            and type(profile_observation) is dict and set(profile_observation) <= (_PROFILE_INPUTS | _NOTIFICATION_INPUTS),
            "egress-vault-observation")
    if (any(documents.get(k) is None for k in keys)
            or any(profile_observation.get(k) is None for k in _PROFILE_INPUTS)):
        return missing
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    require(type(snapshot) is dict and set(snapshot) <= {output}, "egress-vault-snapshot")
    candidate = snapshot.get(output)
    if candidate is None or candidate == {}:
        return missing
    require(type(candidate) is dict, "egress-vault-output")
    if edge_id == "E118":
        if any(k in candidate and candidate[k] is None for k in (
                "firewall_arn", "attached_policy_arn", "firewall_policy_arn", "rule_group_arn", "endpoint_ids_by_az")):
            return missing
        endpoints = candidate["endpoint_ids_by_az"]
        require(type(endpoints) is dict, "egress-endpoints")
        if not endpoints or None in endpoints.values():
            return missing
    else:
        require(type(candidate["vault_address"]) is str, "vault-address")
        if candidate["vault_address"] != "https://vault.vault.svc.cluster.local:8200":
            return _profile_blocked("egress-vault-scope-unregistered")
        for key in ("application_roles", "database_roles"):
            roles = candidate[key]
            if roles is None:
                return missing
            require(type(roles) is dict, "vault-role-map")
            if None in roles.values() or (key == "application_roles" and not roles):
                return missing
    data = _strict(envelope, 4_000_000)
    require(type(data) is dict, "egress-vault-envelope")
    if data.get("state_identity") is None:
        return _profile_blocked("egress-vault-state-missing")
    if any(data.get(k) is None for k in ("readiness", "approval_ref", "evidence_refs")) or data["evidence_refs"] == []:
        return missing
    compiled[3](data)
    root = producer.split(":")[0]
    scope, payload = expected_scope, data["payload"]
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == 1
            and data["interface_id"] == name and data["evidence_class"] == "OFFLINE"
            and data["producer"] == {"root": root, "phase": producer}
            and data["consumer"] == {"root": phase.split(":")[0], "phase": phase}
            and type(scope) is dict and scope == data["deployment_scope"] == data["resource_scope"] == payload["scope"]
            and scope["partition"] == "aws" and scope["region"] == "ca-central-1"
            and scope["account_id"] != "000000000000", "egress-vault-envelope-identity")
    require(candidate == payload and digest(candidate) == digest(payload) == data["payload_sha256"]
            and type(payload["schema_version"]) is int and payload["schema_version"] == 1
            and payload["status"] == "BLOCKED" and payload["activation_permitted"] is False
            and same_scope_arns(payload, scope), "egress-vault-candidate")
    _candidate_strings(payload)
    compiled[5][name](payload)
    if scope["environment"] != "dev":
        return _profile_blocked("egress-vault-scope-unregistered")
    require(isinstance(now, datetime) and now.utcoffset() is not None, "egress-vault-clock")
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30)
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "egress-vault-freshness")
    if root not in context["state_registry"]:
        return _profile_blocked("egress-vault-state-missing")
    _egress_vault_origin(data, scope, context, root)
    selected = _delivery_hash(data["selection_payload_sha256"])
    anchor = context.get("selection_anchors", {}).get(digest(scope))
    if anchor is None:
        return missing
    require(selected == anchor["payload_sha256"], "egress-vault-selection-anchor")
    profile, selection = _egress_vault_profile(edge_id, profile_observation, scope, context_bytes, context_digest,
                                              now, selected)
    if profile is None:
        return _profile_blocked("egress-vault-profile-incomplete")
    require(payload["selection_sha256"] == selection["sha256"], "egress-vault-selection-v1")
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(g) != "CLOSED" for g in compiled[0][edge_id]["evidence_gate_ids"])):
        return _profile_blocked("egress-vault-readiness")
    return _egress_vault_comparison(edge_id, data, producer_snapshot_bytes, profile, selection,
                                    profile_observation, documents, context, now)


@_boundary
def _egress_vault_group(results, inbound, envelopes, observations, reviews):
    if "E118" not in inbound:
        return
    pair = ("E117", "E118")
    if any(results.get(eid, {}).get("status") != "READY_OFFLINE" for eid in pair):
        for eid in pair:
            if eid in results and results[eid]["status"] == "READY_OFFLINE":
                results[eid] = _profile_blocked("egress-vendor-group-required")
        return
    vendor, egress = (results[eid] for eid in pair)
    require(vendor["payload"]["scope"] == egress["payload"]["scope"]
            and all(vendor[key] == egress[key] for key in ("profile_binding_sha256", "selection_payload_sha256",
                                                           "consumer_commit", "consumer_tree")),
            "egress-vendor-generation")
    destination, adapter = (_lake_document(doc, "consumer_input")["fields"]
                            for doc in (observations["E117"], reviews["E118"]))
    require(all(destination[key] == adapter[key] for key in ("delivery_mode", "endpoint_url", "allowed_hosts")),
            "egress-vendor-destination")
    left, right = (_storage_refs(_strict(envelopes[eid], 4_000_000)) for eid in pair)
    require(left.isdisjoint(right), "egress-vendor-reference-reuse")


def _source_inventory(contracts, edges, versions):
    require(set(LEGACY_SOURCE_REGISTER) == {f"E{i:03}" for i in range(1, 93)}
            and set(DEPENDENT_SOURCE_EDGES) == {f"E{i:03}" for i in range(120, 141)}, "source-register-range")
    register = {}
    for eid, row in _SOURCE_ROWS.items():
        name, version, producer, consumer, kind, output, projection, target, when, gates = row
        register[eid] = dict(edge_id=eid, interface_id=name, version=version, producer=producer, consumer=consumer,
                             source_kind=kind, output_selector=output, projection=projection, input_name=target)
        require(type(versions[name]) is int and versions[name] == version and edges[eid] == dict(
            edge_id=eid, interface_id=name, producer=producer, consumer=consumer, required_when=when,
            evidence_gate_ids=gates, evidence_gate_ids_rc01=[g.replace("-", "") for g in gates],
            graph="deploy", on_missing="BLOCK", readiness="VERIFIED_FOR_EXECUTION_CLASS",
            scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
            teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"), "source-edge-contract")
        if eid in _NOTIFICATION_ROWS:
            if eid != "E067":
                descriptor = next(x for x in _NOTIFICATION_DESCRIPTORS if x["interface_id"] == name)
                require(descriptor in contracts["interfaces"]
                        and contracts["requirements"][name] == contracts["requirements"]["storage-ref"]
                        and {k for k, edge in edges.items() if edge["interface_id"] == name}
                        == {k for k, spec in _NOTIFICATION_ROWS.items() if spec[0] == name}, "notification-descriptor")
        elif eid in DEPENDENT_SOURCE_EDGES and name not in ("key-ref", "network-v2", "storage-ref"):
            descriptor = next(x for x in contracts["interfaces"] if x["interface_id"] == name)
            require(descriptor == dict(interface_id=name, version=1, schema="interface-envelope-v2 + interface-payloads." + name,
                    status="SPECIFIED_SOURCE_CANDIDATE", producer_output=output.split(".")[0])
                    and contracts["requirements"][name] == contracts["requirements"]["storage-ref"]
                    and {k for k, edge in edges.items() if edge["interface_id"] == name}
                    == {k for k, spec in DEPENDENT_SOURCE_EDGES.items() if spec[0] == name}, "source-descriptor")
    require(digest(register) == digest(contracts["source_binding_register"]), "source-register")


_SOURCE_SELECTION = {"E120": "E103", "E121": "E096", "E122": "E094", "E123": "E095", "E124": "E095",
                     "E125": "E096", "E126": "E094", "E127": "E095", "E128": "E103", "E129": "E103",
                     "E130": "E103", "E131": "E103", "E132": "E103", "E133": "E103", "E135": "E102"}
_SOURCE_SELECTION.update({key: "E100" for key in ("E065", "E136", "E137", "E138", "E140")})
_SOURCE_SELECTION.update({key: "E101" for key in ("E067", "E139")})
_SOURCE_GROUPS = {
    "E120": ("E132", "E133", "E050", "E134"), "E132": ("E120", "E133", "E050", "E134"),
    "E121": ("E011",), "E122": ("E013",), "E123": ("E014", "E124"), "E124": ("E014", "E123"),
    "E125": ("E011", "E121"), "E126": ("E013", "E122"), "E127": ("E014", "E123", "E124"),
    "E128": ("E125", "E121", "E011"), "E129": ("E126", "E122", "E013"),
    "E130": ("E127", "E123", "E124", "E014"), "E131": ("E127", "E123", "E124", "E014"),
    "E133": ("E050",), "E135": ("E056",),
    "E053": ("E052", "E054", "E120", "E132", "E133", "E050", "E134"),
    "E054": ("E052", "E053", "E120", "E132", "E133", "E050", "E134"),
}


def _source_companions(eid, profile):
    if eid in _NOTIFICATION_ROWS:
        roots = set(profile["roots_selected"])
        logs = {edge for root, edge in (("platform", "E136"), ("serverless-api", "E137")) if root in roots}
        plan = profile.get("notification_key_plan", {})
        routes = plan.get("notification_routes", [])
        topic = {"E033"} if "sns" in routes else set()
        helix = "obs.helix.events" in plan.get("key_consumers", {}).get("observability", {}).get("purposes", [])
        if eid == "E065":
            return logs | topic
        if eid == "E138":
            return {"E035"}
        if eid == "E139" or (eid == "E067" and helix):
            return (logs | {"E033", "E034", "E035", "E036", "E065", "E066", "E067", "E138", "E139", "E140"}) - {eid}
        if eid == "E067":
            return {"E065", "E066"} | logs | topic
        return set()
    members = set(_SOURCE_GROUPS.get(eid, ()))
    compute = {"E121": "E125", "E122": "E126", "E123": "E127", "E124": "E127"}.get(eid)
    if compute and _SOURCE_ROWS[compute][3] in profile["selected_phases"]:
        members.add(compute)
    return members


def _source_selected(eid, profile, selection):
    choices = selection["or"]
    if eid in ("E126", "E129", "E068"):
        return choices["event_streaming"] == "amazon_msk"
    if eid == "E131":
        return profile["flags"]["data.opensearch"] is True or choices["ai_search"] == "amazon_opensearch_service"
    if eid == "E135":
        return choices["artifact_registry"] == "jfrog_artifactory"
    return True


def _subset(value, names):
    return {k: value[k] for k in names.split()}


def _source_keys(payload, scope):
    keys = payload["keys"]
    require(set(keys) == {"logs", "data", "ops", "security", "backup", "eks-secrets"}, "key-domains")
    for domain, key in keys.items():
        _storage_key(key["key_arn"], scope["account_id"])
        require(key["alias_name"] == "alias/" + scope["project"] + "-dev-kms-" + domain, "key-alias")
    arns = sorted(key["key_arn"] for key in keys.values())
    require(len(set(arns)) == 6, "duplicate-source-key")
    return arns


def _capacity_input(eid, payload, details):
    rows = payload["subnets"]
    keys = details["selected_subnet_keys"]
    require(type(keys) is list and 0 < len(keys) == len(set(keys)) and set(keys) <= rows.keys()
            and digest(details) == digest(dict(vpc_id=payload["vpc_id"], subnet_records_sha256=digest(rows),
                                               selected_subnet_keys=keys)), "capacity-placement")
    vpc = ipaddress.IPv4Network(payload["vpc_cidr"], strict=True)
    require(str(vpc) == payload["vpc_cidr"] and 16 <= vpc.prefixlen <= 28, "capacity-vpc")
    ids, networks, labels, zones = set(), [], {}, {}
    projected = {}
    tiers = {"E121": {"database"}, "E122": {"private"}, "E123": {"warehouse", "private"}}[eid]
    for key, row in rows.items():
        az, zone = row["availability_zone"], row["availability_zone_id"]
        network = ipaddress.IPv4Network(row["cidr_block"], strict=True)
        require(key == row["tier"] + "/" + row["subnet_key"] and row["vpc_id"] == payload["vpc_id"]
                and row["subnet_id"] not in ids and labels.setdefault(az, zone) == zone
                and zones.setdefault(zone, az) == az and network.subnet_of(vpc) and network.prefixlen <= 28
                and str(network) == row["cidr_block"] and not any(network.overlaps(n) for n in networks)
                and (eid != "E123" or re.fullmatch("[A-Za-z0-9_-]{1,128}", row["subnet_key"])), "capacity-subnet")
        ids.add(row["subnet_id"])
        networks.append(network)
        remaining, reserve = row["planned_remaining_ipv4"], row["required_free_ipv4"]
        require(all(n is None or type(n) is int and 0 <= n <= network.num_addresses - 5
                    for n in (remaining, reserve)), "capacity-budget")
        if key in keys:
            require(row["tier"] in tiers, "capacity-tier")
            if eid == "E123" and (row["planning_status"] != "within_static_ceiling"
                                  or None in (remaining, reserve) or remaining < reserve):
                return None
        projected[key] = row if eid == "E123" else _subset(
            row, "tier subnet_key subnet_id vpc_id availability_zone availability_zone_id route_table_id")
    result = _subset(payload, "interface_version scope vpc_id")
    if eid != "E121":
        result["vpc_cidr"] = payload["vpc_cidr"]
    return dict(result, subnets=projected)


def _endpoint_input(payload, details):
    conn = payload["connection"]
    ids, tables, policies = set(), set(), {}
    for kind in ("gateway", "interface"):
        policies[kind] = {}
        for key, item in conn[kind].items():
            require(item["service_name"] == "com.amazonaws.ca-central-1." + key and item["endpoint_id"] not in ids,
                    "endpoint-inventory")
            ids.add(item["endpoint_id"])
            policies[kind][key] = _subset(item, "policy_mode configured_policy_sha256")
            if kind == "gateway":
                routes = item["configured_route_table_ids"]
                target = item["configured_warehouse_route_table_id"]
                require(sorted(set(routes)) == routes == item["observed_route_table_ids"]
                        and (target is None or target in routes), "endpoint-route")
                tables.update(routes)
                if item["policy_mode"] != "structured":
                    return None
            else:
                groups = item["security_group_ids"]
                require(sorted(set(groups)) == groups and (item["policy_mode"] == "scoped")
                        == (item["configured_policy_sha256"] is not None), "endpoint-policy")
                if item["policy_mode"] != "scoped":
                    return None
    if not ids:
        return None
    require(len(ids) <= 128 and len(tables) <= 64 and digest(details) == digest(dict(
        vpc_id=conn["vpc_id"], endpoint_policy_sha256=digest(policies), verified_route_table_ids=sorted(tables),
        verified_endpoint_ids=sorted(ids))), "endpoint-review")
    return payload


def _boundary_input(eid, payload, details, choices, flags):
    projection = dict(payload)
    sources, destinations = set(), set()
    if eid == "E129":
        node = payload["application_node_security_group_id"]
        destinations.add(payload["broker_security_group_id"])
        transport = dict(port=9098, protocol="tcp", tls_required=True)
        projection.pop("status")
        projection.pop("activation_permitted")
    elif eid == "E131":
        boundaries = payload["boundaries"]
        purposes = set()
        if flags["data.opensearch"]:
            purposes.add("a4-data")
        if choices["ai_search"] == "amazon_opensearch_service":
            purposes.add("ai-vector")
        require(set(boundaries) == purposes and purposes, "search-boundaries")
        transport = {}
        node = details["node_security_group_id"]
        for purpose, item in boundaries.items():
            allowed = item["approved_source_security_group_ids"]
            require(allowed["eks-node"] == node and ("emr" not in allowed or
                    purpose == "a4-data" and allowed["emr"] != node), "search-sources")
            sources.update(allowed.values())
            destinations.add(item["security_group_id"])
            transport[purpose] = _subset(item, "port protocol tls_required")
        require(len(destinations) == len(boundaries), "search-destinations")
    else:
        if eid == "E128":
            require(payload["engine"] == choices["relational_database"], "database-engine")
        else:
            projection.pop("activation_permitted")
        node = payload["approved_source_security_group_ids"]["eks-node"]
        destinations.add(payload["security_group_id"])
        transport = payload["client_tls_contract"]
    sources.add(node)
    require(destinations.isdisjoint(sources) and digest(details) == digest(dict(
        vpc_id=payload["vpc_id"], node_security_group_id=node, destination_security_group_ids=sorted(destinations),
        transport_contract_sha256=digest(transport))), "boundary-transport")
    return projection


def _source_dns(host):
    require(type(host) is str and len(host) <= 253 and "." in host and all(
        re.fullmatch("[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", label) for label in host.split(".")), "source-host")


def _typed_input(eid, payload, details, scope, origin, compiled, selection, profile):
    account = scope["account_id"]
    prefix = scope["project"] + "-dev"
    if eid in ("E120", "E132"):
        require(type(origin) is dict and set(origin) == {"origin_domain_name", "truststore_version", "custom_origin"}
                and origin["custom_origin"] is True, "custom-origin")
        _source_dns(origin["origin_domain_name"])
        version = origin["truststore_version"]
        require(re.fullmatch("[A-Za-z0-9._+=/-]{1,255}", version)
                and version.lower() not in ("latest", "null", "placeholder"), "truststore-version")
        if eid == "E120":
            arn = payload["regional_waf_acl_arn"]
            require(re.fullmatch("arn:aws:wafv2:ca-central-1:" + account + ":regional/webacl/[A-Za-z0-9_-]+/" + _UUID,
                                 arn), "regional-waf")
            expected = dict(acl_scope="REGIONAL", acl_arn=arn, owner_account_id=account)
            value = dict(scope=scope, regional_waf_acl_arn=arn)
        else:
            _storage_projection("storage-ref", payload, scope, compiled[5])
            bucket = payload["buckets"]["mtls-truststore"]
            expected = dict(bucket_arn=bucket["bucket_arn"], owner_account_id=account, versioning_enabled=True,
                            truststore_version=version, truststore_object_key="truststore.pem")
            value = dict(scope=scope, buckets={"mtls-truststore": bucket})
    elif eid in ("E121", "E122", "E123"):
        return _capacity_input(eid, payload, details)
    elif eid == "E124":
        return _endpoint_input(payload, details)
    elif eid in ("E125", "E126", "E127"):
        require(payload["cluster_name"] == prefix + "-eks" and payload["cluster_arn"]
                == "arn:aws:eks:ca-central-1:" + account + ":cluster/" + payload["cluster_name"], "compute-cluster")
        expected = dict(_subset(payload, "cluster_arn vpc_id node_security_group_id"),
                        node_security_group_owner_account_id=account)
        value = dict(payload)
        if eid == "E125":
            value.pop("status")
    elif eid in ("E128", "E129", "E130", "E131"):
        return _boundary_input(eid, payload, details, selection["or"], profile["flags"])
    elif eid == "E133":
        keys = details["approved_vpc_link_subnet_keys"]
        zones = payload["subnet_az_ids"]["private"]
        private = payload["private_subnet_ids"]
        require(type(keys) is list and 2 <= len(keys) == len(set(keys)) == len({zones[k] for k in keys})
                == len({private[k] for k in keys}) and all(private[k] not in payload["public_subnet_ids"].values()
                and re.fullmatch("[a-z]{3,5}[0-9]+-az[1-9][0-9]*", zones[k]) for k in keys), "api-link")
        expected = dict(vpc_id=payload["vpc_id"], subnet_az_ids_sha256=digest(payload["subnet_az_ids"]),
                        approved_vpc_link_subnet_keys=keys)
        value = dict(_subset(payload, "interface_version scope vpc_id private_subnet_ids public_subnet_ids"),
                     subnet_az_ids=dict(private=zones))
    elif eid == "E134":
        expected = dict(key_inventory_sha256=digest(payload["keys"]), owner_account_id=account,
                        verified_key_arns=_source_keys(payload, scope))
        value = payload
    else:
        host, purpose, image = details["docker_host"], details["purpose"], details["image_ref"]
        _source_dns(host)
        require(payload["local"] == prefix + "-docker-local" and payload["mirror"] == prefix + "-docker-mirror-local"
                and payload["remote"] in (None, prefix + "-docker-remote") and payload["virtual"] == prefix + "-docker"
                and purpose in ("synthetic-app", "dbt"), "application-repository")
        repository = host + "/" + payload["local"] + "/" + purpose
        require(re.fullmatch(re.escape(repository) + "@sha256:[0-9a-f]{64}", image), "application-image")
        expected = dict(docker_host=host, tenant_identity_sha256=_delivery_hash(details["tenant_identity_sha256"]),
                        repository_keys_sha256=digest(payload), purpose=purpose, image_ref=image)
        value = dict(artifactory_host=host, purpose=purpose, repository=repository, image_ref=image)
    require(digest(details) == digest(expected), "dependency-readback")
    return value


def _source_snapshot(eid, raw, payload):
    selector = _SOURCE_ROWS[eid][5]
    name, *path = selector.split(".")
    snapshot = _strict(raw, 131072)
    if snapshot is None or snapshot == {}:
        return None
    require(type(snapshot) is dict, "source-snapshot")
    if eid in ("E050", "E055"):
        require(set(snapshot) == {"platform", "private_ingress"} and set(snapshot["platform"]) == {
            "cluster_name", "cluster_arn", "oidc_provider_arn"}, "platform-snapshot")
        return dict(snapshot["platform"], private_ingress=snapshot["private_ingress"])
    if eid == "E051":
        require(set(snapshot) == {"lambda_function_arn", "lambda_function_name"}, "lambda-snapshot")
        return snapshot
    current = snapshot
    for key in (name, *path):
        if current is None or current == {}:
            return None
        if key == "value" and _SOURCE_ROWS[eid][0] == "key-ref":
            require(set(current) == {"value", "status"}, "source-key-shape")
            if current["status"] != "PRODUCER_WIRED":
                return None
        else:
            require(type(current) is dict and set(current) == {key}, "source-selector")
        current = current[key]
    if current is None or current == {}:
        return None
    if eid in ("E136", "E137"):
        logs = [current] if eid == "E136" else current
        require(type(logs) is list and len(logs) == (1 if eid == "E136" else 2), "notification-log-count")
        bare = []
        for value in logs:
            require(re.fullmatch(r"arn:aws:logs:ca-central-1:[0-9]{12}:log-group:[A-Za-z0-9._/#-]{1,180}(:[*])?", value),
                    "notification-log-name")
            bare.append(value.removesuffix(":*"))
        require(len(set(bare)) == len(bare), "duplicate-log-owner")
        return dict(log_group_arns=sorted(bare))
    if eid == "E056":
        return dict(repositories=current, inventory_sha256=payload["inventory_sha256"])
    if eid == "E066":
        machines = current["state_machine_arns"]
        require(type(machines) is dict and set(machines) == {"approval_readback"}, "operations-machines")
        return dict(current, state_machine_arns=[machines[k] for k in sorted(machines)])
    if eid == "E068":
        resources = current["resources"]
        require(set(current) == {"topics", "resources"} and set(resources) == {"msk_connection"}
                and set(resources["msk_connection"]) == {"cluster_arn"}, "stream-source")
        return dict(topics=current["topics"], msk_cluster_arn=resources["msk_connection"]["cluster_arn"])
    if eid == "E073":
        require(set(current) == {"route_ids", "route_catalog_sha256"}, "route-source")
        return dict(route_ids=current["route_ids"], catalog_sha256=current["route_catalog_sha256"])
    if _SOURCE_ROWS[eid][0] == "backend-ref":
        root = _SOURCE_ROWS[eid][3].split(":")[0]
        require(set(current) == {"bucket", "region", "use_lockfile", "keys"}
                and set(current["keys"]) == {root}, "backend-source")
        return dict(bucket_name=current["bucket"], region=current["region"], use_lockfile=current["use_lockfile"],
                    key=current["keys"][root], expected_bucket_owner=payload["expected_bucket_owner"])
    return current


def _legacy_source_input(eid, data, details, scope, selection, compiled, now):
    name, payload = data["interface_id"], data["payload"]
    account = scope["account_id"]
    iam = "arn:aws:iam::" + account + ":"
    regional = ":ca-central-1:" + account + ":"

    def arn(value, service, resource):
        require(re.fullmatch("arn:aws:" + service + regional + resource, value), "source-service-arn")

    if name == "network-v1":
        require(set(details) == {"network_v2", "receipt", "receipt_sha256"}, "network-composition")
        raw = details["receipt"].encode("utf-8")
        _strict(raw, 128000)
        bound = compose_network_v1_binding(payload, details["network_v2"], raw,
                                           expected_receipt_digest=details["receipt_sha256"],
                                           expected_scope=scope, now=now)
        require(bound["source_commit"] == data["source_commit"] and all(
            data["state_identity"][key] == value for key, value in bound["state_identity"].items()), "network-origin")
        return payload
    # Retained observations corroborate the exact existing interface schema.
    require(digest(details) == digest(payload), "legacy-observed-payload")
    if name == "key-ref":
        _source_keys(payload, scope)
    elif name == "identity-ref":
        require(re.fullmatch(iam + r"policy/(?:[A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,128}",
                             payload["permission_boundary_arn"])
                and payload["permission_boundary_arn"].split("/")[-1].lower() != "default"
                and all(re.fullmatch(iam + r"role/(?:[A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}", role)
                        for role in payload["roles"].values()), "identity-owner")
    elif eid == "E003":
        if payload["association_mode"] != "ENFORCE":
            return None
    elif eid in ("E004", "E005"):
        arn(payload["firewall_arn"], "network-firewall", "firewall/[A-Za-z0-9_-]+")
        if eid == "E004":
            arn(payload["policy_arn"], "network-firewall", "firewall-policy/[A-Za-z0-9_-]+")
            require(payload["endpoint_ids_by_az_id"].keys() == payload["subnet_ids_by_az_id"].keys(), "firewall-zones")
        elif payload["logging_ready"] is not True:
            return None
    elif eid == "E008":
        if payload["activation_phase"] != "VERIFIED" or payload["direct_nat_route_present"] is not False:
            return None
    elif eid in ("E047", "E049", "E054"):
        parameter = "/" + scope["project"] + "/dev/ca-central-1/pki/backend-client-certificate-arn"
        require(payload["certificate_parameter_name"] == parameter, "source-certificate-parameter")
        if eid == "E047":
            for field in ("root_ca_arn", "subordinate_ca_arn"):
                arn(payload[field], "acm-pca", "certificate-authority/" + _UUID)
            require(payload["root_ca_arn"] != payload["subordinate_ca_arn"], "source-ca")
        else:
            if payload["state"] != "READY" or not payload.get("certificate_arn"):
                return None
            arn(payload["certificate_arn"], "acm", "certificate/" + _UUID)
            require(not payload["certificate_arn"].endswith("/00000000-0000-0000-0000-000000000000"),
                    "source-certificate")
    elif eid in ("E050", "E055"):
        arn(payload["cluster_arn"], "eks", "cluster/" + re.escape(payload["cluster_name"]))
        require(re.fullmatch(iam + r"oidc-provider/oidc\.eks\.ca-central-1\.amazonaws\.com/id/[A-Za-z0-9]+",
                             payload["oidc_provider_arn"]), "platform-oidc")
        ingress = payload["private_ingress"]
        keys = ("interface_version scope nlb_arn nlb_dns_name nlb_zone_id listener_arn target_group_arn "
                "target_group_name nlb_security_group_id vpc_link_client_security_group_id private_subnet_ids "
                "vpc_id backend_target_port cross_zone_enabled")
        require(set(ingress) == set(keys.split()) and type(ingress["interface_version"]) is int
                and ingress["interface_version"] == 1 and ingress["backend_target_port"] == 8443
                and ingress["scope"] == _subset(scope, "environment partition account_id region")
                and type(ingress["cross_zone_enabled"]) is bool and ingress["private_subnet_ids"], "platform-ingress")
        for key, prefix in (("nlb_arn", "loadbalancer/net/"), ("listener_arn", "listener/net/"),
                            ("target_group_arn", "targetgroup/")):
            arn(ingress[key], "elasticloadbalancing", prefix + "[A-Za-z0-9/-]+")
        for key, prefix in (("vpc_id", "vpc"), ("nlb_security_group_id", "sg"), ("vpc_link_client_security_group_id", "sg")):
            require(re.fullmatch(prefix + "-([0-9a-f]{8}|[0-9a-f]{17})", ingress[key]), "platform-network")
        require(all(re.fullmatch("subnet-([0-9a-f]{8}|[0-9a-f]{17})", v)
                    for v in ingress["private_subnet_ids"].values()), "platform-subnet")
        _source_dns(ingress["nlb_dns_name"])
        require(re.fullmatch("[A-Za-z0-9-]+", ingress["target_group_name"])
                and re.fullmatch("[A-Z0-9]+", ingress["nlb_zone_id"]), "platform-ingress-metadata")
        if eid == "E050":
            return _subset(ingress, "interface_version scope vpc_id nlb_arn vpc_link_client_security_group_id private_subnet_ids backend_target_port")
    elif eid == "E051":
        arn(payload["lambda_function_arn"], "lambda", "function:" + re.escape(payload["lambda_function_name"]))
    elif eid == "E052":
        require(payload["distribution_arn"] == "arn:aws:cloudfront::" + account + ":distribution/"
                + payload["distribution_id"], "source-distribution")
    elif eid == "E056":
        _delivery_hash(payload["inventory_sha256"])
        for repo in payload["repositories"].values():
            arn(repo["repository_arn"], "ecr", "repository/[a-z0-9._/-]+")
            require(repo["repository_url"] == account + ".dkr.ecr.ca-central-1.amazonaws.com/"
                    + repo["repository_arn"].split("/", 1)[1], "source-ecr")
    elif eid == "E057":
        arn(payload["cluster_arn"], "eks", "cluster/" + scope["project"] + "-dev-eks")
    elif eid == "E059" and payload["state"] != "READY":
        return None
    elif eid == "E060":
        arn(payload["capability_arn"], "eks", "capability/[A-Za-z0-9_./-]+")
    elif eid == "E061":
        require(payload["engine"] == selection["or"]["relational_database"].removesuffix("ql")
                and payload["port"] == 5432, "database-connection")
        _credential_reference(payload["master_secret_arn"], account)
    elif eid == "E062":
        arn(payload["vault_arn"], "backup", "backup-vault:[A-Za-z0-9_-]+")
        if "air_gapped_vault_arn" in payload:
            arn(payload["air_gapped_vault_arn"], "backup", "backup-vault:[A-Za-z0-9_-]+")
    elif eid == "E063":
        arn(payload["resource_arn"], "rds", "(db|cluster):[A-Za-z0-9-]+")
    elif eid == "E064" and payload["state"] != "COVERED":
        return None
    elif eid == "E066":
        arn(payload["event_bus_arn"], "events", "event-bus/[A-Za-z0-9_.-]+")
        for value in payload["tables"].values():
            arn(value, "dynamodb", "table/[A-Za-z0-9_.-]+")
        for value in payload["state_machine_arns"]:
            arn(value, "states", "stateMachine:[A-Za-z0-9_-]+")
    elif eid == "E068":
        arn(payload["msk_cluster_arn"], "kafka", "cluster/[A-Za-z0-9_-]+/[a-f0-9-]+")
        require(payload["topics"] == sorted(set(payload["topics"])), "stream-topics")
    elif eid in ("E069", "E071", "E072"):
        role = {"E069": "copy_role_arn", "E071": "execution_role_arn", "E072": "role_arn"}[eid]
        require(re.fullmatch(iam + "role/[A-Za-z0-9+=,.@_/-]+", payload[role]), "source-role")
        if eid != "E072":
            bucket = payload["bucket_arn" if eid == "E069" else "dag_bucket_arn"]
            require(re.fullmatch("arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket), "source-bucket")
        if eid == "E069":
            require(all(payload["prefix"][:-1].split("/")), "sink-prefix")
        if eid == "E071":
            arn(payload["environment_arn"], "airflow", "environment/[A-Za-z0-9_-]+")
    elif eid == "E070":
        for field in ("namespace", "workgroup"):
            arn(payload[field + "_arn"], "redshift-serverless", field + "/" + _UUID)
    elif eid == "E073":
        require(payload["route_ids"] == sorted(set(payload["route_ids"])), "source-route-order")
    elif name == "backend-ref":
        root = compiled[2][data["consumer"]["root"]]
        require("S3" in root["backend_modes"] and payload["expected_bucket_owner"] == account
                and payload["key"] == root["s3_key_template"].format(**scope)
                and payload["region"] == scope["region"] and payload["use_lockfile"] is True, "backend-comparison")
    return payload


_DEPENDENCY_DOCS = {"consumer_input_bytes", "consumer_input_raw_sha256", "source_readback_bytes",
                    "source_readback_raw_sha256"}


def _source_profile(observation, scope, context_bytes, context_digest, now, context):
    require(type(observation) is dict and set(observation) <= (_PROFILE_INPUTS | _NOTIFICATION_INPUTS), "dependency-profile")
    if any(observation.get(k) is None for k in _PROFILE_INPUTS):
        return None
    require(observation["edge_id"] in SELECTION_EDGES, "dependency-profile")
    _security_profile_input(observation, observation["edge_id"])
    bound = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                   now=now, **observation)
    if bound["status"] == "BLOCKED":
        return None
    raw = _strict(observation["profile_bytes"], 131072)
    reference = _strict(observation["producer_snapshot_bytes"], 131072)[OUTPUT]
    _selection_validator()(reference, expected_scope=scope)
    require(bound["status"] == "PROFILE_BOUND_OFFLINE" and bound["activation_permitted"] is False
            and digest(raw) == bound["profile_sha256"] and digest(reference) == bound["selection_payload_sha256"]
            == context["selection_anchors"][digest(scope)]["payload_sha256"], "dependency-selection")
    return bound, raw, reference["selection"]


def _source_limits(value):
    if type(value) is dict:
        require(len(value) <= 256, "source-map-size")
        for key, item in value.items():
            _source_limits(key)
            _source_limits(item)
    elif type(value) is list:
        require(len(value) <= 256, "source-array-size")
        for item in value:
            _source_limits(item)
    elif type(value) is str:
        require(re.fullmatch("[ -~]{1,255}", value) and "://" not in value, "source-string")


_NOTIFICATION_DOCUMENTS = {
    "kms-key-v1": "key_arn alias_name key_manager key_state key_spec key_usage enabled rotation_enabled",
    "kms-policy-v1": "key_arn base_policy expected_policy actual_policy statement_digests",
    "sns-topic-v1": "topic_arn kms_key_arn policy subscriptions publishers",
    "sqs-queue-v1": "queue_arn queue_url kms_key_arn sqs_managed_sse_enabled visibility_timeout_seconds message_retention_seconds receive_wait_time_seconds redrive_policy redrive_allow_policy policy",
    "sqs-queue-v2": "queue_arn queue_url kms_key_arn policy reader reader_generation requested_attribute_names attributes",
    "event-bus-v1": "event_bus_arn kms_key_arn policy archive_arns rule_arns",
    "event-archive-v1": "archive_arn source_bus_arn kms_key_arn retention_days event_pattern state",
    "dynamodb-table-v1": "table_arn table_name key_schema billing_mode sse_type kms_key_arn sse_status pitr_enabled pitr_days deletion_protection_enabled ttl_enabled ttl_attribute",
    "logs-group-v1": "log_group_arn kms_key_arn retention_in_days log_group_class deletion_protection_enabled",
    "sfn-workflow-v1": "state_machine_arn role_arn definition_sha256 encryption_type kms_key_arn kms_data_key_reuse_period_seconds state_machine_type status",
    "iam-effective-v1": "role_arn role_id trust inline_policies attached_policies boundary_arn boundary_version boundary_document effective_allowance_receipts",
    "kms-grants-v1": "key_arn grants",
    "helix-network-identity-v1": "vpc_id subnet_ids security_group_ids security_group_rules route_paths_by_private_subnet",
    "helix-function-v1": "function_arn execution_role_arn log_group_arn vpc_id subnet_ids security_group_ids runtime architecture timeout artifact_bucket artifact_key artifact_version artifact_sha256 environment_config_sha256",
    "helix-mapping-v1": "uuid event_source_arn function_arn state batch_size maximum_batching_window_in_seconds function_response_types maximum_concurrency",
    "helix-secret-metadata-v1": "secret_arn key_arn owner_identity_sha256 current_version_id version_stages credential_purpose tenant_identity_sha256 permission_receipt_sha256",
    "helix-rule-v1": "rule_arn event_bus_arn state event_pattern targets",
    "helix-transport-inventory-v1": "bus_rule_arns rule_targets_by_arn queue_consumers_by_arn sns_subscriptions_by_topic_arn redrive_sources_by_queue_arn pipe_sources_by_arn archive_replay_authorized",
    "helix-transport-inventory-v2": "bus_rule_arns rule_targets_by_arn queue_consumers_by_arn sns_subscriptions_by_topic_arn redrive_sources_by_queue_arn pipe_sources_by_arn archive_replay_authorized rule_managed_by listing_complete reader reader_generation"
}


def _notification_documents(eid, info, data, bound, scope, now, context, inventory):
    common = "schema_version scope edge_id selection_payload_sha256 profile_binding_sha256 consumer_commit consumer_tree documents"
    _sec_shape(info, common + (" producer_generation_sha256 consumer_state_identity source_inventory_sha256 bindings"
                               if eid in ("E033", "E035") else ""))
    _sec_exact(_subset(info, "scope selection_payload_sha256 profile_binding_sha256 consumer_commit consumer_tree"),
               dict(scope=scope, **_subset(bound, "selection_payload_sha256 profile_binding_sha256 consumer_commit consumer_tree")))
    require(type(info["schema_version"]) is int and info["schema_version"] == 1
            and info["edge_id"] == eid and type(info["documents"]) is dict and 0 < len(info["documents"]) <= 128,
            "notification-documents")
    refs, documents = set(), {}
    for key, item in info["documents"].items():
        require(type(key) is str and key, "notification-document-id")
        _sec_shape(item, "kind raw_sha256 evidence_ref document")
        doc, ref = item["document"], item["evidence_ref"]
        _sec_shape(doc, "schema_version scope owner_root source_commit source_tree state_identity observed_at valid_until kind body")
        owner = doc["owner_root"]
        require(ref in data["evidence_refs"] and ref not in refs and doc["scope"] == scope
                and type(doc["schema_version"]) is int and doc["schema_version"] == 1
                and item["kind"] == doc["kind"] and instant(doc["observed_at"]) <= now < instant(doc["valid_until"])
                and doc["source_commit"] in context["reviewed_commits"]
                and context["reviewed_commit_trees"][doc["source_commit"]] == doc["source_tree"]
                and digest(doc["state_identity"]) == digest(context["state_registry"][owner])
                and item["raw_sha256"] == digest(doc) == context["evidence_catalog"][ref]["sha256"],
                "notification-document-generation")
        if owner == data["producer"]["root"]:
            _sec_exact(_subset(doc, "source_commit source_tree state_identity"), _subset(data, "source_commit source_tree state_identity"))
        if owner in inventory["roots"]:
            _sec_exact(_subset(doc, "source_commit source_tree"), _subset(inventory["roots"][owner], "source_commit source_tree"))
        _sec_shape(doc["body"], _NOTIFICATION_DOCUMENTS[doc["kind"]])
        if doc["kind"] == "sqs-queue-v2":
            _queue_observation(doc["body"], context, now, scope, doc["observed_at"], ref)
        elif doc["kind"] == "helix-transport-inventory-v2":
            _independent_reader(context, now, doc["body"], "helix-transport-inventory")
        refs.add(ref)
        documents[key] = doc
    return documents, sorted(refs)


def _pipe_key_context(events, *, scope, key_arn, pipe_arn, role_arn, start, end, approved_key):
    """Compare a supplied CloudTrail pair only. No grant or policy selection authority."""
    require(approved_key in ("aws:pipes:arn", "aws:pipe:arn") and start < end
            and type(events) is list and len(events) == 2, "pipe-evidence")
    region, account = scope["region"], scope["account_id"]
    _storage_key(key_arn, account)
    require(pipe_arn.startswith(f"arn:aws:pipes:{region}:{account}:pipe/")
            and role_arn.startswith(f"arn:aws:iam::{account}:role/"), "pipe-scope")
    ids, actions = set(), set()
    for event in events:
        identity = event["userIdentity"]
        require(event["eventSource"] == "kms.amazonaws.com" and event["awsRegion"] == region
                and event["recipientAccountId"] == account and identity["accountId"] == account
                and identity["type"] == "AssumedRole"
                and identity["sessionContext"]["sessionIssuer"]["arn"] == role_arn
                and "errorCode" not in event and "errorMessage" not in event
                and start <= instant(event["eventTime"]) <= end
                and type(event["eventID"]) is str and event["eventID"]
                and event["requestParameters"]["keyId"] == key_arn, "pipe-kms-observation")
        _sec_exact(event["requestParameters"]["encryptionContext"], {approved_key: pipe_arn})
        ids.add(event["eventID"])
        actions.add(event["eventName"])
    require(len(ids) == 2 and actions == {"GenerateDataKey", "Decrypt"}, "pipe-kms-pair")


def _notification_bus_statements(bus):
    return [dict(Sid="B11BNotificationBusCrypto", Effect="Allow", Principal=dict(Service="events.amazonaws.com"),
        Action=["kms:GenerateDataKey", "kms:Decrypt"], Resource="*", Condition={"StringEquals": {
            "kms:EncryptionContext:aws:events:event-bus:arn": bus, "aws:SourceArn": bus}}),
        dict(Sid="B11BNotificationArchiveCrypto", Effect="Allow", Principal=dict(Service="events.amazonaws.com"),
             Action=["kms:GenerateDataKey", "kms:Decrypt", "kms:ReEncrypt*"], Resource="*",
             Condition={"StringEquals": {"kms:EncryptionContext:aws:events:event-bus:arn": bus}}),
        dict(Sid="B11BNotificationBusDescribe", Effect="Allow", Principal=dict(Service="events.amazonaws.com"),
             Action=["kms:DescribeKey"], Resource="*")]


def _topic_contract(body, scope, primary, sources):
    account = scope["account_id"]
    topic = body["topic_arn"]
    statements = []
    if sources:
        allow = dict(Effect="Allow", Principal={"Service": "cloudwatch.amazonaws.com"},
                     Action="sns:Publish", Resource=topic,
                     Condition={"ArnEquals": {"aws:SourceArn": sources[0] if primary else sources},
                                "StringEquals": {"aws:SourceAccount": account}})
        if not primary:
            allow["Sid"] = "HelixDispatchOnly"
        statements.append(allow)
    deny = dict(Effect="Deny", Principal="*", Action="sns:*", Resource=topic,
                Condition={"Bool": {"aws:SecureTransport": "false", "aws:PrincipalIsAWSService": "false"}})
    if not primary:
        deny["Sid"] = "DenyInsecureTransport"
        _sec_exact(body["subscriptions"], [])
    else:
        require(len(sources) == 1 and type(body["subscriptions"]) is list, "primary-subscriptions")
        # The caller keeps primary access unavailable without an independent subscriber population.
    _sec_exact(body["policy"], dict(Version="2012-10-17", Statement=statements + [deny]))
    _sec_exact(body["publishers"], sorted(sources))


def _fault_sources(scope):
    prefix = "arn:aws:cloudwatch:ca-central-1:" + scope["account_id"] + ":alarm:" + scope["project"]
    return [prefix + "-dev-alarm-helix-" + name for name in ("dlq", "backlog", "errors", "permanent")]



def _helix_forward_role(scope):
    return ("arn:aws:iam::" + scope["account_id"] + ":role/" +
            scope["project"] + "-dev-role-ops-helix-bus-forward")


def _helix_rules(scope):
    prefix = scope["project"] + "-dev"
    rule = "arn:aws:events:ca-central-1:" + scope["account_id"] + ":rule/"
    return (rule + prefix + "-rule-helix-forward",
            rule + prefix + "-eventbus-ops/" + prefix + "-rule-helix-dispatch")


_QUEUE_ATTRIBUTES = ("MessageRetentionPeriod", "ReceiveMessageWaitTimeSeconds", "RedriveAllowPolicy",
                     "RedrivePolicy", "SqsManagedSseEnabled", "VisibilityTimeout")
_QUEUE_STATES = ("VALUE_OBSERVED", "ABSENCE_CONFIRMED", "UNOBTAINABLE")
_QUEUE_TIMER_NAMES = ("VisibilityTimeout", "MessageRetentionPeriod", "ReceiveMessageWaitTimeSeconds")
# Attributes that GetQueueAttributes may omit when requested by name (DUET A1, DUET-11B-103a).
_QUEUE_ABSENT_NAMES = ("RedrivePolicy", "SqsManagedSseEnabled")
# X32-Q baseline (DUET-11B4-011..013): [VisibilityTimeout, MessageRetentionPeriod,
# ReceiveMessageWaitTimeSeconds] per lane.
_QUEUE_TIMERS = {"Q": [185, 345600, 20], "PD": [30, 1209600, 20], "TD": [30, 1209600, 20]}
# Listings whose pagination must be complete for the transport projection (DUET A4).
_HELIX_LISTINGS = ("ListArchives", "ListDeadLetterSourceQueues", "ListEventSourceMappings", "ListPipes",
                   "ListReplays", "ListRules", "ListSubscriptionsByTopic", "ListTargetsByRule")
# EventBridge target RetryPolicy ranges (DUET-11B-103a): MaximumEventAgeInSeconds and
# MaximumRetryAttempts, inclusive.
_RETRY_EVENT_AGE = (60, 86400)
_RETRY_ATTEMPTS = (0, 185)


def _independent_reader(context, now, body, kind):
    """Require the body's reader to be an active independent reader of this kind (DUET-11B-261).

    The reader is an entry of the trusted context's independent_readers, already validated
    against the context schema: same kind, ACTIVE, inside not_before <= now < expires_at, a
    producer other than itself and the generation the body reports.
    """
    readers, reader = context.get("independent_readers"), body["reader"]
    require(type(readers) is dict and type(reader) is str and reader in readers, "independent-reader")
    entry = readers[reader]
    require(entry["reader_id"] == reader and entry["kind"] == kind and entry["status"] == "ACTIVE"
            and entry["producer_id"] != reader
            and type(body["reader_generation"]) is int and entry["generation"] == body["reader_generation"]
            and instant(entry["not_before"]) <= now < instant(entry["expires_at"]), "independent-reader-state")
    return reader


def _absence_basis(basis, api, attribute, outcome, proof):
    """Require a verified SOURCE evidence record for one service-behaviour observation (DUET-11B-262).

    proof is (context, now, scope, producer): the record of context["evidence_catalog"] named by
    basis.evidence_id must match the basis digest, be VERIFIED, class SOURCE, of this scope,
    unexpired, verified by someone other than the observation's reader, and its subject must be
    exactly {api, attribute, outcome, generation}.
    """
    context, now, scope, producer = proof
    require(basis is not None, "absence-basis-required")
    _sec_shape(basis, "evidence_id generation digest")
    require(type(basis["evidence_id"]) is str and re.fullmatch("EV-[A-Z0-9-]{3,60}", basis["evidence_id"])
            and type(basis["generation"]) is int and basis["generation"] > 0
            and type(basis["digest"]) is str and re.fullmatch("[0-9a-f]{64}", basis["digest"]),
            "absence-basis-shape")
    record = context["evidence_catalog"].get(basis["evidence_id"])
    require(type(record) is dict and record["sha256"] == basis["digest"] and record["status"] == "VERIFIED"
            and record["class"] == "SOURCE" and record["scope"] == scope
            and record["verifier"] != producer and instant(record["expires_at"]) > now, "absence-basis-record")
    _sec_exact(record["subject"], dict(api=api, attribute=attribute, outcome=outcome, generation=basis["generation"]))


def _queue_raw(name, raw, value):
    """Require the typed value to be the Collector conversion of the API string (DUET-11B-103a)."""
    require(type(raw) is str, "queue-raw-type")
    if name in _QUEUE_TIMER_NAMES:
        # Decimal integer string only: no sign, whitespace or leading zero.
        require(re.fullmatch("0|[1-9][0-9]{0,9}", raw) is not None and type(value) is int
                and value == int(raw), "queue-timer-raw")
    elif name == "SqsManagedSseEnabled":
        require(raw in ("true", "false") and value is (raw == "true"), "queue-sse-raw")
    else:
        try:
            decoded = strict_json(raw)
        except CatalogError:
            decoded = None
        require(type(decoded) is dict and type(value) is dict and digest(decoded) == digest(value),
                "queue-json-raw")


def _queue_absent(entry, name, proof):
    """True when the attribute was requested, not returned, and the absence has a verified basis."""
    if entry["state"] != "ABSENCE_CONFIRMED":
        return False
    require(name in _QUEUE_ABSENT_NAMES and entry["value"] is None and entry["raw"] is None, "queue-absence")
    _absence_basis(entry["absence_basis"], "sqs:GetQueueAttributes", name, "ABSENCE_CONFIRMED", proof)
    return True


def _queue_observation(body, context, now, scope, observed_at=None, source_ref=None):
    """Check one sqs-queue-v2 body: a typed GetQueueAttributes result per requested name (DUET A1).

    Every caller runs this: the document loader with the document's observed_at and evidence
    reference, and _queue_contract with those taken from the entries. VALUE_OBSERVED carries the
    Collector-converted value and the API string (raw). ABSENCE_CONFIRMED is accepted only for
    _QUEUE_ABSENT_NAMES with a verified basis, SqsManagedSseEnabled needs one in either state
    (DUET-11B-103a, DUET-11B-262), and UNOBTAINABLE always fails. Returns the evidence proof.
    """
    reader = _independent_reader(context, now, body, "helix-sqs-queue-v2")
    require(body["requested_attribute_names"] == list(_QUEUE_ATTRIBUTES), "queue-requested-names")
    attributes = body["attributes"]
    require(type(attributes) is dict and sorted(attributes) == list(_QUEUE_ATTRIBUTES)
            and all(type(attributes[name]) is dict for name in _QUEUE_ATTRIBUTES), "queue-attribute-population")
    first = attributes[_QUEUE_ATTRIBUTES[0]]
    observed_at = first.get("observed_at") if observed_at is None else observed_at
    source_ref = first.get("source_ref") if source_ref is None else source_ref
    require(type(observed_at) is str and instant(observed_at) <= now
            and type(source_ref) is str and source_ref in context["evidence_catalog"], "queue-observation-source")
    proof = (context, now, scope, reader)
    for name in _QUEUE_ATTRIBUTES:
        entry = attributes[name]
        _sec_shape(entry, "state value raw requested reader observed_at source_ref absence_basis")
        require(entry["state"] in _QUEUE_STATES and entry["state"] != "UNOBTAINABLE"
                and entry["requested"] is True and entry["reader"] == reader
                and entry["observed_at"] == observed_at and entry["source_ref"] == source_ref,
                "queue-attribute-observation")
        if _queue_absent(entry, name, proof):
            continue
        _queue_raw(name, entry["raw"], entry["value"])
        if name == "SqsManagedSseEnabled":
            # Whether the queue returns "false" or omits the attribute is decided by evidence.
            _absence_basis(entry["absence_basis"], "sqs:GetQueueAttributes", name, "VALUE_OBSERVED", proof)
        else:
            require(entry["absence_basis"] is None, "absence-basis-unexpected")
    return proof


def _queue_identity(body, scope, lane, helix):
    """Compare the queue ARN, URL and resource policy. Returns the Q ARN."""
    prefix = scope["project"] + "-dev"
    account = scope["account_id"]
    name = prefix + {"Q": "-sqs-helix", "PD": "-sqs-helix-dlq", "TD": "-eventbus-ops-dlq"}[lane]
    base = "arn:aws:sqs:ca-central-1:" + account + ":"
    arn = base + name
    require(body["queue_arn"] == arn
            and body["queue_url"] == "https://sqs.ca-central-1.amazonaws.com/" + account + "/" + name,
            "queue-identity")
    forward, dispatch = _helix_rules(scope)
    deny = dict(Sid="DenyInsecureTransport", Effect="Deny", Principal="*", Action="sqs:*",
                Resource=arn, Condition={"Bool": {"aws:SecureTransport": "false"}})
    statements = [deny]
    if lane == "TD":
        deny["Condition"]["Bool"]["aws:PrincipalIsAWSService"] = "false"
        if helix:
            statements.insert(0, dict(Sid="HelixDispatchOnly", Effect="Allow",
                Principal={"Service": "events.amazonaws.com"}, Action="sqs:SendMessage", Resource=arn,
                Condition={"ArnEquals": {"aws:SourceArn": [forward, dispatch]}}))
    elif lane == "Q":
        statements.insert(0, dict(Sid="HelixDispatchOnly", Effect="Allow",
            Principal={"Service": "events.amazonaws.com"}, Action="sqs:SendMessage", Resource=arn,
            Condition={"ArnEquals": {"aws:SourceArn": dispatch}}))
    _sec_exact(body["policy"], dict(Version="2012-10-17", Statement=statements))
    return base + prefix + "-sqs-helix"


def _queue_contract_v2(body, scope, lane, helix, context, now):
    """True only when every decided value matches the typed observations (DUET A2/A3, 103a).

    The observation, reader and evidence checks run again here, so the result never depends
    on the caller having passed the body through the document loader.
    """
    proof = _queue_observation(body, context, now, scope)
    q = _queue_identity(body, scope, lane, helix)
    attributes = body["attributes"]

    def value(name):
        entry = attributes[name]
        require(entry["state"] == "VALUE_OBSERVED", "queue-value-required")
        _queue_raw(name, entry["raw"], entry["value"])
        return entry["value"]

    # SqsManagedSseEnabled is the GetQueueAttributes observation of the CMK queue, not the
    # Terraform declaration, which stays null on the CMK branch (DUET-11B4-054). A returned
    # "false" and an omitted attribute both need verified behaviour evidence (DUET-11B-262).
    sse = attributes["SqsManagedSseEnabled"]
    if not _queue_absent(sse, "SqsManagedSseEnabled", proof):
        _absence_basis(sse["absence_basis"], "sqs:GetQueueAttributes", "SqsManagedSseEnabled", "VALUE_OBSERVED", proof)
        require(value("SqsManagedSseEnabled") is False, "queue-sse")
    timers = [value(name) for name in _QUEUE_TIMER_NAMES]
    if not helix:
        # No baseline is approved for a non-Helix transport DLQ.
        return False
    _sec_exact(timers, _QUEUE_TIMERS[lane])
    if lane == "Q":
        _sec_exact(value("RedrivePolicy"), dict(deadLetterTargetArn=q + "-dlq", maxReceiveCount=5))
    else:
        # PD and TD carry no redrive policy (DUET-11B4-012/013/014).
        require(_queue_absent(attributes["RedrivePolicy"], "RedrivePolicy", proof), "queue-additional-redrive")
    allow = dict(redrivePermission="byQueue", sourceQueueArns=[q]) if lane == "PD" else dict(redrivePermission="denyAll")
    _sec_exact(value("RedriveAllowPolicy"), allow)
    return True


def _queue_contract(body, scope, lane, helix=True, *, context, now):
    # sqs-queue-v2 bodies carry typed observations (DUET A1/A2). The sqs-queue-v1 path
    # below is kept for history only and never returns True.
    if "attributes" in body:
        return _queue_contract_v2(body, scope, lane, helix, context, now)
    prefix = scope["project"] + "-dev"
    account = scope["account_id"]
    name = prefix + {"Q": "-sqs-helix", "PD": "-sqs-helix-dlq", "TD": "-eventbus-ops-dlq"}[lane]
    base = "arn:aws:sqs:ca-central-1:" + account + ":"
    arn = base + name
    # sqs_managed_sse_enabled is the AWS observation (GetQueueAttributes), not the Terraform
    # declaration, which stays null on the CMK branch (DUET-11B4-054). That a CMK queue reads
    # back false is to be measured in Phase 04.
    require(body["queue_arn"] == arn and body["sqs_managed_sse_enabled"] is False
            and body["queue_url"] == "https://sqs.ca-central-1.amazonaws.com/" + account + "/" + name,
            "queue-identity")
    forward, dispatch = _helix_rules(scope)
    deny = dict(Sid="DenyInsecureTransport", Effect="Deny", Principal="*", Action="sqs:*",
                Resource=arn, Condition={"Bool": {"aws:SecureTransport": "false"}})
    statements = [deny]
    q = base + prefix + "-sqs-helix"
    if lane == "TD":
        deny["Condition"]["Bool"]["aws:PrincipalIsAWSService"] = "false"
        if helix:
            statements.insert(0, dict(Sid="HelixDispatchOnly", Effect="Allow",
                Principal={"Service": "events.amazonaws.com"}, Action="sqs:SendMessage", Resource=arn,
                Condition={"ArnEquals": {"aws:SourceArn": [forward, dispatch]}}))
    elif lane == "Q":
        statements.insert(0, dict(Sid="HelixDispatchOnly", Effect="Allow",
            Principal={"Service": "events.amazonaws.com"}, Action="sqs:SendMessage", Resource=arn,
            Condition={"ArnEquals": {"aws:SourceArn": dispatch}}))
        _sec_exact(body["redrive_policy"], dict(deadLetterTargetArn=q + "-dlq", maxReceiveCount=5))
        _sec_exact([body[k] for k in ("visibility_timeout_seconds", "message_retention_seconds",
                                     "receive_wait_time_seconds")], [185, 345600, 20])
    else:
        _sec_exact(body["message_retention_seconds"], 1209600)
        _sec_exact(body["redrive_allow_policy"], dict(redrivePermission="byQueue", sourceQueueArns=[q]))
    _sec_exact(body["policy"], dict(Version="2012-10-17", Statement=statements))
    if helix and lane in ("PD", "TD"):
        pending = ("visibility_timeout_seconds", "receive_wait_time_seconds")
        if lane == "TD":
            pending += ("message_retention_seconds",)
        require(all(type(body[field]) is int for field in pending), "helix-queue-timer-type")
    # X32-Q baseline (DUET-11B4-011..013): PD 30/20 s; TD 30 s, 14 days, 20 s; Q and TD are
    # never dead-letter targets.
    if helix and lane == "PD":
        _sec_exact([body[k] for k in ("visibility_timeout_seconds", "receive_wait_time_seconds")], [30, 20])
    if helix and lane == "TD":
        _sec_exact([body[k] for k in ("visibility_timeout_seconds", "message_retention_seconds",
                                     "receive_wait_time_seconds")], [30, 1209600, 20])
    if lane == "Q" or (helix and lane == "TD"):
        _sec_exact(body["redrive_allow_policy"], dict(redrivePermission="denyAll"))
    elif lane == "TD":
        require(body["redrive_allow_policy"] is None, "queue-additional-redrive")
    # PD and TD carry no redrive policy (DUET-11B4-012/013). An absence is accepted only when
    # the attribute was requested by name and not returned (DUET-11B4-014). The sqs-queue-v1
    # body cannot tell that confirmed absence from an unrequested or unreadable attribute,
    # so a null here is necessary but never sufficient, and the lane stays unavailable.
    if lane != "Q":
        require(body["redrive_policy"] is None, "queue-additional-redrive")
    return False


def _notification_table_name(purpose, prefix):
    return prefix + "-dynamodb-helix" if purpose == "obs.helix.lifecycle" else "ops-" + purpose.rsplit(".", 1)[1]


def _notification_keys(info, docs, data, inventory, scope, context, now):
    root = data["consumer"]["root"]
    row = inventory["roots"][root]
    _source_keys(data["payload"], scope)
    require(info["edge_id"] == {"observability": "E033", "ops-automation": "E035"}[root],
            "notification-edge-owner")
    require((data["consumer"]["root"] in ("observability", "ops-automation"))
            and row["resource_purposes"] == sorted(set(row["resource_purposes"])), "notification-owner")
    require(info["producer_generation_sha256"] == digest(_subset(data, "source_commit source_tree state_identity payload_sha256"))
            and digest(info["consumer_state_identity"]) == digest(row["producer_state_identity"])
            and info["source_inventory_sha256"] == digest(row)
            and sorted(info["bindings"]) == row["resource_purposes"] and info["bindings"], "notification-key-set")
    used, resources, unavailable = set(), set(), set()
    shared_records = {}
    policies, additions, grant_sets, consumer_tables = {}, {}, {}, {}
    permission_records = set()
    selected = {purpose for owner in inventory["roots"].values()
                for purpose in owner["resource_purposes"]}
    prefix = scope["project"] + "-dev"
    regional = "ca-central-1:" + scope["account_id"] + ":"
    domain_tables = {"ops": {_notification_table_name(purpose, prefix) for purpose in selected
                             if purpose == "obs.helix.lifecycle" or purpose.startswith("ops.table.")}}
    alarms = {}
    alarm_prefix = "arn:aws:cloudwatch:" + regional + "alarm:"
    if "obs.alarm-topic" in selected:
        signal = inventory["roots"]["observability"]["configuration_projection"]["observability_signal_design"]
        require(re.fullmatch(re.escape(prefix) + "-[A-Za-z0-9_-]+", signal["name"]), "alarm-name")
        alarms["obs.alarm-topic"] = [alarm_prefix + signal["name"] + "-composite"]
        require(len(alarms["obs.alarm-topic"][0]) <= 255, "primary-alarm-size")
    if {"ops.notification-topic", "obs.helix.events"} <= selected:
        alarms["ops.notification-topic"] = sorted(alarm_prefix + prefix + "-alarm-helix-" + name
                                                   for name in ("dlq", "backlog", "errors", "permanent"))
    for purpose, item in info["bindings"].items():
        _sec_shape(item, "resource_arn key_domain key_arn resource_document policy_document key_metadata_document "
                   "permission_document grants_document")
        domain = "logs" if purpose == "obs.helix.function-logs" else "ops"
        key = data["payload"]["keys"][domain]
        arn, key_arn = item["resource_arn"], key["key_arn"]
        require(item["key_domain"] == domain and item["key_arn"] == key_arn and arn not in resources, "consumer-domain")
        resources.add(arn)

        def read(field, kind, owner):
            ref = item[field + "_document"]
            record = docs[ref]
            require(record["kind"] == kind and record["owner_root"] == owner, "consumer-document-owner")
            if field in ("key_metadata", "policy", "grants"):
                _sec_exact(shared_records.setdefault((kind, key_arn), record), record)
            elif field == "resource":
                require(ref not in used, "consumer-resource-reuse")
            used.add(ref)
            return record["body"]

        _sec_exact(read("key_metadata", "kms-key-v1", "kms"),
                   dict(key, key_manager="CUSTOMER", key_state="Enabled", key_spec="SYMMETRIC_DEFAULT",
                        key_usage="ENCRYPT_DECRYPT", enabled=True, rotation_enabled=True))
        policy = read("policy", "kms-policy-v1", "kms")
        require(policy["key_arn"] == key_arn, "consumer-key")
        _sec_exact(policies.setdefault(domain, policy), policy)
        additions.setdefault(domain, {})
        require(policy["base_policy"]["Version"] == "2012-10-17"
                and type(policy["base_policy"]["Statement"]) is list
                and type(policy["actual_policy"]["Statement"]) is list, "consumer-policy-format")
        grants = read("grants", "kms-grants-v1", "kms")
        require(grants["key_arn"] == key_arn and type(grants["grants"]) is list, "consumer-key-grants")
        _sec_exact(grant_sets.setdefault(domain, grants["grants"]), grants["grants"])
        base, actual = policy["base_policy"]["Statement"], policy["actual_policy"]["Statement"]
        require(len(json.dumps(policy["actual_policy"], ensure_ascii=False, separators=(",", ":")).encode()) <= 32768,
                "notification-policy-size")
        require(actual[:len(base)] == base and policy["statement_digests"] == sorted({digest(s) for s in actual[len(base):]}),
                "consumer-key-statements")
        sids = [s["Sid"] for s in actual if "Sid" in s]
        require(len(sids) == len(set(sids)), "consumer-sid")
        if purpose.startswith("ops.table.") or purpose == "obs.helix.lifecycle":
            table = read("resource", "dynamodb-table-v1", root)
            helix = root == "observability"
            name = _notification_table_name(purpose, prefix)
            require(table["table_name"] == name and table["table_arn"] == arn == "arn:aws:dynamodb:" + regional + "table/" + name
                    and table["sse_type"] == "KMS" and table["sse_status"] == "ENABLED"
                    and table["ttl_enabled"] is helix and table["ttl_attribute"] == ("expires_at" if helix else None)
                    and table["deletion_protection_enabled"] is True and table["kms_key_arn"] == key_arn, "consumer-table")
            consumer_tables.setdefault(domain, set()).add(name)
            # No approved provisioner and operation set for the observed table grants.
            unavailable.add(purpose)
        elif purpose in ("ops.event-bus", "ops.event-archive"):
            bus = "arn:aws:events:" + regional + "event-bus/" + prefix + "-eventbus-ops"
            archive = bus.replace(":event-bus/", ":archive/")
            if purpose == "ops.event-bus":
                body = read("resource", "event-bus-v1", root)
                require(body["event_bus_arn"] == arn == bus and body["archive_arns"] == [archive], "consumer-bus")
            else:
                body = read("resource", "event-archive-v1", root)
                require(body["source_bus_arn"] == bus and body["archive_arn"] == arn == archive
                        and body["state"] == "ENABLED", "consumer-archive")
            require(body["kms_key_arn"] == key_arn, "consumer-bus-key")
            statements = _notification_bus_statements(bus)
            for statement in statements:
                _sec_exact(additions[domain].setdefault(statement["Sid"], statement), statement)
        elif purpose == "ops.readback-workflow":
            workflow = read("resource", "sfn-workflow-v1", root)
            require(workflow["state_machine_arn"] == arn == "arn:aws:states:" + regional + "stateMachine:" + prefix + "-sfn-approval-readback"
                    and workflow["encryption_type"] == "CUSTOMER_MANAGED_KMS_KEY" and workflow["kms_key_arn"] == key_arn
                    and workflow["kms_data_key_reuse_period_seconds"] == 300 and workflow["state_machine_type"] == "STANDARD"
                    and workflow["status"] == "ACTIVE" and workflow["definition_sha256"] ==
                    row["configuration_projection"]["operations_design"]["readback_workflow"]["definition_sha256"], "consumer-workflow")
            # Do not infer the external workflow role's key usage from its ARN.
            unavailable.add(purpose)
        else:
            kind, field = {
                "obs.alarm-topic": ("sns-topic-v1", "topic_arn"), "ops.notification-topic": ("sns-topic-v1", "topic_arn"),
                "obs.helix.events": ("sqs-queue-v2", "queue_arn"), "obs.helix.processing-dlq": ("sqs-queue-v2", "queue_arn"),
                "ops.transport-dlq": ("sqs-queue-v2", "queue_arn"),
                "obs.helix.function-logs": ("logs-group-v1", "log_group_arn")}[purpose]
            body = read("resource", kind, root)
            require(body[field] == arn and body["kms_key_arn"] == key_arn, "consumer-resource-key")
            if kind == "sqs-queue-v2":
                # The result is not used here: every SQS purpose stays unavailable below (DUET A6).
                _queue_contract(body, scope, {"obs.helix.events": "Q", "obs.helix.processing-dlq": "PD",
                                              "ops.transport-dlq": "TD"}[purpose], "obs.helix.events" in selected,
                                context=context, now=now)
            if kind == "logs-group-v1":
                require(arn == "arn:aws:logs:" + regional + "log-group:/aws/lambda/" + prefix + "-lambda-helix", "consumer-logs")
                statement = dict(Sid="B11BNotificationFunctionLogs", Effect="Allow",
                                 Principal=dict(Service="logs.ca-central-1.amazonaws.com"), Resource="*",
                                 Action=["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:Describe*"],
                                 Condition={"ArnEquals": {"kms:EncryptionContext:aws:logs:arn": arn}})
                additions[domain][statement["Sid"]] = statement
            else:
                if kind == "sns-topic-v1":
                    topic = (inventory["roots"]["observability"]["configuration_projection"]["alarm_topic_design"]["topic_name"]
                             if purpose == "obs.alarm-topic" else prefix + "-eventbus-ops")
                    require(arn == "arn:aws:sns:" + regional + topic and body["publishers"] == alarms.get(purpose, []),
                            "notification-publishers")
                    primary = purpose == "obs.alarm-topic"
                    sources = alarms[purpose] if primary else (_fault_sources(scope) if purpose in alarms else [])
                    _topic_contract(body, scope, primary, sources)
                    if purpose == "ops.notification-topic":
                        require(not body["subscriptions"], "notification-feedback")
                # SNS/SQS resource policies do not establish KMS request conditions.
                unavailable.add(purpose)
        permission_ref = item["permission_document"]
        require(type(permission_ref) is str and permission_ref and permission_ref not in used,
                "consumer-permission-reuse")
        permission = docs[permission_ref]
        require(permission["kind"] == "iam-effective-v1" and permission["body"]["effective_allowance_receipts"]
                and all(type(permission["body"][field]) is str and permission["body"][field]
                        for field in ("role_arn", "role_id")), "consumer-effective-permission")
        # The v1 body does not itself attest any grant of permission to this purpose.
        identity = digest(permission)
        require(identity not in permission_records, "consumer-permission-reuse")
        permission_records.add(identity)
        used.add(permission_ref)
    # A domain's policy is shared across consumers, even when the
    # current edge only supplies the local association documents.
    if "ops" in additions and "ops.event-bus" in selected and "ops.event-bus" not in info["bindings"]:
        bus = "arn:aws:events:" + regional + "event-bus/" + prefix + "-eventbus-ops"
        for statement in _notification_bus_statements(bus):
            additions["ops"][statement["Sid"]] = statement
    if "ops" in additions and alarms:
        statement = dict(Sid="B11BNotificationAlarmTopicCrypto", Effect="Allow",
                         Principal=dict(Service="cloudwatch.amazonaws.com"), Resource="*",
                         Action=["kms:Decrypt", "kms:GenerateDataKey*"],
                         Condition={"StringEquals": {"aws:SourceAccount": scope["account_id"]},
                                    "ArnEquals": {"aws:SourceArn": sorted(a for group in alarms.values() for a in group)}})
        additions["ops"][statement["Sid"]] = statement
    for domain, policy in policies.items():
        base = policy["base_policy"]["Statement"]
        actual = policy["actual_policy"]["Statement"]
        expected = dict(policy["base_policy"], Statement=base + list(additions[domain].values()))
        require(len({digest(s) for s in actual}) == len(actual), "consumer-policy-duplicate")
        _sec_exact(policy["expected_policy"], expected)
        _sec_exact(policy["actual_policy"], expected)
        ids, covered = set(), set()
        for grant in grant_sets[domain]:
            _sec_shape(grant, "grant_id grantee_principal retiring_principal operations constraints")
            require(all(type(grant[field]) is str and grant[field] for field in ("grant_id", "grantee_principal"))
                    and grant["grant_id"] not in ids and (grant["retiring_principal"] is None or
                    (type(grant["retiring_principal"]) is str and grant["retiring_principal"])), "consumer-grant")
            operations = grant["operations"]
            require(type(operations) is list and operations and all(type(op) is str and op for op in operations)
                    and len(operations) == len(set(operations)), "consumer-grant-operations")
            ids.add(grant["grant_id"])
            _sec_shape(grant["constraints"], "EncryptionContextSubset")
            constraint = grant["constraints"]["EncryptionContextSubset"]
            _sec_shape(constraint, "aws:dynamodb:tableName aws:dynamodb:subscriberId")
            name = constraint["aws:dynamodb:tableName"]
            require(type(name) is str and name in domain_tables.get(domain, set())
                    and constraint["aws:dynamodb:subscriberId"] == scope["account_id"], "consumer-table-grant")
            covered.add(name)
        require(covered == domain_tables.get(domain, set()) and consumer_tables.get(domain, set()) <= covered,
                "consumer-grant-coverage")
    require(used == docs.keys(), "unreferenced-key-document")
    return not unavailable


def _helix_egress(data, selection, context, review, now, fields, details, body):
    payload = data["payload"]
    private = _o23_network(payload)
    route = _o23_domains(data, selection, context, review, now, "optional.bmc_helix=true")
    require(private and route and route == details["helix_route_id"], "helix-route")
    host, = payload["routes"][route]["domains"]
    function = body("adapter_function", "helix-function-v1", "observability")
    network = body("network_identity", "helix-network-identity-v1", "observability")
    paths = network["route_paths_by_private_subnet"]
    require(network["vpc_id"] == function["vpc_id"] == payload["vpc_id"]
            and network["subnet_ids"] == function["subnet_ids"] == sorted(set(network["subnet_ids"]))
            and 0 < len(network["subnet_ids"]) <= 64 and set(network["subnet_ids"]) <= private.keys()
            and network["security_group_ids"] == function["security_group_ids"] and len(network["security_group_ids"]) == 1
            and paths.keys() == private.keys() and _o23_paths(paths, private, payload), "helix-placement")
    _sec_exact(fields, dict(vpc_id=payload["vpc_id"], subnet_ids=function["subnet_ids"], allowed_hosts=[host],
               delivery_mode="bmc_helix_v2", endpoint_url="https://" + host + "/events-service/api/v2.0/events"))
    inventory = digest({k: payload[k] for k in ("routes", "allowed_domains", "reviewed_suffixes")})
    expected = {k: payload[k] for k in (
        "vpc_id", "firewall_arn", "attached_policy_arn", "rule_group_arn", "rule_order", "target_types",
        "allowed_domains", "reviewed_suffixes", "stateful_default_actions", "stream_exception_policy",
        "endpoint_ids_by_az", "firewall_subnet_ids_by_az", "protected_private_subnets")}
    expected.update(home_net_cidrs=sorted(v["cidr_block"] for v in private.values()),
                    stateless_default_actions=["aws:forward_to_sfe"], stateless_fragment_default_actions=["aws:forward_to_sfe"],
                    rule_group_references=[dict(arn=payload["rule_group_arn"], priority=10)], firewall_status="READY",
                    endpoint_status_by_az={az: "READY" for az in payload["endpoint_ids_by_az"]},
                    route_paths_by_private_subnet=paths, domain_inventory_sha256=inventory)
    _sec_exact(details, dict(expected, helix_route_id=route, adapter_function_document=details["adapter_function_document"],
                            network_identity_document=details["network_identity_document"]))
    _sec_exact(network["security_group_rules"], [dict(direction="egress", protocol="tcp", from_port=443, to_port=443,
                                                   cidr_ipv4="0.0.0.0/0", security_group_id=network["security_group_ids"][0])])
    return fields


def _helix_pattern(scope, resources):
    require(type(resources) is list and len(resources) == 1 and
            type(resources[0]) is str and resources[0], "helix-primary-singleton")
    return {"source": ["aws.cloudwatch"], "detail-type": ["CloudWatch Alarm State Change"],
            "account": [scope["account_id"]], "region": [scope["region"]], "resources": resources,
            "detail": {"state": {"value": ["ALARM", "OK", "INSUFFICIENT_DATA"]}}}


def _helix_rule_ownership(transport, dispatch, proof):
    """Require every operations bus rule to be the application dispatch rule (DUET A4, 11B-262).

    ManagedBy has a value only for rules that an AWS service manages. The dispatch rule's
    ManagedBy absence needs verified behaviour evidence like the SQS absences, and every
    listing that the projection relies on must be complete.
    """
    _sec_exact(transport["listing_complete"], {name: True for name in _HELIX_LISTINGS})
    owners = transport["rule_managed_by"]
    require(type(owners) is dict and type(transport["bus_rule_arns"]) is list
            and sorted(owners) == sorted(transport["bus_rule_arns"]), "helix-rule-ownership-population")
    for arn in sorted(owners):
        entry = owners[arn]
        _sec_shape(entry, "state value absence_basis")
        # 11B A4 | Phase 04: confirm that no AWS service manages a rule on the operations bus.
        require(entry["state"] == "ABSENCE_CONFIRMED" and entry["value"] is None, "helix-managed-rule")
        _absence_basis(entry["absence_basis"], "events:DescribeRule", "ManagedBy", "ABSENCE_CONFIRMED", proof)
    require(sorted(owners) == [dispatch], "helix-application-rules")


def _retry_policy(policy):
    """Check one EventBridge target RetryPolicy against the API ranges (DUET-11B-103a)."""
    require(type(policy) is dict
            and sorted(policy) == ["maximum_event_age_in_seconds", "maximum_retry_attempts"],
            "helix-retry-policy-shape")
    age, attempts = policy["maximum_event_age_in_seconds"], policy["maximum_retry_attempts"]
    require(type(age) is int and _RETRY_EVENT_AGE[0] <= age <= _RETRY_EVENT_AGE[1]
            and type(attempts) is int and _RETRY_ATTEMPTS[0] <= attempts <= _RETRY_ATTEMPTS[1],
            "helix-retry-policy-range")


def _helix_transport(scope, transport, context, now):
    """Compare the closed selection-scoped transport projection, not an account-wide inventory."""
    reader = _independent_reader(context, now, transport, "helix-transport-inventory")
    prefix = scope["project"] + "-dev"
    regional = "ca-central-1:" + scope["account_id"] + ":"
    name = prefix + "-eventbus-ops"
    bus = "arn:aws:events:" + regional + "event-bus/" + name
    fault = "arn:aws:sns:" + regional + name
    q, pd, td = ("arn:aws:sqs:" + regional + suffix for suffix in (
        prefix + "-sqs-helix", prefix + "-sqs-helix-dlq", name + "-dlq"))
    forward, dispatch = _helix_rules(scope)
    _helix_rule_ownership(transport, dispatch, (context, now, scope, reader))
    targets = transport["rule_targets_by_arn"]
    require(type(targets) is dict and all(type(group) is dict for group in targets.values()), "helix-target-population")
    for group in targets.values():
        for item in group.values():
            require(type(item) is dict and "retry_policy" in item, "helix-target-shape")
            _retry_policy(item["retry_policy"])
    consumers = transport["queue_consumers_by_arn"]
    require(type(consumers) is dict and consumers.keys() == {q, pd, td}, "helix-consumer-population")
    ids = consumers[q]
    require(type(ids) is list and len(ids) == 1 and type(ids[0]) is str and
            re.fullmatch("[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", ids[0]), "helix-consumer-id")

    def target(ident, arn, role):
        return {ident: dict(id=ident, arn=arn, role_arn=role, dead_letter_arn=td,
                           retry_policy=dict(maximum_event_age_in_seconds=86400, maximum_retry_attempts=185),
                           input=None, input_path=None, input_transformer=None)}

    role = _helix_forward_role(scope)
    _sec_exact(transport, dict(
        bus_rule_arns=[dispatch],
        rule_targets_by_arn={forward: target("helix-bus", bus, role), dispatch: target("helix-queue", q, None)},
        queue_consumers_by_arn={q: [ids[0]], pd: [], td: []},
        sns_subscriptions_by_topic_arn={fault: []},
        redrive_sources_by_queue_arn={q: [], pd: [q], td: []},
        pipe_sources_by_arn={}, archive_replay_authorized=False,
        rule_managed_by=transport["rule_managed_by"], listing_complete={name: True for name in _HELIX_LISTINGS},
        reader=reader, reader_generation=transport["reader_generation"]))


def _notification_source_input(eid, data, details, fields, inventory, scope, selection, context, review, now, docs):
    payload = data["payload"]
    routes = inventory["notification_routes"]
    hashes = {context["evidence_catalog"][ref]["sha256"] for ref in data["evidence_refs"]}
    if eid in ("E136", "E137"):
        platform = eid == "E136"
        names = ["log_group_arn"] if platform else ["lambda_log_group_arn", "api_access_log_group_arn"]
        _sec_shape(details, "owner_root resource_configuration_sha256 " + " ".join(names))
        require(details["owner_root"] == ("platform" if platform else "serverless-api")
                and _sec_hash(details["resource_configuration_sha256"]) in hashes
                and sorted(details[name] for name in names) == payload["log_group_arns"], "log-owner")
        return payload
    config = inventory["roots"]["observability"]["configuration_projection"]
    if eid == "E065":
        _sec_shape(details, "notification_routes log_group_arns alarm_topic_arn topic_key_arn configuration_sha256")
        _sec_exact(_subset(details, "notification_routes log_group_arns alarm_topic_arn"), payload)
        topic = payload["alarm_topic_arn"]
        require(payload["notification_routes"] == routes and _sec_hash(details["configuration_sha256"]) in hashes
                and (topic is not None) == ("sns" in routes) == (details["topic_key_arn"] is not None), "alarm-topic")
        if topic is not None:
            require(details["configuration_sha256"] == config["alarm_topic_design"]["configuration_sha256"],
                    "alarm-topic-configuration")
            require(topic == "arn:aws:sns:ca-central-1:" + scope["account_id"] + ":" +
                    config["alarm_topic_design"]["topic_name"], "alarm-topic-owner")
        return payload
    if eid == "E067":
        _sec_shape(details, "signal_id metric_alarm composite_alarm suppressor_alarm configuration_sha256 "
                   "notification_routes expected_sns_topic_arn")
        design = config["observability_signal_design"]
        prefix = "arn:aws:cloudwatch:ca-central-1:" + scope["account_id"] + ":alarm:"
        metric, composite, suppressor = (details[k + "_alarm"] for k in ("metric", "composite", "suppressor"))
        signal = _PRIMARY_SIGNAL
        require(details["signal_id"] == signal and details["notification_routes"] == routes
                and details["configuration_sha256"] == design["configuration_sha256"]
                and design["configuration_sha256"] in hashes, "notification-config")
        target = details["expected_sns_topic_arn"]
        require((target is not None) == ("sns" in routes), "signal-actions")
        actions = [] if target is None else [target]
        name = design["name"]
        _sec_exact(metric, dict(_subset(design, "name namespace metric_name dimensions threshold"),
                   arn=prefix + name, period=60, evaluation_periods=3, comparison_operator="GreaterThanThreshold",
                   statistic="Sum", treat_missing_data="missing", actions_enabled=False))
        _sec_shape(suppressor, "arn name owner_receipt_sha256")
        require(type(suppressor["name"]) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,255}", suppressor["name"]),
                "signal-suppressor-name")
        require(suppressor["arn"] == prefix + suppressor["name"] == design["suppressor_arn"]
                and _sec_hash(suppressor["owner_receipt_sha256"]) in hashes
                and suppressor["name"] not in (name, name + "-composite"), "signal-suppressor")
        _sec_exact(composite, dict(name=name + "-composite", arn=prefix + name + "-composite",
                   alarm_rule="ALARM(" + metric["arn"] + ")", actions_enabled=False, alarm_actions=actions,
                   ok_actions=actions, insufficient_data_actions=[], actions_suppressor=suppressor["arn"],
                   actions_suppressor_wait_period=60, actions_suppressor_extension_period=60))
        _sec_exact(payload, dict(signal_ids=[signal], composite_alarm_arns=[composite["arn"]]))
        return payload
    require(selection["optional"]["bmc_helix"] is True and "eventbridge" in routes, "helix-selection")
    used = set()

    def body(name, kind, owner):
        key = details[name + "_document"]
        document = docs[key]
        require(document["kind"] == kind and document["owner_root"] == owner, "transport-document")
        used.add(key)
        return document["body"]

    adapter = config["event_integration_adapter"]["helix"]
    if eid == "E140":
        value = _helix_egress(data, selection, context, review, now, fields, details, body)
        require(used == docs.keys() and value["allowed_hosts"] == [adapter["destination_host"]], "helix-host")
        return value
    transport = body("transport_inventory", "helix-transport-inventory-v2", "ops-automation")
    _helix_transport(scope, transport, context, now)
    _sec_exact(_subset(details, " ".join(payload)), payload)
    if eid == "E138":
        _sec_shape(details, " ".join(payload) + " bus_document archive_document transport_dlq_document "
                   "failure_topic_document transport_inventory_document")
        bus = body("bus", "event-bus-v1", "ops-automation")
        archive = body("archive", "event-archive-v1", "ops-automation")
        dlq = body("transport_dlq", "sqs-queue-v2", "ops-automation")
        fault = body("failure_topic", "sns-topic-v1", "ops-automation")
        _topic_contract(fault, scope, False, _fault_sources(scope))
        regional = "ca-central-1:" + scope["account_id"] + ":"
        name = scope["project"] + "-dev-eventbus-ops"
        suffix = regional + name
        bus_arn = "arn:aws:events:" + regional + "event-bus/" + name
        require(fault["topic_arn"] == "arn:aws:sns:" + suffix and bus["event_bus_arn"] == bus_arn
                and archive["archive_arn"] == bus_arn.replace(":event-bus/", ":archive/")
                and bus["rule_arns"] == [_helix_rules(scope)[1]], "helix-bus-identity")
        queue_baselines_available = _queue_contract(dlq, scope, "TD", context=context, now=now)
        require(all(item["kms_key_arn"] == payload["ops_key_arn"] for item in (bus, archive, dlq, fault))
                and bus["event_bus_arn"] == archive["source_bus_arn"] == payload["event_bus_arn"]
                and bus["archive_arns"] == [archive["archive_arn"]] and archive["state"] == "ENABLED"
                and dlq["queue_arn"] == payload["transport_dlq_arn"] and fault["topic_arn"] == payload["failure_topic_arn"]
                and fault["topic_arn"] == adapter["alarm_topic_arn"], "helix-transport")
    else:
        _sec_shape(details, " ".join(payload) + " events_queue_document processing_dlq_document table_document "
                   "log_group_document function_document mapping_document forwarder_role_document mutation_secret_document "
                   "readback_secret_document forward_rule_document dispatch_rule_document transport_inventory_document")
        function = body("function", "helix-function-v1", "observability")
        mapping = body("mapping", "helix-mapping-v1", "observability")
        queue = body("events_queue", "sqs-queue-v2", "observability")
        dlq = body("processing_dlq", "sqs-queue-v2", "observability")
        table = body("table", "dynamodb-table-v1", "observability")
        logs = body("log_group", "logs-group-v1", "observability")
        role = body("forwarder_role", "iam-effective-v1", "observability")
        prefix = scope["project"] + "-dev"
        account = scope["account_id"]
        region_account = "ca-central-1:" + account + ":"
        name = prefix + "-lambda-helix"
        require(function["function_arn"] == "arn:aws:lambda:" + region_account + "function:" + name
                and role["role_arn"] == "arn:aws:iam::" + account + ":role/" + prefix + "-role-lambda-helix"
                and logs["log_group_arn"] == "arn:aws:logs:" + region_account + "log-group:/aws/lambda/" + name
                and table["table_arn"] == "arn:aws:dynamodb:" + region_account + "table/" + prefix + "-dynamodb-helix"
                and type(role["role_id"]) is str and role["role_id"].strip()
                and all(type(function[k]) is str and function[k]
                        for k in ("artifact_bucket", "artifact_key", "artifact_version")),
                "helix-processing-identity")
        _sec_hash(function["artifact_sha256"])
        _sec_hash(function["environment_config_sha256"])
        for field in ("queue_kms_key_arn", "log_kms_key_arn"):
            require(type(adapter[field]) is str, "helix-key-type")
            _storage_key(adapter[field], account)
        require(adapter["queue_kms_key_arn"] == adapter["table_kms_key_arn"]
                and adapter["queue_kms_key_arn"] != adapter["log_kms_key_arn"],
                "helix-adapter-key-domains")
        require(function["function_arn"] == payload["function_arn"] and function["runtime"] == "python3.13"
                and function["architecture"] == "arm64" and function["timeout"] == 30 and function["artifact_version"]
                and function["execution_role_arn"] == role["role_arn"] and function["log_group_arn"] == logs["log_group_arn"]
                and table["table_arn"] == payload["dedupe_table_arn"] and table["ttl_attribute"] == "expires_at"
                and table["kms_key_arn"] == adapter["table_kms_key_arn"] and logs["kms_key_arn"] == adapter["log_kms_key_arn"]
                and queue["queue_arn"] == payload["events_queue_arn"] and dlq["queue_arn"] == payload["processing_dlq_arn"]
                and queue["queue_arn"] != dlq["queue_arn"] and queue["kms_key_arn"] == dlq["kms_key_arn"] ==
                payload["queue_kms_key_arn"] == adapter["queue_kms_key_arn"]
                and table["deletion_protection_enabled"] is True, "helix-queue")
        # Timers, RedrivePolicy and RedriveAllowPolicy are compared on the typed sqs-queue-v2
        # observations in _queue_contract; E139 is available only when Q and PD both match.
        q_baseline_available = _queue_contract(queue, scope, "Q", context=context, now=now)
        pd_baseline_available = _queue_contract(dlq, scope, "PD", context=context, now=now)
        queue_baselines_available = q_baseline_available and pd_baseline_available
        _sec_exact(mapping, dict(uuid=mapping["uuid"], event_source_arn=queue["queue_arn"], function_arn=function["function_arn"],
                   state="Disabled", batch_size=10, maximum_batching_window_in_seconds=5,
                   function_response_types=["ReportBatchItemFailures"], maximum_concurrency=2))
        require(mapping["uuid"] and transport["queue_consumers_by_arn"][queue["queue_arn"]] == [mapping["uuid"]]
                and transport["redrive_sources_by_queue_arn"][dlq["queue_arn"]] == [queue["queue_arn"]], "helix-consumer")
        secrets = []
        for lane in ("mutation", "readback"):
            secret = body(lane + "_secret", "helix-secret-metadata-v1", "observability")
            require("AWSCURRENT" in secret["version_stages"] and secret["current_version_id"]
                    and _sec_hash(secret["permission_receipt_sha256"]) in hashes, "helix-credential")
            secrets.append(secret)
        require(secrets[0]["secret_arn"] != secrets[1]["secret_arn"]
                and secrets[0]["credential_purpose"] != secrets[1]["credential_purpose"]
                and secrets[0]["tenant_identity_sha256"] == secrets[1]["tenant_identity_sha256"], "helix-separation")
        regional = "ca-central-1:" + scope["account_id"] + ":"
        bus_prefix = "arn:aws:events:" + regional + "event-bus/"
        for lane, rule_arn in zip(("forward", "dispatch"), _helix_rules(scope)):
            rule = body(lane + "_rule", "helix-rule-v1", "ops-automation")
            bus_name = "default" if lane == "forward" else scope["project"] + "-dev-eventbus-ops"
            require(rule["event_bus_arn"] == bus_prefix + bus_name and rule["rule_arn"] == rule_arn
                    and rule["state"] == "DISABLED", "helix-rule-identity")
            _sec_exact(transport["rule_targets_by_arn"][rule_arn], rule["targets"])
            primary = ("arn:aws:cloudwatch:" + regional + "alarm:" +
                       config["observability_signal_design"]["name"] + "-composite")
            _sec_exact(rule["event_pattern"], _helix_pattern(scope, [primary]))
    require(used == docs.keys(), "unused-transport-document")
    return payload if queue_baselines_available else None


def _source_leaf(eid, inputs, profile, scope, compiled, context, now):
    envelope, snapshot, docs, observation = inputs
    bound, raw, selection = profile
    name, version, producer, consumer, kind, selector, _, target, predicate, gates = _SOURCE_ROWS[eid]
    row = bound["edges"][eid]
    if row["status"] == "NOT_SELECTED" and predicate and row["predicate_status"] == "FALSE":
        require(envelope is snapshot is docs is None, "inactive-dependency-input")
        return dict(status="NOT_SELECTED", activation_permitted=False)
    if row["status"] == "INACTIVE_CONSUMER":
        require(envelope is snapshot is docs is None, "inactive-dependency-request")
    if eid == "E135" and selection["or"]["artifact_registry"] != "jfrog_artifactory":
        require(envelope is snapshot is docs is None, "unexpected-jfrog-input")
    if kind == "SOURCE_CONTRACT_PENDING":
        return _profile_blocked("telemetry-source-pending" if eid == "E065" else "signal-source-pending")
    if eid == "E071" and snapshot is None:
        return _profile_blocked("mwaa-source-contract-pending")
    missing = _profile_blocked("dependency-observation-missing")
    root, destination = producer.split(":")[0], consumer.split(":")[0]
    phases = raw["selected_phases"]
    if (row["status"] != "REQUIRED_SELECTED" or row["predicate_status"] != "TRUE"
            or not {root, destination} <= set(raw["roots_selected"]) or not {producer, consumer} <= set(phases)
            or not _source_selected(eid, raw, selection)
            or any(raw["backend_modes"][r] != "LOCAL" for r in (root, destination))):
        return _profile_blocked("dependency-profile-incomplete")
    require(phases.index(producer) < phases.index(consumer)
            and observation["edge_id"] == _SOURCE_SELECTION.get(eid, observation["edge_id"]), "dependency-order")
    if eid != "E071" and type(docs) is dict:
        require("mwaa_owner_observation" not in docs, "unexpected-owner-observation")
    if envelope is None or snapshot is None or docs is None or root not in context["state_registry"]:
        return missing
    current = raw["schema_version"] == 2
    if eid in _NOTIFICATION_ROWS and not current:
        return _profile_blocked("notification-profile-required")
    key_proof = current and eid in ("E033", "E035")
    transport = eid in ("E138", "E139", "E140")
    extra = "key_consumer_readback" if key_proof else "transport_readback" if transport else None
    allowed = _DEPENDENCY_DOCS | ({"mwaa_owner_observation"} if eid == "E071" else set())
    if extra:
        allowed = allowed | {extra + "_bytes", extra + "_raw_sha256"}
        if set(docs) != allowed:
            return _profile_blocked("notification-readback-required")
    require(type(docs) is dict and set(docs) <= allowed, "dependency-documents")
    if eid == "E071" and docs.get("mwaa_owner_observation") is None:
        return _profile_blocked("mwaa-owner-receipt-missing")
    if any(docs.get(k) is None for k in _DEPENDENCY_DOCS):
        return missing
    data = _strict(envelope, 4_000_000)
    require(type(data) is dict, "dependency-envelope")
    if any(data.get(k) is None for k in ("approval_ref", "state_identity", "readiness", "evidence_refs")) or not data["evidence_refs"]:
        return missing
    compiled[3](data)
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == version
            and data["interface_id"] == name and data["deployment_scope"] == data["resource_scope"] == scope
            and data["producer"] == dict(root=root, phase=producer)
            and data["consumer"] == dict(root=destination, phase=consumer) and data["evidence_class"] == "OFFLINE"
            and _delivery_hash(data["selection_payload_sha256"]) == bound["selection_payload_sha256"]
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "dependency-identity")
    _egress_vault_origin(data, scope, context, root)
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(g) != "CLOSED" for g in gates)):
        return _profile_blocked("dependency-readiness")
    payload = data["payload"]
    candidate = _source_snapshot(eid, snapshot, payload)
    if candidate is None or candidate == {}:
        return _profile_blocked("mwaa-source-contract-pending" if eid == "E071" else "dependency-output-missing")
    if eid == "E062" and candidate.get("vault_lock_mode") in (None, "disabled"):
        return _profile_blocked("backup-lock-unavailable")
    if eid == "E129" and candidate.get("application_client") is False:
        return _profile_blocked("stream-application-disabled")
    if eid == "E131" and candidate.get("boundaries") == {}:
        return _profile_blocked("search-source-empty")
    if name == "network-capacity-ref" and any(type(r.get("planned_remaining_ipv4")) is int
            and r["planned_remaining_ipv4"] < 0 for r in candidate["subnets"].values()):
        return _profile_blocked("capacity-insufficient")
    _source_limits(payload)
    compiled[5][name](payload)
    require(digest(candidate) == digest(payload) == data["payload_sha256"] and same_scope_arns(payload, scope)
            and ("scope" not in payload or name == "network-v1" or payload["scope"] == scope), "dependency-payload")
    incoming = _lake_document(docs, "consumer_input")
    observed = _lake_document(docs, "source_readback")
    fields, details = incoming["fields"], observed["details"]
    require(type(fields) is dict and type(details) is dict, "dependency-fields")
    source = _subset(data, "source_commit source_tree state_identity payload_sha256")
    output, *path = selector.split(".")
    require(digest(observed) == digest(dict(source, scope=scope, output_name=output, output_path=path,
                                             projection_sha256=digest(payload), details=details)), "dependency-source")
    expected = dict(scope=scope, input_name=target, fields=fields, consumer_commit=bound["consumer_commit"],
                    consumer_tree=bound["consumer_tree"])
    if eid in ("E120", "E132"):
        expected["origin_binding"] = incoming["origin_binding"]
    require(digest(incoming) == digest(expected), "dependency-consumer")
    anchors, proofs = {}, {}
    if current and (eid in _NOTIFICATION_ROWS or eid in ("E033", "E034", "E035", "E036", "E066")):
        inventory = _strict(observation["notification_inventory_bytes"], 4_000_000)
        if eid in _NOTIFICATION_ROWS or extra:
            anchors.update(_subset(bound, "notification_inventory_sha256 notification_inventory_raw_sha256"))
        expected_anchor = "E100" if destination == "observability" else "E101"
        require(observation["edge_id"] == expected_anchor, "notification-anchor")
        if root in inventory["roots"]:
            owner = inventory["roots"][root]
            require(owner["source_commit"] == data["source_commit"] and owner["source_tree"] == data["source_tree"]
                    and digest(owner["producer_state_identity"]) == digest(data["state_identity"]), "notification-owner")
        if eid in ("E034", "E036"):
            require(("ops_helix_bus_forward" in payload["roles"]) == selection["optional"]["bmc_helix"],
                    "helix-role-selection")
            if eid == "E036" and selection["optional"]["bmc_helix"] is True:
                _sec_exact(payload["roles"]["ops_helix_bus_forward"], _helix_forward_role(scope))
        if eid == "E066":
            ops = inventory["roots"]["ops-automation"]["configuration_projection"]["operations_design"]
            require(all(ops[k] is not None for k in ("events", "tables", "policy_store", "readback_workflow")),
                    "operations-dependencies")
        if extra:
            info = _lake_document(docs, extra)
            proofs, refs = _notification_documents(eid, info, data, bound, scope, now, context, inventory)
            anchors.update({extra + "_raw_sha256": docs[extra + "_raw_sha256"], extra + "_sha256": digest(info),
                            "document_evidence_refs": refs})
            if key_proof and not _notification_keys(info, proofs, data, inventory, scope, context, now):
                return _profile_blocked("notification-effective-key-authority-required")
    if eid in _NOTIFICATION_ROWS:
        value = _notification_source_input(eid, data, details, fields, inventory, scope, selection, context,
                                           observation, now, proofs)
    elif eid in LEGACY_SOURCE_REGISTER:
        value = _legacy_source_input(eid, data, details, scope, selection, compiled, now)
    else:
        value = _typed_input(eid, payload, details, scope, incoming.get("origin_binding"), compiled, selection, raw)
    if value is None:
        return _profile_blocked("dependency-source-incomplete")
    require(digest(value) == digest(fields), "dependency-input-mismatch")
    identity = dict(source, selection_payload_sha256=data["selection_payload_sha256"],
                    profile_binding_sha256=bound["profile_binding_sha256"], consumer_commit=bound["consumer_commit"],
                    consumer_tree=bound["consumer_tree"], snapshot_raw_sha256=hashlib.sha256(snapshot).hexdigest(),
                    input_name=target, input_sha256=digest(incoming), consumer_input_raw_sha256=docs["consumer_input_raw_sha256"],
                    source_readback_raw_sha256=docs["source_readback_raw_sha256"], details_sha256=digest(details), **anchors)
    if eid == "E071":
        try:
            if not _mwaa_owner(data, docs["mwaa_owner_observation"], observation, identity, context, now):
                return _profile_blocked("mwaa-owner-receipt-missing")
        except Exception:
            return _profile_blocked("mwaa-owner-receipt-invalid")
    return dict(status="COMPARED", identity=identity, data=data, value=value, details=details,
                origin=incoming.get("origin_binding"), observation=observation, proofs=proofs)


def _source_records(eid, members, leaves, context, scope, now):
    leaf = leaves[eid]
    data, identity = leaf["data"], leaf["identity"]
    bindings = []
    for key in sorted(members):
        entry = leaves[key]
        bindings.append(dict(_subset(entry["identity"], "source_commit source_tree state_identity payload_sha256 input_sha256"),
                             edge_id=key, approval_ref=entry["data"]["approval_ref"]))
    identity = dict(identity, prerequisite_bindings_sha256=digest(bindings) if bindings else None)
    kind = "dependent-source-input-offline-v1"
    if "key_consumer_readback_sha256" in identity:
        kind = "dependent-key-consumer-offline-v1"
    elif eid in _NOTIFICATION_ROWS:
        kind = "dependent-source-input-offline-v2"
    subject = dict(kind=kind, edge_id=eid, scope=scope,
                   **_subset(data, "interface_id interface_version producer consumer"), **identity)
    if not _storage_records(data, leaf["observation"], context, subject, now):
        return _profile_blocked("dependency-record-missing")
    evidence = [context["evidence_catalog"][r]["sha256"] for r in data["evidence_refs"]]
    hashes = {identity[k] for k in ("snapshot_raw_sha256", "consumer_input_raw_sha256", "source_readback_raw_sha256")}
    require(len(hashes) == 3 and len(set(evidence)) == len(evidence), "dependency-reused-evidence")
    for field in ("key_consumer_readback_raw_sha256", "transport_readback_raw_sha256"):
        if field in identity:
            hashes.add(identity[field])
            require(len(hashes) == 4 and not hashes.intersection(
                context["evidence_catalog"][ref]["sha256"] for ref in identity["document_evidence_refs"]),
                "notification-evidence-reuse")
    if not hashes <= set(evidence):
        return _profile_blocked("dependency-evidence-missing")
    result = dict(status="READY_OFFLINE", activation_permitted=False, edge=eid, **identity)
    if identity["input_name"] != "comparison_only":
        result["input_value"] = leaf["value"]
    return deepcopy(result)


def _source_consistency(leaves, scope):
    values = {eid: item["data"]["payload"] for eid, item in leaves.items()}
    origins = {}
    for item in leaves.values():
        data = item["data"]
        root = data["producer"]["root"]
        generation = digest(_subset(data, "source_commit source_tree state_identity"))
        require(origins.setdefault(root, generation) == generation, "dependency-group-generation")
    if {"E033", "E035"} <= values.keys():
        _sec_exact(values["E033"]["keys"], values["E035"]["keys"])
        shared, permissions = {}, set()
        for key in ("E033", "E035"):
            for proof in (leaves[key].get("proofs") or {}).values():
                if proof["kind"] in ("kms-policy-v1", "kms-key-v1", "kms-grants-v1"):
                    identity = (proof["kind"], proof["body"]["key_arn"])
                    _sec_exact(shared.setdefault(identity, proof), proof)
                elif proof["kind"] == "iam-effective-v1":
                    identity = digest(proof)
                    require(identity not in permissions, "consumer-permission-generation-reuse")
                    permissions.add(identity)
    if "E065" in values:
        telemetry = values["E065"]
        logs = [arn for k in ("E136", "E137") if k in values for arn in values[k]["log_group_arns"]]
        require(logs and len(set(logs)) == len(logs) and sorted(logs) == telemetry["log_group_arns"], "telemetry-union")
        if "sns" in telemetry["notification_routes"]:
            require(leaves["E065"]["details"]["topic_key_arn"] == values["E033"]["keys"]["ops"]["key_arn"],
                    "telemetry-key")
        if "E067" in values:
            require(leaves["E067"]["details"]["expected_sns_topic_arn"] == telemetry["alarm_topic_arn"], "signal-topic")
    if "E138" in values:
        bus = values["E138"]
        for field in ("bus", "archive", "transport_dlq", "failure_topic"):
            entry = leaves["E138"]
            document = entry["proofs"][entry["details"][field + "_document"]]
            require(sum(digest(record) == digest(document) for record in leaves["E035"]["proofs"].values()) == 1,
                    "helix-operations-generation")
        require(bus["ops_key_arn"] == values["E035"]["keys"]["ops"]["key_arn"], "helix-bus-key")
        if "E066" in values:
            require(bus["event_bus_arn"] == values["E066"]["event_bus_arn"], "helix-bus")
        if "E065" in values:
            require(bus["failure_topic_arn"] != values["E065"]["alarm_topic_arn"], "helix-feedback")
    if "E139" in values:
        queue, alarm = values["E139"], values["E067"]
        require(len({queue["events_queue_arn"], queue["processing_dlq_arn"], bus["transport_dlq_arn"]}) == 3
                and queue["queue_kms_key_arn"] == bus["ops_key_arn"] == values["E033"]["keys"]["ops"]["key_arn"],
                "helix-queues")
        leaf = leaves["E139"]
        def proof(edge, field):
            entry = leaves[edge]
            return entry["proofs"][entry["details"][field + "_document"]]
        for key_edge, edge, field in (
                ("E033", "E139", "events_queue"),
                ("E033", "E139", "processing_dlq"),
                ("E033", "E139", "table"),
                ("E033", "E139", "log_group")):
            matching = [doc for doc in leaves[key_edge]["proofs"].values()
                        if doc["kind"] == proof(edge, field)["kind"]
                        and digest(doc) == digest(proof(edge, field))]
            require(len(matching) == 1, "helix-resource-generation")
        _sec_exact(proof("E138", "transport_inventory"), proof("E139", "transport_inventory"))
        _sec_exact(proof("E140", "adapter_function"), proof("E139", "function"))
        for lane in ("forward", "dispatch"):
            rule = proof("E139", lane + "_rule")["body"]
            target, = rule["targets"].values()
            default = "arn:aws:events:ca-central-1:" + scope["account_id"] + ":event-bus/default"
            _sec_exact(rule["event_pattern"], _helix_pattern(scope, alarm["composite_alarm_arns"]))
            require(rule["event_bus_arn"] == (default if lane == "forward" else bus["event_bus_arn"])
                    and target["dead_letter_arn"] == bus["transport_dlq_arn"]
                    and target["arn"] == (bus["event_bus_arn"] if lane == "forward" else queue["events_queue_arn"])
                    and target["role_arn"] == (values["E036"]["roles"]["ops_helix_bus_forward"] if lane == "forward" else None),
                    "helix-dispatch")
    for capacity, network, compute in (("E121", "E011", "E125"), ("E122", "E013", "E126"), ("E123", "E014", "E127")):
        if capacity not in values:
            continue
        inventory, v2 = values[capacity], values[network]
        require(inventory["vpc_id"] == v2["vpc_id"] and inventory["vpc_cidr"] == v2["vpc_cidr"], "capacity-network")
        for tier in ("private", "public", "firewall"):
            for key, subnet_id in v2.get(tier + "_subnet_ids", {}).items():
                row = inventory["subnets"][tier + "/" + key]
                require(row["subnet_id"] == subnet_id and row["availability_zone"] == v2["subnet_azs"][tier][key]
                        and row["availability_zone_id"] == v2["subnet_az_ids"][tier][key], "capacity-zone")
                if tier == "private":
                    require(row["route_table_id"] == v2["private_route_table_ids_by_subnet"][key], "capacity-table")
        if compute in values:
            require(values[compute]["vpc_id"] == inventory["vpc_id"], "compute-network")
    if "E124" in values:
        conn = values["E124"]["connection"]
        rows = values["E123"]["subnets"]
        selected = leaves["E123"]["details"]["selected_subnet_keys"]
        tables = {rows[k]["route_table_id"] for k in selected if rows[k]["tier"] == "warehouse"}
        require(conn["vpc_id"] == values["E123"]["vpc_id"], "endpoint-network")
        for kind in ("gateway", "interface"):
            for key, endpoint in conn[kind].items():
                require(endpoint["endpoint_id"] == values["E014"]["endpoint_ids"][kind][key], "endpoint-id")
                if kind == "gateway":
                    table = endpoint["configured_warehouse_route_table_id"]
                    require((table is None or table in tables) and tables <= set(endpoint["observed_route_table_ids"]),
                            "warehouse-route")
                else:
                    require(all("private/" + k in rows for k in endpoint["configured_source_private_subnet_keys"]),
                            "endpoint-source")
    for eid, compute in (("E128", "E125"), ("E129", "E126"), ("E130", "E127"), ("E131", "E127")):
        if eid not in values:
            continue
        cluster = values[compute]
        require(values[eid]["vpc_id"] == cluster["vpc_id"]
                and leaves[eid]["details"]["node_security_group_id"] == cluster["node_security_group_id"]
                and all(leaves[eid]["identity"]["consumer_" + k] == leaves[compute]["identity"]["source_" + k]
                        for k in ("commit", "tree")), "reverse-compute-generation")
    if "E133" in values:
        network, ingress = values["E133"], values["E050"]["private_ingress"]
        keys = leaves["E133"]["details"]["approved_vpc_link_subnet_keys"]
        require(network["vpc_id"] == ingress["vpc_id"] and all(
            network["private_subnet_ids"][k] == ingress["private_subnet_ids"][k] for k in keys), "link-placement")
    if "E120" in values or "E132" in values:
        require(digest(leaves["E120"]["origin"]) == digest(leaves["E132"]["origin"]), "origin-binding")
    if "E053" in values or "E054" in values:
        origin = _regional_origin_metadata({_SOURCE_ROWS[k][0]: values[k] for k in ("E052", "E053", "E054")}, scope)
        if origin["status"] != "READY_OFFLINE":
            return False
    return True


def _prerequisite_size(value, depth=0):
    require(depth <= 4, "dependency-depth")
    if type(value) is dict:
        require(len(value) <= 256, "dependency-map-limit")
        return sum(len(k) + _prerequisite_size(v, depth + 1) for k, v in value.items())
    if type(value) is list:
        require(len(value) <= 256, "dependency-list-limit")
        return sum(_prerequisite_size(v, depth + 1) for v in value)
    require(type(value) in (str, bytes), "dependency-raw-argument")
    return len(value.encode("utf-8")) if type(value) is str else len(value)


@_boundary
def _dependent_source_edge(requested, envelopes, snapshots, documents, observation, scope,
                           context_bytes, context_digest, now, authenticated=None):
    def blocked(reason):
        return {k: _profile_blocked(reason) for k in requested}

    if any(v is None for v in (observation, context_bytes, context_digest, now, scope)):
        return blocked("dependency-context-missing")
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    require(isinstance(now, datetime) and now.utcoffset() is not None and instant(context["retrieved_at"])
            <= instant(context["now"]) <= now and now - instant(context["retrieved_at"]) <= timedelta(minutes=30),
            "dependency-clock")
    if (scope["partition"] != "aws" or scope["region"] != "ca-central-1" or scope["environment"] != "dev"
            or scope["account_id"] == "000000000000" or digest(scope) not in context.get("selection_anchors", {})):
        return blocked("dependency-scope-unregistered")
    profile = _source_profile(observation, scope, context_bytes, context_digest, now, context)
    if profile is None:
        return blocked("dependency-profile-incomplete")
    bound, raw, _ = profile
    inputs, extra = {}, {}
    for eid in sorted(requested):
        docs = documents.get(eid)
        if eid != "E071" and type(docs) is dict:
            require("mwaa_owner_observation" not in docs, "unexpected-owner-observation")
        if docs is not None:
            require(type(docs) is dict, "dependency-observation")
            docs = dict(docs)
            if "prerequisites" in docs:
                require(eid in _SOURCE_GROUPS or eid in ("E065", "E067", "E138", "E139"), "unexpected-prerequisites")
                group = docs.pop("prerequisites")
                allowed = _source_companions(eid, raw) - requested
                require(type(group) is dict and len(group) <= 8 and set(group) <= allowed
                        and _prerequisite_size(group) <= 4_000_000, "dependency-group-shape")
                for key, item in group.items():
                    require(_SOURCE_ROWS[key][3].split(":")[0] != _SOURCE_ROWS[eid][3].split(":")[0]
                            and key not in extra and type(item) is dict
                            and set(item) in ({"envelope_bytes", "producer_snapshot_bytes", "dependency_observation"},
                                             {"envelope_bytes", "producer_snapshot_bytes", "dependency_observation",
                                              "profile_observation"}), "dependency-prerequisite")
                    extra[key] = item
        inputs[eid] = (envelopes.get(eid), snapshots.get(eid), docs, observation)
    require(len(extra) <= 8 and _prerequisite_size(extra) <= 4_000_000, "dependency-group-limit")
    for key, item in extra.items():
        inputs[key] = (item["envelope_bytes"], item["producer_snapshot_bytes"], item["dependency_observation"],
                       item.get("profile_observation", observation))
    results, leaves, references, reserved = {}, {}, set(), set()
    for eid, args in inputs.items():
        source_profile = profile
        review = args[3]
        if review is not observation:
            source_profile = _source_profile(review, scope, context_bytes, context_digest, now, context)
            if source_profile is None:
                return blocked("dependency-prerequisite-profile")
            require(source_profile[0]["profile_binding_sha256"] == bound["profile_binding_sha256"],
                    "dependency-profile-generation")
        selected = _strict(review["envelope_bytes"], 4_000_000)
        reserved.update({review["profile_approval_ref"], *review["profile_evidence_refs"],
                         selected["approval_ref"], *selected["evidence_refs"]})
        leaf = _source_leaf(eid, args, source_profile, scope, compiled, context, now)
        if leaf["status"] != "COMPARED":
            results[eid] = leaf
            continue
        refs = _storage_refs(leaf["data"])
        if eid == "E071":
            refs.update([leaf["identity"]["owner_approval_ref"], *leaf["identity"]["owner_evidence_refs"]])
        require(references.isdisjoint(refs), "dependency-reference-reuse")
        references.update(refs)
        leaves[eid] = leaf
    require(references.isdisjoint(reserved), "dependency-selection-reference-reuse")
    for eid in set(envelopes) - requested:
        if envelopes[eid] is not None and eid in GENERATION_EDGES:
            other = _strict(envelopes[eid], 4_000_000)
            require(references.isdisjoint({other.get("approval_ref"), *other.get("evidence_refs", [])}),
                    "dependency-sibling-reference-reuse")
    groups = {k: _source_companions(k, raw) for k in leaves}
    complete = all(members <= leaves.keys() for members in groups.values())
    if complete and not any(v["status"] == "BLOCKED" for v in results.values()):
        for eid, members in groups.items():
            results[eid] = _source_records(eid, members, leaves, context, scope, now)
        complete = (all(v["status"] in ("READY_OFFLINE", "NOT_SELECTED") for v in results.values())
                    and _source_consistency(leaves, scope))
    else:
        complete = False
    if not complete:
        for eid in leaves:
            if eid not in results or results[eid]["status"] == "READY_OFFLINE":
                results[eid] = _profile_blocked("dependency-group-incomplete")
    return {k: results[k] for k in requested}


def _mwaa_policy(plan, receipt, bucket, roles, destinations):
    raw = receipt["applied_policy_json"].encode("utf-8")
    applied = _strict(raw, 20480)
    require(hashlib.sha256(raw).hexdigest() == receipt["applied_policy_sha256"]
            and applied["Version"] == "2012-10-17" and type(applied["Statement"]) is list, "owner-policy")
    statements = applied["Statement"]
    sids = [row["Sid"] for row in statements]
    require(all(type(s) is str and s.strip() for s in sids) and len(set(sids)) == len(sids), "owner-sid")
    conditions = [{"Bool": {"aws:SecureTransport": "false"}},
                  {"Bool": {"aws:SecureTransport": "false", "aws:PrincipalIsAWSService": "false"}}]
    require(any(set(r) == {"Sid", "Effect", "Principal", "Action", "Resource", "Condition"}
                and r["Effect"] == "Deny" and r["Principal"] == "*" and r["Action"] == "s3:*"
                and sorted(r["Resource"]) == [bucket, bucket + "/*"] and r["Condition"] in conditions
                for r in statements), "owner-tls")
    dag = bucket + "/" + plan["dag_s3_path"] + "/*"
    deny = dict(Effect="Deny", Principal="*")
    required = [dict(deny, Sid="RejectUnassignedDagPublisher", Action="s3:PutObject", Resource=dag,
                     Condition={"ArnNotEquals": {"aws:PrincipalArn": [roles["Code"], roles["Package"]]}}),
                dict(deny, Sid="RejectRemovalAndReplication", Resource=[dag, *destinations["Trust"]],
                     Action=["s3:DeleteObject", "s3:DeleteObjectVersion", "s3:ReplicateObject", "s3:ReplicateDelete"])]
    identities = {}
    for name, objects in destinations.items():
        principal = {"aws:PrincipalArn": roles[name]}
        required.extend([
            dict(deny, Sid="Reject" + name + "WritesOutsideExactObjects", Action="s3:*", NotResource=objects,
                 Condition={"ArnEquals": principal}),
            dict(deny, Sid="RejectOther" + name + "Publishers", Action="s3:PutObject", Resource=objects,
                 Condition={"ArnNotEquals": principal}),
            dict(deny, Sid=name + "PutOnly", NotAction="s3:PutObject", Resource=objects, Condition={"ArnEquals": principal})])
        identities[roles[name]] = dict(Version="2012-10-17", Statement=[
            dict(Effect="Allow", Action="s3:PutObject", Resource=objects),
            dict(Effect="Deny", Action="s3:*", NotResource=objects),
            dict(Effect="Deny", NotAction="s3:PutObject", Resource="*")])
    require(digest(plan["writer_identity_policies"]) == digest(identities)
            and digest(plan["bucket_policy"]) == digest(dict(Version="2012-10-17", Statement=required))
            and set(map(digest, required)) <= set(map(digest, statements)), "owner-denials")


def _mwaa_owner(data, docs, observation, identity, context, now):
    names = ("owner_request", "publication_plan", "owner_receipt", "owner_readback")
    keys = {n + suffix for n in names for suffix in ("_bytes", "_raw_sha256")} | {"owner_approval_ref", "owner_evidence_refs"}
    require(type(docs) is dict and set(docs) <= keys, "owner-shape")
    if any(docs.get(k) is None for k in keys):
        return False
    require(len(docs["owner_receipt_bytes"]) <= 65536, "owner-size")
    _bundle_limit(docs, 4_000_000)
    request, plan, receipt, current = (_lake_document(docs, n) for n in names)
    hashes = {n + "_raw_sha256": docs[n + "_raw_sha256"] for n in names}
    require(len(set(hashes.values()) | {identity[k] for k in (
        "consumer_input_raw_sha256", "source_readback_raw_sha256", "snapshot_raw_sha256")}) == 7, "owner-hashes")
    scope, payload = data["deployment_scope"], data["payload"]
    bucket, role = payload["dag_bucket_arn"], payload["execution_role_arn"]
    account, roles = request["owner_account_id"], request["writer_roles"]
    require(re.fullmatch("[0-9]{12}", account) and account not in ("000000000000", "111122223333", "123456789012")
            and set(roles) == {"Code", "Trust", "Package"} and len({role, *roles.values()}) == 4
            and all(re.fullmatch("arn:aws:iam::" + scope["account_id"] + ":role/[a-zA-Z0-9+=,.@_/-]+", v)
                    for v in roles.values()), "owner-roles")
    protections = dict(deny_insecure_transport=True, block_public_acls=True, ignore_public_acls=True,
                       block_public_policy=True, restrict_public_buckets=True, versioning="Enabled",
                       object_ownership="BucketOwnerEnforced", encryption="AES256", deletion_protected=True)
    objects, dag = request["objects"], request["dag_s3_path"]
    require(digest(request) == digest(dict(schema="mwaa-external-bucket-owner-v1", bucket_arn=bucket,
            owner_account_id=account, deployment_scope=scope, publication_plan_sha256=hashes["publication_plan_raw_sha256"],
            writer_roles=roles, execution_role_arn=role, objects=objects, dag_s3_path=dag, required_protections=protections)),
            "owner-request")
    startup, requirements = plan["startup_script_s3_path"], current["requirements_s3_path"]
    package = dag + "/warehouse-dbt.package.json"
    files = ("warehouse_dbt.py", "warehouse_dbt_discovery.py", "warehouse_dbt_deployment.py")
    code = [dag + "/" + f for f in files]
    require(re.fullmatch("[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", dag)
            and re.fullmatch("(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+[.]sh", startup)
            and not startup.startswith(dag + "/") and len(objects) == 6
            and set(objects) == {*code, startup, requirements, package}, "owner-keys")
    for key, obj in objects.items():
        require(re.fullmatch("[A-Za-z0-9_./-]{1,1024}", key) and not {"", ".", ".."}.intersection(key.split("/"))
                and set(obj) == {"version_id", "sha256"} and obj["version_id"].isprintable()
                and re.fullmatch(r"\S{1,1024}", obj["version_id"]) and obj["version_id"].lower() not in ("null", "latest"),
                "owner-object")
        _delivery_hash(obj["sha256"])
    destinations = {k: [bucket + "/" + path for path in paths] for k, paths in
                    (("Code", code), ("Trust", [startup]), ("Package", [package]))}
    expected = dict(schema="warehouse-dbt-publication-plan-v1", scope=scope, source_bucket_arn=bucket, dag_s3_path=dag,
                    startup_script_s3_path=startup, package_s3_key=package, package_local_path="/usr/local/airflow/dags/warehouse-dbt.package.json",
                    writer_roles=roles, destinations=destinations, code_sha256={f: objects[dag + "/" + f]["sha256"] for f in files},
                    bucket_policy=plan["bucket_policy"], writer_identity_policies=plan["writer_identity_policies"])
    require(digest(plan) == digest(expected), "owner-plan")
    _mwaa_policy(plan, receipt, bucket, roles, destinations)
    refs = dict(approval_ref=docs["owner_approval_ref"], evidence_refs=docs["owner_evidence_refs"])
    require(type(refs["evidence_refs"]) is list and _storage_refs(refs).isdisjoint(_storage_refs(data)), "owner-reuse")
    require(instant(receipt["checked_at"]) <= now < instant(receipt["valid_until"])
            and digest(receipt) == digest(dict(subject=request, status="APPLIED_APPROVED", approval_ref=refs["approval_ref"],
                observed_current_objects=objects, observed_protections=protections,
                **_subset(receipt, "checked_at valid_until applied_policy_json applied_policy_sha256"))), "owner-receipt")
    source = _subset(identity, "source_commit source_tree state_identity payload_sha256")
    require(digest(current) == digest(dict(source, scope=scope, environment_arn=payload["environment_arn"],
            bucket_arn=bucket, owner_account_id=account, execution_role_arn=role,
            owner_request_raw_sha256=hashes["owner_request_raw_sha256"],
            approved_external_owner_receipt_sha256=hashes["owner_receipt_raw_sha256"],
            publication_plan_raw_sha256=hashes["publication_plan_raw_sha256"], current_objects=objects,
            current_protections=protections, applied_policy_sha256=receipt["applied_policy_sha256"],
            requirements_s3_path=requirements, startup_script_s3_object_version=objects[startup]["version_id"],
            requirements_s3_object_version=objects[requirements]["version_id"])), "owner-current")
    subject = dict(source, kind="mwaa-external-owner-offline-v1", scope=scope, edge_id="E071", bucket_arn=bucket,
                   owner_account_id=account, **hashes, **_subset(data, "interface_id interface_version producer consumer"),
                   **_subset(identity, "selection_payload_sha256 profile_binding_sha256 consumer_commit consumer_tree"))
    if not _storage_records(refs, observation, context, subject, now):
        return False
    evidence = [context["evidence_catalog"][k]["sha256"] for k in refs["evidence_refs"]]
    require(len(set(evidence)) == len(evidence), "owner-evidence")
    identity.update(mwaa_owner_binding_sha256=digest(subject), owner_approval_ref=refs["approval_ref"],
                    owner_evidence_refs=sorted(refs["evidence_refs"]), **hashes)
    return set(hashes.values()) <= set(evidence)


HANDOFF_PATHS = {
    "E107": ("security-baseline", (("security_storage_reference",),)),
    "E108": ("security-baseline", (("audit_storage_reference",),)),
    "E109": ("backup", (("backup_storage_reference",),)),
    "E110": ("data-streaming", (("streaming_storage_reference",),)),
    "E111": ("data-warehouse", (("warehouse_storage_reference",),)),
    "E019": ("api", (("rest_private_integration", "key_ref",),)),
    "E023": ("registry", (("registry_key_ref",),)),
    "E031": ("database", (("database_key_ref",),)),
    "E035": ("ops-automation", (("operations_key_ref",),)),
    "E036": ("ops-automation", (("operations_identity_ref",),)),
    "E039": ("data-streaming", (("streaming_key_ref",),)),
    "E040": ("data-streaming", (("streaming_identity_ref",),)),
    "E041": ("data-warehouse", (("warehouse_key_ref",),)),
    "E042": ("data-warehouse", (("warehouse_identity_ref",),)),
    "E050": ("api", (("rest_private_integration", "private_ingress_ref",),)),
    "E069": ("data-streaming", (("streaming_sink_reference",),)),
    "E115": ("observability", (("log_stream_forwarder", "logs", "backup_bucket_arn",), ("log_stream_forwarder", "logs", "kms_key_arn",),)),
    "E116": ("external-services", (("newrelic", "metric_stream", "backup_bucket_arn",), ("newrelic", "metric_stream", "kms_key_arn",),)),
    "E120": ("api", (("rest_private_integration", "waf_ref",),)),
    "E121": ("database", (("database_network_reference",),)),
    "E122": ("data-streaming", (("streaming_network_reference",),)),
    "E123": ("data-warehouse", (("warehouse_network_reference",),)),
    "E124": ("data-warehouse", (("warehouse_endpoint_reference",),)),
    "E125": ("database", (("database_compute_reference",),)),
    "E126": ("data-streaming", (("streaming_compute_reference",),)),
    "E127": ("data-warehouse", (("warehouse_compute_reference",),)),
    "E128": ("platform", (("database_egress_reference",),)),
    "E129": ("platform", (("streaming_egress_reference",),)),
    "E130": ("platform", (("warehouse_egress_reference",),)),
    "E131": ("platform", (("search_egress_reference",),)),
    "E132": ("api", (("rest_private_integration", "origin_domain", "storage_ref",),)),
    "E133": ("api", (("rest_private_integration", "network_ref",),)),
    "E134": ("storage", (("s3_inventory", "key_ref",),)),
}
_BUNDLE_FAMILIES = {"security_observations": SECURITY_EDGES, "delivery_observations": DELIVERY_EDGES,
                    "egress_vault_observations": EGRESS_VAULT_EDGES, "dependency_observations": _SOURCE_ROWS}


def _bundle_limit(value, remaining, depth=0):
    require(depth <= 12 and remaining > 0, "bundle-size")
    if type(value) in (bytes, str):
        size = len(value) if type(value) is bytes else len(value.encode())
        require(size <= remaining, "bundle-size")
        return remaining - size
    require(type(value) in (list, tuple, dict) and len(value) <= min(256, remaining), "bundle-container")
    remaining -= len(value)
    for key in value:
        if type(value) is dict:
            require(type(key) is str, "bundle-key")
            remaining = _bundle_limit(key, remaining, depth + 1)
            key = value[key]
        remaining = _bundle_limit(key, remaining, depth + 1)
    return remaining


def _raw_identity(value):
    if type(value) is bytes:
        return {"raw_sha256": hashlib.sha256(value).hexdigest()}
    if type(value) is dict:
        return {k: _raw_identity(v) for k, v in value.items()}
    if type(value) in (list, tuple):
        return [_raw_identity(v) for v in value]
    return value


def _bundle_phases(edges, phases, bound, selection):
    incoming = {k for k, v in edges.items() if v["consumer"] in phases}
    active = set()
    for eid in incoming:
        row, edge = bound["edges"][eid], edges[eid]
        if row["status"] == "NOT_SELECTED" and edge["required_when"] and row["predicate_status"] == "FALSE":
            continue
        order = bound["selected_phases"]
        require(row["status"] == "REQUIRED_SELECTED" and row["predicate_status"] == "TRUE"
                and order.index(edge["producer"]) < order.index(edge["consumer"]), "bundle-disposition")
        active.add(eid)
    groups = [_STORAGE_PAIR, {"E117", "E118"}]
    if selection["or"]["log_analytics"] == "splunk":
        groups.append({"E114", "E115"})
    for group in groups:
        require(not active.intersection(group) or group <= active, "bundle-pair")
    cross = set()
    for eid in active:
        for key in _source_companions(eid, bound):
            if edges[key]["consumer"].split(":")[0] == edges[eid]["consumer"].split(":")[0]:
                require(key in active, "bundle-companion")
            else:
                cross.add(key)
    return incoming, active, cross


def _bundle_projection(eid, root, result):
    if eid in SELECTION_EDGES:
        return {"technology_selection_reference": result["payload"]}
    if eid not in HANDOFF_PATHS:
        return {}
    owner, paths = HANDOFF_PATHS[eid]
    require(owner == root, "bundle-owner")
    if eid in ("E115", "E116"):
        value = result["input_projection"]
        require(set(value) == {"backup_bucket_arn", "kms_key_arn"}
                and result["input_name"] == ".".join(paths[0][:-1]), "bundle-failure-fields")
        return {".".join(p): value[p[-1]] for p in paths}
    target = ".".join(paths[0])
    require(result["input_name"] == target and type(result["input_value"]) is dict, "bundle-target")
    return {target: result["input_value"]}


def _bind_bundle(scope, roots, obs, now):
    _bundle_limit(obs, 64 * 1024 * 1024)
    require(type(roots) is dict and 0 < len(roots) <= 26 and set(obs) == {
        "context_bytes", "context_digest", "consumer_commit", "consumer_tree", "roots"}
        and type(obs["roots"]) is dict and roots.keys() == obs["roots"].keys(), "bundle-roots")
    require(type(scope) is dict and set(scope) == {"project", "account_id", "region", "environment", "partition"}
            and scope["environment"] == "dev" and scope["partition"] == "aws" and scope["region"] == "ca-central-1"
            and re.fullmatch("[0-9]{12}", scope["account_id"]) and scope["account_id"] != "000000000000"
            and re.fullmatch("[a-z]([a-z0-9-]{0,8}[a-z0-9])?", scope["project"])
            and not re.search("aws|amazon|cognito", scope["project"]), "bundle-scope")
    raw, context_anchor = obs["context_bytes"], obs["context_digest"]
    compiled, context = _anchored(raw, context_anchor)
    edges = compiled[0]
    commit, tree = obs["consumer_commit"], obs["consumer_tree"]
    require(all(re.fullmatch("[0-9a-f]{40}", k) for k in (commit, tree)) and commit in context["reviewed_commits"]
            and context["reviewed_commit_trees"][commit] == tree and now.utcoffset() is not None
            and instant(context["retrieved_at"]) <= instant(context["now"]) <= now
            and now - instant(context["retrieved_at"]) <= timedelta(minutes=30), "bundle-generation")
    require(roots.keys() <= compiled[2].keys() and sum(map(len, roots.values())) <= 135, "bundle-inventory")
    ordered, identities, projections, comparisons, generations, references, repeated = {}, {}, {}, {}, {}, {}, {}
    blockers = {"B10_OPERATION_AUTHORIZATION_PENDING"}
    common = None

    def reserve(key, refs):
        for ref in refs:
            require(references.setdefault(ref, key) == key, "bundle-reference-reuse")

    def record(eid, envelope, snapshot, docs):
        data = _strict(envelope, 4_000_000)
        producer = data["producer"]["root"]
        _egress_vault_origin(data, scope, context, producer)
        generation = _subset(data, "source_commit source_tree state_identity")
        require(digest(generations.setdefault(producer, generation)) == digest(generation), "bundle-source-drift")
        reserve(eid, _storage_refs(data))
        if eid in ("E118", "E140"):
            for route in data["payload"]["routes"].values():
                for domain in route["domains"].values():
                    reserve("domain-review", [domain["evidence_ref"]])
        hashes = dict(envelope_raw_sha256=hashlib.sha256(envelope).hexdigest(),
                      snapshot_raw_sha256=hashlib.sha256(snapshot).hexdigest(),
                      observation_sha256=digest(_raw_identity(docs)))
        require(repeated.setdefault(eid, hashes) == hashes, "bundle-repeat")
        return dict(generation, **hashes, **_subset(data, "interface_id interface_version producer consumer payload_sha256 approval_ref"),
                    evidence_refs=sorted(data["evidence_refs"]))

    profile_identities = {}

    def profile_input(review):
        require(set(review) == _profile_inputs_for_version(review), "bundle-profile-shape")
        if "notification_inventory_bytes" in review:
            identity = digest(_raw_identity({key: review[key] for key in (
                "profile_bytes", "profile_approval_ref", "profile_evidence_refs",
                "notification_inventory_bytes", "notification_inventory_raw_sha256")}))
            require(profile_identities.setdefault("v2", identity) == identity, "bundle-profile-repeat")
        require((review["consumer_commit"], review["consumer_tree"]) == (commit, tree), "bundle-consumer")
        reserve(("profile", hashlib.sha256(review["profile_bytes"]).hexdigest()),
                _storage_refs(dict(approval_ref=review["profile_approval_ref"],
                                              evidence_refs=review["profile_evidence_refs"])))
        return record(review["edge_id"], review["envelope_bytes"], review["producer_snapshot_bytes"], {})

    for root in sorted(roots):
        section = obs["roots"][root]
        require(type(section) is dict and set(section) == set(_BUNDLE_FAMILIES) | {
            "profile_observation", "envelopes", "producer_snapshots"} and all(type(v) is dict for v in section.values()),
            "bundle-section")
        review = section["profile_observation"]
        bound, profile, selection = _source_profile(review, scope, raw, context_anchor, now, context)
        selection_identity = profile_input(review)
        current = _subset(bound, "profile_binding_sha256 profile_sha256 selection_payload_sha256 consumer_commit consumer_tree")
        if common is None:
            common = current
        require(common == current and profile["backend_modes"][root] == "LOCAL", "bundle-profile-drift")
        blockers.update(bound["blockers"])
        phases = roots[root]
        require(type(phases) in (tuple, list) and 0 < len(phases) == len(set(phases))
                and all(p.split(":")[0] == root for p in phases)
                and list(phases) == [p for p in bound["selected_phases"] if p in phases], "bundle-phases")
        ordered[root] = list(phases)
        incoming, active, cross = _bundle_phases(edges, phases, bound, selection)
        anchors = {k for k in SELECTION_EDGES if edges[k]["consumer"].split(":")[0] == root}
        anchors.update(_SOURCE_SELECTION[k] for k in active if k in _SOURCE_SELECTION)
        if anchors and anchors != {review["edge_id"]}:
            return _profile_blocked("bundle-profile-anchor-conflict")
        envelopes, snapshots = section["envelopes"], section["producer_snapshots"]
        require(envelopes.keys() == snapshots.keys() == active, "bundle-edge-inputs")
        kwargs, documents, extras = {}, {}, {}
        for field, family in _BUNDLE_FAMILIES.items():
            entries = section[field]
            require(entries.keys() == active.intersection(family), "bundle-observation-set")
            kwargs[field] = entries or None
            documents.update(entries)
        for eid, doc in section["dependency_observations"].items():
            for key, extra in doc.get("prerequisites", {}).items():
                require(key not in extras and key in cross, "bundle-prerequisite")
                extras[key] = extra
        require(extras.keys() == cross, "bundle-closure")
        for key, extra in extras.items():
            more = extra.get("profile_observation", review)
            prerequisite_anchor = _SOURCE_SELECTION.get(key, more["edge_id"])
            if "notification_inventory_bytes" in review and key in ("E033", "E034", "E035", "E036", "E066"):
                prerequisite_anchor = "E100" if key in ("E033", "E034") else "E101"
            require(more["edge_id"] == prerequisite_anchor, "bundle-prerequisite-anchor")
        results = bind_root(root, phases, scope, envelopes, {}, context_bytes=raw, context_digest=context_anchor, now=now,
                            producer_snapshots=snapshots, profile_observation=review if incoming - SELECTION_EDGES else None,
                            **kwargs)
        require(results.keys() == incoming, "bundle-results")
        for eid in sorted(incoming):
            result = results[eid]
            if eid not in active:
                require(result["status"] == "NOT_SELECTED", "bundle-inactive")
                identities[eid] = dict(status="NOT_SELECTED", interface_version=compiled[1][edges[eid]["interface_id"]],
                                       **_subset(edges[eid], "interface_id producer consumer"))
                continue
            if result["status"] == "BLOCKED":
                return _profile_blocked("bundle-edge-blocked")
            require(result["status"] == "READY_OFFLINE" and result["activation_permitted"] is False
                    and result["edge"] == eid, "bundle-result")
            doc = documents.get(eid, {})
            identity = record(eid, envelopes[eid], snapshots[eid], {k: v for k, v in doc.items() if k != "prerequisites"})
            require(all(digest(identity[k]) == digest(result[k]) for k in (
                "source_commit", "source_tree", "state_identity", "payload_sha256")), "bundle-edge-generation")
            if eid in SELECTION_EDGES:
                require(identity["payload_sha256"] == common["selection_payload_sha256"], "bundle-selection")
            else:
                require(all(result[k] == v for k, v in common.items() if k != "profile_sha256"), "bundle-profile")
            if eid == "E071":
                reserve("owner", {result["owner_approval_ref"], *result["owner_evidence_refs"]})
            identity.update({k: v for k, v in result.items() if k.endswith("_sha256") or k in (
                "input_name", "owner_approval_ref", "owner_evidence_refs")})
            identity.update(status="READY_OFFLINE", selection_anchor=selection_identity,
                            profile_observation_sha256=digest(_raw_identity(review)))
            if eid in SELECTION_EDGES:
                identity["input_name"] = "technology_selection_reference"
            if "prerequisites" in doc:
                identity["prerequisites"] = {}
                for key, extra in sorted(doc["prerequisites"].items()):
                    profile_input(extra.get("profile_observation", review))
                    identity["prerequisites"][key] = record(key, extra["envelope_bytes"], extra["producer_snapshot_bytes"],
                                                            extra["dependency_observation"])
                identity["prerequisite_raw_sha256"] = digest(_raw_identity(doc["prerequisites"]))
            values = _bundle_projection(eid, root, result)
            if values:
                projections[eid] = values
                identity["projection_sha256"] = {k: digest(v) for k, v in values.items()}
            if eid in ("E138", "E139", "E140"):
                identity["document_evidence_refs"] = result["document_evidence_refs"]
            if eid == "E135":
                comparisons[eid] = result["input_value"]
                identity["comparison_sha256"] = digest(comparisons[eid])
            identities[eid] = identity
    body = dict(kind="dependent-handoff-bundle-offline-v1", scope=scope, root_phases=ordered,
                edges=dict(sorted(identities.items())), blockers=sorted(blockers), **common)
    return deepcopy(dict(body, status="BUNDLE_BOUND_OFFLINE", activation_permitted=False, bundle_sha256=digest(body),
                         projections=projections, comparisons=comparisons, reserved_refs=sorted(references)))


@_boundary
def bind_handoff_bundle(*, expected_scope, root_phases, observation, now):
    try:
        return _bind_bundle(expected_scope, root_phases, observation, now)
    except Exception:
        return _profile_blocked("bundle-observation-refused")


# Security comparison consumes independently acquired, nonsecret metadata only.
# A reviewed host supplies the anchors. No result here admits a runtime action.
_SECURITY_SERVICES = {
    "ops_helix_bus_forward": ["events.amazonaws.com"],
    "config_recorder": ["config.amazonaws.com"],
    "msk_connect": ["kafkaconnect.amazonaws.com"],
    "flink_application": ["kinesisanalytics.amazonaws.com"],
    "firehose_msk_source": ["firehose.amazonaws.com"],
    "firehose_msk_destination": ["firehose.amazonaws.com"],
    "emr_serverless": ["emr-serverless.amazonaws.com"],
    "glue_data_quality": ["glue.amazonaws.com"],
    "mwaa_execution": ["airflow-env.amazonaws.com", "airflow.amazonaws.com"],
}
_EXTERNAL_PRODUCERS = {
    "search_master": "external-approved-access", "search_application": "platform-addons",
    "vector_writer": "platform-addons", "vector_reader": "platform-addons",
    "security_lake_registration": "external-approved-security-lake", "warehouse_copy": "data-warehouse",
}
_CREDENTIAL_DIR = "kubernetes/gitops/alternatives/credential-delivery/"


def _sec_hash(value):
    require(len(set(_delivery_hash(value))) > 1, "security-placeholder")
    return value


def _sec_exact(value, expected):
    require(digest(value) == digest(expected), "security-mismatch")


def _sec_shape(value, fields):
    require(type(value) is dict and set(value) == set(fields.split()), "security-fields")


def _sec_limits(value, depth=0):
    require(depth < 32, "security-depth")
    if type(value) in (list, dict):
        require(len(value) <= 256, "security-size")
        if type(value) is dict:
            for key in value:
                require(re.fullmatch(r"[A-Za-z0-9_./:@+=-]{1,255}", key)
                        and key.lower() not in {"secretstring", "secretbinary", "password", "token",
                                                "hmac", "access_token", "credentials"}, "security-field")
        for item in (value.values() if type(value) is dict else value):
            _sec_limits(item, depth + 1)
    elif type(value) is str:
        require(re.fullmatch("[ -~]{1,2048}", value) and ("://" not in value or
                re.fullmatch(r"https://(?:vault\.vault\.svc\.cluster\.local:8200|oidc\.eks\.ca-central-1\.amazonaws\.com/id/[A-Za-z0-9_-]+)", value)),
                "security-string")


def _sec_attestations(records, names):
    _sec_shape(records, names)
    for value in records.values():
        _sec_hash(value)


def _sec_service(scope, purpose, role, source, current):
    project, account = scope["project"], scope["account_id"]
    name = project + "-dev-role-" + purpose.replace("_", "-")
    require(role == "arn:aws:iam::" + account + ":role/" + name, "security-role")
    _sec_shape(source, "role_metadata boundary_policy_version boundary_policy_sha256 boundary_receipt_sha256 "
               "identity_ref permissions")
    meta = source["role_metadata"]
    resource = meta["resource_name"]
    base = "ca-central-1:" + account + ":"
    conditions = {"StringEquals": {"aws:SourceAccount": account}}
    if purpose == "ops_helix_bus_forward":
        require(resource == project + "-dev-rule-helix-forward", "helix-role-source")
    elif purpose in ("emr_serverless", "config_recorder", "glue_data_quality"):
        require(resource is None, "security-resource")
    else:
        require(re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}", resource), "security-resource")
    if purpose != "emr_serverless":
        operator = "ArnLike" if purpose in ("config_recorder", "msk_connect") else "ArnEquals"
        if purpose == "glue_data_quality":
            prefix = "arn:aws:glue:" + base
            arns = current["trust"]["Statement"][0]["Condition"][operator]["aws:SourceArn"]
            require(2 <= len(arns) <= 65 and arns == sorted(set(arns)) and arns[0] == prefix + "catalog"
                    and all(re.fullmatch(prefix + "table/[a-z][a-z0-9_]{0,62}/[A-Za-z0-9][A-Za-z0-9_-]{0,63}", a)
                            for a in arns[1:]), "security-glue")
        else:
            pattern = {
                "ops_helix_bus_forward": f"events:{base}rule/{project}-dev-rule-helix-forward",
                "config_recorder": f"config:{base}*",
                "msk_connect": f"kafkaconnect:{base}connector/{resource}/*",
                "flink_application": f"kinesisanalytics:{base}application/{resource}",
                "mwaa_execution": f"airflow:{base}environment/{resource}",
            }.get(purpose, f"firehose:{base}deliverystream/{resource}")
            arns = ["arn:aws:" + pattern]
        conditions[operator] = {"aws:SourceArn": arns}
    trust = dict(Version="2012-10-17", Statement=[dict(Effect="Allow", Action="sts:AssumeRole",
                 Principal=dict(Service=_SECURITY_SERVICES[purpose]), Condition=conditions)])
    boundary = source["identity_ref"]["permission_boundary_arn"]
    _sec_exact(meta, dict(role_arn=role, role_name=name, permissions_boundary_arn=boundary,
                          resource_name=resource, trust_policy_sha256=digest(trust)))
    version = source["boundary_policy_version"]
    require(re.fullmatch("v[1-9][0-9]*", version), "security-policy-version")
    managed, inline = {}, {}
    permissions = source["permissions"]
    if purpose == "config_recorder":
        arn = "arn:aws:iam::aws:policy/service-role/AWS_ConfigRole"
        policy = current["managed"]["AWS_ConfigRole"]
        require(re.fullmatch("v[1-9][0-9]*", policy["default_version"]), "security-default-version")
        managed["AWS_ConfigRole"] = dict(arn=arn, default_version=policy["default_version"],
                                         document_sha256=_sec_hash(policy["document_sha256"]))
        _sec_exact(permissions, dict(role_arn=role, policy_sha256=None, config_inventory_policy_arn=arn))
    else:
        sha = _sec_hash(permissions["policy_sha256"])
        if purpose == "ops_helix_bus_forward":
            policy = dict(Version="2012-10-17", Statement=[dict(Sid="PutHelixEvents", Effect="Allow",
                          Action=["events:PutEvents"], Resource=[f"arn:aws:events:{base}event-bus/{project}-dev-eventbus-ops"])])
            require(sha == digest(policy), "helix-forward-only")
        _sec_exact(permissions, dict(role_arn=role, policy_sha256=sha, config_inventory_policy_arn=None))
        inline[project + "-dev-policy-" + purpose.replace("_", "-") + "-runtime"] = sha
    _sec_exact(current, dict(role_name=name, role_arn=role, trust=trust, managed=managed, inline=inline,
                             boundary_arn=boundary, default_version=version,
                             document_sha256=_sec_hash(source["boundary_policy_sha256"]),
                             receipt_sha256=_sec_hash(source["boundary_receipt_sha256"])))


def _sec_external(scope, purpose, request, current, context):
    producer = _EXTERNAL_PRODUCERS[purpose]
    _sec_shape(request, "role_arn permissions_boundary_arn producer_root receipt_sha256")
    _sec_shape(current, "request producer_generation_sha256 trust managed inline default_version document_sha256 "
               "permission_receipt_sha256 trust_receipt_sha256")
    _sec_exact(current["request"], request)
    require(request["producer_root"] == producer and re.fullmatch("v[1-9][0-9]*", current["default_version"]),
            "security-external-producer")
    _sec_hash(request["receipt_sha256"])
    for key in ("producer_generation_sha256", "document_sha256", "permission_receipt_sha256", "trust_receipt_sha256"):
        _sec_hash(current[key])
    if not producer.startswith("external-"):
        state = context["state_registry"][producer]
        require(state["scope"] == scope and state["backend_kind"] == "LOCAL"
                and digest(state) == current["producer_generation_sha256"], "security-external-state")
    trust = current["trust"]
    _sec_shape(trust, "Version Statement")
    require(trust["Version"] == "2012-10-17" and trust["Statement"], "security-external-trust")
    for stmt in trust["Statement"]:
        _sec_shape(stmt, "Effect Action Principal Condition")
        require(stmt["Effect"] == "Allow" and stmt["Action"] in ("sts:AssumeRole", ["sts:AssumeRole", "sts:TagSession"])
                and stmt["Condition"], "security-external-action")
        principal = stmt["Principal"]
        require(len(principal) == 1 and (principal.get("Service") in (
            "pods.eks.amazonaws.com", "redshift.amazonaws.com", "lakeformation.amazonaws.com")
            or re.fullmatch("arn:aws:iam::" + scope["account_id"] + ":role/[A-Za-z0-9_+=,.@/-]+",
                            principal.get("AWS", ""))), "security-external-principal")
        for operator, conditions in stmt["Condition"].items():
            require(operator in ("StringEquals", "ArnEquals") and conditions, "security-external-condition")
            for key, val in conditions.items():
                require(re.fullmatch(r"aws:(SourceAccount|SourceArn|RequestTag/[a-z-]+)", key)
                        and re.fullmatch("[a-zA-Z0-9_:/.-]+", val), "security-external-condition")
    require(current["managed"] or current["inline"], "security-external-permissions")
    for name, policy in current["managed"].items():
        _sec_shape(policy, "arn default_version document_sha256")
        require(re.fullmatch("arn:aws:iam::(?:aws|" + scope["account_id"] + "):policy/(?:[A-Za-z0-9_+=,.@-]+/)*"
                             + re.escape(name), policy["arn"]) and re.fullmatch("v[1-9][0-9]*", policy["default_version"]),
                "security-external-policy")
        _sec_hash(policy["document_sha256"])
    for sha in current["inline"].values():
        _sec_hash(sha)


def _sec_pod(scope, delivery, details, seen):
    _sec_shape(details, "secret_name secret_arn key_arn key_custody association role trust inline managed")
    account, project = scope["account_id"], scope["project"]
    region = "ca-central-1:" + account
    secret, name = details["secret_arn"], details["secret_name"]
    require(re.fullmatch(r"[A-Za-z0-9/_+=.@-]{1,512}", name) and not name.lower().startswith("rds")
            and re.fullmatch("arn:aws:secretsmanager:" + region + ":secret:" + re.escape(name)
                             + "-[A-Za-z0-9]{6}", secret), "security-secret")
    cluster = project + "-dev-eks"
    cluster_arn = "arn:aws:eks:" + region + ":cluster/" + cluster
    suffix = "vendor-" + delivery["purpose"]
    role = "arn:aws:iam::" + account + ":role/" + project + "-dev-role-" + suffix
    association = details["association"]
    ident = association["association_id"]
    require(re.fullmatch("a-[a-z0-9]{1,64}", ident), "security-association")
    ns, sa = delivery["namespace"], delivery["service_account"]
    _sec_exact(association, dict(association_id=ident, role_arn=role, cluster=cluster, namespace=ns,
                                 service_account=sa, disable_session_tags=False))
    for item in (role.lower(), secret, ident):
        require(item not in seen, "security-reuse")
        seen.add(item)
    tags = {"aws:RequestTag/eks-cluster-arn": cluster_arn, "aws:RequestTag/eks-cluster-name": cluster,
            "aws:RequestTag/kubernetes-namespace": ns, "aws:RequestTag/kubernetes-service-account": sa}
    trust = dict(Version="2012-10-17", Statement=[dict(Sid="EksPodIdentityForOneServiceAccount", Effect="Allow",
                 Principal=dict(Service="pods.eks.amazonaws.com"), Action=["sts:AssumeRole", "sts:TagSession"],
                 Condition=dict(StringEquals=tags))])
    statements = [dict(Sid="ReadApplicationSecrets", Effect="Allow", Resource=[secret],
                       Action=["secretsmanager:DescribeSecret", "secretsmanager:GetSecretValue"])]
    key = details["key_arn"]
    if key is None:
        require(details["key_custody"] == "AWS_MANAGED", "security-managed-key")
    else:
        _storage_key(key, account)
        require(not key.endswith("/00000000-0000-0000-0000-000000000000")
                and details["key_custody"] == "CUSTOMER_MANAGED", "security-cmk")
        statements.append(dict(Sid="DecryptSecretsViaSecretsManager1", Effect="Allow", Action=["kms:Decrypt"],
                               Resource=[key], Condition=dict(StringEquals={
                                   "kms:ViaService": "secretsmanager.ca-central-1.amazonaws.com",
                                   "kms:EncryptionContext:SecretARN": [secret]})))
    policy = project + "-dev-policy-" + suffix
    actual = deepcopy(_subset(details, "role trust inline managed"))
    for stmt in actual["trust"]["Statement"] + actual["inline"][policy]["Statement"]:
        for field in ("Action", "Resource"):
            if field in stmt:
                stmt[field] = sorted(stmt[field])
    _sec_exact(actual, dict(role=role, trust=trust, managed={},
                            inline={policy: dict(Version="2012-10-17", Statement=statements)}))


def _sec_file(path):
    with _file(path).open("rb") as stream:
        raw = stream.read(4_000_001)
    require(len(raw) <= 4_000_000, "security-source-size")
    return raw


def _sec_inventory(selection, scope, routes, now, approved):
    raw = _sec_file(_CREDENTIAL_DIR + "vendor-csi-sync.parameters.json")
    require(hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() ==
            "5893f8228ac60fcce999941907549b91b3d55f63", "security-catalog")
    catalog = _strict(raw, 4_000_000)
    path = _CREDENTIAL_DIR + "resolve_delivery.py"
    source = _sec_file(path)
    require(hashlib.sha256(source).hexdigest() == approved["files"][path], "security-resolver")
    resolver = {"__name__": "_fixed_credential_projection"}
    exec(compile(source, str(_file(path)), "exec"), resolver)
    values = dict(interface_version=1, environment=scope["environment"], **_subset(selection, "or and optional"))
    plan = resolver["resolve_delivery"](selection=values, scope=scope, route_context=routes, catalog=catalog)
    event_only = values["and"]["pagerduty"] and not routes.get("pagerduty_alertmanager")
    require(plan["activation_permitted"] is False and not any(":" in b and not (
            event_only and b == "ROUTE_REQUIRED:pagerduty") for b in plan["blockers"]),
            "security-route-blocked")
    if values["or"]["apm"] == "splunk_appdynamics":
        require(instant(routes["as_of_utc"]) <= now < datetime(2027, 4, 1, tzinfo=timezone.utc)
                and now - instant(routes["as_of_utc"]) <= timedelta(minutes=30), "security-otis")
    paths = [*catalog["backends"].values(), catalog["image"]["evidence"], path,
             "kubernetes/platform-bootstrap/security/registry-pull-credentials.template.yaml"]
    return plan["vendor_deliveries"], dict(catalog_raw_sha256=hashlib.sha256(raw).hexdigest(),
        catalog_sha256=digest(catalog), files={p: hashlib.sha256(_sec_file(p)).hexdigest() for p in paths})


def _sec_image(image, repositories, purpose):
    repo = repositories[purpose]["repository_url"]
    require(re.fullmatch(re.escape(repo) + "@sha256:[0-9a-f]{64}", image), "security-private-image")
    _sec_hash(image.rsplit(":", 1)[1])


def _sec_delivery(scope, delivery, doc, edges, payloads, seen):
    _sec_shape(doc, "delivery destination writer attestation backend")
    _sec_exact(doc["delivery"], delivery)
    purpose, ns = delivery["purpose"], delivery["namespace"]
    _sec_exact(doc["destination"], dict(namespace=ns, name=delivery["destination"], type="Opaque",
                                        keys=delivery["keys"], custodian_keys=delivery["keys"]))
    for item in ((ns, delivery["destination"]), delivery["service_account"]):
        require(item not in seen, "security-delivery-reuse")
        seen.add(item)
    common = "exclusive_writer rotation reload_adoption retirement_review custody admission namespace_rbac current_generation"
    backend = doc["backend"]
    if delivery["backend"] == "aws_secrets_manager":
        require(doc["writer"] == "CSI", "security-csi")
        _sec_shape(backend, "pod image image_purpose driver provider secret_objects holder_network provider_network source_digest")
        require(backend["source_digest"] == "sha256:a46257e06c82ad85242d0d38077d0a52d9896389ca60a1a59d3463db586e5fa4",
                "security-csi-pin")
        require(re.fullmatch("[a-z0-9][a-z0-9-]{0,62}", backend["image_purpose"]) and backend["driver"] == "secrets-store.csi.k8s.io"
                and backend["provider"] == "aws" and backend["holder_network"] == "ISOLATED"
                and backend["provider_network"] == "PRIVATE_ENDPOINTS", "security-csi-source")
        _sec_exact(backend["secret_objects"], [doc["destination"]])
        _sec_image(backend["image"], payloads["E056"]["repositories"], backend["image_purpose"])
        _sec_pod(scope, delivery, backend["pod"], seen)
        _sec_attestations(doc["attestation"], common + " provenance license architecture nonroot_sleep driver_identity"
                          " provider_identity spc_restriction crd_schema placement capacity secrets_manager_route"
                          " eks_auth_route holder_isolation provider_isolation current_mount destination_keys"
                          " association key_custody" + (" kms_route key_policy" if backend["pod"]["key_arn"] else ""))
    else:
        require(doc["writer"] == "VSO" and delivery["backend"] == "hashicorp_vault", "security-vso")
        path = "vendors/" + purpose + "/credential"
        require(path not in seen, "security-vault-reuse")
        seen.add(path)
        _sec_exact(backend, dict(address=payloads["E119"]["vault_address"],
                    ca_bundle_sha256=_sec_hash(edges["E119"]["ca_bundle_sha256"]),
                    connection="vault-secrets-operator-system/default", tls_verify=True, auth_mount="kubernetes",
                    audience="vault", kv_mount="kv", kv_version=2, role="vendor-" + purpose,
                    policy="vendor-" + purpose + "-read", path=path, rules={"kv/data/" + path: ["read"]},
                    namespace=ns, service_account=delivery["service_account"], version="2.0.0",
                    archive_sha256="727352e3f1356212d235528979d8deebb1614ebbc5730c62bccb1094feef8bf1"))
        _sec_attestations(doc["attestation"], common + " server_identity private_ca verified_connection operator_identity"
                          " token_request audience role_binding crd_schema reconciliation destination_keys")


def _sec_registry(scope, choice, doc, bundle, payloads):
    repos = payloads["E056"]["repositories"]
    if choice == "amazon_ecr":
        require("E135" not in payloads, "security-ecr-exclusive")
        _sec_exact(doc, dict(lane=choice, inventory_sha256=digest(repos), pull_config={"auths": {}},
                             node_read_sha256=_sec_hash(doc["node_read_sha256"]), public_fallback=False))
        return
    require(choice == "jfrog_artifactory" and "E135" in payloads, "security-registry")
    app = bundle["comparisons"]["E135"]
    host, project = app["artifactory_host"], scope["project"]
    _source_dns(host)
    require(host.split(".")[-1][0].isalpha(), "security-registry-host")
    ns = doc["policy_controller_namespace"]
    targets = [project + "-app", project + "-data", ns]
    require(len(set(targets)) == 3 and re.fullmatch("[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?", ns)
            and not ns.startswith("kube-") and ns not in ("default", "vault-system", "registry-auth", project + "-registry-auth"),
            "security-registry-target")
    require(re.fullmatch(r"https://oidc\.eks\.ca-central-1\.amazonaws\.com/id/[A-Za-z0-9_-]+", doc["issuer"])
            and all(re.fullmatch("[A-Za-z0-9._-]{1,128}", doc[k]) for k in ("audience", "provider", "read_group")),
            "security-oidc")
    _sec_image(doc["image"], repos, "registry-auth")
    _sec_attestations(doc["attestation"], "cluster_issuer provider_mapping readonly_group tls_ca tls_readback"
                      " o23_fqdn firewall_route bootstrap_ownership policy_namespace private_image")
    _sec_exact(doc, dict(lane=choice, application=app, inventory_sha256=digest(repos), domain=host,
                         path="/access/api/v1/oidc/token", direct_nat=False, public_fallback=False,
                         group_permissions=["read"], repository=payloads["E135"]["local"], ttl_seconds=3600,
                         subject="system:serviceaccount:" + project + "-registry-auth:registry-pull-refresher",
                         destinations=[dict(namespace=n, name=project + "-registry-pull") for n in targets],
                         **_subset(doc, "issuer audience provider read_group policy_controller_namespace image attestation")))


def _sec_records(context, bundle, now, doc, raw_sha, approval_ref, evidence_refs, generations):
    refs = dict(approval_ref=approval_ref, evidence_refs=evidence_refs)
    require(type(evidence_refs) is list and _storage_refs(refs).isdisjoint(bundle["reserved_refs"]),
            "security-reference-reuse")
    roles, credentials = doc["identity_readbacks"], doc["credential_readbacks"]
    require(all(type(v) is dict and len(v) <= 256 for v in (roles, credentials))
            and not roles.keys() & credentials.keys(), "security-purpose-set")
    purposes = sorted(roles.keys() | credentials.keys())
    require(0 < len(purposes) <= 256, "security-empty")
    identity = _subset(bundle, "scope consumer_commit consumer_tree bundle_sha256 profile_binding_sha256 selection_payload_sha256")
    _sec_exact(_subset(doc, "scope consumer_commit consumer_tree bundle_sha256 profile_binding_sha256 selection_payload_sha256"),
               identity)
    subject = dict(identity, kind="security-runtime-offline-v1", security_observation_raw_sha256=raw_sha,
                   security_observation_sha256=digest(doc), purpose_ids=purposes, producer_generation_sha256=generations)
    approval = context["approvals"][approval_ref]
    require(approval["status"] == "APPROVED", "security-approval")
    evidence = {ref: context["evidence_catalog"][ref] for ref in evidence_refs}
    for record in (approval, *evidence.values()):
        require(record["scope"] == identity["scope"] and digest(record["subject"]) == digest(subject)
                and instant(record["expires_at"]) > now, "security-subject")
    for record in evidence.values():
        require(record["class"] == "OFFLINE" and record["status"] == "VERIFIED", "security-evidence")
    covers = [ref for ref, record in evidence.items() if record["sha256"] == raw_sha]
    require(len(covers) == 1, "security-coverage")
    evidence.pop(covers[0])
    result = {}
    for purpose, entry in {**roles, **credentials}.items():
        _sec_shape(entry, "source review current")
        docs = {}
        for lane, item in entry.items():
            _sec_shape(item, "raw raw_sha256 evidence_ref")
            raw = item["raw"].encode("utf-8")
            record = evidence.pop(item["evidence_ref"])
            require(hashlib.sha256(raw).hexdigest() == _sec_hash(item["raw_sha256"]) == record["sha256"],
                    "security-readback-anchor")
            observed = _strict(raw, 4_000_000)
            _sec_limits(observed)
            _sec_shape(observed, "kind purpose producer_generation_sha256 details")
            require(observed["kind"] == lane and observed["purpose"] == purpose, "security-readback")
            _sec_exact(observed["producer_generation_sha256"], generations)
            docs[lane] = observed["details"]
        _sec_shape(docs["review"], "source_sha256 expected")
        require(docs["review"]["source_sha256"] == entry["source"]["raw_sha256"], "security-review-source")
        _sec_exact(docs["review"]["expected"], docs["current"])
        result[purpose] = docs["source"], docs["current"]
    require(not evidence, "security-unused-evidence")
    return result, dict(identity, purpose_ids=purposes, security_observation_sha256=digest(doc))


def _sec_identities(payloads, docs, selected, scope, context, seen):
    refs = [payloads[e] for e in payloads if e in _SOURCE_ROWS and _SOURCE_ROWS[e][0] == "identity-ref"]
    if not refs:
        require(not selected, "security-unselected-role")
        return
    identity = refs[0]
    for ref in refs:
        _sec_exact(ref, identity)
    created = identity["roles"]
    if {"firehose_msk_source", "firehose_msk_destination"}.intersection(created):
        require(docs["firehose_msk_source"][0]["service_identity_reference_candidate"]["role_metadata"]
                ["firehose_msk_source"]["resource_name"] ==
                docs["firehose_msk_destination"][0]["service_identity_reference_candidate"]["role_metadata"]
                ["firehose_msk_destination"]["resource_name"], "security-firehose-pair")
    require(created.keys() <= _SECURITY_SERVICES.keys() and created.keys() <= selected.keys(),
            "security-role-set")
    requests = None
    for purpose, role in created.items():
        source, current = docs[purpose]
        _sec_shape(source, "service_identity_reference_candidate permissions")
        candidate = source["service_identity_reference_candidate"]
        _sec_shape(candidate, "schema_version status scope activation_permitted identity_ref role_metadata "
                   "existing_role_requests boundary_policy_version boundary_policy_sha256 boundary_receipt_sha256 "
                   "service_identity_expected_names")
        require(candidate["scope"] == scope and type(candidate["schema_version"]) is int
                and candidate["schema_version"] == 1 and candidate["status"] == "BLOCKED"
                and candidate["activation_permitted"] is False and candidate["role_metadata"].keys() == created.keys()
                and candidate["service_identity_expected_names"].keys() == created.keys(), "security-producer")
        _sec_exact(candidate["identity_ref"], identity)
        if requests is None:
            requests = candidate["existing_role_requests"]
            common = digest(candidate)
        require(common == digest(candidate) and role.lower() not in seen, "security-role-generation")
        seen.add(role.lower())
        meta = candidate["role_metadata"][purpose]
        _sec_exact(candidate["service_identity_expected_names"][purpose],
                   dict(role_name=meta["role_name"], principals=_SECURITY_SERVICES[purpose]))
        _sec_service(scope, purpose, role, dict(role_metadata=meta, permissions=source["permissions"],
                     **_subset(candidate, "identity_ref boundary_policy_version boundary_policy_sha256 boundary_receipt_sha256")),
                     current)
    require(requests.keys() <= _EXTERNAL_PRODUCERS.keys() and selected.keys() == created.keys() | requests.keys(),
            "security-requests")
    for purpose, request in requests.items():
        source, current = docs[purpose]
        _sec_exact(source, request)
        role = request["role_arn"]
        require(re.fullmatch("arn:aws:iam::" + scope["account_id"] +
                             ":role/(?:[A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}", role)
                and role.lower() not in seen and request["permissions_boundary_arn"] == identity["permission_boundary_arn"],
                "security-external-role")
        seen.add(role.lower())
        _sec_external(scope, purpose, request, current, context)


def _sec_credentials(scope, selection, bundle, payloads, docs, selected, now, seen):
    if "E102" not in payloads:
        require(not selected and not {"E056", "E119", "E135"}.intersection(payloads), "security-missing-selection")
        return
    require("E056" in payloads, "security-mirror")
    source, registry = docs["registry"]
    _sec_shape(source, "sources route_context registry")
    _sec_exact(source["registry"], registry)
    _sec_registry(scope, selection["or"]["artifact_registry"], registry, bundle, payloads)
    routes = source["route_context"]
    require(not routes.get("solarwinds_hybrid") or selection["optional"]["solarwinds_observability"],
            "security-solarwinds-route")
    require(not routes.get("sumologic_collector") or selection["or"]["siem"] == "sumo_logic_cloud_siem",
            "security-sumo-route")
    require("appdynamics_route" not in routes or selection["or"]["apm"] == "splunk_appdynamics",
            "security-otis-route")
    require(not routes.get("pagerduty_alertmanager") or (selection["and"]["pagerduty"] is True
            and not {"E117", "E118"}.intersection(payloads)), "security-pagerduty-conflict")
    if selection["and"]["pagerduty"] and not routes.get("pagerduty_alertmanager"):
        require({"E100", "E117", "E118"} <= payloads.keys(), "security-event-route")
    deliveries, sources = _sec_inventory(selection, scope, routes, now, source["sources"])
    _sec_exact(source["sources"], sources)
    require(selected.keys() == {"registry", *(d["purpose"] for d in deliveries)}, "security-credential-set")
    if deliveries:
        require({"E105", "E100"} <= payloads.keys(), "security-delivery-selection")
    vault = selection["or"]["secrets_management"] == "hashicorp_vault"
    require(("E119" in payloads) == vault, "security-vault-lane")
    for delivery in deliveries:
        metadata, current = docs[delivery["purpose"]]
        _sec_exact(metadata, dict(sources=sources, delivery=delivery, backend=current["backend"]))
        _sec_delivery(scope, delivery, current, bundle["edges"], payloads, seen)


@_boundary
def bind_security_runtime(*, expected_scope, root_phases, observation, now, security_observation_bytes,
                          security_observation_sha256, approval_ref, evidence_refs):
    """Compare raw host observations only. Source, review and current documents
    each carry an independent OFFLINE evidence reference in the anchored context.
    No source document, approval or readback is issued by this function.
    """
    try:
        size = len(security_observation_bytes)
        require(size <= 4_000_000 and now.utcoffset() is not None, "security-size")
        _bundle_limit(observation, 64_000_000 - size)
        bundle = bind_handoff_bundle(expected_scope=expected_scope, root_phases=root_phases,
                                     observation=observation, now=now)
        require(bundle["status"] == "BUNDLE_BOUND_OFFLINE" and bundle["activation_permitted"] is False
                and expected_scope["account_id"] not in ("123456789012", "111122223333")
                and expected_scope["project"] not in ("project", "myproj"), "security-prerequisite")
        raw = observation["context_bytes"]
        _, context = _anchored(raw, observation["context_digest"])
        require(hashlib.sha256(security_observation_bytes).hexdigest() == _sec_hash(security_observation_sha256),
                "security-raw-anchor")
        doc = _strict(security_observation_bytes, 4_000_000)
        _sec_shape(doc, "version scope consumer_commit consumer_tree bundle_sha256 profile_binding_sha256 "
                   "selection_payload_sha256 identity_readbacks credential_readbacks")
        require(type(doc["version"]) is int and doc["version"] == 1, "security-version")
        payloads, generations = {}, {}
        for eid, edge in bundle["edges"].items():
            if edge["status"] == "NOT_SELECTED":
                continue
            require(edge["status"] == "READY_OFFLINE", "security-edge")
            section = observation["roots"][edge["consumer"]["root"]]
            envelope = _strict(section["envelopes"][eid], 4_000_000)
            payloads[eid] = envelope["payload"]
            require(digest(payloads[eid]) == edge["payload_sha256"], "security-payload")
            for key, record in [(eid, edge), *edge.get("prerequisites", {}).items(),
                                (section["profile_observation"]["edge_id"], edge["selection_anchor"])]:
                generation = digest(_subset(record, "source_commit source_tree state_identity payload_sha256"))
                require(generations.setdefault(key, generation) == generation, "security-generation")
        review = next(iter(observation["roots"].values()))["profile_observation"]
        _, _, selection = _source_profile(review, expected_scope, raw, observation["context_digest"], now, context)
        docs, result = _sec_records(context, bundle, now, doc, security_observation_sha256,
                                    approval_ref, evidence_refs, generations)
        seen = set()
        if "ops_helix_bus_forward" in doc["identity_readbacks"]:
            require(selection["optional"]["bmc_helix"] is True and "E036" in payloads, "helix-unselected")
        _sec_identities(payloads, docs, doc["identity_readbacks"], expected_scope, context, seen)
        _sec_credentials(expected_scope, selection, bundle, payloads, docs, doc["credential_readbacks"], now, seen)
        return dict(result, status="SECURITY_BOUND_OFFLINE", activation_permitted=False,
                    blockers=sorted(set(bundle["blockers"]) | {"M2A_PENDING", "Q3_ACTIVATION_PENDING"}),
                    reserved_refs=sorted(_storage_refs(dict(approval_ref=approval_ref, evidence_refs=evidence_refs))))
    except Exception:
        return _profile_blocked("security-comparison-refused")


def _elastic_sample_join(samples, trails, objects, rows, indexed, namespace):
    """Compare C.3 projections only. Does not establish acquisition, coverage or LIVE evidence."""
    require(type(samples) is list and 0 < len(samples) <= 256 and namespace and namespace != "default",
            "elastic-sample-scope")
    inventories = (trails, objects, rows, indexed)
    fields = (
        "record_id acquisition_id observed_at original_event_sha256 lookup_event_id event_version event_id event_time recipient_account_id actor_account_id actor_type event_category event_name event_source aws_region",
        "record_id acquisition_id observed_at bucket_arn bucket_owner_account_id object_key version_id etag content_length last_modified object_sha256 source_name source_version catalog_id database_name table_name table_location encryption_algorithm kms_key_arn bucket_key_enabled parquet_schema_sha256 row_group_count row_count",
        "record_id object_record_id row_group_index row_index source_record_sha256 event_id schema_version product_name product_vendor product_feature class_uid category_uid cloud_account_id unmapped_recipient_account_id actor_account_id actor_type operation service_name region",
        "record_id acquisition_id observed_at cluster_uuid data_stream_name backing_index_name backing_index_uuid document_id source_record_sha256 event_id event_kind dataset namespace source_schema_version product_name product_vendor product_feature class_uid category_uid cloud_account_id unmapped_recipient_account_id actor_account_id actor_type operation service_name region",
    )
    for inventory, schema in zip(inventories, fields):
        require(type(inventory) is dict and 0 < len(inventory) <= 256, "elastic-inventory")
        for ref, record in inventory.items():
            _sec_shape(record, schema)
            require(ref == record["record_id"] == digest({k:v for k,v in record.items() if k != "record_id"}),
                    "elastic-record-id")
    used = [set() for _ in inventories]
    events, positions, hits, identities = set(), set(), set(), set()
    for sample in samples:
        _sec_shape(sample, "sample_id cloudtrail_record_id lake_object_record_id lake_record_id indexed_record_id")
        require(sample["sample_id"] == digest({k:v for k,v in sample.items() if k != "sample_id"})
                and sample["sample_id"] not in identities, "elastic-sample-id")
        identities.add(sample["sample_id"])
        refs = [sample[name + "_record_id"] for name in ("cloudtrail", "lake_object", "lake", "indexed")]
        for i, ref in enumerate(refs):
            require(i == 1 or ref not in used[i], "elastic-record-reuse")
            used[i].add(ref)
        trail, obj, row, hit = [records[ref] for records, ref in zip(inventories, refs)]
        require(row["object_record_id"] == obj["record_id"] and obj["source_name"] == "CLOUD_TRAIL_MGMT"
                and obj["source_version"] == "2.0" and type(obj["content_length"]) is int
                and 0 < obj["content_length"] <= 67108864, "elastic-object")
        for coord, count in (("row_group_index", "row_group_count"), ("row_index", "row_count")):
            require(type(row[coord]) is int and type(obj[count]) is int and 0 <= row[coord] < obj[count],
                    "elastic-coordinate")
        position = (obj["bucket_arn"], obj["object_key"], row["row_group_index"], row["row_index"])
        document = (hit["cluster_uuid"], hit["backing_index_uuid"], hit["document_id"])
        event = trail["event_id"]
        require(position not in positions and document not in hits and all(document) and event and event not in events
                and event == trail["lookup_event_id"] == row["event_id"] == hit["event_id"], "elastic-correlation")
        positions.add(position)
        hits.add(document)
        events.add(event)
        recipient = trail["recipient_account_id"]
        require(type(recipient) is str and re.fullmatch("[0-9]{12}", recipient), "elastic-recipient")
        for source in (row, hit):
            accounts = (source["cloud_account_id"], source["unmapped_recipient_account_id"])
            require(recipient in accounts and all(v is None or v == recipient for v in accounts)
                    and source["actor_account_id"] == trail["actor_account_id"]
                    and source["actor_type"] == trail["actor_type"] and source["region"] == trail["aws_region"]
                    and source["operation"] == trail["event_name"] and source["service_name"] == trail["event_source"]
                    and source["product_feature"] == trail["event_category"] and source["product_name"] == "CloudTrail"
                    and source["product_vendor"] == "AWS", "elastic-projection")
        require(row["schema_version"] == hit["source_schema_version"] == "1.1.0"
                and row["class_uid"] == hit["class_uid"] and row["category_uid"] == hit["category_uid"]
                and row["class_uid"] in ("3001", "3002", "6003"), "elastic-class")
        routed = "application_activity" if row["class_uid"] == "6003" else "iam"
        require(hit["dataset"] in ("amazon_security_lake.event", "amazon_security_lake." + routed)
                and hit["namespace"] == namespace and hit["data_stream_name"] == "logs-" + hit["dataset"] + "-" + namespace,
                "elastic-routed-stream")
    require(all(refs == inventory.keys() for refs, inventory in zip(used, inventories)), "elastic-unused-record")


def _elastic_mapping(scope, mapping, stream, namespace, population, evidence):
    _sec_shape(mapping, "schema_version kind scope lake_binding_sha256 package_version source_schema_version "
               "source_population_document field_caps_document pipeline_document mapping_samples coverage_review_document "
               "management_feature_field management_feature_value recipient_field recipient_fallback_field")
    require(mapping["scope"] == scope and type(mapping["schema_version"]) is int and mapping["schema_version"] == 1
            and mapping["kind"] == "elastic-cloudtrail-mapping-observation-v1"
            and mapping["package_version"] == "2.10.1" and mapping["source_schema_version"] == "1.1.0",
            "elastic-mapping-version")
    fields = dict(management_feature_field="ocsf.metadata.product.feature.name", management_feature_value="Management",
                  recipient_field="cloud.account.id", recipient_fallback_field="ocsf.unmapped.recipientAccountId")
    _sec_exact(_subset(mapping, " ".join(fields)), fields)
    _sec_exact(mapping["source_population_document"], population)
    caps = mapping["field_caps_document"]
    require(digest(caps) == stream["field_caps_sha256"], "elastic-field-caps")
    for field in ("data_stream.dataset", "data_stream.namespace", "ocsf.metadata.product.name",
                  "ocsf.metadata.product.vendor_name", "ocsf.class_uid", "event.kind", "cloud.region",
                  "ocsf.actor.user.type", "ocsf.api.operation", "ocsf.api.service.name",
                  fields["management_feature_field"], fields["recipient_field"]):
        require(caps[field]["searchable"] is True, "elastic-unsearchable")
    samples = mapping["mapping_samples"]
    require(type(samples) is list and 0 < len(samples) <= 256, "elastic-samples")
    ids, events, classes, negatives, branches = set(), set(), set(), set(), set()
    for sample in samples:
        _sec_shape(sample, "sample_id source_record_document indexed_record_document source_identity normalized_identity")
        src, indexed = sample["source_identity"], sample["normalized_identity"]
        _sec_shape(src, "event_id recipient_account_id actor_account_id actor_type event_category event_name "
                   "event_source aws_region source_class")
        _sec_shape(indexed, "event_id cloud_account_id unmapped_recipient_account_id actor_account_id actor_type "
                   "product_name product_vendor management_feature operation service_name region class_uid event_kind dataset namespace")
        require(sample["sample_id"] and sample["sample_id"] not in ids and src["event_id"]
                and src["event_id"] not in events and indexed["event_id"] == src["event_id"], "elastic-correlation")
        ids.add(sample["sample_id"])
        events.add(src["event_id"])
        for name, identity in (("source_record_document", src), ("indexed_record_document", indexed)):
            record = sample[name]
            require(digest(record) in evidence, "elastic-sample-evidence")
            _sec_exact(record["identity"], identity)
        require(indexed["dataset"] == "amazon_security_lake.event" and indexed["namespace"] == namespace
                and indexed["product_name"] == "CloudTrail" and indexed["product_vendor"] == "AWS",
                "elastic-stream")
        for key, other in (("actor_type", "actor_type"), ("actor_account_id", "actor_account_id"),
                           ("event_category", "management_feature"), ("event_name", "operation"),
                           ("event_source", "service_name"), ("aws_region", "region"), ("source_class", "class_uid")):
            require(src[key] == indexed[other], "elastic-source-mapping")
        primary, fallback = indexed["cloud_account_id"], indexed["unmapped_recipient_account_id"]
        recipient = src["recipient_account_id"]
        require(re.fullmatch("[0-9]{12}", recipient) and (primary or fallback) == recipient
                and primary in (None, recipient) and fallback in (None, recipient), "elastic-recipient")
        require(src["source_class"] in ("6003", "3001", "3002"), "elastic-class")
        excluded = {k for k, value in {
            "account": recipient != scope["account_id"], "region": indexed["region"] != scope["region"],
            "category": indexed["management_feature"] != "Management", "pipeline": indexed["event_kind"] == "pipeline_error",
            "operation": not indexed["operation"], "login": indexed["operation"] == "ConsoleLogin",
            "actor": indexed["actor_type"] != "Root"}.items() if value}
        if excluded:
            if len(excluded) == 1:
                negatives.update(excluded)
            continue
        classes.add(indexed["class_uid"])
        branches.add("primary" if primary else "fallback")
        if src["actor_account_id"] and src["actor_account_id"] != recipient:
            branches.add("cross-account")
    require(classes == {"6003", "3001", "3002"} and len(negatives) == 7
            and {"primary", "cross-account"} <= branches, "elastic-coverage")
    review = mapping["coverage_review_document"]
    require(digest(review) in evidence and review["population_sha256"] == digest(population)
            and review["samples_sha256"] == digest(samples) and review["coverage_basis"]
            and review["recipient_branches"] == sorted(branches - {"cross-account"}), "elastic-review")
    if "fallback" in branches:
        require(caps[fields["recipient_fallback_field"]]["searchable"] is True, "elastic-fallback")
    else:
        require(_sec_hash(review["complete_primary_mapping_sha256"]) in evidence, "elastic-primary-coverage")
    return dict(fields, source_schema_version="1.1.0", normalized_samples_sha256=digest(samples),
                coverage_review_sha256=digest(review))


def _elastic_rules(rules, scope, stream, namespace, evidence):
    prefix = scope["project"] + "-dev"
    account, region = scope["account_id"], scope["region"]
    common = " and ".join(['data_stream.dataset:"amazon_security_lake.event"', f'data_stream.namespace:"{namespace}"',
                           'ocsf.metadata.product.name:"CloudTrail"', 'ocsf.metadata.product.vendor_name:"AWS"',
                           'ocsf.metadata.product.feature.name:"Management"', 'not event.kind:"pipeline_error"',
                           f'cloud.region:"{region}"', f'(cloud.account.id:"{account}" or (not cloud.account.id:* '
                           f'and ocsf.unmapped.recipientAccountId:"{account}"))'])
    clauses = {
        "root_usage": ("AWS root user activity", 'ocsf.class_uid:("6003" or "3001" or "3002") and '
                       'ocsf.actor.user.type:"Root" and ocsf.api.operation:* and not ocsf.api.operation:"ConsoleLogin"'),
        "trail_tamper": ("CloudTrail logging stopped or deleted", 'ocsf.class_uid:"6003" and '
                         'ocsf.api.service.name:"cloudtrail.amazonaws.com" and '
                         'ocsf.api.operation:("StopLogging" or "DeleteTrail" or "UpdateTrail")'),
        "kms_deletion": ("KMS key scheduled for deletion", 'ocsf.class_uid:"6003" and '
                         'ocsf.api.service.name:"kms.amazonaws.com" and ocsf.api.operation:"ScheduleKeyDeletion"')}
    _sec_shape(rules, " ".join(clauses))
    ids = set()
    for key, (name, clause) in clauses.items():
        rule = rules[key]
        owner = _sec_hash(rule["rule_owner_sha256"])
        require(owner in evidence and rule["rule_id"] and rule["rule_id"] not in ids, "elastic-owner")
        ids.add(rule["rule_id"])
        critical = key == "trail_tamper"
        _sec_exact(rule, dict(rule_id=rule["rule_id"], rule_owner_sha256=owner, index=[stream], language="kuery",
            query_sha256=hashlib.sha256((common + " and " + clause).encode()).hexdigest(), enabled=False,
            interval="5m", **{"from": "now-15m"}, max_signals=100, severity="critical" if critical else "high",
            risk_score=99 if critical else 73, type="query", to="now", name=f"{name} ({prefix})",
            description=f"Security Lake OCSF CloudTrail detection for {prefix} (Terraform managed).",
            author=[scope["project"] + " platform team"],
            tags=sorted({scope["project"], "dev", "cloudtrail", "security-lake", "ocsf"})))


@_boundary
def bind_elastic_detection(*, expected_scope, root_phases, observation, now, detection_bytes, mapping_bytes,
                           approval_ref, evidence_refs):
    """Rebind E113. Installed package, mapping and rules have a distinct owner review."""
    _bundle_limit(observation, 64_000_000 - len(detection_bytes) - len(mapping_bytes))
    bundle = bind_handoff_bundle(expected_scope=expected_scope, root_phases=root_phases, observation=observation, now=now)
    require(bundle["status"] == "BUNDLE_BOUND_OFFLINE" and bundle["edges"]["E113"]["status"] == "READY_OFFLINE",
            "elastic-transport")
    _, context = _anchored(observation["context_bytes"], observation["context_digest"])
    section = observation["roots"]["external-services"]
    lake = _strict(section["envelopes"]["E113"], 4_000_000)["payload"]["lake"]
    subscriber = lake["subscriber"]
    inputs = _lake_document(section["security_observations"]["E113"], "consumer_input")["elastic.security_lake"]
    doc, mapping = (_strict(raw, 4_000_000) for raw in (detection_bytes, mapping_bytes))
    identity = _subset(bundle, "scope consumer_commit consumer_tree selection_payload_sha256 profile_binding_sha256")
    identity["lake_binding_sha256"] = digest(bundle["edges"]["E113"])
    _sec_shape(doc, " ".join(identity) + " tenant package transport stream mapping rule_set")
    _sec_exact(_subset(doc, " ".join(identity)), identity)
    require(mapping["lake_binding_sha256"] == identity["lake_binding_sha256"], "elastic-lake")
    subject = dict(identity, kind="elastic-security-detection-offline-v1",
                   mapping_raw_sha256=hashlib.sha256(mapping_bytes).hexdigest(), mapping_sha256=digest(mapping),
                   detection_raw_sha256=hashlib.sha256(detection_bytes).hexdigest(), detection_sha256=digest(doc))
    require(type(evidence_refs) is list and _storage_refs(dict(approval_ref=approval_ref,
            evidence_refs=evidence_refs)).isdisjoint(bundle["reserved_refs"]), "elastic-references")
    approval = context["approvals"][approval_ref]
    require(approval["status"] == "APPROVED", "elastic-approval")
    evidence = set()
    for ref in evidence_refs:
        record = context["evidence_catalog"][ref]
        require(record["class"] == "OFFLINE" and record["status"] == "VERIFIED"
                and record["sha256"] not in evidence, "elastic-evidence")
        evidence.add(record["sha256"])
    for record in [approval, *(context["evidence_catalog"][k] for k in evidence_refs)]:
        require(instant(record["expires_at"]) > now and record["scope"] == expected_scope, "elastic-expiry")
        _sec_exact(record["subject"], subject)
    tenant, package, transport, stream = (doc[k] for k in ("tenant", "package", "transport", "stream"))
    _sec_shape(tenant, "deployment_id origin space_id")
    require(all(tenant.values()) and re.fullmatch(r"https://[a-z0-9.-]+", tenant["origin"]), "elastic-tenant")
    _sec_shape(package, "name version installed_package_sha256 default_pipeline_sha256 template_sha256")
    require(package["name"] == "amazon_security_lake" and package["version"] == "2.10.1"
            and digest(mapping["pipeline_document"]) == package["default_pipeline_sha256"], "elastic-package")
    prefix = expected_scope["project"] + "-dev"
    namespace = prefix.replace("-", "_")
    _sec_shape(stream, "name index_template_name default_pipeline field_caps_sha256")
    require(stream["name"] == "logs-amazon_security_lake.event-" + namespace
            and stream["index_template_name"] == "logs-amazon_security_lake.event" and stream["default_pipeline"],
            "elastic-index")
    _sec_shape(transport, "subscriber_id subscriber_arn sqs_arn sqs_url role_arn external_id_sha256 source_names "
               "agent_policy_id integration_policy_id fleet_server_host_id data_output_id namespace parquet_decode "
               "preserve_duplicate_custom_fields parser_sha256")
    _sec_exact(_subset(transport, " ".join(inputs.keys() - {"external_id"})),
               {k: v for k, v in inputs.items() if k != "external_id"})
    require(transport["external_id_sha256"] == subscriber["external_id_sha256"]
            and transport["agent_policy_id"] == prefix + "-security-lake" and transport["integration_policy_id"]
            and transport["namespace"] == namespace and transport["parquet_decode"] is True
            and transport["preserve_duplicate_custom_fields"] is True, "elastic-fleet")
    require({subject["detection_raw_sha256"], subject["mapping_raw_sha256"], digest(tenant), digest(transport),
             package["installed_package_sha256"], package["default_pipeline_sha256"], package["template_sha256"],
             stream["field_caps_sha256"], transport["parser_sha256"], digest(doc["rule_set"])} <= evidence,
            "elastic-raw-readbacks")
    population = dict(scope=expected_scope, source_names=subscriber["source_names"],
                      native_sources=lake["native_sources"], source_schema_version="1.1.0")
    _sec_exact(doc["mapping"], _elastic_mapping(expected_scope, mapping, stream, namespace, population, evidence))
    _elastic_rules(doc["rule_set"], expected_scope, stream["name"], namespace, evidence)
    return dict(subject, status="SECURITY_BOUND_OFFLINE", activation_permitted=False, blockers=bundle["blockers"])


def _helix_route_binding(*, expected_scope, root_phases, observation, now, security_observation,
                         route_bytes, route_sha256, approval_ref, evidence_refs, documents):
    """Offline route comparison only. No writer, credential material or runtime capability."""
    scope = expected_scope
    require(type(route_bytes) is bytes and hashlib.sha256(route_bytes).hexdigest() == _sec_hash(route_sha256)
            and type(documents) is dict and all(type(v) is bytes for v in documents.values()), "helix-anchor")
    _bundle_limit([observation, security_observation, documents, route_bytes], 64_000_000)
    doc = _strict(route_bytes, 4_000_000)
    _sec_shape(doc, "schema_version kind scope consumer_commit consumer_tree selection_payload_sha256 profile_binding_sha256 "
               "bundle_sha256 notification_inventory_sha256 edge_bindings route_config_sha256 execution_role_document "
               "mutation_secret_document readback_secret_document function_document mapping_document forward_rule_document "
               "dispatch_rule_document transport_inventory_document network_identity_document key_policy_documents "
               "baseline_document ownership_document")
    bundle = bind_handoff_bundle(expected_scope=scope, root_phases=root_phases, observation=observation, now=now)
    if bundle["status"] != "BUNDLE_BOUND_OFFLINE":
        return _profile_blocked("helix-dependency-proof")
    security = bind_security_runtime(expected_scope=scope, root_phases=root_phases, observation=observation,
                                     now=now, **security_observation)
    require(security["status"] == "SECURITY_BOUND_OFFLINE" and security["activation_permitted"] is False
            and "ops_helix_bus_forward" in security["purpose_ids"], "helix-security")
    identity = _subset(bundle, "scope consumer_commit consumer_tree selection_payload_sha256 profile_binding_sha256 bundle_sha256")
    _sec_exact(_subset(doc, " ".join(identity)), identity)
    _sec_exact(_subset(security, " ".join(identity)), identity)
    roots = observation["roots"]
    profile = roots["observability"]["profile_observation"]
    require(doc["kind"] == "helix-route-security-offline-v1" and type(doc["schema_version"]) is int
            and doc["schema_version"] == 1 and doc["notification_inventory_sha256"] ==
            digest(_strict(profile["notification_inventory_bytes"], 4_000_000)), "helix-profile")
    edges = bundle["edges"]
    group = {"E033", "E034", "E035", "E036", "E065", "E066", "E067", "E138", "E139", "E140"}
    logs = {k for k in ("E136", "E137") if edges[k]["status"] == "READY_OFFLINE"}
    require(logs and doc["edge_bindings"].keys() == group | logs, "helix-closure")
    for eid in group | logs:
        require(edges[eid]["status"] == "READY_OFFLINE", "helix-edge")
        _sec_exact(doc["edge_bindings"][eid], _subset(edges[eid],
            "source_commit source_tree state_identity payload_sha256 input_sha256 prerequisite_bindings_sha256"))
    _, context = _anchored(observation["context_bytes"], observation["context_digest"])
    refs = _storage_refs(dict(approval_ref=approval_ref, evidence_refs=evidence_refs))
    require(refs.isdisjoint(bundle["reserved_refs"]) and refs.isdisjoint(security["reserved_refs"])
            and set(documents) == set(evidence_refs), "helix-reserved")
    subject = dict(identity, kind=doc["kind"], route_raw_sha256=route_sha256, route_sha256=digest(doc),
                   security_observation_sha256=security["security_observation_sha256"])
    approval = context["approvals"][approval_ref]
    require(approval["status"] == "APPROVED", "helix-approval")
    for ref in refs:
        record = approval if ref == approval_ref else context["evidence_catalog"][ref]
        require(record["scope"] == scope and instant(record["expires_at"]) > now, "helix-expiry")
        _sec_exact(record["subject"], subject)
        if ref != approval_ref:
            require(record["class"] == "OFFLINE" and record["status"] == "VERIFIED"
                    and record["sha256"] == hashlib.sha256(documents[ref]).hexdigest(), "helix-evidence")
    used = {r for r in evidence_refs if documents[r] == route_bytes}
    require(len(used) == 1, "helix-route-document")

    def read(item):
        _sec_shape(item, "evidence_ref raw_sha256 canonical_sha256")
        ref = item["evidence_ref"]
        require(ref not in used and hashlib.sha256(documents[ref]).hexdigest() == item["raw_sha256"], "helix-document")
        used.add(ref)
        parsed = _strict(documents[ref], 131072)
        require(digest(parsed) == item["canonical_sha256"], "helix-document-digest")
        return parsed

    def source(eid, name):
        section = roots[edges[eid]["consumer"]["root"]]["dependency_observations"][eid]
        observed = _lake_document(section, "source_readback")["details"]
        metadata = _lake_document(section, "transport_readback")["documents"]
        return metadata[observed[name + "_document"]]["document"]

    for name in ("execution_role", "mutation_secret", "readback_secret", "function", "mapping",
                 "forward_rule", "dispatch_rule", "transport_inventory", "network_identity"):
        eid = "E140" if name == "network_identity" else "E139"
        _sec_exact(read(doc[name + "_document"]), source(eid, "forwarder_role" if name == "execution_role" else name))
    policies = {}
    for root, eid in (("observability", "E033"), ("ops-automation", "E035")):
        section = roots[root]["dependency_observations"][eid]
        for record in _lake_document(section, "key_consumer_readback")["documents"].values():
            if record["kind"] == "kms-policy-v1":
                policy = record["document"]
                _sec_exact(policies.setdefault(policy["body"]["key_arn"], policy), policy)
    require(policies and policies.keys() == doc["key_policy_documents"].keys(), "helix-keys")
    for key, policy in policies.items():
        _sec_exact(read(doc["key_policy_documents"][key]), policy)
    baseline, owner = read(doc["baseline_document"]), read(doc["ownership_document"])
    _sec_shape(baseline, "scope route_id tenant_identity_sha256 alarm_arn baseline_state baseline_transition_utc "
               "legacy_inventory_document owned_incident_inventory_document observed_at valid_until owner_review_ref")
    _sec_shape(owner, "tenant_id route_id writer_principal_id reader_principal_id reader_user_id "
               "writer_permission_document reader_permission_document visibility_document exclusive_writer_document "
               "observed_at valid_until")
    for item in (owner, baseline):
        require(item["route_id"] == "helix" and instant(item["observed_at"]) <= now < instant(item["valid_until"]),
                "helix-authority-expired")
    require(baseline["scope"] == scope and baseline["baseline_state"] in ("OK", "INSUFFICIENT_DATA")
            and baseline["owner_review_ref"] in evidence_refs and owner["reader_principal_id"] != owner["writer_principal_id"]
            and baseline["tenant_identity_sha256"] == digest(owner["tenant_id"]), "helix-ownership")
    for key in ("legacy_inventory_document", "owned_incident_inventory_document"):
        inventory = read(baseline[key])
        require(inventory["alarm_arn"] == baseline["alarm_arn"] and inventory["tenant_id"] == owner["tenant_id"]
                and inventory["incidents"] == [] and inventory["visibility_receipt"], "helix-baseline")
    for key in ("writer_permission_document", "reader_permission_document", "visibility_document", "exclusive_writer_document"):
        receipt = read(owner[key])
        principal = owner["reader_principal_id" if key.startswith(("reader", "visibility")) else "writer_principal_id"]
        require(receipt["tenant_id"] == owner["tenant_id"] and receipt["principal_id"] == principal
                and receipt["scope"] == scope and instant(receipt["valid_until"]) > now, "helix-principal")
    reader = source("E139", "readback_secret")["body"]
    writer = source("E139", "mutation_secret")["body"]
    require(reader["tenant_identity_sha256"] == writer["tenant_identity_sha256"] == baseline["tenant_identity_sha256"],
            "helix-tenant")
    host, = _lake_document(roots["observability"]["dependency_observations"]["E140"], "consumer_input")["fields"]["allowed_hosts"]
    alarm = _strict(roots["ops-automation"]["envelopes"]["E067"], 4_000_000)["payload"]["composite_alarm_arns"]
    route = dict(schema_version=1, scope=scope, route_id="helix", origin="https://" + host, alarm_arns=alarm,
                 dispatch_rule_arn=source("E139", "dispatch_rule")["body"]["rule_arn"],
                 queue_arn=source("E139", "mapping")["body"]["event_source_arn"],
                 baseline_receipt_sha256=doc["baseline_document"]["raw_sha256"],
                 readback=dict(secret_arn=reader["secret_arn"], secret_kms_key_arn=reader["key_arn"],
                               tenant_id=owner["tenant_id"], user_id=owner["reader_user_id"],
                               principal_id=owner["reader_principal_id"], api_version="v2.0/v1.0",
                               owner_receipt_sha256=doc["ownership_document"]["raw_sha256"],
                               visibility_receipt_sha256=owner["visibility_document"]["raw_sha256"]))
    require(alarm == [baseline["alarm_arn"]] and doc["route_config_sha256"] == digest(route)
            and used == set(evidence_refs), "helix-config")
    return dict(subject, status="SECURITY_BOUND_OFFLINE", activation_permitted=False)
