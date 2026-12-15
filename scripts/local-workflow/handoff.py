#!/usr/bin/env python3
"""Hand root outputs to the roots that consume them (Step 1 item 6).

Workstation only, like run.py. ``network`` reads the applied network root's
``network`` output and writes it as ``network_reference`` into the untracked
``local.auto.tfvars`` of the platform and developer-access roots, replacing an
existing assignment or appending one. The output's scope must name the same
account as each target's ``aws_account_id``. Nothing else in the file changes,
and no AWS API is called beyond what ``terraform output`` needs for the network
root's backend.
"""
import argparse
import fcntl
from datetime import datetime, timedelta, timezone
from types import MethodType
import copy
import hashlib
import importlib.util
import math
import stat
from contextlib import ExitStack
from functools import lru_cache
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import preflight  # noqa: E402

TARGETS = ("platform", "developer-access")


def terraform_output(terraform, root, name, env):
    process = subprocess.run([terraform, "-chdir=" + str(root), "output", "-json", name], env=env,
                             capture_output=True, text=True, check=False)
    if process.returncode != 0:
        raise preflight.PreflightError("terraform_output_failed:" + name + " (apply the root first)")
    value = json.loads(process.stdout)
    if not isinstance(value, dict):
        raise preflight.PreflightError("terraform_output_shape:" + name)
    return value


HCL_TOKEN = re.compile(
    r'(?P<space>[ \t\r]+)|(?P<line>\n)|(?P<comment>\#.*|//.*|/\*[\s\S]*?\*/)'
    r'|(?P<quoted>"(?:[^"\\\n]|\\[^\n])*")|(?P<heredoc><<-?[ \t]*[a-zA-Z_][a-zA-Z0-9_-]*[ \t]*\r?\n)'
    r'|(?P<name>[a-zA-Z_][a-zA-Z0-9_-]*)|(?P<punct>[\[\]{}()=])|(?P<other>.)'
)
PAIRS = {"{": "}", "[": "]", "(": ")"}


def hcl_tokens(text):
    """Yield significant lexical tokens without touching comments or quoted data."""
    cursor = 0
    while cursor < len(text):
        match = HCL_TOKEN.match(text, cursor)
        token, kind = match.group(), match.lastgroup
        end = match.end()
        if kind == "heredoc":
            name = re.search(r"[a-zA-Z_][a-zA-Z0-9_-]*", token).group()
            indent = r"[ \t]*" if token.startswith("<<-") else ""
            terminal = re.compile(r"(?m)^" + indent + re.escape(name) + r"[ \t]*\r?$").search(text, end)
            if terminal is None:
                raise preflight.PreflightError("unterminated_handoff_heredoc")
            end = terminal.end()
        elif text.startswith(('/*', '"', '<<'), cursor) and kind == "other":
            raise preflight.PreflightError("malformed_handoff_token")
        if kind not in ("space", "comment"):
            yield kind, token, cursor, end
        cursor = end


def assignment_span(text, key):
    """Locate a supported top-level assignment, keeping other bytes."""
    tokens = list(hcl_tokens(text))
    pending = []
    candidates = []
    for index, (kind, token, start, end) in enumerate(tokens):
        if kind == "punct":
            if token in PAIRS:
                pending.append(PAIRS[token])
            elif token in PAIRS.values():
                if not pending or pending.pop() != token:
                    raise preflight.PreflightError("unbalanced_assignment:" + key)
        if pending or kind != "name" or token != key:
            continue
        if index and tokens[index - 1][0] != "line":
            continue
        if index + 1 < len(tokens) and tokens[index + 1][1] == "=":
            candidates.append((index, start))
    if pending:
        raise preflight.PreflightError("unbalanced_assignment:" + key)
    if len(candidates) > 1:
        raise preflight.PreflightError("duplicate_assignment:" + key)
    if not candidates:
        return None
    index, start = candidates[0]
    value = index + 2
    while value < len(tokens) and tokens[value][0] == "line":
        value += 1
    if value >= len(tokens):
        raise preflight.PreflightError("missing_assignment_value:" + key)
    if tokens[value][1] == "{":
        depth = 1
        value += 1
        while depth:
            kind, token, _, _ = tokens[value]
            if kind == "punct":
                depth += (token == "{") - (token == "}")
            value += 1
    elif tokens[value][1] == "null":
        value += 1
    elif key == "artifact_object_version" and tokens[value][0] == "quoted":
        literal = tokens[value][1]
        if "${" in literal or "%{" in literal:
            raise preflight.PreflightError("unsupported_assignment_value:" + key)
        value += 1
    else:
        raise preflight.PreflightError("unsupported_assignment_value:" + key)
    if value < len(tokens) and tokens[value][0] != "line":
        raise preflight.PreflightError("trailing_assignment_value:" + key)
    return start, tokens[value - 1][3]


REFERENCE = "technology_selection_reference"
LOCAL = preflight.LOCAL_FILE
REPO = preflight.REPOSITORY
PRODUCER = "technology-selection"
# Edge order also determines the order of approved targets.
SELECTION = {
    "artifactory": ("E093", "selection_account_id"),
    "data-streaming": ("E094", "scope"),
    "data-warehouse": ("E095", "scope"),
    "database": ("E096", "scope"),
    "external-services": ("E097", "aws_account_id"),
    "network-protection": ("E098", "scope"),
    "network": ("E099", "aws_account_id"),
    "observability": ("E100", "scope"),
    "ops-automation": ("E101", "scope"),
    "platform-addons": ("E102", "scope"),
    "platform": ("E103", "aws_account_id"),
    "registry": ("E104", "aws_account_id"),
    "security-baseline": ("E105", "scope"),
    "vault-config": ("E106", "selection_account_id"),
}
SCOPE = {"project", "environment", "partition", "account_id", "region"}
LIMIT = 4 * 1024 * 1024
require = preflight.require


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _strict(raw, *, selection=True):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate_key")
        return obj

    def invalid(_):
        raise preflight.Rejected("invalid_number")

    def finite(value):
        number = float(value)
        require(math.isfinite(number), "invalid_number")
        return number

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid,
                      parse_float=invalid if selection else finite)


def _assignments(text):
    """Index simple top-level tfvars attributes without evaluating expressions."""
    items, stack, line = {}, [], []
    require("\x00" not in text, "input_encoding")
    for entry in hcl_tokens(text + "\n"):
        kind, token, start, end = entry
        if kind == "line" and not stack:
            if line:
                key = line[0][1]
                require(len(line) >= 3 and line[0][0] == "name" and line[1][1] == "="
                        and key not in items, "ambiguous_input")
                items[key] = text[line[2][2]:line[-1][3]]
                line = []
            continue
        if kind in ("quoted", "heredoc"):
            literal = text[start:end]
            require("$" + "{" not in literal and "%{" not in literal, "input_template")
        if token in PAIRS:
            stack.append(PAIRS[token])
        elif token in PAIRS.values():
            require(stack and stack.pop() == token, "input_brackets")
        elif not stack and token == "=":
            require(len(line) == 1, "input_assignment")
        line.append(entry)
    require(not stack and not line, "incomplete_input")
    return items


def _literal(token):
    require(re.fullmatch(r'"[a-z0-9_-]+"', token), "input_literal")
    return token[1:-1]


def _scope_object(value):
    tokens = [t for _, t, _, _ in hcl_tokens(value)]
    require(tokens[0] == "{" and tokens[-1] == "}", "scope_object")
    fields = {}
    i = 1
    while i < len(tokens) - 1:
        if tokens[i] == "\n":
            i += 1
            continue
        key, sep, literal = tokens[i:i + 3]
        if sep == ":":
            key = _literal(key)
        else:
            require(sep == "=", "scope_separator")
        require(key in SCOPE and key not in fields, "scope_key")
        fields[key] = _literal(literal)
        i += 3
        require(tokens[i] in (",", "\n", "}"), "scope_separator")
        if tokens[i] == ",":
            i += 1
    require(set(fields) == SCOPE, "scope_fields")
    return fields


def _scope(name, items):
    mode = SELECTION[name][1]
    if mode == "scope":
        return _scope_object(items["scope"])
    return dict(project=_literal(items["project"]), account_id=_literal(items[mode]),
                environment="dev", partition="aws", region=preflight.REGION)


def _reference(text, items):
    span = assignment_span(text, REFERENCE)
    require((span is not None) == (REFERENCE in items), "selection_span")
    value = items.get(REFERENCE, "null")
    if value == "null":
        return None
    require("\\" not in value, "selection_escape")
    parsed = _strict(value.encode())
    require(type(parsed) is dict, "selection_object")
    return parsed


def stage_assignment(raw, key, value, *, selection=False):
    """Construct one replacement without normalizing any surrounding bytes."""
    text = raw.decode("utf-8") if raw is not None else ""
    if selection:
        require(raw is not None and key == REFERENCE and type(value) is dict, "selection_assignment")
        _reference(text, _assignments(text))
    else:
        require(key != REFERENCE, "selection_writer_required")
    newline = "\r\n" if "\r\n" in text else "\n"
    rendered = key + " = " + json.dumps(value, indent=2, sort_keys=True, allow_nan=False).replace("\n", newline)
    span = assignment_span(text, key)
    if span:
        text = text[:span[0]] + rendered + text[span[1]:]
    else:
        if text and not text.endswith("\n"):
            text += newline
        text += rendered + newline
    staged = text.encode()
    if selection:
        require(len(staged) <= LIMIT and preflight.canonical(_reference(text, _assignments(text)))
                == preflight.canonical(value), "selection_roundtrip")
    return staged


