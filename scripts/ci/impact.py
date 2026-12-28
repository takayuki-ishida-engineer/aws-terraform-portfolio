#!/usr/bin/env python3
"""Fail-closed impact analysis for PR Safety CI (Owner decision 2026-11-23).

A pull request's changed files select the Full CI steps that verify them. Each
changed file is mapped by:

1. its Terraform configuration (``configurations`` in impact_map.json) and, for
   Terraform-relevant files, every configuration that sources it through a module
   ``source`` or a test ``module { source }`` block, transitively;
2. step inputs: the paths a Full CI or offline-contracts step names in its
   commands, the Python files it runs or imports and, transitively, their imports
   and path literals (over-approximated: imports by module name, literals by path
   suffix or by name next to the file);
3. the explicit ``rules`` in the map;
4. a changed step definition in the Full CI or offline-contracts workflow.

The check fails closed (exit 1) when a changed file maps to nothing, when the
pull request changes more files than GitHub path filters evaluate, when the
checkout is not the merge commit of the expected HEAD, when a module source is
not a local configuration, when a workflow or Python file cannot be parsed, and
when the map does not match the workflows. Prerequisite and companion steps are
added and the always-on steps are kept. High-risk paths report that Full CI is
required. Nothing here calls AWS, Kubernetes or any network service.
"""
import argparse
import ast
import collections
import copy
import difflib
import functools
import hashlib
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "kubernetes/vendor/pyyaml"))
import yaml  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expected_counts  # noqa: E402
import integration_catalog  # noqa: E402

MAP_FILE = "scripts/ci/impact_map.json"
SHA = re.compile(r"^[0-9a-f]{40}$")
LITERAL = re.compile(r"[A-Za-z0-9_.@+/-]+")
TOKEN = re.compile(r"[A-Za-z0-9_.@+/${}-]+")
SOURCE = re.compile(r'^\s*source\s*=\s*"([^"]*)"', re.M)
PROVIDER_SOURCE = re.compile(r"^(?:[a-z0-9-]+(?:\.[a-z0-9-]+)+/)?[a-z0-9-]+/[a-z0-9-]+$")
STEP_IMPORT = re.compile(r"^\s*(?:import\s+([A-Za-z_][\w, ]*)|from\s+([A-Za-z_]\w*)\s+import\b)", re.M)
WORKSPACE = ("$GITHUB_WORKSPACE/", "${GITHUB_WORKSPACE}/")
PR_SAFETY_OWN_STEPS = ("checkout", "impact", "changed_files")
COUNTS_FILE = expected_counts.COUNTS_FILE
LOAD_CALL = re.compile(r"""\bload\(["']([a-z0-9_]+)["']\)""")


class ImpactError(Exception):
    """The impact cannot be determined safely: fail closed."""


def require(condition, message):
    if not condition:
        raise ImpactError(message)


def git(*args, cwd=REPO, binary=False):
    process = subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=False)
    require(process.returncode == 0, "git_failed:" + " ".join(args[:3]) + ":"
            + process.stderr.decode("utf-8", "replace").strip()[:300])
    return process.stdout if binary else process.stdout.decode("utf-8")


@functools.lru_cache(maxsize=None)
def glob_regex(pattern):
    """GitHub path-filter globs: ** crosses directories, * and ? do not."""
    out, index = [], 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            out.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("**", index):
            out.append(".*")
            index += 2
        elif pattern[index] == "*":
            out.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            out.append("[^/]")
            index += 1
        else:
            out.append(re.escape(pattern[index]))
            index += 1
    return re.compile("^" + "".join(out) + "$")


def matches(path, patterns):
    return any(glob_regex(pattern).match(path) for pattern in patterns)


class Tree:
    """Tracked files of one git revision, or of the index and working tree (rev None)."""

    def __init__(self, rev=None, cwd=REPO, names=None, overrides=None):
        self.rev, self.cwd = rev, Path(cwd)
        if names is None:
            listing = git("ls-files", "-z", cwd=cwd) if rev is None else git("ls-tree", "-r", "-z", "--name-only", rev, cwd=cwd)
            names = [name for name in listing.split("\0") if name]
        self.overrides = dict(overrides or {})
        self.files = sorted(names)
        self.fileset = set(self.files)
        self.dirs = set()
        for name in self.files:
            parent = posixpath.dirname(name)
            while parent:
                self.dirs.add(parent)
                parent = posixpath.dirname(parent)
        self.children = collections.defaultdict(set)
        for name in self.files:
            parent = posixpath.dirname(name)
            while parent:
                self.children[parent].add(name)
                parent = posixpath.dirname(parent)
        self.suffix_files = collections.defaultdict(set)
        self.suffix_dirs = collections.defaultdict(set)
        for collection, index in ((self.files, self.suffix_files), (sorted(self.dirs), self.suffix_dirs)):
            for name in collection:
                parts = name.split("/")
                for start in range(len(parts)):
                    index["/".join(parts[start:])].add(name)
        self._text = {}

    def with_files(self, changes):
        """A copy with files replaced or added (text) or removed (None); used by the tests."""
        names = (self.fileset - {path for path, text in changes.items() if text is None}) | {path for path, text in changes.items() if text is not None}
        overrides = {**self.overrides, **{path: text for path, text in changes.items() if text is not None}}
        return Tree(self.rev, self.cwd, names=sorted(names), overrides=overrides)

    def read(self, path):
        require(path in self.fileset, "not_tracked:" + path)
        if path in self.overrides:
            return self.overrides[path]
        if path not in self._text:
            data = (self.cwd / path).read_bytes() if self.rev is None else git("show", self.rev + ":" + path, cwd=self.cwd, binary=True)
            try:
                self._text[path] = data.decode("utf-8")
            except UnicodeDecodeError as error:
                raise ImpactError("not_utf8:" + path) from error
        return self._text[path]

    def under(self, directory):
        return set(self.children.get(directory, ()))


def load_map(tree):
    try:
        mapping = json.loads(tree.read(MAP_FILE))
    except json.JSONDecodeError as error:
        raise ImpactError("impact_map_unparsable:" + str(error)) from error
    require(mapping.get("schema") == 1, "impact_map_schema")
    return mapping


def raw_step_blocks(text, job):
    """Exact text of each step of one job (the generator copies these verbatim)."""
    lines = text.split("\n")
    try:
        start = lines.index("  " + job + ":")
        steps_at = next(index for index in range(start + 1, len(lines)) if lines[index] == "    steps:")
    except (ValueError, StopIteration) as error:
        raise ImpactError("workflow_steps_not_found:" + job) from error
    blocks, current = [], None
    for line in lines[steps_at + 1:]:
        if line.startswith("      - "):
            current = [line]
            blocks.append(current)
        elif line.strip() == "" or line.startswith("        "):
            require(current is not None, "workflow_step_layout:" + job)
            current.append(line)
        else:
            break
    return ["\n".join(block).rstrip("\n").rstrip() for block in blocks]


# Process-local, exact-source keys. Large inputs take the same uncached path.
# Never share a Tree, a resolved dependency, a selection or a verdict.
_CACHEABLE_CHARS = 192 * 1024


@functools.lru_cache(maxsize=8)
def _workflow_document(text):
    return yaml.safe_load(text)


def workflow_steps(tree, path, job):
    text = tree.read(path)
    try:
        # Callers can edit nested step data. Keep the cached parse private.
        data = (copy.deepcopy(_workflow_document(text)) if len(text) <= _CACHEABLE_CHARS
                else yaml.safe_load(text))
    except yaml.YAMLError as error:
        raise ImpactError("workflow_unparsable:" + path) from error
    require(isinstance(data, dict) and job in (data.get("jobs") or {}), "workflow_job_missing:" + path + ":" + job)
    steps = data["jobs"][job].get("steps") or []
    blocks = raw_step_blocks(text, job)
    require(len(blocks) == len(steps), "workflow_step_layout:" + path)
    result = []
    for step, block in zip(steps, blocks):
        require(isinstance(step, dict), "workflow_step_not_mapping:" + path)
        result.append({"id": step.get("id"), "name": step.get("name"), "run": step.get("run") or "",
                       "wd": step.get("working-directory"), "uses": step.get("uses"), "if": step.get("if"),
                       "raw": block})
    return data, result


