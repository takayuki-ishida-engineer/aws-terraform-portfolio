#!/usr/bin/env python3
"""Environment release locks for the sample application (pre-implementation pass 8, unverified).

One reviewed JSON lock per environment, kubernetes/apps/sample-api/releases/<env>.json,
records the image digest that environment runs, where it came from and the previous
releases. It is the Git change that Argo CD or Flux reconciles (chain step 7, 9, 11) and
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
                workflow runs it on the staged diff before it opens the pull request
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import promote  # noqa: E402

SCHEMA = "sample-api-release/v1"
ENVIRONMENTS = ("dev", "stg", "prod")
ORDER = promote.ORDER
HISTORY_LIMIT = 10
COMMIT = re.compile(r"^[0-9a-f]{40}$")
PLACEHOLDER = re.compile(r"\$\{([a-z_][a-z0-9_]*)\}")
SETTINGS_REQUIRED = ("project", "vpc_cidr", "backend_hostname", "trust_domain", "app_secret_arn",
                     "prometheus_release", "prometheus_namespace")
DATABASE_SETTINGS = ("db_host", "db_name", "db_user")
SECRET_LIKE = re.compile(r"(?i)(password|passwd|secret_value|token|private_key|BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16})")


class ReleaseError(ValueError):
    pass


def parse_ref(ref):
    """Return (registry, match) for a digest-pinned ECR or Artifactory reference."""
    m = promote.REF.fullmatch(ref or "")
    if m:
        return "ecr", m
    m = promote.ARTIFACTORY_REF.fullmatch(ref or "")
    if m:
        return "artifactory", m
    raise ReleaseError("image_ref_not_digest_pinned:" + str(ref))


def empty(environment, purpose="synthetic-app", registry="ecr"):
    return {"schema": SCHEMA, "status": "NOT_RELEASED", "environment": environment, "registry": registry,
            "purpose": purpose, "image": None, "promoted_from": None, "source": None, "history": []}


def validate_one(lock, environment):
    errors = []
    if lock.get("schema") != SCHEMA:
        errors.append("schema")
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


def validate(locks):
    """locks: {environment: lock}. Returns a sorted list of error strings."""
    errors = []
    for environment in ENVIRONMENTS:
        lock = locks.get(environment)
        if lock is None:
            errors.append(environment + ":missing")
            continue
        errors += [environment + ":" + e for e in validate_one(lock, environment)]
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


def record(locks, environment, ref, source=None, now=None):
    """Return a new lock for environment with ref released; the old image moves to history."""
    if environment not in ENVIRONMENTS:
        raise ReleaseError("environment")
    registry, m = parse_ref(ref)
    current = locks.get(environment) or empty(environment, m["purpose"], registry)
    released_at = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    history = list(current.get("history", []))
    if current.get("image"):
        if current["image"]["digest"] == m["digest"]:
            raise ReleaseError("already_released")
        history.insert(0, history_entry(current))
    new = {"schema": SCHEMA, "status": "RELEASED", "environment": environment, "registry": registry,
           "purpose": m["purpose"], "image": {"ref": ref, "digest": m["digest"], "released_at": released_at},
           "promoted_from": None if environment == "dev" else {"environment": ORDER[environment], "digest": m["digest"]},
           "source": source if environment == "dev" else None, "history": history[:HISTORY_LIMIT]}
    candidate = dict(locks)
    candidate[environment] = new
    problems = [e for e in validate(candidate) if e.startswith(environment + ":")]
    if problems:
        raise ReleaseError(",".join(problems))
    return new


def rollback(locks, environment, digest, now=None):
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
    new = {"schema": SCHEMA, "status": "RELEASED", "environment": environment, "registry": current["registry"],
           "purpose": current["purpose"], "image": {"ref": target["ref"], "digest": digest, "released_at": released_at},
           "promoted_from": None if environment == "dev" else {"environment": ORDER[environment], "digest": digest},
           "source": source, "history": history[:HISTORY_LIMIT]}
    candidate = dict(locks)
    candidate[environment] = new
    problems = [e for e in validate(candidate) if e.startswith(environment + ":")]
    if problems:
        raise ReleaseError(",".join(problems))
    return new


def check_paths(environment, paths, lock_dir="kubernetes/apps/sample-api/releases"):
    """Return the paths a release change for environment may not touch (empty: allowed)."""
    if environment not in ENVIRONMENTS:
        raise ReleaseError("environment")
    lock_file = lock_dir + "/" + environment + ".json"
    rendered = lock_dir + "/rendered/" + environment + "/"
    refused = []
    for path in paths:
        parts = path.split("/")
        if not path or path.startswith("/") or any(part in ("", ".", "..") for part in parts):
            refused.append(path)
        elif path != lock_file and not (path.startswith(rendered) and path.endswith((".yaml", ".yml"))):
            refused.append(path)
    return sorted(refused)


def settings_for(environment, settings, database):
    missing = [k for k in SETTINGS_REQUIRED + (DATABASE_SETTINGS if database else ()) if not settings.get(k)]
    if missing:
        raise ReleaseError("settings_missing:" + ",".join(missing))
    for key, value in settings.items():
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", key) or not isinstance(value, str) or "\n" in value or SECRET_LIKE.search(value) or SECRET_LIKE.search(key):
            raise ReleaseError("settings_value_refused:" + key)
    return settings


def mapping(lock, settings, database):
    if not lock.get("image"):
        raise ReleaseError("not_released")
    values = dict(settings_for(lock["environment"], settings, database))
    values["app_image"] = lock["image"]["ref"]
    return values


def substitutions(lock, settings, database):
    values = mapping(lock, settings, database)
    lines = ["# Generated by cicd/promotion/release_lock.py from releases/{}.json; do not edit.".format(lock["environment"]),
             "apiVersion: v1", "kind: ConfigMap", "metadata:",
             '  name: "{}-app-substitutions"'.format(values["project"]), "  namespace: flux-system",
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


def render(app_dir, lock, settings, database, out_dir):
    """Write base, the overlay's components and overlays/<env> with every ${key} substituted."""
    values = mapping(lock, settings, database)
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
    parser.add_argument("--lock-dir", default="kubernetes/apps/sample-api/releases")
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
    for name in ("substitutions", "render"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--environment", required=True, choices=ENVIRONMENTS)
        cmd.add_argument("--settings", required=True, help="reviewed non-secret settings JSON (settings.example.json)")
        cmd.add_argument("--database", action="store_true", help="overlay includes components/database-iam")
        if name == "render":
            cmd.add_argument("--app-dir", default="kubernetes/apps/sample-api")
            cmd.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        locks = load_locks(args.lock_dir)
        if args.command == "validate":
            errors = validate(locks)
            print(json.dumps({"errors": errors}, indent=2))
            return 1 if errors else 0
        if args.command == "record":
            source = None
            if args.environment == "dev":
                source = {"git_commit": args.git_commit or "", "signature_identity": args.signature_identity or ""}
            new = record(locks, args.environment, args.image_ref, source)
            (Path(args.lock_dir) / (args.environment + ".json")).write_text(json.dumps(new, indent=2) + "\n")
            print(json.dumps(new, indent=2))
            return 0
        if args.command == "rollback":
            new = rollback(locks, args.environment, args.digest)
            (Path(args.lock_dir) / (args.environment + ".json")).write_text(json.dumps(new, indent=2) + "\n")
            print(json.dumps(new, indent=2))
            return 0
        if args.command == "check-paths":
            refused = check_paths(args.environment, args.paths, args.lock_dir)
            print(json.dumps({"refused": refused}, indent=2))
            return 1 if refused or not args.paths else 0
        settings = json.loads(Path(args.settings).read_text())
        lock = locks[args.environment]
        if args.command == "substitutions":
            sys.stdout.write(substitutions(lock, settings, args.database))
        else:
            print(json.dumps(render(args.app_dir, lock, settings, args.database, args.out), indent=2))
        return 0
    except (ReleaseError, KeyError) as error:
        print("Stopped: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
