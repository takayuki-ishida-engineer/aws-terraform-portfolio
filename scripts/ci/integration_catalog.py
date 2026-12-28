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


# Physical jobs never depend on the candidate's list of selected checks.
FULL_LANES = {
    "A": "root_integration secrets account_policies iam reference self_tests lambda_workload artifact_bucket http_api r1_r2_guards".split(),
    "B": "network platform eks_platform private_ingress vpc api rest_core tfstate registry developer_access cloudwatch_logs".split(),
}
PLAN_CHECKS = ("format", "hygiene", "ci_policy")
RUNTIME = ("kubernetes_runtime", "kubernetes_runtime_plan")
RUNTIME_APPLY = ("kubernetes_runtime_apply", "kubernetes_certificates", "image_mirror")
REGISTRY = ("integration_contracts",)
CONTRACTS = tuple("emulator_contracts_unit emulator_contracts_rehearsal emulator_contracts_ledger_tests emulator_contracts_ledger_check".split())
JOB_NAMES = {
    "plan": "PR Safety plan", "shard_contracts": "PR Safety contracts",
    "shard_terraform": "PR Safety Terraform", "shard_runtime": "PR Safety Runtime",
    "shard_runtime_apply": "PR Safety Runtime Apply",
    "shard_registry": "PR Safety Registry", "pr-safety": "PR Safety CI",
}
PHYSICAL = tuple(sorted(name for name in JOB_NAMES if name.startswith("shard_")))
SERIAL = ("dev", "storage_after_first_init", "cognito", "committed_values", "toolkit")


def require_layout(mapping):
    steps = mapping["steps"]
    require(mapping.get("full_lanes") == FULL_LANES, "lane_identity")
    require(steps["always"] == ["provider_cache","disk_cleanup","storage_after_cleanup","terraform","format","hygiene","ci_policy","storage_final"], "always_inventory")
    require(set(steps["full_mode"]) == {"storage_after_modules"}, "storage_inventory")
    require(mapping.get("required_shards") == ["shard_terraform"], "required_shard_inventory")
    tf = set(SERIAL) | set(FULL_LANES["A"] + FULL_LANES["B"])
    for full in (False, True):
        wanted = {"shard_terraform": set(tf), "shard_contracts": set(CONTRACTS)}
        if full:
            wanted.update(shard_registry=set(REGISTRY), shard_runtime=set(RUNTIME),
                          shard_runtime_apply=set(RUNTIME_APPLY))
        else:
            wanted["shard_terraform"].update(RUNTIME + RUNTIME_APPLY + REGISTRY)
        actual = shard_catalog(mapping, full=full)
        require({name: set(group) for name, group in actual.items()} == wanted, "foreign_partition")
    return True


def shard_catalog(mapping, *, full=False):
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
        groups = mapping.get("full_partition" if full else "shard_partition")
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
    groups = shard_catalog(mapping, full=full)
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



# REG v2: approved revision records are accepted only from a trusted base.
# A missing authorization is deliberately not a pending executable target.
def revision_record(fu, record, roots):
    fields(record, {"version", "decision", "registration", "identities", "test_ids"}, "fu_revision")
    require(type(record["version"]) is int and record["version"] > 0, "fu_version")
    require(isinstance(record["decision"], str) and re.fullmatch(r"OD-[A-Z0-9-]+", record["decision"]), "fu_decision")
    reg = record["registration"]
    fields(reg, {"source_revision", "approval_ref", "verification_sha256", "counts_sha256", "paths", "roots"}, "registration")
    require(isinstance(reg["source_revision"], str) and HEX40.fullmatch(reg["source_revision"]) and
            isinstance(reg["approval_ref"], str) and re.fullmatch(r"AP-[A-Z0-9-]+", reg["approval_ref"]), "registration_source")
    require(unique_strings(reg["roots"], "approved_roots") == set(roots), "registration_roots")
    code = unique_strings(reg["paths"], "approved_paths")
    require(len(code) == 1, "fu_code_count")
    path = next(iter(code))
    require(safe_path(path) and re.fullmatch(r"docs/step3/pr-" + fu[0].lower() + "/" + fu + r"/[a-z][a-z0-9_]*\.py", path), "fu_code_path")
    ids = record["identities"]
    require(isinstance(ids, dict) and set(ids) == code | {d + fu + ".json" for d in FRAGMENT_DIRS}, "fu_exact_three")
    for identity in ids.values():
        fields(identity, {"mode", "blob", "sha256"}, "fu_identity")
        require(identity["mode"] == "100644" and isinstance(identity["blob"], str) and HEX40.fullmatch(identity["blob"]) and
                isinstance(identity["sha256"], str) and HEX64.fullmatch(identity["sha256"]), "fu_identity")
    require(ids[FRAGMENT_DIRS[0] + fu + ".json"]["sha256"] == reg["verification_sha256"] and
            ids[FRAGMENT_DIRS[1] + fu + ".json"]["sha256"] == reg["counts_sha256"], "fu_fragment_identity")
    test_ids = unique_strings(record["test_ids"], "fu_test_ids")
    require(test_ids and all(re.fullmatch(r"Draft\.test_" + fu + r"_D[0-9]{2}_[a-z0-9_]+", t) for t in test_ids), "fu_test_ids")
    return ids


