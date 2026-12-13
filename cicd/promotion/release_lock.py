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
- References are digest-pinned; tags are refused. history keeps at most 10 releases.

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
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import promote  # noqa: E402

APPS_FILE = Path(__file__).resolve().parent / "apps.json"
APPS = json.loads(APPS_FILE.read_text())["apps"]
DEFAULT_APP = "sample-api"
SCHEMA = APPS[DEFAULT_APP]["schema"]
ENVIRONMENTS = ("dev", "stg", "prod")
ORDER = promote.ORDER
HISTORY_LIMIT = 10
COMMIT = re.compile(r"^[0-9a-f]{40}$")
PLACEHOLDER = re.compile(r"\$\{([a-z_][a-z0-9_]*)\}")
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
        if lock.get("status") != "NOT_RELEASED" or lock.get("promoted_from") is not None:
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
    for item in lock.get("history", []):
        try:
            _, hm = parse_ref(item.get("ref"))
            if hm["environment"] != environment or item.get("digest") != hm["digest"]:
                errors.append("history_entry")
        except ReleaseError:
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


def released_digests(lock):
    digests = set()
    if lock and lock.get("image"):
        digests.add(lock["image"].get("digest"))
    for item in (lock or {}).get("history", []):
        digests.add(item.get("digest"))
    return digests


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
            if lock["image"].get("digest") not in released_digests(locks.get(lower)):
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
    """Return a new lock for environment with ref released; the old image moves to history."""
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


def settings_for(environment, settings, database, app=DEFAULT_APP):
    config = app_config(app)
    if database and not config["settings_database"]:
        raise ReleaseError("database_flag_not_supported_for_app")
    required = tuple(config["settings_required"]) + (tuple(config["settings_database"]) if database else ())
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
    return settings


ROOT = Path(__file__).resolve().parents[2]
APM_DIR = "kubernetes/gitops/alternatives/apm"
# Fixed candidate sources only. No route supplies a selection default.
APM_ROUTES = {
    "cloudwatch_application_signals": (
        "aws_application_signals", "true", "aws_application_signals",
        ("kubernetes/addons/cloudwatch-observability/m2a-selection.json",),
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
        "java_injection": injection, "trace_route": route, "candidate_paths": paths,
        "requires_adot": requires_adot, "adot_selected": adot_selected,
        "application_signals": apm == "cloudwatch_application_signals",
        "datadog_agent_required": apm == "datadog",
        "datadog_siem_selected": choices["siem"] == "datadog_cloud_siem",
        "appdynamics_route": appdynamics_route, "appdynamics_sizing": sizing, "blockers": blockers,
    }


def require_apm_materialization(selection, *, project, environment, gitops, appdynamics_route=None, as_of_utc=None):
    """B09/B10 must bind source, scope, generation, release and readiness before returning a projection."""
    if selection is None:
        raise ReleaseError("apm_selection_required")
    resolve_apm_candidate(selection, project=project, environment=environment, gitops=gitops,
                          appdynamics_route=appdynamics_route, as_of_utc=as_of_utc)
    # A new generator cannot prevent Flux from reconciling a stale release ConfigMap.
    raise ReleaseError("apm_trusted_handoff_not_implemented")


def mapping(lock, settings, database, *, selection=None, gitops=None, appdynamics_route=None, as_of_utc=None):
    if not lock.get("image"):
        raise ReleaseError("not_released")
    app = app_of(lock)
    reviewed = settings_for(lock["environment"], settings, database, app)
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
        )
    values = dict(reviewed)
    if app == DEFAULT_APP:
        values["apm_java_injection"] = projection["java_injection"]
    values[app_config(app)["image_setting"]] = lock["image"]["ref"]
    return values


def configmap_name(lock, values):
    return app_config(app_of(lock))["substitutions_configmap"].replace("${project}", values["project"])


def substitutions(lock, settings, database):
    values = mapping(lock, settings, database)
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
    text = (Path(app_dir) / "overlays" / environment / "kustomization.yaml").read_text()
    return re.findall(r"^\s*-\s*\.\./\.\./(components/[a-z0-9-]+)\s*$", text, re.M)


def generate(lock, settings, database, out_dir):
    """Write the Flux release tree <release_dir>/generated/<env>/ (pass 11).

    kustomization.yaml lists only substitutions.yaml, so the "<project>-<app>-release"
    Kustomization applies exactly one ConfigMap in flux-system. It is regenerated in the
    same release pull request as the lock and the Argo CD rendered tree.
    """
    text = substitutions(lock, settings, database)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "substitutions.yaml").write_text(text)
    (out_dir / "kustomization.yaml").write_text(
        "# Generated by cicd/promotion/release_lock.py; do not edit.\n"
        "apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nresources:\n  - substitutions.yaml\n")
    return ["kustomization.yaml", "substitutions.yaml"]


