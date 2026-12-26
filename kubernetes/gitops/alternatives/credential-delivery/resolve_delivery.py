"""Project resolved Technology Selection metadata only. Never render a blocked plan.

B09 adapts verified V2 without changing values. B10 owns strict JSON parsing,
reviewed catalog binding, canonical digests and independent receipt verification.
V1 hash metadata and requested routes convey no authority.
"""

import re
from collections.abc import Mapping
from datetime import datetime, timezone


def _require(condition, code):
    if not condition:
        raise ValueError(code)


def _matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def _metadata_only(mapping):
    _require(not {"secret_arn", "secret_arns", "vault_token", "token", "password",
                  "secret_value", "credentials"}.intersection(mapping), "CREDENTIAL_INPUT_FORBIDDEN")


def _inputs(selection, scope):
    _require(isinstance(scope, Mapping) and set(scope) == {
        "project", "environment", "account_id", "region", "partition"
    }, "INVALID_SCOPE")
    _require(
        _matches(scope["project"], r"[a-z][a-z0-9-]{0,14}[a-z0-9]")
        and scope["environment"] in ("dev", "stg", "prod")
        and _matches(scope["account_id"], r"[0-9]{12}")
        and scope["region"] == "ca-central-1" and scope["partition"] == "aws",
        "INVALID_SCOPE",
    )
    _require(isinstance(selection, Mapping) and set(selection) <= {
        "interface_version", "environment", "or", "and", "optional", "sha256"
    }, "INVALID_SELECTION")
    _require(
        type(selection.get("interface_version")) is int
        and selection["interface_version"] == 1
        and selection.get("environment") == scope["environment"]
        and all(isinstance(selection.get(s), Mapping) for s in ("or", "and", "optional")),
        "INVALID_SELECTION",
    )
    if "sha256" in selection:
        _require(_matches(selection["sha256"], r"[a-fA-F0-9]{64}"), "INVALID_HASH_METADATA")

    for section in ("or", "and", "optional"):
        _metadata_only(selection[section])
    choices = selection["or"]
    allowed = {
        "apm": ("cloudwatch_application_signals", "datadog", "dynatrace", "new_relic",
                "splunk_observability_cloud", "splunk_appdynamics"),
        "siem": ("unselected", "splunk_enterprise_security", "elastic_security",
                 "sumo_logic_cloud_siem", "datadog_cloud_siem"),
        "secrets_management": ("aws_secrets_manager", "hashicorp_vault"),
        "relational_database": ("rds_postgresql", "aurora_postgresql"),
    }
    for key, values in allowed.items():
        _require(isinstance(choices.get(key), str) and choices[key] in values, "INVALID_CHOICE")
    for section, key in (("and", "pagerduty"), ("optional", "solarwinds_observability"),
                         ("optional", "vault_dynamic_credentials")):
        _require(type(selection[section].get(key)) is bool, "INVALID_CAPABILITY")
    backend = choices["secrets_management"]
    dynamic = selection["optional"]["vault_dynamic_credentials"]
    _require(not dynamic or backend == "hashicorp_vault", "DYNAMIC_REQUIRES_VAULT")
    return backend, dynamic


def _routes(context, appdynamics):
    flags = {"sumologic_collector", "solarwinds_hybrid", "pagerduty_alertmanager"}
    _require(isinstance(context, Mapping) and set(context) <= flags | {
        "appdynamics_route", "as_of_utc"
    }, "INVALID_ROUTE_CONTEXT")
    for flag in flags.intersection(context):
        _require(type(context[flag]) is bool, "INVALID_ROUTE_FLAG")
    if "appdynamics_route" in context:
        _require(context["appdynamics_route"] in ("otis_direct", "otig_gateway"),
                 "INVALID_APPDYNAMICS_ROUTE")
    instant = None
    if "as_of_utc" in context:
        stamp = context["as_of_utc"]
        _require(_matches(stamp, r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                                 r"(?:\.[0-9]+)?(?:Z|\+00:00)"), "INVALID_UTC_TIMESTAMP")
        try:
            instant = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("INVALID_UTC_TIMESTAMP") from None
    if appdynamics:
        _require("appdynamics_route" in context and instant is not None,
                 "APPDYNAMICS_CONTEXT_REQUIRED")
    return instant