def approved_revisions(contract):
    revisions = contract.get("fu_revisions", {})
    require(isinstance(revisions, dict), "fu_revision_catalog")
    seen = set()
    for fu, row in revisions.items():
        require(fu in contract["fu_roots"] and FU_ID.fullmatch(fu), "unknown_fu")
        fields(row, {"current", "previous"}, "fu_revision_pair")
        cur = row["current"]
        ids = revision_record(fu, cur, contract["fu_roots"][fu])
        require(not seen.intersection(ids), "fu_shared_writer")
        seen.update(ids)
        manifest = contract.get("integration_manifests", {}).get(cur["decision"], {})
        require(manifest.get("one_shot") is True and manifest.get("base_ref") == "integration/step3-v4" and
                set(manifest.get("paths", [])) == set(ids), "fu_authorization_manifest")
        require(contract.get("exact_manifest_blobs", {}).get(cur["decision"]) == {p: i["blob"] for p, i in ids.items()}, "fu_authorization_blobs")
        old = row["previous"]
        if old is None:
            require(cur["version"] == 1, "fu_initial_version")
        else:
            prev = revision_record(fu, old, contract["fu_roots"][fu])
            require(cur["version"] == old["version"] + 1 and set(ids) == set(prev) and
                    all(ids[p] != prev[p] for p in ids) and cur["decision"] != old["decision"] and
                    cur["registration"]["approval_ref"] != old["registration"]["approval_ref"] and
                    set(old["test_ids"]) <= set(cur["test_ids"]), "fu_replacement_version")
    return revisions


def revision_transition(contract, before, after):
    """Identity maps derive from Git trees; only a single exact approved transition."""
    revisions = approved_revisions(contract)
    known = {p for row in revisions.values() for p in row["current"]["identities"]}
    require(set(before) <= known and set(after) <= known, "fu_unknown_identity")
    expected, effective, selected = dict(before), {}, []
    for fu, row in revisions.items():
        cur, old = row["current"], row["previous"]
        ids = cur["identities"]
        previous = {p: before[p] for p in ids if p in before}
        observed = {p: after[p] for p in ids if p in after}
        if previous == ids:
            require(observed == ids, "fu_active_changed")
            effective[fu] = cur
        elif (not previous and old is None) or (old is not None and previous == old["identities"]):
            if observed == ids:
                selected.append(fu)
                expected.update(ids)
                effective[fu] = cur
            else:
                require(observed == previous, "fu_partial_or_unapproved_transition")
                if old is not None:
                    effective[fu] = old
        else:
            raise CatalogError("fu_partial_or_drifted_base")
    require(len(selected) <= 1 and after == expected, "fu_exact_transition")
    return effective, selected[0] if selected else None


def tree_identities(tree, paths):
    from integration_evidence import git_tree
    inventory = git_tree(tree.cwd, tree.rev or "HEAD")
    result = {}
    for path in sorted(set(paths) & tree.fileset):
        entry = inventory.get(path)
        require(entry is not None and entry[:2] == ("100644", "blob"), "fu_unsafe_tree_mode")
        raw = tree.read(path).encode("utf-8")
        digest = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        require(digest == entry[2], "fu_tree_byte_mismatch")
        result[path] = {"mode": entry[0], "blob": digest, "sha256": hashlib.sha256(raw).hexdigest()}
    return result


def registered_transition(contract, base, head):
    revisions = approved_revisions(contract)
    paths = {p for row in revisions.values() for p in row["current"]["identities"]}
    return revision_transition(contract, tree_identities(base, paths), tree_identities(head, paths))


def release_anchor(contract, anchor):
    """Anchor bytes must be acquired from protected main, never the proposed head."""
    cfg = contract["fu_activation"]
    fields(anchor, {"schema", "decision_id", "evidence_commit", "evidence_sha256", "evidence_path"}, "fu_release_anchor")
    require(type(anchor["schema"]) is int and anchor["schema"] == 1 and anchor["decision_id"] == cfg["decision_id"] and anchor["evidence_path"] == cfg["evidence_path"], "fu_release_anchor_identity")
    require(isinstance(anchor["evidence_commit"], str) and HEX40.fullmatch(anchor["evidence_commit"]) and isinstance(anchor["evidence_sha256"], str) and HEX64.fullmatch(anchor["evidence_sha256"]), "fu_release_anchor_digest")
    return anchor


