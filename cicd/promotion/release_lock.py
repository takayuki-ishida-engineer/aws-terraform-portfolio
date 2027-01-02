#!/usr/bin/env python3
"""Environment release locks per application (pre-implementation pass 8, pass 11; unverified).

One reviewed JSON lock per application and environment,
<release_dir>/<env>.json (cicd/promotion/apps.json: sample-api ->
kubernetes/apps/sample-api/releases, data-workloads (dbt) ->
kubernetes/apps/data-workloads/releases), records the image digest that environment
runs, where it came from and the previous releases. It is the Git change that Argo CD or Flux reconciles (chain step 7, 9, 11) and
the rollback point (revert the lock commit).

Rules (validate):
- DEV holds a built image (source commit and workflow identity), never a promotion.
- STG holds a digest promoted from DEV, PROD a digest promoted from STG: the digest
  must be the current or a previous release of the lower environment, and the image
  reference must be in the environment's own repository (ECR
  <project>-<env>-ecr-<purpose> or Artifactory <project>-<env>-docker-local/<purpose>).
  A lower lock with an error of its own releases nothing.
- References are digest-pinned; tags are refused. history keeps at most 10 releases of the
  same repository; a lock without a release has no history and no source.

Commands (all offline; no registry, cloud or cluster call):
  validate      check every lock and the DEV -> STG -> PROD chain
  record        write a new release into a lock (used by the release writer job, which
                opens a pull request; never by CodeBuild or the GitOps controller)
  substitutions print the Flux postBuild ConfigMap (app_image plus reviewed non-secret
                settings) for kubernetes/gitops/flux/kustomizations.template.yaml
  render        pre-render base, components and the environment overlay with the same
                values for Argo CD (Argo CD does not expand ${var})
  rollback      (pass 10) release a digest from the environment's own history again:
                only an image that was already approved and released there, and for
                STG/PROD still released in the lower environment
  check-paths   (pass 10) refuse a release change that touches any file other than
                releases/<env>.json and releases/rendered/<env>/**; the release writer
                workflow runs it on the staged diff before it opens the pull request;
                pass 11 also allows releases/generated/<env>/**
  generate      (pass 11) write releases/generated/<env>/ (kustomization.yaml and the
                substitutions ConfigMap) for the Flux "<project>-<app>-release"
                Kustomization, from the same lock and settings as render

Pass 11: every command takes --app (default sample-api); the application's schema,
image purpose, directories, settings and substitutions ConfigMap come from
cicd/promotion/apps.json. Locks of different applications never validate against each
other, and a lock whose schema or purpose belongs to another application is refused.
"""
import runpy
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import selection_contract as sc
import promote  # noqa: E402

APPS_FILE = Path(__file__).resolve().parent / "apps.json"
APPS = sc.applications()
DEFAULT_APP = "sample-api"
SCHEMA = APPS[DEFAULT_APP]["schema"]
ENVIRONMENTS = ("dev", "stg", "prod")
ORDER = promote.ORDER
HISTORY_LIMIT = 10
COMMIT = re.compile(r"^[0-9a-f]{40}$")
PLACEHOLDER = re.compile(r"\$\{([a-z_][a-z0-9_]*)\}")
DBT_NAME = re.compile(r"[a-z][a-z0-9_]{0,62}")
SETTINGS_REQUIRED = tuple(APPS[DEFAULT_APP]["settings_required"])
DATABASE_SETTINGS = tuple(APPS[DEFAULT_APP]["settings_database"])
SECRET_LIKE = re.compile(r"(?i)(password|passwd|secret_value|token|private_key|BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16})")


class ReleaseError(ValueError):
    pass


def app_config(app):
    if app not in APPS:
        raise ReleaseError("unknown_app:" + str(app))
    return APPS[app]


def app_of(lock):
    """The application a lock belongs to, from its schema (pass 11)."""
    for name, config in APPS.items():
        if (lock or {}).get("schema") == config["schema"]:
            return name
    raise ReleaseError("schema")


def parse_ref(ref):
    """Return (registry, match) for a digest-pinned ECR or Artifactory reference."""
    m = promote.REF.fullmatch(ref or "")
    if m:
        return "ecr", m
    m = promote.ARTIFACTORY_REF.fullmatch(ref or "")
    if m:
        return "artifactory", m
    raise ReleaseError("image_ref_not_digest_pinned:" + str(ref))


def empty(environment, purpose=None, registry="ecr", app=DEFAULT_APP):
    config = app_config(app)
    purpose = purpose or config["image_purpose"]
    return {"schema": config["schema"], "status": "NOT_RELEASED", "environment": environment, "registry": registry,
            "purpose": purpose, "image": None, "promoted_from": None, "source": None, "history": []}


def repository(ref):
    """Registry, project, environment and purpose of a digest-pinned reference, as its own text."""
    return ref.rsplit("@", 1)[0]


def validate_one(lock, environment, app=DEFAULT_APP):
    errors = []
    config = app_config(app)
    if lock.get("schema") != config["schema"]:
        errors.append("schema")
    if lock.get("purpose") != config["image_purpose"]:
        errors.append("purpose_not_this_application")
    if lock.get("environment") != environment:
        errors.append("environment")
    if lock.get("registry") not in ("ecr", "artifactory"):
        errors.append("registry")
    if not isinstance(lock.get("history"), list) or len(lock.get("history", [])) > HISTORY_LIMIT:
        errors.append("history")
    image = lock.get("image")
    if image is None:
        if (lock.get("status") != "NOT_RELEASED" or lock.get("promoted_from") is not None
                or lock.get("source") is not None or lock.get("history")):
            errors.append("unreleased_lock_must_be_empty")
        return errors
    if lock.get("status") != "RELEASED":
        errors.append("status")
    try:
        registry, m = parse_ref(image.get("ref"))
    except ReleaseError as error:
        return errors + [str(error)]
    if registry != lock.get("registry"):
        errors.append("registry_mismatch")
    if m["environment"] != environment:
        errors.append("image_not_in_environment_repository")
    if m["purpose"] != lock.get("purpose"):
        errors.append("purpose_mismatch")
    if image.get("digest") != m["digest"]:
        errors.append("digest_mismatch")
    for item in lock["history"] if isinstance(lock.get("history"), list) else []:
        try:
            _, hm = parse_ref(item.get("ref"))
            if repository(item["ref"]) != repository(image["ref"]) or item.get("digest") != hm["digest"]:
                errors.append("history_entry")
        except (AttributeError, TypeError, ReleaseError):
            errors.append("history_entry")
    source = lock.get("source") or {}
    if environment == "dev":
        if lock.get("promoted_from") is not None:
            errors.append("dev_is_built_not_promoted")
        if not COMMIT.fullmatch(source.get("git_commit", "")) or not promote.IDENTITY.fullmatch(source.get("signature_identity", "")):
            errors.append("dev_source")
    else:
        promoted = lock.get("promoted_from") or {}
        if promoted.get("environment") != ORDER[environment] or promoted.get("digest") != m["digest"]:
            errors.append("promoted_from")
    return errors


