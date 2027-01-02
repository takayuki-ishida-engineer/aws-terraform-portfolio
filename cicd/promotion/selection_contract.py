"""Offline selection comparison only. The supplied digest is metadata, never evidence."""
import argparse
import hashlib
import importlib.util
import stat
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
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
# The managed Argo CD control namespace: infra/modules/argocd_capability/main.tf.json L35
# (aws_eks_capability configuration.argo_cd.namespace).
ARGO_CONTROL_NAMESPACE = "argocd"
# Flux bootstrap inventory GVKs ("<apiVersion>/<kind>") and their scope (C05-S, DUET-11B-222):
# kubernetes/platform-bootstrap/security/*.template.yaml, kubernetes/gitops/flux/*.template.yaml
# and the tenancy objects of scripts/platform-bootstrap/render_flux_tenancy.py. Any other GVK is
# rejected. Cluster-scoped entries take a null namespace only.
FLUX_BOOTSTRAP_GVK = MappingProxyType({
    "v1/Namespace": "cluster",
    "rbac.authorization.k8s.io/v1/ClusterRole": "cluster",
    "rbac.authorization.k8s.io/v1/ClusterRoleBinding": "cluster",
    "policy.cert-manager.io/v1alpha1/CertificateRequestPolicy": "cluster",
    "awspca.cert-manager.io/v1beta1/AWSPCAClusterIssuer": "cluster",
    "policy.sigstore.dev/v1beta1/ClusterImagePolicy": "cluster",
    "v1/ServiceAccount": "namespaced",
    "v1/Secret": "namespaced",
    "v1/ConfigMap": "namespaced",
    "v1/ResourceQuota": "namespaced",
    "v1/LimitRange": "namespaced",
    "rbac.authorization.k8s.io/v1/Role": "namespaced",
    "rbac.authorization.k8s.io/v1/RoleBinding": "namespaced",
    "batch/v1/CronJob": "namespaced",
    "networking.k8s.io/v1/NetworkPolicy": "namespaced",
    "cert-manager.io/v1/Certificate": "namespaced",
    "helm.toolkit.fluxcd.io/v2/HelmRelease": "namespaced",
    "kustomize.toolkit.fluxcd.io/v1/Kustomization": "namespaced",
    "notification.toolkit.fluxcd.io/v1beta3/Provider": "namespaced",
    "notification.toolkit.fluxcd.io/v1beta3/Alert": "namespaced",
    "source.toolkit.fluxcd.io/v1/GitRepository": "namespaced",
    "source.toolkit.fluxcd.io/v1/OCIRepository": "namespaced",
})


def check(condition, code="INVALID_SELECTION"):
    if not condition:
        raise ValueError(code)


def _trimmed(value):
    """A non-empty string without surrounding whitespace (DUET-11B-221)."""
    return type(value) is str and value != "" and value == value.strip()


def ownership_sha256(entries):
    """Canonical sha256 of a bootstrap ownership set of [gvk, namespace, name, owner] rows (DUET-11B-223).

    Rows are unique per (gvk, namespace, name) and sorted, so equal digests mean equal sets.
    """
    rows = [list(entry) for entry in entries]
    check(all(len(row) == 4 and _trimmed(row[0]) and _trimmed(row[2]) and _trimmed(row[3])
              and (row[1] is None or _trimmed(row[1])) for row in rows), "OWNERSHIP_ROW")
    keys = [(row[0], row[1] or "", row[2]) for row in rows]
    check(rows and len(set(keys)) == len(keys), "OWNERSHIP_DUPLICATE")
    return digest(sorted(rows, key=lambda row: (row[0], row[1] or "", row[2], row[3])))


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


REGISTRY_IMAGE_POLICY = MappingProxyType({
    "ecr": "clusterimagepolicy.template.yaml",
    "artifactory": "clusterimagepolicy-artifactory.template.yaml",
})


def registry_variant(registry, project):
    check(registry in REGISTRY_IMAGE_POLICY, "REGISTRY_SELECTION")
    return REGISTRY_IMAGE_POLICY[registry], registry == "ecr", project + "-registry-pull"


def compare_registry_witness(reference, scope, expected, observed):
    """Pure comparator for previously authenticated projections; never authorizes release."""
    selection = project_selection(reference, expected_scope=scope)
    check(scope["environment"] == "prod", "PROD_PROFILE_REQUIRED")
    project = scope["project"]
    _, suspended, _ = registry_variant(selection["registry"], project)
    exact(expected, {"binding", "policies"})
    exact(observed, {"binding", "policies", "refresher"})
    bound = expected["binding"]
    exact(bound, {"scope", "registry", "gitops", "selection_sha256", "commit", "tree",
                  "cluster_uid", "mirror_sha256", "profile_sha256"})
    check(observed["binding"] == bound and bound["scope"] == scope
          and bound["registry"] == selection["registry"] and bound["gitops"] == selection["gitops"]
          and bound["selection_sha256"] == reference["selection"]["sha256"], "WITNESS_BINDING")
    for key in ("commit", "tree"):
        _hex(bound[key], 40)
    for key in ("selection_sha256", "mirror_sha256", "profile_sha256"):
        _hex(bound[key])
    check(_trimmed(bound["cluster_uid"]), "WITNESS_CLUSTER")
    expected_names = {project + "-signed-application-images", project + "-mirrored-mesh-images"}
    hashes = expected["policies"]
    check(type(hashes) is dict and set(hashes) == expected_names, "WITNESS_EXPECTED_SET")
    rows = observed["policies"]
    check(type(rows) is list and len(rows) == 2, "WITNESS_POLICY_SET")
    seen = set()
    for row in rows:
        exact(row, {"gvk", "namespace", "name", "uid", "spec_sha256"})
        name = row["name"]
        check(row["gvk"] == "policy.sigstore.dev/v1beta1/ClusterImagePolicy"
              and row["namespace"] is None and _trimmed(row["uid"])
              and name in hashes and name not in seen, "WITNESS_POLICY_ID")
        _hex(hashes[name])
        check(row["spec_sha256"] == hashes[name], "WITNESS_POLICY_SPEC")
        seen.add(name)
    job = observed["refresher"]
    exact(job, {"gvk", "namespace", "name", "uid", "suspend"})
    check(job["gvk"] == "batch/v1/CronJob"
          and job["name"] == "registry-pull-refresher"
          and job["namespace"] == project + "-registry-auth" and _trimmed(job["uid"])
          and job["suspend"] is suspended, "WITNESS_REFRESHER")


ROOT = Path(__file__).absolute().parents[2]
MAX_JSON = 128 * 1024
_APPS = MappingProxyType({"sample-api": "synthetic-app", "data-workloads": "dbt"})
_PHASES = MappingProxyType({
    "E093": "artifactory:selection-bound", "E095": "data-warehouse:selection-bound",
    "E100": "observability:selection-bound", "E102": "platform-addons:selection-bound",
    "E104": "registry:selection-bound",
})
_IMAGES = frozenset(("image-static", "image-build", "image-deploy"))
_PROMOTION = frozenset(("promotion-source", "promotion-target"))
_CHANGES = frozenset(("release-record", "release-rollback"))
_FLUX = frozenset(("release-generate", "release-substitutions"))
_RENDER = _FLUX | _CHANGES | {"release-render", "argo-render", "apm-render"}
_REQUIRED = MappingProxyType({
    **{op: frozenset(("E104",)) for op in _IMAGES | _PROMOTION},
    **{op: frozenset(("E104", "E102")) for op in _RENDER},
    "flux-tenancy": frozenset(("E102",)),
})
_SIGNATURE = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/\.github/workflows/"
                        r"[A-Za-z0-9_.-]+\.ya?ml@refs/(heads|tags)/[A-Za-z0-9_./-]+")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return sha(_canonical(value))


def safe_path(path):
    path = Path(path).absolute()
    check(".." not in path.parts and path.resolve() == path, "UNSAFE_SOURCE")
    for part in (path, *path.parents):
        check(not part.is_symlink(), "UNSAFE_SOURCE")
    return path


def read_bytes(path, limit=MAX_JSON):
    path = safe_path(path)
    info = path.stat()
    check(stat.S_ISREG(info.st_mode) and info.st_size <= limit, "SOURCE_FILE")
    with path.open("rb") as stream:
        check(os.path.samestat(info, os.fstat(stream.fileno())), "SOURCE_CHANGED")
        raw = stream.read(limit + 1)
    check(len(raw) == info.st_size, "SOURCE_CHANGED")
    return raw


