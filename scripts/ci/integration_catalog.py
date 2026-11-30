#!/usr/bin/env python3
"""Deterministic shard planning and result checks for CI-INT-01.

These are pure functions. The caller must obtain the impact map and changed-file
completeness independently of candidate-produced reports.
"""
import re


class CatalogError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise CatalogError(message)


def identifiers(values, label):
    require(isinstance(values, (list, tuple)), label + ":not_sequence")
    require(all(isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_]*", value)
                for value in values), label + ":invalid_id")
    require(len(values) == len(set(values)), label + ":duplicate_id")
    return set(values)


def graph(mapping, field, known):
    rows = mapping.get(field)
    require(isinstance(rows, dict), field + ":not_mapping")
    result = {}
    for source, targets in rows.items():
        require(source in known, field + ":unknown_source")
        targets = identifiers(targets, field)
        require(targets <= known and source not in targets, field + ":unknown_or_self_target")
        result[source] = targets
    return result


def shard_catalog(mapping):
    """Co-locate each dependency/companion component to preserve job-local files."""
    known = identifiers(mapping["steps"]["selectable"], "selectable")
    require(bool(known), "no_selectable_steps")
    prerequisites = graph(mapping, "prerequisites", known)
    companions = graph(mapping, "companions", known)
    visiting, done = set(), set()

    def visit(step):
        require(step not in visiting, "prerequisite_cycle")
        if step in done:
            return
        visiting.add(step)
        for prerequisite in sorted(prerequisites.get(step, ())):
            visit(prerequisite)
        visiting.remove(step)
        done.add(step)

    for step in sorted(known):
        visit(step)
    links = {step: set() for step in known}
    for edges in (prerequisites, companions):
        for step, targets in edges.items():
            for other in targets:
                links[step].add(other)
                links[other].add(step)
    # Preserve the Terraform/provider-cache domain on one runner; the
    # existing Offline Contracts commands have no cross-shard file inputs.
    if "shard_partition" in mapping:
        groups = mapping["shard_partition"]
        require(isinstance(groups, dict) and bool(groups), "invalid_shard_partition")
        require(all(re.fullmatch(r"shard_[a-z][a-z0-9_]*", name) for name in groups), "invalid_shard_name")
        require(all(isinstance(group, list) and group for group in groups.values()), "empty_shard")
        members = [step for group in groups.values() for step in group]
        require(identifiers(members, "partition_members") == known, "partition_not_exact")
        owner = {step: name for name, group in groups.items() for step in group}
        require(all(owner[step] == owner[other] for step, linked in links.items() for other in linked),
                "cross_shard_dependency")
        required = identifiers(mapping.get("required_shards", []), "required_shards")
        require(required <= groups.keys(), "unknown_required_shard")
        return {name: [step for step in mapping["steps"]["selectable"] if step in groups[name]]
                for name in sorted(groups)}
    remaining = set(known)
    groups = {}
    while remaining:
        seed = min(remaining)
        component, pending = set(), [seed]
        while pending:
            step = pending.pop()
            if step in component:
                continue
            component.add(step)
            pending.extend(links[step] - component)
        remaining -= component
        groups["shard_" + seed] = [step for step in mapping["steps"]["selectable"]
                                    if step in component]
    return groups


def select_shards(mapping, impacted, *, changed_count, enumerated_count,
                  complete, full=False, full_catalog_complete=False):
    """Select whole components, never trust an incomplete impact enumeration.

    Full fallback requires an independently established complete catalog;
    passing a boolean here is not itself proof of that condition.
    """
    groups = shard_catalog(mapping)
    known = set(mapping["steps"]["selectable"])
    impacted = identifiers(impacted, "impacted")
    require(impacted <= known, "unknown_impacted_step")
    require(type(changed_count) is int and type(enumerated_count) is int
            and 0 <= enumerated_count <= changed_count, "invalid_change_counts")
    require(type(complete) is bool and type(full) is bool and type(full_catalog_complete) is bool,
            "invalid_completeness_flags")
    require(not complete or changed_count == enumerated_count, "contradictory_change_counts")
    ceiling = mapping.get("max_changed_files")
    require(type(ceiling) is int and ceiling > 0, "invalid_changed_file_ceiling")
    if changed_count > ceiling or not complete or enumerated_count != changed_count:
        require(full and full_catalog_complete, "incomplete_impact_requires_verified_full")
    if full:
        require(full_catalog_complete, "unverified_full_catalog")
    selected = [name for name, steps in groups.items()
                if full or name in mapping.get("required_shards", ()) or impacted.intersection(steps)]
    return {"shards": groups, "selected": selected, "full": full}