def released_digests(lock, environment, app=DEFAULT_APP):
    """The digests that the next environment may take. A lock that is not valid itself releases nothing."""
    if not lock or not lock.get("image") or validate_one(lock, environment, app):
        return set()
    return {lock["image"]["digest"], *(item["digest"] for item in lock["history"])}


def validate(locks, app=DEFAULT_APP):
    """locks: {environment: lock} of one application. Returns a sorted list of error strings."""
    errors = []
    for environment in ENVIRONMENTS:
        lock = locks.get(environment)
        if lock is None:
            errors.append(environment + ":missing")
            continue
        errors += [environment + ":" + e for e in validate_one(lock, environment, app)]
    for environment, lower in ORDER.items():
        lock = locks.get(environment) or {}
        if lock.get("image"):
            if lock["image"].get("digest") not in released_digests(locks.get(lower), lower, app):
                errors.append(environment + ":digest_not_released_in_" + lower)
            if lock.get("registry") != (locks.get(lower) or {}).get("registry"):
                errors.append(environment + ":registry_differs_from_" + lower)
    return sorted(errors)


def history_entry(lock):
    """The current image of lock as a history item; DEV keeps its build source for rollback."""
    item = {"ref": lock["image"]["ref"], "digest": lock["image"]["digest"],
            "released_at": lock["image"].get("released_at")}
    if lock.get("environment") == "dev" and lock.get("source"):
        item["source"] = lock["source"]
    return item


def record(locks, environment, ref, source=None, now=None, app=DEFAULT_APP):
    """Return a new lock for environment with ref released; the old image moves to history.

    The history holds releases of one repository. After a change of the registry it starts again.
    """
    if environment not in ENVIRONMENTS:
        raise ReleaseError("environment")
    config = app_config(app)
    registry, m = parse_ref(ref)
    if m["purpose"] != config["image_purpose"]:
        raise ReleaseError("image_purpose_not_this_application:" + m["purpose"])
    current = locks.get(environment) or empty(environment, m["purpose"], registry, app)
    released_at = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    history = list(current.get("history", []))
    if current.get("image"):
        if current["image"]["digest"] == m["digest"]:
            raise ReleaseError("already_released")
        history.insert(0, history_entry(current))
    history = [item for item in history if repository(item["ref"]) == repository(ref)]
    new = {"schema": config["schema"], "status": "RELEASED", "environment": environment, "registry": registry,
           "purpose": m["purpose"], "image": {"ref": ref, "digest": m["digest"], "released_at": released_at},
           "promoted_from": None if environment == "dev" else {"environment": ORDER[environment], "digest": m["digest"]},
           "source": source if environment == "dev" else None, "history": history[:HISTORY_LIMIT]}
    candidate = dict(locks)
    candidate[environment] = new
    problems = [e for e in validate(candidate, app) if e.startswith(environment + ":")]
    if problems:
        raise ReleaseError(",".join(problems))
    return new


def rollback(locks, environment, digest, now=None, app=DEFAULT_APP):
    """Return a new lock for environment that releases digest again from its own history.

    Rollback never introduces a new artifact: the digest must be a previous release of
    this environment (already reviewed, signed and approved there). The current image
    moves to history, and the result passes the same chain validation as record.
    """
    if environment not in ENVIRONMENTS:
        raise ReleaseError("environment")
    current = locks.get(environment) or {}
    if not current.get("image"):
        raise ReleaseError("nothing_to_roll_back")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest or ""):
        raise ReleaseError("digest")
    if current["image"]["digest"] == digest:
        raise ReleaseError("already_released")
    previous = [item for item in current.get("history", []) if item.get("digest") == digest]
    if not previous:
        raise ReleaseError("rollback_target_not_in_history")
    if environment == "prod" and current["history"][0].get("digest") != digest:
        raise ReleaseError("rollback_not_immediately_previous")
    target = previous[0]
    source = None
    if environment == "dev":
        source = target.get("source")
        if not source:
            raise ReleaseError("rollback_source_unknown")
    released_at = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    history = [history_entry(current)] + [item for item in current["history"] if item.get("digest") != digest]
    new = {"schema": app_config(app)["schema"], "status": "RELEASED", "environment": environment, "registry": current["registry"],
           "purpose": current["purpose"], "image": {"ref": target["ref"], "digest": digest, "released_at": released_at},
           "promoted_from": None if environment == "dev" else {"environment": ORDER[environment], "digest": digest},
           "source": source, "history": history[:HISTORY_LIMIT]}
    candidate = dict(locks)
    candidate[environment] = new
    problems = [e for e in validate(candidate, app) if e.startswith(environment + ":")]
    if problems:
        raise ReleaseError(",".join(problems))
    return new


def check_paths(environment, paths, lock_dir=None, app=DEFAULT_APP):
    """Return the paths a release change for environment may not touch (empty: allowed).

    Allowed: <release_dir>/<env>.json, <release_dir>/rendered/<env>/**.yaml (Argo CD
    tree) and (pass 11) <release_dir>/generated/<env>/**.yaml (Flux substitutions) of
    exactly the application named; lock_dir must be that application's release_dir.
    """
    if environment not in ENVIRONMENTS:
        raise ReleaseError("environment")
    expected = app_config(app)["release_dir"]
    lock_dir = lock_dir or expected
    if lock_dir != expected:
        raise ReleaseError("lock_dir_not_this_application:" + lock_dir)
    lock_file = lock_dir + "/" + environment + ".json"
    trees = (lock_dir + "/rendered/" + environment + "/", lock_dir + "/generated/" + environment + "/")
    refused = []
    for path in paths:
        parts = path.split("/")
        if not path or path.startswith("/") or any(part in ("", ".", "..") for part in parts):
            refused.append(path)
        elif path != lock_file and not (path.startswith(trees) and path.endswith((".yaml", ".yml"))):
            refused.append(path)
    return sorted(refused)