def read_json(path):
    try:
        raw = read_bytes(path)
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_float=_invalid_number,
                           parse_constant=_invalid_number)
        return value, sha(raw)
    except (OSError, ValueError, RecursionError, RuntimeError):
        raise ValueError("INVALID_SOURCE_JSON") from None


def applications():
    inventory, _ = read_json(ROOT / "cicd/promotion/apps.json")
    exact(inventory, ("schema_version", "status", "description", "apps"))
    check(type(inventory["schema_version"]) is int and inventory["schema_version"] == 1
          and inventory["status"] == "PREIMPLEMENTATION_CANDIDATE")
    apps = inventory["apps"]
    exact(apps, _APPS)
    for name, purpose in _APPS.items():
        row = apps[name]
        base = "kubernetes/apps/" + name
        check(row["schema"] == name + "-release/v1" and row["image_purpose"] == purpose
              and row["namespace_suffix"] == ("app" if name == "sample-api" else "data")
              and row["app_dir"] == base and row["release_dir"] == base + "/releases")
    return apps


def _source_module(name, path):
    check(safe_path(path).is_relative_to(ROOT) and path.is_file(), "MODULE_SOURCE")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


@lru_cache(maxsize=1)
def _binder():
    """Load fixed code only. No context, approval or binding result is cached."""
    check(safe_path(__file__) == ROOT / "cicd/promotion/selection_contract.py")
    ci = ROOT / "scripts/ci"
    vendor = safe_path(ROOT / "kubernetes/vendor/fastjsonschema")
    pins = read_json(ROOT / "kubernetes/dependencies.lock.json")[0]["fastjsonschema"]["files"]
    for relative, expected in pins.items():
        path = safe_path(vendor / relative)
        check(path.is_relative_to(vendor) and path.is_file() and sha(path.read_bytes()) == expected)

    def check_vendor():
        for name, module in tuple(sys.modules.items()):
            if name == "fastjsonschema" or name.startswith("fastjsonschema."):
                path = safe_path(module.__file__)
                base = vendor.joinpath(*name.split("."))
                check(path in (base.with_suffix(".py"), base / "__init__.py")
                      and path.relative_to(vendor).as_posix() in pins, "VENDOR_SHADOW")
                if hasattr(module, "__path__"):
                    check(list(module.__path__) == [str(base)], "VENDOR_PATH")

    original, previous = sys.path[:], sys.modules.get("integration_catalog")
    present = "integration_catalog" in sys.modules
    bytecode = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        check_vendor()
        sys.modules["integration_catalog"] = _source_module("_selection_catalog", ci / "integration_catalog.py")
        binder = _source_module("_selection_operation_binding", Path(__file__).with_name("handoff_binding.py"))
        check_vendor()
        check(Path(binder.fastjsonschema.__file__) == vendor / "fastjsonschema/__init__.py")
        return binder
    finally:
        sys.path[:] = original
        sys.dont_write_bytecode = bytecode
        if present:
            sys.modules["integration_catalog"] = previous
        else:
            sys.modules.pop("integration_catalog", None)


def _roles(reference, scope, operation, app, purpose):
    projection = project_selection(reference, expected_scope=scope)
    check(type(operation) is str and operation in _REQUIRED, "OPERATION")
    edges = set(_REQUIRED[operation])
    engine = projection["gitops"]
    if operation == "flux-tenancy":
        check(app is None and purpose is None and engine == "flux_cd" and projection["kustomize"])
        return projection, sorted(edges)
    check(type(app) is str and app in _APPS and applications()[app]["image_purpose"] == purpose
          and projection["trivy"], "APPLICATION_SELECTION")
    if projection["registry"] == "artifactory":
        edges.add("E093")
    if operation in _RENDER:
        edges.add("E100" if app == "sample-api" else "E095")
        check(operation != "apm-render" or app == "sample-api")
        check(operation not in _FLUX or engine == "flux_cd")
        check(operation != "argo-render" or engine == "eks_argocd_capability")
        if engine == "flux_cd" or app == "sample-api":
            check(projection["kustomize"], "KUSTOMIZE_REQUIRED")
    if operation in ("image-build", "image-static"):
        check(scope["environment"] == "dev")
    if operation in _PROMOTION:
        check(scope["environment"] in (("dev", "stg") if operation == "promotion-source" else ("stg", "prod")))
    return projection, sorted(edges)


def common_inputs(reference, scope, purpose, host):
    projected = project_selection(reference, expected_scope=scope)
    application_repository(reference=reference, expected_scope=scope, purpose=purpose, artifactory_host=host)
    return dict(registry=projected["registry"], gitops=projected["gitops"],
                artifactory_host=host if projected["registry"] == "artifactory" else None)


def _bounded(value, depth=0):
    check(depth <= 8)
    if type(value) is dict:
        check(len(value) <= 64)
        for key, item in value.items():
            check(type(key) is str and re.fullmatch("[a-z0-9_]{1,64}", key))
            _bounded(item, depth + 1)
    elif type(value) is str:
        check(0 < len(value) <= 4096 and value.isprintable())
    else:
        check(value is None or type(value) is bool or (type(value) is int and abs(value) < 2**63))
    if depth == 0:
        check(type(value) is dict and len(_canonical(value)) <= MAX_JSON)


def _hex(value, length=64):
    check(type(value) is str and re.fullmatch("[0-9a-f]{%d}" % length, value), "INVALID_IDENTITY")


def _promotion_inputs(data, operation, scope, reference, purpose):
    src, dst = data["source_scope"], data["target_scope"]
    for side in (src, dst):
        exact(side, SCOPE)
        check(all(side[k] == scope[k] for k in ("project", "partition", "region"))
              and re.fullmatch("[0-9]{12}", side["account_id"]))
    check((src["environment"], dst["environment"]) in (("dev", "stg"), ("stg", "prod"))
          and scope == (src if operation == "promotion-source" else dst))
    check(data["issuer"] == "https://token.actions.githubusercontent.com"
          and _SIGNATURE.fullmatch(data["signature_identity"]))
    for side, key in ((src, "source_ref"), (dst, "target_ref")):
        if data["registry"] == "ecr":
            repo = "{account_id}.dkr.ecr.{region}.amazonaws.com/{project}-{environment}-ecr-".format(**side)
        else:
            repo = data["artifactory_host"] + "/{project}-{environment}-docker-local/".format(**side)
        check(data[key] == repo + purpose + "@" + data["artifact_digest"])
    assert_application_reference(data["source_ref" if operation == "promotion-source" else "target_ref"],
                                 reference=reference, expected_scope=scope, purpose=purpose,
                                 artifactory_host=data["artifactory_host"])


def eks_destination(scope):
    check(scope["partition"] == "aws" and scope["region"] == "ca-central-1" and scope["environment"] in ("dev", "prod")
          and re.fullmatch(r"[0-9]{12}", scope["account_id"]) and scope["account_id"] != "0"*12)
    return "arn:aws:eks:ca-central-1:{account_id}:cluster/{project}-{environment}-eks".format(**scope)


# Compatibility alias for the earlier private name (DUET-11B4-053).
_eks_destination = eks_destination


def _bound_payload(binder, raw, bundle, edge):
    value = raw["roots"]["platform-addons"]["envelopes"][edge]
    identity = bundle["edges"][edge]
    check(identity["status"] == "READY_OFFLINE" and sha(value) == identity["envelope_raw_sha256"])
    obj = binder._strict(value, 4_000_000)
    check(all(binder.digest(obj[k]) == binder.digest(identity[k]) for k in
              ("source_commit", "source_tree", "state_identity", "producer", "consumer"))
          and obj["deployment_scope"] == obj["resource_scope"] == bundle["scope"]
          and obj["producer"]["root"] == ("platform" if edge == "E055" else "platform-addons"))
    check(binder.digest(obj["payload"]) == identity["payload_sha256"])
    return obj["payload"]


def _historical_argo(operation, obs, evidence_documents):
    if (operation != "argo-render" or type(obs) is not dict or evidence_documents is not None
            or not _PROFILE_FIELDS.issubset(obs)
            or obs.keys() & {"artifact_observation", "security_observation",
                             "bootstrap_security_observation", "build_security_observation"}):
        return False
    _profile_refs(obs)
    return True