def _directory(path):
    path = path.absolute()
    require(".." not in path.parts, "unsafe_directory")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        require(stat.S_ISDIR(info.st_mode), "unsafe_directory")
    return info.st_dev, info.st_ino


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _read(path, *, writable=False, strict=False, limit=LIMIT):
    parent = _directory(path.parent)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and (limit is None or info.st_size <= limit), "unsafe_input")
    if writable:
        require(info.st_uid == os.getuid() and not info.st_mode & 0o7000, "assignment_owner")
    if strict:
        require(info.st_nlink == 1 and stat.S_IMODE(info.st_mode) in (0o400, 0o600)
                and info.st_mode & stat.S_IWUSR and os.access(path, os.W_OK), "selection_permissions")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        require(_identity(os.fstat(stream.fileno())) == _identity(info), "input_changed")
        data = stream.read() if limit is None else stream.read(limit + 1)
        require(len(data) == info.st_size and _identity(os.fstat(stream.fileno())) == _identity(info)
                and _identity(path.lstat()) == _identity(info) and _directory(path.parent) == parent,
                "input_changed")
    return data, (parent, _identity(info))


def _preimage(path, strict=False):
    parent = _directory(path.parent)
    try:
        path.lstat()
    except FileNotFoundError:
        require(not strict, "missing_selection_file")
        return None, (parent, None)
    return _read(path, writable=True, strict=strict, limit=LIMIT if strict else None)


class _Ambiguous(preflight.PreflightError):
    pass


def _replace_assignment(path, expected_raw, staged_raw, *, strict_selection=False, identity):
    """Cooperative preimage CAS. A failed durability barrier cannot be rolled back."""
    expected = (expected_raw, identity)
    require(_preimage(path, strict_selection) == expected, "assignment_changed_before_replace")
    with ExitStack() as cleanup:
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        cleanup.callback(os.close, directory)
        parent = os.fstat(directory)
        require((parent.st_dev, parent.st_ino) == identity[0], "assignment_directory_changed")
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".handoff-",
                                         suffix=".tmp", delete=False) as stream:
            pending = Path(stream.name).name
            temporary = os.fstat(stream.fileno())
            def discard():
                try:
                    if os.path.samestat(temporary, os.stat(pending, dir_fd=directory, follow_symlinks=False)):
                        os.unlink(pending, dir_fd=directory)
                except FileNotFoundError:
                    pass
            cleanup.callback(discard)
            os.fchmod(stream.fileno(), 0o600)
            stream.write(staged_raw)
            stream.flush()
            if identity[1] is not None:
                os.fchmod(stream.fileno(), stat.S_IMODE(identity[1][2]))
            os.fsync(stream.fileno())
            written = os.fstat(stream.fileno())
        require(_identity(os.stat(pending, dir_fd=directory, follow_symlinks=False)) == _identity(written)
                and _preimage(path, strict_selection) == expected, "assignment_changed_before_replace")
        os.replace(pending, path.name, src_dir_fd=directory, dst_dir_fd=directory)
        try:
            os.fsync(directory)
            data, current = _preimage(path, strict_selection)
            require(data == staged_raw and current[1][:5] == _identity(written)[:5], "assignment_readback")
            return current
        except Exception:
            raise _Ambiguous("assignment_result_ambiguous") from None


def write_assignment(path, key, value):
    raw, identity = _preimage(path)
    _replace_assignment(path, raw, stage_assignment(raw, key, value), identity=identity)


def _loaded(root):
    return sorted(p.name for p in root.iterdir() if p.name in ("terraform.tfvars", "terraform.tfvars.json")
                  or p.name.endswith((".auto.tfvars", ".auto.tfvars.json")))


def _inputs(root, *, selected=False):
    parent = _directory(root)
    names = _loaded(root)
    if selected:
        require({"terraform.tfvars", LOCAL} <= set(names) <= {"terraform.tfvars", "features.auto.tfvars", LOCAL},
                "selection_input_inventory")
    files, identities, total = {}, {}, 0
    for name in names:
        local = selected and name == LOCAL
        raw, identity = _read(root / name, writable=local, strict=local, limit=min(LIMIT, 4 * LIMIT - total))
        total += len(raw)
        files[name], identities[name] = raw, identity
    require(_directory(root) == parent and names == _loaded(root)
            and all(_identity((root / n).lstat()) == identities[n][1] for n in names), "input_race")
    return files, identities


def scan_legacy_selection(root):
    """Even a lower-precedence non-null assignment blocks the legacy route."""
    seen = False
    for name, raw in _inputs(root)[0].items():
        if name.endswith(".json"):
            items = _strict(raw, selection=False)
            require(type(items) is dict and items.get(REFERENCE) is None, "legacy_selection_not_authorized")
        else:
            text = raw.decode("utf-8-sig")
            items = _assignments(text)
            require(_reference(text, items) is None, "legacy_selection_not_authorized")
        if REFERENCE in items:
            require(not seen, "legacy_selection_not_authorized")
            seen = True


def scan_legacy_dependencies(root_name, root):
    keys = preflight.DEPENDENT_KEYS.get(root_name, ())
    if not keys:
        return
    seen = set()
    for name, raw in _inputs(root)[0].items():
        encoded = name.endswith(".json")
        items = _strict(raw, selection=False) if encoded else _assignments(raw.decode("utf-8"))
        require(type(items) is dict, "legacy_input_shape")
        for key in set(keys).intersection(items):
            require(key not in seen and (items[key] is None if encoded else items[key] == "null"),
                    "legacy_dependency_not_authorized")
            seen.add(key)


def _operations(stack, roots):
    guard = preflight._workflow_module("run").guarded_plan_operation
    checks = []
    for name in sorted(roots):
        root = roots[name]
        parent = _directory(root)
        checks.append((root, parent, stack.enter_context(guard(root))))

    def check():
        for root, parent, marker in checks:
            require(_directory(root) == parent, "operation_directory_changed")
            marker()
    return check


def _source_module(name, path):
    require(path.resolve(strict=True) == path and path.is_file(), "module_path")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


@lru_cache(maxsize=1)
def _binder():
    """Use the reviewed binder, its sibling catalog and its own vendor integrity check."""
    ci = REPO / "scripts/ci"
    vendor = REPO / "kubernetes/vendor/fastjsonschema"
    _directory(vendor / "fastjsonschema")
    lock = REPO / "kubernetes/dependencies.lock.json"
    require(lock.resolve(strict=True) == lock, "vendor_lock")
    pins = _strict(lock.read_bytes(), selection=False)["fastjsonschema"]["files"]
    for relative in pins:
        path = vendor / relative
        require(path.is_relative_to(vendor) and path.resolve(strict=True) == path, "vendor_path")
    original = sys.path[:]
    prior = sys.modules.get("integration_catalog")
    try:
        for name, module in tuple(sys.modules.items()):
            if name == "fastjsonschema" or name.startswith("fastjsonschema."):
                path = Path(module.__file__)
                require(path.relative_to(vendor).as_posix() in pins and path.resolve() == path, "vendor_shadow")
        sys.modules["integration_catalog"] = _source_module("integration_catalog", ci / "integration_catalog.py")
        binder = _source_module("_handoff_binding", ci / "draft_interface_binding.py")
        require(Path(binder.fastjsonschema.__file__) == vendor / "fastjsonschema/__init__.py", "vendor_shadow")
        return binder
    finally:
        sys.path[:] = original
        if prior is None:
            sys.modules.pop("integration_catalog", None)
        else:
            sys.modules["integration_catalog"] = prior


def _offline_environment():
    # The future host must start with a minimal environment. Inspect names first.
    allowed = (preflight._TF_HOST_ENV - {"HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"}
               | {"AWS_REGION", "AWS_DEFAULT_REGION", "AWS_EC2_METADATA_DISABLED", "TF_INPUT", "TF_IN_AUTOMATION"})
    require(all(key in allowed for key in os.environ), "selection_environment")
    return preflight.terraform_environment(REPO)


def _roots(names):
    catalog = preflight.check_catalog(preflight.load_root_catalog(), preflight.ROOT_CATALOG_CANONICAL_SHA256)
    result = {}
    for name in (*names, PRODUCER):
        path = REPO / catalog[name]["dev_path"]
        require(path == preflight.SERVICES / name, "selection_directory")
        _directory(path)
        require(preflight.git_work_tree(path) == REPO, "selection_worktree")
        result[name] = path
    return result


def _request(root_ids, expected_scope):
    require(type(root_ids) in (tuple, list, set, frozenset) and 0 < len(root_ids) <= len(SELECTION)
            and all(type(n) is str and n in SELECTION for n in root_ids)
            and len(set(root_ids)) == len(root_ids), "selection_targets")
    require(type(expected_scope) is dict and set(expected_scope) == SCOPE
            and all(type(v) is str for v in expected_scope.values())
            and expected_scope["environment"] == "dev" and expected_scope["partition"] == "aws"
            and expected_scope["region"] == preflight.REGION
            and re.fullmatch("[0-9]{12}", expected_scope["account_id"])
            and re.fullmatch("[a-z]([a-z0-9-]{0,8}[a-z0-9])?", expected_scope["project"])
            and not re.search("aws|amazon|cognito", expected_scope["project"]), "selection_scope")
    return tuple(n for n in SELECTION if n in root_ids), dict(expected_scope)


def _inventory(files):
    return preflight.canonical({name: _sha(raw) for name, raw in files.items()})


def _target(name, root, scope, observed, commit, validator):
    require(type(observed) is dict and set(observed) == {
        "scope", "local_sha256", "input_inventory_sha256", "effective_reference"}, "target_observation")
    require(not preflight.git_state_findings(root, root / LOCAL, "local"), "local_visibility")
    files, identities = _inputs(root, selected=True)
    for filename, raw in files.items():
        if filename == LOCAL:
            continue
        relative = (root / filename).relative_to(REPO).as_posix()
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", "--", relative],
                                 cwd=REPO, capture_output=True)
        source = subprocess.run(["git", "cat-file", "blob", commit + ":" + relative],
                                cwd=REPO, capture_output=True)
        require(tracked.returncode == source.returncode == 0 and source.stdout == raw, "baseline_changed")
        baseline = _assignments(raw.decode("utf-8"))
        require(REFERENCE not in baseline, "baseline_reference")
        if filename == "features.auto.tfvars":
            require(not (baseline.keys() & (SCOPE | {"scope", "selection_account_id", "aws_account_id"})),
                    "feature_scope")
    text = files[LOCAL].decode("utf-8")
    items = _assignments(text)
    require(_scope(name, items) == scope == observed["scope"] and observed["local_sha256"] == _sha(files[LOCAL])
            and observed["input_inventory_sha256"] == _inventory(files), "target_inputs")
    previous = _reference(text, items)
    if previous is not None:
        validator(previous, expected_scope=scope)
        validator(observed["effective_reference"], expected_scope=scope)
    require(preflight.canonical(previous) == preflight.canonical(observed["effective_reference"]),
            "effective_reference")
    return files, identities