def verify_shards(groups, selected, outcomes):
    """Verify exact shard identities and exact success/skipped outcomes."""
    require(isinstance(groups, dict) and bool(groups), "invalid_shard_catalog")
    require(all(isinstance(name, str) and re.fullmatch(r"shard_[a-z][a-z0-9_]*", name)
                for name in groups), "invalid_shard_name")
    selected = identifiers(selected, "selected_shards")
    require(selected <= groups.keys(), "unknown_selected_shard")
    require(isinstance(outcomes, dict) and outcomes.keys() == groups.keys(), "missing_or_foreign_shard")
    for name in sorted(groups):
        expected = "success" if name in selected else "skipped"
        require(outcomes[name] == expected, "wrong_shard_outcome:" + name)
    return True


# CI-1: fragments are data, never executable commands or a trust anchor.
import hashlib
import json
from pathlib import PurePosixPath

CONTRACT_PATH = "scripts/ci/integration_contract.json"
FRAGMENT_DIRS = ("tests/verification.d/", "tests/expected-counts.d/")
HEX64 = re.compile(r"[0-9a-f]{64}")
HEX40 = re.compile(r"[0-9a-f]{40}")
FU_ID = re.compile(r"(?:S[1-8]|C[1-6]|O[1-7]|A[1-6])")


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate_json_key:" + key)
            result[key] = value
        return result

    def constant(value):
        raise CatalogError("invalid_json_constant:" + value)

    try:
        return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
    except (TypeError, json.JSONDecodeError) as exc:
        raise CatalogError("invalid_json") from exc


def fields(value, required, label):
    require(isinstance(value, dict) and set(value) == set(required), label + ":fields")


def unique_strings(value, label):
    require(isinstance(value, list) and all(isinstance(x, str) and x for x in value), label + ":strings")
    require(len(value) == len(set(value)), label + ":duplicates")
    return set(value)


def safe_path(path):
    return (isinstance(path, str) and path and "\\" not in path and
            not path.startswith("/") and str(PurePosixPath(path)) == path and
            ".." not in PurePosixPath(path).parts and "." not in PurePosixPath(path).parts)


def checked_contract(text, expected_sha256):
    """Expected digest MUST be acquired independently; a self-asserted digest is not trust."""
    require(isinstance(expected_sha256, str) and HEX64.fullmatch(expected_sha256) is not None
            and sha256_text(text) == expected_sha256, "catalog_source_digest_mismatch")
    contract = strict_json(text)
    require(isinstance(contract, dict) and contract.get("schema") == 1, "catalog_schema")
    require(isinstance(contract.get("fu_roots"), dict) and isinstance(contract.get("registrations"), dict),
            "catalog_registration_schema")
    require(all(FU_ID.fullmatch(key) and isinstance(roots, list) and roots and
                len(unique_strings(roots, "roots")) == len(roots)
                for key, roots in contract["fu_roots"].items()), "catalog_fu_roots")
    return contract