def _validate_inputs(data, reference, scope, op, app, purpose, *, current=True):
    _bounded(data)
    c3 = {"contract_sha256", "inventory_sha256", "boundary_sha256"}
    nullable = set()
    if op == "flux-tenancy":
        exact(data, c3 | {"project", "gitops", "parameters_sha256", "expected_ownership_sha256"})
        check(data["project"] == scope["project"] and data["gitops"] == "flux_cd")
        _hex(data["expected_ownership_sha256"])
    else:
        host = data["artifactory_host"]
        common = common_inputs(reference, scope, purpose, host)
        check(all(data[k] == v for k, v in common.items()))
        fields = set(common)
        if op in _IMAGES:
            exact(data, fields | {"repository", "build_commit", "build_tree"}
                  | ({"image_ref"} if op == "image-deploy" else set()))
            check(data["repository"] == application_repository(reference=reference, expected_scope=scope,
                                                               purpose=purpose, artifactory_host=host))
            _hex(data["build_commit"], 40)
            _hex(data["build_tree"], 40)
        elif op in _PROMOTION:
            exact(data, fields | {"source_scope", "target_scope", "source_ref", "target_ref", "artifact_digest",
                                  "signature_identity", "issuer", "plan_sha256"})
            _promotion_inputs(data, op, scope, reference, purpose)
        elif op == "argo-render":
            exact(data, fields | c3 | {"image_ref", "lock_raw_sha256", "lock_object_sha256", "revision",
                                       "source_path", "repository_url", "cluster_url", "workload_namespace",
                                       "argo_namespace", "application_name", "rendered_inventory_sha256"})
            _hex(data["revision"], 40)
            check(data["revision"] != "0" * 40)
            config = applications()[app]
            env = scope["environment"]
            path = config["release_dir"] + "/rendered/" + env
            check(data["source_path"] == path + ("/overlays/" + env if app == "sample-api" else "")
                  and data["workload_namespace"] == scope["project"] + "-" + config["namespace_suffix"]
                  and data["workload_namespace"] != data["argo_namespace"])
            for key in ("workload_namespace", "argo_namespace", "application_name"):
                check(re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", data[key]))
            if current:
                check(data["cluster_url"] == _eks_destination(scope) and data["argo_namespace"] == ARGO_CONTROL_NAMESPACE)
            for key in (("repository_url",) if current else ("repository_url", "cluster_url")):
                check(re.fullmatch(r"https://[a-z0-9.-]+(?::[0-9]+)?(?:/[A-Za-z0-9._~-]+)*/?", data[key])
                      and not {"..", "."}.intersection(data[key].split("/")))
        else:
            nullable = {"rendered_inventory_sha256", "generated_inventory_sha256", "route_context_sha256",
                        "route_contract_sha256"}
            exact(data, fields | nullable | {"image_ref", "lock_raw_sha256", "lock_object_sha256",
                  "proposed_lock_object_sha256", "chain_sha256", "database", "settings_sha256",
                  "build_source_commit", "signature_identity", "artifact_digest"})
            check(type(data["database"]) is bool and (not data["database"] or app == "sample-api"))
            if op in _CHANGES:
                nullable.add("settings_sha256")
            else:
                check(data["proposed_lock_object_sha256"] is None)
                nullable.add("proposed_lock_object_sha256")
            if op == "apm-render":
                nullable.remove("route_context_sha256")
            rendered, generated = data["rendered_inventory_sha256"], data["generated_inventory_sha256"]
            check((generated is not None) == (rendered is not None and data["gitops"] == "flux_cd"))
            check(data["artifact_digest"] == data["image_ref"].split("@")[-1])
            if scope["environment"] == "dev":
                _hex(data["build_source_commit"], 40)
                check(_SIGNATURE.fullmatch(data["signature_identity"]))
            else:
                check(data["build_source_commit"] is None and data["signature_identity"] is None)
        if "image_ref" in data:
            assert_application_reference(data["image_ref"], reference=reference, expected_scope=scope,
                                         purpose=purpose, artifactory_host=host)
    for key, value in data.items():
        if key.endswith("_sha256") and (value is not None or key not in nullable):
            _hex(value)


def _blocked():
    return dict(status="BLOCKED", activation_permitted=False, reason="OPERATION_OBSERVATION_REQUIRED")


_OBSERVATION_FIELDS = frozenset((
    "context_bytes", "context_digest", "envelopes", "producer_snapshot_bytes",
    "consumer_commit", "consumer_tree", "operation_approval_ref", "operation_evidence_refs", "observed_inputs",
))
_PROFILE_FIELDS = frozenset(("profile_bytes", "profile_approval_ref", "profile_evidence_refs"))
_ROOT_CAPABILITIES = MappingProxyType({
    "registry": "core", "platform-addons": "core", "observability": "automated_operations",
    "data-warehouse": "data_platform",
})


def _profile_required():
    return dict(status="BLOCKED", activation_permitted=False, reason="SELECTION_PROFILE_OBSERVATION_REQUIRED")


def _profile_refs(obs):
    base = _OBSERVATION_FIELDS | _PROFILE_FIELDS
    check(type(obs) is dict and type(obs["profile_bytes"]) is bytes)
    profile = _binder()._strict(obs["profile_bytes"], 131072)
    check(type(profile["schema_version"]) is int and profile["schema_version"] in (1, 2))
    if profile["schema_version"] == 2:
        base |= {"notification_inventory_bytes", "notification_inventory_raw_sha256"}
    check(type(obs) is dict and base <= obs.keys() and obs.keys() - base in (
        set(), {"dependency_bundle"}, {"build_security_observation"},
        {"dependency_bundle", "bootstrap_security_observation"},
        {"dependency_bundle", "security_observation", "artifact_observation"}))
    raw, approval, evidence = obs["profile_bytes"], obs["profile_approval_ref"], obs["profile_evidence_refs"]
    check(type(raw) is bytes and 0 < len(raw) <= MAX_JSON and type(evidence) is list and 1 <= len(evidence) <= 128)
    refs = [approval, *evidence]
    check(all(type(r) is str and 0 < len(r) <= 128 and r.isprintable() for r in refs)
          and len(set(refs)) == len(refs))
    return set(refs)


def _profile_scope(profile, edges, operation, engine):
    phases = set(profile["selected_phases"])
    check("technology-selection:resolved" in phases and "technology-selection" in profile["roots_selected"])
    for edge in edges:
        phase = _PHASES[edge]
        root = phase.split(":")[0]
        row = profile["edges"][edge]
        check(root in profile["roots_selected"] and phase in phases
              and row["status"] == "REQUIRED_SELECTED" and row["predicate_status"] == "TRUE")
        if root in _ROOT_CAPABILITIES:
            check(profile["capabilities"][_ROOT_CAPABILITIES[root]] is True)
    if operation == "flux-tenancy":
        check("platform-addons:protected-bootstrap" in phases)
    if operation in _RENDER:
        check("platform-addons:workloads" in phases)
        argo = profile["edges"]["E060"]
        if operation == "argo-render":
            check("platform-addons:argo-ready" in phases and argo["status"] == "REQUIRED_SELECTED"
                  and argo["predicate_status"] == "TRUE")
        if engine == "flux_cd":
            check(argo["status"] == "NOT_SELECTED" and argo["predicate_status"] == "FALSE")


def _fresh(binder, record, now):
    start, end = (binder.instant(record[k]) for k in ("checked_at", "valid_until"))
    check(start <= now < end and now - start <= timedelta(minutes=30))


def _registry_generation(context, generation, lane, purpose, build):
    root = "registry" if lane == "amazon_ecr" else "artifactory"
    selector = ("artifact_reference_candidate.application_repositories." + purpose
                if root == "registry" else "artifactory_repositories_candidate.candidate.local")
    fields = ("repository_output_selector builder_output_selector repository_snapshot_sha256 builder_snapshot_sha256"
              if build else "output_selector snapshot_raw_sha256")
    exact(generation, ("root source_commit source_tree state_identity " + fields).split())
    commit = generation["source_commit"]
    check(generation["root"] == root and commit in context["reviewed_commits"]
          and context["reviewed_commit_trees"][commit] == generation["source_tree"]
          and generation["state_identity"]["backend_kind"] == "LOCAL"
          and digest(generation["state_identity"]) == digest(context["state_registry"][root]))
    if build:
        check(generation["repository_output_selector"] == selector
              and generation["builder_output_selector"] == ("delivery" if root == "registry"
                                                            else "artifactory_oidc_candidate.candidate")
              and generation["repository_snapshot_sha256"] != generation["builder_snapshot_sha256"])
    else:
        check(generation["output_selector"] == selector)
    return root


def _build_security(binder, doc, context, inputs, now, documents):
    exact(doc, ("schema_version kind scope app purpose lane repository consumer_commit consumer_tree "
                "selection_payload_sha256 profile_binding_sha256 producer repository_readback builder_readback "
                "runner_readback approval_binding").split())
    check(doc["kind"] == "registry-build-observation-v1" and doc["repository"] == inputs["repository"])
    review, runner = doc["approval_binding"], doc["runner_readback"]
    exact(review, "owner_identity_sha256 review_sha256 checked_at valid_until".split())
    _fresh(binder, review, now)
    exact(runner, ("repository_full_name repository_id environment ref workflow_ref workflow_sha256 "
                   "environment_protection_sha256 checkout_commit checkout_tree transport_readback_sha256").split())
    repo = runner["repository_full_name"]
    workflow = repo + "/.github/workflows/image-supply-chain.yml@refs/heads/main"
    check(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo)
          and type(runner["repository_id"]) is str and re.fullmatch("[1-9][0-9]*", runner["repository_id"])
          and runner["environment"] == "image-publish"
          and runner["ref"] == "refs/heads/main" and runner["workflow_ref"] == workflow
          and runner["checkout_commit"] == inputs["build_commit"] and runner["checkout_tree"] == inputs["build_tree"])
    sub = "repo:" + repo + ":environment:image-publish"
    issuer = "token.actions.githubusercontent.com"
    scope, purpose = doc["scope"], doc["purpose"]
    prefix = scope["project"] + "-dev"
    r, b, g = doc["repository_readback"], doc["builder_readback"], doc["producer"]
    root = _registry_generation(context, g, doc["lane"], purpose, True)
    source = documents[g["repository_snapshot_sha256"]]
    builder = documents[g["builder_snapshot_sha256"]]
    if root == "registry":
        exact(r, ("repository_arn repository_url repository_name registry_id selected_application_repositories "
                  "locked_repository_arns repository_policy_sha256 encryption_readback_sha256 tag_mutability_readback_sha256").split())
        exact(b, ("role_arn role_id provider_arn provider_url client_ids max_session_duration trust_policy_sha256 "
                  "inline_policy_sha256 attached_policies_sha256 permissions_boundary_sha256 session_restrictions_sha256 "
                  "effective_permissions_sha256").split())
        account, region = scope["account_id"], scope["region"]
        iam = "arn:aws:iam::" + account + ":"
        repos = r["selected_application_repositories"]
        check(source["scope"] == scope and purpose in repos and set(repos) <= {"dbt", "synthetic-app"}
              and set(repos) == set(builder["app_release_purposes"]) and repos == {p: source["application_repositories"][p] for p in repos}
              and r["locked_repository_arns"] == sorted(v["repository_arn"] for v in source["locked_repositories"].values()))
        arns = []
        for key, item in sorted(repos.items()):
            name = prefix + "-ecr-" + key
            arn = f"arn:aws:ecr:{region}:{account}:repository/{name}"
            check(item == dict(repository_arn=arn, repository_url=f"{account}.dkr.ecr.{region}.amazonaws.com/{name}"))
            arns.append(arn)
        check(not set(arns).intersection(r["locked_repository_arns"]) and r["registry_id"] == account
              and r["repository_url"] == doc["repository"] == repos[purpose]["repository_url"]
              and r["repository_name"] == prefix + "-ecr-" + purpose
              and r["repository_arn"] == repos[purpose]["repository_arn"])
        check(b["role_arn"] == builder["github_publish_role_arn"] == iam + "role/" + prefix + "-role-github-publish"
              and re.fullmatch(r"AROA[A-Z0-9]{17}", b["role_id"])
              and b["provider_arn"] == builder["github_oidc_provider_arn"] == iam + "oidc-provider/" + issuer
              and b["provider_url"] == "https://" + issuer and b["client_ids"] == ["sts.amazonaws.com"]
              and b["max_session_duration"] == 3600)
        trust = dict(Sid="GitHubActionsExactSubjects", Effect="Allow", Principal={"Federated": b["provider_arn"]},
                     Action="sts:AssumeRoleWithWebIdentity", Condition={"StringEquals": {
                         issuer + ":aud": "sts.amazonaws.com", issuer + ":sub": [sub]}})
        check(documents[b["trust_policy_sha256"]] == dict(Version="2012-10-17", Statement=[trust]))
        grants = [
            ("RegistryLogin", ["ecr:GetAuthorizationToken"], ["*"]),
            ("PushToListedRepositories", ["ecr:" + k for k in (
                "BatchCheckLayerAvailability", "InitiateLayerUpload", "UploadLayerPart", "CompleteLayerUpload",
                "PutImage", "BatchGetImage", "DescribeImages", "GetDownloadUrlForLayer")], sorted(arns)),
            ("StartThisDeployProjectOnly", ["codebuild:BatchGetBuilds"],
             [f"arn:aws:codebuild:{region}:{account}:project/{prefix}-codebuild-deploy"]),
            ("ReadThisDeployLogs", ["logs:GetLogEvents", "logs:FilterLogEvents"],
             [f"arn:aws:logs:{region}:{account}:log-group:/aws/codebuild/{prefix}-codebuild-deploy:*"])]
        policy = dict(Version="2012-10-17", Statement=[
            dict(Sid=s, Effect="Allow", Action=a, Resource=v) for s, a, v in grants])
        check(documents[b["inline_policy_sha256"]] == policy and documents[b["attached_policies_sha256"]] == [])
    else:
        exact(r, "host local_key mirror_key application_repository repository_config_sha256 repository_permissions_sha256".split())
        exact(b, ("provider_name issuer_url provider_type organization audience permissive_configuration mapping_name "
                  "claims group_name group_auto_join group_admin_privileges permission_targets token_audience "
                  "token_lifetime_seconds provider_readback_sha256 mapping_readback_sha256 group_readback_sha256 "
                  "permission_readback_sha256 effective_permissions_sha256").split())
        check(r["host"] == inputs["artifactory_host"] and r["application_repository"] == inputs["repository"]
              and r["local_key"] == source["local"] == prefix + "-docker-local" and r["mirror_key"] != r["local_key"])
        check(b["provider_name"] == builder["github"]["provider_name"] == prefix + "-github"
              and b["issuer_url"] == "https://" + issuer and b["provider_type"] == "GitHub"
              and b["organization"] == repo.split("/")[0] and b["permissive_configuration"] is False
              and b["audience"] == builder["github"]["audience"] == "jfrog-" + prefix
              and b["mapping_name"] == builder["identity_mappings"]["publish"] == prefix + "-publish"
              and b["claims"] == dict(sub=sub, workflow_ref=workflow)
              and b["group_name"] == builder["groups"]["publish"] == prefix + "-ci-publish"
              and b["group_auto_join"] is False and b["group_admin_privileges"] is False
              and b["permission_targets"] == {r["local_key"]: dict(include=["**"], actions=["READ", "WRITE", "ANNOTATE"])}
              and b["token_audience"] == "jfrt@*" and type(b["token_lifetime_seconds"]) is int
              and 300 <= b["token_lifetime_seconds"] <= 3600)
    return dict(repository_generation_sha256=digest(g))