def _observe(names, scope, read_observation):
    env = _offline_environment()
    observation = read_observation(names)
    require(type(observation) is dict and set(observation) == {
        "context_bytes", "context_digest", "now", "envelopes", "producer_snapshot_bytes",
        "consumer_commit", "consumer_tree", "target_inputs"}, "observation_fields")
    snapshot = observation["producer_snapshot_bytes"]
    envelopes = observation["envelopes"]
    inputs = observation["target_inputs"]
    now = observation["now"]
    require(type(snapshot) is bytes and len(snapshot) <= 131072
            and type(envelopes) is dict and set(envelopes) == {SELECTION[n][0] for n in names}
            and type(inputs) is dict and set(inputs) == set(names), "observation_inventory")
    commit, tree = preflight.git_identity(REPO, env)
    require((commit, tree) == (observation["consumer_commit"], observation["consumer_tree"]), "source_changed")
    roots = _roots(names)
    binder = _binder()
    context = observation["context_bytes"]
    generation = payload = None
    for name in names:
        edge = SELECTION[name][0]
        results = binder.bind_root(name, [name + ":selection-bound"], scope, {edge: envelopes[edge]}, {},
                                   context_bytes=context, context_digest=observation["context_digest"],
                                   now=now, producer_snapshots={edge: snapshot})
        require(set(results) == {edge}, "binding_inventory")
        result = results[edge]
        require(result["status"] == "READY_OFFLINE" and result["activation_permitted"] is False
                and result["edge"] == edge and result["payload"]["scope"] == scope
                and binder.digest(result["payload"]) == result["payload_sha256"], "binding_blocked")
        current = {k: result[k] for k in ("source_commit", "source_tree", "state_identity", "payload_sha256")}
        if generation is None:
            generation, payload = current, result["payload"]
        require(binder.digest(current) == binder.digest(generation) and result["payload"] == payload,
                "generation_changed")
    authenticated = _strict(context)
    require(commit in authenticated["reviewed_commits"] and authenticated["reviewed_commit_trees"][commit] == tree,
            "consumer_not_reviewed")
    validator = binder._selection_validator()
    targets = {name: _target(name, roots[name], scope, inputs[name], commit, validator) for name in names}
    require(preflight.git_identity(REPO, _offline_environment()) == (commit, tree), "source_changed")
    invariant = dict(scope=scope, consumer_commit=commit, consumer_tree=tree,
                     producer=dict(root=PRODUCER, phase=PRODUCER + ":resolved"), **generation)
    return invariant, payload, targets, now


def _ids(names):
    return [{"root": n, "edge_id": SELECTION[n][0]} for n in names]


class _Plan:
    """Ephemeral private bytes. Only the summary is suitable for display."""
    __slots__ = ("_invariant", "_targets", "_proposed", "_now")

    def __init__(self, invariant, targets, proposed, now):
        self._invariant, self._targets, self._proposed, self._now = invariant, targets, proposed, now

    @property
    def summary(self):
        return dict(status="STAGED_OFFLINE", targets=_ids(self._targets), activation_permitted=False)

    def __reduce__(self):
        raise TypeError("private_selection_plan")

    def subject(self, operation_id):
        targets = []
        for name, (files, _) in self._targets.items():
            targets.append(dict(root=name, edge_id=SELECTION[name][0], input=REFERENCE,
                                preimage_sha256=_sha(files[LOCAL]), postimage_sha256=_sha(self._proposed[name]),
                                input_inventory_sha256=_inventory(files)))
        return dict(purpose="selection-handoff-offline", operation_id=operation_id, targets=targets,
                    **self._invariant)


def prepare_selection_handoff(*, root_ids, expected_scope, read_observation):
    """Reviewed OFFLINE host only. No user-selected callback, CLI, receipt or activation.

    read_observation(ordered_root_tuple) must independently acquire the clock, raw
    context and digest, envelopes, producer snapshot, reviewed consumer commit/tree
    and effective target inputs. Inventory is canonical SHA-256 of basename to raw
    SHA-256. The host must rule out alternate variable sources and restrict dummy
    inputs to separately approved isolated fixtures. Never persist the returned plan.
    """
    try:
        names, scope = _request(root_ids, expected_scope)
        invariant, payload, targets, now = _observe(names, scope, read_observation)
        proposed = {n: stage_assignment(files[LOCAL], REFERENCE, payload, selection=True)
                    for n, (files, _) in targets.items()}
        return _Plan(invariant, targets, proposed, now)
    except Exception:
        raise preflight.Rejected("selection_preparation_blocked") from None


class _JournalHost:
    """Provision only in an isolated reviewed process with independent live readers.

    Every worker must share one private, durable, rollback-protected directory.
    The host authenticates the authority and acquisition channels, including
    revocation and current effective inputs. Local checks cannot establish that
    trust or prevent replay on a restored or separate host. Quarantine ambiguous
    claims for independent reconciliation and require fresh operation and approval.
    """

    def __init__(self, *, read_observation, read_approval, directory_fd, directory_path):
        require(sys.platform.startswith("linux") and callable(read_observation)
                and callable(read_approval) and read_observation is not read_approval
                and type(directory_fd) is int, "host_capabilities")
        path = Path(directory_path)
        require(path.is_absolute() and str(path) == os.fspath(directory_path)
                and path != Path("/") and path.anchor == "/"
                and not any(path.is_relative_to(base) for base in
                            (REPO, Path("/tmp"), Path("/var/tmp"), Path("/run"), Path("/dev")))
                and not REPO.is_relative_to(path), "host_location")
        self._path = path
        self._reader, self._authority = read_observation, read_approval
        self._fd = os.dup(directory_fd)
        self._active = self._binding = self._claimed = None
        try:
            self._directory()
        except BaseException:
            self.close()
            raise

    def close(self):
        if self._fd is not None:
            fd, self._fd = self._fd, None
            os.close(fd)

    def _directory(self):
        require(self._fd is not None and self._path.resolve(strict=True) == self._path
                and os.readlink(f"/proc/self/fd/{self._fd}") == str(self._path), "journal_path")
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
        with ExitStack() as stack:
            fd = os.open("/", flags)
            stack.callback(os.close, fd)
            for part in self._path.parts[1:]:
                parent = os.fstat(fd)
                require(parent.st_uid in (0, os.getuid()) and not parent.st_mode & 0o022, "journal_parent")
                fd = os.open(part, flags, dir_fd=fd)
                stack.callback(os.close, fd)
            info = os.fstat(self._fd)
            require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
                    and stat.S_IMODE(info.st_mode) == 0o700 and os.path.samestat(info, os.fstat(fd)),
                    "journal_directory")

    def _file(self, name, fd):
        self._directory()
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
                and stat.S_IMODE(info.st_mode) == 0o600 and os.path.samestat(
                    info, os.stat(name, dir_fd=self._fd, follow_symlinks=False)), "journal_file")
        return info

    def _approve(self, subject):
        # The independent reader must supply current raw bytes and a separately
        # authenticated digest, never a digest calculated from candidate bytes.
        raw, anchor = self._authority(copy.deepcopy(subject))
        require(type(raw) is bytes and len(raw) <= 262144 and type(anchor) is str
                and _sha(raw) == anchor, "host_anchor")
        doc = _strict(raw)
        require(type(doc) is dict and set(doc) == {"approval_id", "status", "subject", "issued_at", "expires_at"}
                and doc["status"] == "APPROVED" and re.fullmatch("AP-[A-Z0-9-]{3,60}", doc["approval_id"])
                and doc["approval_id"] not in self._reserved
                and preflight.canonical(doc["subject"]) == preflight.canonical(subject), "host_approval")
        start, end = (preflight.timestamp(doc[k]) for k in ("issued_at", "expires_at"))
        now = datetime.now(timezone.utc)
        require(1 <= (end - start).total_seconds() <= 900 and start <= now < end
                and now <= self._until, "host_window")
        return raw, anchor, doc["approval_id"]

    def _check(self):
        self._directory()
        if self._claimed is not None:
            subject, approved = self._claimed
            require(self._approve(subject) == approved, "host_revoked")
            self._directory()