def validate_fu_release(contract, target, anchor, raw, *, base_tree, initial_tree, reg_tree, initial_commit, now):
    """Validate exact signed-off data after independent ref/commit readback.

    The initial v4 acceptance is fixed once. Subsequent v4 base trees may add
    only exact registered FU identities. No change outside that set is trusted.
    The caller separately checks actual ancestry and protected main readback.
    """
    from datetime import datetime, timezone
    cfg = contract["fu_activation"]
    anchor = release_anchor(contract, anchor)
    require(sha256_text(raw) == anchor["evidence_sha256"], "fu_release_digest")
    record = strict_json(raw)
    fields(record, {"schema", "decision_id", "status", "plan_sha256", "base_ref", "v4_head", "v4_tree", "reg_main", "reg_main_tree", "issued_at", "valid_until", "fu_revisions"}, "fu_release_record")
    require(type(record["schema"]) is int and record["schema"] == 1 and record["decision_id"] == cfg["decision_id"] and record["status"] == "ISSUED" and record["plan_sha256"] == cfg["plan_sha256"] and record["base_ref"] == cfg["base_ref"], "fu_release_identity")
    require(all(isinstance(record[k], str) and HEX40.fullmatch(record[k]) for k in ("v4_head", "v4_tree", "reg_main", "reg_main_tree")), "fu_release_git_identity")
    require(initial_commit["sha"] == record["v4_head"] and initial_commit["tree"]["sha"] == record["v4_tree"] and [x["sha"] for x in initial_commit["parents"]] == [record["reg_main"]], "fu_release_v4_acceptance")
    try:
        issued, until = (datetime.fromisoformat(record[k]) for k in ("issued_at", "valid_until"))
        require(issued.utcoffset() == until.utcoffset() == timezone.utc.utcoffset(now) and issued <= now < until, "fu_release_expired_or_not_yet_valid")
    except (ValueError, TypeError) as exc:
        raise CatalogError("fu_release_time") from exc
    revisions = approved_revisions(contract)
    require(record["fu_revisions"] == {fu: row["current"] for fu,row in revisions.items()} and target in revisions, "fu_release_exact_scope")
    projection = contract["exact_manifest_blobs"][cfg["projection_id"]]
    delta = {p for p in set(reg_tree) | set(initial_tree) if reg_tree.get(p) != initial_tree.get(p)}
    require(delta == set(projection) and all(initial_tree.get(p) == ("100644", "blob", b) for p,b in projection.items()), "fu_release_projection")
    known = {p:i["blob"] for row in revisions.values() for p,i in row["current"]["identities"].items()}
    require(not (set(initial_tree) & set(known)), "fu_release_initial_not_empty")
    changes = {p for p in set(initial_tree) | set(base_tree) if initial_tree.get(p) != base_tree.get(p)}
    require(changes <= set(known) and all(base_tree.get(p) == ("100644", "blob", known[p]) for p in changes), "fu_release_base_drift")
    for fu,row in revisions.items():
        paths = set(row["current"]["identities"])
        require(not (changes & paths) or paths <= changes, "fu_release_partial_base")
        if fu == target:
            require(not (changes & paths), "fu_release_replay")
    return {"decision_id": record["decision_id"], "anchor_sha256": canonical_release(anchor), "record_sha256": anchor["evidence_sha256"], "v4_head": record["v4_head"], "valid_until": record["valid_until"]}


