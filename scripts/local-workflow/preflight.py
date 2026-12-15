#!/usr/bin/env python3
"""Preflight checks for a local DEV plan, apply or destroy.

Run from the operator's workstation before any real AWS operation
(docs/deployment-configuration.md sections 1 and 2). Two levels:

- Offline (default): the root's untracked ``local.auto.tfvars`` exists, is
  ignored and untracked, assigns every environment-specific input, and no
  effective value is still a documented placeholder or example value. The
  effective values come from ``terraform console`` in a local initialized root, so
  Terraform's own tfvars precedence applies. Persisted backend configuration is
  refused before Terraform starts. No AWS API is called.
- Optional S3 backend (offline): when a root has an untracked
  ``backend_override.tf``, its untracked ``backend.s3.tfbackend`` must hold
  exactly the bucket, key, Region, native locking and encryption settings that
  docs/deployment-configuration.md section 3 defines, and nothing else (no
  profile, role or credential). The tfstate bootstrap root always stays local.
- Live (``--live``, workstation only): read-only AWS calls with the operator's
  own CLI credentials confirm the caller account, the State bucket's versioning
  and public access block when the S3 backend is used and, for the platform
  root, that the pinned EKS add-on versions and node AMI release exist and that
  the node egress prefix list is the regional S3 list. Refused
  in CI, in Claude Code or Codex cloud sessions, with the cloud session's
  placeholder credentials and whenever an AWS endpoint override is set.

The script never reads, prints or writes a credential or secret value.
"""
import argparse
import stat
from decimal import Decimal
from uuid import UUID
import importlib.util
import base64
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
SERVICES = REPOSITORY / "infra/services/dev/ca-central-1"
REGION = "ca-central-1"
LOCAL_FILE = "local.auto.tfvars"

# Inputs whose real value is environment specific and must come from the
# untracked local.auto.tfvars, never from the committed placeholders.
ENVIRONMENT_INPUTS = {
    "network": ("project", "aws_account_id"),
    "platform": ("project", "aws_account_id", "bootstrap_admin_role_arn", "network_reference"),
    "serverless-api": ("project", "aws_account_id", "artifact_object_version"),
    "api": ("project", "aws_account_id", "callback_urls", "logout_urls", "default_redirect_uri"),
    "tfstate": ("project", "aws_account_id"),
    "developer-access": ("project", "aws_account_id", "network_reference"),
    "registry": ("project", "aws_account_id"),
}
BACKEND_OVERRIDE = "backend_override.tf"
BACKEND_CONFIG = "backend.s3.tfbackend"
# Roots that may use the optional S3 backend; the tfstate bootstrap root may not.
BACKEND_ROOTS = ("network", "platform", "serverless-api", "api", "developer-access", "registry")
BACKEND_SETTINGS = ("bucket", "key", "region", "use_lockfile", "encrypt")
EMPTY_S3_BACKEND = 'terraform{backend"s3"{}}'
# Signals that the process runs in automation or an agent cloud session, where
# real AWS access is prohibited (AGENTS.md). The cloud session also exposes the
# placeholder value below in AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY.
CI_MARKERS = ("CI", "GITHUB_ACTIONS")
CLOUD_SESSION_MARKERS = ("CLAUDE_CODE_REMOTE", "CODEX_SANDBOX", "CODEX_SANDBOX_NETWORK_DISABLED")
PLACEHOLDER_CREDENTIAL = "proxy-injected"
CREDENTIAL_VARIABLES = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN")

# Documented placeholders (section 1), values from the local.auto.tfvars.example
# templates and the Emulator's synthetic account. Any of them in an effective
# environment-specific value means the root is not ready for real AWS.
PLACEHOLDER_PROJECTS = {"project", "myproj"}
PLACEHOLDER_ACCOUNTS = {"123456789012", "111122223333", "000000000000"}
PLACEHOLDER_PATTERNS = [
    re.compile(r"(^|[^0-9])203\.0\.113\."),
    re.compile(r"(^|[.@/])example\.(com|net|org)($|[/:])"),
    re.compile(r"your-domain\.test"),
    re.compile(r"example-role|your-eks-admin-role"),
    re.compile(r"placeholder|your-uploaded-object-version-id"),
    re.compile(r"\.\.\."),
    re.compile(r"^(vpc|subnet|rtb|nat)-0123456789abcdef0$|^(vpc|subnet|rtb|nat)-0{8,}[0-9]*$"),
]
# Account IDs inside ARNs, and bare 12-digit values such as scope.account_id.
ARN_ACCOUNT = re.compile(r"arn:aws[a-z-]*:[a-z0-9-]*:[a-z0-9-]*:([0-9]{12}):")
BARE_ACCOUNT = re.compile(r"^([0-9]{12})$")
READ_ONLY_AWS = {("sts", "get-caller-identity"), ("eks", "describe-addon-versions"), ("ssm", "get-parameter"),
                 ("s3api", "get-bucket-versioning"), ("s3api", "get-public-access-block"),
                 ("ec2", "describe-managed-prefix-lists")}