class TrustedHandoffHost(_JournalHost):
    def _begin(self, stack, reader, consumer):
        require(self._active is None, "host_busy")
        for callback, method in ((reader, TrustedHandoffHost.read_observation),
                                 (consumer, TrustedHandoffHost.consume_authorization)):
            require(type(callback) is MethodType and callback.__self__ is self
                    and callback.__func__ is method, "host_callback")
        self._directory()
        self._active = True
        stack.callback(self._finish)

    def _finish(self):
        self._active = self._binding = self._claimed = None

    def read_observation(self, request):
        """Acquire anew on every rebind. Never substitute a staged postimage."""
        require(self._active, "inactive_host")
        self._directory()
        observation = copy.deepcopy(self._reader(request))
        now = datetime.now(timezone.utc)
        stamp = observation["now"]
        data = observation.get("bundle_observation", observation)
        raw = data["context_bytes"]
        require(type(raw) is bytes and len(raw) <= 4_000_000 and _sha(raw) == data["context_digest"],
                "host_context")
        context = _strict(raw)
        retrieved = preflight.timestamp(context["retrieved_at"])
        require(stamp.utcoffset() == timedelta(0) and now - timedelta(minutes=30) <= retrieved
                <= preflight.timestamp(context["now"]) <= stamp <= now, "host_clock")
        observation["now"] = now
        self._until = retrieved + timedelta(minutes=30)
        self._reserved = set()
        if data is observation:
            for envelope in data["envelopes"].values():
                doc = _strict(envelope)
                self._reserved.update([doc["approval_ref"], *doc["evidence_refs"]])
        binding = preflight.canonical({k: v for k, v in context.items()
                                       if k not in ("retrieved_at", "now", "context_sha256")})
        require(self._binding in (None, binding), "host_authority_drift")
        self._binding = binding
        self._check()
        return observation

    def _consume_plan(self, plan, operation_id):
        require(type(plan) in (_Plan, _DependentPlan) and self._active is True
                and self._binding is not None and self._claimed is None, "host_plan")
        subject = plan.subject(operation_id)
        require((subject["consumer_commit"], subject["consumer_tree"]) ==
                preflight.git_identity(REPO, _offline_environment()), "host_generation")
        self._reserved.update(getattr(plan, "reserved", ()))
        self._active = preflight.canonical(subject)
        return _consume(subject, self.consume_authorization, self._reserved)

    def consume_authorization(self, subject):
        require(type(self._active) is str and self._active == preflight.canonical(subject)
                and subject["purpose"] in ("selection-handoff-offline", "dependent-handoff-offline-v1")
                and self._claimed is None, "host_subject")
        return _claim_approved_operation(self, subject)