def canonical_release(value):
    return sha256_text(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


def local_fu_release(root, contract, target, base):
    """Read fetched Git objects only; no new network, token or candidate data.

    Native trusted premerge additionally verifies live protected-main readback.
    Missing remote refs, anchor, evidence object or ancestry fail closed.
    """
    import subprocess
    from datetime import datetime, timezone
    from integration_evidence import git_tree
    cfg = contract["fu_activation"]
    def git(*args):
        return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()
    def read_text(rev, path):
        inv = git_tree(root, rev)
        require(path in inv and inv[path][:2] == ("100644", "blob"), "fu_release_missing_or_unsafe")
        return subprocess.run(["git", "show", rev + ":" + path], cwd=root, check=True, capture_output=True).stdout.decode("utf-8")
    main = git("rev-parse", "--verify", "refs/remotes/origin/main^{commit}")
    anchor = release_anchor(contract, strict_json(read_text(main, cfg["anchor_path"])))
    raw = read_text(anchor["evidence_commit"], cfg["evidence_path"])
    require(sha256_text(raw) == anchor["evidence_sha256"], "fu_release_digest")
    record = strict_json(raw)
    v4, reg = record["v4_head"], record["reg_main"]
    require(all(isinstance(x,str) and HEX40.fullmatch(x) for x in (v4,reg)), "fu_release_git_identity")
    git("merge-base", "--is-ancestor", reg, main)
    git("merge-base", "--is-ancestor", v4, base)
    require(git("rev-parse", reg + "^{tree}") == record["reg_main_tree"], "fu_release_reg_tree")
    initial = {"sha":v4,"tree":{"sha":git("rev-parse",v4+"^{tree}")},"parents":[{"sha":x} for x in git("show","-s","--format=%P",v4).split()]}
    return validate_fu_release(contract, target, anchor, raw, base_tree=git_tree(root,base),initial_tree=git_tree(root,v4),reg_tree=git_tree(root,reg),initial_commit=initial,now=datetime.now(timezone.utc))


def require_fu_activation(contract):
    """Registered FU revisions are never executable without the exact activation config."""
    cfg = contract.get("fu_activation")
    require(isinstance(cfg, dict) and set(cfg) == {"decision_id", "plan_sha256", "anchor_path", "evidence_path",
                                                   "projection_id", "source_ref", "base_ref"}, "fu_activation_missing")
    return cfg


def validate_anchor_record(contract, anchor, raw, *, initial_tree, reg_tree, initial_commit, now):
    """Data-only anchor PR: exact record, projection and time checks before any FU is selected."""
    revisions = approved_revisions(contract)
    require(revisions, "fu_revision_catalog_empty")
    target = sorted(revisions)[0]
    return validate_fu_release(contract, target, anchor, raw, base_tree=initial_tree, initial_tree=initial_tree,
                               reg_tree=reg_tree, initial_commit=initial_commit, now=now)


def validate_release_anchor_change(root, contract, head_rev="HEAD"):
    """Read fetched Git objects only; the anchor bytes come from the PR merge result."""
    import subprocess
    from datetime import datetime, timezone
    from integration_evidence import git_tree
    cfg = require_fu_activation(contract)
    def git(*args):
        return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True).stdout
    def read_text(rev, path):
        inv = git_tree(root, rev)
        require(path in inv and inv[path][:2] == ("100644", "blob"), "fu_release_missing_or_unsafe")
        return git("show", rev + ":" + path).decode("utf-8")
    anchor = release_anchor(contract, strict_json(read_text(head_rev, cfg["anchor_path"])))
    raw = read_text(anchor["evidence_commit"], cfg["evidence_path"])
    record = strict_json(raw)
    v4, reg = record.get("v4_head"), record.get("reg_main")
    require(all(isinstance(x, str) and HEX40.fullmatch(x) for x in (v4, reg)), "fu_release_git_identity")
    git("merge-base", "--is-ancestor", reg, head_rev)
    require(git("rev-parse", reg + "^{tree}").decode().strip() == record["reg_main_tree"], "fu_release_reg_tree")
    initial = {"sha": v4, "tree": {"sha": git("rev-parse", v4 + "^{tree}").decode().strip()},
               "parents": [{"sha": x} for x in git("show", "-s", "--format=%P", v4).decode().split()]}
    return validate_anchor_record(contract, anchor, raw, initial_tree=git_tree(root, v4), reg_tree=git_tree(root, reg),
                                  initial_commit=initial, now=datetime.now(timezone.utc))


def run_fu_fixture(root, tree, fu, record, count):
    """Unprivileged offline runner only. Exact checkout path; never publisher."""
    import sys
    from pathlib import Path
    require(tree_identities(tree, record["identities"]) == record["identities"], "fu_execution_identity")
    code, = record["registration"]["paths"]
    path = root / code
    require(path.is_file() and not path.is_symlink() and path.resolve() == path, "fu_checkout_path")
    for relative, identity in record["identities"].items():
        checkout = root / relative
        require(checkout.is_file() and not checkout.is_symlink() and checkout.resolve() == checkout, "fu_checkout_path")
        require(hashlib.sha256(checkout.read_bytes()).hexdigest() == identity["sha256"], "fu_checkout_digest")
    import subprocess
    request = json.dumps({"path": str(path), "sha256": record["identities"][code]["sha256"], "test_ids": record["test_ids"], "count": count})
    result = subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "run-fixture-child"],
                            cwd=root, env={}, input=request, text=True, capture_output=True, timeout=120)
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")
    require(result.returncode == 0 and result.stdout == json.dumps({"passed": count}) + "\n", "fu_test_outcome")
    return count