ADDON_NAMES = {"vpc_cni": "vpc-cni", "coredns": "coredns", "kube_proxy": "kube-proxy"}


class PreflightError(Exception):
    """A check could not be run (for example, an uninitialized root)."""


import hashlib
from datetime import datetime, timezone

class Rejected(PreflightError, ValueError): pass

def require(ok, why):
    if not ok: raise Rejected(why)

def canonical(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def timestamp(v):
    require(isinstance(v,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',v), 'timestamp')
    return datetime.fromisoformat(v.replace('Z','+00:00'))

INVENTORY_ONLY = frozenset(("artifactory", "cost-guardrails", "external-services", "storage",
                            "technology-selection", "vault-config"))
LEGACY_IDS = frozenset(("tfstate", "network", "platform", "api", "serverless-api", "registry", "developer-access"))
CATALOG_IDS = LEGACY_IDS | INVENTORY_ONLY | {
    "kms", "access", "security-baseline", "network-protection", "edge", "database", "observability",
    "ops-automation", "backup", "data-streaming", "data-warehouse", "platform-addons", "ec2-service",
}


def check_catalog(catalog, expected_digest):
    require(canonical(catalog) == expected_digest, "catalog_digest")
    require(type(catalog) is dict and type(catalog.get("version")) is int and catalog["version"] == 2
            and type(catalog.get("roots")) is list and len(catalog["roots"]) == 26, "catalog_inventory")
    roots = {}
    for row in catalog["roots"]:
        require(type(row) is dict and type(row.get("root_id")) is str, "catalog_record")
        name = row["root_id"]
        require(name in CATALOG_IDS and name not in roots and row.get("legacy") is (name in LEGACY_IDS),
                "catalog_inventory")
        local_only = name in INVENTORY_ONLY or name == "tfstate"
        template = None if local_only else "{project}/{environment}/{region}/" + name + "/terraform.tfstate"
        require(set(row) == {"root_id", "legacy", "dev_path", "backend_modes", "backend_default",
                             "s3_key_template", "primary_fu", "pr"}
                and row["dev_path"] == "infra/services/dev/ca-central-1/" + name
                and row["backend_default"] == "LOCAL" and row["s3_key_template"] == template
                and row["backend_modes"] == (["LOCAL"] if local_only else ["LOCAL", "S3"]), "catalog_record")
        if name in INVENTORY_ONLY:
            require(row["primary_fu"] is None and row["pr"] is None, "inventory_owner")
        roots[name] = row
    return roots


def verify_plan_binding(*, catalog, catalog_digest, approval, expected_approval_digest, observed, now):
    """Exact saved-plan and state readback equality. No apply/destroy invocation."""
    roots=check_catalog(catalog,catalog_digest)
    require(canonical(approval)==expected_approval_digest,'approval_anchor')
    require(approval['status']=='APPROVED' and approval['approval_id']==observed['approval_id'] and approval['operation_id']==observed['operation_id'], 'approval_scope')
    require(isinstance(now,datetime) and now.tzinfo is not None,'trusted_clock')
    require(timestamp(approval['issued_at'])<=timestamp(observed['retrieved_at'])<=now<=timestamp(approval['expires_at']), 'approval_freshness')
    root=approval['root']; require(root in roots,'unknown_root')
    require(root not in INVENTORY_ONLY, 'inventory_only')
    require(approval['action'] in ('apply','destroy') and approval['action']==observed['action'],'operation_mismatch')
    require(approval['backend_kind'] in roots[root]['backend_modes'], 'backend_mode')
    scope=approval['scope']
    require(set(scope)=={'project','environment','partition','account_id','region'} and isinstance(scope['project'],str) and re.fullmatch(r'[a-z]([a-z0-9-]{0,8}[a-z0-9])?',scope['project']) and not any(x in scope['project'] for x in ('aws','amazon','cognito')) and scope['environment'] in ('dev','stg','prod') and scope['partition']=='aws' and re.fullmatch(r'\d{12}',scope['account_id']) and scope['region'] in ('ca-central-1','us-east-1','us-east-2'), 'scope_schema')
    for k in ('root','scope','backend_kind','backend_identity','state_presence','state_lineage','state_serial','plan_sha256','effective_input_sha256','provider_lock_sha256','source_commit','source_tree','addresses_sha256'):
        require(approval[k]==observed[k], 'binding:'+k)
    for k in ('plan_sha256','effective_input_sha256','provider_lock_sha256','addresses_sha256'):
        require(isinstance(approval[k],str) and re.fullmatch(r'[a-f0-9]{64}',approval[k]), 'digest:'+k)
    for k in ('source_commit','source_tree'):
        require(isinstance(approval[k],str) and re.fullmatch(r'[a-f0-9]{40}',approval[k]), 'git:'+k)
    if approval['backend_kind']=='S3':
        pattern=roots[root]['s3_key_template'];require(isinstance(pattern,str),'s3_backend_forbidden')
        key=pattern.format(**scope)
        m=re.fullmatch(r's3://([a-z0-9.-]{3,63})/([A-Za-z0-9._/-]+)\?region=([a-z0-9-]+)&owner=(\d{12})',approval['backend_identity'])
        require(m and m.group(2)==key and m.group(3)==scope['region'] and m.group(4)==scope['account_id'], 'backend_key_scope')
    else:
        require(re.fullmatch(r'local:[A-Za-z0-9._/-]{1,240}',approval['backend_identity']) and '..' not in approval['backend_identity'].split('/'), 'local_backend')
    require(approval['state_presence'] in ('PRESENT','ABSENT'), 'state_presence')
    if approval['state_presence']=='PRESENT':
        require(isinstance(approval['state_lineage'],str) and bool(approval['state_lineage']) and type(approval['state_serial']) is int and approval['state_serial']>=0,'state_metadata')
    else:
        require(approval['state_lineage'] is None and approval['state_serial'] is None,'absent_state_metadata')
    require(observed['plan_verification']=='PASS','plan_not_verified')
    return 'STATE_BINDING_MATCH'


ROOT_CATALOG_FILE_SHA256 = "b894720214ed7a995c13d90098b1685797d22f0f698ff009a36a20caa8551b9d"
ROOT_CATALOG_CANONICAL_SHA256 = "cff183fe5b8258ae611d1ce5460711f95b716d8bed5346bd230c3d888d40b573"


def load_root_catalog(path=None):
    """Load only the byte-for-byte approved catalog; no candidate-derived expectation."""
    path = Path(__file__).with_name("root_catalog.json") if path is None else Path(path)
    require(path.is_file() and not path.is_symlink(), "catalog_path")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == ROOT_CATALOG_FILE_SHA256, "catalog_file_digest")
    def unique(items):
        result = dict(items)
        require(len(items) <= 32 and len(result) == len(items), "catalog_keys")
        return result

    def invalid_number(_):
        raise ValueError("catalog_number")

    try:
        catalog = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                             parse_constant=invalid_number, parse_float=invalid_number)
    except (ValueError, RecursionError):
        raise ValueError("catalog_json") from None
    check_catalog(catalog, ROOT_CATALOG_CANONICAL_SHA256)
    return catalog


def root_directory(name, services=SERVICES):
    roots = check_catalog(load_root_catalog(), ROOT_CATALOG_CANONICAL_SHA256)
    if name not in roots or name not in ENVIRONMENT_INPUTS or roots[name]["legacy"] is not True:
        raise PreflightError("unknown_root:" + name)
    return Path(services) / name


# Terraform subprocesses receive only the explicitly supported workstation inputs.
# No arbitrary CLI arguments, alternate data directory, profile, or endpoint.
_TF_HOST_ENV = frozenset(("PATH", "HOME", "USER", "LOGNAME", "TMPDIR", "TMP", "TEMP",
    "SYSTEMROOT", "SystemRoot", "LANG", "LC_ALL", "LC_CTYPE", "TERM", "SSL_CERT_FILE", "SSL_CERT_DIR",
    "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "https_proxy", "http_proxy", "no_proxy",
    "CHECKPOINT_DISABLE"))
_TF_AWS_ENV = frozenset(("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN",
    "AWS_REGION", "AWS_DEFAULT_REGION", "AWS_EC2_METADATA_DISABLED", "AWS_SHARED_CREDENTIALS_FILE", "AWS_CONFIG_FILE"))


def terraform_environment(root, env=None, *, offline_copy=False):
    source = dict(os.environ if env is None else env)
    root = Path(root).resolve()
    # The F38 committed-values copy uses the default data directory explicitly.
    # Only the credential-free offline copy may retain the qualified CI cache.
    offline = (offline_copy and source.get("AWS_SHARED_CREDENTIALS_FILE") == "/dev/null" and
               source.get("AWS_CONFIG_FILE") == "/dev/null" and
               source.get("AWS_EC2_METADATA_DISABLED") == "true" and
               not any(source.get(k) for k in CREDENTIAL_VARIABLES))
    allowed = _TF_HOST_ENV | _TF_AWS_ENV | {"TF_INPUT", "TF_IN_AUTOMATION"}
    for key in source:
        if key == "TF_DATA_DIR" and offline and Path(source[key]).resolve() == root / ".terraform":
            continue
        if key == "TF_PLUGIN_CACHE_DIR" and offline and source.get("RUNNER_TEMP") and Path(source[key]).resolve() == Path(source["RUNNER_TEMP"]).resolve() / "terraform-plugin-cache":
            allowed = allowed | {key}
            continue
        require(not (key.startswith(("TF_", "AWS_")) and key not in allowed), "terraform_environment_override:" + key)
    for key in ("AWS_REGION", "AWS_DEFAULT_REGION"):
        require(key not in source or source[key] == REGION, "terraform_environment_region")
    for key in ("AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE"):
        require(key not in source or source[key] == "/dev/null", "terraform_environment_credential_path")
    # TF_DATA_DIR is deliberately omitted: the qualified copy uses the default.
    result = {k: v for k, v in source.items() if k in allowed}
    result["TF_INPUT"] = "false"
    return result


SELECTION_CONSUMERS = frozenset(("network", "platform", "registry"))


def _workflow_module(name):
    """Load a fixed sibling from source, including when the caller is __main__."""
    require(name in ("handoff", "run"), "workflow_module")
    directory = REPOSITORY / "scripts/local-workflow"
    path = directory / (name + ".py")
    require(path.resolve(strict=True) == path and path.is_file(), "workflow_path")
    for dependency in ("preflight", "handoff", name):
        if dependency in sys.modules:
            require(Path(sys.modules[dependency].__file__).absolute() == directory / (dependency + ".py"),
                    "workflow_shadow")
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    original = sys.path[:]
    sys.modules[name] = module
    try:
        exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    finally:
        sys.path[:] = original
    return module


def require_legacy_selection_absent(root_name, root, env=None, *, offline_copy=False):
    if root_name not in SELECTION_CONSUMERS:
        return
    terraform_environment(root, env, offline_copy=offline_copy)
    try:
        _workflow_module("handoff").scan_legacy_selection(Path(root))
    except Exception:
        raise Rejected("legacy_selection_not_authorized") from None


DEPENDENT_KEYS = {
    "api": ("rest_private_integration",),
    "platform": ("database_egress_reference", "streaming_egress_reference",
                 "warehouse_egress_reference", "search_egress_reference"),
    "registry": ("registry_key_ref",),
}


def require_legacy_dependent_absent(root_name, root, env=None, *, offline_copy=False):
    if root_name not in DEPENDENT_KEYS:
        return
    terraform_environment(root, env, offline_copy=offline_copy)
    try:
        _workflow_module("handoff").scan_legacy_dependencies(root_name, Path(root))
    except Exception:
        raise Rejected("legacy_dependency_not_authorized") from None


def pre_init_backend(root_name, root):
    """Refuse unapproved backend files before init, not after provider execution."""
    require_legacy_selection_absent(root_name, root)
    require_legacy_dependent_absent(root_name, root)
    root = Path(root)
    for name in (BACKEND_OVERRIDE, BACKEND_CONFIG, ".terraform", "terraform.tfstate"):
        require(not (root / name).is_symlink(), "unsafe_backend_path:" + name)
    for path in root.glob("*_override.tf*"):
        if path.name.endswith((".tf", ".tf.json")):
            require(path.name == BACKEND_OVERRIDE, "unexpected_backend_override")
    for name in ("override.tf", "override.tf.json"):
        require(not (root / name).exists() and not (root / name).is_symlink(), "unexpected_backend_override")
    backend, findings = backend_state(root_name, root, local_value(root, "project"))
    require(not findings, "backend_preinit:" + ",".join(findings))
    return backend


def git_identity(root, env):
    def read(*args):
        process = subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, text=True, check=False)
        require(process.returncode == 0, "source_readback_failed")
        return process.stdout.strip()
    require(not read("status", "--porcelain", "--untracked-files=normal"), "source_worktree_dirty")
    commit, tree = read("rev-parse", "HEAD"), read("rev-parse", "HEAD^{tree}")
    require(all(re.fullmatch(r"[0-9a-f]{40}", x) for x in (commit, tree)), "source_identity")
    return commit, tree