def _claim_approved_operation(self, subject):
    require(type(self) in (TrustedHandoffHost, TrustedVendorOperationHost)
            and self._active == preflight.canonical(subject) and self._claimed is None, "claim_session")
    self._active = True
    op = subject["operation_id"]
    require(type(op) is str and op.strip() and op.isprintable() and len(op.encode()) <= 256, "host_operation")
    ambiguous = False
    try:
        approved = self._approve(subject)
        raw, anchor, approval = approved
        self._directory()
        lock = "journal.lock"
        flags = os.O_NOFOLLOW | os.O_NONBLOCK
        with ExitStack() as stack:
            fd = os.open(lock, flags | os.O_RDWR | os.O_CREAT, 0o600, dir_fd=self._fd)
            stack.callback(os.close, fd)
            self._file(lock, fd)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._file(lock, fd)
            names = ("ap-" + _sha(approval.encode()), "op-" + _sha(op.encode()))
            for name in names:
                try:
                    os.stat(name, dir_fd=self._fd, follow_symlinks=False)
                except FileNotFoundError:
                    continue
                raise preflight.Rejected("journal_conflict")
            require(self._approve(subject) == approved, "host_changed")
            record = dict(schema_version=1, approval_id=approval, operation_sha256=names[1][3:],
                          subject_sha256=preflight.canonical(subject), authorization_sha256=anchor,
                          consumed_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
            payload = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
            created = {}
            for name in names:
                self._file(lock, fd)
                ambiguous = True
                out = os.open(name, flags | os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=self._fd)
                try:
                    self._file(name, out)
                    require(os.write(out, payload) == len(payload), "journal_short")
                    os.fsync(out)
                    created[name] = self._file(name, out)
                finally:
                    os.close(out)
            os.fsync(self._fd)
            for name in names:
                self._file(lock, fd)
                check = os.open(name, flags | os.O_RDONLY, dir_fd=self._fd)
                try:
                    require(os.path.samestat(created[name], self._file(name, check))
                            and os.read(check, len(payload) + 1) == payload
                            and self._file(name, check).st_size == len(payload), "journal_readback")
                finally:
                    os.close(check)
            self._claimed = (copy.deepcopy(subject), approved)
            self._check()
            self._file(lock, fd)
        return raw, anchor, dict(approval_id=approval, operation_id=op,
                                 authorization_sha256=anchor, status="CONSUMED_ONCE")
    except BaseException:
        raise preflight.Rejected("journal_ambiguous" if ambiguous else "journal_refused") from None



_VENDOR_ACTIONS = {
    "sonar.project.create": ("POST","api/projects/create"),
    "sonar.gate.create": ("POST","api/qualitygates/create"),
    "sonar.condition.create": ("POST","api/qualitygates/create_condition"),
    "sonar.condition.update": ("POST","api/qualitygates/update_condition"),
    "sonar.gate.select": ("POST","api/qualitygates/select"),
    "sonar.new-code.set": ("POST","api/new_code_periods/set"),
    "sumo.cloudtrail-source.create": ("POST","sources"),
    "dd.lake.subscriber.create": ("POST","CreateSubscriber"),
    "dd.lake.notification.create": ("POST","CreateSubscriberNotification"),
    **{f"appd.{resource}.{action}": (method, collection)
       for resource, collection in (("health-rule","health-rules"),("policy","policies"))
       for action, method in (("create","POST"),("update","PUT"))},
}


def _vendor_preimage(binder, purpose, doc, proofs):
    current = doc["current"]
    vendor = purpose.split(".")[0]
    if vendor == "dd":
        fields = ("scope sts_account sts_arn sts_user_id lake_arn subscriber_inventory_sha256 owned_subscriber_id "
                  "owned_subscriber_arn owned_role_arn source_pairs_sha256 tags_sha256 disjoint_source_review_sha256")
        if purpose == "dd.lake.notification.create":
            fields += (" subscriber_status subscriber_endpoint notification_absence_document target_role_document "
                       "passrole_document secret_metadata_document endpoint header_name http_method")
            require(current["owned_subscriber_id"] and current["subscriber_status"] == "READY"
                    and current["subscriber_endpoint"] in (None, "") and current["header_name"] == "DD-API-KEY"
                    and current["http_method"] == "POST", "vendor_notification")
        else:
            require(all(current[k] is None for k in ("owned_subscriber_id","owned_subscriber_arn","owned_role_arn")),
                    "vendor_subscriber_exists")
        require(current["scope"] == doc["scope"] and current["sts_account"] == doc["scope"]["account_id"]
                and current["sts_arn"] == doc["authority_identity"]["writer_principal_id"], "vendor_sts")
    else:
        fields = {
            "sonar": ("origin organization project_key project_id project_inventory_sha256 gate_id gate_inventory_sha256 "
                      "gate_assignment_inventory_sha256 gate_builtin gate_default condition_inventory_sha256 "
                      "new_code_configuration managed_state_sha256"),
            "appd": ("origin account_id application_id application_name application_inventory_sha256 "
                     "health_rule_inventory_sha256 policy_inventory_sha256 target_detail_sha256"),
            "sumo": ("origin organization_id collector_id collector_name collector_inventory_sha256 "
                     "source_inventory_sha256 target_detail_sha256"),
        }[vendor]
        require(current["origin"] == doc["origin"], "vendor_preimage_origin")
        if purpose.startswith("sonar.condition.") or purpose == "sonar.gate.select":
            require(current["gate_id"] and current["gate_builtin"] is False and current["gate_default"] is False,
                    "vendor_shared_gate")
    binder._sec_shape(current, fields)
    digests = {preflight.canonical(value) for value in proofs.values()}
    for key, value in current.items():
        if key.endswith("_sha256"):
            if value is None and key == "target_detail_sha256" and purpose.endswith(".create"):
                continue
            require(binder._sec_hash(value) in digests, "vendor_inventory_evidence")
        elif key.endswith("_document"):
            require(preflight.canonical(value) in digests, "vendor_preimage_evidence")


class TrustedVendorOperationHost(_JournalHost):
    """Single-target workstation session. A remote fencing and visibility
    authority is required throughout, independently of the local journal.
    """

    def __init__(self, *, purpose, operation_id, scope, read_observation, read_approval,
                 credential_provider, exclusive_writer, directory_fd, directory_path):
        require(purpose in _VENDOR_ACTIONS and type(operation_id) is str and operation_id.strip()
                and operation_id.isprintable() and len(operation_id.encode()) <= 256
                and callable(credential_provider) and callable(exclusive_writer)
                and len({id(x) for x in (credential_provider, exclusive_writer, read_observation, read_approval)}) == 4,
                "vendor_provider")
        _, self.scope = _request(("platform",), scope)
        self.purpose, self.operation_id = purpose, operation_id
        self._credentials, self._exclusive = credential_provider, exclusive_writer
        self._stack = ExitStack()
        self._spent = self._sent = False
        self._client = None
        super().__init__(read_observation=read_observation, read_approval=read_approval,
                         directory_fd=directory_fd, directory_path=directory_path)

    def close(self):
        try:
            self._stack.close()
        finally:
            self._active = None
            super().close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def bind(self, target):
        require(self._client is None and self._active is None and not self._spent and type(target) is dict,
                "vendor_used")
        self._directory()
        self._target = copy.deepcopy(target)
        key = preflight.canonical(target)
        name = "target-" + key
        fd = os.open(name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=self._fd)
        self._stack.callback(os.close, fd)
        self._file(name, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self._lock = (name, fd)
        self._lease = self._stack.enter_context(self._exclusive(self.purpose, copy.deepcopy(target)))
        self._active = True
        self._initial = self._observe_vendor()

    def _observe_vendor(self):
        self._file(*self._lock)
        raw, anchor, context_raw, context_anchor, documents = self._reader(self.purpose, copy.deepcopy(self._target))
        require(type(raw) is bytes and len(raw) <= 4000000 and _sha(raw) == anchor, "vendor_anchor")
        binder = _binder()
        _, context = binder._anchored(context_raw, context_anchor)
        doc = _strict(raw)
        shape = binder._sec_shape
        shape(doc, "schema_version kind purpose scope consumer_commit consumer_tree selection_payload_sha256 "
              "profile_binding_sha256 dependency_bundle_sha256 security_observation_sha256 vendor tenant_id "
              "api_version origin target owner current desired action authority_identity evidence_refs observed_at valid_until")
        owner, lease, action = doc["owner"], doc["authority_identity"], doc["action"]
        shape(owner, "tenant_id parent_id resource_id owner_identity_sha256 inventory_document visibility_document "
              "writer_document credential_identity_document owner_review_document")
        shape(lease, "authority_id reader_principal_id writer_principal_id target_sha256 lease_id lease_epoch "
              "issued_at expires_at authority_receipt_document")
        shape(action, "method api_operation target nonsecret_parameters")
        now = datetime.now(timezone.utc)
        stamp = preflight.timestamp
        require(type(doc["schema_version"]) is int and doc["schema_version"] == 1
                and doc["vendor"] == self.purpose.split(".")[0] and doc["api_version"]
                and doc["kind"] == "vendor-operation-observation-v1" and doc["purpose"] == self.purpose
                and doc["scope"] == self.scope and doc["target"] == action["target"] == self._target
                and doc["tenant_id"] == owner["tenant_id"] and doc["tenant_id"]
                and re.fullmatch(r"https://[a-z0-9.-]+", doc["origin"])
                and (action["method"],action["api_operation"]) == _VENDOR_ACTIONS[self.purpose]
                and lease["target_sha256"] == preflight.canonical(self._target)
                and lease["reader_principal_id"] != lease["writer_principal_id"]
                and stamp(lease["issued_at"]) <= now < stamp(lease["expires_at"])
                and now - timedelta(minutes=30) <= stamp(context["retrieved_at"]) <= stamp(context["now"]) <= now
                and now - timedelta(minutes=30) <= stamp(doc["observed_at"]) <= now < stamp(doc["valid_until"])
                and preflight.git_identity(REPO, _offline_environment()) == (doc["consumer_commit"],doc["consumer_tree"])
                and doc["consumer_commit"] in context["reviewed_commits"]
                and context["reviewed_commit_trees"][doc["consumer_commit"]] == doc["consumer_tree"], "vendor_origin")
        self._until = min(stamp(context["retrieved_at"])+timedelta(minutes=30), stamp(doc["valid_until"]),stamp(lease["expires_at"]))
        for k in ("selection_payload_sha256","profile_binding_sha256","dependency_bundle_sha256","security_observation_sha256"):
            binder._sec_hash(doc[k])
        refs = doc["evidence_refs"]
        require(type(refs) is list and refs == sorted(set(refs)) and 1 <= len(refs) <= 128
                and set(documents) == set(refs) and sum(map(len, documents.values())) <= 64000000,
                "vendor_evidence")
        require(lease["authority_id"] and lease["lease_id"] and lease["reader_principal_id"]
                and lease["writer_principal_id"] and type(lease["lease_epoch"]) is int and lease["lease_epoch"] >= 0,
                "vendor_lease_identity")
        binder._sec_hash(owner["owner_identity_sha256"])
        self._reserved = set(refs)
        subject = binder._subset(doc,"purpose scope consumer_commit consumer_tree selection_payload_sha256 "
            "profile_binding_sha256 dependency_bundle_sha256 security_observation_sha256 vendor tenant_id api_version "
            "origin target evidence_refs authority_identity")
        subject.update(kind="vendor-operation-runtime-v1",operation_id=self.operation_id,
                       owner_identity_sha256=preflight.canonical(owner),current_readback_sha256=preflight.canonical(doc["current"]),
                       desired_sha256=preflight.canonical(doc["desired"]),action_sha256=preflight.canonical(action))
        proofs = {}
        for ref, data in documents.items():
            evidence = context["evidence_catalog"][ref]
            require(evidence["scope"] == self.scope and evidence["status"] == "VERIFIED"
                    and evidence["sha256"] == _sha(data) and stamp(evidence["expires_at"]) > now
                    and preflight.canonical(evidence["subject"]) == preflight.canonical(subject), "vendor_receipt")
            proofs[ref] = binder._strict(data,4000000)
        _vendor_preimage(binder, self.purpose, doc, proofs)
        receipt_refs = set()
        for field in [v for k,v in owner.items() if k.endswith("_document")] + [lease["authority_receipt_document"]]:
            shape(field,"evidence_ref raw_sha256 canonical_sha256")
            ref = field["evidence_ref"]
            require(ref not in receipt_refs, "vendor_receipt_reuse")
            receipt_refs.add(ref)
            receipt = proofs[ref]
            require(receipt["scope"] == self.scope and receipt["issuer"] and
                    stamp(receipt["observed_at"]) <= now < stamp(receipt["valid_until"]), "vendor_receipt_window")
            self._until = min(self._until, stamp(receipt["valid_until"]))
            require(field["raw_sha256"] == _sha(documents[ref]) and field["canonical_sha256"] ==
                    preflight.canonical(proofs[ref]), "vendor_document")
        # The trusted holder must independently authenticate actual ownership,
        # complete tenant inventory, binding inputs and remote lease epoch.
        self._lease.require_current(copy.deepcopy(doc),proofs,context)
        require(self._lease.identity == lease, "vendor_fence")
        self._doc = doc
        return preflight.canonical(subject), subject

    def _fresh(self):
        require(self._active and not self._sent and self._observe_vendor()[0] == self._initial[0], "vendor_drift")

    def _endpoint(self, vendor, origin, identity):
        require(self._doc["origin"] == origin and vendor == self.purpose.split(".")[0], "vendor_endpoint")
        current = self._doc["current"]
        field = {"sonar": "organization", "appd": "application_id", "sumo": "collector_id", "dd": "scope"}[vendor]
        require(preflight.canonical(current[field]) == preflight.canonical(identity), "vendor_target_identity")

    def before_read(self, client, origin, identity):
        require(self._client is client and self._active, "vendor_reader")
        if not self._sent:
            self._fresh()
        else:
            self._file(*self._lock)
            require(datetime.now(timezone.utc) < self._until and
                    self._lease.identity == self._doc["authority_identity"], "vendor_readback_fence")
        self._endpoint(self.purpose.split(".")[0], origin, identity)

    def credentials(self, client, vendor, origin, identity):
        require(self._client is None and self.purpose.split(".")[0] == vendor, "vendor_client")
        self._fresh()
        self._endpoint(vendor, origin, identity)
        if vendor == "appd":
            require(self._doc["api_version"] == "25.11.0", "vendor_controller_version")
        self._client = client
        return self._credentials(self.purpose,copy.deepcopy(self._target),self._lease.identity)

    def before_send(self, client, origin, method, operation, parameters):
        require(self._client is client and not self._spent and type(self) is TrustedVendorOperationHost, "vendor_session")
        self._fresh()
        require(self._doc["origin"] == origin and (method,operation) == _VENDOR_ACTIONS[self.purpose]
                and preflight.canonical(parameters) == preflight.canonical(self._doc["action"]["nonsecret_parameters"]),
                "vendor_request")
        self._spent = True
        _, subject = self._initial
        self._active = preflight.canonical(subject)
        _claim_approved_operation(self,subject)
        self._fresh()
        self._check()
        self._sent = True

    def verify_inventory(self, client, state, desired):
        require(self._client is client and not self._spent, "vendor_inventory")
        self._fresh()
        self._lease.require_inventory(state,desired,self._doc["current"],self._doc["desired"])

    def after_readback(self, client, result):
        require(self._client is client and self._sent, "vendor_result")
        self._file(*self._lock)
        require(self._active and datetime.now(timezone.utc) < self._until
                and self._lease.identity == self._doc["authority_identity"], "vendor_postcondition_fence")
        if self.purpose == "sumo.cloudtrail-source.create":
            require(type(result) is str and re.fullmatch("[1-9][0-9]*", result), "sumo_created_id")
            collector = str(self._doc["current"]["collector_id"])
            require(re.fullmatch("[1-9][0-9]*", collector), "sumo_collector")
            target = dict(method="GET", origin=self._doc["origin"],
                          path=f"/api/v1/collectors/{collector}/sources/{result}")
            # The independent reader holds its own credentials. Never reuse the create client.
            detail = self._lease.require_postcondition(copy.deepcopy(self._doc), target)
            require(type(detail) is dict and type(detail.get("source")) is dict, "sumo_detail")
            source = detail["source"]
            require(type(source.get("id")) in (str, int) and str(source["id"]) == result
                    and source.get("sourceType") == "Polling" and source.get("paused") is True,
                    "sumo_postcondition")
            observed = {k:v for k,v in source.items() if k not in {"id","url","alive","lastUpdated"}}
        else:
            observed = self._lease.require_postcondition(copy.deepcopy(self._doc), result)
        require(datetime.now(timezone.utc) < self._until and
                self._lease.identity == self._doc["authority_identity"], "vendor_postcondition_expired")
        require(type(observed) is dict and preflight.canonical(observed) == preflight.canonical(self._doc["desired"]),
                "vendor_postcondition")
        self._active = None
        return "VERIFIED"


def _consume(subject, consume_authorization, reserved=()):
    raw, digest, confirmation = consume_authorization(copy.deepcopy(subject))
    require(type(raw) is bytes and len(raw) <= 262144 and _sha(raw) == digest, "authorization_digest")
    record = _strict(raw)
    require(type(record) is dict and set(record) == {"approval_id", "status", "subject", "issued_at", "expires_at"}
            and record["approval_id"] not in reserved and record["status"] == "APPROVED" and re.fullmatch("AP-[A-Z0-9-]{3,60}", record["approval_id"])
            and preflight.canonical(record["subject"]) == preflight.canonical(subject), "authorization_subject")
    require(type(confirmation) is dict and confirmation == dict(approval_id=record["approval_id"],
            operation_id=subject["operation_id"], authorization_sha256=digest, status="CONSUMED_ONCE"),
            "authorization_consumption")
    issued, expires = (preflight.timestamp(record[k]) for k in ("issued_at", "expires_at"))
    require(1 <= (expires - issued).total_seconds() <= 900, "authorization_ttl")
    return issued, expires


def _corroborate(plan, names, scope, observer, check, window):
    check()
    invariant, _, targets, now = _observe(names, scope, observer)
    require(preflight.canonical(invariant) == preflight.canonical(plan._invariant)
            and targets == plan._targets and window[0] <= now < window[1] and now >= plan._now,
            "selection_observation_changed")
    plan._now = now
    check()


def materialize_selection_handoff(*, root_ids, expected_scope, read_observation, consume_authorization,
                                  operation_id, trusted_host=None):
    """Trusted in-process host only, with fresh observations as for prepare.

    The host supplies a unique operation ID. consume_authorization(subject) must
    atomically consume a current Owner approval exactly once and return raw bytes,
    independent raw SHA-256 and a bound CONSUMED_ONCE confirmation. Only the host
    can guarantee provenance and replay protection. No retry after ambiguity:
    reconcile, rebind and obtain new approval. This never authorizes operations.
    """
    completed, pending = [], None
    try:
        names, scope = _request(root_ids, expected_scope)
        require(type(operation_id) is str and 0 < len(operation_id.encode()) <= 256
                and operation_id.isprintable() and operation_id.strip() and callable(read_observation)
                and callable(consume_authorization), "selection_operation")
        _offline_environment()
        roots = _roots(names)
        with ExitStack() as stack:
            require(type(trusted_host) is TrustedHandoffHost, "trusted_host_required")
            trusted_host._begin(stack, read_observation, consume_authorization)
            marker_check = _operations(stack, roots)

            def check():
                trusted_host._check()
                marker_check()

            plan = prepare_selection_handoff(root_ids=names, expected_scope=scope,
                                             read_observation=read_observation)
            check()
            window = trusted_host._consume_plan(plan, operation_id)
            for name in names:
                files, identities = plan._targets[name]
                proposed = plan._proposed[name]
                if proposed == files[LOCAL]:
                    continue
                _corroborate(plan, names, scope, read_observation, check, window)
                pending = name
                identities[LOCAL] = _replace_assignment(roots[name] / LOCAL, files[LOCAL], proposed,
                                                       strict_selection=True, identity=identities[LOCAL])
                files[LOCAL] = proposed
                completed.append(name)
                pending = None
            _corroborate(plan, names, scope, read_observation, check, window)
        return dict(status="MATERIALIZED_OFFLINE", targets=_ids(names), activation_permitted=False)
    except (Exception, KeyboardInterrupt, SystemExit):
        if completed or pending:
            return dict(status="BLOCKED_PARTIAL", completed=_ids(completed),
                        ambiguous=_ids([pending] if pending else []), activation_permitted=False)
        raise preflight.Rejected("selection_materialization_blocked") from None


def _dependent_request(root_phases, expected_scope):
    require(type(root_phases) is dict and 0 < len(root_phases) <= 26
            and set(root_phases) <= preflight.CATALOG_IDS, "dependent_roots")
    _, scope = _request(("platform",), expected_scope)
    require(scope["account_id"] not in preflight.PLACEHOLDER_ACCOUNTS
            and scope["project"] not in preflight.PLACEHOLDER_PROJECTS, "dependent_placeholder")
    for name, phases in root_phases.items():
        require(type(phases) in (tuple, list) and 0 < len(phases) == len(set(phases)) <= 135
                and all(type(p) is str and p.startswith(name + ":") for p in phases), "dependent_phases")
    request = tuple((name, tuple(root_phases[name])) for name in sorted(root_phases))
    require(sum(len(p) for _, p in request) <= 135, "dependent_phases")
    return request, scope


def _operation_roots(request):
    binder = _binder()
    edges = binder.catalog()[0]
    roots = set(dict(request))
    for name, phases in request:
        for eid, edge in edges.items():
            if edge["consumer"] not in phases:
                continue
            for key in (eid, *binder._SOURCE_GROUPS.get(eid, ())):
                roots.update(edges[key][field].split(":")[0] for field in ("producer", "consumer"))
    return _roots(sorted(roots))


def _dependent_literal(value, depth=0):
    require(depth <= 32, "dependent_depth")
    if type(value) is str:
        if "://" in value:
            require(re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]{1,5})?(?:/[a-zA-Z0-9._~-]*)*", value),
                    "dependent_url")
        require(value.isprintable() and "$" + "{" not in value and "%{" not in value
                and "\\" not in value and "\x00" not in value, "dependent_literal")
    elif type(value) is dict:
        for key, item in value.items():
            require(type(key) is str and not re.search(
                r"(?i)(?:^|_)(?:password|token|credential|secret|access_key|private_key|external_id|license_key)$", key),
                "dependent_sensitive_field")
            _dependent_literal(key, depth + 1)
            _dependent_literal(item, depth + 1)
    elif type(value) is list:
        for item in value:
            _dependent_literal(item, depth + 1)
    else:
        require(value is None or type(value) in (int, bool), "dependent_type")