def observed_result(base, publish):
    """Keep the original unittest result. Report actual starts and outcomes, including subtest failures."""
    if publish is None:
        return base

    class Observed(base):
        def startTest(self, test):
            super().startTest(test)
            self._outcome = "fail"
            self._case = type(test).__name__ + "." + test._testMethodName
            publish(self._case, "start")

        def addSuccess(self, test):
            super().addSuccess(test)
            self._outcome = "pass"

        def addSkip(self, test, reason):
            super().addSkip(test, reason)
            self._outcome = "skip"

        def stopTest(self, test):
            super().stopTest(test)
            publish(self._case, self._outcome)

    return Observed


def local_suite(suite, observe, lane, path, **settings):
    """FU methods have already been selected from the fixed inventory."""
    import unittest
    publish = None
    if observe is not None:
        def publish(case, state):
            observe(lane, path, case, state)
        for test in suite:
            publish(type(test).__name__ + "." + test._testMethodName, "found")
    runner = unittest.TextTestRunner(resultclass=observed_result(unittest.TextTestResult, publish), **settings)
    return runner.run(suite)


def local_native(output, observe, lane, path, names):
    """Keep only observed test_run events. Never manufacture a result from an exit code."""
    if observe is None:
        return
    if isinstance(output, bytes):
        output = output.decode("utf-8")
    for line in (output or "").splitlines():
        if not line.startswith("{"):
            continue
        event = strict_json(line)
        if event.get("type") != "test_run":
            continue
        run = event["test_run"]
        name = run["run"]
        require(name in names, "local_native_unknown")
        if "status" in run:
            require(run["status"] in ("pass", "fail", "error", "skip"), "local_native_status")
            observe(lane, path, name, run["status"])
        elif run.get("progress") == "starting":
            observe(lane, path, name, "start")


def fixture_child(request, *, publish=None):
    import unittest
    import importlib.util
    import sys
    from pathlib import Path
    fields(request, {"path", "sha256", "test_ids", "count"}, "fu_child_request")
    path = Path(request["path"])
    require(path.is_absolute() and path.is_file() and not path.is_symlink() and path.resolve() == path, "fu_checkout_path")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == request["sha256"], "fu_checkout_digest")
    count = request["count"]
    record = {"test_ids": request["test_ids"]}
    fu = path.parent.name
    # Inventory before executing the suite; module is already an exact approved byte stream.
    spec = importlib.util.spec_from_file_location("registered_fu_" + fu.lower(), path)
    require(spec is not None and spec.loader is not None, "fu_loader")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    # Compile exact read-back bytes; never load an unverified cached .pyc.
    exec(compile(raw, str(path), "exec"), module.__dict__)
    suite = unittest.TestLoader().loadTestsFromModule(module)
    def ids(group):
        for test in group:
            if isinstance(test, unittest.TestSuite):
                yield from ids(test)
            else:
                yield type(test).__name__ + "." + test._testMethodName
    actual = list(ids(suite))
    wanted = record["test_ids"]
    require(type(count) is int and count == len(wanted) == len(actual) and len(set(actual)) == len(actual) and set(actual) == set(wanted), "fu_test_inventory")
    if publish is not None:
        for name in actual:
            publish(name, "found")
    class Result(unittest.TextTestResult):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.passed = []
        def addSuccess(self, test):
            super().addSuccess(test)
            self.passed.append(type(test).__name__ + "." + test._testMethodName)
    result = unittest.TextTestRunner(verbosity=2, resultclass=observed_result(Result, publish)).run(suite)
    require(result.wasSuccessful() and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses and
            result.testsRun == count and sorted(result.passed) == sorted(wanted), "fu_test_outcome")
    return count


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
    if approved.get("fu_revisions"):
        require(not approved["registrations"], "fu_mixed_registration_schema")
        effective, selected = registered_transition(approved, base, head)
        approved = {**approved, "registrations": {fu: row["registration"] for fu, row in effective.items()}}
    return validate_fragments(approved, documents, head.files,
                              mapping["steps"]["selectable"], set(counts))