def _safe_directory(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, "unsafe_directory")
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        require(stat.S_ISDIR(info.st_mode) and info.st_uid in (0, os.getuid())
                and not info.st_mode & 0o022, "unsafe_directory")
    require(info.st_uid == os.getuid(), "directory_owner")
    return info.st_dev, info.st_ino


def _safe_bytes(path, limit, *, private=False):
    parent = _safe_directory(path.parent)
    directory = os.open(path.parent, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    try:
        info = os.fstat(directory)
        require(parent == (info.st_dev, info.st_ino), "directory_changed")
        try:
            before = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            require(not private and parent == _safe_directory(path.parent), "missing_private_file")
            return None, None
        require(stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid() and before.st_nlink == 1
                and not before.st_mode & (0o7077 if private else 0o7022)
                and before.st_size <= limit, "unsafe_readback")
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            def identity(st):
                return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns
            require(identity(before) == identity(os.fstat(fd)), "readback_changed")
            raw = stream.read(limit + 1)
            require(len(raw) == before.st_size and identity(before) == identity(os.fstat(fd))
                    == identity(path.lstat()) and parent == _safe_directory(path.parent), "readback_changed")
            return raw, identity(before)
    finally:
        os.close(directory)


def _private_json(raw, *, state=False):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate_field")
        return obj

    def reject(_):
        raise Rejected("invalid_number")

    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject,
                          parse_float=Decimal if state else reject)
    except Exception:
        raise Rejected("private_json") from None