def validate_fragments(contract, documents, tracked_paths, step_ids, existing_suites):
    """Bind both files for every approved FU to exact trusted digest and path scope.

    An unregistered FU is rejected. The caller reads the trusted catalog from
    an independently reviewed base/approval, not from the proposed head.
    """
    registrations = contract["registrations"]
    roots_by_fu = contract["fu_roots"]
    expected_paths = {prefix + fu + ".json" for fu in registrations for prefix in FRAGMENT_DIRS}
    require(set(documents) == expected_paths, "unknown_or_missing_fragment")
    result, counts, path_steps = {}, {}, {}
    tracked_paths = set(tracked_paths)
    step_ids = set(step_ids)
    for fu, approved in sorted(registrations.items()):
        require(fu in roots_by_fu and FU_ID.fullmatch(fu), "unknown_fu")
        fields(approved, {"source_revision", "approval_ref", "verification_sha256", "counts_sha256",
                          "paths", "roots"}, "registration")
        require(isinstance(approved["source_revision"], str) and HEX40.fullmatch(approved["source_revision"]) is not None
                and isinstance(approved["approval_ref"], str) and approved["approval_ref"].startswith("AP-"),
                "registration_source")
        require(unique_strings(approved["roots"], "approved_roots") == set(roots_by_fu[fu]), "registration_roots")
        authorized = unique_strings(approved["paths"], "approved_paths")
        require(authorized and all(safe_path(path) and path in tracked_paths for path in authorized), "untracked_or_unsafe_path")
        verification_text, count_text = (documents[prefix + fu + ".json"] for prefix in FRAGMENT_DIRS)
        require(sha256_text(verification_text) == approved["verification_sha256"] and
                sha256_text(count_text) == approved["counts_sha256"], "fragment_source_digest_mismatch")
        verification, count_doc = strict_json(verification_text), strict_json(count_text)
        fields(verification, {"schema", "fu", "roots", "source_revision", "checks"}, "verification")
        fields(count_doc, {"schema", "fu", "source_revision", "suites"}, "count_fragment")
        require(verification["schema"] == count_doc["schema"] == 1 and
                verification["fu"] == count_doc["fu"] == fu and
                verification["source_revision"] == count_doc["source_revision"] == approved["source_revision"],
                "fragment_owner_or_source_mismatch")
        require(unique_strings(verification["roots"], "fragment_roots") == set(approved["roots"]), "fragment_root_mismatch")
        require(isinstance(count_doc["suites"], dict) and count_doc["suites"], "empty_count_fragment")
        require(isinstance(verification["checks"], list) and verification["checks"], "empty_verification_fragment")
        seen = set()
        for check in verification["checks"]:
            fields(check, {"suite", "step", "paths"}, "verification_check")
            suite, step = check["suite"], check["step"]
            require(isinstance(suite, str) and suite.startswith("fu_" + fu.lower() + "_") and
                    re.fullmatch(r"[a-z][a-z0-9_]*", suite) is not None and
                    suite not in seen and suite not in existing_suites and suite not in counts,
                    "duplicate_or_invalid_suite")
            require(isinstance(step, str) and step in step_ids, "unknown_verification_step")
            paths = unique_strings(check["paths"], "check_paths")
            require(paths and paths <= authorized, "unauthorized_check_path")
            metrics = count_doc["suites"].get(suite)
            require(isinstance(metrics, dict) and metrics and
                    all(isinstance(key, str) and re.fullmatch(r"[a-z][a-z0-9_]*", key)
                        and type(value) is int and value > 0 for key, value in metrics.items()),
                    "invalid_fragment_expectations")
            seen.add(suite)
            counts[suite] = metrics
            for path in paths:
                path_steps.setdefault(path, set()).add(step)
        require(seen == set(count_doc["suites"]), "unbound_fragment_count_suite")
        result[fu] = verification
    return {"registrations": result, "counts": counts,
            "path_steps": {path: sorted(steps) for path, steps in sorted(path_steps.items())}}


def check_floor(contract, mapping, counts):
    classified = list(mapping["steps"]["always"]) + list(mapping["steps"]["full_only"]) + list(mapping["steps"]["selectable"])
    require(len(classified) == len(set(classified)) and len(classified) >= contract["baseline_step_floor"],
            "baseline_step_floor")
    baseline = contract["baseline_counts"]
    require(len(baseline) >= 38 and sum(map(len, baseline.values())) >= 154, "baseline_count_floor")
    for suite, metrics in baseline.items():
        require(suite in counts and all(type(counts[suite].get(key)) is int and counts[suite][key] >= value
                for key, value in metrics.items()), "baseline_count_reduction:" + suite)
    return True


def check_generated(expected, observed):
    require(isinstance(expected, str) and expected == observed, "generated_workflow_drift")
    return True


def base_fragments(base, head, mapping, counts):
    """Git object readback boundary for normal PRs; bootstrap must have no FU fragments."""
    documents = {path: head.read(path) for path in head.files
                 if any(path.startswith(prefix) for prefix in FRAGMENT_DIRS)}
    if base is None or CONTRACT_PATH not in base.fileset:
        require(not documents, "unregistered_fragment_before_trusted_catalog")
        return {"registrations": {}, "counts": {}, "path_steps": {}}
    # The caller's base is the independently identified merge parent, not head.
    approved_text = base.read(CONTRACT_PATH)
    approved = checked_contract(approved_text, sha256_text(approved_text))
    # Per-metric reductions are evaluated by the existing count_changes guard.
    # The CI-INT-01 fixed floor is independently enforced by T06/T07 at ci_policy.
    return validate_fragments(approved, documents, head.files,
                              mapping["steps"]["selectable"], set(counts))