def render_templates(app_dir, values, out_dir):
    """Data workloads (pass 11): every *.template.yaml of the app directory, substituted."""
    written = []
    for path in sorted(Path(app_dir).glob("*.template.yaml")):
        target = Path(out_dir) / path.name.replace(".template.yaml", ".yaml")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(substitute(path.read_text(), values))
        written.append(target.name)
    if not written:
        raise ReleaseError("no_templates")
    return written


def render(app_dir, lock, settings, database, out_dir):
    """Write base, the overlay's components and overlays/<env> with every ${key} substituted."""
    values = mapping(lock, settings, database)
    if app_config(app_of(lock))["render"] == "templates":
        return render_templates(app_dir, values, out_dir)
    app_dir, out_dir = Path(app_dir), Path(out_dir)
    components = overlay_components(app_dir, lock["environment"])
    if database != ("components/database-iam" in components):
        raise ReleaseError("database_flag_does_not_match_overlay")
    written = []
    for part in ("base", *components, "overlays/" + lock["environment"]):
        for path in sorted((app_dir / part).rglob("*")):
            if path.is_file() and path.suffix in (".yaml", ".yml"):
                target = out_dir / path.relative_to(app_dir)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(substitute(path.read_text(), values))
                written.append(str(target.relative_to(out_dir)))
    return written


def load_locks(lock_dir):
    return {e: json.loads((Path(lock_dir) / (e + ".json")).read_text()) for e in ENVIRONMENTS
            if (Path(lock_dir) / (e + ".json")).is_file()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--app", default=DEFAULT_APP, choices=sorted(APPS))
    parser.add_argument("--lock-dir", default=None, help="defaults to the application's release_dir")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    rec = sub.add_parser("record")
    rec.add_argument("--environment", required=True, choices=ENVIRONMENTS)
    rec.add_argument("--image-ref", required=True)
    rec.add_argument("--git-commit")
    rec.add_argument("--signature-identity")
    rb = sub.add_parser("rollback")
    rb.add_argument("--environment", required=True, choices=ENVIRONMENTS)
    rb.add_argument("--digest", required=True)
    cp = sub.add_parser("check-paths")
    cp.add_argument("--environment", required=True, choices=ENVIRONMENTS)
    cp.add_argument("paths", nargs="*", help="changed repository paths (git diff --name-only)")
    for name in ("substitutions", "render", "generate"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--environment", required=True, choices=ENVIRONMENTS)
        cmd.add_argument("--settings", required=True, help="reviewed non-secret settings JSON (settings.example.json)")
        cmd.add_argument("--database", action="store_true", help="overlay includes components/database-iam")
        if name == "render":
            cmd.add_argument("--app-dir", default=None, help="defaults to the application's app_dir")
        if name in ("render", "generate"):
            cmd.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        config = app_config(args.app)
        args.lock_dir = args.lock_dir or config["release_dir"]
        locks = load_locks(args.lock_dir)
        for environment, lock in locks.items():
            if lock.get("schema") != config["schema"]:
                raise ReleaseError(environment + ":lock_belongs_to_another_application")
        if args.command == "validate":
            errors = validate(locks, args.app)
            print(json.dumps({"errors": errors}, indent=2))
            return 1 if errors else 0
        if args.command == "record":
            source = None
            if args.environment == "dev":
                source = {"git_commit": args.git_commit or "", "signature_identity": args.signature_identity or ""}
            new = record(locks, args.environment, args.image_ref, source, app=args.app)
            (Path(args.lock_dir) / (args.environment + ".json")).write_text(json.dumps(new, indent=2) + "\n")
            print(json.dumps(new, indent=2))
            return 0
        if args.command == "rollback":
            new = rollback(locks, args.environment, args.digest, app=args.app)
            (Path(args.lock_dir) / (args.environment + ".json")).write_text(json.dumps(new, indent=2) + "\n")
            print(json.dumps(new, indent=2))
            return 0
        if args.command == "check-paths":
            refused = check_paths(args.environment, args.paths, args.lock_dir, args.app)
            print(json.dumps({"refused": refused}, indent=2))
            return 1 if refused or not args.paths else 0
        settings = json.loads(Path(args.settings).read_text())
        lock = locks[args.environment]
        if args.command == "substitutions":
            sys.stdout.write(substitutions(lock, settings, args.database))
        elif args.command == "generate":
            print(json.dumps(generate(lock, settings, args.database, args.out), indent=2))
        else:
            print(json.dumps(render(args.app_dir or config["app_dir"], lock, settings, args.database, args.out), indent=2))
        return 0
    except (ReleaseError, KeyError) as error:
        print("Stopped: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