def _artifact_security(binder, doc, context, inputs, now, bundle, security, documents, repository):
    exact(doc, ("schema_version kind scope app purpose lane operation consumer_commit consumer_tree "
                "selection_payload_sha256 profile_binding_sha256 bundle_sha256 security_observation_sha256 repository "
                "repository_generation image_ref artifact_digest manifest_document source_provenance_document "
                "signature_document attestation_documents artifact_owner_document checked_at valid_until").split())
    _fresh(binder, doc, now)
    check(doc["kind"] == "application-artifact-observation-v1"
          and doc["security_observation_sha256"] == security["security_observation_sha256"])
    side = {"promotion-source": "source_ref", "promotion-target": "target_ref"}.get(doc["operation"], "image_ref")
    image, artifact = inputs[side], doc["artifact_digest"]
    check(doc["repository"] == repository and image == doc["image_ref"] == repository + "@" + artifact
          and re.fullmatch("sha256:[0-9a-f]{64}", artifact))
    generation = doc["repository_generation"]
    root = _registry_generation(context, generation, doc["lane"], doc["purpose"], False)
    snapshot = documents[generation["snapshot_raw_sha256"]]
    edge = bundle["edges"]["E056" if root == "registry" else "E135"]
    check(edge["status"] == "READY_OFFLINE" and edge["producer"]["root"] == root
          and all(digest(edge[k]) == digest(generation[k]) for k in ("source_commit", "source_tree", "state_identity"))
          and generation["state_identity"]["scope"] == doc["scope"])
    if root == "registry":
        check(snapshot["repository_url"] == repository and "E135" not in bundle["comparisons"])
    else:
        check(bundle["comparisons"]["E135"]["repository"] == repository and snapshot["local"] == repository.split("/")[1])
    manifest, provenance, signature = (doc[k + "_document"] for k in ("manifest", "source_provenance", "signature"))
    exact(manifest, "repository image_ref manifest_digest media_type manifest_raw_sha256".split())
    check(manifest["image_ref"] == image and manifest["repository"] == repository
          and manifest["manifest_digest"] == artifact == "sha256:" + manifest["manifest_raw_sha256"]
          and documents[manifest["manifest_raw_sha256"]]["mediaType"] == manifest["media_type"])
    image_manifest = documents[manifest["manifest_raw_sha256"]]
    check(type(image_manifest["schemaVersion"]) is int and image_manifest["schemaVersion"] == 2)
    is_image_manifest = manifest["media_type"] in ("application/vnd.oci.image.manifest.v1+json",
                                                   "application/vnd.docker.distribution.manifest.v2+json")
    if is_image_manifest:
        check(type(image_manifest["layers"]) is list)
        descriptors = [image_manifest["config"], *image_manifest["layers"]]
    else:
        check(manifest["media_type"] in ("application/vnd.oci.image.index.v1+json",
                                         "application/vnd.docker.distribution.manifest.list.v2+json"))
        descriptors = image_manifest["manifests"]
    check(type(descriptors) is list and descriptors)
    for descriptor in descriptors:
        check(type(descriptor) is dict and type(descriptor["size"]) is int and descriptor["size"] >= 0
              and type(descriptor["digest"]) is str
              and re.fullmatch("sha256:[0-9a-f]{64}", descriptor["digest"])
              and type(descriptor["mediaType"]) is str
              and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9!#$&^_.+-]*/[A-Za-z0-9][A-Za-z0-9!#$&^_.+-]*",
                               descriptor["mediaType"]))
    if not is_image_manifest:
        check(len({_canonical(item) for item in descriptors}) == len(descriptors))
    exact(provenance, "repository_full_name build_commit build_tree artifact_digest build_identity_sha256 source_receipt_sha256".split())
    check(provenance["artifact_digest"] == artifact and provenance["build_commit"] in context["reviewed_commits"]
          and context["reviewed_commit_trees"][provenance["build_commit"]] == provenance["build_tree"])
    for field in ("build_commit", "build_tree", "build_source_commit"):
        if field in inputs:
            check(inputs[field] == provenance[field.replace("_source", "")])
    exact(signature, "artifact_digest issuer certificate_identity verification_receipt_sha256 verified_at".split())
    identity = "https://github.com/" + provenance["repository_full_name"] + "/.github/workflows/image-supply-chain.yml@refs/heads/main"
    check(signature["artifact_digest"] == artifact and _SIGNATURE.fullmatch(identity)
          and signature["issuer"] == inputs.get("issuer", "https://token.actions.githubusercontent.com")
          == "https://token.actions.githubusercontent.com"
          and signature["certificate_identity"] == inputs.get("signature_identity", identity) == identity
          and binder.instant(doc["checked_at"]) <= binder.instant(signature["verified_at"]) <= now)
    attestations = doc["attestation_documents"]
    exact(attestations, ("cyclonedx", "vuln"))
    receipts = set()
    for key, entry in [("signature", signature), *attestations.items()]:
        if key != "signature":
            exact(entry, ("artifact_digest", "predicate_type", "verification_receipt_sha256"))
            check(entry["artifact_digest"] == artifact and entry["predicate_type"] == key)
        receipt = entry["verification_receipt_sha256"]
        check(receipt not in receipts)
        receipts.add(receipt)
        check(documents[receipt] == dict(artifact_digest=artifact, repository=repository, predicate_type=key,
                                         issuer=signature["issuer"], certificate_identity=identity))
    owner = doc["artifact_owner_document"]
    exact(owner, ("repository", "artifact_digest", "owner_review_sha256"))
    check(owner["repository"] == repository and owner["artifact_digest"] == artifact)
    return dict(repository_generation_sha256=digest(generation))


