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
import difflib
import functools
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


def workflow_steps(tree, path, job):
    text = tree.read(path)
    try:
        data = yaml.safe_load(text)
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
        runs = [step for step in contracts if step["run"]]
        require([step["name"] for step in runs] == list(named), "contracts_steps_do_not_match_map")
        require(all(step["uses"] for step in contracts if not step["run"]), "contracts_step_without_run_or_uses")
        for step in runs:
            step["id"] = named[step["name"]]
        self.full = full
        self.contracts = runs
        self.by_id = {step["id"]: step for step in full + runs}
        self.order = [step["id"] for step in full] + [step["id"] for step in runs]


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
        try:
            module = ast.parse(self.tree.read(path), filename=path)
        except SyntaxError as error:
            raise ImpactError("python_unparsable:" + path + ":" + str(error.lineno)) from error
        skip = set()
        for node in ast.walk(module):
            body = getattr(node, "body", None)
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body:
                first = body[0]
                if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                    skip.add(id(first.value))
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("insert", "append", "extend")
                    and isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "path"
                    and isinstance(node.func.value.value, ast.Name) and node.func.value.value.id == "sys"):
                for argument in node.args:
                    skip.update(id(child) for child in ast.walk(argument))
        code, data = set(), set()
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    code |= self.by_stem.get(alias.name.split(".")[0], set())
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    package = posixpath.dirname(path)
                    for _ in range(node.level - 1):
                        package = posixpath.dirname(package)
                    code |= {name for name in self.tree.under(package) if name.endswith(".py")} if package else set()
                elif node.module:
                    code |= self.by_stem.get(node.module.split(".")[0], set())
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
                named_code, named_data = self.literal_files(path, node.value)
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


class Analysis:
    def __init__(self, head_tree, base_tree=None, *, main_proposal=None, permanent_rows=None):
        self.head, self.base = head_tree, base_tree
        self.main_proposal = main_proposal
        self.permanent_rows = permanent_rows
        self.mapping = load_map(head_tree)
        self.steps = Steps(head_tree, self.mapping)
        self.terraform = Terraform(head_tree, self.mapping)
        self.check_map()
        self.inputs = {}
        for tree in [tree for tree in (head_tree, base_tree) if tree is not None]:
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
            require(self.main_proposal is not None and self.base is not None,
                    "too_many_changed_files:%d>%d (protected main large FULL authorization required)"
                    % (len(changes), self.mapping["max_changed_files"]))
            from datetime import datetime, timezone
            from main_fu_registry import LARGE_FULL_ANCHOR, large_full_scope
            event_head, tested_tree = self.main_proposal
            try:
                large_decision = large_full_scope(self.base, self.head, event_head=event_head,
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
            risks["protected-main-large-full"].append(LARGE_FULL_ANCHOR)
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


def verify(report_path, workflow_path, results, job_id=None):
    """Every selected and always-on step succeeded and every other generated step was skipped."""
    require(Path(report_path).is_file(), "impact_report_missing (the impact step did not complete)")
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    data = yaml.safe_load(Path(workflow_path).read_text(encoding="utf-8"))
    expected = set(report["selected"]) | set(report["always"]) | set(PR_SAFETY_OWN_STEPS)
    full_mode = set(load_map(Tree())["steps"]["full_mode"])
    if report.get("mode") == "FULL":
        expected |= full_mode
    if job_id is None:
        require("shards" not in report, "shard_job_identity_missing")
        generated = [step.get("id") for step in data["jobs"]["pr-safety"]["steps"] if step.get("id")]
    else:
        require(job_id in report["shards"] and job_id in report["selected_shards"], "unexpected_shard_execution")
        mapping = load_map(Tree())
        require(report["shards"] == integration_catalog.shard_catalog(mapping), "foreign_shard_catalog")
        own = set(report["shards"][job_id]) | set(PR_SAFETY_OWN_STEPS)
        if job_id in mapping["required_shards"]:
            own |= set(report["always"]) | full_mode
        generated = [step.get("id") for step in data["jobs"][job_id]["steps"] if step.get("id")]
        require(set(generated) == own and len(generated) == len(own), "shard_step_inventory_mismatch")
        expected &= own
    problems = []
    for step_id in generated:
        outcome = (results.get(step_id) or {}).get("outcome")
        wanted = "success" if step_id in expected else "skipped"
        if outcome != wanted:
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
    mode = bool(report["full_ci_required"])
    count = len(report["changed"])
    plan = integration_catalog.select_shards(mapping, selected, changed_count=count,
                                             enumerated_count=count, complete=True,
                                             full=mode, full_catalog_complete=True)
    if mode:
        selected = list(mapping["steps"]["selectable"])
    return {**report, "selected": selected,
            "skipped": [step for step in mapping["steps"]["selectable"] if step not in selected],
            "shards": plan["shards"], "selected_shards": plan["selected"],
            "mode": "FULL" if mode else "IMPACT"}


def verify_job_results(report, needs, mapping):
    """Independent aggregate readback of the planner outputs and shard results."""
    groups = integration_catalog.shard_catalog(mapping)
    require(report["shards"] == groups, "aggregate_catalog_mismatch")
    require(isinstance(needs, dict) and set(needs) == {"plan", *groups}, "aggregate_job_inventory")
    planner = needs["plan"]
    require(isinstance(planner, dict) and planner.get("result") == "success", "plan_not_successful")
    outputs = planner.get("outputs")
    require(isinstance(outputs, dict) and set(outputs) == {"selected", "selected_shards", "base", "head", "tested_tree"},
            "planner_output_inventory")
    try:
        require(json.loads(outputs["selected"]) == report["selected"] and
                json.loads(outputs["selected_shards"]) == report["selected_shards"],
                "planner_selection_mismatch")
    except (TypeError, ValueError) as exc:
        raise ImpactError("invalid_planner_outputs") from exc
    require(all(outputs[key] == report[key] for key in ("base", "head", "tested_tree")),
            "planner_commit_identity_mismatch")
    require(all(isinstance(needs[name], dict) for name in groups), "aggregate_result_shape")
    integration_catalog.verify_shards(groups, report["selected_shards"],
                                      {name: needs[name].get("result") for name in groups})
    return {"status": "passed", "mode": report["mode"], "selected_shards": report["selected_shards"],
            "base": report["base"], "head": report["head"], "tested_tree": report["tested_tree"],
            "outcomes": {name: needs[name]["result"] for name in groups}}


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
        return Analysis(head_tree, base_tree, permanent_rows=rows)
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


def main(argv=None):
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
        elif args.command == "verify-shard-jobs":
            report = json.loads(Path(args.report).read_text(encoding="utf-8"))
            needs = json.loads(os.environ.get("NEEDS_RESULTS") or "{}")
            print("CI_SHARD_AGGREGATE=" + json.dumps(verify_job_results(report, needs, load_map(Tree())), sort_keys=True))
        else:
            results = json.loads(os.environ.get("STEP_RESULTS") or "{}")
            generated, report = verify(args.report, args.workflow, results, args.job)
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