def _initialized(root, backend):
    directory = _safe_directory(root)
    data = root / ".terraform"
    meta_id = workspace_id = data_id = None
    if data.exists() or data.is_symlink():
        data_id = _safe_directory(data)
        workspace, workspace_id = _safe_bytes(data / "environment", 1024)
        require(workspace in (None, b"default", b"default\n"), "nondefault_workspace")
        metadata, meta_id = _safe_bytes(data / "terraform.tfstate", 4 << 20)
        if metadata is not None:
            info = _private_json(metadata).get("backend")
            require(type(info) is dict and type(info.get("config")) is dict, "backend_metadata")
            config = info["config"]
            if backend is None:
                require(info.get("type") == "local" and config.get("path") in (None, "", "terraform.tfstate")
                        and config.get("workspace_dir") in (None, "", "terraform.tfstate.d")
                        and config.keys() <= {"path", "workspace_dir"}, "backend_metadata_mismatch")
            else:
                require(info.get("type") == "s3" and all(type(config.get(k)) is type(v)
                        and config[k] == v for k, v in backend.items()), "backend_metadata_mismatch")
                for key, value in config.items():
                    if key in backend or value is None or value is False or value in ("", [], {}):
                        continue
                    require((key == "workspace_key_prefix" and value == "env:")
                            or (key == "sts_region" and value == REGION)
                            or (key == "allowed_account_ids" and value == [local_value(root, "aws_account_id")]),
                            "backend_override")
    require(backend is None or meta_id is not None, "backend_metadata_missing")
    _, state_id = _safe_bytes(root / "terraform.tfstate", 64 << 20)
    return directory, data_id, meta_id, workspace_id, state_id