def _bootstrap_security(binder, doc, inputs, now, bundle, raw):
    exact(doc, ("schema_version kind scope consumer_commit consumer_tree selection_payload_sha256 profile_binding_sha256 "
                "bundle_sha256 parameters_sha256 contract_sha256 inventory_sha256 boundary_sha256 cluster_identity_document "
                "locked_mirror_document namespace_inventory_document rbac_inventory_document policy_inventory_document "
                "protected_bootstrap_document ownership_document checked_at valid_until").split())
    _fresh(binder, doc, now)
    check(doc["kind"] == "flux-bootstrap-security-observation-v1" and "E135" not in bundle["comparisons"])
    for k in ("parameters_sha256", "contract_sha256", "inventory_sha256", "boundary_sha256"):
        check(doc[k] == inputs[k])
    cluster = doc["cluster_identity_document"]
    exact(cluster, "cluster_arn cluster_uid issuer api_endpoint_identity_sha256 owner_review_sha256".split())
    platform = _bound_payload(binder, raw, bundle, "E055")
    bootstrap = _bound_payload(binder, raw, bundle, "E057")
    scope = doc["scope"]
    prefix = "arn:aws:iam::" + scope["account_id"] + ":oidc-provider/"
    provider = platform["oidc_provider_arn"]
    check(cluster["cluster_arn"] == platform["cluster_arn"] == bootstrap["cluster_arn"] == _eks_destination(scope)
          and platform["cluster_name"] == "{project}-{environment}-eks".format(**scope)
          and re.fullmatch(re.escape(prefix) + r"oidc\.eks\.ca-central-1\.amazonaws\.com/id/[A-Za-z0-9]+", provider)
          and cluster["issuer"] == "https://" + provider[len(prefix):]
          and _trimmed(cluster["cluster_uid"]))
    _hex(cluster["api_endpoint_identity_sha256"])
    _hex(cluster["owner_review_sha256"])
    check(bundle["edges"]["E057"]["status"] == "READY_OFFLINE"
          and digest(doc["locked_mirror_document"]) == bundle["edges"]["E056"]["payload_sha256"])
    owned = {}
    # C05-S (DUET-11B-222): every GVK comes from FLUX_BOOTSTRAP_GVK. A cluster-scoped GVK takes a
    # null namespace only; a namespaced GVK takes a non-empty name without surrounding whitespace.
    # 11B C05-S | Phase 04: confirm the observer serializes gvk as "<apiVersion>/<kind>".
    for key in ("namespace_inventory", "rbac_inventory", "policy_inventory", "protected_bootstrap"):
        inventory = doc[key + "_document"]
        check(type(inventory) is list and 0 < len(inventory) <= 1024)
        for item in inventory:
            exact(item, "gvk namespace name owner uid spec_sha256".split())
            check(all(_trimmed(item[k]) for k in ("gvk", "name", "owner", "uid")))
            scope_kind = FLUX_BOOTSTRAP_GVK.get(item["gvk"])
            check(scope_kind in ("cluster", "namespaced"))
            namespace = item["namespace"]
            check(namespace is None if scope_kind == "cluster" else _trimmed(namespace))
            _hex(item["spec_sha256"])
            identity = digest([item[k] for k in ("gvk", "namespace", "name")])
            check(identity not in owned)
            owned[identity] = item
    check(digest(owned) == digest(doc["ownership_document"]))
    # DUET-11B-223: the observed (gvk, namespace, name, owner) set equals, in both directions, the
    # expected set that render_flux_tenancy.py built from the committed templates and contract.
    observed = [[item[k] for k in ("gvk", "namespace", "name", "owner")] for item in owned.values()]
    check(ownership_sha256(observed) == inputs["expected_ownership_sha256"], "BOOTSTRAP_OWNERSHIP_MISMATCH")