def check_dbt_projection(settings):
    """The names that the dbt models read, with the rule of data/dags/warehouse_dbt_deployment.py.

    The column list is a JSON list in its shortest form, because the template places it in a JSON text."""
    text = settings["warehouse_projection_columns"]
    try:
        columns = json.loads(text)
    except ValueError:
        columns = None
    names = [settings["warehouse_input_" + part] for part in ("database", "schema", "table")]
    if (type(columns) is not list or not columns
            or any(type(name) is not str or not DBT_NAME.fullmatch(name) for name in names + columns)
            or len(set(columns)) != len(columns) or text != json.dumps(columns, separators=(",", ":"))):
        raise ReleaseError("invalid_dbt_projection")


def settings_for(environment, settings, database, app=DEFAULT_APP, *, reference=None, expected_scope=None):
    config = app_config(app)
    if database and not config["settings_database"]:
        raise ReleaseError("database_flag_not_supported_for_app")
    required = tuple(config["settings_required"]) + (tuple(config["settings_database"]) if database else ())
    if reference is not None or expected_scope is not None:
        v = sc.validate_selection_reference(reference, expected_scope=expected_scope)["selection"]
        sc.check(type(database) is bool and environment == expected_scope["environment"]
                 and settings.get("project") == expected_scope["project"], "SETTINGS_SCOPE")
        required = set(required)
        if app == DEFAULT_APP:
            if v["or"]["secrets_management"] == "hashicorp_vault":
                required.remove("app_secret_arn")
            if not v["and"]["prometheus_collector"]:
                required -= {"prometheus_release", "prometheus_namespace"}
            if database and v["optional"]["vault_dynamic_credentials"]:
                required.remove("db_user")
        else:
            sc.check(settings.get("aws_region") == expected_scope["region"], "SETTINGS_REGION")
        sc.check(set(settings) <= required | {"environment"}, "UNSELECTED_SETTINGS")
    missing = [k for k in required if not settings.get(k)]
    if missing:
        raise ReleaseError("settings_missing:" + ",".join(missing))
    for key, value in settings.items():
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", key) or not isinstance(value, str) or "\n" in value or SECRET_LIKE.search(value) or SECRET_LIKE.search(key):
            raise ReleaseError("settings_value_refused:" + key)
    if "environment" in settings and settings["environment"] != environment:
        raise ReleaseError("settings_environment_mismatch")
    if config["image_setting"] in settings:
        raise ReleaseError("image_comes_from_the_lock_only")
    if app == "data-workloads":
        check_dbt_projection(settings)
    return settings


ROOT = Path(__file__).resolve().parents[2]
APM_DIR = "kubernetes/gitops/alternatives/apm"
# Fixed candidate sources only. No route supplies a selection default.
APM_ROUTES = {
    "cloudwatch_application_signals": (
        "aws_application_signals", "true", "aws_application_signals",
        ("kubernetes/addons/cloudwatch-observability/m2a-selection.json",
         "kubernetes/addons/cloudwatch-observability/application-signals-egress.template.yaml"),
        "Confirm managed Java injection and Auto Monitor exclusivity.",
    ),
    "datadog": (
        "adot", "{project}-datadog", "datadog_otlp_http",
        (f"{APM_DIR}/datadog-operator-values.template.yaml", f"{APM_DIR}/datadog-agent.template.yaml",
         f"{APM_DIR}/datadog-otel-export.template.yaml"),
        "Bind the tenant site, relay, Agent and DogStatsD socket and verify trace intake limits.",
    ),
    "dynatrace": (
        "dynatrace_oneagent", "false", "dynatrace_oneagent",
        (f"{APM_DIR}/dynatrace-operator-values.template.yaml", f"{APM_DIR}/dynakube.template.yaml"),
        "Confirm OneAgent namespace ownership and exclude competing injection webhooks.",
    ),
    "new_relic": (
        "adot", "{project}-newrelic", "newrelic_otlp_http",
        (f"{APM_DIR}/newrelic-values.template.yaml", f"{APM_DIR}/newrelic-otel-export.template.yaml"),
        "Bind the tenant, license and regional OTLP endpoint.",
    ),
    "splunk_observability_cloud": (
        "adot", "{project}-splunk-observability", "splunk_agent_otlp_http",
        (f"{APM_DIR}/splunk-otel-values.template.yaml", f"{APM_DIR}/splunk-otel-instrumentation.template.yaml"),
        "Confirm realm, local Agent on every application node and monitoring coverage.",
    ),
    "splunk_appdynamics": (
        "adot", "{project}-appdynamics", None, (),
        "Bind the exclusive route and recheck OTIS expiry or OTIG package, deployment and identity.",
    ),
}


def _apm_selection(selection, environment, gitops):
    # The v1 digest is legacy metadata. Only the future V2 binder can establish trust.
    groups = {
        "or": {"apm", "log_analytics", "gitops", "artifact_registry", "event_streaming",
               "metrics_storage", "visualization", "secrets_management", "relational_database",
               "ai_search", "siem"},
        "and": {"opentelemetry_adot", "prometheus_collector", "kustomize", "sonarqube", "trivy", "pagerduty"},
        "optional": {"vault_dynamic_credentials", "solarwinds_observability", "bmc_helix"},
    }
    if (type(selection) is not dict or set(selection) != {"interface_version", "environment", "sha256", *groups}
            or type(selection["interface_version"]) is not int or selection["interface_version"] != 1
            or environment not in ENVIRONMENTS or selection["environment"] != environment
            or type(selection["sha256"]) is not str or not re.fullmatch(r"[a-f0-9]{64}", selection["sha256"])):
        raise ReleaseError("apm_selection_invalid")
    for group, keys in groups.items():
        fields = selection[group]
        if type(fields) is not dict or set(fields) != keys:
            raise ReleaseError("apm_selection_fields")
        if group == "or":
            if any(type(value) is not str or not value.strip() for value in fields.values()):
                raise ReleaseError("apm_selection_string")
        elif any(type(value) is not bool for value in fields.values()):
            raise ReleaseError("apm_selection_bool")
    choices = selection["or"]
    if choices["apm"] not in APM_ROUTES:
        raise ReleaseError("apm_unknown")
    if gitops not in ("eks_argocd_capability", "flux_cd") or gitops != choices["gitops"]:
        raise ReleaseError("apm_gitops_mismatch")
    if choices["siem"] not in ("unselected", "splunk_enterprise_security", "elastic_security",
                               "sumo_logic_cloud_siem", "datadog_cloud_siem"):
        raise ReleaseError("apm_siem_unknown")
    if not selection["and"]["kustomize"]:
        raise ReleaseError("apm_kustomize_required")
    return choices