def current_state(root, terraform, env, backend):
    """Only return lineage and serial from a bounded, stable legacy readback."""
    try:
        before = _initialized(root, backend)
        limit = 64 << 20
        with subprocess.Popen([terraform, "state", "pull"], cwd=root, env=terraform_environment(root, env),
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as child:
            try:
                raw = child.stdout.read(limit + 1)
                require(len(raw) <= limit and child.wait() == 0, "state_readback_failed")
            except BaseException:
                child.kill()
                child.wait()
                raise
        require(before == _initialized(root, backend), "state_changed")
        if not raw.strip():
            require(backend is None and before[-1] is None, "state_presence_unproven")
            return ("ABSENT", None, None)
        state = _private_json(raw, state=True)
        lineage, serial = state["lineage"], state["serial"]
        require(type(lineage) is str and str(UUID(lineage)) == lineage and UUID(lineage).int
                and type(serial) is int and serial >= 0, "state_metadata")
        return ("PRESENT", lineage, serial)
    except Exception:
        raise Rejected("state_readback_failed") from None


def verified_backend(root, name, values, env):
    terraform_environment(root, env)
    _safe_directory(root)
    require(name in LEGACY_IDS and all(values[k] == local_value(root, k) for k in ("project", "aws_account_id"))
            and re.fullmatch("[0-9]{12}", values["aws_account_id"])
            and values["aws_account_id"] not in PLACEHOLDER_ACCOUNTS, "backend_scope")
    paths = [root / BACKEND_OVERRIDE, root / BACKEND_CONFIG]
    initial = [_safe_bytes(path, 4 << 20)[1] for path in paths]
    backend, findings = backend_state(name, root, values["project"])
    require(not findings, "backend_readback_refused")
    _initialized(root, backend)
    require(initial == [_safe_bytes(path, 4 << 20)[1] for path in paths], "backend_changed")
    if backend is None:
        identity = "local:" + str((root / "terraform.tfstate").resolve())
        require(re.fullmatch(r"local:[A-Za-z0-9._/-]{1,240}", identity), "local_backend")
        return backend, "LOCAL", identity
    identity = f"s3://{backend['bucket']}/{backend['key']}?region={backend['region']}&owner={values['aws_account_id']}"
    return backend, "S3", identity


def trusted_network_origin(root, terraform, env):
    """Derive network State and Git origin, never accept a caller-supplied identity."""
    root = Path(root)
    require(not automation_refusal(env), "live_handoff_refused")
    env = terraform_environment(root, env)
    roots = check_catalog(load_root_catalog(), ROOT_CATALOG_CANONICAL_SHA256)
    require(root.resolve() == (REPOSITORY / roots["network"]["dev_path"]).resolve(), "network_root_path")
    commit, tree = git_identity(root, env)
    require(not local_file_findings("network", root), "network_origin_inputs")
    pre_init_backend("network", root)
    local = {key: local_value(root, key) for key in ("project", "aws_account_id")}
    backend, kind, identity = verified_backend(root, "network", local, env)
    values = effective_values(root, terraform, env, workstation=True)
    require(all(values.get(key) == value for key, value in local.items()) and
            not value_findings("network", values), "network_origin_values")
    presence, lineage, serial = current_state(root, terraform, env, backend)
    require(presence == "PRESENT", "network_state_absent")
    require(re.fullmatch(r"[0-9a-f-]{36}", lineage), "network_state_lineage")
    state = {"root": "network", "backend_kind": kind, "state_key": backend["key"] if backend else "terraform.tfstate",
             "lineage": lineage}
    # The published binding has exactly four State identity fields. Keep the
    # serial and backend identity in the private before/after readback.
    return state, commit, tree, {"project": values["project"], "account_id": values["aws_account_id"]}, serial, identity


def declared_variables(root):
    names = set()
    for source in sorted(Path(root).glob("*.tf")):
        names.update(re.findall(r'(?m)^variable\s+"([A-Za-z_][A-Za-z0-9_-]*)"', source.read_text(encoding="utf-8")))
    if not names:
        raise PreflightError("no_variables_declared")
    return sorted(names)


def effective_values(root, terraform="terraform", env=None, *, workstation=False):
    """Evaluate inputs without opening an initialized backend in offline mode."""
    source = os.environ if env is None else env
    backend_metadata = Path(root) / ".terraform" / "terraform.tfstate"
    if workstation:
        require(not automation_refusal(source), "stateful_console_refused")
    else:
        require(not (backend_metadata.exists() or backend_metadata.is_symlink()), "offline_console_initialized_backend")
    names = declared_variables(root)
    expression = "base64encode(jsonencode({" + ", ".join(f'"{name}" = var.{name}' for name in names) + "}))\n"
    environment = terraform_environment(root, env, offline_copy=not workstation)
    if not workstation:
        for key in CREDENTIAL_VARIABLES:
            environment.pop(key, None)
        environment.update(AWS_SHARED_CREDENTIALS_FILE="/dev/null", AWS_CONFIG_FILE="/dev/null",
                           AWS_EC2_METADATA_DISABLED="true")
    process = subprocess.run([terraform, "console", "-no-color"], cwd=root, env=environment, input=expression,
                             capture_output=True, text=True, check=False)
    output = process.stdout.strip()
    if process.returncode != 0 or not re.fullmatch(r'"[A-Za-z0-9+/=]+"', output):
        detail = (process.stderr or process.stdout).strip().splitlines()
        raise PreflightError("terraform_console_failed (run terraform init in the root first): " + (detail[0] if detail else "no output"))
    values = json.loads(base64.b64decode(output[1:-1]))
    if set(values) != set(names):
        raise PreflightError("console_variable_mismatch")
    return values


def local_file_findings(root_name, root):
    """Check the untracked local.auto.tfvars without reading any other file."""
    path = Path(root) / LOCAL_FILE
    if not path.is_file():
        return ["local_tfvars_missing"]
    findings = git_state_findings(root, path, "local_tfvars")
    text = path.read_text(encoding="utf-8")
    for key in ENVIRONMENT_INPUTS[root_name]:
        if not re.search(r"(?m)^\s*" + re.escape(key) + r"\s*=", text):
            findings.append("local_value_missing:" + key)
    return findings


def git_work_tree(root):
    """The Git work tree that contains the root (the repository in normal use)."""
    process = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    if process.returncode != 0:
        raise PreflightError("root_not_in_git_work_tree")
    return Path(process.stdout.strip())


def git_state_findings(root, path, label):
    """Findings when an untracked local file is tracked or not ignored by Git."""
    work_tree = git_work_tree(root)
    relative = os.path.relpath(path, work_tree)
    git = ["git", "-C", str(work_tree)]
    if subprocess.run(git + ["ls-files", "--error-unmatch", "--", relative], capture_output=True, check=False).returncode == 0:
        return [label + "_tracked"]
    if subprocess.run(git + ["check-ignore", "-q", "--", relative], capture_output=True, check=False).returncode != 0:
        return [label + "_not_ignored"]
    return []


def local_value(root, key):
    """A plain string assignment from local.auto.tfvars, read without Terraform."""
    path = Path(root) / LOCAL_FILE
    if not path.is_file():
        return None
    match = re.search(r'(?m)^\s*' + re.escape(key) + r'\s*=\s*"([^"]*)"\s*(#.*)?$', path.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def parse_backend_config(path):
    """Parse a .tfbackend file of plain `name = "string"` / `name = true|false` lines."""
    settings = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "//")):
            continue
        match = re.fullmatch(r'([a-z_]+)\s*=\s*("([^"\\]*)"|true|false)', line)
        if not match or match.group(1) in settings:
            raise ValueError("backend_config_unparsable")
        settings[match.group(1)] = match.group(3) if match.group(3) is not None else match.group(2) == "true"
    return settings


