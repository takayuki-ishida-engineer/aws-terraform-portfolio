"""Offline shape checks only. The supplied digest is metadata, never evidence."""
import argparse
import json
import os
import re
import sys

SCOPE = ("project", "environment", "partition", "account_id", "region")
CHOICES = {
    "apm": "cloudwatch_application_signals datadog dynatrace new_relic splunk_observability_cloud splunk_appdynamics".split(),
    "log_analytics": "unselected amazon_opensearch elastic_stack splunk".split(),
    "gitops": "eks_argocd_capability flux_cd".split(),
    "artifact_registry": "amazon_ecr jfrog_artifactory".split(),
    "event_streaming": "amazon_msk self_managed_kafka".split(),
    "metrics_storage": "amazon_managed_prometheus self_managed_prometheus".split(),
    "visualization": "self_managed_grafana amazon_managed_grafana".split(),
    "secrets_management": "aws_secrets_manager hashicorp_vault".split(),
    "relational_database": "rds_postgresql aurora_postgresql".split(),
    "ai_search": "unselected amazon_opensearch_service elasticsearch".split(),
    "siem": "unselected splunk_enterprise_security elastic_security sumo_logic_cloud_siem datadog_cloud_siem".split(),
}
CAPABILITIES = "opentelemetry_adot prometheus_collector kustomize sonarqube trivy pagerduty".split()
OPTIONAL = "vault_dynamic_credentials solarwinds_observability bmc_helix".split()
LIMIT = 65536


def check(condition, code="INVALID_SELECTION"):
    if not condition:
        raise ValueError(code)


def exact(obj, keys):
    check(type(obj) is dict and set(obj) == set(keys))


def validate_selection_reference(reference, *, expected_scope):
    exact(reference, ("cloud_provider", "scope", "selection"))
    scope = reference["scope"]
    for value in (scope, expected_scope):
        exact(value, SCOPE)
        check(all(type(v) is str and v for v in value.values()), "INVALID_SCOPE")
    project = scope["project"]
    check(type(reference["cloud_provider"]) is str and reference["cloud_provider"] == "aws"
          and scope == expected_scope and scope["partition"] == "aws"
          and scope["region"] == "ca-central-1" and scope["environment"] in ("dev", "stg", "prod")
          and re.fullmatch("[0-9]{12}", scope["account_id"])
          and re.fullmatch("[a-z]([a-z0-9-]{0,8}[a-z0-9])?", project)
          and not re.search("aws|amazon|cognito", project), "INVALID_SCOPE")
    v = reference["selection"]
    exact(v, ("interface_version", "environment", "or", "and", "optional", "sha256"))
    check(type(v["interface_version"]) is int and v["interface_version"] == 1
          and type(v["environment"]) is str and v["environment"] == scope["environment"]
          and type(v["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", v["sha256"]))
    choices, flags = v["or"], v["and"]
    exact(choices, CHOICES)
    check(all(type(choices[k]) is str and choices[k] in allowed for k, allowed in CHOICES.items()))
    for group, keys in ((flags, CAPABILITIES), (v["optional"], OPTIONAL)):
        exact(group, keys)
        check(all(type(flag) is bool for flag in group.values()))
    check(not v["optional"]["vault_dynamic_credentials"] or choices["secrets_management"] == "hashicorp_vault",
          "VAULT_REQUIRED")
    check(flags["prometheus_collector"] or
          (choices["metrics_storage"] == "amazon_managed_prometheus" and flags["opentelemetry_adot"]),
          "METRICS_DEPENDENCY")
    check(choices["apm"] != "splunk_appdynamics" or flags["opentelemetry_adot"], "ADOT_REQUIRED")
    return reference


def _unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "DUPLICATE_KEY")
    return result


def _invalid_number(_):
    raise ValueError("INVALID_NUMBER")


def load_selection_reference(raw_json, *, expected_scope):
    check(type(raw_json) in (str, bytes) and len(raw_json) <= LIMIT, "INVALID_PAYLOAD_SIZE")
    try:
        data = raw_json.encode("utf-8") if isinstance(raw_json, str) else raw_json
        check(len(data) <= LIMIT)
        ref = json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                         parse_constant=_invalid_number, parse_float=_invalid_number)
    except (ValueError, RecursionError):
        raise ValueError("INVALID_SELECTION_JSON") from None
    return validate_selection_reference(ref, expected_scope=expected_scope)