def _appdynamics_sizing(environment):
    """Read only the fixed candidate contract. Refuse drift instead of substituting defaults."""
    fields = ("sampling_percentage", "collector_replicas", "queue_size")
    try:
        document = json.loads((ROOT / APM_DIR / "appdynamics.parameters.json").read_text(encoding="utf-8"))
        rows = document["environments"]
        if set(rows) != set(ENVIRONMENTS):
            raise ReleaseError("apm_appdynamics_parameters")
        for env, expected in zip(ENVIRONMENTS, ((100, 2, 2000), (10, 2, 2000), (10, 3, 5000))):
            row = rows[env]
            if any(type(row[k]) is not int or row[k] != n for k, n in zip(fields, expected)):
                raise ReleaseError("apm_appdynamics_parameters")
        return {k: rows[environment][k] for k in fields}
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ReleaseError("apm_appdynamics_parameters") from exc


def _appdynamics_manifest(environment, route, as_of_utc):
    if route == "otig_gateway":
        return f"{APM_DIR}/appdynamics-otig-export.template.yaml"
    if route != "otis_direct" or environment != "dev":
        raise ReleaseError("apm_appdynamics_route")
    cutoff = datetime.datetime(2027, 4, 1, tzinfo=datetime.timezone.utc)
    if (not isinstance(as_of_utc, datetime.datetime) or as_of_utc.utcoffset() != datetime.timedelta(0)
            or as_of_utc >= cutoff):
        raise ReleaseError("apm_otis_cutoff")
    return f"{APM_DIR}/appdynamics-otis-export.template.yaml"


def _application_ownership(apm, owner, route, injection, project):
    """Bind one app injector to a separate, non-injecting infrastructure profile."""
    try:
        catalog = json.loads((ROOT / "infra/catalog/signal-owners.json").read_text(encoding="utf-8"))
        routes = catalog["application_routes"]
        row = routes[apm]
        profile = row["profile"]
        if (catalog["schema"] != "signal-owners-v1" or catalog["profiles"] != ["aws_native", "datadog"]
                or set(routes) != set(APM_ROUTES) or profile not in catalog["profiles"]
                or (profile == "datadog") != (apm == "datadog") or owner != row["owner"]
                or type(row["routes"]) is not list or row["routes"].count(route) != 1):
            raise ReleaseError("apm_owner_conflict")
    except ReleaseError:
        raise
    except (KeyError, TypeError, OSError, ValueError) as exc:
        raise ReleaseError("apm_owner_catalog") from exc
    return {
        "infrastructure_profile": profile, "namespace": project + "-app",
        "workload": project + "-sample-api", "trace_route": route,
        "instrumentation_owner": owner, "baseline_trace_export": False,
        "named_instrumentation": injection if owner == "adot" else None,
        "application_signals": owner == "aws_application_signals",
        "oneagent": owner == "dynatrace_oneagent",
    }


def resolve_apm_candidate(selection, *, project, environment, gitops, appdynamics_route=None, as_of_utc=None):
    """Project the selected application route without authorizing rendering or installation."""
    choices = _apm_selection(selection, environment, gitops)
    apm = choices["apm"]
    owner, injection, route, manifests, vendor_blocker = APM_ROUTES[apm]
    requires_adot = owner == "adot"
    adot_selected = selection["and"]["opentelemetry_adot"]
    if requires_adot and not adot_selected:
        raise ReleaseError("apm_adot_required")
    if type(project) is not str or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", project):
        raise ReleaseError("apm_project_invalid")
    injection = injection.format(project=project)
    names = [project + "-app", project + "-sample-api", project + "-app-substitutions", injection]
    if requires_adot:
        names.append(project + "-observability")
        if apm == "splunk_observability_cloud":
            names.extend([project + "-splunk-otel-agent", project + "-splunk-agent-trace-ingress",
                          project + "-sample-api-splunk-traces"])
        else:
            names.append(injection + "-export-collector")
            names.append(project + "-appdynamics-trace-egress" if apm == "splunk_appdynamics"
                         else project + "-sample-api-" + injection[len(project) + 1:] + "-traces")
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", name) for name in names):
        raise ReleaseError("apm_derived_name_invalid")

    paths = list(manifests)
    sizing = None
    if apm == "splunk_appdynamics":
        paths.append(_appdynamics_manifest(environment, appdynamics_route, as_of_utc))
        route = appdynamics_route
        sizing = _appdynamics_sizing(environment)
    elif appdynamics_route is not None:
        raise ReleaseError("apm_unexpected_appdynamics_route")
    blockers = [
        "Missing trusted same-scope V2 selection receipt and release generation binding.",
        "M2a remains blocked. Confirm pinned CloudWatch configuration and exclusive injection.",
        "Secret delivery, identity, network, O-23 firewall, mesh and admission readiness remain open.",
        vendor_blocker,
    ]
    if requires_adot:
        paths.append("kubernetes/addons/adot/m2a-selection.json")
        blockers.append("Pin compatible ADOT, CRDs, Collector and Java images and verify named injection.")
    if apm == "datadog":
        paths.append("kubernetes/addons/datadog/m2a-selection.json")
    return {
        "status": "SOURCE_CANDIDATE_ONLY", "activation": "NOT_ACTIVATED",
        "environment": environment, "project": project, "selection_sha256": selection["sha256"],
        "gitops": gitops, "apm": apm, "instrumentation_owner": owner,
        "apm_ownership": _application_ownership(apm, owner, route, injection, project),
        "java_injection": injection, "trace_route": route, "candidate_paths": paths,
        "requires_adot": requires_adot, "adot_selected": adot_selected,
        "application_signals": apm == "cloudwatch_application_signals",
        "datadog_agent_required": apm == "datadog",
        "datadog_siem_selected": choices["siem"] == "datadog_cloud_siem",
        "appdynamics_route": appdynamics_route, "appdynamics_sizing": sizing, "blockers": blockers,
    }