def _literal_state(items, key):
    value = _strict(items[key].encode()) if key in items else None
    _dependent_literal(value)
    return dict(present=key in items, value=value)


def _dependent_files(name, root, scope, commit, fields, binder, selection_hash):
    require(not preflight.git_state_findings(root, root / LOCAL, "local"), "dependent_visibility")
    files, identities = _inputs(root, selected=True)
    mode = SELECTION[name][1] if name in SELECTION else ("scope" if name == "backup" else "aws_account_id")
    needed = {"scope"} if mode == "scope" else {"project", mode}
    scope_keys = SCOPE | {"scope", "aws_account_id", "selection_account_id"}
    for filename, raw in files.items():
        require(not raw.startswith(b"\xef\xbb\xbf") and identities[filename][1][4] == 1, "dependent_encoding")
        if filename == LOCAL:
            continue
        relative = (root / filename).relative_to(REPO).as_posix()
        for command in (["ls-files", "--error-unmatch", "--", relative], ["cat-file", "blob", commit + ":" + relative]):
            process = subprocess.run(["git", *command], cwd=REPO, capture_output=True)
            require(process.returncode == 0 and (command[0] != "cat-file" or process.stdout == raw), "dependent_baseline")
        baseline = _assignments(raw.decode("utf-8"))
        require(all(baseline[k] == "null" for k in fields.intersection(baseline))
                and baseline.get(REFERENCE, "null") == "null" and not scope_keys.intersection(baseline),
                "dependent_baseline_conflict")
    text = files[LOCAL].decode("utf-8")
    items = _assignments(text)
    require(scope_keys.intersection(items) == needed, "dependent_scope_fields")
    actual = (_scope_object(items["scope"]) if mode == "scope" else
              dict(project=_literal(items["project"]), account_id=_literal(items[mode]),
                   environment="dev", partition="aws", region=preflight.REGION))
    require(actual == scope, "dependent_scope")
    if name in SELECTION:
        previous = _reference(text, items)
        if previous is not None:
            binder._selection_validator()(previous, expected_scope=scope)
        if REFERENCE not in fields:
            require(binder.digest(previous) == selection_hash, "dependent_selection")
    return files, identities, items


def _dependent_companions(section, eid, items, proposed):
    binder = _binder()
    if eid in ("E115", "E116"):
        doc = binder._lake_document(section["delivery_observations"][eid], "consumer_input")
        fields = doc["fields"]
        if eid == "E115":
            parent = proposed["log_stream_forwarder"]["value"]["logs"]
            require(parent["destination"] == fields["destination"], "dependent_destination")
            if fields["destination"] == "splunk":
                logs = binder._lake_document(section["delivery_observations"]["E114"], "consumer_input")["fields"]
                require(logs["destination_secret_arn"] == parent["destination_secret_arn"]
                        and all(logs["splunk." + k] == parent["splunk"][k] for k in (
                            "hec_endpoint", "hec_endpoint_type", "hec_acknowledgment_timeout")), "dependent_splunk")
        else:
            parent = proposed["newrelic"]["value"]["metric_stream"]
            endpoints = _literal_state(items, "endpoints")["value"]
            require(endpoints["newrelic_region"] == fields["endpoints.newrelic_region"], "dependent_region")
        require(all(parent[k] == fields[k] for k in ("backup_bucket_arn", "kms_key_arn")), "dependent_failure")
    elif eid in ("E120", "E132", "E133"):
        api = proposed["rest_private_integration"]["value"]
        docs = section["dependency_observations"][eid]
        if eid == "E133":
            details = binder._lake_document(docs, "source_readback")["details"]
            keys = api["vpc_link_subnet_keys"]
            require(type(keys) is list and sorted(keys) == sorted(details["approved_vpc_link_subnet_keys"]),
                    "dependent_vpc_link")
        else:
            origin = binder._lake_document(docs, "consumer_input")["origin_binding"]
            parent = api["origin_domain"]
            require(parent["domain_name"] == origin["origin_domain_name"]
                    and parent["truststore_version"] == origin["truststore_version"], "dependent_origin")