def _require_documents(binder, item, anchored):
    """Every hash in a readback names a document that was delivered with it. A repository without a policy has one
    too: the answer of the service that says so."""
    if type(item) is list:
        for child in item:
            _require_documents(binder, child, anchored)
    if type(item) is dict:
        for name, value in item.items():
            # A role without a permissions boundary (the default of delivery_pipeline) has no document for it.
            if name == "permissions_boundary_sha256" and value is None:
                continue
            if name.endswith("_sha256"):
                check(binder._sec_hash(value) in anchored)
            else:
                _require_documents(binder, value, anchored)


def _proof(binder, context, obs, subject, bundle, reference, inputs, now, documents, reserved):
    # Raw evidence comes from the independent reader, never a path, flag or
    # environment variable. This comparison does not issue verifier receipts.
    build, bootstrap = subject["operation"] == "image-build", subject["operation"] == "flux-tenancy"
    key = "build_security" if build else "bootstrap_security" if bootstrap else "artifact"
    envelope = obs[key + "_observation"]
    exact(envelope, ("observation_bytes", "observation_sha256", "approval_ref", "evidence_refs"))
    raw, refs = envelope["observation_bytes"], envelope["evidence_refs"]
    check(type(raw) is bytes and 0 < len(raw) <= 4_000_000 and sha(raw) == envelope["observation_sha256"]
          and type(refs) is list and refs == sorted(refs) and type(documents) is dict)
    doc = binder._strict(raw, 4_000_000)
    check(type(doc["schema_version"]) is int and doc["schema_version"] == 1)
    for field in ("scope", "consumer_commit", "consumer_tree", "selection_payload_sha256", "profile_binding_sha256"):
        check(doc[field] == subject[field])
    if not bootstrap:
        check(doc["app"] == subject["app"] and doc["purpose"] == subject["purpose"]
              and doc["lane"] == reference["selection"]["or"]["artifact_registry"])
    if bundle is not None:
        check(bundle["edges"]["E056"]["status"] == "READY_OFFLINE" and doc["bundle_sha256"] == bundle["bundle_sha256"])
        reserved.update(bundle["reserved_refs"])
    covered = {sha(raw)}
    security_blockers = set()
    if not build and not bootstrap:
        request = obs["security_observation"]
        exact(request, "security_observation_bytes security_observation_sha256 approval_ref evidence_refs".split())
        security_refs = binder._storage_refs(request)
        check(reserved.isdisjoint(security_refs) and doc["operation"] == subject["operation"])
        reserved.update(security_refs)
        dependency = obs["dependency_bundle"]
        security = binder.bind_security_runtime(expected_scope=subject["scope"], now=now, **dependency, **request)
        body = binder._strict(request["security_observation_bytes"], 4_000_000)
        purposes = sorted(body["identity_readbacks"].keys() | body["credential_readbacks"].keys())
        check(security["status"] == "SECURITY_BOUND_OFFLINE" and security["activation_permitted"] is False
              and security["purpose_ids"] == purposes and set(security["reserved_refs"]) == security_refs
              and security["security_observation_sha256"] == binder.digest(body)
              and all(security[k] == bundle[k] for k in ("scope", "consumer_commit", "consumer_tree",
                      "bundle_sha256", "selection_payload_sha256", "profile_binding_sha256")))
        subject.update(security_observation_raw_sha256=request["security_observation_sha256"],
                       security_observation_sha256=security["security_observation_sha256"], security_purpose_ids=purposes)
        covered.add(security["security_observation_sha256"])
        security_blockers.update(security["blockers"])
    check(reserved.isdisjoint(binder._storage_refs(envelope)))
    subject["kind"] = ("selection-build-security-offline-v1" if build else
                       "selection-bootstrap-security-offline-v1" if bootstrap else "selection-operation-offline-v4")
    subject[key + "_observation_raw_sha256"] = sha(raw)
    subject[key + "_observation_sha256"] = binder.digest(doc)
    approval = context["approvals"][envelope["approval_ref"]]
    check(approval["status"] == "APPROVED")
    records = {ref: context["evidence_catalog"][ref] for ref in refs}
    check(set(documents) == set(records) and all(type(v) is bytes and 0 < len(v) <= 4_000_000 for v in documents.values())
          and sum(map(len, documents.values())) <= 16_000_000)
    anchored = {}
    for ref, record in records.items():
        data = documents[ref]
        check(record["class"] == "OFFLINE" and record["status"] == "VERIFIED"
              and sha(data) == record["sha256"] and sha(data) not in anchored)
        anchored[sha(data)] = data
    check(anchored.pop(sha(raw)) == raw)

    for name, value in doc.items():
        if name.endswith(("_readback", "_document", "_documents", "_binding")) or name in ("producer", "repository_generation"):
            _require_documents(binder, value, anchored)
    parsed = {k: binder._strict(v, 4_000_000) for k, v in anchored.items()
              if v.lstrip().startswith((b"{", b"["))}
    if build:
        subject.update(_build_security(binder, doc, context, inputs, now, parsed))
    elif bootstrap:
        _bootstrap_security(binder, doc, inputs, now, bundle, obs["dependency_bundle"]["observation"])
    else:
        repository = application_repository(reference=reference, expected_scope=subject["scope"],
                                            purpose=subject["purpose"], artifactory_host=inputs["artifactory_host"])
        check(doc["operation"] == subject["operation"])
        subject.update(_artifact_security(binder, doc, context, inputs, now, bundle, security, parsed, repository))
    proof_subject = dict(subject, kind=doc["kind"], observation_sha256=binder.digest(doc))
    for record in [approval, *records.values()]:
        check(record["scope"] == subject["scope"] and binder.instant(record["expires_at"]) > now
              and binder.digest(record["subject"]) == binder.digest(proof_subject))
    covered.add(binder.digest(doc))
    return covered, security_blockers


def _current_phases(binder, obs, profile, operation, selection, inputs, phases):
    compiled, _ = binder._anchored(obs["context_bytes"], obs["context_digest"])
    edges = compiled[0]
    phases.add("platform-addons:selection-bound")
    if operation != "flux-tenancy":
        phases.add("registry:selection-bound")
        if selection["or"]["artifact_registry"] == "jfrog_artifactory":
            phases.add("artifactory:selection-bound")
    if operation in _RENDER or operation == "flux-tenancy":
        phases.add("platform-addons:protected-bootstrap")
    if operation in _RENDER:
        phases.add("observability:selection-bound" if "E100" in obs["envelopes"] else "data-warehouse:selection-bound")
        if inputs.get("database") is True:
            phases.add("database:selection-bound")
        if "platform-addons:vault-bound" in phases:
            phases.add("vault-config:configured")
    if "security_observation" in obs:
        # Derive candidate phases only. bind_security_runtime must independently
        # bind the same bytes, credential inventory and route to this bundle.
        security = binder._strict(obs["security_observation"]["security_observation_bytes"], 4_000_000)
        credentials = security["credential_readbacks"]
        registry = binder._strict(credentials["registry"]["source"]["raw"].encode("utf-8"), 4_000_000)
        routes = registry["details"]["route_context"]
        if credentials.keys() - {"registry"}:
            phases.update(("observability:selection-bound", "security-baseline:selection-bound"))
        if selection["or"]["secrets_management"] == "hashicorp_vault":
            phases.update(("platform-addons:vault-bound", "vault-config:configured"))
        event_phases = {"observability:pagerduty-destination-bound", "observability:egress-bound"}
        if selection["and"]["pagerduty"] is True and not routes.get("pagerduty_alertmanager"):
            phases.update(event_phases | {"observability:selection-bound"})
        else:
            phases.difference_update(event_phases)
    order = profile["selected_phases"]
    while True:
        before = set(phases)
        for eid, edge in edges.items():
            if edge["consumer"] not in before or profile["edges"][eid]["status"] == "NOT_SELECTED":
                continue
            producer = edge["producer"]
            check(order.index(producer) < order.index(edge["consumer"]))
            if producer.split(":")[0] == edge["consumer"].split(":")[0]:
                phases.add(producer)
            for companion in binder._source_companions(eid, profile):
                other = edges[companion]["consumer"]
                if other.split(":")[0] == edge["consumer"].split(":")[0]:
                    phases.add(other)
        if before == phases:
            break
    binder._bundle_phases(edges, phases, profile, selection)