def require_apm_materialization(selection, *, project, environment, gitops, appdynamics_route=None, as_of_utc=None,
                                reference=None, expected_scope=None, lock=None, settings=None, database=False,
                                route_context=None, route_contract=None, artifactory_host=None,
                                observation=None, now=None, evidence_documents=None, _chain=None):
    """B09/B10 must bind source, scope, generation, release and readiness before returning a projection."""
    if selection is None:
        raise ReleaseError("apm_selection_required")
    resolve_apm_candidate(selection, project=project, environment=environment, gitops=gitops,
                          appdynamics_route=appdynamics_route, as_of_utc=as_of_utc)
    if reference is not None:
        full = sc.validate_selection_reference(reference, expected_scope=expected_scope)
        sc.check(sc.digest(full["selection"]) == sc.digest(selection)
                 and project == expected_scope["project"] and environment == expected_scope["environment"]
                 and gitops == selection["or"]["gitops"] and lock is not None and app_of(lock) == DEFAULT_APP
                 and settings is not None, "APM_RELEASE_REQUIRED")
        route = dict(route_context or {})
        for key, value in (("appdynamics_route", appdynamics_route), ("as_of_utc", as_of_utc)):
            sc.check(route.get(key, value) == value, "APM_ROUTE_MISMATCH")
            route[key] = value
        inputs = _release_inputs(lock, settings, database, reference=reference, expected_scope=expected_scope,
                                 artifactory_host=artifactory_host, route_context=route,
                                 route_contract=route_contract, chain=_chain)
        sc.require_trusted_selection(reference, expected_scope=expected_scope, operation="apm-render",
                                     app=DEFAULT_APP, purpose=app_config(DEFAULT_APP)["image_purpose"],
                                     operation_inputs=inputs, observation=observation, now=now, evidence_documents=evidence_documents)
    # A new generator cannot prevent Flux from reconciling a stale release ConfigMap.
    raise ReleaseError("apm_trusted_handoff_not_implemented")


def component_paths(app, v, database):
    sc.check(type(database) is bool and (not database or app == DEFAULT_APP), "DATABASE_CONTEXT")
    if app != DEFAULT_APP:
        return []
    parts = ["secrets-aws" if v["or"]["secrets_management"] == "aws_secrets_manager" else "secrets-vault"]
    if v["and"]["prometheus_collector"]:
        parts.append("metrics")
    parts.append("tracing")
    if database:
        parts.append("database-vault" if v["optional"]["vault_dynamic_credentials"] else "database-iam")
    return ["components/" + part for part in parts]


def project_application(app, *, reference, expected_scope, database=False, settings=None,
                        route_context=None, route_contract=None):
    config = app_config(app)
    result = sc.project_selection(reference, expected_scope=expected_scope)
    blockers = set(result["blockers"])
    v = reference["selection"]
    choices = v["or"]
    env = expected_scope["environment"]
    context = {} if route_context is None else route_context
    sc.check(type(context) is dict, "ROUTE_CONTEXT")
    components = component_paths(app, v, database)
    tree = config["release_dir"] + "/rendered/" + env
    result.update(app=app, purpose=config["image_purpose"], components=components,
                  path=tree + ("/overlays/" + env if app == DEFAULT_APP else ""),
                  substitutions_path=config["release_dir"] + "/generated/" + env
                  if result["gitops"] == "flux_cd" else None,
                  sources=["base", *components, "overlays/" + env] if app == DEFAULT_APP
                  else ["dbt-cronjob.template.yaml"])
    if settings is None:
        blockers.add("SETTINGS_REQUIRED")
    else:
        try:
            settings_for(env, settings, database, app, reference=reference, expected_scope=expected_scope)
        except ReleaseError as error:
            if not str(error).startswith("settings_missing:"):
                raise
            blockers.add("SETTINGS_REQUIRED")
    if app == DEFAULT_APP and not result["kustomize"]:
        blockers.update(("KUSTOMIZE_REQUIRED", "O05_PENDING"))
    if choices["apm"] not in ("cloudwatch_application_signals", "datadog"):
        blockers.add("LEGACY_PROFILE_UNSUPPORTED")
    if choices["apm"] != "cloudwatch_application_signals" or choices["siem"] != "unselected":
        blockers.add("O23_ROUTE_CONTEXT_REQUIRED")
    base = ROOT / "kubernetes/gitops/alternatives"
    delivery = base / "credential-delivery"
    resolvers = {
        "delivery": lambda: runpy.run_path(str(delivery / "resolve_delivery.py"))["resolve_delivery"](
            selection=v, scope=expected_scope, route_context=context,
            catalog=json.loads((delivery / "vendor-csi-sync.parameters.json").read_text())),
        "elastic": lambda: runpy.run_path(str(base / "eck/resolve_elastic.py"))["resolve_elastic"](
            selection=v, scope=expected_scope),
    }
    if app == DEFAULT_APP:
        resolvers["apm"] = lambda: resolve_apm_candidate(
            v, project=expected_scope["project"], environment=env, gitops=result["gitops"],
            appdynamics_route=context.get("appdynamics_route"), as_of_utc=context.get("as_of_utc"))
    if route_contract is not None:
        resolvers["streaming"] = lambda: runpy.run_path(
            str(base / "strimzi/resolve_streaming.py"))["resolve_streaming"](
                selection=v, scope=expected_scope, route_contract=route_contract)
    elif choices["event_streaming"] == "self_managed_kafka":
        blockers.add("STREAMING_ROUTE_REQUIRED")
        result["streaming"] = {"status": "BLOCKED_CONTEXT"}
    for name, resolve in resolvers.items():
        try:
            result[name] = resolve()
            blockers.update(result[name]["blockers"])
        except (ValueError, OSError, KeyError, TypeError):
            result[name] = {"status": "BLOCKED_CONTEXT"}
            blockers.add(name.upper() + "_BLOCKED_CONTEXT")
    result["blockers"] = sorted(blockers)
    return result


def scoped_lock(lock, app, reference, expected_scope, artifactory_host):
    env = expected_scope["environment"]
    registry = sc.project_selection(reference, expected_scope=expected_scope)["registry"]
    sc.check(not validate_one(lock, env, app), "INVALID_LOCK")
    entries = list(lock["history"])
    if lock["image"]:
        entries.append(lock["image"])
    if entries:
        sc.check(lock["registry"] == registry and lock["image"], "REGISTRY_TRANSITION_REQUIRED")
    for item in entries:
        sc.assert_application_reference(item["ref"], reference=reference, expected_scope=expected_scope,
                                        purpose=app_config(app)["image_purpose"], artifactory_host=artifactory_host)
        sc.check(item["ref"].endswith("@" + item["digest"]), "DIGEST_MISMATCH")


def _read_chain(app):
    directory = ROOT / app_config(app)["release_dir"]
    locks, hashes = {}, {}
    for env in ENVIRONMENTS:
        locks[env], hashes[env] = sc.read_json(directory / (env + ".json"))
    sc.check(not validate(locks, app), "INVALID_RELEASE_CHAIN")
    return locks, hashes


