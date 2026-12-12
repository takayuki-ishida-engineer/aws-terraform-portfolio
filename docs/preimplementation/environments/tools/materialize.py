#!/usr/bin/env python3
"""Materialize STG or PROD root candidates from the DEV roots (design tool only).

The output goes to a directory OUTSIDE the repository: committing new
infra/services/<env>/ configurations needs the CI impact map, expected counts and
catalog changes of an authorized task. Nothing here runs Terraform, reads State or
contacts AWS.

    python3 -I docs/preimplementation/environments/tools/materialize.py \
        --environment stg --out /path/outside/repo

For every root in environments.json apply_order the tool copies the DEV root (minus
the skip list), applies the generic and path-specific rewrites, replaces backend.tf
with an empty S3 backend, writes backend.s3.tfbackend.example from the catalog key
template and records every remaining "dev" token in MANIFEST.json for review. It
fails if a configured rewrite no longer matches its source text.

generated_files adds files derived at generation time. Kind "image_lock" reads the
reviewed DEV image lock (read only; the lock is a protected file) and writes an
environment copy whose registry repository template names the target environment, so
the digests are never duplicated in the repository and cannot drift.
"""
import argparse
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
MODEL = HERE.parent / "environments.json"
DEV_TOKEN = re.compile(r'"dev"|-dev-|/dev/|\bDEV\b')
BACKEND_TF = """# Materialized {environment} root (docs/preimplementation/environments/). The S3 backend
# is required for {environment}; every setting lives in the untracked
# backend.s3.tfbackend (copy backend.s3.tfbackend.example).
terraform {
  backend "s3" {}
}
"""


def load_model(path=MODEL):
    model = json.loads(Path(path).read_text())
    if model.get("schema") != "preimplementation-environments/v1":
        raise SystemExit("unexpected model schema")
    return model


def fmt(text, environment):
    return text.replace("{environment}", environment).replace("{ENVIRONMENT}", environment.upper())


def tfbackend(model, environment, root):
    state = model["state"]
    values = {
        "bucket": state["bucket_template"].format(project="project", environment=environment),
        "key": state["key_template"].format(project="project", environment=environment, region=model["region"], root=root),
        "region": model["region"],
        "use_lockfile": "true" if state["use_lockfile"] else "false",
        "encrypt": "true" if state["encrypt"] else "false",
        "kms_key_id": f"<{environment}-state-kms-key-arn>",
    }
    lines = [
        f"# Copy to backend.s3.tfbackend (untracked) and replace \"project\" and every <placeholder>.",
        "# Never put credentials, a profile or a role ARN here.",
    ]
    for name in model["environments"][environment]["tfbackend_settings"]:
        value = values[name]
        quoted = value if value in ("true", "false") else f'"{value}"'
        lines.append(f"{name.ljust(12)} = {quoted}")
    return "\n".join(lines) + "\n"


def tracked_files(repo, root_dir):
    """Git-tracked files of one root, so untracked local values never leave the checkout."""
    out = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--", str(root_dir.relative_to(repo))],
                         check=True, capture_output=True).stdout
    return sorted(repo / p for p in out.decode().split("\0") if p)


def skipped(rel, skip):
    return any(part in skip for part in rel.parts) or any(fnmatch.fnmatch(rel.name, s) for s in skip)


DEV_REPOSITORY = "${project}-dev-ecr-${purpose}"


def image_lock_for(repo, source, environment):
    lock = json.loads((repo / source).read_text())
    if lock.get("lock_version") != 1 or lock.get("registry", {}).get("repository") != DEV_REPOSITORY:
        raise SystemExit("image lock contract changed: review generated_files before materializing")
    lock["registry"]["repository"] = "${project}-" + environment + "-ecr-${purpose}"
    lock["description"] = (f"Materialized {environment} copy of {source} (generated; digests unchanged). "
                           "The original description follows. " + lock["description"])
    return json.dumps(lock, indent=2) + "\n"