class Steps:
    """Full CI and offline-contracts steps under the ids the map assigns."""

    def __init__(self, tree, mapping):
        _data, full = workflow_steps(tree, mapping["full_ci"]["workflow"], mapping["full_ci"]["job"])
        ids = [step["id"] for step in full]
        require(all(isinstance(value, str) and value for value in ids), "full_ci_step_without_id")
        require(len(set(ids)) == len(ids), "full_ci_duplicate_step_id")
        _data, contracts = workflow_steps(tree, mapping["contracts"]["workflow"], mapping["contracts"]["job"])
        named = mapping["contracts"]["steps"]
        # The shared admission step is mandatory, not a selectable contract.
        require(len(contracts) == len(named) + 2 and contracts[0]["id"] == "runner_gate"
                and hashlib.sha256(contracts[0]["raw"].encode()).hexdigest()
                == "c18b84afe49ea83e15f0cbf61c7e36523970e5e5ea9aa64a6fcdd3ed31835b05", "contracts_runner_gate")
        require(contracts[1]["id"] == "checkout" and not contracts[1]["uses"]
                and hashlib.sha256(contracts[1]["raw"].encode()).hexdigest()
                == "25155818b146f52bfd9e2e4c7f6d2a7cacc98655ccbe318d0a8fe0166c6084bb", "contracts_public_git")
        runs = [step for step in contracts[2:] if step["run"]]
        require([step["name"] for step in runs] == list(named), "contracts_steps_do_not_match_map")
        require(all(step["uses"] for step in contracts if not step["run"]), "contracts_step_without_run_or_uses")
        for step in runs:
            step["id"] = named[step["name"]]
        self.full = full
        self.contracts = runs
        self.by_id = {step["id"]: step for step in full + runs}
        self.order = [step["id"] for step in full] + [step["id"] for step in runs]


_Import = collections.namedtuple("_Import", "name")