def _catalog(catalog):
    # Validate the projection vocabulary. Only the reviewed entries supply keys and targets.
    expected = {
        "datadog-agent": ("or", "apm", "datadog", None),
        "datadog-operator": ("or", "apm", "datadog", None),
        "datadog-relay": ("or", "apm", "datadog", None),
        "dynatrace": ("or", "apm", "dynatrace", None),
        "newrelic": ("or", "apm", "new_relic", None),
        "splunk-observability": ("or", "apm", "splunk_observability_cloud", None),
        "appdynamics-otis": ("or", "apm", "splunk_appdynamics", "otis_direct"),
        "sumologic": ("or", "siem", "sumo_logic_cloud_siem", "sumologic_collector"),
        "solarwinds": ("optional", "solarwinds_observability", True, "solarwinds_hybrid"),
        "pagerduty": ("and", "pagerduty", True, "pagerduty_alertmanager"),
    }
    templates = {
        "aws_secrets_manager": "kubernetes/gitops/alternatives/credential-delivery/vendor-csi-sync.template.yaml",
        "hashicorp_vault": "kubernetes/gitops/alternatives/credential-delivery/vendor-vso-sync.template.yaml",
    }
    _require(
        isinstance(catalog, Mapping)
        and type(catalog.get("schema_version")) is int and catalog["schema_version"] == 2
        and catalog.get("contract_kind") == "credential_delivery_projection"
        and catalog.get("install") is False and catalog.get("backends") == templates,
        "INVALID_CATALOG",
    )
    _metadata_only(catalog)
    entries = catalog.get("entries")
    _require(isinstance(entries, Mapping) and set(entries) == set(expected), "INVALID_PURPOSES")
    inventory = {
        "datadog-agent": ("datadog", "datadog-secret", ["api-key"]),
        "datadog-operator": ("datadog", "datadog-operator-secret", ["api-key", "app-key"]),
        "datadog-relay": ("${project}-observability", "datadog-secret", ["api-key"]),
        "dynatrace": ("dynatrace", "dynakube-tokens", ["apiToken","dataIngestToken"]),
        "newrelic": ("${project}-observability", "newrelic-license", ["license-key"]),
        "splunk-observability": ("${project}-observability", "splunk-otel-collector", ["splunk_observability_access_token"]),
        "appdynamics-otis": ("${project}-observability", "${project}-appdynamics-otel", ["x-api-key"]),
        "sumologic": (None, "sumo-api-secret", ["SUMOLOGIC_ACCESSID","SUMOLOGIC_ACCESSKEY"]),
        "solarwinds": (None, "solarwinds-api-token", ["SOLARWINDS_API_TOKEN"]),
        "pagerduty": ("monitoring", "pagerduty-routing-key", ["routing-key"]),
    }
    for purpose, rule in expected.items():
        entry = entries[purpose]
        _require(isinstance(entry, Mapping) and entry.get("identity_purpose") == purpose
                 and "namespace" in entry and "destination" in entry, "INVALID_ENTRY")
        _metadata_only(entry)
        match = entry.get("selection_match")
        fields = ("section", "key", "value", "route_requirement")
        _require(isinstance(match, Mapping) and set(match) == set(fields)
                 and type(match["value"]) is type(rule[2])
                 and tuple(match[field] for field in fields) == rule, "INVALID_MATCH")
        keys = entry.get("keys")
        _require((entry["namespace"], entry["destination"], keys) == inventory[purpose], "INVALID_PROJECTION")
        _require(isinstance(keys, list) and keys
                 and all(_matches(key, r"[A-Za-z0-9_-]+") for key in keys)
                 and len(keys) == len(set(keys)), "INVALID_KEYS")
    return entries