def contract_target(base_contract, changed_paths):
    """Known integration targets only. Unknown selected targets fail, not skip/pass."""
    from integration_premerge import safe_template_path
    relevant = {p for p in changed_paths if p.startswith(("infra/modules/context/", "infra/catalog/", "tests/verification.d/", "tests/expected-counts.d/", "docs/step3/pr-"))}
    if not relevant:
        return None
    manifest = base_contract.get("integration_manifests", {}).get("OD-INT00-NARROW-20261129", {})
    expected = manifest.get("paths", [])
    if relevant == set(expected) and expected and all(safe_template_path(p) for p in expected):
        return "INT-00"
    # M2 registrations must bind exact file and check digests before execution.
    # No M2 registration or arbitrary command is released by CI-FIX.
    raise CatalogError("NOT_REGISTERED:integration_contract_target")


def run_contracts():
    """Execute the exact INT witness, only when authorized by reviewed base.
    Ordinary main CI-FIX/GUARD with no INT/FU target performs a no-target inventory check.
    """
    import subprocess
    import sys
    import unittest
    import importlib.util
    from pathlib import Path
    import impact
    from integration_evidence import comparison_base
    root = Path(__file__).resolve().parents[2]
    base = comparison_base(root)
    base_tree = impact.Tree(base)
    approved = strict_json(base_tree.read(CONTRACT_PATH)) if CONTRACT_PATH in base_tree.fileset else {}
    changes = impact.diff(base, "HEAD")
    target = contract_target(approved, [path for _, path in changes])
    if target is None:
        print("integration_contracts: NO_ELIGIBLE_INT_TARGET; inventory checked; no FU acceptance")
        return 0
    expectation = approved.get("integration_test_expectations", {}).get(target)
    require(isinstance(expectation, dict), "NOT_REGISTERED:INT_expectations")
    relative = "infra/modules/context/tests/test_int00_contracts.py"
    require(relative in approved["integration_manifests"]["OD-INT00-NARROW-20261129"]["paths"], "INT_test_path")
    path = root / relative
    require(path.is_file() and not path.is_symlink(), "INT_test_file")
    spec = importlib.util.spec_from_file_location("int00_contracts", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    ids = []
    def enumerate_tests(group):
        for test in group:
            if isinstance(test, unittest.TestSuite): enumerate_tests(test)
            else: ids.append(test._testMethodName)
    enumerate_tests(suite)
    require(sorted(ids) == sorted(expectation["python_test_ids"]) and len(ids) == len(set(ids)), "INT_test_inventory")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    require(result.wasSuccessful() and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses and result.testsRun == len(ids), "INT_test_outcome")
    context = root / "infra/modules/context"
    require(not (context / ".terraform.lock.hcl").exists(), "INT_native_lock_unexpected")
    init = subprocess.run(["terraform", "init", "-backend=false", "-input=false", "-no-color"], cwd=context, capture_output=True, text=True, check=False)
    require(init.returncode == 0, "INT_native_init_failed")
    require(not (context / ".terraform.lock.hcl").exists(), "INT_native_lock_unexpected")
    native = subprocess.run(["terraform", "test", "-json", "-no-color", "-test-directory=tests"], cwd=context, capture_output=True, text=True, check=False)
    require(native.returncode == 0 and not native.stderr.strip(), "INT_native_test_failed")
    events = [strict_json(line) for line in native.stdout.splitlines() if line.startswith("{")]
    runs = [e["test_run"] for e in events if e.get("type") == "test_run" and "status" in e.get("test_run", {})]
    summaries = [e["test_summary"] for e in events if e.get("type") == "test_summary"]
    wanted = expectation["terraform_test_ids"]
    require(sorted((r["run"], r["status"]) for r in runs) == sorted((name, "pass") for name in wanted), "INT_native_test_inventory")
    require(summaries == [{"status":"pass", "passed":len(wanted), "failed":0, "errored":0, "skipped":0}], "INT_native_test_summary")
    print(json.dumps({"integration_contracts":"INT-00", "python_tests":len(ids), "native_tests":len(wanted), "status":"passed"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    import sys
    try:
        require(sys.argv[1:] == ["run-contracts"], "unknown_catalog_command")
        sys.exit(run_contracts())
    except (CatalogError, ValueError, KeyError, OSError) as exc:
        print("Integration contracts failed closed:", str(exc), file=sys.stderr)
        sys.exit(1)