def _inventory(directory):
    directory = sc.safe_path(directory)
    if not directory.exists():
        return None
    sc.check(directory.is_dir(), "RELEASE_DIRECTORY")
    files, pending = {}, [directory]
    while pending:
        for path in pending.pop().iterdir():
            sc.safe_path(path)
            if path.is_dir():
                pending.append(path)
                continue
            name = path.relative_to(directory).as_posix()
            sc.check(name not in files and len(files) < 512, "RELEASE_INVENTORY")
            files[name] = sc.sha(sc.read_bytes(path, 1024 * 1024))
            sc.check(len(sc._canonical(files)) <= sc.MAX_JSON, "RELEASE_INVENTORY_SIZE")
    return files


def _inventories(app, reference, scope, database):
    sc.validate_selection_reference(reference, expected_scope=scope)
    directory = ROOT / app_config(app)["release_dir"]
    trees = [_inventory(directory / kind / scope["environment"]) for kind in ("rendered", "generated")]
    sc.check(sum(len(tree or {}) for tree in trees) <= 512
             and len(sc._canonical(trees)) <= sc.MAX_JSON, "RELEASE_INVENTORY_SIZE")
    check_transition(app, reference, scope, database)
    return tuple(None if tree is None else sc.digest(tree) for tree in trees)


def _release_inputs(lock, settings, database, *, reference, expected_scope, artifactory_host=None,
                    proposed=None, chain=None, route_context=None, route_contract=None):
    """Bind actual file bytes separately from the parsed and proposed objects."""
    app, env = app_of(lock), expected_scope["environment"]
    locks, hashes = _read_chain(app) if chain is None else chain
    sc.check(sc.digest(lock) == sc.digest(locks[env]) and not validate(locks, app), "LOCK_GENERATION")
    scoped_lock(lock, app, reference, expected_scope, artifactory_host)
    target = proposed if proposed is not None else lock
    scoped_lock(target, app, reference, expected_scope, artifactory_host)
    sc.check(target["status"] == "RELEASED" and not validate({**locks, env: target}, app), "RELEASE_REQUIRED")
    if settings is not None:
        settings_for(env, settings, database, app, reference=reference, expected_scope=expected_scope)
    else:
        sc.check(proposed is not None, "SETTINGS_REQUIRED")
    sc.check(route_context is None or type(route_context) is dict, "ROUTE_CONTEXT")
    sc.check(route_contract is None or type(route_contract) is dict, "ROUTE_CONTRACT")
    if proposed is None or route_context is not None or route_contract is not None:
        projection = project_application(app, reference=reference, expected_scope=expected_scope,
                                         database=database, settings=settings, route_context=route_context,
                                         route_contract=route_contract)
        sc.check(not any(b.endswith("_BLOCKED_CONTEXT") or b == "STREAMING_ROUTE_REQUIRED"
                         for b in projection["blockers"]), "ROUTE_UNRESOLVED")
    rendered, generated = _inventories(app, reference, expected_scope, database)
    source = target.get("source")
    sc.check(env == "dev" or source is None, "PROMOTED_SOURCE")
    image = target["image"]
    common = sc.common_inputs(reference, expected_scope, app_config(app)["image_purpose"], artifactory_host)

    def optional(value):
        return None if value is None else sc.digest(value)

    return dict(**common, image_ref=image["ref"], artifact_digest=image["ref"].rsplit("@", 1)[1],
                lock_raw_sha256=hashes[env], lock_object_sha256=sc.digest(lock),
                proposed_lock_object_sha256=optional(proposed), chain_sha256=sc.digest(hashes),
                rendered_inventory_sha256=rendered, generated_inventory_sha256=generated, database=database,
                settings_sha256=optional(settings), route_context_sha256=optional(route_context),
                route_contract_sha256=optional(route_contract),
                build_source_commit=source["git_commit"] if env == "dev" else None,
                signature_identity=source["signature_identity"] if env == "dev" else None)


def mapping(lock, settings, database, **context):
    return _mapping("release-render", lock, settings, database, **context)


def _mapping(operation, lock, settings, database, *, reference=None, expected_scope=None, artifactory_host=None,
             route_context=None, route_contract=None, observation=None, now=None, evidence_documents=None, _chain=None,
             apm_observation=None, apm_documents=None):
    sc.check(operation in ("release-render", "release-generate", "release-substitutions"), "RENDER_OPERATION")
    selection = sc.validate_selection_reference(reference, expected_scope=expected_scope)["selection"]
    gitops = selection["or"]["gitops"]
    appdynamics_route = (route_context or {}).get("appdynamics_route")
    as_of_utc = (route_context or {}).get("as_of_utc")
    scoped_lock(lock, app_of(lock), reference, expected_scope, artifactory_host)
    sc.check(selection["and"]["trivy"], "SECURITY_SCAN_REQUIRED")
    if gitops == "flux_cd" or app_of(lock) == DEFAULT_APP:
        sc.check(selection["and"]["kustomize"], "KUSTOMIZE_REQUIRED")
    if not lock.get("image"):
        raise ReleaseError("not_released")
    app = app_of(lock)
    reviewed = settings_for(lock["environment"], settings, database, app, reference=reference, expected_scope=expected_scope)
    inputs = _release_inputs(lock, settings, database, reference=reference, expected_scope=expected_scope,
                             artifactory_host=artifactory_host, route_context=route_context,
                             route_contract=route_contract, chain=_chain)
    sc.require_trusted_selection(reference, expected_scope=expected_scope, operation=operation, app=app,
                                 purpose=app_config(app)["image_purpose"], operation_inputs=inputs,
                                 observation=observation, now=now, evidence_documents=evidence_documents)
    if app == DEFAULT_APP:
        reserved = {
            "apm", "route", "trace_route", "java_injection", "instrumentation_owner",
            "application_signals", "opentelemetry_adot", "adot_selected", "requires_adot",
            "candidate_paths", "selection", "selection_sha256", "gitops", "as_of_utc",
        }
        if any(key in reserved or key.startswith(("apm_", "appdynamics_", "datadog_", "dynatrace_",
                                                 "newrelic_", "splunk_", "otel_", "instrumentation_"))
               for key in reviewed):
            raise ReleaseError("apm_settings_override")
        projection = require_apm_materialization(
            selection, project=reviewed["project"], environment=lock["environment"], gitops=gitops,
            appdynamics_route=appdynamics_route, as_of_utc=as_of_utc,
            reference=reference, expected_scope=expected_scope, lock=lock, settings=settings,
            database=database, route_context=route_context, route_contract=route_contract,
            artifactory_host=artifactory_host, observation=apm_observation, now=now, evidence_documents=apm_documents, _chain=_chain,
        )
    values = dict(reviewed)
    if app == DEFAULT_APP:
        values["apm_java_injection"] = projection["java_injection"]
    values[app_config(app)["image_setting"]] = lock["image"]["ref"]
    return values