def project_selection(reference, *, expected_scope):
    v = validate_selection_reference(reference, expected_scope=expected_scope)["selection"]
    choices, flags = v["or"], v["and"]
    blockers = {"B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING"}
    if not flags["trivy"]:
        blockers.add("SECURITY_SCAN_REQUIRED")
    if not flags["kustomize"] and choices["gitops"] == "flux_cd":
        blockers.update(("KUSTOMIZE_REQUIRED", "O05_PENDING"))
    if not flags["prometheus_collector"]:
        blockers.add("AMP_COLLECTOR_CONTEXT_REQUIRED")
    if choices["visualization"] == "amazon_managed_grafana" and choices["metrics_storage"] == "self_managed_prometheus":
        blockers.add("MANAGED_GRAFANA_METRICS_CONTEXT_REQUIRED")
    return dict(schema_version=1, status="BLOCKED", activation_permitted=False,
                reference=reference, registry="ecr" if choices["artifact_registry"] == "amazon_ecr" else "artifactory",
                gitops=choices["gitops"], capabilities=flags, optional=v["optional"],
                blockers=sorted(blockers), **flags)


def require_trusted_selection(reference, *, expected_scope):
    validate_selection_reference(reference, expected_scope=expected_scope)
    raise ValueError("B10_TRUSTED_SELECTION_PENDING")


def application_repository(*, reference, expected_scope, purpose, artifactory_host=None):
    registry = project_selection(reference, expected_scope=expected_scope)["registry"]
    check(purpose in ("synthetic-app", "dbt"), "INVALID_PURPOSE")
    prefix = "{project}-{environment}".format(**expected_scope)
    if registry == "ecr":
        return "{account_id}.dkr.ecr.{region}.amazonaws.com/".format(**expected_scope) + prefix + "-ecr-" + purpose
    check(type(artifactory_host) is str and len(artifactory_host) <= 253 and "." in artifactory_host
          and all(re.fullmatch("[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", label)
                  for label in artifactory_host.split(".")), "APPROVED_HOST_REQUIRED")
    return artifactory_host + "/" + prefix + "-docker-local/" + purpose


def assert_application_reference(image_ref, *, reference, expected_scope, purpose, artifactory_host=None):
    repo = application_repository(reference=reference, expected_scope=expected_scope, purpose=purpose,
                                  artifactory_host=artifactory_host)
    check(type(image_ref) is str and re.fullmatch(re.escape(repo) + "@sha256:[0-9a-f]{64}", image_ref),
          "APPLICATION_REFERENCE_MISMATCH")
    return image_ref


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "INVALID_ARGUMENTS\n")


def add_inputs(parser, prefix=""):
    option = "--" + (prefix + "-" if prefix else "")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(option + "selection-file")
    source.add_argument(option + "selection-env")
    for key in SCOPE:
        parser.add_argument(option + key.replace("_", "-"), required=True)


def inputs(args, prefix=""):
    def arg(key):
        return getattr(args, (prefix + "_" if prefix else "") + key)
    scope = {key: arg(key) for key in SCOPE}
    if arg("selection_file") is not None:
        with open(arg("selection_file"), "rb") as stream:
            raw = stream.read(LIMIT + 1)
    else:
        raw = os.environ.get(arg("selection_env"))
    return load_selection_reference(raw, expected_scope=scope), scope


def main():
    parser = Parser(allow_abbrev=False)
    parser.add_argument("command", choices=("project", "require"))
    add_inputs(parser)
    parser.add_argument("--registry")
    parser.add_argument("--gitops")
    parser.add_argument("--purpose")
    parser.add_argument("--artifactory-host")
    args = parser.parse_args()
    reference, scope = inputs(args)
    result = project_selection(reference, expected_scope=scope)
    for field in ("registry", "gitops"):
        check(getattr(args, field) in (None, result[field]), "SELECTION_MISMATCH")
    if args.purpose is not None:
        result["repository"] = application_repository(reference=reference, expected_scope=scope,
                                                      purpose=args.purpose, artifactory_host=args.artifactory_host)
    if args.command == "require":
        require_trusted_selection(reference, expected_scope=scope)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit("B10_TRUSTED_SELECTION_PENDING" if str(error) == "B10_TRUSTED_SELECTION_PENDING"
                 else "SELECTION_REFUSED")