def contract_target(base_contract, changed_paths):
    """Known integration targets only. Unknown selected targets fail, not skip/pass."""
    from integration_premerge import safe_template_path
    activation = base_contract.get("fu_activation")
    anchor_path = activation.get("anchor_path") if isinstance(activation, dict) else None
    if anchor_path and anchor_path in changed_paths:
        require(set(changed_paths) == {anchor_path}, "fu_anchor_not_isolated")
        return "FU-RELEASE-ANCHOR"
    relevant = {p for p in changed_paths if p.startswith(("infra/modules/context/", "infra/catalog/", "tests/verification.d/", "tests/expected-counts.d/", "docs/step3/pr-"))}
    if not relevant:
        return None
    manifest = base_contract.get("integration_manifests", {}).get("OD-INT00-NARROW-20261129", {})
    expected = manifest.get("paths", [])
    if relevant == set(expected) and expected and all(safe_template_path(p) for p in expected):
        return "INT-00"
    if base_contract.get("fu_revisions"):
        require_fu_activation(base_contract)
        matches = [fu for fu, row in approved_revisions(base_contract).items()
                   if set(changed_paths) == set(row["current"]["identities"])]
        if len(matches) == 1:
            return matches[0]
    # Unregistered targets are never executable.
    raise CatalogError("NOT_REGISTERED:integration_contract_target")


# The initial register uses only these previously approved RT/GUARD bytes.
# The append-only GUARD roster remains subject to its existing rule after bootstrap.
BOOTSTRAP_WRITER_PINS = {
    'kubernetes/platform/istio/np2b-policies.yaml': ('RT-01', None, 'bb9645b51f45ddf8ad2c7269cb8fe6238647a5ea', '100644'),
    'kubernetes/tests/check_runtime.py': ('RT-01', 'c9880e65c4603cfc1227a2e880977c760e7368fe', 'e38fc4cd0faab7f022f431aa5e725f39f476e210', '100644'),
    'kubernetes/tests/expected-inventory-np2b.json': ('RT-01', None, '07ad9025754fca1873a325e21536660d0bf8f9cc', '100644'),
    'kubernetes/tests/expected-np2b-offline.json': ('RT-01', None, '8c41c379bed836b273ba489165c62b4fab6ee318', '100644'),
    'kubernetes/tests/expected-stages-np2b.json': ('RT-01', None, '2734fc0f79970797f3938d21d0493680206bd361', '100644'),
    'kubernetes/tools/common.py': ('RT-01', 'fdeee69a0ab4a344c19b61eb1d906527f70375b6', '72e9e252aa0c2cdd73a406f55e870bb5509118c5', '100644'),
    'kubernetes/tools/render.py': ('RT-01', '550884f5f24731ab2c15d8b57c1c0bcf0a30041d', '2054f56a85301f39dcabe13cf2a605c15746975b', '100644'),
    'kubernetes/tools/rotation_receipts.py': ('RT-01', None, '81c0ae251c847ad86e552f9adb5a40883c8663be', '100644'),
    'kubernetes/tools/test_rotation_receipts.py': ('RT-01', None, 'd90c9c414eab4d55f29f514206f8b076cf3594a5', '100644'),
    'kubernetes/tools/validate.py': ('RT-01', '14419e5731cd6fd96ba5baf420675af500c64c84', 'd8f531ac291d1bb14fe75a839578396d12b6632b', '100644'),
    'scripts/local-workflow/check_committed_values.py': ('GUARD-01', 'a9495898499a29c5e168279a3d7e67707c53d119', '719aca1cdd8bb56f1b26881977952f8e81363b55', '100644'),
    'scripts/local-workflow/empty_bucket.py': ('GUARD-01', '8ef5e74fb69c45c39b307e8d9518d26f98ca1eed', '1ddce0d7321f7e7edfc1a35860f7349896778c1b', '100644'),
    'scripts/local-workflow/handoff.py': ('GUARD-01', '972f9053a6e1192ff4e83cabc5ccabf29f2a272e', '7c3027dc0e2f53383d62e28f99cfb5fa42eaed67', '100644'),
    'scripts/local-workflow/preflight.py': ('GUARD-01', '470011729905a0419ea9f844810c6f43707bc462', '484d8913d318065dc40ff3ea10550a5e0a5cbe71', '100644'),
    'scripts/local-workflow/run.py': ('GUARD-01', 'cc5bd1e96e700702a35a63fe9840abe4ce596dd0', 'e1f6136febc8bee699bcb827b9bc352b66b2ff18', '100644'),
    'scripts/local-workflow/test_b_close_endpoint_guard.py': ('GUARD-01', None, '9583103c86db3e19e7ff95b62105a5c14823fd8a', '100644'),
    'scripts/local-workflow/test_guard_g2_004_adapter.py': ('GUARD-01', None, '32fc7cb27df8647155a282061f5d834f7ef7b131', '100644'),
    'scripts/local-workflow/test_local_workflow.py': ('GUARD-01', '43072db23d1da3f4f9dc326a66206d874b310d96', 'da38835e2fddfb3d6aa374593bdbc23ccbdbf783', '100644'),
}
BOOTSTRAP_LOCK_ROOTS = {
    'access',
    'backup',
    'data-streaming',
    'data-warehouse',
    'database',
    'ec2-service',
    'edge',
    'kms',
    'network-protection',
    'observability',
    'ops-automation',
    'platform-addons',
    'security-baseline',
}