def _operation_bundle(binder, obs, scope, reference, profile, operation, app, purpose, inputs, now, reserved):
    check(operation not in ("image-static", "image-build") and scope["environment"] == "dev")
    request = obs["dependency_bundle"]
    exact(request, {"root_phases", "observation"})
    raw = request["observation"]
    check(all(raw[k] == obs[k] for k in ("context_bytes", "context_digest", "consumer_commit", "consumer_tree")))
    selection = reference["selection"]
    choices = selection["or"]
    phases = {"platform-addons:prerequisites"}
    if operation != "flux-tenancy" and choices["artifact_registry"] == "jfrog_artifactory":
        phases.add("platform-addons:jfrog-app-bound")
    if operation in _RENDER:
        phases.add("platform-addons:workloads")
        if choices["gitops"] == "eks_argocd_capability":
            phases.add("platform-addons:argo-ready")
        if choices["secrets_management"] == "hashicorp_vault":
            phases.add("platform-addons:vault-bound")
        if inputs.get("database") is True:
            phases.update(("database:resource", "database:compute-bound"))
        if app == "sample-api":
            logs = choices["log_analytics"]
            if logs in ("splunk", "amazon_opensearch"):
                phases.add("observability:log-failure-bound")
            if logs == "splunk":
                phases.add("observability:splunk-destination-bound")
            if selection["and"]["pagerduty"] is True:
                phases.update(("observability:pagerduty-destination-bound", "observability:egress-bound"))
            phases.update(set(profile["selected_phases"]) & {
                "observability:splunk-destination-bound", "observability:log-failure-bound",
                "observability:pagerduty-destination-bound", "observability:egress-bound"})
    if "security_observation" in obs or "bootstrap_security_observation" in obs:
        _current_phases(binder, obs, profile, operation, selection, inputs, phases)
    check(phases <= set(profile["selected_phases"]))
    expected = {r: [p for p in profile["selected_phases"] if p in phases and p.startswith(r + ":")]
                for r in {p.split(":")[0] for p in phases}}
    check(digest(request["root_phases"]) == digest(expected))
    bundle = binder.bind_handoff_bundle(expected_scope=scope, root_phases=expected, observation=raw, now=now)
    check(bundle["status"] == "BUNDLE_BOUND_OFFLINE" and bundle["activation_permitted"] is False
          and all(bundle[k] == profile[k] for k in ("profile_sha256", "profile_binding_sha256",
                  "selection_payload_sha256", "consumer_commit", "consumer_tree"))
          and reserved.isdisjoint(bundle["reserved_refs"]))
    if "platform-addons:jfrog-app-bound" in phases:
        check(bundle["edges"]["E056"]["status"] == "READY_OFFLINE")
        host = inputs["artifactory_host"]
        repo = application_repository(reference=reference, expected_scope=scope, purpose=purpose, artifactory_host=host)
        image_key = {"promotion-source": "source_ref", "promotion-target": "target_ref"}.get(operation, "image_ref")
        image = inputs[image_key]
        check(bundle["comparisons"]["E135"] == dict(artifactory_host=host, purpose=purpose,
                                                       repository=repo, image_ref=image))
        if operation == "promotion-source":
            check(image == repo + "@" + inputs["artifact_digest"])
    if operation == "argo-render" and "artifact_observation" in obs:
        platform, bootstrap, policy, ready, argo = [
            _bound_payload(binder, raw, bundle, edge) for edge in ("E055", "E057", "E058", "E059", "E060")]
        arn = _eks_destination(scope)
        check(platform["cluster_arn"] == bootstrap["cluster_arn"] == inputs["cluster_url"] == arn
              and platform["cluster_name"] == "{project}-{environment}-eks".format(**scope)
              and ready["state"] == "READY" and policy["admission_policies"] and policy["bindings"]
              and policy["evidence_refs"] and argo["evidence_refs"]
              and argo["namespace"] == inputs["argo_namespace"]
              and "workloads" in argo["projects"] and len(argo["projects"]) == len(set(argo["projects"])))
        check(all(len(policy[k]) == len(set(policy[k])) for k in ("admission_policies", "bindings")))
        _hex(policy["rbac_sha256"])
        # E060 v2 (DUET-11B-224): the payload names the ARGOCD capability, its generation and an
        # independent reader that the trusted context lists as an active argo-capability-readback.
        check(argo["capability_type"] == "ARGOCD"
              and type(argo["capability_generation"]) is int and argo["capability_generation"] >= 1)
        # 11B E060 | Phase 04: confirm the ARN capability-type segment for ARGOCD.
        check(re.fullmatch(re.escape(arn.replace(":cluster/", ":capability/"))
              + r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/[a-fA-F0-9]{8}-(?:[a-fA-F0-9]{4}-){3}[a-fA-F0-9]{12}",
              argo["capability_arn"]))
        _, context = binder._anchored(obs["context_bytes"], obs["context_digest"])
        readers = context.get("independent_readers")
        check(type(readers) is dict)
        reader = readers.get(argo["reader_id"])
        check(type(reader) is dict and reader["reader_id"] == argo["reader_id"]
              and reader["kind"] == "argo-capability-readback" and reader["status"] == "ACTIVE"
              and reader["producer_id"] != reader["reader_id"]
              and reader["generation"] == argo["capability_generation"]
              and binder.instant(reader["not_before"]) <= now < binder.instant(reader["expires_at"]))
    return bundle