def materialize(environment, out, model=None, repo=REPO):
    model = model or load_model()
    if environment not in model["environments"] or environment == model["source_environment"]:
        raise SystemExit(f"environment must be one of {sorted(set(model['environments']) - {model['source_environment']})}")
    out = Path(out).resolve()
    repo = Path(repo).resolve()
    if out == repo or repo in out.parents:
        raise SystemExit("refused: write the candidate outside the repository")
    source = repo / model["source_services_dir"]
    catalog = {r["root_id"]: r for r in json.loads((repo / model["catalog"]).read_text())["roots"]}
    target = out / "infra" / "services" / environment / model["region"]
    if target.exists():
        raise SystemExit(f"refused: {target} already exists")
    manifest = {"environment": environment, "roots": {}, "review": list(model["manual_review_markers"])}
    used_rules = set()
    for root in model["apply_order"]:
        src = source / root
        if not src.is_dir():
            raise SystemExit(f"missing DEV root {root}")
        files = {}
        binaries = {}
        for path in tracked_files(repo, src):
            rel = path.relative_to(src)
            if skipped(rel, model["skip"]):
                continue
            raw = path.read_bytes()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                binaries[rel.as_posix()] = raw
                continue
            for i, rule in enumerate(model["rewrites"]):
                if fnmatch.fnmatch(rel.name, rule["files"]) and rule["from"] in text:
                    text = text.replace(rule["from"], fmt(rule["to"], environment))
                    used_rules.add(("g", i))
            for i, rule in enumerate(model["path_rewrites"]):
                if rule["path"] != f"{root}/{rel.as_posix()}" or environment not in rule["environments"]:
                    continue
                if "replace_with" in rule:
                    text = (repo / fmt(rule["replace_with"], environment)).read_text()
                else:
                    if text.count(rule["from"]) != 1:
                        raise SystemExit(f"path rewrite no longer matches: {rule['path']}")
                    text = text.replace(rule["from"], fmt(rule["to"], environment))
                used_rules.add(("p", i))
            if rel.as_posix() == "backend.tf":
                text = fmt(BACKEND_TF, environment)
            files[rel.as_posix()] = text
        for rule in model.get("generated_files", []):
            if rule["root"] != root or environment not in rule["environments"]:
                continue
            if rule["kind"] != "image_lock":
                raise SystemExit(f"unknown generated file kind: {rule['kind']}")
            files[rule["path"]] = image_lock_for(repo, rule["source"], environment)
        entry = catalog.get(root)
        if root != "tfstate":
            files["backend.s3.tfbackend.example"] = tfbackend(model, environment, root)
        for rel, text in files.items():
            dst = target / root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text)
        for rel, raw in binaries.items():
            dst = target / root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(raw)
        remaining = sorted({f"{rel}:{n}" for rel, text in files.items()
                            for n, line in enumerate(text.splitlines(), 1) if DEV_TOKEN.search(line)})
        manifest["roots"][root] = {
            "catalog": bool(entry),
            "catalog_backend_modes": entry["backend_modes"] if entry else ["LOCAL"],
            "files": dict(sorted({**{rel: hashlib.sha256(text.encode()).hexdigest() for rel, text in files.items()},
                                  **{rel: hashlib.sha256(raw).hexdigest() for rel, raw in binaries.items()}}.items())),
            "remaining_dev_tokens": remaining,
        }
    for kind, rules in (("p", model["path_rewrites"]),):
        for i, rule in enumerate(rules):
            if environment in rule["environments"] and (kind, i) not in used_rules:
                raise SystemExit(f"path rewrite unused: {rule['path']}")
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--environment", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    manifest = materialize(args.environment, args.out)
    open_items = sum(len(r["remaining_dev_tokens"]) for r in manifest["roots"].values())
    print(f"materialized {len(manifest['roots'])} {args.environment} roots; {open_items} lines need review (MANIFEST.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
