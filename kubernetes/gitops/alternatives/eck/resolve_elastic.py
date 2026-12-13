"""Project existing V1 selection. B09/B10 must independently verify the handoff."""

import re


def _matches(value, pattern):
    return type(value) is str and re.fullmatch(pattern, value) is not None


def resolve_elastic(*, selection, scope):
    """Return candidate metadata only. Absence never authorizes deletion."""
    if type(scope) is not dict or set(scope) != {
        "project", "environment", "partition", "account_id", "region"
    }:
        raise ValueError("INVALID_SCOPE")
    project = scope["project"]
    environment = scope["environment"]
    if not (
        _matches(project, r"[a-z]([a-z0-9-]{0,8}[a-z0-9])?")
        and not any(token in project for token in ("aws", "amazon", "cognito"))
        and environment in ("dev", "stg", "prod")
        and scope["partition"] == "aws" and scope["region"] == "ca-central-1"
        and _matches(scope["account_id"], r"[0-9]{12}")
        and scope["account_id"] != "000000000000"
    ):
        raise ValueError("INVALID_SCOPE")

    if not (
        type(selection) is dict
        and set(selection) <= {"interface_version", "environment", "or", "and", "optional", "sha256"}
        and type(selection.get("interface_version")) is int
        and selection["interface_version"] == 1
        and selection.get("environment") == environment
        and all(type(selection.get(key)) is dict for key in ("or", "and", "optional"))
        and ("sha256" not in selection or _matches(selection["sha256"], r"[0-9a-f]{64}"))
    ):
        raise ValueError("INVALID_SELECTION")
    choices = selection["or"]
    allowed = {
        "log_analytics": ("unselected", "amazon_opensearch", "elastic_stack", "splunk"),
        "ai_search": ("unselected", "amazon_opensearch_service", "elasticsearch"),
        "siem": ("unselected", "splunk_enterprise_security", "elastic_security", "sumo_logic_cloud_siem", "datadog_cloud_siem"),
        "secrets_management": ("aws_secrets_manager", "hashicorp_vault"),
    }
    for key, values in allowed.items():
        if type(choices.get(key)) is not str or choices[key] not in values:
            raise ValueError("INVALID_ELASTIC_SELECTION")

    logs = choices["log_analytics"] == "elastic_stack"
    security = choices["siem"] == "elastic_security"
    ai = choices["ai_search"] == "elasticsearch"
    selected = logs or security or ai
    server = f"{project}-fleet-server" if security else None
    collector = f"{project}-security-lake-agent" if security else None
    prefix = f"{project}-{environment}"
    paths = []
    blockers = []
    fleet = None
    retention = None
    if selected:
        retention = "35d" if environment == "prod" else "14d"
        paths.extend(["eck/operator-values.template.yaml", "eck/elastic.template.yaml",
                      "eck/snapshot.template.yaml"])
        blockers.extend([
            "B09_SELECTION_RENDER_PENDING",
            "B10_TRUSTED_BINDINGS_PENDING",
            "B11_OPERATOR_CRD_IMAGE_LICENSE_PENDING",
            "B11_GENERATED_SECRET_CONTRACT_PENDING",
            "B11_STORAGE_NETWORK_TLS_PENDING",
            "B11_SNAPSHOT_IRSA_PENDING",
            "B12_TEST_SOURCE_PENDING",
        ])
    if logs:
        blockers.append("B09_LOG_DELIVERY_PENDING")
    if ai:
        blockers.append("B09_AI_CONSUMER_PENDING")
    if security:
        paths.extend(["eck/fleet-server.template.yaml", "eck/security-lake-agent.template.yaml"])
        fleet = {
            "collector_policy_id": f"{prefix}-security-lake",
            "fleet_server_policy_id_required": True,
            "fleet_host_id_required": True,
            "output_id_required": True,
            "elasticsearch_host": f"{project}-es-es-http.elastic.svc:9200",
            "fleet_server_host": f"{server}-agent-http.elastic.svc:8220",
            "security_data_stream": "logs-amazon_security_lake.event-" + prefix.replace("-", "_"),
        }
        blockers.extend([
            "B09_FLEET_BOOTSTRAP_PENDING",
            "B10_SUBSCRIBER_TRUST_PENDING",
            "B11_FLEET_AGENT_SDK_ECS_PENDING",
            "B11_EPR_PRIVATE_ROUTE_PENDING",
        ])

    return {
        "schema_version": 1,
        "status": "SOURCE_CANDIDATE_INCOMPLETE" if selected else "NOT_SELECTED",
        "scope": scope.copy(),
        "capabilities": {"logs_enabled": logs, "security_detections": security, "ai_enabled": ai},
        "eck_required": selected,
        "fleet_required": security,
        "activation_permitted": False,
        "namespace": "elastic" if selected else None,
        "resource_names": {
            "elasticsearch": f"{project}-es" if selected else None,
            "kibana": f"{project}-kibana" if selected else None,
            "snapshot_service_account": f"{project}-es-snapshot" if selected else None,
            "fleet_server": server,
            "fleet_server_service_account": server,
            "security_lake_agent": collector,
            "security_lake_agent_service_account": collector,
        },
        "paths": paths,
        "configuration_projection": {
            "logs_enabled": logs,
            "security_detections": security,
            "ai_search_required": ai,
        } if selected else None,
        "identity_requirements": {"snapshot": selected, "security_lake_agent": security},
        "snapshot_retention": retention,
        "fleet_binding_requirements": fleet,
        "blockers": sorted(blockers),
    }