def writer_catalog_bootstrap(root, base, head, changes):
    """Check the finite writer-table add in the existing Closure requalification route."""
    from integration_evidence import git_tree, repository_closure, require_current_requalification
    from main_fu_registry import ANCHOR, LARGE_FULL_ANCHOR, WRITER_CATALOG

    if WRITER_CATALOG not in changes or WRITER_CATALOG in base.fileset:
        return False
    locks = {f"infra/services/dev/ca-central-1/{service}/.terraform.lock.hcl"
             for service in BOOTSTRAP_LOCK_ROOTS} & changes
    bounded = changes & BOOTSTRAP_WRITER_PINS.keys()
    workflows = {".github/workflows/pr-safety-ci.yml", ".github/workflows/terraform-offline-ci.yml"}
    allowed = {WRITER_CATALOG, "tests/expected-counts.json"} | workflows | bounded | locks
    require(not ({ANCHOR, LARGE_FULL_ANCHOR} & head.fileset)
            and all(name in allowed or name.startswith("scripts/ci/") for name in changes),
            "main_fu_bootstrap_scope")
    # The old protected verifier can independently compare this same historical
    # Closure delta. Hosted success does not issue its Owner/Security decision.
    contract = strict_json(head.read(CONTRACT_PATH))
    require(CONTRACT_PATH in changes
            and WRITER_CATALOG in contract["core"]["closure"]["delta_blobs"],
            "main_fu_bootstrap_closure_pin")
    rules = strict_json(head.read(WRITER_CATALOG))["writer_catalog"]["rules"]
    require(isinstance(rules, list) and len(rules) == 431, "main_fu_bootstrap_writer_rules")
    protected = strict_json(base.read(CONTRACT_PATH))
    require_current_requalification(protected, contract, protected_base=base.rev)
    if bounded or locks:
        before, after = git_tree(root, base.rev), git_tree(root, head.rev)
        registered = contract["core"]["closure"]["delta_blobs"]
        for name in sorted(bounded):
            _, old_blob, new_blob, mode = BOOTSTRAP_WRITER_PINS[name]
            require(before.get(name) == (None if old_blob is None else (mode, "blob", old_blob))
                    and after.get(name) == (mode, "blob", new_blob) and registered.get(name) == new_blob,
                    "main_fu_bootstrap_writer_pin:" + name)
        qualified = protected["core"]["closure"]["qualified_terraform_lock_blobs"]
        for name in sorted(locks):
            entry = after.get(name)
            require(name not in before and entry and entry[:2] == ("100644", "blob")
                    and entry[2] in qualified and registered.get(name) == entry[2],
                    "main_fu_bootstrap_lock_pin:" + name)
    repository_closure(root, contract, current_base=base.rev)
    return True


def require_inactive_writer_transition(before, after):
    key = "prod_writer_transition"
    require(type(before) is dict and type(after) is dict, "writer_contract")
    if key not in before and key not in after:
        return
    require(key in after, "writer_transition_removed")
    for contract in (before, after):
        if key in contract:
            value = contract[key]
            require(type(value) is dict and type(value.get("active_epoch")) is int
                    and value == {"schema": "prod-writer-transition-v1",
                                  "active_epoch": 0, "pending": None, "consumed": []},
                    "writer_transition_not_inactive")