def _stage_dependent(files, items, edits, observed, section, scope):
    fields = {path[0] for path in edits}
    before = {key: _literal_state(items, key) for key in fields}
    structures = {
        ("rest_private_integration",): "network_ref private_ingress_ref vpc_link_subnet_keys key_ref waf_ref backend_hostname client_certificate_arn origin_domain routes",
        ("rest_private_integration", "origin_domain"): "domain_name certificate_arn storage_ref truststore_version ownership_verification_certificate_arn",
        ("newrelic",): "principal_arns account_id app_name runbook_url metric_stream",
        ("newrelic", "metric_stream"): "include_filters backup_bucket_arn kms_key_arn license_secret_arn license_secret_kms_key_arn",
        ("s3_inventory",): "key_ref failure_delivery trail_arns config_source_arns access",
        ("log_stream_forwarder", "logs"): "destination splunk http_endpoint destination_secret_arn opensearch_serverless backup_bucket_arn kms_key_arn log_group_subscriptions",
    }
    for path, keys in structures.items():
        if path[0] in fields:
            parent = before[path[0]]["value"]
            for segment in path[1:]:
                parent = parent.get(segment)
            if parent is not None:
                require(type(parent) is dict and set(parent) <= set(keys.split()), "dependent_structure")
    after = copy.deepcopy(before)
    require(type(observed) is dict and set(observed) == {"scope", "local_sha256", "input_inventory_sha256",
            "effective_values", "proposed_values"} and observed["scope"] == scope
            and observed["local_sha256"] == _sha(files[LOCAL]) and observed["input_inventory_sha256"] == _inventory(files)
            and preflight.canonical(before) == preflight.canonical(observed["effective_values"]), "dependent_preimage")
    assignments = []
    for path, (eid, value) in sorted(edits.items()):
        require(value is not None and not any(other != path and path[:len(other)] == other for other in edits),
                "dependent_overlap")
        _dependent_literal(value)
        if len(path) == 1:
            after[path[0]] = dict(present=True, value=copy.deepcopy(value))
        else:
            parent = after[path[0]]["value"]
            for key in path[1:-1]:
                require(type(parent) is dict, "dependent_parent")
                parent = parent[key]
            require(type(parent) is dict, "dependent_parent")
            parent[path[-1]] = copy.deepcopy(value)
        assignments.append(dict(edge_id=eid, path=list(path), projection_sha256=preflight.canonical(value)))
    require(preflight.canonical(after) == preflight.canonical(observed["proposed_values"]), "dependent_proposed")
    for eid, _ in edits.values():
        _dependent_companions(section, eid, items, after)
    staged = files[LOCAL]
    for key in sorted(fields):
        if preflight.canonical(before[key]) != preflight.canonical(after[key]):
            staged = stage_assignment(staged, key, after[key]["value"], selection=key == REFERENCE)
        require(len(staged) <= LIMIT, "dependent_size")
    indexed = _assignments(staged.decode("utf-8"))
    require(preflight.canonical({k: _literal_state(indexed, k) for k in fields}) == preflight.canonical(after)
            and {k: v for k, v in indexed.items() if k not in fields}
            == {k: v for k, v in items.items() if k not in fields}, "dependent_roundtrip")
    meta = dict(assignments=assignments, preimage_sha256=_sha(files[LOCAL]), postimage_sha256=_sha(staged),
                input_inventory_sha256=_inventory(files), post_inventory_sha256=_inventory({**files, LOCAL: staged}),
                effective_values_sha256=preflight.canonical(before), proposed_values_sha256=preflight.canonical(after))
    return staged, meta


class _DependentPlan(_Plan):
    __slots__ = ("metadata", "reserved", "authority", "roots")

    @property
    def summary(self):
        return dict(status="STAGED_OFFLINE", targets=self.ids(self.metadata), activation_permitted=False)

    def ids(self, names):
        return [dict(root=n, edges=sorted({item["edge_id"] for item in self.metadata[n]["assignments"]})) for n in names]

    def subject(self, operation_id):
        return dict(purpose="dependent-handoff-offline-v1", operation_id=operation_id,
                    targets=[dict(root=n, **fields) for n, fields in self.metadata.items()], **self._invariant)


def _dependent_prepare(request, scope, reader, roots):
    binder = _binder()
    git = preflight.git_identity(REPO, _offline_environment())
    for root in roots.values():
        require(not any(path.name.endswith(".tfplan") and path.name != "dev-local.guard.tfplan"
                        or path.name in (preflight.BACKEND_CONFIG, "override.tf", "override.tf.json")
                        or path.name.endswith(("_override.tf", "_override.tf.json")) for path in root.iterdir()),
                "dependent_override")
    observed = reader(request)
    _offline_environment()
    require(type(observed) is dict and set(observed) == {"bundle_observation", "now", "target_inputs"},
            "dependent_observation")
    raw, now = observed["bundle_observation"], observed["now"]
    bundle = binder.bind_handoff_bundle(expected_scope=scope, root_phases=dict(request), observation=raw, now=now)
    require(bundle["status"] == "BUNDLE_BOUND_OFFLINE" and bundle["activation_permitted"] is False
            and git == (bundle["consumer_commit"], bundle["consumer_tree"]), "dependent_bundle")
    targets, inactive = {}, {}
    for eid, edge in bundle["edges"].items():
        if eid not in binder.SELECTION_EDGES and eid not in binder.HANDOFF_PATHS:
            continue
        status = edge["status"]
        require(type(status) is str and status in ("READY_OFFLINE", "NOT_SELECTED"), "dependent_status")
        consumer = edge["consumer"]
        if status == "NOT_SELECTED":
            require(eid not in binder.SELECTION_EDGES, "inactive_selection")
            name, paths = binder.HANDOFF_PATHS[eid]
            phases = dict(request)
            require(type(consumer) is str and consumer.count(":") == 1
                    and consumer.startswith(name + ":") and consumer.split(":")[1]
                    and name in roots and name in phases and consumer in phases[name]
                    and eid not in bundle["projections"], "dependent_inactive_edge")
            inactive.setdefault(name, []).extend(paths)
            continue
        require(type(consumer) is dict, "dependent_consumer")
        if eid in binder.SELECTION_EDGES:
            name = consumer["root"]
            require(SELECTION[name][0] == eid, "dependent_selection_target")
            paths = ((REFERENCE,),)
        else:
            name, paths = binder.HANDOFF_PATHS[eid]
        require(consumer["root"] == name and name in roots, "dependent_root")
        values = bundle["projections"][eid]
        edits = targets.setdefault(name, {})
        for path in paths:
            require(path not in edits, "dependent_duplicate")
            edits[path] = (eid, values[".".join(path)])
    inputs = observed["target_inputs"]
    require(targets and type(inputs) is dict and inputs.keys() == targets.keys(), "dependent_targets")
    files_by_root, proposed, metadata, unchanged = {}, {}, {}, {}
    for name in sorted(targets.keys() | inactive.keys()):
        edits = targets.get(name, {})
        fields = {p[0] for p in (*edits, *inactive.get(name, []))}
        files, identities, items = _dependent_files(name, roots[name], scope, git[0], fields, binder,
                                                    bundle["selection_payload_sha256"])
        for path in inactive.get(name, []):
            value = _literal_state(items, path[0])["value"]
            for key in path[1:]:
                if value is None:
                    break
                require(type(value) is dict, "dependent_inactive_parent")
                value = value.get(key)
            require(value is None, "dependent_stale_assignment")
        if edits:
            proposed[name], metadata[name] = _stage_dependent(files, items, edits, inputs[name],
                                                              raw["roots"][name], scope)
            files_by_root[name] = (files, identities)
        else:
            unchanged[name] = (_inventory(files), identities)
    require(git == preflight.git_identity(REPO, _offline_environment()), "dependent_git_changed")
    invariant = binder._subset(bundle, "scope consumer_commit consumer_tree selection_payload_sha256 "
                               "profile_binding_sha256 profile_sha256 bundle_sha256 root_phases edges")
    plan = _DependentPlan(invariant, files_by_root, proposed, now)
    context = _strict(raw["context_bytes"])
    plan.authority = preflight.canonical({k: v for k, v in context.items()
                                          if k not in ("now", "retrieved_at", "context_sha256")})
    plan.metadata, plan.reserved = metadata, bundle["reserved_refs"]
    plan.roots = ({name: _directory(root) for name, root in roots.items()}, unchanged)
    return plan


def prepare_dependent_handoff(*, root_phases, expected_scope, read_observation):
    """Private comparison only. No plan supplied by a caller is accepted for a write."""
    try:
        _offline_environment()
        request, scope = _dependent_request(root_phases, expected_scope)
        return _dependent_prepare(request, scope, read_observation, _operation_roots(request))
    except (Exception, KeyboardInterrupt, SystemExit):
        raise preflight.Rejected("dependent_preparation_blocked") from None


def materialize_dependent_handoff(*, root_phases, expected_scope, read_observation, consume_authorization, operation_id, trusted_host=None):
    """Trusted host capabilities only. Markers coordinate local cooperating processes."""
    completed, pending = [], None
    try:
        _offline_environment()
        request, scope = _dependent_request(root_phases, expected_scope)
        require(callable(read_observation) and callable(consume_authorization) and type(operation_id) is str
                and operation_id.strip() and operation_id.isprintable() and len(operation_id.encode()) <= 256,
                "dependent_operation")
        roots = _operation_roots(request)
        with ExitStack() as stack:
            require(type(trusted_host) is TrustedHandoffHost, "trusted_host_required")
            trusted_host._begin(stack, read_observation, consume_authorization)
            marker_check = _operations(stack, roots)

            def check():
                trusted_host._check()
                marker_check()

            markers = [path / "dev-local.guard.tfplan" for path in roots.values()]
            marker_ids = [_identity(p.lstat()) for p in markers]

            def guard():
                check()
                require(marker_ids == [_identity(p.lstat()) for p in markers]
                        and all(p.lstat().st_uid == os.getuid() and stat.S_IMODE(p.lstat().st_mode) == 0o600
                                for p in markers), "dependent_marker")

            guard()
            plan = _dependent_prepare(request, scope, read_observation, roots)
            guard()
            start, end = trusted_host._consume_plan(plan, operation_id)

            def corroborate():
                guard()
                fresh = _dependent_prepare(request, scope, read_observation, roots)
                require(start <= fresh._now < end and fresh._now >= plan._now and fresh.authority == plan.authority
                        and fresh.roots == plan.roots and fresh.reserved == plan.reserved
                        and fresh._targets == plan._targets and fresh._proposed == plan._proposed
                        and preflight.canonical(fresh._invariant) == preflight.canonical(plan._invariant),
                        "dependent_drift")
                for root, original in plan.metadata.items():
                    expected = dict(original)
                    if root in completed:
                        expected.update(preimage_sha256=original["postimage_sha256"],
                                        input_inventory_sha256=original["post_inventory_sha256"],
                                        effective_values_sha256=original["proposed_values_sha256"])
                    require(fresh.metadata[root] == expected, "dependent_input_drift")
                plan._now = fresh._now
                guard()

            corroborate()
            for name, (files, identities) in plan._targets.items():
                proposed = plan._proposed[name]
                if proposed == files[LOCAL]:
                    continue
                corroborate()
                pending = name
                identities[LOCAL] = _replace_assignment(roots[name] / LOCAL, files[LOCAL], proposed,
                                                        strict_selection=True, identity=identities[LOCAL])
                files[LOCAL] = proposed
                completed.append(name)
                pending = None
            corroborate()
        return dict(status="MATERIALIZED_OFFLINE", operation_id=operation_id, targets=sorted(plan.metadata),
                    activation_permitted=False)
    except (Exception, KeyboardInterrupt, SystemExit):
        if completed or pending:
            return dict(status="BLOCKED_PARTIAL", completed=plan.ids(completed),
                        ambiguous=plan.ids([pending] if pending and pending not in completed else []),
                        activation_permitted=False)
        raise preflight.Rejected("dependent_materialization_blocked") from None