def backend_state(root_name, root, project):
    """Return (settings or None, findings) for the optional local S3 backend."""
    root = Path(root)
    override, config = root / BACKEND_OVERRIDE, root / BACKEND_CONFIG
    if not override.exists() and not config.exists():
        return None, []
    if root_name not in BACKEND_ROOTS:
        return None, ["bootstrap_backend_must_stay_local"]
    if not override.is_file():
        return None, ["backend_config_without_override"]
    if not config.is_file():
        return None, ["backend_config_missing"]
    findings = git_state_findings(root, override, "backend_override") + git_state_findings(root, config, "backend_config")
    source = re.sub(r"(?m)(#|//).*$", "", override.read_text(encoding="utf-8"))
    if re.sub(r"\s+", "", source) != EMPTY_S3_BACKEND:
        findings.append("backend_override_unexpected_content")
    try:
        settings = parse_backend_config(config)
    except ValueError as error:
        return None, findings + [str(error)]
    if set(settings) != set(BACKEND_SETTINGS):
        return None, findings + ["backend_config_settings"]
    if project in PLACEHOLDER_PROJECTS or project is None:
        findings.append("placeholder:backend")
    if settings["bucket"] != f"{project}-dev-s3-tfstate":
        findings.append("backend_bucket_mismatch")
    if settings["key"] != f"{project}/dev/{REGION}/{root_name}/terraform.tfstate":
        findings.append("backend_key_mismatch")
    if settings["region"] != REGION:
        findings.append("backend_region_mismatch")
    if settings["use_lockfile"] is not True:
        findings.append("backend_lockfile_disabled")
    if settings["encrypt"] is not True:
        findings.append("backend_encryption_disabled")
    return settings, findings