def run_contracts():
    """Execute the exact INT witness, only when authorized by reviewed base.
    Ordinary main CI-FIX/GUARD with no INT/FU target performs a no-target inventory check.
    """
    import os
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
    from main_fu_registry import (ANCHOR, LARGE_FULL_ANCHOR, WRITER_CATALOG, active_registry, main_pull,
                                  permanent_registry, source_full_anchor, validate_anchor_recovery, validate_initial_anchors)
    if ANCHOR in base_tree.fileset:
        from datetime import datetime, timezone
        event_head = (impact.git("rev-parse", "HEAD^2").strip()
                      if os.environ.get("GITHUB_EVENT_NAME") == "pull_request" else None)
        pr_main = event_head and main_pull(base, event_head)
        if pr_main or os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
            head_tree = impact.Tree("HEAD")
            # The permanent registry authenticates Writer history for both Impact and contracts.
            rows = permanent_registry(base_tree, head_tree)
            if rows is None:
                require_inactive_writer_transition(
                    strict_json(base_tree.read(CONTRACT_PATH)) if CONTRACT_PATH in base_tree.fileset else {},
                    strict_json(head_tree.read(CONTRACT_PATH)) if CONTRACT_PATH in head_tree.fileset else {})
            if rows is None and pr_main and any(path in head_tree.fileset and path in base_tree.fileset
                    and base_tree.read(path) != head_tree.read(path) for path in (ANCHOR, LARGE_FULL_ANCHOR)):
                tested_tree = impact.git("rev-parse", "HEAD^{tree}").strip()
                validate_anchor_recovery(base_tree, head_tree, event_head=event_head, tested_tree=tested_tree,
                                         now=datetime.now(timezone.utc))
                print("integration_contracts: recovery shape checked; FU authorization awaits protected main")
                return 0
            if rows is None and pr_main:
                tested_tree = impact.git("rev-parse", "HEAD^{tree}").strip()
                rows = active_registry(base_tree, head_tree, base_ref="main", event_head=event_head,
                                       tested_tree=tested_tree, now=datetime.now(timezone.utc))
            require(rows is not None or not source_full_anchor(base_tree), "main_fu_full_pending_pr_required")
            if rows is not None:
                from prod_source_tests import run_registered
                from registered_draft_inputs import run as run_drafts
                results = run_drafts(root, rows)
                print(json.dumps({"integration_contracts":"main-fu-registry","suites":results,"status":"passed"}, sort_keys=True))
                registered = run_registered(root, base_tree, head_tree, rows)
                print(json.dumps({"integration_contracts":"prod-source-tests", **registered, "status":"passed"}, sort_keys=True))
                return 0
    approved = strict_json(base_tree.read(CONTRACT_PATH)) if CONTRACT_PATH in base_tree.fileset else {}
    changes = impact.diff(base, "HEAD")
    changed = {path for _, path in changes}
    if changed & {ANCHOR, LARGE_FULL_ANCHOR}:
        require(os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
                and main_pull(base, impact.git("rev-parse", "HEAD^2").strip()), "main_fu_anchor_requires_main_pr")
        validate_initial_anchors(base_tree, impact.Tree("HEAD"), changes)
        print("integration_contracts: initial anchor shape checked; FU authorization awaits protected main")
        return 0
    if WRITER_CATALOG in changed:
        event = os.environ.get("GITHUB_EVENT_NAME")
        bootstrap_main = (event == "workflow_dispatch" or
                          event == "pull_request" and main_pull(base, impact.git("rev-parse", "HEAD^2").strip()))
        if bootstrap_main and writer_catalog_bootstrap(root, base_tree, impact.Tree("HEAD"), changed):
            print("integration_contracts: writer inventory checked by Closure requalification")
            return 0
    target = contract_target(approved, changed)
    if target is None:
        print("integration_contracts: NO_ELIGIBLE_INT_TARGET; inventory checked; no FU acceptance")
        return 0
    if target == "FU-RELEASE-ANCHOR":
        anchor_result = validate_release_anchor_change(root, approved, "HEAD")
        print(json.dumps({"integration_contracts": target, "fu_release_anchor": anchor_result, "status": "passed"}, sort_keys=True))
        return 0
    if target != "INT-00":
        head_tree = impact.Tree("HEAD")
        effective, selected = registered_transition(approved, base_tree, head_tree)
        require(selected == target, "fu_not_newly_authorized_transition")
        counts = strict_json(head_tree.read(FRAGMENT_DIRS[1] + target + ".json"))["suites"]
        require(set(counts) == {"fu_" + target.lower() + "_fixture"}, "fu_count_suite")
        metrics = counts["fu_" + target.lower() + "_fixture"]
        require(set(metrics) == {"tests"}, "fu_count_metrics")
        release = local_fu_release(root, approved, target, base)
        print(json.dumps({"fu_release": release}, sort_keys=True))
        passed = run_fu_fixture(root, head_tree, target, effective[target], metrics["tests"])
        print(json.dumps({"integration_contracts": target, "python_tests": passed, "status": "passed"}, sort_keys=True))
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
    suite = unittest.TestLoader().loadTestsFromModule(module)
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
    import subprocess
    try:
        if sys.argv[1:] == ["run-local-fixture-child"]:
            def event_line(case, state):
                print("\nLOCAL_CASE=" + json.dumps([case, state]), flush=True)
            request = strict_json(sys.stdin.read(100_001))
            print(json.dumps({"passed": fixture_child(request, publish=event_line)}))
            sys.exit(0)
        if sys.argv[1:] == ["run-fixture-child"]:
            request = strict_json(sys.stdin.read(100_001))
            print(json.dumps({"passed": fixture_child(request)}))
            sys.exit(0)
        require(sys.argv[1:] == ["run-contracts"], "unknown_catalog_command")
        sys.exit(run_contracts())
    except (CatalogError, ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        print("Integration contracts failed closed:", str(exc), file=sys.stderr)
        sys.exit(1)