def verify_network_versions(v1, v2, binding, expected_binding_digest, observed_state_identity,
                            observed_source_commit, now):
    """Validate the additive v2 witness without changing a legacy v1 consumer.

    State identity and reviewed commit must come from independent trusted
    readback. This comparator alone cannot authorize a live handoff.
    """
    required = {"schema_version", "v1_payload_sha256", "v2_payload_sha256", "deployment_scope",
                "state_identity", "source_commit", "issued_at", "expires_at", "vpc_id",
                "subnet_bindings", "evidence_refs", "readiness"}
    preflight.require(isinstance(binding, dict) and set(binding) == required and
                      type(binding["schema_version"]) is int and binding["schema_version"] == 1,
                      "network_binding_schema")
    preflight.require(preflight.canonical(binding) == expected_binding_digest and binding["readiness"] == "READY",
                      "network_binding_anchor")
    preflight.require(preflight.timestamp(binding["issued_at"]) <= now <= preflight.timestamp(binding["expires_at"]),
                      "network_binding_freshness")
    preflight.require(binding["state_identity"] == observed_state_identity and
                      isinstance(observed_state_identity, dict) and observed_state_identity.get("root") == "network" and
                      binding["source_commit"] == observed_source_commit and
                      re.fullmatch(r"[0-9a-f]{40}", observed_source_commit), "network_binding_origin")
    v1_fields = {"interface_version", "scope", "vpc_id", "vpc_cidr", "private_subnet_ids", "public_subnet_ids",
                 "subnet_azs", "private_route_table_id", "private_route_table_ids_by_az",
                 "private_route_table_ids_by_subnet", "public_route_table_id", "internet_gateway_id",
                 "nat_gateway_ids_by_az", "nat_eips_by_az", "endpoint_ids", "routing_mode"}
    preflight.require(isinstance(v1, dict) and isinstance(v2, dict) and set(v1) == v1_fields and
                      set(v2) == v1_fields | {"subnet_az_ids"} and type(v1["interface_version"]) is int and
                      v1["interface_version"] == 1 and type(v2["interface_version"]) is int and v2["interface_version"] == 2,
                      "network_version_shape")
    preflight.require(preflight.canonical(v1) == binding["v1_payload_sha256"] and
                      preflight.canonical(v2) == binding["v2_payload_sha256"], "network_payload_digest")
    scope = v2["scope"]
    preflight.require(isinstance(scope, dict) and set(scope) == {"project", "environment", "partition", "account_id", "region"} and
                      scope == binding["deployment_scope"] and {k: v for k, v in scope.items() if k != "project"} == v1["scope"] and
                      scope["environment"] == "dev" and scope["partition"] == "aws" and scope["region"] == preflight.REGION,
                      "network_scope_mismatch")
    preflight.require(all(v1[k] == v2[k] for k in v1_fields - {"scope", "interface_version"}) and
                      v1["vpc_id"] == binding["vpc_id"], "network_v1_projection_mismatch")
    subnets = {}
    for tier in ("private", "public"):
        ids, azs, az_ids = v2[tier + "_subnet_ids"], v2["subnet_azs"][tier], v2["subnet_az_ids"][tier]
        preflight.require(isinstance(ids, dict) and set(ids) == set(azs) == set(az_ids), "network_subnet_inventory")
        for key, subnet_id in ids.items():
            preflight.require(key not in subnets and re.fullmatch(r"subnet-(?:[0-9a-f]{8}|[0-9a-f]{17})", subnet_id) and
                              re.fullmatch(re.escape(scope["region"]) + r"[a-z]", azs[key]) and
                              re.fullmatch(r"[a-z]{3,4}[0-9]-az[0-9]", az_ids[key]), "network_subnet_identity")
            route = v2["private_route_table_ids_by_subnet"].get(key) if tier == "private" else v2["public_route_table_id"]
            subnets[key] = {"tier": tier, "subnet_id": subnet_id, "az_name": azs[key],
                            "az_id": az_ids[key], "route_table_id": route}
    preflight.require(bool(subnets) and subnets == binding["subnet_bindings"], "network_subnet_binding")
    preflight.require(isinstance(binding["evidence_refs"], list) and bool(binding["evidence_refs"]) and
                      all(isinstance(x, str) and re.fullmatch(r"EV-[A-Z0-9-]{3,60}", x) for x in binding["evidence_refs"]),
                      "network_evidence_refs")
    return "NETWORK_V1_V2_COMPARISON_PASS_ONLY"


def read_network_version_pair(terraform, services, env, binding, expected_binding_digest, now):
    """Derive both readbacks from the trusted producer, never from caller claims."""
    preflight.require(not preflight.automation_refusal(env), "live_handoff_refused")
    root = preflight.root_directory("network", services)
    env = preflight.terraform_environment(root, env)
    before = preflight.trusted_network_origin(root, terraform, env)
    v1 = terraform_output(terraform, root, "network", env)
    v2 = terraform_output(terraform, root, "network_v2", env)
    after = preflight.trusted_network_origin(root, terraform, env)
    preflight.require(before == after, "network_origin_changed")
    state, commit, _, identity, _, _ = before
    preflight.require(isinstance(v2.get("scope"), dict) and all(v2["scope"].get(k) == v for k, v in identity.items()),
                      "network_origin_scope")
    return verify_network_versions(v1, v2, binding, expected_binding_digest, state, commit, now)


def handoff_network(terraform="terraform", services=preflight.SERVICES, env=None, out=print):
    environment = dict(os.environ if env is None else env)
    refusal = preflight.automation_refusal(environment)
    if refusal:
        out("Refused (" + refusal + "): hand-off runs only on the operator's workstation.")
        return 1
    try:
        roots = {name: preflight.root_directory(name, services) for name in ("network", *TARGETS)}
        with ExitStack() as stack:
            require(type(trusted_host) is TrustedHandoffHost, "trusted_host_required")
            trusted_host._begin(stack, read_observation, consume_authorization)
            marker_check = _operations(stack, roots)

            def check():
                trusted_host._check()
                marker_check()


            def admit():
                check()
                for name in ("network", "platform"):
                    preflight.require_legacy_selection_absent(name, roots[name], environment)
                    preflight.require_legacy_dependent_absent(name, roots[name], environment)

            admit()
            return _network_locked(terraform, roots, environment, out, admit)
    except _Ambiguous:
        raise preflight.Rejected("assignment_result_ambiguous") from None
    except Exception:
        raise preflight.Rejected("network_handoff_blocked") from None


def _network_locked(terraform, roots, environment, out, admit):
    source = roots["network"]
    env = preflight.terraform_environment(source, environment)
    identity = preflight.git_identity(source, env)
    network = terraform_output(terraform, source, "network", env)
    scope = network.get("scope")
    if (type(network.get("interface_version")) is not int or network["interface_version"] != 1 or
            not isinstance(scope, dict) or set(scope) != {"account_id", "environment", "partition", "region"} or
            scope["environment"] != "dev" or scope["partition"] != "aws" or scope["region"] != preflight.REGION or
            not isinstance(scope["account_id"], str) or not re.fullmatch(r"[0-9]{12}", scope["account_id"]) or
            scope["account_id"] in preflight.PLACEHOLDER_ACCOUNTS or network.get("routing_mode") != "per_az"):
        out("Refused: legacy network v1 scope or interface mismatch; v2 requires separate binding.")
        return 1
    account = scope["account_id"]
    # Check every target before writing any, so a refusal leaves all files unchanged.
    prepared = {}
    for name in TARGETS:
        root = roots[name]
        local = root / preflight.LOCAL_FILE
        raw, identity_before = _preimage(local)
        prepared[name] = raw, identity_before, stage_assignment(raw, "network_reference", network)
        findings = preflight.local_file_findings(name, root) if local.is_file() else ["local_tfvars_missing"]
        findings = [f for f in findings if not f.startswith("local_value_missing:")]
        if findings:
            out("Refused for " + name + ": " + ", ".join(findings) + " (copy local.auto.tfvars.example first)")
            return 1
        if preflight.local_value(root, "aws_account_id") != account:
            out("Refused for " + name + ": the network output belongs to another account than aws_account_id")
            return 1
    for name in TARGETS:
        local = roots[name] / LOCAL
        raw, identity_before, staged = prepared[name]
        admit()
        require(preflight.git_identity(source, env) == identity, "network_source_changed")
        require(not preflight.git_state_findings(roots[name], local, "local"), "network_local_visibility")
        _replace_assignment(local, raw, staged, identity=identity_before)
        out("Wrote network_reference for " + name)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", choices=["network"])
    parser.add_argument("--terraform", default="terraform")
    args = parser.parse_args(argv)
    try:
        return handoff_network(args.terraform)
    except (preflight.PreflightError, json.JSONDecodeError, OSError) as error:
        code = str(error) if isinstance(error, preflight.PreflightError) else "network_handoff_failed"
        print("Stopped: " + code, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
