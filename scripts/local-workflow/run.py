#!/usr/bin/env python3
"""Run a local DEV plan, apply or destroy for one root behind the preflight.

Workstation only (docs/deployment-configuration.md section 2): never in CI,
Codex Cloud, a Claude Code cloud session or any other automation; it refuses
to start there. The operator's own AWS CLI credentials are used by Terraform
and the read-only preflight; this script never reads them.

Sequence: terraform init (committed lock, read-only) -> offline and live
preflight -> saved plan -> typed confirmation (apply/destroy) -> apply of that
exact saved plan. An operation-private plan outside the Git worktree is removed
when the operation exits. Apply consumes a sealed snapshot of the approved bytes.

`publish-artifact` (serverless-api, finding F2) creates the artifact bucket with
a targeted plan, uploads the committed function/function.zip and writes the
returned object version into local.auto.tfvars; then run `apply`.

With the optional S3 backend (an untracked backend_override.tf and
backend.s3.tfbackend in the root), init passes the backend settings, and
`migrate-state` moves the root's existing local State into the bucket after
the same checks (Terraform asks before copying).

Apply roots in this order: tfstate (only for the S3 backend), network,
registry, platform, developer-access, then serverless-api and api. Destroy in
the reverse order.
Cross-root hand-off is still manual (platform needs the network output in its
local.auto.tfvars).

The separate offline-mock command covers the 13 nonlegacy DEV roots using the
reviewed infrastructure tree, fixed Terraform and provider files, and a
disposable plan-only mock workspace.
"""
import argparse
import hashlib
import re
import signal
import stat
import uuid
import zipfile
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
if sys.platform == "linux":
    import fcntl

    # Linux UAPI (linux/fcntl.h). Some Python builds omit these constants
    # even though the kernel implements file sealing.
    F_ADD_SEALS = getattr(fcntl, "F_ADD_SEALS", 1033)
    F_GET_SEALS = getattr(fcntl, "F_GET_SEALS", 1034)
    REQUIRED_PLAN_SEALS = (getattr(fcntl, "F_SEAL_SEAL", 0x0001) |
                           getattr(fcntl, "F_SEAL_SHRINK", 0x0002) |
                           getattr(fcntl, "F_SEAL_GROW", 0x0004) |
                           getattr(fcntl, "F_SEAL_WRITE", 0x0008))

import handoff  # noqa: E402
import preflight  # noqa: E402

PLAN_FILE = "dev-local.tfplan"
PLAN_RUNTIME_PARENT = Path("/tmp")
ARTIFACT_FILE = "function/function.zip"
# Findings expected before the first upload: the version does not exist yet.
ARTIFACT_PENDING = {"placeholder:artifact_object_version", "local_value_missing:artifact_object_version"}
# Targeted bootstrap is not an authorization for a whole-root apply.
ARTIFACT_ADDRESSES = frozenset("module.artifact_bucket." + name for name in (
    "aws_s3_bucket.this", "aws_s3_bucket_ownership_controls.this", "aws_s3_bucket_policy.this",
    "aws_s3_bucket_public_access_block.this", "aws_s3_bucket_server_side_encryption_configuration.this",
    "aws_s3_bucket_versioning.this"))


# GUARD-01: runtime binding helpers. Never promote a design fixture to execution.
# The operator must obtain the approval record and its canonical digest independently.
BINDING_FIELDS = ("root", "action", "scope", "backend_kind", "backend_identity",
                  "state_presence", "state_lineage", "state_serial", "plan_sha256",
                  "effective_input_sha256", "provider_lock_sha256", "source_commit",
                  "source_tree", "addresses_sha256")