def _label(pattern, project):
    _require(isinstance(pattern, str), "INVALID_LABEL")
    label = pattern.replace("${project}", project)
    _require(_matches(label, r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?"), "INVALID_LABEL")
    return label


def _route_blocker(requirement, context, environment, instant):
    if requirement == "otis_direct":
        if context["appdynamics_route"] == "otig_gateway":
            return "OTIG_EXTERNAL_CONTRACT_PENDING"
        if environment != "dev" or instant >= datetime(2027, 4, 1, tzinfo=timezone.utc):
            return "OTIS_SCOPE_OR_CUTOFF_BLOCKED"
    elif requirement is not None and context.get(requirement) is not True:
        return "ROUTE_REQUIRED"
    return None


def resolve_delivery(*, selection, scope, route_context, catalog):
    """Return inactive candidates and outstanding gates for an already resolved selection."""
    backend, dynamic = _inputs(selection, scope)
    instant = _routes(route_context, selection["or"]["apm"] == "splunk_appdynamics")
    entries = _catalog(catalog)
    project = scope["project"]
    vault = backend == "hashicorp_vault"
    blockers = {
        "B09_SELECTION_PROJECTION_PENDING",
        "B10_TRUSTED_HANDOFF_PENDING",
        "B11_SECURITY_RUNTIME_PENDING",
    }
    if vault:
        blockers.add("VSO_FIXED_CRD_UNVERIFIED")
    if dynamic:
        blockers.add("O29_SQL_CONTRACT_PENDING")

    deliveries = []
    destinations = {(project + "-app", name) for name in ("app-config", "app-db-credentials")}
    accounts = set()
    datadog_namespaces = set()
    for purpose in sorted(entries):
        entry = entries[purpose]
        match = entry["selection_match"]
        if selection[match["section"]][match["key"]] != match["value"]:
            continue

        destination = _label(entry["destination"], project)
        account = _label(f"{project}-{purpose}-secret-sync", project)
        issue = _route_blocker(match["route_requirement"], route_context,
                               scope["environment"], instant)
        if issue:
            blockers.add(f"{issue}:{purpose}")
        if entry["namespace"] is None:
            blockers.add(f"NAMESPACE_UNRESOLVED:{purpose}")
            continue
        namespace = _label(entry["namespace"], project)
        _require(not namespace.startswith("kube-") and namespace not in (
            "default", "vault", "vault-secrets-operator-system", "flux-system"
        ), "RESERVED_NAMESPACE")
        if purpose in ("sumologic", "solarwinds"):
            raise ValueError("UNAPPROVED_PLACEMENT")
        if issue:
            continue
        if purpose in ("datadog-agent", "datadog-relay"):
            _require(namespace not in datadog_namespaces, "DATADOG_NAMESPACE_COLLISION")
            datadog_namespaces.add(namespace)
        _require((namespace, destination) not in destinations, "DESTINATION_COLLISION")
        _require((namespace, account) not in accounts, "SERVICE_ACCOUNT_COLLISION")
        destinations.add((namespace, destination))
        accounts.add((namespace, account))
        deliveries.append({
            "purpose": purpose,
            "namespace": namespace,
            "service_account": account,
            "destination": destination,
            "keys": list(entry["keys"]),
            "backend": backend,
            "template": catalog["backends"][backend],
            "identity_purpose": entry["identity_purpose"],
        })

    # A CSI requirement is independent of permission to install or render.
    csi_required = backend == "aws_secrets_manager" and bool(deliveries)
    if csi_required:
        blockers.add("B11_CSI_ADMISSION_IMAGE_PENDING")
    components = "kubernetes/apps/sample-api/components/"
    return {
        "backend": backend,
        "application_component": components + ("secrets-vault" if vault else "secrets-aws"),
        "database_auth_mode": "vault_dynamic" if dynamic else "iam",
        "database_component": components + ("database-vault" if dynamic else "database-iam"),
        "vendor_deliveries": deliveries,
        "csi_vendor_sync_enabled": csi_required,
        "blockers": sorted(blockers),
        "activation_permitted": False,
    }