def strings_in(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings_in(item)


def accounts_in(texts):
    return {found for text in texts for pattern in (ARN_ACCOUNT, BARE_ACCOUNT) for found in pattern.findall(text)}


def value_findings(root_name, values):
    """Placeholder, example and account-consistency findings for effective values."""
    findings = []
    if root_name in SELECTION_CONSUMERS and values.get("technology_selection_reference") is not None:
        findings.append("legacy_selection_not_authorized")
    account = values.get("aws_account_id")
    if values.get("project") in PLACEHOLDER_PROJECTS:
        findings.append("placeholder:project")
    if account in PLACEHOLDER_ACCOUNTS:
        findings.append("placeholder:aws_account_id")
    for key in ENVIRONMENT_INPUTS[root_name]:
        if key in ("project", "aws_account_id"):
            continue
        texts = list(strings_in(values.get(key)))
        accounts = accounts_in(texts)
        if not texts or accounts & PLACEHOLDER_ACCOUNTS \
                or any(pattern.search(text) for text in texts for pattern in PLACEHOLDER_PATTERNS):
            findings.append("placeholder:" + key)
        elif account not in PLACEHOLDER_ACCOUNTS and accounts - {account}:
            findings.append("account_mismatch:" + key)
    return findings


def aws_cli_environment(env, arguments):
    """Ignore profile endpoint settings and refuse explicit alternate endpoint arguments."""
    require(not any(key == "AWS_ENDPOINT_URL" or key.startswith("AWS_ENDPOINT_URL_") for key in env),
            "aws_cli_environment_endpoint")
    require(not any(arg.partition("=")[0] in ("--endpoint-url","--no-verify-ssl") for arg in arguments),
            "aws_cli_argument_endpoint")
    return dict(env, AWS_IGNORE_CONFIGURED_ENDPOINT_URLS="true")


def run_aws(aws, arguments, env):
    if tuple(arguments[:2]) not in READ_ONLY_AWS:
        raise PreflightError("aws_command_not_read_only:" + " ".join(arguments[:2]))
    process = subprocess.run([aws] + arguments + ["--region", REGION, "--output", "json"],
                             env=aws_cli_environment(env, arguments), capture_output=True, text=True, check=False)
    if process.returncode != 0:
        return None
    return json.loads(process.stdout)


def automation_refusal(env):
    """The refusal code when real AWS access must not happen here, else None."""
    if any(env.get(key) for key in CI_MARKERS):
        return "live_refused_in_ci"
    if any(env.get(key) for key in CLOUD_SESSION_MARKERS):
        return "live_refused_in_cloud_session"
    if any(env.get(key) == PLACEHOLDER_CREDENTIAL for key in CREDENTIAL_VARIABLES):
        return "live_refused_placeholder_credentials"
    if any(key == "AWS_ENDPOINT_URL" or key.startswith("AWS_ENDPOINT_URL_") for key in env):
        return "live_refused_endpoint_override"
    return None


def caller_findings(account, aws, env):
    identity = run_aws(aws, ["sts", "get-caller-identity"], env)
    if not isinstance(identity, dict) or not isinstance(identity.get("Account"), str):
        return ["caller_identity_unavailable"]
    if identity["Account"] in PLACEHOLDER_ACCOUNTS:
        return ["caller_account_synthetic"]
    if identity["Account"] != account:
        return ["caller_account_mismatch"]
    return []


def state_bucket_findings(bucket, aws, env):
    """Read-only checks that the State bucket exists, is versioned and private."""
    versioning = run_aws(aws, ["s3api", "get-bucket-versioning", "--bucket", bucket], env)
    if not isinstance(versioning, dict):
        return ["state_bucket_unavailable"]
    findings = [] if versioning.get("Status") == "Enabled" else ["state_bucket_versioning_not_enabled"]
    block = run_aws(aws, ["s3api", "get-public-access-block", "--bucket", bucket], env)
    settings = (block or {}).get("PublicAccessBlockConfiguration", {}) if isinstance(block, dict) else {}
    if not all(settings.get(key) is True for key in ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")):
        findings.append("state_bucket_public_access_not_blocked")
    return findings


def live_findings(root_name, values, aws="aws", env=None, backend=None):
    """Read-only checks against the operator's AWS account. Never run in CI or a cloud session."""
    environment = os.environ if env is None else env
    refusal = automation_refusal(environment)
    if refusal:
        return [refusal]
    findings = caller_findings(values.get("aws_account_id"), aws, environment)
    if findings:
        return findings
    if backend:
        findings += state_bucket_findings(backend["bucket"], aws, environment)
    if root_name == "platform":
        version = values["kubernetes_version"]
        for key, addon in ADDON_NAMES.items():
            catalog = run_aws(aws, ["eks", "describe-addon-versions", "--kubernetes-version", version, "--addon-name", addon], environment)
            available = {item.get("addonVersion") for entry in (catalog or {}).get("addons", []) if entry.get("addonName") == addon
                         for item in entry.get("addonVersions", [])
                         if any(c.get("clusterVersion") == version for c in item.get("compatibilities", []))}
            if values["addon_versions"][key] not in available:
                findings.append("addon_version_unavailable:" + key)
        node = values["node_group"]
        architecture = {"AL2023_x86_64_STANDARD": "x86_64", "AL2023_ARM_64_STANDARD": "arm64"}.get(node["ami_type"])
        release = re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-([0-9]{8})", node["release_version"])
        if architecture is None or release is None:
            findings.append("node_release_unavailable")
        else:
            name = (f"/aws/service/eks/optimized-ami/{version}/amazon-linux-2023/{architecture}/standard/"
                    f"amazon-eks-node-al2023-{architecture}-standard-{version}-v{release.group(1)}/image_id")
            parameter = run_aws(aws, ["ssm", "get-parameter", "--name", name], environment)
            if not isinstance(parameter, dict) or not str(parameter.get("Parameter", {}).get("Value", "")).startswith("ami-"):
                findings.append("node_release_unavailable")
        if values.get("node_https_egress_prefix_list_ids"):
            lists = run_aws(aws, ["ec2", "describe-managed-prefix-lists", "--filters",
                                  f"Name=prefix-list-name,Values=com.amazonaws.{REGION}.s3"], environment)
            actual = {item.get("PrefixListId") for item in (lists or {}).get("PrefixLists", [])} if isinstance(lists, dict) else set()
            if len(actual) != 1 or not actual <= set(values["node_https_egress_prefix_list_ids"]):
                findings.append("s3_prefix_list_mismatch")
    return findings


def preflight(root_name, terraform="terraform", aws="aws", live=False, services=SERVICES, env=None, root=None,
              *, workstation_console=False):
    """Check one root; ``root`` overrides its directory (used by the CI copy check)."""
    default = root_directory(root_name, services)
    root = default if root is None else Path(root)
    require_legacy_selection_absent(root_name, root, env, offline_copy=not (live or workstation_console))
    require_legacy_dependent_absent(root_name, root, env, offline_copy=not (live or workstation_console))
    findings = local_file_findings(root_name, root)
    if live and not findings:
        refusal = automation_refusal(os.environ if env is None else env)
        if refusal:
            return {"root": root_name, "mode": "live", "status": "failed", "findings": [refusal]}
    values = effective_values(root, terraform, env, workstation=live or workstation_console)
    require(all(values.get(k) is None for k in DEPENDENT_KEYS.get(root_name, ())), "legacy_dependency_not_authorized")
    findings += value_findings(root_name, values)
    backend, backend_issues = backend_state(root_name, root, values.get("project"))
    findings += backend_issues
    if live:
        findings += ["live_skipped_offline_findings"] if findings else live_findings(root_name, values, aws, env, backend)
    return {"root": root_name, "mode": "live" if live else "offline", "status": "failed" if findings else "passed",
            "findings": findings}


def migration_findings(root_name, root, aws="aws", env=None):
    """Checks before moving a root's local State into the S3 backend.

    The root is not yet initialized for S3, so values come from
    local.auto.tfvars directly instead of terraform console.
    """
    environment = os.environ if env is None else env
    root = Path(root)
    require_legacy_selection_absent(root_name, root, env)
    require_legacy_dependent_absent(root_name, root, env)
    findings = local_file_findings(root_name, root)
    project, account = local_value(root, "project"), local_value(root, "aws_account_id")
    if project is None or account is None:
        findings.append("local_identity_unreadable")
    elif account in PLACEHOLDER_ACCOUNTS:
        findings.append("placeholder:aws_account_id")
    backend, issues = backend_state(root_name, root, project)
    findings += issues
    if backend is None and not issues:
        findings.append("backend_override_missing")
    if findings:
        return findings
    refusal = automation_refusal(environment)
    if refusal:
        return [refusal]
    return caller_findings(account, aws, environment) or state_bucket_findings(backend["bucket"], aws, environment)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roots", nargs="+", choices=sorted(ENVIRONMENT_INPUTS))
    parser.add_argument("--live", action="store_true", help="also run read-only AWS checks (workstation only)")
    parser.add_argument("--terraform", default="terraform")
    parser.add_argument("--aws", default="aws")
    args = parser.parse_args(argv)
    reports = []
    try:
        for name in args.roots:
            reports.append(preflight(name, args.terraform, args.aws, args.live))
    except PreflightError as error:
        print("Preflight could not run: " + str(error), file=sys.stderr)
        return 2
    print(json.dumps({"aws_api_calls": "read-only" if args.live else 0, "reports": reports}, indent=2))
    return 0 if all(report["status"] == "passed" for report in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