@contextmanager
def _operation_file(directory, name, *, marker=False):
    preflight.require(directory.resolve(strict=True) == directory, "operation_directory")
    if marker:
        preflight._safe_directory(directory)
    parent = directory.lstat()
    dfd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        def stable():
            preflight.require(os.path.samestat(parent, os.fstat(dfd)) and os.path.samestat(parent, directory.lstat())
                              and directory.resolve(strict=True) == directory
                              and parent.st_uid == os.getuid() and not parent.st_mode & 0o022
                              and (marker or stat.S_IMODE(parent.st_mode) == 0o700), "operation_directory")

        stable()
        try:
            prior = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        except FileNotFoundError:
            prior = None
        flags = os.O_NOFOLLOW | os.O_NONBLOCK | os.O_RDWR
        if prior is None:
            flags |= os.O_CREAT | os.O_EXCL
        else:
            preflight.require(not marker and stat.S_ISREG(prior.st_mode), "unsafe_operation_file")
        fd = os.open(name, flags, 0o600, dir_fd=dfd)
        try:
            owned = os.fstat(fd)

            def check():
                stable()
                current = os.fstat(fd)
                preflight.require(os.path.samestat(owned, current) and stat.S_ISREG(current.st_mode)
                                  and current.st_uid == os.getuid() and stat.S_IMODE(current.st_mode) == 0o600
                                  and current.st_nlink == 1 and (prior is None or os.path.samestat(prior, current))
                                  and os.path.samestat(current, os.stat(name, dir_fd=dfd, follow_symlinks=False)),
                                  "unsafe_operation_file")

            check()
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            check()
            if marker:
                preflight.require(os.write(fd, (uuid.uuid4().hex + "\n").encode()) == 33, "marker_write")
            try:
                yield check
            finally:
                check()
                if marker:
                    os.unlink(name, dir_fd=dfd)
        finally:
            os.close(fd)
    finally:
        os.close(dfd)


@contextmanager
def guarded_plan_operation(root):
    plan, marker = root / PLAN_FILE, root / "dev-local.guard.tfplan"

    def clear():
        for path in (marker, plan):
            preflight.require(not preflight.git_state_findings(root, path, "plan"), "plan_not_ignored")
        preflight.require(not plan.exists() and not plan.is_symlink(), "existing_plan_or_operation")

    clear()
    old_umask = os.umask(0o077)
    try:
        with _operation_file(root, marker.name, marker=True) as check:
            def check_marker():
                clear()
                check()
            check_marker()
            try:
                yield check_marker
            finally:
                check_marker()
    finally:
        os.umask(old_umask)


@contextmanager
def interruptible_operation():
    """Unwind the private workspace on normal SIGTERM delivery."""
    def stop(_signum, _frame):
        raise preflight.Rejected("operation_interrupted")

    previous = signal.signal(signal.SIGTERM, stop)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


def private_plan_runtime(root):
    preflight.require(sys.platform == "linux" and hasattr(os, "memfd_create") and
                      Path("/proc/self/fd").is_dir(), "private_plan_platform_unsupported")
    directory = PLAN_RUNTIME_PARENT / f"aws-portfolio-plans-{os.getuid()}"
    try:
        directory.mkdir(mode=0o700, exist_ok=True)
        info = directory.lstat()
    except OSError:
        raise preflight.Rejected("unsafe_plan_runtime") from None
    preflight.require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and
                      stat.S_IMODE(info.st_mode) == 0o700, "unsafe_plan_runtime")
    preflight.require(not directory.resolve().is_relative_to(preflight.git_work_tree(root).resolve()),
                      "plan_runtime_inside_worktree")
    return directory


@contextmanager
def lock_state_slot(directory, slot):
    """Keep the location-keyed inode across operations."""
    with _operation_file(directory, preflight.canonical(slot) + ".lock"):
        yield


@contextmanager
def owned_state_slots(root, backend, directory):
    # Scope the lock by storage location alone. A different declared account,
    # root alias, action or changing State serial must not split one lock.
    path = str((root / "terraform.tfstate").resolve())
    with lock_state_slot(directory, ("LOCAL", path)):
        if backend is None:
            yield
        else:
            with lock_state_slot(directory, ("S3", backend["bucket"], backend["key"])):
                yield


@contextmanager
def private_plan(directory, operation):
    with TemporaryDirectory(prefix=operation + "-", dir=directory) as folder:
        yield Path(folder) / "approved.tfplan"


def locked_plan_scope(root_name, root, backend, env):
    account = preflight.local_value(root, "aws_account_id")
    preflight.require(isinstance(account, str) and re.fullmatch(r"[0-9]{12}", account) and
                      account not in preflight.PLACEHOLDER_ACCOUNTS, "plan_lock_account")
    values = {"aws_account_id": account, "project": preflight.local_value(root, "project")}
    initialized, kind, identity = preflight.verified_backend(root, root_name, values, env)
    preflight.require(initialized == backend, "plan_lock_scope_changed")
    return root_name, account, kind, identity