def _python_facts(path, text):
    """Extract immutable syntax only. Import and literal targets depend on the tree."""
    try:
        module = ast.parse(text, filename=path)
    except SyntaxError as error:
        raise ImpactError("python_unparsable:" + path + ":" + str(error.lineno)) from error
    skip = set()
    imports, modules, levels, literals = set(), set(), set(), {}
    # Filter by node identity after traversal. The same string can occur
    # both in a docstring or sys.path call and in executable code.
    for node in ast.walk(module):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                skip.add(id(first.value))
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("insert", "append", "extend")
              and isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "path"
              and isinstance(node.func.value.value, ast.Name) and node.func.value.value.id == "sys"):
            for argument in node.args:
                skip.update(id(child) for child in ast.walk(argument))
        elif isinstance(node, ast.Import):
            imports.update(_Import(alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                levels.add(node.level)
            elif node.module:
                modules.add(node.module)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            literals[id(node)] = node.value
    values = frozenset(value for key, value in literals.items() if key not in skip)
    return frozenset(imports), frozenset(modules), frozenset(levels), values


_cached_python_facts = functools.lru_cache(maxsize=256)(_python_facts)


class PythonIndex:
    """Python imports and path literals, resolved against the tracked files."""

    def __init__(self, tree):
        self.tree = tree
        self.by_stem = collections.defaultdict(set)
        for name in tree.files:
            if name.endswith(".py"):
                stem = posixpath.basename(name)[:-3]
                if stem == "__init__":
                    package = posixpath.dirname(name)
                    self.by_stem[posixpath.basename(package)] |= tree.under(package)
                else:
                    self.by_stem[stem].add(name)
        self._deps = {}

    def literal(self, path, value):
        """Tracked files a path literal names: (code it may run, data it may read).

        A literal naming one Python file is code (loaded or executed); every other
        file, and every file under a named directory, is data and is not followed."""
        code, data = self.literal_files(path, value)
        return code | data

    def literal_files(self, path, value):
        value = value.strip()
        if not value or len(value) > 300 or not LITERAL.fullmatch(value):
            return set(), set()
        if value.startswith("./"):
            value = value[2:]
        value = value.strip("/")
        if value in ("", ".", ".."):
            return set(), set()
        tree = self.tree
        if "/" in value:
            files = set(tree.suffix_files.get(value, ()))
            directories = set(tree.suffix_dirs.get(value, ()))
        else:
            base = posixpath.dirname(path)
            candidate = posixpath.join(base, value) if base else value
            files = {candidate} if candidate in tree.fileset else set()
            directories = {candidate} if candidate in tree.dirs else set()
        data = set()
        for directory in directories:
            data |= tree.under(directory)
        code = {name for name in files if name.endswith(".py")}
        return code, (files - code) | data

    def deps(self, path):
        """(code, data): imported or literally named Python files, and data files."""
        if path in self._deps:
            return self._deps[path]
        text = self.tree.read(path)
        extract = _cached_python_facts if len(text) <= _CACHEABLE_CHARS else _python_facts
        imports, modules, levels, literals = extract(path, text)
        code, data = set(), set()
        for alias in imports:
            code |= self.by_stem.get(alias.name.split(".")[0], set())
        for module in modules:
            code |= self.by_stem.get(module.split(".")[0], set())
        for level in levels:
            package = posixpath.dirname(path)
            for _ in range(level - 1):
                package = posixpath.dirname(package)
            code |= {name for name in self.tree.under(package) if name.endswith(".py")} if package else set()
        for value in literals:
            named_code, named_data = self.literal_files(path, value)
            code |= named_code
            data |= named_data
        code.discard(path)
        self._deps[path] = (code, data - code)
        return self._deps[path]

    def closure(self, code_entries, data_entries=()):
        """Entries, the Python they import or name (followed) and the data they name (not followed)."""
        seen, data, queue = set(), set(data_entries), list(code_entries)
        while queue:
            current = queue.pop()
            if current in seen:
                continue
            seen.add(current)
            if current.endswith(".py"):
                code, named = self.deps(current)
                data |= named
                queue.extend(code - seen)
        return seen | data


def step_inputs(tree, index, step):
    """Files a step reads: named paths and the closure of the Python it runs or imports."""
    run = re.sub(r"sys\.path\.insert\([^)]*\)", " ", step["run"])
    work = step["wd"]
    named, data = set(), set()
    for token in TOKEN.findall(run):
        candidates = []
        workspace = next((prefix for prefix in WORKSPACE if token.startswith(prefix)), None)
        if workspace:
            candidates = [token[len(workspace):]]
        elif "$" not in token and "{" not in token:
            candidates = ([posixpath.normpath(posixpath.join(work, token))] if work else []) + [posixpath.normpath(token)]
        for candidate in candidates:
            candidate = candidate.rstrip("/")
            if candidate in tree.fileset:
                named.add(candidate)
                break
            if candidate in tree.dirs:
                # A directory the step runs in (cd) or names: its Python checkers are followed.
                data |= tree.under(candidate)
                named |= {name for name in tree.under(candidate) if name.endswith(".py")}
                break
    for match in STEP_IMPORT.finditer(run):
        for name in (match.group(1) or match.group(2)).split(","):
            named |= index.by_stem.get(name.strip().split(" ")[0], set())
    return index.closure({name for name in named if name.endswith(".py")}, data | {name for name in named if not name.endswith(".py")})


class Terraform:
    """Configurations and the module sources between them."""

    def __init__(self, tree, mapping):
        self.configurations = sorted({posixpath.dirname(name) for name in tree.files
                                      if name.startswith("infra/") and name.endswith((".tf", ".tf.json"))})
        fixed = mapping["configurations"]
        planned = mapping.get("planned_configurations", {})
        require(not set(fixed) & set(planned), "duplicate_planned_configuration")
        actual = set(self.configurations)
        require(set(fixed) <= actual <= set(fixed) | set(planned),
                "configurations_do_not_match_map:" + ",".join(sorted((set(fixed) - actual) | (actual - set(fixed) - set(planned)))))
        self.config_steps = {name: (fixed[name] if name in fixed else planned[name]) for name in self.configurations}
        self.dependents = collections.defaultdict(set)
        for config in self.configurations:
            for name in tree.under(config):
                if not name.endswith((".tf", ".tf.json", ".tftest.hcl")) or self.configuration_of(name) != config:
                    continue
                base = config if name.endswith(".tftest.hcl") else posixpath.dirname(name)
                text = tree.read(name)
                if name.endswith(".tf.json"):
                    try:
                        modules = integration_catalog.strict_json(text).get("module", {})
                        sources = [item["source"] for item in modules.values()]
                    except (ValueError, AttributeError, KeyError, TypeError) as error:
                        raise ImpactError("invalid_json_module_source:" + name) from error
                    require(all(isinstance(value, str) for value in sources), "invalid_json_module_source:" + name)
                else:
                    sources = SOURCE.findall(text)
                for value in sources:
                    if value.startswith("./") or value.startswith("../"):
                        target = posixpath.normpath(posixpath.join(base, value))
                        require(target in self.configurations, "module_source_not_a_configuration:" + name + ":" + value)
                        if target != config:
                            self.dependents[target].add(config)
                    else:
                        require(PROVIDER_SOURCE.match(value), "unsupported_module_source:" + name + ":" + value)

    def configuration_of(self, path):
        owners = [config for config in self.configurations if path.startswith(config + "/")]
        return max(owners, key=len, default=None)

    def all_dependents(self, config):
        seen, queue = set(), list(self.dependents.get(config, ()))
        while queue:
            current = queue.pop()
            if current not in seen:
                seen.add(current)
                queue.extend(self.dependents.get(current, ()))
        return seen


def terraform_relevant(config, path):
    """Files a dependent configuration loads: not tests, test files or Markdown."""
    relative = path[len(config) + 1:]
    return not (relative.startswith("tests/") or relative.endswith(".tftest.hcl") or relative.endswith(".md"))


def changed_step_definitions(head_steps, base_tree, mapping, selectable):
    """Full CI and contracts steps whose definition differs from the base workflow."""
    if base_tree is None:
        return set(), []
    base_by_key = {}
    try:
        for key in ("full_ci", "contracts"):
            if mapping[key]["workflow"] not in base_tree.fileset:
                continue
            _data, base_steps = workflow_steps(base_tree, mapping[key]["workflow"], mapping[key]["job"])
            for step in base_steps:
                if step["id"]:
                    base_by_key[("id", step["id"])] = step["raw"]
                if step["name"]:
                    base_by_key[("name", step["name"])] = step["raw"]
    except ImpactError:
        return set(selectable), ["base workflow not comparable: every selectable step"]
    changed = set()
    for step in head_steps.full + head_steps.contracts:
        old = base_by_key.get(("id", step["id"]), base_by_key.get(("name", step["name"])))
        if old != step["raw"] and step["id"] in selectable:
            changed.add(step["id"])
    if not base_by_key:
        return set(selectable), ["base workflow missing: every selectable step"]
    return changed, []


def changed_lines(base_tree, head_tree, path):
    """Added and removed lines of one file, or None when they cannot be read (treated as risky)."""
    texts = []
    for tree in (base_tree, head_tree):
        if tree is None or path not in tree.fileset:
            texts.append("")
            continue
        try:
            texts.append(tree.read(path))
        except ImpactError:
            return None
    return [line[1:] for line in difflib.unified_diff(texts[0].splitlines(), texts[1].splitlines(), lineterm="", n=0)
            if line[:1] in "+-" and not line.startswith(("+++", "---"))]


PHASE03 = "docs/step3/qualification/phase03-large-full.json"
PHASE03_CONTRACT = "scripts/ci/integration_contract.json"


def phase03_manifest(record, parent, now):
    """One finite successor of the permanent registry. Never reuse the FU admission."""
    from datetime import datetime
    fields = {"schema", "decision", "parent", "issued_at", "expires_at", "paths",
              "projection_sha256", "contract_template_sha256"}
    require(type(record) is dict and set(record) == fields and
            record["schema"] == "phase03-large-full-v1" and SHA.fullmatch(parent)
            and record["parent"] == parent and type(record["decision"]) is str
            and re.fullmatch(r"OD-[A-Z0-9]+(?:-[A-Z0-9]+)*", record["decision"]), "phase03_authority")
    for key in ("projection_sha256", "contract_template_sha256"):
        require(isinstance(record[key], str) and re.fullmatch("[0-9a-f]{64}", record[key])
                and record[key] != "0"*64, "phase03_digest")
    for key in ("issued_at", "expires_at"):
        require(isinstance(record[key], str)
                and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", record[key]), "phase03_time")
    require(datetime.fromisoformat(record["issued_at"]) <= now < datetime.fromisoformat(record["expires_at"]),
            "phase03_expired")
    paths = record["paths"]
    require(type(paths) is list and len(paths) > 300 and all(
        type(row) is list and len(row) == 2 and row[0] in ("A","M") and type(row[1]) is str
        and row[1] and not set(row[1].split("/")) & {"", ".", ".."} for row in paths), "phase03_paths")
    names = [p for _, p in paths]
    require(names == sorted(set(names)) and PHASE03 not in names
            and ["M", PHASE03_CONTRACT] in paths, "phase03_inventory")


def phase03_projection(entries, before, raw, parent):
    """Bind every byte except two uniquely derivable fields, checked before substitution."""
    from integration_evidence import require_current_requalification
    new = integration_catalog.strict_json(raw)
    require_current_requalification(before, new, protected_base=parent)
    scope = new["core"]["closure"]
    require(scope != before["core"]["closure"] and
            compact({k:v for k,v in new.items() if k != "core"}) == compact({k:v for k,v in before.items() if k != "core"})
            and compact({k:v for k,v in new["core"].items() if k != "closure"}) ==
                compact({k:v for k,v in before["core"].items() if k != "closure"}), "phase03_closure_only")
    def encoded():
        return (json.dumps(new, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    def blob(data):
        return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
    require(encoded() == raw.encode(), "phase03_serialization")
    approval = scope["security_record"]["requalification"]
    approval["protected_base"] = approval["scope_sha256"] = None
    template = encoded()
    projected = copy.deepcopy(entries)
    selected = [row for row in projected if row[0] == PHASE03_CONTRACT]
    require(len(selected) == 1 and selected[0][1] and
            tuple(selected[0][2]) == ("100644","blob",blob(raw.encode())), "phase03_contract_pin")
    selected[0][2] = ("100644","blob",blob(template))
    return projected, hashlib.sha256(template).hexdigest()


def phase03_event(base, head, event_head, tested_tree):
    from main_fu_registry import candidate_entries, main_pull
    require(main_pull(base.rev, event_head), "phase03_main_only")
    event = integration_catalog.strict_json(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    require(event["action"] in ("opened", "synchronize"), "phase03_event")
    return event["pull_request"], candidate_entries(base, head, event_head, tested_tree)


def phase03_registration(base, head, event_head, tested_tree):
    from datetime import datetime, timezone
    if PHASE03 in base.fileset:
        require(PHASE03 in head.fileset and base.read(PHASE03) == head.read(PHASE03), "phase03_record_changed")
        return
    if PHASE03 not in head.fileset:
        return
    pull, rows = phase03_event(base, head, event_head, tested_tree)
    require(pull["number"] != 145 and len(rows) == 1 and rows[0][:2] == [PHASE03, None],
            "phase03_registration_only")
    contract = integration_catalog.strict_json(base.read(PHASE03_CONTRACT))
    state = contract["prod_writer_transition"]
    require(state["active_epoch"] == 2 and state["pending"] is None, "phase03_writer_pending")
    phase03_manifest(integration_catalog.strict_json(head.read(PHASE03)), base.rev, datetime.now(timezone.utc))


def phase03_full(base, head, *, event_head, tested_tree, changes, now):
    from main_fu_registry import exact_entries, validate_full_scope
    require(PHASE03 in base.fileset and base.read(PHASE03) == head.read(PHASE03), "phase03_missing_authority")
    pull, entries = phase03_event(base, head, event_head, tested_tree)
    require(pull["number"] == 145 and pull["head"]["ref"] == "codex/phase03-03-source-fix-01",
            "phase03_pr_identity")
    record = integration_catalog.strict_json(base.read(PHASE03))
    parents = git("show", "-s", "--format=%P", base.rev, cwd=base.cwd).split()
    require(len(parents) == 1, "phase03_squash")
    phase03_manifest(record, parents[0], now)
    def tree(rev):
        return git("rev-parse", "--verify", rev+"^{tree}", cwd=base.cwd).strip()
    admitted = exact_entries(base.cwd, tree(parents[0]), tree(base.rev))
    require(len(admitted) == 1 and admitted[0][:2] == [PHASE03, None], "phase03_not_immediate")
    before = integration_catalog.strict_json(base.read(PHASE03_CONTRACT))
    state = before["prod_writer_transition"]
    require(state["active_epoch"] == 2 and state["pending"] is None, "phase03_writer_epoch")
    projected, template = phase03_projection(entries, before, head.read(PHASE03_CONTRACT), base.rev)
    require(template == record["contract_template_sha256"], "phase03_template")
    # The existing validator checks ordered status/path, count, expiry and every projected old/new entry.
    decision = validate_full_scope(dict(schema="main-large-full-v1", decision=record["decision"],
        expires_at=record["expires_at"], paths=record["paths"], delta_sha256=record["projection_sha256"]),
        projected, changes, now)
    # Bind the unprojected, real delta into the plan and all receipts.
    return decision + " exact_delta_sha256=" + digest(entries)



class Analysis:
    def __init__(self, head_tree, base_tree=None, *, main_proposal=None, permanent_rows=None):
        self.head, self.base = head_tree, base_tree
        self.main_proposal = main_proposal
        self.phase03_proposal = None
        self.permanent_rows = permanent_rows
        self.mapping = load_map(head_tree)
        self.steps = Steps(head_tree, self.mapping)
        self.terraform = Terraform(head_tree, self.mapping)
        self.check_map()
        self.inputs = {}
        # A union with the exact same snapshot is idempotent. Distinct trees
        # can have the same revision and different overlays, even at one path.
        trees = (head_tree,) if base_tree is None or base_tree is head_tree else (head_tree, base_tree)
        for tree in trees:
            index = PythonIndex(tree)
            for step_id in self.selectable:
                self.inputs.setdefault(step_id, set()).update(step_inputs(tree, index, self.steps.by_id[step_id]))
        for inputs in self.inputs.values():
            # The counts file is mapped per changed suite (select), never as a whole-file input.
            inputs.discard(COUNTS_FILE)

    def check_map(self):
        mapping, steps = self.mapping, self.mapping["steps"]
        always, full_only, selectable = steps["always"], steps["full_only"], steps["selectable"]
        full_mode = steps.get("full_mode")
        require(isinstance(full_mode, dict) and full_mode and
                all(isinstance(key, str) and isinstance(value, str) and value for key, value in full_mode.items()),
                "full_mode_shape")
        self.always, self.selectable, self.full_mode = list(always), list(selectable), list(full_mode)
        classified = list(always) + list(full_only) + list(full_mode) + list(selectable)
        require(len(set(classified)) == len(classified), "step_classified_twice")
        require(set(classified) == set(self.steps.order), "steps_do_not_match_map:"
                + ",".join(sorted(set(classified) ^ set(self.steps.order))))
        known = set(selectable)
        references = list(mapping["companions"]) + [item for items in mapping["companions"].values() for item in items]
        references += list(mapping["prerequisites"]) + [item for items in mapping["prerequisites"].values() for item in items]
        references += [item for items in mapping["configurations"].values() for item in items]
        references += [item for items in mapping.get("planned_configurations", {}).values() for item in items]
        references += [item for rule in mapping["rules"] for item in rule["steps"]]
        require(set(references) <= known, "map_references_unknown_step:" + ",".join(sorted(set(references) - known)))
        position = {step_id: number for number, step_id in enumerate(self.steps.order)}
        for step_id, needed in mapping["prerequisites"].items():
            require(all(position[item] < position[step_id] for item in needed), "prerequisite_after_step:" + step_id)
        for rule in mapping["rules"]:
            require(set(rule) <= {"id", "paths", "exclude", "steps", "reason"} and rule["paths"] and rule["reason"], "rule_shape:" + str(rule.get("id")))
        require(isinstance(mapping["max_changed_files"], int) and 0 < mapping["max_changed_files"] <= 300, "max_changed_files")
        # Expected counts: every schema suite is loaded by a step, and every loaded suite exists.
        self.suite_steps = collections.defaultdict(set)
        for step_id in self.steps.order:
            for suite in LOAD_CALL.findall(self.steps.by_id[step_id]["run"]):
                self.suite_steps[suite].add(step_id)
        require(set(self.suite_steps) == set(expected_counts.SCHEMA), "expected_count_suites_differ_from_steps:"
                + ",".join(sorted(set(self.suite_steps) ^ set(expected_counts.SCHEMA))))
        require(COUNTS_FILE in self.head.fileset, "counts_file_missing")
        try:
            counts = expected_counts.parse(self.head.read(COUNTS_FILE))["suites"]
            if self.permanent_rows is not None:
                from main_fu_registry import as_selection
                self.fragments = as_selection(self.permanent_rows)
            elif self.main_proposal is not None:
                from datetime import datetime, timezone
                from main_fu_registry import active_registry, as_selection
                event_head, tested_tree = self.main_proposal
                rows = active_registry(self.base, self.head, base_ref="main", event_head=event_head,
                                       tested_tree=tested_tree, now=datetime.now(timezone.utc))
                self.fragments = as_selection(rows)
            elif self.base is not None:
                self.fragments = integration_catalog.base_fragments(self.base, self.head, self.mapping, counts)
            else:
                # No independently identified base: do not accept any new registration.
                self.fragments = integration_catalog.base_fragments(None, self.head, self.mapping, counts)
        except (expected_counts.CountsError, integration_catalog.CatalogError) as error:
            raise ImpactError("expected_counts_invalid:" + str(error)) from error
        # Terraform files that declare a security-boundary resource are listed (Full CI path filter).
        content = mapping["high_risk_content"]
        for key in ("terraform_security_types", "terraform_diff_keywords", "guard_diff_keywords"):
            try:
                re.compile(content[key])
            except (re.error, TypeError, KeyError) as error:
                raise ImpactError("high_risk_content_regex_invalid:" + key) from error
        types = re.compile(r'^\s*(?:resource|data)\s+"(?:' + content["terraform_security_types"] + r')"|^\s*(?:provider|backend)\s+"', re.M)
        others = [pattern for category, patterns in mapping["high_risk"].items() if category != "terraform-security-boundary" for pattern in patterns]
        computed = sorted(name for name in self.head.files if name.startswith("infra/") and name.endswith(".tf")
                          and types.search(self.head.read(name)) and not matches(name, others))
        require(computed == mapping["high_risk"]["terraform-security-boundary"],
                "terraform_security_files_differ (regenerate high_risk.terraform-security-boundary):"
                + ",".join(sorted(set(computed) ^ set(mapping["high_risk"]["terraform-security-boundary"]))))

    def map_file(self, path):
        """Steps and reasons for one path; an empty reason list means unmapped."""
        steps, reasons = set(), []
        config = self.terraform.configuration_of(path)
        if config and not path.endswith(".md"):
            steps.update(self.terraform.config_steps[config])
            reasons.append("configuration " + config)
            if terraform_relevant(config, path):
                for dependent in sorted(self.terraform.all_dependents(config)):
                    steps.update(self.terraform.config_steps[dependent])
                    reasons.append("sourced by " + dependent)
        if path == COUNTS_FILE:
            reasons.append("expected counts: the steps that load each changed suite")
        fragment_steps = self.fragments["path_steps"].get(path, ())
        if fragment_steps:
            steps.update(fragment_steps)
            reasons.append("trusted FU verification registration")
        inputs = sorted(step_id for step_id in self.selectable if path in self.inputs.get(step_id, ()))
        if inputs:
            steps.update(inputs)
            reasons.append("input of " + ", ".join(inputs))
        for rule in self.mapping["rules"]:
            if matches(path, rule["paths"]) and not matches(path, rule.get("exclude", [])):
                steps.update(rule["steps"])
                reasons.append("rule " + rule["id"])
        return steps, reasons

    def high_risk(self, path):
        return sorted(category for category, patterns in self.mapping["high_risk"].items() if matches(path, patterns))

    def full_ci_paths(self):
        return [pattern for patterns in self.mapping["high_risk"].values() for pattern in patterns]

    def diff_risks(self, path):
        """High-risk categories from the changed lines of one file (detected by PR Safety CI only)."""
        content = self.mapping["high_risk_content"]
        rules = (("security-sensitive-terraform-change", content["terraform_diff_scope"], content["terraform_diff_exclude"],
                  content["terraform_diff_keywords"]),
                 ("real-operation-guard-change", content["guard_diff_scope"], content["guard_diff_exclude"],
                  content["guard_diff_keywords"]))
        found = []
        for category, scope, exclude, keywords in rules:
            if not matches(path, scope) or matches(path, exclude):
                continue
            lines = changed_lines(self.base, self.head, path)
            if lines is None or any(re.search(keywords, line, re.I) for line in lines):
                found.append(category)
        return found

    def expand(self, steps):
        selected = set(steps)
        queue = list(selected)
        while queue:
            current = queue.pop()
            for needed in (*self.mapping["prerequisites"].get(current, ()), *self.mapping["companions"].get(current, ())):
                if needed not in selected:
                    selected.add(needed)
                    queue.append(needed)
        return [step_id for step_id in self.steps.order if step_id in selected]

    def select(self, changes):
        large_decision = None
        if len(changes) > self.mapping["max_changed_files"]:
            proposal = self.phase03_proposal if self.permanent_rows is not None else self.main_proposal
            require(proposal is not None and self.base is not None,
                    "too_many_changed_files:%d>%d (protected main large FULL authorization required)"
                    % (len(changes), self.mapping["max_changed_files"]))
            from datetime import datetime, timezone
            from main_fu_registry import LARGE_FULL_ANCHOR, large_full_scope
            event_head, tested_tree = proposal
            authorize = phase03_full if self.permanent_rows is not None else large_full_scope
            try:
                large_decision = authorize(self.base, self.head, event_head=event_head,
                    tested_tree=tested_tree, changes=changes, now=datetime.now(timezone.utc))
            except (integration_catalog.CatalogError, ValueError, TypeError) as error:
                raise ImpactError(str(error)) from error
        rows, unmapped, chosen, risks = [], [], set(), collections.defaultdict(list)
        counts = {"changed_suites": [], "approved_reductions": []}
        for status, path in changes:
            steps, reasons = self.map_file(path)
            if path == COUNTS_FILE:
                suites, approved = self.count_changes(status)
                counts = {"changed_suites": suites, "approved_reductions": approved}
                for suite in suites:
                    steps |= self.suite_steps[suite]
                if approved:
                    risks["expected-count-reduction"].append(path)
            if not reasons:
                unmapped.append(path)
            chosen |= steps
            categories = sorted(set(self.high_risk(path)) | set(self.diff_risks(path)))
            for category in categories:
                risks[category].append(path)
            rows.append({"path": path, "status": status, "steps": sorted(steps), "reasons": reasons, "high_risk": categories})
        require(not unmapped, "unmapped_paths (add a configuration, rule or step input to scripts/ci/impact_map.json):"
                + ",".join(unmapped))
        changed_paths = {path for _status, path in changes}
        definitions, notes = set(), []
        workflows = {self.mapping["full_ci"]["workflow"], self.mapping["contracts"]["workflow"]}
        if changed_paths & workflows:
            definitions, notes = changed_step_definitions(self.steps, self.base, self.mapping, self.selectable)
            chosen |= definitions
        selected = self.expand(chosen)
        if large_decision:
            selected = list(self.selectable)
            notes.append("Exact protected main large FULL: " + large_decision)
            risks["protected-main-large-full"].append(PHASE03 if self.permanent_rows is not None else LARGE_FULL_ANCHOR)
        automatic = large_decision is not None or any(matches(path, self.full_ci_paths()) for path in changed_paths)
        required = bool(risks)
        return {"selected": selected, "always": self.always,
                "skipped": [step_id for step_id in self.selectable if step_id not in selected],
                "changed": rows, "changed_step_definitions": sorted(definitions), "notes": notes,
                "expected_counts": counts, "high_risk": dict(sorted(risks.items())), "full_ci_required": required,
                "full_ci_automatic": automatic, "owner_dispatch_required": required and not automatic}

    def count_changes(self, status):
        """Suites whose expected counts changed, and approved decreases; unapproved decreases fail closed."""
        require(status != "D" and COUNTS_FILE in self.head.fileset, "counts_file_deleted")
        try:
            head = expected_counts.parse(self.head.read(COUNTS_FILE))
        except expected_counts.CountsError as error:
            raise ImpactError("expected_counts_invalid:" + str(error)) from error
        base = None
        if self.base is not None and COUNTS_FILE in self.base.fileset:
            try:
                base = json.loads(self.base.read(COUNTS_FILE))
            except (json.JSONDecodeError, ImpactError):
                base = None
        unapproved, approved = expected_counts.reductions(base or {}, head)
        require(not unapproved, "expected_count_decrease_without_approved_reductions_record:" + ",".join(unapproved))
        return expected_counts.changed_suites(base, head), approved

    def coverage(self):
        unmapped = [path for path in self.head.files if not self.map_file(path)[1]]
        require(not unmapped, "tracked_files_unmapped:" + ",".join(unmapped))
        reachable = set()
        for path in self.head.files:
            reachable |= self.map_file(path)[0]
        orphans = [step_id for step_id in self.selectable if step_id not in set(self.expand(reachable))]
        require(not orphans, "steps_never_selected:" + ",".join(orphans))
        return len(self.head.files)


def merge_changes(head_sha_expected):
    """Changed files of the checked-out pull request merge commit against its first parent."""
    parents = git("rev-list", "--parents", "-n", "1", "HEAD").split()
    require(len(parents) == 3, "checkout_is_not_a_merge_commit")
    require(SHA.match(head_sha_expected or ""), "event_head_sha_invalid")
    require(parents[2:3] == [head_sha_expected], "merge_commit_does_not_contain_event_head:" + " ".join(parents[2:]))
    return parents[1], parents[0]


def diff(base, head):
    output = git("diff", "--name-status", "--no-renames", "-z", base, head)
    fields = [field for field in output.split("\0") if field]
    require(len(fields) % 2 == 0, "diff_unparsable")
    changes = [(fields[index], fields[index + 1]) for index in range(0, len(fields), 2)]
    require(all(status in ("A", "M", "D", "T") for status, _path in changes), "diff_status_unexpected")
    return changes


def summary(report):
    lines = ["## PR Safety CI impact", "",
             f"Base `{report['base']}` -> head `{report['head']}`; {len(report['changed'])} changed files.", "",
             "| Changed file | Status | Selected Full CI steps | Why | High risk |", "| --- | --- | --- | --- | --- |"]
    for row in report["changed"]:
        lines.append("| `{}` | {} | {} | {} | {} |".format(row["path"], row["status"], ", ".join(row["steps"]) or "always-on only",
                                                       "; ".join(row["reasons"]), ", ".join(row["high_risk"]) or "-"))
    lines += ["", "Always-on: " + ", ".join(report["always"]), "",
              "Selected (with prerequisites): " + (", ".join(report["selected"]) or "none"), "",
              "Not selected: " + (", ".join(report["skipped"]) or "none")]
    if report["changed_step_definitions"]:
        lines += ["", "Changed step definitions: " + ", ".join(report["changed_step_definitions"])]
    if report["expected_counts"]["changed_suites"]:
        lines += ["", "Changed expected-count suites: " + ", ".join(report["expected_counts"]["changed_suites"])]
    lines += ["", "Tested tree: `" + report.get("tested_tree", "?") + "` (the evidence for the post-merge tree check)", "",
              verdict(report)]
    return "\n".join(lines) + "\n"


def verdict(report):
    """One line a reviewer and the Owner act on before merge approval."""
    if not report["full_ci_required"]:
        return ("Full CI verdict: NOT REQUIRED by the impact map (IMPACT mode). PR Safety CI PASS suffices unless the Owner "
                "designates a milestone, which uses the Owner Full CI dispatch on the exact HEAD.")
    categories = ", ".join(report["high_risk"]) or "registered integration Full route"
    if report["owner_dispatch_required"]:
        return ("Full CI verdict: **REQUIRED - FULL MODE - SECURITY-SENSITIVE LINES** (" + categories + "). This PR Safety CI "
                "run executes every selectable and FULL-mode step; its PASS on this exact HEAD is the Full CI PASS (OD-CI-CONS-01).")
    return ("Full CI verdict: **REQUIRED - FULL MODE - HIGH-RISK PATHS** (" + categories + "). This PR Safety CI run executes "
            "every selectable and FULL-mode step; its PASS on this exact HEAD is the Full CI PASS (OD-CI-CONS-01).")


PLAN_KEYS = ("selected", "selected_shards", "base", "head", "tested_tree", "mode", "plan_sha256")
TF_ORDER = "provider_cache disk_cleanup storage_after_cleanup terraform format hygiene ci_policy dev storage_after_first_init root_integration network platform eks_platform private_ingress vpc secrets account_policies iam cloudwatch_logs reference self_tests lambda_workload artifact_bucket http_api r1_r2_guards kubernetes_runtime kubernetes_runtime_plan kubernetes_certificates image_mirror cognito lane_batch api rest_core tfstate registry developer_access committed_values storage_after_modules toolkit integration_contracts storage_final".split()
GEN_FILES = (".github/workflows/pr-safety-ci.yml", "scripts/ci/terraform_lane_tasks.sh")


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def digest(value):
    return integration_catalog.sha256_text(compact(value))


def bind_identity(report, mapping, event_head):
    identity = {key: os.environ[key] for key in ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")}
    pull = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["pull_request"]
    require(pull["head"]["sha"] == event_head and pull["base"]["sha"] == report["base"]
            and os.environ["GITHUB_SHA"] == report["head"], "plan_event_identity")
    identity.update(pr=pull["number"], event_head=event_head)
    report["identity"] = identity
    report["artifacts"] = {p: hashlib.sha256((REPO / p).read_bytes()).hexdigest() for p in GEN_FILES}
    report["plan_sha256"] = plan_hash(report, mapping)


def plan_hash(report, mapping):
    keys = ("base", "head", "tested_tree", "identity", "mode", "selected", "selected_shards", "artifacts")
    return digest({"schema": 1, **{k: report[k] for k in keys},
                   "map": digest(mapping), "changes": sorted((row["status"], row["path"]) for row in report["changed"]),
                   "selection_context": {k: report[k] for k in (
                       "high_risk", "changed", "expected_counts", "integration_mode", "owner_dispatch_required",
                       "full_ci_automatic", "changed_step_definitions", "notes") if k in report}})


REPORT_FIELDS = set("""base head tested_tree selected always skipped changed changed_step_definitions notes
expected_counts high_risk full_ci_required full_ci_automatic owner_dispatch_required integration_mode
shards selected_shards mode identity artifacts plan_sha256""".split())


def read_report(path):
    value = integration_catalog.strict_json(Path(path).read_text(encoding="utf-8"))
    require(type(value) is dict and value.keys() <= REPORT_FIELDS, "report_fields")
    return value


def selection_closed(report, mapping, selected, full):
    require(not (report.keys() - REPORT_FIELDS), "report_fields")
    for key in selected:
        for relation in ("prerequisites", "companions"):
            require(set(mapping[relation].get(key, ())) <= selected, "incomplete_" + relation + ":" + key)
    if not full:
        require(not report.get("high_risk") and not report.get("owner_dispatch_required")
                and not report.get("expected_counts", {}).get("approved_reductions")
                and not report.get("full_ci_automatic") and report.get("integration_mode") != "FULL",
                "full_downgrade")
        for change in report.get("changed", ()):
            require(not change.get("high_risk") and not any(
                matches(change.get("path", ""), patterns) for patterns in mapping["high_risk"].values()),
                "full_downgrade")
            require(set(change.get("steps", ())) <= selected.union(mapping["steps"]["always"]), "missing_changed_steps")
        require(set(report.get("changed_step_definitions", ())) <= selected.union(mapping["steps"]["always"]),
                "missing_definition_steps")


def bound_report(report):
    require(REPORT_FIELDS - {"integration_mode"} <= report.keys() <= REPORT_FIELDS, "report_fields")
    def strings(values):
        return type(values) is list and all(type(value) is str for value in values)

    require(report["mode"] in ("IMPACT", "FULL") and
            ("integration_mode" not in report or report["integration_mode"] == report["mode"]) and
            all(strings(report[key]) for key in ("selected", "selected_shards", "always", "skipped", "notes",
                                                  "changed_step_definitions")) and
            all(type(report[k]) is dict and all(strings(v) for v in report[k].values())
                for k in ("high_risk", "shards", "expected_counts")), "report_types")
    identity = report["identity"]
    require(type(identity) is dict and set(identity) == {"pr", "event_head", "GITHUB_RUN_ATTEMPT",
            "GITHUB_REPOSITORY", "GITHUB_RUN_ID"} and type(identity["pr"]) is int and identity["pr"] > 0 and
            all(type(identity[k]) is str and re.fullmatch("[1-9][0-9]*", identity[k])
                for k in ("GITHUB_RUN_ATTEMPT", "GITHUB_RUN_ID")) and
            type(identity["GITHUB_REPOSITORY"]) is str and bool(identity["GITHUB_REPOSITORY"]) and
            all(type(x) is str and re.fullmatch("[0-9a-f]{40}", x)
                for x in (identity["event_head"], report["base"], report["head"], report["tested_tree"])),
            "report_subject")
    require(type(report["artifacts"]) is dict and set(report["artifacts"]) == set(GEN_FILES) and
            all(type(x) is str and re.fullmatch("[0-9a-f]{64}", x)
                for x in [report["plan_sha256"], *report["artifacts"].values()]), "report_artifacts")
    require(all(type(report[k]) is bool for k in ("full_ci_automatic", "full_ci_required", "owner_dispatch_required"))
            and type(report["changed"]) is list and report["changed"] and type(report["high_risk"]) is dict
            and type(report["notes"]) is list and type(report["changed_step_definitions"]) is list
            and all(type(c) is dict and set(c) == {"status", "path", "steps", "reasons", "high_risk"}
                    and type(c["path"]) is str and c["status"] in ("A", "M", "D", "T")
                    and all(type(c[k]) is list and all(type(v) is str for v in c[k])
                            for k in ("steps", "reasons", "high_risk")) for c in report["changed"])
            and type(report["expected_counts"]) is dict and
            set(report["expected_counts"]) == {"changed_suites", "approved_reductions"}, "report_types")


def local_binary(path, temp, active):
    binary = Path(path)
    require(binary.is_absolute() and binary.is_file() and binary.resolve() == binary
            and binary.parent.parent.parent == Path(temp).resolve()
            and re.fullmatch(r"terraform-provenance\.[a-zA-Z0-9]{6}", binary.parent.parent.name)
            and binary.parts[-2:] == ("bin", "terraform") and os.access(binary, os.X_OK)
            and binary.stat().st_nlink == 1 and active == str(binary), "terraform_binary_missing")


def inventory(report, mapping, job):
    cat = integration_catalog
    full = report["mode"] == "FULL"
    require(report["mode"] in ("FULL", "IMPACT") and report["full_ci_required"] is full, "mode_mismatch")
    cat.require_layout(mapping)
    groups = cat.shard_catalog(mapping, full=full)
    require(report["shards"] == groups and report["always"] == mapping["steps"]["always"], "foreign_shard_catalog")
    selected = cat.identifiers(report["selected"], "selected")
    require(selected <= set(mapping["steps"]["selectable"]) and
            (not full or report["selected"] == mapping["steps"]["selectable"]), "incomplete_selection")
    selection_closed(report, mapping, selected, full)
    if "skipped" in report:
        require(report["skipped"] == [s for s in mapping["steps"]["selectable"] if s not in selected],
                "skipped_inventory")
    expected_jobs = sorted(k for k, group in groups.items() if full or k == "shard_terraform" or selected.intersection(group))
    require(report["selected_shards"] == expected_jobs, "selected_shard_identity")
    common = ["runner_gate", "checkout", "impact"]
    if job == "plan":
        common.append("changed_files")
        ids = ["terraform", *cat.PLAN_CHECKS]
        owned = set(cat.PLAN_CHECKS) if full else set()
        active = set(ids) if full else set()
    else:
        require(job in expected_jobs, "unexpected_shard_execution")
        common.append("bind_plan")
        owned = selected.intersection(groups[job])
        if job == "shard_terraform":
            ids = TF_ORDER
            owned.update(report["always"])
            if full:
                owned.difference_update(cat.PLAN_CHECKS)
                owned.update(mapping["steps"]["full_mode"])
            active = set(owned)
            if full:
                active.difference_update(cat.FULL_LANES["A"] + cat.FULL_LANES["B"])
                active.add("lane_batch")
        else:
            ids = list(groups[job])
            active = set(owned)
            if job == "shard_registry":
                ids.insert(0, "terraform")
                active.add("terraform")
    return common + ids, active.union(common), sorted(owned)


def receipt(report, mapping, job, lane=None, observed=None):
    ids, active, logical = inventory(report, mapping, job)
    batch = "lane_batch" in active
    require((batch and isinstance(lane, str) and bool(re.fullmatch("[0-9a-f]{64}", lane)))
            or (not batch and lane is None), "lane_receipt")
    rows = []
    for key in ids:
        state = "success" if key in active else "skipped"
        rows.append([key, state, state] if observed is None else
                    [key, observed[key]["outcome"], observed[key]["conclusion"]])
    return {"schema": 1, "job": job, "mode": report["mode"], "plan_sha256": report["plan_sha256"],
            "logical_ids": logical, "physical_sha256": digest(rows),
            "lane_sha256": lane, "changed_files_ok": True if job == "plan" else None}


def pack_plan(report, value):
    return {**{k: compact(report[k]) if k in ("selected", "selected_shards") else report[k] for k in PLAN_KEYS},
            "receipt": compact(value)}


def bounded(outputs):
    require(isinstance(outputs, dict) and len(compact(outputs).encode("utf-16-le")) <= 4096, "invalid_output_budget")
    return outputs


def check_plan(report, mapping, outputs):
    require(report["plan_sha256"] == plan_hash(report, mapping), "local_plan_changed")
    require(set(bounded(outputs)) == {*PLAN_KEYS, "receipt"}, "planner_output_inventory")
    require(all(outputs[k] == report[k] for k in ("base", "head", "tested_tree")), "planner_commit_identity_mismatch")
    expected = receipt(report, mapping, "plan")
    require(outputs == pack_plan(report, expected), "planner_selection_mismatch")
    return expected["logical_ids"]


def certify(report, mapping, job, results, *, lane_reader=None):
    bound_report(report)
    require(os.environ["GITHUB_JOB"] == job and plan_hash(report, mapping) == report["plan_sha256"],
            "local_plan_changed")
    lane = None
    if job == "shard_terraform" and report["mode"] == "FULL":
        require(callable(lane_reader), "lane_reader_missing")
        lane = lane_reader(report["plan_sha256"])
        require(results["lane_batch"]["outputs"] == {"lane_sha256": lane}, "lane_receipt_mismatch")
    if results.get("terraform", {}).get("outcome") == "success":
        import shutil
        local_binary(results["terraform"]["outputs"]["binary"], os.environ["RUNNER_TEMP"], shutil.which("terraform"))
    value = receipt(report, mapping, job, lane, results)
    data = pack_plan(report, value) if job == "plan" else {"receipt": compact(value)}
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        for key, val in bounded(data).items():
            require(not any(x in val for x in ("\r", "\n")), "invalid_job_output")
            stream.write(key + "=" + val + "\n")


def verify(report_path, workflow_path, results, job_id=None):
    """Every selected and always-on step succeeded and every other generated step was skipped."""
    require(Path(report_path).is_file(), "impact_report_missing (the impact step did not complete)")
    report = read_report(report_path)
    data = yaml.safe_load(Path(workflow_path).read_text(encoding="utf-8"))
    expected = set(report["selected"]) | set(report["always"]) | set(PR_SAFETY_OWN_STEPS)
    full_mode = set(load_map(Tree())["steps"]["full_mode"])
    if report.get("mode") == "FULL":
        expected |= full_mode
    if job_id is None:
        require("shards" not in report, "shard_job_identity_missing")
        generated = [step.get("id") for step in data["jobs"]["pr-safety"]["steps"] if step.get("id")]
    else:
        mapping = load_map(Tree())
        generated, required, _ = inventory(report, mapping, job_id)
        steps = data["jobs"][job_id]["steps"]
        require([step.get("id") for step in steps] == [*generated, "certify"] and
                set(results) == set(generated), "shard_step_inventory_mismatch")
        expected = (required - full_mode) | (expected & full_mode & set(generated))
    problems = []
    for step_id in generated:
        outcome = (results.get(step_id) or {}).get("outcome")
        wanted = "success" if step_id in expected else "skipped"
        if job_id is not None:
            row = results[step_id]
            require(type(row) is dict and set(row) <= {"outcome", "conclusion", "outputs"}
                    and type(row.get("outputs", {})) is dict, "step_result_shape")
            if wanted == "skipped":
                require(not row.get("outputs"), "unexpected_skipped_step_outputs:" + step_id)
        if outcome != wanted or (job_id is not None and results[step_id].get("conclusion") != wanted):
            problems.append(f"{step_id}: {outcome} (expected {wanted})")
    missing = sorted(expected - set(generated))
    require(not missing, "selected_steps_missing_from_workflow:" + ",".join(missing))
    require(not problems, "step_outcomes:" + "; ".join(problems))
    return generated, report


def sharded_report(mapping, report):
    """The caller already enumerated a complete Git diff and checked the map."""
    # Count-suite changes may select an always-on step (not a shard member).
    # Exclude only explicitly classified always-on IDs; foreign IDs still fail closed.
    selected = [step for step in report["selected"] if step not in mapping["steps"]["always"]]
    mode = report["full_ci_required"]
    require(type(mode) is bool, "mode_mismatch")
    count = len(report["changed"])
    integration_catalog.require_layout(mapping)
    plan = integration_catalog.select_shards(mapping, selected, changed_count=count,
                                             enumerated_count=count, complete=True,
                                             full=mode, full_catalog_complete=True)
    if mode:
        selected = list(mapping["steps"]["selectable"])
    selection_closed(report, mapping, set(selected), mode)
    return {**report, "selected": selected,
            "skipped": [step for step in mapping["steps"]["selectable"] if step not in selected],
            "shards": plan["shards"], "selected_shards": plan["selected"],
            "mode": "FULL" if mode else "IMPACT"}


def verify_job_results(report, needs, mapping):
    """Independent aggregate readback of the planner outputs and shard results."""
    groups = dict.fromkeys(integration_catalog.PHYSICAL)
    require(isinstance(needs, dict) and set(needs) == {"plan", *groups}, "aggregate_job_inventory")
    planner = needs["plan"]
    require(isinstance(planner, dict) and planner.get("result") == "success", "plan_not_successful")
    verified = list(check_plan(report, mapping, planner.get("outputs")))
    require(all(isinstance(needs[name], dict) for name in groups), "aggregate_result_shape")
    integration_catalog.verify_shards(groups, report["selected_shards"],
                                      {name: needs[name].get("result") for name in groups})
    require(all(set(v) == {"result", "outputs"} for v in needs.values()), "needs_record_fields")
    for name in groups:
        outputs = needs[name].get("outputs")
        if name not in report["selected_shards"]:
            require(outputs in ({}, {"receipt": ""}), "unexpected_skipped_outputs")
            continue
        require(set(bounded(outputs)) == {"receipt"} and isinstance(outputs["receipt"], str), "shard_output_inventory")
        obj = integration_catalog.strict_json(outputs["receipt"])
        require(isinstance(obj, dict), "shard_output_shape")
        required = receipt(report, mapping, name, obj.get("lane_sha256"))
        require(outputs["receipt"] == compact(required), "shard_receipt_mismatch")
        verified.extend(required["logical_ids"])
    target = set(report["always"]) | set(report["selected"])
    if report["mode"] == "FULL":
        target.update(mapping["steps"]["full_mode"])
        require(len(target) == 44, "full_step_inventory")
    require(sorted(verified) == sorted(target), "logical_coverage")
    return {"status": "passed", "mode": report["mode"], "selected_shards": report["selected_shards"],
            "base": report["base"], "head": report["head"], "tested_tree": report["tested_tree"],
            "logical_count": len(verified), "outcomes": {name: needs[name]["result"] for name in groups}}


def integration_selection_gate(base_ref, head_ref, base_tree, changes, report):
    """Full is forbidden unless the exact trusted-base manifest registers the route."""
    if base_ref == "main":
        return
    from integration_premerge import BASES, safe_template_path
    from integration_full_route import SUCCESSORS, route_mode, enforce_risk, RouteError
    require(base_ref in BASES, "integration_base_not_allowed")
    if base_ref not in SUCCESSORS:
        require(not report["full_ci_required"], "integration_full_required")
    require(base_tree is not None and integration_catalog.CONTRACT_PATH in base_tree.fileset,
            "NOT_REGISTERED:integration_base")
    contract = integration_catalog.strict_json(base_tree.read(integration_catalog.CONTRACT_PATH))
    rows = [(k, v) for k, v in contract.get("integration_manifests", {}).items()
            if v.get("base_ref") == base_ref and v.get("head_ref") == head_ref and v.get("one_shot") is True]
    require(len(rows) == 1, "NOT_REGISTERED:integration_manifest")
    decision, row = rows[0]
    paths = row["paths"]
    require(paths and len(paths) == len(set(paths)) and all(safe_template_path(p) for p in paths), "integration_manifest_paths")
    require(all(status in ("A", "M") and safe_template_path(path) for status, path in changes) and
            len(changes) == len(paths) and {path for _, path in changes} == set(paths), "integration_writer_scope")
    try:
        mode = route_mode(contract, decision, base_ref)
        full = enforce_risk(mode, report["full_ci_required"])
    except RouteError as exc:
        raise ImpactError(str(exc)) from exc
    report["integration_mode"] = mode
    if full:
        # No change to the original risk classification; explicitly register the
        # independent Full route even if no risk keyword happens to be present.
        report["full_ci_required"] = True
        report["full_ci_automatic"] = True
        report["owner_dispatch_required"] = False


def protected_main_analysis(base, head, *, event_head=None, tested_tree=None):
    from main_fu_registry import ANCHOR, LARGE_FULL_ANCHOR, permanent_registry, source_full_anchor, validate_anchor_recovery

    base_tree, head_tree = Tree(base), Tree(head)
    rows = permanent_registry(base_tree, head_tree)
    if rows is not None:
        analysis = Analysis(head_tree, base_tree, permanent_rows=rows)
        if event_head:
            phase03_registration(base_tree, head_tree, event_head, tested_tree)
            analysis.phase03_proposal = (event_head, tested_tree)
        return analysis
    anchor_change = event_head and ANCHOR in base_tree.fileset and any(
        path in head_tree.fileset and head_tree.read(path) != base_tree.read(path)
        for path in (ANCHOR, LARGE_FULL_ANCHOR) if path in base_tree.fileset)
    if anchor_change:
        from datetime import datetime, timezone
        validate_anchor_recovery(base_tree, head_tree, event_head=event_head, tested_tree=tested_tree,
                                 now=datetime.now(timezone.utc))
        return Analysis(head_tree, base_tree)
    require(event_head or not source_full_anchor(base_tree), "main_fu_full_pending_pr_required")
    proposal = (event_head, tested_tree) if event_head and ANCHOR in base_tree.fileset else None
    return Analysis(head_tree, base_tree, main_proposal=proposal)


def repository_analysis():
    """Use a protected main merge parent for the regular hosted map check."""
    from main_fu_registry import ANCHOR, main_pull
    if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        pull = event["pull_request"]
        expected_head = pull["head"]["sha"]
        if pull["base"]["ref"] == "main":
            base, head = merge_changes(expected_head)
            if ANCHOR in Tree(base).fileset and main_pull(base, expected_head):
                tested_tree = git("rev-parse", "--verify", head + "^{tree}").strip()
                return protected_main_analysis(base, head, event_head=expected_head, tested_tree=tested_tree)
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        from integration_evidence import comparison_base
        return protected_main_analysis(comparison_base(REPO), "HEAD")
    return Analysis(Tree())


def main(argv=None, *, lane_reader=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    select = commands.add_parser("select", help="map the changed files of a pull request (fail closed)")
    select.add_argument("--event-head", help="pull_request.head.sha; HEAD must be its merge commit")
    select.add_argument("--base", help="explicit base revision (local use)")
    select.add_argument("--head", help="explicit head revision (local use)")
    select.add_argument("--base-ref", help="explicit target ref for local integration prediction")
    select.add_argument("--head-ref", help="explicit source ref for local integration prediction")
    select.add_argument("--report", required=True)
    select.add_argument("--github", action="store_true", help="write GITHUB_OUTPUT and the job summary")
    select.add_argument("--sharded", action="store_true", help="select verified shard jobs and Full mode")
    commands.add_parser("check", help="map consistency and coverage of every tracked file")
    explain = commands.add_parser("explain", help="show how paths map")
    explain.add_argument("paths", nargs="+")
    verify_parser = commands.add_parser("verify", help="check generated step outcomes (STEP_RESULTS)")
    verify_parser.add_argument("--report", required=True)
    verify_parser.add_argument("--workflow", default=".github/workflows/pr-safety-ci.yml")
    verify_parser.add_argument("--job")
    commands.add_parser("bind-plan").add_argument("--report", required=True)
    aggregate = commands.add_parser("verify-shard-jobs")
    aggregate.add_argument("--report", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "select":
            if args.base or args.head:
                require(args.base and args.head and not args.event_head, "select_needs_base_and_head")
                base = git("rev-parse", "--verify", args.base + "^{commit}").strip()
                head = git("rev-parse", "--verify", args.head + "^{commit}").strip()
            else:
                base, head = merge_changes(args.event_head)
            base_tree = Tree(base)
            tested_tree = git("rev-parse", "--verify", head + "^{tree}").strip()
            from main_fu_registry import ANCHOR, main_pull
            analysis = (protected_main_analysis(base, head, event_head=args.event_head, tested_tree=tested_tree)
                        if not args.base and ANCHOR in base_tree.fileset and main_pull(base, args.event_head)
                        else Analysis(Tree(head), base_tree))
            changes = diff(base, head)
            report = {"base": base, "head": head, "tested_tree": tested_tree, **analysis.select(changes)}
            if analysis.main_proposal:
                require("integration_contracts" in report["selected"], "main_fu_contracts_not_selected")
                report["full_ci_required"] = True
                report["high_risk"]["main-fu-registry"] = [ANCHOR]
                report["owner_dispatch_required"] = not report["full_ci_automatic"]
            if os.environ.get("GITHUB_EVENT_NAME") == "pull_request" and not args.base:
                pull = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))["pull_request"]
                require(pull["base"]["sha"] == base and pull["head"]["sha"] == args.event_head, "integration_event_parent_mismatch")
                integration_selection_gate(pull["base"]["ref"], pull["head"]["ref"], base_tree, changes, report)
            elif args.base_ref or args.head_ref:
                require(args.base and args.head and args.base_ref and args.head_ref, "integration_prediction_needs_refs")
                integration_selection_gate(args.base_ref, args.head_ref, base_tree, changes, report)
            if args.sharded:
                report = sharded_report(analysis.mapping, report)
                if args.github:
                    bind_identity(report, analysis.mapping, args.event_head)
            Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            text = summary(report)
            print(text)
            if args.github:
                with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                    output.write("selected=" + json.dumps(report["selected"]) + "\n")
                    if args.sharded:
                        output.write("selected_shards=" + json.dumps(report["selected_shards"]) + "\n")
                        for key in ("base", "head", "tested_tree"):
                            output.write(key + "=" + report[key] + "\n")
                    output.write("full_ci_required=" + ("true" if report["full_ci_required"] else "false") + "\n")
                    output.write("owner_dispatch_required=" + ("true" if report["owner_dispatch_required"] else "false") + "\n")
                with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as output:
                    output.write(text)
        elif args.command == "check":
            analysis = repository_analysis()
            print(json.dumps({"status": "passed", "tracked_files_mapped": analysis.coverage(),
                              "configurations": len(analysis.terraform.configurations),
                              "selectable_steps": len(analysis.selectable), "always_steps": len(analysis.always)}))
        elif args.command == "explain":
            analysis = Analysis(Tree())
            for path in args.paths:
                steps, reasons = analysis.map_file(path)
                print(json.dumps({"path": path, "steps": analysis.expand(steps), "reasons": reasons or ["UNMAPPED"],
                                  "high_risk": analysis.high_risk(path)}))
        elif args.command == "bind-plan":
            report = read_report(args.report)
            bound_report(report)
            check_plan(report, load_map(Tree()), integration_catalog.strict_json(os.environ["PLAN_OUTPUTS"]))
            inventory(report, load_map(Tree()), os.environ["GITHUB_JOB"])
        elif args.command == "verify-shard-jobs":
            report = read_report(args.report)
            bound_report(report)
            needs = integration_catalog.strict_json(os.environ["NEEDS_RESULTS"])
            print("CI_SHARD_AGGREGATE=" + json.dumps(verify_job_results(report, needs, load_map(Tree())), sort_keys=True))
        else:
            results = integration_catalog.strict_json(os.environ["STEP_RESULTS"])
            generated, report = verify(args.report, args.workflow, results, args.job)
            if args.job:
                certify(report, load_map(Tree()), args.job, results, lane_reader=lane_reader)
            print(json.dumps({"status": "passed", "verified_steps": len(generated), "base": report["base"], "head": report["head"],
                              "tested_tree": report.get("tested_tree"), "full_ci_required": report["full_ci_required"],
                              "owner_dispatch_required": report["owner_dispatch_required"]}))
            print(verdict(report))
    except (ImpactError, integration_catalog.CatalogError) as error:
        print("PR Safety CI impact check failed closed: " + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