def configmap_name(lock, values):
    return app_config(app_of(lock))["substitutions_configmap"].replace("${project}", values["project"])


def substitutions(lock, settings, database, **context):
    return _substitutions("release-substitutions", lock, settings, database, **context)


def _substitutions(operation, lock, settings, database, **context):
    values = _mapping(operation, lock, settings, database, **context)
    sc.check(context["reference"]["selection"]["or"]["gitops"] == "flux_cd", "FLUX_REQUIRED")
    lines = ["# Generated by cicd/promotion/release_lock.py from releases/{}.json; do not edit.".format(lock["environment"]),
             "apiVersion: v1", "kind: ConfigMap", "metadata:",
             '  name: "{}"'.format(configmap_name(lock, values)), "  namespace: flux-system",
             "  annotations:",
             '    release.digest: "{}"'.format(lock["image"]["digest"]), "data:"]
    for key in sorted(values):
        lines.append("  {}: {}".format(key, json.dumps(values[key])))
    return "\n".join(lines) + "\n"


def substitute(text, values):
    """Substitute ${key} outside comment lines; an unknown key stops the render."""
    def one(match):
        key = match.group(1)
        if key not in values:
            raise ReleaseError("unresolved_placeholder:" + key)
        return values[key]
    return "".join(line if line.lstrip().startswith("#") else PLACEHOLDER.sub(one, line)
                   for line in text.splitlines(keepends=True))


def overlay_components(app_dir, environment):
    text = sc.read_bytes(Path(app_dir) / "overlays" / environment / "kustomization.yaml",
                         1024 * 1024).decode("utf-8")
    return re.findall(r"^\s*-\s*\.\./\.\./(components/[a-z0-9-]+)\s*$", text, re.M)


def generate(lock, settings, database, out_dir, **context):
    """Write the Flux release tree <release_dir>/generated/<env>/ (pass 11).

    kustomization.yaml lists only substitutions.yaml, so the "<project>-<app>-release"
    Kustomization applies exactly one ConfigMap in flux-system. It is regenerated in the
    same release pull request as the lock and the Argo CD rendered tree.
    """
    sc.check(sc.project_selection(context.get("reference"),
                                  expected_scope=context.get("expected_scope"))["kustomize"],
             "KUSTOMIZE_REQUIRED")
    text = _substitutions("release-generate", lock, settings, database, **context)
    require_output(lock, out_dir, "generated")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "substitutions.yaml").write_text(text)
    (out_dir / "kustomization.yaml").write_text(
        "# Generated by cicd/promotion/release_lock.py; do not edit.\n"
        "apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nresources:\n  - substitutions.yaml\n")
    return ["kustomization.yaml", "substitutions.yaml"]


def require_output(lock, out_dir, kind):
    allowed = ROOT / app_config(app_of(lock))["release_dir"] / kind / lock["environment"]
    sc.check(sc.safe_path(out_dir) == allowed, "OUTPUT_PATH_REFUSED")


def render_templates(app_dir, values, out_dir, *, reference=None, expected_scope=None, lock=None,
                     settings=None, database=False, **context):
    sc.check(lock is not None and app_of(lock) == "data-workloads" and settings is not None, "TEMPLATE_CONTEXT")
    sc.check(sc.project_selection(reference, expected_scope=expected_scope)["kustomize"],
             "KUSTOMIZE_REQUIRED")
    reviewed = settings_for(expected_scope["environment"], settings, database, "data-workloads",
                            reference=reference, expected_scope=expected_scope)
    expected = {**reviewed, app_config("data-workloads")["image_setting"]: lock["image"]["ref"]}
    sc.check(sc.digest(values) == sc.digest(expected), "TEMPLATE_VALUES")
    mapping(lock, settings, database, reference=reference, expected_scope=expected_scope, **context)
    config = app_config("data-workloads")
    sc.check(sc.safe_path(app_dir) == ROOT / config["app_dir"] and
             sc.safe_path(out_dir) == ROOT / config["release_dir"] / "rendered" / expected_scope["environment"],
             "DATA_PATH_REFUSED")
    path = Path(app_dir) / "dbt-cronjob.template.yaml"
    target = Path(out_dir) / "dbt-cronjob.yaml"
    content = substitute(path.read_text(), values)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    (target.parent / "kustomization.yaml").write_text(
        "apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nresources:\n  - dbt-cronjob.yaml\n")
    return [target.name, "kustomization.yaml"]


def check_transition(app, reference, expected_scope, database):
    env = expected_scope["environment"]
    config = app_config(app)
    root = ROOT / config["release_dir"]
    rendered, generated = root / "rendered" / env, root / "generated" / env
    v = reference["selection"]
    flux = v["or"]["gitops"] == "flux_cd"
    parts = component_paths(app, v, database)
    sc.safe_path(rendered)
    sc.safe_path(generated)
    if rendered.exists() or generated.exists():
        sc.check(rendered.is_dir() and generated.exists() == flux, "GITOPS_TRANSITION_REQUIRED")
        if flux:
            sc.check({p.name for p in generated.iterdir()} == {"kustomization.yaml", "substitutions.yaml"},
                     "STALE_SUBSTITUTIONS")
        expected = {"dbt-cronjob.yaml", "kustomization.yaml"}
        if app == DEFAULT_APP:
            sc.check(overlay_components(rendered, env) == parts, "COMPONENT_TRANSITION_REQUIRED")
            source = ROOT / config["app_dir"]
            expected = {str(path.relative_to(source)) for part in ("base", *parts, "overlays/" + env)
                        for path in sc.safe_path(source / part).rglob("*") if sc.safe_path(path).is_file() and path.suffix in (".yaml", ".yml")}
        sc.check({str(p.relative_to(rendered)) for p in rendered.rglob("*") if p.is_file()} == expected,
                 "STALE_RENDERED_TREE")