def _compare(reference, scope, operation, app, purpose, inputs, obs, now, edges, projection, evidence_documents):
    profile_refs = _profile_refs(obs)
    check(isinstance(now, datetime) and now.utcoffset() is not None)
    raw, anchor = obs["context_bytes"], obs["context_digest"]
    _hex(anchor)
    check(type(raw) is bytes and len(raw) <= 4_000_000 and sha(raw) == anchor)
    snapshot, envelopes = obs["producer_snapshot_bytes"], obs["envelopes"]
    check(type(snapshot) is bytes and len(snapshot) <= MAX_JSON)
    exact(envelopes, edges)
    commit, tree = obs["consumer_commit"], obs["consumer_tree"]
    _hex(commit, 40)
    _hex(tree, 40)
    approval, evidence = obs["operation_approval_ref"], obs["operation_evidence_refs"]
    check(type(evidence) is list and 0 < len(evidence) <= 128
          and all(type(ref) is str and 0 < len(ref) <= 128 and ref.isprintable() for ref in [approval, *evidence])
          and len(set(evidence)) == len(evidence))
    check(profile_refs.isdisjoint([approval, *evidence]))
    binder = _binder()
    _, context = binder._anchored(raw, anchor)
    retrieved = binder.instant(context["retrieved_at"])
    check(retrieved <= binder.instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30))
    check(commit in context["reviewed_commits"] and context["reviewed_commit_trees"][commit] == tree)
    payload = binder.digest(reference)
    generation = None
    for edge in edges:
        envelope = envelopes[edge]
        check(type(envelope) is bytes and len(envelope) <= 4_000_000)
        result = binder.bind_edge(edge, envelope, consumer_phase=_PHASES[edge], expected_scope=scope,
                                  context_bytes=raw, context_digest=anchor, predicate_value=None,
                                  now=now, producer_snapshot_bytes=snapshot)
        if result["status"] == "BLOCKED":
            return _blocked()
        check(result["status"] == "READY_OFFLINE" and result["activation_permitted"] is False
              and result["edge"] == edge and _canonical(result["payload"]) == _canonical(reference)
              and result["payload_sha256"] == payload)
        parsed = binder._strict(envelope, 4_000_000)
        check(profile_refs.isdisjoint([parsed["approval_ref"], *parsed["evidence_refs"]]))
        check(parsed["approval_ref"] != approval and set(evidence).isdisjoint(parsed["evidence_refs"]))
        current = dict(producer_commit=result["source_commit"], producer_tree=result["source_tree"],
                       state_identity=result["state_identity"])
        if generation is None:
            generation = current
        check(_canonical(generation) == _canonical(current))
    actual = obs["observed_inputs"]
    _validate_inputs(actual, reference, scope, operation, app, purpose,
                     current=not _historical_argo(operation, obs, evidence_documents))
    check(actual == inputs and binder.digest(actual) == binder.digest(inputs))
    if operation in _IMAGES:
        check((inputs["build_commit"], inputs["build_tree"]) == (commit, tree))
    if operation == "argo-render":
        check(inputs["revision"] == commit)
    # Rebind raw evidence for the first edge. All operation edges above must
    # independently agree on the same selection and producer generation.
    first = edges[0]
    profile = binder.bind_selection_profile(
        expected_scope=scope, edge_id=first, envelope_bytes=envelopes[first],
        producer_snapshot_bytes=snapshot, context_bytes=raw, context_digest=anchor,
        profile_bytes=obs["profile_bytes"], profile_approval_ref=obs["profile_approval_ref"],
        profile_evidence_refs=obs["profile_evidence_refs"], consumer_commit=commit, consumer_tree=tree, now=now,
        **{k: obs[k] for k in ("notification_inventory_bytes", "notification_inventory_raw_sha256") if k in obs})
    if profile["status"] == "BLOCKED":
        return _profile_required()
    check(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False
          and profile["selection_payload_sha256"] == payload and profile["consumer_commit"] == commit
          and profile["consumer_tree"] == tree)
    _hex(profile["profile_binding_sha256"])
    _hex(profile["profile_sha256"])
    _profile_scope(profile, edges, operation, projection["gitops"])
    subject = dict(kind="selection-operation-offline-v2", operation=operation, app=app, purpose=purpose,
                   profile_binding_sha256=profile["profile_binding_sha256"], profile_sha256=profile["profile_sha256"],
                   scope=scope, edges=edges, selection_payload_sha256=payload, consumer_commit=commit,
                   consumer_tree=tree, inputs_sha256=binder.digest(inputs), **generation)
    bundle = None
    if "dependency_bundle" in obs:
        reserved = {approval, *evidence}
        check(len(reserved) == len(evidence) + 1)
        for envelope in envelopes.values():
            check(reserved.isdisjoint(binder._storage_refs(binder._strict(envelope, 4_000_000))))
        bundle = _operation_bundle(binder, obs, scope, reference, profile, operation, app, purpose, inputs, now, reserved)
        subject.update(kind="selection-operation-offline-v3", dependency_bundle_sha256=bundle["bundle_sha256"],
                       dependency_edges_sha256=binder.digest(bundle["edges"]))
    proof_hashes = set()
    current = any(k in obs for k in ("build_security_observation", "artifact_observation", "bootstrap_security_observation"))
    if current:
        check(operation != "image-static" and ("build_security_observation" in obs) == (operation == "image-build")
              and ("bootstrap_security_observation" in obs) == (operation == "flux-tenancy"))
        reserved = {approval, *evidence}
        check(len(reserved) == len(evidence) + 1)
        reserved.update(profile_refs)
        for envelope in envelopes.values():
            family = binder._storage_refs(binder._strict(envelope, 4_000_000))
            check(reserved.isdisjoint(family))
            reserved.update(family)
        if evidence_documents is None:
            return _blocked()
        proof_hashes, security_blockers = _proof(binder, context, obs, subject, bundle, reference, inputs, now, evidence_documents, reserved)
    else:
        check(evidence_documents is None)
    approved = context["approvals"][approval]
    check(approved["status"] == "APPROVED")
    records = [approved]
    for ref in evidence:
        record = context["evidence_catalog"][ref]
        check(record["class"] == "OFFLINE" and record["status"] == "VERIFIED")
        _hex(record["sha256"])
        records.append(record)
    for record in records:
        check(record["scope"] == scope and _canonical(record["subject"]) == _canonical(subject)
              and binder.instant(record["expires_at"]) > now)
    blockers = {"B10_OPERATION_AUTHORIZATION_PENDING", "Q3_ACTIVATION_PENDING",
                "B10_DEPENDENT_INTERFACE_BINDING_PENDING"}
    if app is not None:
        blockers.update(projection["blockers"])
        blockers.discard("B10_TRUSTED_SELECTION_PENDING")
        blockers.add("B11_REGISTRY_AUTH_PENDING")
    if operation in _RENDER:
        blockers.update(("M2A_PENDING", "O23_ROUTE_CONTEXT_REQUIRED"))
    if operation == "image-deploy":
        blockers.add("DIRECT_HELM_REFUSED")
    blockers.update(profile["blockers"])
    metadata = {}
    if bundle is not None:
        check(bundle["bundle_sha256"] in {r["sha256"] for r in records[1:]})
        blockers.discard("B10_DEPENDENT_INTERFACE_BINDING_PENDING")
        blockers.update(bundle["blockers"])
        metadata = dict(dependency_bundle_sha256=bundle["bundle_sha256"], dependency_status=bundle["status"])
    if current:
        check(proof_hashes <= {r["sha256"] for r in records[1:]})
        blockers.update(security_blockers)
        metadata["comparison_kind"] = subject["kind"]
    return dict(**metadata, status="SELECTION_BOUND_OFFLINE", activation_permitted=False, operation=operation, app=app,
                profile_binding_sha256=profile["profile_binding_sha256"], profile_sha256=profile["profile_sha256"],
                purpose=purpose, edges=edges, selection_payload_sha256=payload, consumer_commit=commit,
                consumer_tree=tree, blockers=sorted(blockers))


def inspect_operation(reference, *, expected_scope, operation, app=None, purpose=None,
                      operation_inputs, observation=None, now=None, evidence_documents=None):
    """Compare only. A separately approved reader must independently observe the
    loaded source, clean generation, actual inputs, evidence anchors and clock.
    Neither request data nor this summary can authorize an operation.
    """
    try:
        projection, edges = _roles(reference, expected_scope, operation, app, purpose)
        if type(observation) is dict and "dependency_bundle" in observation:
            check(operation not in ("image-static", "image-build"))
        if operation_inputs is None:
            return _blocked()
        _validate_inputs(operation_inputs, reference, expected_scope, operation, app, purpose,
                         current=not _historical_argo(operation, observation, evidence_documents))
        if observation is None or (type(observation) is dict and set(observation) == _OBSERVATION_FIELDS):
            return _profile_required()
        if now is None or expected_scope["environment"] != "dev":
            _profile_refs(observation)
            return _profile_required()
        return _compare(reference, expected_scope, operation, app, purpose, operation_inputs,
                        observation, now, edges, projection, evidence_documents)
    except Exception:
        raise ValueError("OPERATION_SELECTION_REFUSED") from None


def require_trusted_selection(reference, *, expected_scope, operation=None, app=None, purpose=None,
                              operation_inputs=None, observation=None, now=None, evidence_documents=None):
    if operation is None:
        validate_selection_reference(reference, expected_scope=expected_scope)
        raise ValueError("B10_TRUSTED_SELECTION_PENDING")
    result = inspect_operation(reference, expected_scope=expected_scope, operation=operation, app=app,
                               purpose=purpose, operation_inputs=operation_inputs, observation=observation, now=now,
                               evidence_documents=evidence_documents)
    if operation != "image-static":
        required = {"image-build": "selection-build-security-offline-v1",
                    "flux-tenancy": "selection-bootstrap-security-offline-v1"}
        check(result.get("comparison_kind") == required.get(operation, "selection-operation-offline-v4"),
              "CURRENT_SECURITY_OBSERVATION_REQUIRED")
    check(result["status"] == "SELECTION_BOUND_OFFLINE", "B10_TRUSTED_SELECTION_PENDING")
    raise ValueError("B10_OPERATION_AUTHORIZATION_PENDING")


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
    parser.add_argument("--operation", choices=sorted(_REQUIRED))
    parser.add_argument("--app")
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
        require_trusted_selection(reference, expected_scope=scope, operation=args.operation,
                                  app=args.app, purpose=args.purpose)
    check(args.operation is None and args.app is None)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, RecursionError) as error:
        sys.exit("B10_TRUSTED_SELECTION_PENDING" if str(error) == "B10_TRUSTED_SELECTION_PENDING"
                 else "SELECTION_REFUSED")