def require_locked_plan_scope(observation, expected):
    actual = (observation["root"], observation["scope"]["account_id"], observation["backend_kind"],
              observation["backend_identity"])
    preflight.require(actual == expected, "plan_lock_scope_changed")


@contextmanager
def sealed_plan(plan, expected_digest):
    """Hash the exact immutable bytes inherited by the apply executable."""
    try:
        fd = os.memfd_create("portfolio-approved-plan", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    except OSError:
        raise preflight.Rejected("private_plan_snapshot_failed") from None
    try:
        try:
            source = os.open(plan, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(source, "rb") as stream, os.fdopen(os.dup(fd), "w+b") as snapshot:
                info = os.fstat(stream.fileno())
                preflight.require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and
                                  not info.st_mode & 0o077 and info.st_nlink == 1, "unsafe_private_plan")
                while block := stream.read(1024 * 1024):
                    snapshot.write(block)
                snapshot.flush()
                fcntl.fcntl(fd, F_ADD_SEALS, REQUIRED_PLAN_SEALS)
                applied = fcntl.fcntl(fd, F_GET_SEALS)
                preflight.require(applied & REQUIRED_PLAN_SEALS == REQUIRED_PLAN_SEALS, "private_plan_snapshot_unsealed")
                snapshot.seek(0)
                preflight.require(hashlib.file_digest(snapshot, "sha256").hexdigest() == expected_digest,
                                  "saved_plan_changed_after_approval")
                snapshot.seek(0)
        except OSError:
            raise preflight.Rejected("private_plan_snapshot_failed") from None
        yield fd
    finally:
        os.close(fd)


PLAN_ARCHIVE_MEMBERS = ("tfplan", "tfstate", "tfstate-prev", ".terraform.lock.hcl")


def embedded_state_document(archive, member):
    state = json.loads(archive.read(member))
    preflight.require(isinstance(state, dict) and state.get("version") == 4 and
                      type(state.get("serial")) is int and state["serial"] >= 0 and
                      isinstance(state.get("lineage"), str) and isinstance(state.get("resources"), list) and
                      isinstance(state.get("outputs"), dict), "embedded_state_metadata")
    return state


def verify_embedded_state(plan, observed, lock_sha256):
    """Terraform 1.17 saved-plan archive (measured with Terraform 1.17.0).

    "tfstate" carries the prior backend snapshot identity (lineage/serial) the
    plan was made against; "tfstate-prev" is the previous-run state and is
    only checked structurally, with no identity or emptiness assumption.
    """
    try:
        with zipfile.ZipFile(plan) as archive:
            names = archive.namelist()
            preflight.require(all(names.count(member) == 1 for member in PLAN_ARCHIVE_MEMBERS),
                              "plan_archive_members")
            preflight.require(archive.getinfo("tfplan").file_size > 0, "plan_archive_members")
            state = embedded_state_document(archive, "tfstate")
            embedded_state_document(archive, "tfstate-prev")
            embedded_lock = hashlib.sha256(archive.read(".terraform.lock.hcl")).hexdigest()
    except preflight.Rejected:
        raise
    except (OSError, TypeError, KeyError, ValueError, zipfile.BadZipFile):
        raise preflight.Rejected("plan_archive_unreadable") from None
    preflight.require(embedded_lock == lock_sha256, "embedded_provider_lock_mismatch")
    if observed[0] == "PRESENT":
        preflight.require(bool(state["lineage"]) and (state["lineage"], state["serial"]) == observed[1:],
                          "embedded_state_mismatch")
    else:
        preflight.require(observed == ("ABSENT", None, None) and state["lineage"] == "" and state["serial"] == 0 and
                          state["resources"] == [] and state["outputs"] == {}, "embedded_absent_state_mismatch")


def digest_file(path):
    path = Path(path)
    preflight.require(path.is_file() and not path.is_symlink(), "unsafe_binding_file")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json_command(arguments, root, env, reason):
    process = subprocess.run(arguments, cwd=root, env=env, capture_output=True, text=True, check=False)
    preflight.require(process.returncode == 0, reason)
    try:
        value = json.loads(process.stdout)
    except (TypeError, ValueError):
        raise preflight.Rejected(reason) from None
    preflight.require(isinstance(value, dict), reason)
    return value


def plan_addresses(document, action, *, purpose="root"):
    preflight.require(purpose in ("root", "artifact-bootstrap") and
                      (purpose != "artifact-bootstrap" or action == "apply"), "plan_purpose")
    preflight.require(document.get("errored") is False and document.get("complete") is True and
                      document.get("applyable") is True, "plan_not_complete")
    preflight.require(not any(document.get(k) for k in ("deferred_changes", "action_invocations",
                      "deferred_action_invocations", "resource_drift")), "plan_unapproved_effect")
    addresses = set()
    allowed = (["no-op"], ["create"], ["update"]) if action == "apply" else (["no-op"], ["delete"])
    changes = document.get("resource_changes")
    preflight.require(isinstance(changes, list), "plan_changes_missing")
    for row in changes:
        preflight.require(isinstance(row, dict), "plan_change_shape")
        change = row.get("change")
        preflight.require(isinstance(change, dict), "plan_change_shape")
        actions = change.get("actions")
        if row.get("mode") == "data":
            preflight.require(actions in (["read"], ["no-op"]), "plan_data_mutation")
            continue
        address = row.get("address")
        preflight.require(row.get("mode") == "managed" and isinstance(address, str) and address and
                          address not in addresses and not row.get("deposed") and
                          row.get("previous_address", address) == address and actions in allowed,
                          "plan_address_or_action")
        addresses.add(address)
    if purpose == "artifact-bootstrap":
        preflight.require(addresses == ARTIFACT_ADDRESSES, "artifact_bootstrap_address_scope")
    return preflight.canonical(sorted(addresses))


def observe_saved_plan(root_name, root, action, plan, terraform, aws, env, operation_id, *, purpose="root"):
    """Collect actual Plan/Git/backend/State evidence on the approved workstation only."""
    preflight.require(not preflight.automation_refusal(env), "live_binding_refused")
    env = preflight.terraform_environment(root, env)
    catalog = preflight.load_root_catalog()
    roots = preflight.check_catalog(catalog, preflight.ROOT_CATALOG_CANONICAL_SHA256)
    preflight.require(root_name in roots and roots[root_name]["legacy"] is True and
                      root.resolve() == (preflight.REPOSITORY / roots[root_name]["dev_path"]).resolve(),
                      "binding_root_path")
    commit, tree = preflight.git_identity(root, env)
    values = preflight.effective_values(root, terraform, env, workstation=True)
    preflight.require(purpose in ("root", "artifact-bootstrap") and
                      (purpose != "artifact-bootstrap" or (root_name == "serverless-api" and action == "apply")),
                      "binding_purpose")
    allowed_findings = ARTIFACT_PENDING if purpose == "artifact-bootstrap" else set()
    preflight.require(not set(preflight.value_findings(root_name, values)) - allowed_findings, "binding_values")
    preflight.require(not preflight.caller_findings(values["aws_account_id"], aws, env), "binding_caller")
    backend, backend_kind, identity = preflight.verified_backend(root, root_name, values, env)
    if backend:
        # The read-only caller identity is not a bucket ownership proof.
        owned = read_json_command([aws, "s3api", "get-bucket-versioning", "--bucket", backend["bucket"],
                                   "--expected-bucket-owner", values["aws_account_id"], "--region", preflight.REGION,
                                   "--output", "json"], root, env, "binding_bucket_owner")
        preflight.require(owned.get("Status") == "Enabled" and not preflight.state_bucket_findings(backend["bucket"], aws, env),
                          "binding_bucket")
    before = digest_file(plan)
    document = read_json_command([terraform, "show", "-json", str(plan)], root, env, "saved_plan_show_failed")
    variables = document.get("variables")
    preflight.require(isinstance(variables, dict) and all(isinstance(v, dict) and "value" in v for v in variables.values()),
                      "saved_plan_inputs_missing")
    preflight.require({k: v["value"] for k, v in variables.items()} == values, "saved_plan_input_mismatch")
    presence, lineage, serial = preflight.current_state(root, terraform, env, backend)
    lock_sha256 = digest_file(root / ".terraform.lock.hcl")
    verify_embedded_state(plan, (presence, lineage, serial), lock_sha256)
    preflight.require(digest_file(plan) == before and digest_file(root / ".terraform.lock.hcl") == lock_sha256, "saved_plan_or_lock_changed")
    return {"root": root_name, "action": action, "purpose": purpose, "operation_id": operation_id,
            "scope": {"project": values["project"], "environment": "dev", "partition": "aws",
                      "region": preflight.REGION, "account_id": values["aws_account_id"]},
            "backend_kind": backend_kind, "backend_identity": identity, "state_presence": presence,
            "state_lineage": lineage, "state_serial": serial, "plan_sha256": before,
            "effective_input_sha256": preflight.canonical(values),
            "provider_lock_sha256": lock_sha256,
            "source_commit": commit, "source_tree": tree, "addresses_sha256": plan_addresses(document, action, purpose=purpose)}


def read_owner_approval(path, anchor, root):
    try:
        path = Path(path).expanduser().absolute()
        preflight.require(not path.is_relative_to(preflight.git_work_tree(root).resolve())
                          and type(anchor) is str and re.fullmatch("[0-9a-f]{64}", anchor), "approval_path")
        raw, _ = preflight._safe_bytes(path, 262144, private=True)
        approval = preflight._private_json(raw)
        preflight.require(type(approval) is dict and preflight.canonical(approval) == anchor, "approval_anchor")
        return approval
    except Exception:
        raise preflight.Rejected("approval_unreadable") from None


def verify_runtime_binding(*, approval, anchor, observed, initial, now):
    """Compare independent Owner approval to two actual readbacks, not a fixture claim."""
    preflight.require(approval.get("purpose") == observed.get("purpose") == initial.get("purpose") and
                      observed.get("purpose") in ("root", "artifact-bootstrap"), "binding_purpose")
    preflight.require(set(BINDING_FIELDS) <= set(observed) and
                      all(observed[k] == initial[k] for k in (*BINDING_FIELDS, "operation_id")), "plan_readback_changed")
    preflight.require(isinstance(approval.get("approval_id"), str) and
                      re.fullmatch(r"AP-[A-Z0-9-]{3,60}", approval["approval_id"]), "approval_id")
    preflight.require(isinstance(approval.get("approver"), str) and bool(approval["approver"].strip()), "approval_approver")
    preflight.require(approval.get("operation_id") == observed["operation_id"], "operation_mismatch")
    catalog = preflight.load_root_catalog()
    actual = {**observed, "approval_id": approval["approval_id"], "plan_verification": "PASS",
              "retrieved_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    match = preflight.verify_plan_binding(catalog=catalog, catalog_digest=preflight.ROOT_CATALOG_CANONICAL_SHA256,
                                         approval=approval, expected_approval_digest=anchor, observed=actual, now=now)
    preflight.require(match == "STATE_BINDING_MATCH", "state_binding_comparison_failed")
    return "STATE_BINDING_VERIFIED"


def authorize_saved_plan(root_name, root, action, plan, terraform, aws, env, confirm, out, *, purpose="root",
                         locked_scope=None):
    """No execution if the independent approval is absent, stale, or the plan has changed."""
    operation_id = "guard-" + uuid.uuid4().hex
    initial = observe_saved_plan(root_name, root, action, plan, terraform, aws, env, operation_id, purpose=purpose)
    if locked_scope is not None:
        require_locked_plan_scope(initial, locked_scope)
    # Only a derived binding record (no raw state, variables, plan, or credentials).
    out("Binding receipt for independent Owner approval: " + json.dumps(initial, sort_keys=True))
    approval_path = confirm("Path to independently approved binding JSON (outside repository): ").strip()
    anchor = confirm("Owner-provided canonical approval SHA-256: ").strip()
    preflight.require(bool(approval_path), "approval_missing")
    approval = read_owner_approval(approval_path, anchor, root)
    observed = observe_saved_plan(root_name, root, action, plan, terraform, aws, env, operation_id, purpose=purpose)
    result = verify_runtime_binding(approval=approval, anchor=anchor, observed=observed, initial=initial,
                                    now=datetime.now(timezone.utc))
    preflight.require(result == "STATE_BINDING_VERIFIED", "state_binding_not_verified")
    out(result)
    preflight.require(digest_file(plan) == observed["plan_sha256"], "saved_plan_changed_after_approval")
    if locked_scope is None:
        return result
    return observed | {"approval_expires_at": preflight.timestamp(approval["expires_at"])}


def terraform_step(terraform, root, arguments, env, *, pass_fds=()):
    process = subprocess.run([terraform, "-chdir=" + str(root)] + arguments,
                             env=preflight.terraform_environment(root, env), check=False, pass_fds=pass_fds)
    if process.returncode != 0:
        raise preflight.PreflightError("terraform_failed:" + arguments[0])


def apply_authorized_plan(root_name, root, action, plan, terraform, aws, env, confirm, out, locked_scope,
                          *, purpose="root"):
    observed = authorize_saved_plan(root_name, root, action, plan, terraform, aws, env, confirm, out,
                                    purpose=purpose, locked_scope=locked_scope)
    with sealed_plan(plan, observed["plan_sha256"]) as fd:
        values = {"aws_account_id": locked_scope[1], "project": observed["scope"]["project"]}
        backend, kind, identity = preflight.verified_backend(root, root_name, values, env)
        preflight.require((kind, identity) == locked_scope[2:] and
                          preflight.local_value(root, "aws_account_id") == locked_scope[1],
                          "plan_lock_scope_changed")
        current = preflight.current_state(root, terraform, env, backend)
        preflight.require(current == (observed["state_presence"], observed["state_lineage"], observed["state_serial"]),
                          "state_changed_before_dispatch")
        preflight.require_legacy_selection_absent(root_name, root, env)
        preflight.require_legacy_dependent_absent(root_name, root, env)
        preflight.require(datetime.now(timezone.utc) < observed["approval_expires_at"],
                          "approval_expired_before_dispatch")
        terraform_step(terraform, root, ["apply", "-input=false", f"/proc/self/fd/{fd}"], env, pass_fds=(fd,))


def migrate_state(root_name, root, terraform, aws, environment, out, backend):
    """Move the root's local State into the S3 backend after the checks pass."""
    if not (root / preflight.BACKEND_OVERRIDE).is_file():
        out("Refused: copy backend_override.tf.example and backend.s3.tfbackend.example first (see the README).")
        return 1
    findings = preflight.migration_findings(root_name, root, aws, environment)
    if findings:
        out("Migration checks failed for " + root_name + ": " + ", ".join(findings))
        return 1
    preflight.require(preflight.pre_init_backend(root_name, root) == backend, "plan_lock_scope_changed")
    terraform_step(terraform, root, ["init", "-lockfile=readonly", "-backend-config=" + preflight.BACKEND_CONFIG,
                                     "-migrate-state"], environment)
    report = preflight.preflight(root_name, terraform, aws, live=True, services=root.parent, env=environment, root=root)
    out(("Migrated; preflight passed for " if report["status"] == "passed" else "Migrated; preflight failed for ")
        + root_name + ": " + ", ".join(report["findings"]))
    return 0 if report["status"] == "passed" else 1


def publish_artifact(root, terraform, aws, environment, confirm, out, backend, directory):
    """Finding F2: create the artifact bucket first, upload the Lambda ZIP, record its version."""
    report = preflight.preflight("serverless-api", terraform, aws, live=False, services=root.parent, env=environment,
                                 root=root, workstation_console=True)
    blocking = [f for f in report["findings"] if f not in ARTIFACT_PENDING]
    if blocking:
        out("Preflight failed for serverless-api: " + ", ".join(blocking))
        return 1
    values = preflight.effective_values(root, terraform, environment, workstation=True)
    caller = preflight.caller_findings(values["aws_account_id"], aws, environment)
    if caller:
        out("Refused: " + ", ".join(caller))
        return 1
    scope = locked_plan_scope("serverless-api", root, backend, environment)
    with private_plan(directory, "artifact-bootstrap") as plan:
        process = subprocess.run([terraform, "-chdir=" + str(root), "plan", "-input=false", "-detailed-exitcode",
                                  "-target=module.artifact_bucket", "-out=" + str(plan)],
                                 env=preflight.terraform_environment(root, environment), check=False)
        if process.returncode not in (0, 2):
            raise preflight.PreflightError("terraform_failed:plan")
        if process.returncode == 2:
            answer = confirm("Type serverless-api to create the artifact bucket with exactly this targeted plan: ")
            if answer.strip() != "serverless-api":
                out("Not confirmed; nothing was changed.")
                return 1
            apply_authorized_plan("serverless-api", root, "apply", plan, terraform, aws, environment,
                                  confirm, out, scope, purpose="artifact-bootstrap")
    bucket = values["project"] + "-dev-s3-artifact"
    if confirm("Type serverless-api to upload the reviewed function archive: ").strip() != "serverless-api":
        out("Not confirmed; nothing was uploaded.")
        return 1
    upload = subprocess.run([aws, "s3api", "put-object", "--bucket", bucket, "--key", values["artifact_key"],
                             "--body", str(root / ARTIFACT_FILE), "--expected-bucket-owner", values["aws_account_id"], "--region", preflight.REGION, "--output", "json"],
                            env=environment, capture_output=True, text=True, check=False)
    version = json.loads(upload.stdout).get("VersionId") if upload.returncode == 0 and upload.stdout.strip() else None
    if not version or version == "null":
        out("Upload failed or the bucket is not versioned; nothing was recorded.")
        return 1
    handoff.write_assignment(root / preflight.LOCAL_FILE, "artifact_object_version", version)
    out("Uploaded " + ARTIFACT_FILE + " as version " + version + "; now run: python3 scripts/local-workflow/run.py serverless-api apply")
    return 0


def run(root_name, command, terraform="terraform", aws="aws", services=preflight.SERVICES, env=None,
        confirm=input, out=print):
    environment = dict(os.environ if env is None else env)
    refusal = preflight.automation_refusal(environment)
    if refusal:
        out("Refused (" + refusal + "): real AWS operations run only from the operator's workstation.")
        return 1
    preflight.require(command in ("plan", "apply", "destroy", "migrate-state", "publish-artifact"), "unknown_action")
    root = preflight.root_directory(root_name, services)
    environment = preflight.terraform_environment(root, environment)
    if any(preflight.git_state_findings(root, root / name, "plan") for name in (PLAN_FILE, "dev-local.guard.tfplan")):
        out("Refused: the saved plan or operation marker is not ignored by Git.")
        return 1
    directory = private_plan_runtime(root)
    with interruptible_operation(), guarded_plan_operation(root):
        try:
            backend = preflight.pre_init_backend(root_name, root)
        except preflight.Rejected as error:
            if command != "migrate-state":
                raise
            out("Migration checks failed: " + str(error))
            return 1
        with owned_state_slots(root, backend, directory):
            return run_guarded(root_name, root, command, terraform, aws, services, environment, confirm, out,
                               backend, directory)


def run_guarded(root_name, root, command, terraform, aws, services, environment, confirm, out, backend, directory):
    preflight.require_legacy_selection_absent(root_name, root, environment)
    preflight.require_legacy_dependent_absent(root_name, root, environment)
    if command == "migrate-state":
        return migrate_state(root_name, root, terraform, aws, environment, out, backend)
    if command == "publish-artifact":
        if root_name != "serverless-api":
            out("Refused: publish-artifact applies only to serverless-api.")
            return 1
        backend_args = ["-backend-config=" + preflight.BACKEND_CONFIG] if backend else []
        terraform_step(terraform, root, ["init", "-input=false", "-lockfile=readonly"] + backend_args, environment)
        return publish_artifact(root, terraform, aws, environment, confirm, out, backend, directory)
    backend_args = ["-backend-config=" + preflight.BACKEND_CONFIG] if backend else []
    terraform_step(terraform, root, ["init", "-input=false", "-lockfile=readonly"] + backend_args, environment)
    report = preflight.preflight(root_name, terraform, aws, live=True, services=services, env=environment)
    if report["status"] != "passed":
        out("Preflight failed for " + root_name + ": " + ", ".join(report["findings"]))
        return 1
    out("Preflight passed for " + root_name + ".")
    scope = locked_plan_scope(root_name, root, backend, environment)
    with private_plan(directory, command) as plan:
        terraform_step(terraform, root, ["plan", "-input=false", "-out=" + str(plan)]
                       + (["-destroy"] if command == "destroy" else []), environment)
        if command == "plan":
            return 0
        answer = confirm("Type the root name (" + root_name + ") to " + command + " exactly this plan: ")
        if answer.strip() != root_name:
            out("Not confirmed; nothing was changed.")
            return 1
        apply_authorized_plan(root_name, root, command, plan, terraform, aws, environment, confirm, out, scope)
        return 0


# The reviewed infrastructure snapshot contains only the bounded synthetic
# fixtures for this route. A change to the snapshot requires a new readback.
OFFLINE_INFRA_TREE = "7dcb7c9828d79e8b6a407a1ad9101964114c608f"
OFFLINE_CASES = {"canonical_local_draft_scope", "wrong_environment_refused"}


def offline_mock_root(root_name, terraform, mirror, *, unpacked_archive=None, repository=None):
    """Plan the exact synthetic fixture in disposable Git-derived source."""
    roots = preflight.check_catalog(preflight.load_root_catalog(), preflight.ROOT_CATALOG_CANONICAL_SHA256)
    row = roots.get(root_name)
    preflight.require(row is not None and row["legacy"] is False and "LOCAL" in row["backend_modes"],
                      "offline_mock_root_not_eligible")
    preflight.require(mirror is not None and Path(terraform).is_absolute() and Path(mirror).is_absolute(),
                      "offline_mock_absolute_toolchain_required")
    preflight.require(unpacked_archive is None or Path(unpacked_archive).is_absolute(),
                      "offline_mock_absolute_archive_required")
    repository = Path(__file__).resolve().parents[2] if repository is None else repository
    git = ["git", "--no-replace-objects", "-C", str(repository)]
    try:
        identities = subprocess.run([*git, "rev-parse", "HEAD", "HEAD:infra"], check=True,
                                    capture_output=True, text=True, timeout=15).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        raise preflight.Rejected("offline_mock_git_identity") from None
    preflight.require(len(identities) == 2 and identities[1] == OFFLINE_INFRA_TREE, "offline_mock_unreviewed_infra")

    ci = Path(__file__).resolve().parents[1] / "ci"
    sys.path.insert(0, str(ci))
    try:
        from integration_catalog import CatalogError
        from main_fu_registry import offline_mock, prepare_offline_workspace
    finally:
        sys.path.pop(0)
    try:
        with TemporaryDirectory(prefix="dev-root-offline-") as directory:
            workspace = Path(directory)
            lock = prepare_offline_workspace(repository, workspace, revision=identities[0])
            root = workspace / "infra/services/dev/ca-central-1" / root_name
            preflight.require((root / ".terraform.lock.hcl").read_bytes() == lock, "offline_mock_lock")
            fixture = root / "tests/q1g_draft_contract.tftest.hcl"
            offline_mock(fixture, OFFLINE_CASES, toolchain=(terraform, mirror), unpacked_archive=unpacked_archive)
    except (CatalogError, OSError, subprocess.SubprocessError) as error:
        raise preflight.Rejected("offline_mock_failed:" + type(error).__name__) from None
    return {"root": root_name, "status": "OFFLINE_MOCK_PASS", "source_commit": identities[0],
            "infra_tree": identities[1], "tests": len(OFFLINE_CASES), "skips": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root")
    parser.add_argument("command", choices=["plan", "apply", "destroy", "migrate-state", "publish-artifact", "offline-mock"])
    parser.add_argument("--terraform", default="terraform")
    parser.add_argument("--aws", default="aws")
    parser.add_argument("--provider-mirror")
    parser.add_argument("--unpacked-provider-archive")
    args = parser.parse_args(argv)
    try:
        if args.command == "offline-mock":
            receipt = offline_mock_root(args.root, args.terraform, args.provider_mirror,
                                        unpacked_archive=args.unpacked_provider_archive)
            print(json.dumps(receipt, sort_keys=True))
            return 0
        return run(args.root, args.command, args.terraform, args.aws)
    except preflight.PreflightError as error:
        print("Stopped: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