def render(app_dir, lock, settings, database, out_dir, **context):
    values = mapping(lock, settings, database, **context)
    app, env = app_of(lock), lock["environment"]
    reference, scope = context["reference"], context["expected_scope"]
    require_output(lock, out_dir, "rendered")
    check_transition(app, reference, scope, database)
    app_dir, out_dir = Path(app_dir), Path(out_dir)
    sc.check(sc.safe_path(app_dir) == ROOT / app_config(app)["app_dir"], "APP_PATH_REFUSED")
    if app_config(app)["render"] == "templates":
        return render_templates(app_dir, values, out_dir, lock=lock, settings=settings, database=database, **context)
    components = component_paths(app, reference["selection"], database)
    written = []
    for part in ("base", *components, "overlays/" + env):
        sc.check((app_dir / part).is_dir(), "MISSING_COMPONENT")
        for path in sorted((app_dir / part).rglob("*")):
            if path.is_file() and path.suffix in (".yaml", ".yml"):
                target = out_dir / path.relative_to(app_dir)
                content = path.read_text()
                if part == "overlays/" + env and path.name == "kustomization.yaml":
                    membership = "components:\n" + "".join("  - ../../" + name + "\n" for name in components)
                    content, count = re.subn(r"(?m)^components:\n(?:[ \t].*\n|\n)*", membership, content)
                    sc.check(count == 1, "OVERLAY_COMPONENTS_REQUIRED")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(substitute(content, values))
                written.append(str(target.relative_to(out_dir)))
    return written


def load_locks(lock_dir):
    return {e: json.loads((Path(lock_dir) / (e + ".json")).read_text()) for e in ENVIRONMENTS
            if (Path(lock_dir) / (e + ".json")).is_file()}


def candidate_change(locks, action, *, app, reference, expected_scope, artifactory_host=None,
                     image_ref=None, digest=None, source=None, database=False):
    env = expected_scope["environment"]
    sc.validate_selection_reference(reference, expected_scope=expected_scope)
    sc.check(not validate(locks, app), "INVALID_RELEASE_CHAIN")
    scoped_lock(locks[env], app, reference, expected_scope, artifactory_host)
    check_transition(app, reference, expected_scope, database)
    if action == "record":
        sc.assert_application_reference(image_ref, reference=reference, expected_scope=expected_scope,
                                        purpose=app_config(app)["image_purpose"], artifactory_host=artifactory_host)
        new = record(locks, env, image_ref, source if env == "dev" else None, app=app)
    else:
        sc.check(action == "rollback", "INVALID_ACTION")
        if env == "prod":
            previous = locks[env].get("history") or []
            sc.check(previous and previous[0].get("digest") == digest, "ROLLBACK_GENERATION")
            sc.assert_application_reference(
                previous[0]["ref"], reference=reference, expected_scope=expected_scope,
                purpose=app_config(app)["image_purpose"], artifactory_host=artifactory_host)
        new = rollback(locks, env, digest, app=app)
    scoped_lock(new, app, reference, expected_scope, artifactory_host)
    sc.check(not validate({**locks, env: new}, app), "INVALID_RELEASE_CHAIN")
    return new


def main(argv=None):
    parser = sc.Parser(allow_abbrev=False)
    parser.add_argument("--app", default=DEFAULT_APP, choices=sorted(APPS))
    parser.add_argument("--lock-dir")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    cp = sub.add_parser("check-paths")
    cp.add_argument("--environment", required=True, choices=ENVIRONMENTS)
    cp.add_argument("paths", nargs="*")
    for name in ("project", "candidate", "record", "rollback", "substitutions", "render", "generate"):
        cmd = sub.add_parser(name, allow_abbrev=False)
        sc.add_inputs(cmd)
        cmd.add_argument("--artifactory-host")
        cmd.add_argument("--database", action="store_true")
        cmd.add_argument("--route-context")
        cmd.add_argument("--route-contract")
        cmd.add_argument("--settings", required=name in ("render", "generate", "substitutions"))
        if name == "candidate":
            cmd.add_argument("--action", choices=("record", "rollback"), required=True)
        if name in ("record", "candidate"):
            cmd.add_argument("--image-ref", required=name == "record")
            cmd.add_argument("--git-commit")
            cmd.add_argument("--signature-identity")
        if name in ("rollback", "candidate"):
            cmd.add_argument("--digest", required=name == "rollback")
        if name == "render":
            cmd.add_argument("--app-dir")
        if name in ("render", "generate"):
            cmd.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        app, command = args.app, args.command
        config = app_config(app)
        directory = Path(args.lock_dir or config["release_dir"])
        if command == "check-paths":
            refused = check_paths(args.environment, args.paths, str(directory), app)
            print(json.dumps({"refused": refused}, indent=2))
            return 1 if refused or not args.paths else 0
        if command == "validate":
            errors = validate(load_locks(directory), app)
            print(json.dumps({"errors": errors}, indent=2))
            return 1 if errors else 0
        reference, scope = sc.inputs(args)
        sc.check(sc.safe_path(directory) == ROOT / config["release_dir"], "LOCK_PATH_REFUSED")
        settings = sc.read_json(args.settings)[0] if args.settings else None
        route = sc.read_json(args.route_context)[0] if args.route_context else None
        contract = sc.read_json(args.route_contract)[0] if args.route_contract else None
        context = dict(reference=reference, expected_scope=scope, artifactory_host=args.artifactory_host)
        projection = project_application(app, reference=reference, expected_scope=scope, settings=settings,
                                         database=args.database, route_context=route, route_contract=contract)
        if command == "project":
            print(json.dumps(projection, sort_keys=True))
            return 0
        chain = _read_chain(app)
        locks, _ = chain
        if command in ("candidate", "record", "rollback"):
            new = candidate_change(locks, getattr(args, "action", command), app=app, database=args.database,
                                   image_ref=getattr(args, "image_ref", None), digest=getattr(args, "digest", None),
                                   source={"git_commit": getattr(args, "git_commit", None) or "",
                                           "signature_identity": getattr(args, "signature_identity", None) or ""},
                                   **context)
            if command == "candidate":
                print(json.dumps(dict(projection, ref=new["image"]["ref"], digest=new["image"]["digest"]),
                                 sort_keys=True))
                return 0
            inputs = _release_inputs(locks[args.environment], settings, args.database, proposed=new, chain=chain,
                                     route_context=route, route_contract=contract, **context)
            sc.require_trusted_selection(reference, expected_scope=scope, operation="release-" + command,
                                         app=app, purpose=config["image_purpose"], operation_inputs=inputs)
            sc.check(projection["activation_permitted"], "RELEASE_BLOCKED")
            (directory / (args.environment + ".json")).write_text(json.dumps(new, indent=2) + "\n")
            return 0
        lock = locks[args.environment]
        context.update(route_context=route, route_contract=contract, _chain=chain)
        if command == "substitutions":
            sys.stdout.write(substitutions(lock, settings, args.database, **context))
        elif command == "generate":
            print(json.dumps(generate(lock, settings, args.database, args.out, **context)))
        else:
            print(json.dumps(render(args.app_dir or config["app_dir"], lock, settings, args.database,
                                    args.out, **context)))
        return 0
    except (ValueError, KeyError, TypeError, OSError, AttributeError):
        print("RELEASE_REFUSED", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
