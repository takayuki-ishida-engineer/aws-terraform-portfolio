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
        binder = _source_module("_selection_operation_binding", ci / "draft_interface_binding.py")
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


def _validate_inputs(data, reference, scope, op, app, purpose):
    _bounded(data)
    c3 = {"contract_sha256", "inventory_sha256", "boundary_sha256"}
    nullable = set()
    if op == "flux-tenancy":
        exact(data, c3 | {"project", "gitops", "parameters_sha256"})
        check(data["project"] == scope["project"] and data["gitops"] == "flux_cd")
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
            for key in ("repository_url", "cluster_url"):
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
    exact(obs, _OBSERVATION_FIELDS | _PROFILE_FIELDS | ({"dependency_bundle"} if "dependency_bundle" in obs else set()))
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
    return bundle


def _compare(reference, scope, operation, app, purpose, inputs, obs, now, edges, projection):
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
    _validate_inputs(actual, reference, scope, operation, app, purpose)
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
        profile_evidence_refs=obs["profile_evidence_refs"], consumer_commit=commit, consumer_tree=tree, now=now)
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
    return dict(**metadata, status="SELECTION_BOUND_OFFLINE", activation_permitted=False, operation=operation, app=app,
                profile_binding_sha256=profile["profile_binding_sha256"], profile_sha256=profile["profile_sha256"],
                purpose=purpose, edges=edges, selection_payload_sha256=payload, consumer_commit=commit,
                consumer_tree=tree, blockers=sorted(blockers))


def inspect_operation(reference, *, expected_scope, operation, app=None, purpose=None,
                      operation_inputs, observation=None, now=None):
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
        _validate_inputs(operation_inputs, reference, expected_scope, operation, app, purpose)
        if observation is None or (type(observation) is dict and set(observation) == _OBSERVATION_FIELDS):
            return _profile_required()
        if now is None or expected_scope["environment"] != "dev":
            _profile_refs(observation)
            return _profile_required()
        return _compare(reference, expected_scope, operation, app, purpose, operation_inputs,
                        observation, now, edges, projection)
    except Exception:
        raise ValueError("OPERATION_SELECTION_REFUSED") from None


def require_trusted_selection(reference, *, expected_scope, operation=None, app=None, purpose=None,
                              operation_inputs=None, observation=None, now=None):
    if operation is None:
        validate_selection_reference(reference, expected_scope=expected_scope)
        raise ValueError("B10_TRUSTED_SELECTION_PENDING")
    result = inspect_operation(reference, expected_scope=expected_scope, operation=operation, app=app,
                               purpose=purpose, operation_inputs=operation_inputs, observation=observation, now=now)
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
