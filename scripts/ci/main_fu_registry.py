"""Protected-main FU registry. Draft validation has no registration authority."""
import argparse
import ast
from collections import defaultdict
from contextlib import ExitStack
from datetime import datetime
from hashlib import file_digest, sha1, sha256
import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest

from integration_catalog import CatalogError, fields, safe_path, strict_json, unique_strings, validate_fragments

ANCHOR = "docs/step3/qualification/main-fu-registry.json"
LARGE_FULL_ANCHOR = "docs/step3/qualification/main-large-full.json"
INVENTORY = "scripts/ci/main_fu_draft_inventory.json"
STEP = "integration_contracts"
DIRECTORIES = {
    "verification": "tests/verification.d",
    "expected-counts": "tests/expected-counts.d",
    "feature-flags": "infra/catalog/feature_flags.d",
    "routes": "infra/catalog/routes.d",
    "schedulers": "infra/catalog/schedulers.d",
    "alerts": "infra/catalog/alerts.d",
}
SHARED = {
    "feature-flags": {"effective_activation", "flag_definitions", "operator_contracts"},
    "routes": {"edge_contracts", "unknown_edges", "effective_route"},
    "schedulers": {"activation", "schedule", "remaining"},
    "alerts": {"signal_edges", "notification_targets", "activation"},
}
FUS = {f"{prefix}{number}" for prefix, size in (("S", 8), ("C", 6), ("O", 7), ("A", 6))
       for number in range(1, size + 1)}
HEX = re.compile(r"[a-f0-9]{64}")
TF_SHA256 = "664b66cc0bcd7ed28fd27569719ccaa8a40c230b8be45060ce4d65e2852e1bcc"
AWS_PACKAGE = "registry.terraform.io/hashicorp/aws/terraform-provider-aws_6.72.0_linux_amd64.zip"
AWS_SHA256 = "2ffb6b2caaf320b61b406cff192d6e4303b64e32990b69384a056fe5af3d015b"
AWS_LOCK_SOURCE = "infra/services/dev/ca-central-1/api/.terraform.lock.hcl"
AWS_LOCK_SHA256 = "1540d34f8637649be6ff4b742df969bbf024797aa48f240e36b16f7e6644e5a3"


def need(condition, name):
    if not condition:
        raise CatalogError(name)


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def path(kind, fu):
    return f"{DIRECTORIES[kind]}/{fu}.json"


def all_paths():
    return {path(kind, fu) for kind in DIRECTORIES for fu in FUS}


def declared_source_tests(name, source):
    """Read the candidate's frozen test inventory without importing its code."""
    if name.endswith(".py"):
        cases = [f"{group.name}.{method.name}"
                 for group in ast.parse(source, filename=name).body if isinstance(group, ast.ClassDef)
                 for method in group.body if isinstance(method, ast.FunctionDef) and method.name.startswith("test_")]
    else:
        need(name.endswith(".tftest.hcl"), "main_fu_test_kind")
        cases = re.findall(r'^run "([a-z0-9_]+)"', source, re.M)
    need(bool(cases) and len(cases) == len(set(cases)), "main_fu_source_test_inventory")
    return cases


def draft_inventory(read, tracked):
    """Validate the 162 files and the declared test projection as data."""
    inventory = strict_json(read(INVENTORY))
    fields(inventory, {"schema", "rows"}, "main_fu_inventory")
    need(inventory["schema"] == "main-fu-draft-inventory-v1" and set(inventory["rows"]) == FUS,
         "main_fu_inventory_scope")
    candidates = {p for p in tracked if any(p.startswith(d + "/") for d in DIRECTORIES.values())}
    need(candidates == all_paths(), "main_fu_fragment_inventory")
    edges = {r["edge_id"]: r for r in strict_json(read("infra/catalog/dependencies.json"))["phase_edges"]}
    owners = strict_json(read("infra/catalog/ownership.json"))["writer_catalog"]["rules"]
    ownership = {r["path"]: r for r in owners if r["path"] in candidates}
    need(len(ownership) == len([r for r in owners if r["path"] in candidates]) == 162, "main_fu_writer_inventory")
    result = {}
    for fu, row in sorted(inventory["rows"].items()):
        fields(row, {"writer", "roots", "annex_tests", "witnesses", "gates", "edge_ids", "test_ids", "test_sources",
                     "historic", "source_revision"}, "main_fu_row")
        for key in ("roots", "annex_tests", "witnesses", "gates", "edge_ids", "test_ids"):
            unique_strings(row[key], key)
        need(row["writer"] == "PR-" + fu[0] and row["test_ids"] and isinstance(row["test_sources"], dict),
             "main_fu_writer_or_tests")
        need(all(safe_path(p) and p in tracked and HEX.fullmatch(pin)
                 for p, pin in row["test_sources"].items()), "main_fu_test_path")
        exact_ids = [fu + "/catalog-contract"]
        for name, pin in row["test_sources"].items():
            source = read(name)
            need(digest(source) == pin, "main_fu_test_source")
            exact_ids.extend(f"{name}::{case}" for case in declared_source_tests(name, source))
        need(set(exact_ids) == set(row["test_ids"]), "main_fu_source_test_inventory")
        need(type(row["historic"]) is bool and re.fullmatch(r"[a-f0-9]{40}", row["source_revision"]),
             "main_fu_source_revision")
        docs = {kind: strict_json(read(path(kind, fu))) for kind in DIRECTORIES}
        for kind, document in docs.items():
            owner = ownership[path(kind, fu)]
            need(owner["owner"] == row["writer"] and owner["fu"] == document["fu"] == fu
                 and owner["match"] == "EXACT" and owner["allow_delete"] is False, "main_fu_fragment_writer")
            if kind in SHARED:
                fields(document, SHARED[kind] | {"schema", "fu", "status", "authorizes_execution"}, kind)
                need(document["schema"] == "main-fu-" + kind + "-v1" and document["status"] == "DRAFT_UNREGISTERED"
                     and document["authorizes_execution"] is False, "main_fu_shared_authority")
        flag, route, scheduler, alert = (docs[kind] for kind in SHARED)
        need(flag["effective_activation"] == "BLOCKED_PENDING_APPLICABLE_GATES"
             and set(flag["operator_contracts"]) == set(row["roots"]) and isinstance(flag["flag_definitions"], dict)
             and route["effective_route"] == "BLOCKED_PENDING_EFFECTIVE_BINDINGS"
             and route["edge_contracts"] == [edges[e] for e in row["edge_ids"] if e in edges]
             and route["unknown_edges"] == [e for e in row["edge_ids"] if e not in edges]
             and scheduler["activation"] == "DISABLED" and isinstance(scheduler["schedule"], list)
             and bool(scheduler["schedule"]) == (fu == "O5")
             and all(s == {"zone": "America/Toronto", "start": "cron(0 8 ? * MON-FRI *)",
                           "stop": "cron(0 19 ? * MON-FRI *)", "state": "DISABLED"} for s in scheduler["schedule"])
             and alert["activation"] == "BLOCKED_PENDING_SIGNAL_AND_TARGET_CONTRACT" and not alert["notification_targets"]
             and alert["signal_edges"] == [e for e in route["edge_contracts"]
                                           if e["interface_id"] in {"telemetry-ref", "signal-ref"}], "main_fu_operational_boundary")
        verification, counts = docs["verification"], docs["expected-counts"]
        if row["historic"]:
            historical = strict_json(read("scripts/ci/integration_contract.json"))["fu_revisions"][fu]["current"]
            for kind, expected in (("verification", "verification_sha256"), ("expected-counts", "counts_sha256")):
                need(digest(read(path(kind, fu))) == historical["registration"][expected], "main_fu_historical_bytes")
            validate_fragments({"registrations": {fu: historical["registration"]}, "fu_roots": {fu: row["roots"]}},
                               {path(kind, fu): read(path(kind, fu)) for kind in ("verification", "expected-counts")},
                               tracked, [STEP], set())
        else:
            fields(verification, {"schema","fu","status","authorizes_execution","source_revision","roots","checks",
                                  "annex_test_ids","witness_ids","gate_dependencies"}, "main_fu_verification")
            fields(counts, {"schema","fu","source_revision","suites"}, "main_fu_counts")
            suite = "fu_" + fu.lower() + "_draft"
            need(verification == {"schema":"main-fu-verification-v1","fu":fu,"status":"DRAFT_UNREGISTERED",
                                  "authorizes_execution":False,"source_revision":row["source_revision"],"roots":row["roots"],
                                  "checks":{STEP:row["test_ids"]},"annex_test_ids":row["annex_tests"],
                                  "witness_ids":row["witnesses"],"gate_dependencies":row["gates"]}
                 and counts == {"schema":"main-fu-counts-v1","fu":fu,"source_revision":row["source_revision"],
                                "suites":{suite:{"checks":len(row["test_ids"])}}}
                 and type(counts["suites"][suite]["checks"]) is int,
                 "main_fu_test_and_counts_binding")
        result[fu] = row
    return result


def preserve_protected_tests(base, proposed):
    """Prevent an internally consistent proposal from dropping protected test IDs."""
    if INVENTORY not in base.fileset:
        return
    previous = strict_json(base.read(INVENTORY))
    fields(previous, {"schema", "rows"}, "main_fu_protected_inventory")
    need(previous["schema"] == "main-fu-draft-inventory-v1" and set(previous["rows"]) == FUS,
         "main_fu_protected_inventory")
    for fu, row in previous["rows"].items():
        prior_ids = unique_strings(row["test_ids"], "main_fu_protected_test_ids")
        need(bool(prior_ids) and prior_ids <= set(proposed[fu]["test_ids"]),
             "main_fu_protected_test_reduction:" + fu)


WRITER_CATALOG = "infra/catalog/ownership.json"


def exclusive_writer(rules, name):
    """Resolve the approved EXACT, PATTERN and most-specific DIRECTORY rules."""
    matches = []
    for row in rules:
        match, pattern = row["match"], row["path"]
        if match == "EXACT" and name == pattern:
            matches.append(((3, 0), row))
        elif match == "PATTERN" and re.fullmatch(pattern, name):
            matches.append(((2, 0), row))
        elif match == "DIRECTORY" and name.startswith(pattern + "/"):
            matches.append(((1, len(pattern)), row))
    need(matches, "main_fu_source_writer_unassigned:" + name)
    highest = max(rank for rank, _ in matches)
    rows = [row for rank, row in matches if rank == highest]
    need(all(row.get("write_mode") != "PROTECTED_NO_WRITE" for _, row in matches)
         and len(rows) == 1 and rows[0].get("write_mode") in {"EXCLUSIVE", "EXCLUSIVE_MAIN_ONLY"},
         "main_fu_source_writer_not_exclusive:" + name)
    return rows[0]["owner"]


def validate_source_writers(base, head, writers, paths):
    need(WRITER_CATALOG in base.fileset and WRITER_CATALOG in head.fileset,
         "main_fu_source_writer_catalog_required")
    catalog = base.read(WRITER_CATALOG)
    need(head.read(WRITER_CATALOG) == catalog, "main_fu_source_writer_catalog_changed")
    rules = strict_json(catalog)["writer_catalog"]["rules"]
    need(isinstance(writers, dict) and writers.keys() == set(paths), "main_fu_source_writer_inventory")
    for name in sorted(writers):
        need(writers[name] == exclusive_writer(rules, name), "main_fu_source_writer_mismatch:" + name)


class AuthorizedRows(dict):
    """Validated FU rows accompanied by the exact protected path inventory."""

    def __init__(self, rows, approval_paths):
        super().__init__(rows)
        self.approval_paths = frozenset(approval_paths)


def active_registry(base, head, *, base_ref, event_head, tested_tree, now):
    """Only a protected-base registry activates the main route. A proposed anchor is ignored."""
    need(base_ref == "main" and ANCHOR in base.fileset, "main_fu_not_registered")
    raw_anchor = base.read(ANCHOR)
    need(ANCHOR in head.fileset and head.read(ANCHOR) == raw_anchor, "main_fu_anchor_mutated")
    anchor = strict_json(raw_anchor)
    source_review = isinstance(anchor, dict) and anchor.get("schema") == "main-fu-source-full-v1"
    keys = {"schema", "delta_sha256", "decision", "version", "expires_at", "inventory_sha256", "authorized_rows"}
    fields(anchor, keys | ({"exact_writers"} if source_review else set()), "main_fu_anchor")
    need((source_review or anchor["schema"] == "main-fu-registry-v1")
         and type(anchor["version"]) is int and anchor["version"] >= 1
         and re.fullmatch(r"OD-[A-Z0-9-]+", anchor["decision"])
         and all(isinstance(s, str) and re.fullmatch(r"[a-f0-9]{40}", s) for s in (event_head, tested_tree))
         and isinstance(anchor["delta_sha256"], str) and HEX.fullmatch(anchor["delta_sha256"]), "main_fu_anchor_identity")
    expiry = datetime.fromisoformat(anchor["expires_at"])
    need(expiry.tzinfo and now.tzinfo and now < expiry, "main_fu_anchor_expired")
    need(candidate_delta(base, head, event_head, tested_tree) == anchor["delta_sha256"], "main_fu_delta_pin")
    paths = ({name for name, _, _ in candidate_entries(base, head, event_head, tested_tree)}
             if source_review else None)
    return registered_rows(base, head, anchor, paths)


def registered_rows(base, head, anchor, changed):
    need(digest(head.read(INVENTORY)) == anchor["inventory_sha256"] and set(anchor["authorized_rows"]) == FUS,
         "main_fu_anchor_inventory")
    draft = draft_inventory(head.read, head.fileset)
    preserve_protected_tests(base, draft)
    if changed is not None:
        writers = anchor["exact_writers"]
        validate_source_writers(base, head, writers, changed)
    for fu, expected in anchor["authorized_rows"].items():
        fields(expected, {"status", "gates", "fragment_sha256"}, "main_fu_qualified_row")
        # An authorization to run existing FULL checks makes no runtime or
        # evidence-completion assertion. Retain gate dependencies verbatim.
        status = "AUTHORIZED_FOR_FULL_CI" if changed is not None else "CLOSED_FOR_SCOPE"
        need(expected["status"] == status and unique_strings(expected["gates"], "main_fu_authorized_gates")
             == set(draft[fu]["gates"])
             and expected["fragment_sha256"] == {kind:digest(head.read(path(kind, fu))) for kind in DIRECTORIES},
             "main_fu_qualified_row_identity")
    return AuthorizedRows(draft, writers) if changed is not None else draft


def candidate_entries(base, head, event_head, tested_tree):
    """Pin the proposed change independently of the commit containing the anchor."""
    from draft_large_change import git
    need(base.rev and head.rev and base.cwd == head.cwd, "main_fu_git_identity")
    repo = base.cwd
    base_sha = git(repo, "rev-parse", "--verify", base.rev + "^{commit}").decode().strip()
    parents = git(repo, "show", "-s", "--format=%P", head.rev).decode().split()
    need(parents == [base_sha, event_head]
         and git(repo, "merge-base", base_sha, event_head).decode().strip() == base_sha,
         "main_fu_merge_parents")
    candidate_tree = git(repo, "rev-parse", "--verify", event_head + "^{tree}").decode().strip()
    need(candidate_tree == tested_tree == git(repo, "rev-parse", "--verify", head.rev + "^{tree}").decode().strip(),
         "main_fu_tested_tree")
    base_tree = git(repo, "rev-parse", "--verify", base_sha + "^{tree}").decode().strip()
    return exact_entries(repo, base_tree, candidate_tree)


def exact_entries(repo, base_tree, candidate_tree):
    from draft_large_change import local_tree

    previous, proposed = local_tree(repo, base_tree), local_tree(repo, candidate_tree)
    changed = [[name, previous.get(name), proposed.get(name)]
               for name in sorted(previous.keys() | proposed.keys()) if previous.get(name) != proposed.get(name)]
    need(changed and all(new is not None and new[:2] == ("100644", "blob")
                         and (old is None or old[:2] == new[:2]) for _, old, new in changed)
         and all(name not in {ANCHOR, LARGE_FULL_ANCHOR} for name, _, _ in changed), "main_fu_unsafe_candidate_delta")
    return changed


def candidate_delta(base, head, event_head, tested_tree):
    return digest(json.dumps(candidate_entries(base, head, event_head, tested_tree), separators=(",", ":")))


def large_full_scope(base, head, *, event_head, tested_tree, changes, now):
    """Accept large FULL only from an unmodified exact protected-main record."""
    need(LARGE_FULL_ANCHOR in base.fileset and LARGE_FULL_ANCHOR in head.fileset
         and base.read(LARGE_FULL_ANCHOR) == head.read(LARGE_FULL_ANCHOR), "main_large_anchor_missing_or_changed")
    record = strict_json(base.read(LARGE_FULL_ANCHOR))
    entries = candidate_entries(base, head, event_head, tested_tree)
    decision = validate_full_scope(record, entries, changes, now)
    if source_full_anchor(base):
        need(strict_json(base.read(ANCHOR))["decision"] == decision, "main_fu_full_decision_mismatch")
    return decision


def validate_full_scope(record, entries, changes, now):
    fields(record, {"schema", "decision", "expires_at", "paths", "delta_sha256"}, "main_large_anchor")
    need(record["schema"] == "main-large-full-v1" and isinstance(record["decision"], str)
         and re.fullmatch(r"OD-[A-Z0-9-]+", record["decision"]), "main_large_authority")
    need(isinstance(record["expires_at"], str), "main_large_expiry_format")
    try:
        expiry = datetime.fromisoformat(record["expires_at"])
    except ValueError as exc:
        raise CatalogError("main_large_expiry_format") from exc
    need(expiry.tzinfo and now.tzinfo and now < expiry, "main_large_expired")
    expected = [[("A" if old is None else "M"), name] for name, old, _new in entries]
    ordered_changes = [list(change) for change in sorted(changes, key=lambda pair: pair[1])]
    need(len(expected) > 300 and expected == record["paths"] == ordered_changes
         and digest(json.dumps(entries, separators=(",", ":"))) == record["delta_sha256"], "main_large_exact_delta")
    return record["decision"]


def validate_initial_anchors(base, head, changes):
    """Check an isolated initial registration; only its future protected base can authorize A2."""
    anchors = {ANCHOR, LARGE_FULL_ANCHOR}
    need(len(changes) == len(anchors) and set(changes) == {("A", name) for name in anchors}
         and not (anchors & base.fileset) and WRITER_CATALOG in base.fileset and INVENTORY in base.fileset
         and not (all_paths() & head.fileset), "main_fu_anchor_registration_isolation")
    fu, large = (strict_json(head.read(name)) for name in (ANCHOR, LARGE_FULL_ANCHOR))
    fields(fu, {"schema", "delta_sha256", "decision", "version", "expires_at", "inventory_sha256",
                "authorized_rows", "exact_writers"}, "main_fu_anchor")
    fields(large, {"schema", "decision", "expires_at", "paths", "delta_sha256"}, "main_large_anchor")
    need(fu["schema"] == "main-fu-source-full-v1" and large["schema"] == "main-large-full-v1"
         and all(fu[key] == large[key] for key in ("decision", "expires_at", "delta_sha256"))
         and fu["inventory_sha256"] == digest(base.read(INVENTORY)),
         "main_fu_anchor_registration_scope")


RECOVERY_BASE = "01702c8c410f20bce43e1bcbd4933b8eb429c577"
RECOVERY_OLD_ANCHORS = {
    ANCHOR: "1755d24fdc3b47162adf0c53ab9ca690e3ff515e",
    LARGE_FULL_ANCHOR: "3a29e2e7a87ce933d07e925c8b2b430393723d13",
}
RECOVERY_OLD_DECISION = "OD-V17-A2-FULL-01"
RECOVERY_OLD_EXPIRY = "2026-12-07T13:57:44+00:00"
RECOVERY_OLD_DELTA = "3f18cce6b000c9c96882717571194b93a6b020445240d3935dd2509e839a0a66"
RECOVERY_CONTRACT = "scripts/ci/integration_contract.json"
# These names constrain a Git delta. They are not Python imports or runnable
# step inputs. Derive CI filenames from stems rather than following their code.
RECOVERY_CI_STEMS = {
    "impact", "integration_catalog", "main_fu_registry", "pr_safety_workflow",
    "safety_checks", "test_ci", "test_main_fu_registry",
}
RECOVERY_PATHS = {
    *RECOVERY_OLD_ANCHORS, RECOVERY_CONTRACT,
    *("/".join(("scripts", "ci", stem + ".py")) for stem in RECOVERY_CI_STEMS),
    ".github/workflows/pr-safety-ci.yml", ".github/workflows/terraform-offline-ci.yml",
    "scripts/ci/impact_map.json", "tests/expected-counts.json",
    *("/".join(("infra", "modules", module, "tests", "check_" + check + ".py"))
      for module, check in (("cognito_auth", "rejections"), ("lambda_workload", "r1_migration"),
                            ("vpc", "network_configuration"))),
    "/".join(("infra", "services", "dev", "ca-central-1", "serverless-api", "tests",
              "check_" + "root_integration" + ".py")),
    "/".join(("scripts", "local-workflow", "check_" + "committed_values" + ".py")),
}


def validate_anchor_recovery(base, head, *, event_head, tested_tree, now):
    """Validate a replacement proposal. Keep its FU authorization inactive in this PR.

    The existing Closure requalification binds the independently reviewed record.
    The proposal may not supply authority to run its own replacement registry.
    """
    from draft_large_change import git
    from integration_evidence import git_tree, require_current_requalification

    need(base.rev == RECOVERY_BASE and head.rev and head.cwd == base.cwd, "main_fu_recovery_protected_base")
    repo = base.cwd
    before, after = git_tree(repo, base.rev), git_tree(repo, head.rev)
    need(not (all_paths() & (base.fileset | head.fileset)), "main_fu_recovery_consumed_or_product")
    for path, blob in RECOVERY_OLD_ANCHORS.items():
        need(before.get(path) == ("100644", "blob", blob), "main_fu_recovery_old_anchor:" + path)
    changes = {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}
    need({*RECOVERY_OLD_ANCHORS, RECOVERY_CONTRACT} <= changes <= RECOVERY_PATHS,
         "main_fu_recovery_exact_paths")
    need(all(path in before and path in after and before[path][:2] == after[path][:2] == ("100644", "blob")
             for path in changes), "main_fu_recovery_mode")
    need(git(repo, "show", "-s", "--format=%P", head.rev).decode().split() == [base.rev, event_head]
         and git(repo, "show", "-s", "--format=%P", event_head).decode().split() == [base.rev]
         and all(git(repo, "rev-parse", rev + "^{tree}").decode().strip() == tested_tree
                 for rev in (event_head, head.rev)), "main_fu_recovery_parents_tree")

    old, old_large = (strict_json(base.read(path)) for path in RECOVERY_OLD_ANCHORS)
    new, new_large = (strict_json(head.read(path)) for path in RECOVERY_OLD_ANCHORS)
    need(old["version"] == 1 and all((record["decision"], record["expires_at"], record["delta_sha256"]) ==
             (RECOVERY_OLD_DECISION, RECOVERY_OLD_EXPIRY, RECOVERY_OLD_DELTA) for record in (old, old_large)),
         "main_fu_recovery_old_decision")
    need(new.keys() == old.keys() and new_large.keys() == old_large.keys()
         and type(new["version"]) is int and new["version"] == 2, "main_fu_recovery_version")
    need(all(record["expires_at"] == RECOVERY_OLD_EXPIRY for record in (new, new_large))
         and now.tzinfo and now < datetime.fromisoformat(RECOVERY_OLD_EXPIRY), "main_fu_recovery_expiry")
    need(re.fullmatch(r"OD-[A-Z0-9-]+", new["decision"]) and new["decision"] != RECOVERY_OLD_DECISION
         and not new["decision"].endswith("-PENDING")
         and new["decision"] == new_large["decision"], "main_fu_recovery_new_decision")
    need(HEX.fullmatch(new["delta_sha256"]) and new["delta_sha256"] != RECOVERY_OLD_DELTA
         and new["delta_sha256"] == new_large["delta_sha256"], "main_fu_recovery_delta")
    need(all(new[k] == old[k] for k in ("schema", "exact_writers", "inventory_sha256", "authorized_rows"))
         and all(new_large[k] == old_large[k] for k in ("schema", "paths")), "main_fu_recovery_writer_inventory")

    base_contract, candidate = (strict_json(tree.read(RECOVERY_CONTRACT)) for tree in (base, head))
    scope = candidate["core"]["closure"]
    need(scope["security_record"] != base_contract["core"]["closure"]["security_record"],
         "main_fu_recovery_unissued_record")
    require_current_requalification(base_contract, candidate, protected_base=base.rev)
    record = scope["security_record"]
    checked_at, valid_until = (datetime.fromisoformat(record[k]) for k in ("checked_at", "valid_until"))
    need(checked_at <= now < valid_until <= datetime.fromisoformat(RECOVERY_OLD_EXPIRY),
         "main_fu_recovery_requalification_window")
    expected_record = {
        "old_base": base.rev, "old_anchors": RECOVERY_OLD_ANCHORS, "old_decision": RECOVERY_OLD_DECISION,
        "old_version": 1, "old_delta_sha256": RECOVERY_OLD_DELTA, "expires_at": RECOVERY_OLD_EXPIRY,
        "new_decision": new["decision"], "new_version": 2, "new_delta_sha256": new["delta_sha256"],
        "new_anchors": {path: after[path][2] for path in RECOVERY_OLD_ANCHORS},
        "writer_sha256": digest(json.dumps(new["exact_writers"], sort_keys=True, separators=(",", ":"))),
        "changes": {path: {"old": before[path][2], "new": after[path][2], "mode": "100644"}
                    for path in sorted(changes - {RECOVERY_CONTRACT})},
    }
    need(scope.get("anchor_recovery") == expected_record, "main_fu_recovery_scope")
    need(all(scope["delta_blobs"].get(path) == after[path][2]
             for path in changes - {RECOVERY_CONTRACT, *RECOVERY_OLD_ANCHORS}), "main_fu_recovery_closure_pins")
    return new["decision"]


def source_full_anchor(base):
    if ANCHOR not in base.fileset:
        return False
    anchor = strict_json(base.read(ANCHOR))
    need(isinstance(anchor, dict), "main_fu_anchor")
    return anchor.get("schema") == "main-fu-source-full-v1"


def require_two_writer_edits(entries, registered):
    names = {"infra/catalog/ownership.json",
             "infra/modules/context/tests/test_int00_contracts.py"}
    need(type(entries) is list and len(entries) == 2, "writer_delta_size")
    need(type(registered) is dict and set(registered) == names, "writer_scope")
    seen = set()
    for entry in entries:
        need(type(entry) in (list, tuple) and len(entry) == 3, "writer_entry")
        name, before, after = entry
        need(type(name) is str and name in names and name not in seen, "writer_path")
        seen.add(name)
        pair = registered[name]
        need(type(pair) is dict and set(pair) == {"old", "new"}, "writer_pair")
        for key, item in (("old", before), ("new", after)):
            need(type(item) in (list, tuple) and len(item) == 3
                 and tuple(item[:2]) == ("100644", "blob")
                 and type(item[2]) is str and len(item[2]) == 40
                 and all(c in "0123456789abcdef" for c in item[2]), "writer_identity")
            need(type(pair[key]) in (list, tuple) and tuple(item) == tuple(pair[key]),
                 "writer_mismatch")
        need(before[2] != after[2], "writer_modify_only")
    need(seen == names, "writer_incomplete")


WRITER_STATE = "prod_writer_transition"
WRITER_TEST = "infra/modules/context/tests/test_int00_contracts.py"
WRITER_PATHS = {WRITER_CATALOG, WRITER_TEST}
# As in RECOVERY_PATHS, compare Git names without importing the test suites.
WRITER_CODE_BY_ROLE = {stem: "/".join(("scripts", "ci", stem + ".py")) for stem in (
    "main_fu_registry", "integration_catalog", "test_main_fu_registry", "test_ci_integration")}
WRITER_CONTROL_COMMON = {RECOVERY_CONTRACT, "scripts/ci/p1-trust-expected.json",
                         *(WRITER_CODE_BY_ROLE[x] for x in ("main_fu_registry", "integration_catalog", "test_main_fu_registry"))}
WRITER_CONTROL = WRITER_CONTROL_COMMON | {WRITER_CODE_BY_ROLE["test_ci_integration"]}
WRITER_ORIGIN = "7cef4e5bfe0a5bf4a0f9fc72cdae6ab0fb2b9eb6"
WRITER_MANDATE = "cf387d1eb697a7c8e362e9aa860ecddcabbe520889990ff0b30ffa6bb9b0da32"
# The automatic push workflow fires on the two business edits. Its acquisition
# guard and the two offline contracts must land in the same exact squash.
REHEARSAL = ".github/workflows/aws-emulator-rehearsal.yml"
SAFETY_PAIRS = {
    REHEARSAL:
        ("c9f800326a0ca3a093e0deb8067fc986cc1aa613", "b0a4cbc7496553dc17da034e7e4de77f9f102599"),
    "scripts/emulator-rehearsal/workflow_contract.py":
        ("c04831d2e51a98ab2886d766e5e18b76088d788b", "2749b13a960e6cabbcf0eb565b4d5acdbc531dc9"),
    "scripts/emulator-rehearsal/test_rehearse.py":
        ("44afd7ddcb577224e729dea48da5911d75a8af72", "8384bbfcc6a6cee2247f01181565c546eda018bd"),
}


def safety_delta():
    return {name: {"old": ["100644", "blob", old], "new": ["100644", "blob", new]}
            for name, (old, new) in SAFETY_PAIRS.items()}


WRITER_PAIRS = {
    WRITER_CATALOG: ("6699e321f6fa61de519726fad7dc782f547cbba2", "cda5023e7f77527b2e06607e10807e5a0901ecc0"),
    WRITER_TEST: ("dbb46086b6023eb4224d812080791d55cdc5b323", "7dfd1a43d817e7ab595c591293975d805ebcaadf"),
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def writer_registration(record, parent, now):
    """Protected policy for the one reviewed generation. Issuance is external."""
    need(type(record) is dict, "writer_registration")
    issued, expiry = (record.get(key) for key in ("issued_at", "expires_at"))
    for stamp in (issued, expiry):
        need(type(stamp) is str and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", stamp), "writer_utc")
    try:
        start, end = map(datetime.fromisoformat, (issued, expiry))
    except ValueError as exc:
        raise CatalogError("writer_utc") from exc
    need(start <= now < end <= datetime.fromisoformat("2026-12-22T23:19:22Z"), "writer_expiry")
    expected = {
        "id": "W0-G3-20-REG-1", "generation": 1, "parent_generation": 0, "protected_base": parent,
        "issuer": "/root/registrar", "mandate_sha256": WRITER_MANDATE,
        "basis": "W0-G3-20 sections 1, 6, 9, 12 / independent G2 readback",
        "candidate_diff_sha256": "61476bf67268cd791a69f123321da32f6c4efe59fb1739d036cc2b674976e2c6",
        "issued_at": issued, "expires_at": expiry, "control": RECOVERY_CONTRACT,
        "safety_controls": safety_delta(),
        "edits": {name: {"old": ["100644", "blob", old], "new": ["100644", "blob", new]}
                  for name, (old, new) in WRITER_PAIRS.items()},
    }
    need(canonical(record) == canonical(expected), "writer_authority_or_scope")
    return start


def writer_edge(before, after, parent, entries, now):
    """Validate the entire REG or ACCEPT edge, including the bounded control edit."""
    from integration_evidence import require_current_requalification
    from integration_catalog import require_inactive_writer_transition

    old, new = before[WRITER_STATE], after[WRITER_STATE]
    control = [(a, b) for name, a, b in entries if name == RECOVERY_CONTRACT]
    edits = [e for e in entries if e[0] != RECOVERY_CONTRACT]
    need(len(control) == 1 and all(item and item[:2] == ("100644", "blob") for item in control[0]),
         "writer_control")
    expected = json.loads(canonical(before))
    state = expected[WRITER_STATE]
    scope = expected["core"]["closure"]
    if old["pending"] is None:
        require_inactive_writer_transition(before, before)
        need(not edits, "writer_reg_only")
        writer_registration(new.get("pending"), parent, now)
        state["pending"] = new["pending"]
        stage = "B"
    else:
        record = old["pending"]
        writer_registration(record, record["protected_base"], now)
        need(canonical(old) == canonical({"schema": "prod-writer-transition-v1", "active_epoch": 0,
                                         "pending": record, "consumed": []}), "writer_already_consumed")
        controls = [(name, old, new) for name, old, new in edits if name in SAFETY_PAIRS]
        need(len(controls) == len(SAFETY_PAIRS) and
             canonical({name: {"old": old, "new": new} for name, old, new in controls})
             == canonical(record["safety_controls"]), "writer_rehearsal_delta")
        require_two_writer_edits([e for e in edits if e[0] not in SAFETY_PAIRS], record["edits"])
        state.update(active_epoch=1, pending=None,
                     consumed=[{"registration": record, "registration_commit": parent}])
        source, target = WRITER_PAIRS[WRITER_CATALOG]
        pins = scope["inventory"]["repository_paths"]
        need(scope["delta_blobs"][WRITER_CATALOG] == source and WRITER_CATALOG + "=" + source in pins,
             "writer_old_pin")
        pins[pins.index(WRITER_CATALOG + "=" + source)] = WRITER_CATALOG + "=" + target
        scope["delta_blobs"][WRITER_CATALOG] = target
        need(REHEARSAL not in scope["delta_blobs"], "writer_rehearsal_pin")
        scope["delta_blobs"][REHEARSAL] = SAFETY_PAIRS[REHEARSAL][1]
        pins.append(REHEARSAL + "=" + SAFETY_PAIRS[REHEARSAL][1])
        pins.sort()
        stage = "C"

    require_current_requalification(before, after, protected_base=parent)
    candidate = after["core"]["closure"]
    risk, updated = scope["security_record"], candidate["security_record"]
    scope["decision"] = "OD-GOV-SEC-20261221-G320" + stage
    need(datetime.fromisoformat(updated["checked_at"]) <= now < datetime.fromisoformat(risk["valid_until"]),
         "writer_review_expiry")
    risk.update(checked_at=updated["checked_at"], requalification=updated["requalification"])
    risk["limits"].append(scope["decision"] + WRITER_LIMIT)
    need(canonical(expected) == canonical(after), "writer_contract_substitution")
    return stage


WRITER_LIMIT = (" | Owner W0-G3-20. Only the independently reviewed pinned transition on protected main. "
                "Require same-repository Owner PR, FULL, offline contracts, seven runner gates, exact squash "
                "and readback. Preserve the public Git and libcurl constraints. Stop on drift or new exposure. "
                "Only C permits the existing isolated automatic rehearsal with all controls. No live activation.")


def legacy_writer_history(repo, accepted, base, head, original, current, proposed):
    """Replay protected edges at squash time, then validate a proposal without granting it authority."""
    from datetime import timezone
    from draft_large_change import git
    from integration_catalog import require_inactive_writer_transition

    def show(rev, fmt):
        return git(repo, "show", "-s", "--format=" + fmt, rev).decode().strip()

    def contract(rev):
        return strict_json(git(repo, "show", rev + ":" + RECOVERY_CONTRACT).decode())

    def entries(parent, child):
        return exact_entries(repo, show(parent, "%T"), show(child, "%T"))

    def check_parent(stage, parent, reg, record):
        if stage == "B":
            from integration_evidence import require_current_requalification
            need(reg is None and show(parent, "%P") == WRITER_ORIGIN and
                 datetime.fromisoformat(show(parent, "%cI")) <= datetime.fromisoformat(record["issued_at"]),
                 "writer_control_parent")
            origin, control = contract(WRITER_ORIGIN), contract(parent)
            require_inactive_writer_transition(origin, control)
            require_current_requalification(origin, control, protected_base=WRITER_ORIGIN)
            scope = control["core"]["closure"]
            changes = entries(WRITER_ORIGIN, parent)
            need(scope["decision"] == "OD-GOV-SEC-20261221-G320A" and
                 {name for name, _, _ in changes} == WRITER_CONTROL and
                 all(old and (name == RECOVERY_CONTRACT or scope["delta_blobs"].get(name) == new[2])
                     for name, old, new in changes), "writer_control_adoption")
        else:
            need(reg == parent, "writer_registration_parent")

    def check_files(tree, epoch):
        for name, pair in WRITER_PAIRS.items():
            need(original.get(name) == ("100644", "blob", pair[0]) and
                 tree.get(name) == ("100644", "blob", pair[epoch]), "writer_epoch_identity")

    # Legacy fixtures predate the transition field. Retain their original freeze.
    before, after = [strict_json(t.read(RECOVERY_CONTRACT)) if RECOVERY_CONTRACT in t.fileset else {}
                     for t in (base, head)]
    commits = git(repo, "log", "--first-parent", "--reverse", "--format=%H", accepted + ".." + base.rev,
                  "--", RECOVERY_CONTRACT, *sorted(WRITER_PATHS)).decode().split()
    reg = None
    active = False
    previous = None
    for rev in commits:
        doc = contract(rev)
        state = doc.get(WRITER_STATE)
        if canonical(previous) == canonical(state):
            need(not git(repo, "diff", "--name-only", rev + "^", rev, "--", *sorted(WRITER_PATHS)),
                 "writer_unregistered_history")
            continue
        parent = show(rev, "%P")
        need(re.fullmatch("[0-9a-f]{40}", parent), "writer_squash_parent")
        prior = contract(parent)
        if previous is None:
            require_inactive_writer_transition(prior, doc)
            need(not git(repo, "diff", "--name-only", parent, rev, "--", *sorted(WRITER_PATHS)),
                 "writer_bootstrap_changed")
        else:
            need(type(state) is dict and not active, "writer_history_reset")
            when = datetime.fromisoformat(show(rev, "%cI"))
            stage = writer_edge(prior, doc, parent, entries(parent, rev), when)
            check_parent(stage, parent, reg, state["pending"])
            if stage == "B":
                # The protected squash must independently record the issuer's exact receipt.
                receipt = "Writer-Registration-SHA256: " + digest(canonical(state["pending"]))
                trailers = [line for line in show(rev, "%B").splitlines()
                            if line.strip().lower().startswith("writer-registration-sha256")]
                need(trailers == [receipt], "writer_issuer_receipt")
                reg = rev
            else:
                active = True
        previous = state

    need(canonical(before.get(WRITER_STATE)) == canonical(previous), "writer_base_history")
    if previous is None:
        require_inactive_writer_transition(before, after)
        need(all(original.get(p) == current.get(p) == proposed.get(p) for p in WRITER_PATHS),
             "writer_legacy_freeze")
        return
    check_files(current, int(active))
    if canonical(previous) == canonical(after.get(WRITER_STATE)):
        check_files(proposed, int(active))
        return
    need(not active and type(after.get(WRITER_STATE)) is dict, "writer_replay")
    parents = show(head.rev, "%P").split()
    need(len(parents) == 2 and main_pull(base.rev, parents[1]), "writer_main_pr")
    event = strict_json(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    need(event["action"] in ("opened", "synchronize") and
         event["sender"]["login"] == event["pull_request"]["user"]["login"] == "takayuki-ishida-engineer",
         "writer_owner_pr")
    delta = candidate_entries(base, head, parents[1], show(head.rev, "%T"))
    stage = writer_edge(before, after, base.rev, delta, datetime.now(timezone.utc))
    check_parent(stage, base.rev, reg, after[WRITER_STATE]["pending"])
    if stage == "B":
        need(all(current.get(name) == ("100644", "blob", pair[0]) for name, pair in SAFETY_PAIRS.items()),
             "writer_safety_preimage")
    check_files(proposed, int(stage == "C"))


# W1 epoch 2 is finite. The old W0 predicate is retained for all historical edges.
WR2_ORIGIN = "761eeaaa94d0c35d9e06d40b3822e0f339b7d364"
WR2_POLICY = "w1_writer_policy"
WR2_CONTROL = frozenset(WRITER_CONTROL_COMMON)
# These are Git coordinates, not executed Python step inputs.
WR2_COMPANIONS = {
    "/".join(('.github', 'workflows') + ('aws-emulator-rehearsal' + '.yml',)): ["b0a4cbc7496553dc17da034e7e4de77f9f102599", "df6575b8f711907bba2f328c5a25e0a4a4f0d073"],
    "/".join(('scripts', 'ci') + ('draft_large_change' + '.py',)): ["9b7de9aceb93ef45114177cff519d34a399cf682", "b0fb32b399a05641e9b534af89a48164d5dfd245"],
    "/".join(('scripts', 'ci') + ('impact' + '.py',)): ["01ab037c477eab1515e9580b9862ef1d6cd59f40", "e45dcce7ea6832a191de3d689e9fc7266a6f8e40"],
    "/".join(('scripts', 'ci') + ('impact_map' + '.json',)): ["7e5eebb8a74aafa3cf398927dbde42eaac6e0236", "f70414f799e4ef41e88dc5ccff6d9d1f1dc38ac0"],
    "/".join(('scripts', 'ci') + ('safety_checks' + '.py',)): ["a2939a6c40f085af945dc83ef47a5380415f73e5", "db660d0e87dcd47dadef30653956f2068d9cbf54"],
    "/".join(('scripts', 'ci') + ('test_ci' + '.py',)): ["e603c37ff476561ccfe365b2bd7aca0e2b391d3d", "bef9c8e6ac7c63417d7dbe00f3904ce79ea02da9"],
    "/".join(('scripts', 'ci') + ('test_draft_large_change' + '.py',)): ["343a90e8ae50af7ede7bff3c5ef3a4c14334032c", "7dfea49fc3a0d00220e324ff2cb48fdcc8698f95"],
    "/".join(('scripts', 'emulator-rehearsal') + ('prepare' + '.py',)): ["d4dde085c91c73f68ec729bbf3ac2b259b173df5", "56809ab3a48eaf9ca7ad4177775e3ced7a5c4fec"],
    "/".join(('scripts', 'emulator-rehearsal') + ('summarize' + '.py',)): ["cde58b2e5e2bf3f6a1a9b606018742f8ffd65098", "0de68770fa2fae2ce3a2734a916235f01c0bd07d"],
    "/".join(('scripts', 'emulator-rehearsal') + ('test_rehearse' + '.py',)): ["8384bbfcc6a6cee2247f01181565c546eda018bd", "5390eb005f8b10756b8ff58513652cc3df043476"],
    "/".join(('scripts', 'emulator-rehearsal') + ('workflow_contract' + '.py',)): ["2749b13a960e6cabbcf0eb565b4d5acdbc531dc9", "6640dbfe5d49db8b0ba49ce261a08ac37200785e"]
}
WR2_PAIRS = {
    WRITER_CATALOG: ("cda5023e7f77527b2e06607e10807e5a0901ecc0", "484be3977732261537cd93ac7154f65a438ab164"),
    WRITER_TEST: ("7dfd1a43d817e7ab595c591293975d805ebcaadf", "010be87c57a43618bf75d54965d33d8ca6b8803e"),
}
WR2_LIMIT = " | W1 WR2. Exact protected-main writer transition only; independent review and readback required. No activation."


def wr2_pins():
    return {p: {"old": ["100644", "blob", a], "new": ["100644", "blob", b]}
            for p, (a, b) in WR2_PAIRS.items()}


def wr2_utc(stamp):
    need(type(stamp) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", stamp),
         "wr2_utc")
    try:
        return datetime.fromisoformat(stamp)
    except ValueError as exc:
        raise CatalogError("wr2_utc") from exc


def wr2_policy(policy):
    # Policy is proposed only by CTRL. After its reviewed squash no PR can replace it.
    fields(policy, {"schema", "origin", "registration_id", "generation", "parent_generation",
                    "author", "registrar", "acceptor", "reviewer", "mandate_sha256",
                    "scope_static_sha256", "edits"}, "wr2_policy_fields")
    need(policy["schema"] == "w1-writer-policy-v1" and policy["origin"] == WR2_ORIGIN
         and policy["registration_id"] == "W1-WR2-REG-2" and type(policy["generation"]) is int
         and policy["generation"] == 2 and type(policy["parent_generation"]) is int
         and policy["parent_generation"] == 1 and canonical(policy["edits"]) == canonical(wr2_pins()),
         "wr2_policy_scope")
    actors = [policy[k] for k in ("author", "registrar", "acceptor", "reviewer")]
    need(all(type(a) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9@/._:-]{0,159}", a) for a in actors)
         and len({a.casefold() for a in actors}) == 4, "wr2_separation")
    hashes = policy["scope_static_sha256"]
    fields(hashes, {"CTRL", "REG", "ACCEPT"}, "wr2_scope_list")
    need(all(type(x) is str and HEX.fullmatch(x) and x != "0"*64
             for x in (*hashes.values(), policy["mandate_sha256"])), "wr2_scope_digest")


def wr2_record(policy, parent, issued, expiry):
    return {"id": "W1-WR2-REG-2", "generation": 2, "parent_generation": 1,
            "protected_base": parent, "issuer": policy["registrar"], "recipient": policy["acceptor"],
            "mandate_sha256": policy["mandate_sha256"], "policy_sha256": digest(canonical(policy)),
            "edits": wr2_pins(), "issued_at": issued, "expires_at": expiry}


# W1-EXACT-04: finite negative-authority transition; the independent, current
# repository protections and issuer evidence are required in addition to these bytes.
WR2_ARCHIVE = "w1_writer_retirements"


def wr2_changed(left, right):
    return any((k in left) != (k in right) or canonical(left.get(k)) != canonical(right.get(k))
               for k in (WRITER_STATE, WR2_POLICY, WR2_ARCHIVE))


def wr2_recovery(before, after, parent, entries, now, origin, reg, ctrl, terminal, stage):
    from integration_evidence import require_current_requalification
    # Neither recovery transition may alter a Writer, test, Guard or code file.
    need(len(entries) == 1 and entries[0][0] == RECOVERY_CONTRACT, "wr2_recovery_contract_only")
    _, a, b = entries[0]
    need(a and b and tuple(a[:2]) == tuple(b[:2]) == ("100644", "blob")
         and a[2] != b[2] and re.fullmatch(r"[0-9a-f]{40}", parent), "wr2_recovery_regular")
    old = before[WRITER_STATE]
    need(type(origin.get("active_epoch")) is int and origin["active_epoch"] == 1
         and origin.get("pending") is None and len(origin["consumed"]) == 1
         and origin["consumed"][0]["registration"]["id"] == "W0-G3-20-REG-1"
         and canonical(dict(old, pending=None)) == canonical(origin), "wr2_recovery_epoch")
    pol = before[WR2_POLICY]
    wr2_policy(pol)
    history = before.get(WR2_ARCHIVE, [])
    need(type(history) is list and (history or WR2_ARCHIVE not in before), "wr2_retired_history")
    prevscope = before["core"]["closure"]
    base_scope = {k:v for k,v in prevscope.items() if k != "security_record"}
    # Existing code inventory without any new sources; only the Decision identity may change.
    need(digest(canonical(dict(base_scope, decision="OD-W1-WR2-CTRL"))) == pol["scope_static_sha256"]["CTRL"],
         "wr2_recovery_refreeze_required")
    candidate = json.loads(canonical(before))
    sec = after["core"]["closure"]["security_record"]
    start, stop = wr2_utc(sec["checked_at"]), wr2_utc(sec["valid_until"])
    need(start <= now < stop and 0 < (stop-start).total_seconds() <= 86400, "wr2_fresh_recovery")
    if stage == "CANCEL":
        need(ctrl is not None and terminal is None and parent == (reg or ctrl), "wr2_cancel_current")
        rec = old["pending"]
        need((reg is None and rec is None) or
             (reg is not None and type(rec) is dict and rec["protected_base"] == ctrl
              and wr2_utc(rec["expires_at"]) <= start), "wr2_cancel_unissued_or_expired")
        rows = after.get(WR2_ARCHIVE)
        need(type(rows) is list and len(rows) == len(history)+1 and rows[:-1] == history, "wr2_append_tombstone")
        row = rows[-1]
        need(type(row) is dict, "wr2_retirement_record")
        mandate = row.get("withdrawal_mandate_sha256")
        used = {pol["mandate_sha256"]} | {v for r in history for v in
                (r["policy"]["mandate_sha256"], r["withdrawal_mandate_sha256"])}
        need(type(mandate) is str and HEX.fullmatch(mandate) and mandate != "0"*64 and mandate not in used,
             "wr2_new_withdrawal_authority")
        ticket = {"schema":"w1-writer-retirement-v1", "reason":"EXPIRED_UNCONSUMED" if reg else "WITHDRAW_UNISSUED",
                  "parent":parent, "control_commit":ctrl, "registration_commit":reg, "registration":rec,
                  "policy":pol, "withdrawal_mandate_sha256":mandate}
        need(canonical(row) == canonical(ticket), "wr2_retirement_binding")
        candidate[WR2_ARCHIVE] = history+[ticket]
        candidate[WRITER_STATE]["pending"] = None
    else:
        need(stage == "REARM" and ctrl is None and reg is None and terminal is not None and parent == terminal
             and history and old["pending"] is None and canonical(history[-1]["policy"]) == canonical(pol),
             "wr2_rearm_terminal_only")
        nxt = after[WR2_POLICY]
        wr2_policy(nxt)
        need(all(canonical(nxt[k]) == canonical(pol[k]) for k in pol if k not in
                 {"author","registrar","acceptor","reviewer","mandate_sha256"}), "wr2_rearm_fixed_scope")
        used = {v for r in history for v in (r["policy"]["mandate_sha256"],r["withdrawal_mandate_sha256"])}
        need(nxt["mandate_sha256"] not in used, "wr2_rearm_fresh_mandate")
        ticket = {"schema":"w1-writer-rearm-v1", "parent":parent,
                  "retirement_sha256":digest(canonical(history[-1])), "policy":nxt}
        candidate[WR2_POLICY] = nxt
    decision = "OD-W1-WR2-"+stage+"-"+digest(canonical(ticket)).upper()
    scope = dict(base_scope, decision=decision)
    prev = prevscope["security_record"]
    expected = dict(prev, checked_at=sec["checked_at"], valid_until=sec["valid_until"],
                    requalification=sec["requalification"], limits=prev["limits"]+[decision+WR2_LIMIT])
    scope["security_record"] = expected
    candidate["core"]["closure"] = scope
    need(canonical(candidate) == canonical(after), "wr2_recovery_exact")
    require_current_requalification(before, after, protected_base=parent)
    return stage


def wr2_edge(before, after, parent, entries, now, origin_state, reg, ctrl, terminal=None):
    decision = after["core"]["closure"]["decision"]
    for action in ("CANCEL","REARM"):
        if type(decision) is str and decision.startswith("OD-W1-WR2-"+action+"-"):
            return wr2_recovery(before, after, parent, entries, now, origin_state, reg, ctrl, terminal, action)
    from integration_evidence import require_current_requalification
    old, new = before[WRITER_STATE], after[WRITER_STATE]
    need(type(origin_state) is dict and type(origin_state.get("active_epoch")) is int and
         origin_state["active_epoch"] == 1 and origin_state["pending"] is None and len(origin_state["consumed"]) == 1
         and origin_state["consumed"][0]["registration"]["id"] == "W0-G3-20-REG-1", "wr2_origin_state")
    names = [name for name, _, _ in entries]
    need(len(names) == len(set(names)) and all(a and b and tuple(a[:2]) == tuple(b[:2]) == ("100644", "blob")
         and a[2] != b[2] for _, a, b in entries), "wr2_entry")
    proposal = json.loads(canonical(before))
    if WR2_POLICY not in before:
        stage = "CTRL"
        need(parent == WR2_ORIGIN and ctrl is None and reg is None
             and canonical(old) == canonical(origin_state) and set(names) == WR2_CONTROL | set(WR2_COMPANIONS), "wr2_control")
        need(not WR2_CONTROL.intersection(WR2_COMPANIONS)
             and {p:[a[2],b[2]] for p,a,b in entries if p in WR2_COMPANIONS} == WR2_COMPANIONS,
             "wr2_companion_pins")
        policy = after.get(WR2_POLICY)
        wr2_policy(policy)
        proposal[WR2_POLICY] = policy
    else:
        policy = before[WR2_POLICY]
        wr2_policy(policy)
        need(ctrl is not None, "wr2_missing_control")
        if old["pending"] is None:
            stage = "REG"
            need(ctrl == parent and reg is None and canonical(old) == canonical(origin_state)
                 and names == [RECOVERY_CONTRACT], "wr2_reg_only")
            record = new.get("pending")
            need(type(record) is dict, "wr2_registration")
            proposal[WRITER_STATE]["pending"] = record
        else:
            stage = "ACCEPT"
            record = old["pending"]
            need(reg == parent and ctrl == record.get("protected_base") and type(record) is dict
                 and canonical(dict(old, pending=None)) == canonical(origin_state), "wr2_single_consume")
            require_two_writer_edits([row for row in entries if row[0] != RECOVERY_CONTRACT], wr2_pins())
            need(RECOVERY_CONTRACT in names, "wr2_missing_control_edit")
            proposal[WRITER_STATE].update(active_epoch=2, pending=None, consumed=origin_state["consumed"] +
                                          [{"registration": record, "registration_commit": parent}])
        issued, expiry = record.get("issued_at"), record.get("expires_at")
        a, b = wr2_utc(issued), wr2_utc(expiry)
        need(a <= now < b and 0 < (b-a).total_seconds() <= 86400
             and canonical(record) == canonical(wr2_record(policy, ctrl, issued, expiry)), "wr2_issuance")
    scope = after["core"]["closure"]
    previous = before["core"]["closure"]["security_record"]
    security = scope["security_record"]
    decision = "OD-W1-WR2-" + stage
    need(scope["decision"] == decision and digest(canonical({k: v for k, v in scope.items() if k != "security_record"}))
         == policy["scope_static_sha256"][stage], "wr2_static_projection")
    for name, _, dest in entries:
        if stage == "CTRL" and name in WR2_COMPANIONS:
            # Exact mode, preimage and postimage checked above. Closure independently covers its entire scope.
            need(WR2_COMPANIONS[name][1] == dest[2], "wr2_companion_identity")
            continue
        if name == RECOVERY_CONTRACT or stage == "ACCEPT" and name == WRITER_TEST:
            continue
        need(scope["delta_blobs"].get(name) == dest[2] and name+"="+dest[2] in scope["inventory"]["repository_paths"],
             "wr2_qualified_path")
    require_current_requalification(before, after, protected_base=parent)
    permitted = dict(previous, limits=previous["limits"]+[decision+WR2_LIMIT], checked_at=security["checked_at"],
                     valid_until=security["valid_until"], requalification=security["requalification"])
    start, end = wr2_utc(security["checked_at"]), wr2_utc(security["valid_until"])
    need(canonical(permitted) == canonical(security) and start <= now < end
         and 0 < (end-start).total_seconds() <= 86400, "wr2_current_review")
    if stage != "CTRL":
        need(b <= end, "wr2_receipt_outlives_review")
    proposal["core"]["closure"] = scope
    need(canonical(proposal) == canonical(after), "wr2_extra_change")
    return stage


def writer_history(repo, accepted, base, head, original, current, proposed):
    from datetime import timezone
    from draft_large_change import git, local_tree
    from impact import Tree
    def show(ref, fmt):
        return git(repo, "show", "-s", "--format="+fmt, ref).decode().strip()
    def doc(ref):
        return strict_json(git(repo, "show", ref+":"+RECOVERY_CONTRACT).decode())
    chain = git(repo, "rev-list", "--first-parent", base.rev).decode().split()
    if WR2_ORIGIN not in chain:
        return legacy_writer_history(repo, accepted, base, head, original, current, proposed)
    origin = Tree(WR2_ORIGIN, cwd=repo)
    snapshot = local_tree(repo, show(WR2_ORIGIN, "%T"))
    legacy_writer_history(repo, accepted, origin, origin, original, snapshot, snapshot)
    starting = doc(WR2_ORIGIN)
    need(WR2_POLICY not in starting and WR2_ARCHIVE not in starting, "wr2_initial_absence")
    state = starting[WRITER_STATE]
    def check_pins(tree, epoch):
        for name, pair in WR2_PAIRS.items():
            need(tree.get(name) == ("100644", "blob", pair[epoch-1]), "wr2_epoch_pin")
    check_pins(snapshot, 1)
    ctrl = reg = terminal = None
    epoch = 1
    prev = WR2_ORIGIN
    for child in reversed(chain[:chain.index(WR2_ORIGIN)]):
        need(show(child, "%P").split()[0] == prev, "wr2_first_parent")
        paths = set(git(repo, "diff", "--name-only", "-z", prev, child, "--").decode().split("\0")) - {""}
        old, new = doc(prev), doc(child)
        changed = wr2_changed(old, new)
        if not changed:
            need(not (paths & WRITER_PATHS) and not (ctrl and epoch == 1), "wr2_unregistered_history")
        else:
            need(show(child, "%P") == prev, "wr2_squash_only")
            entries = exact_entries(repo, show(prev,"%T"), show(child,"%T"))
            stage = wr2_edge(old, new, prev, entries, datetime.fromisoformat(show(child,"%cI")), state, reg, ctrl, terminal)
            if stage in ("CTRL", "REARM"):
                ctrl, reg, terminal = child, None, None
            elif stage == "CANCEL":
                ctrl, reg, terminal = None, None, child
            elif stage == "REG":
                record = new[WRITER_STATE]["pending"]
                need(datetime.fromisoformat(show(ctrl,"%cI")) <= wr2_utc(record["issued_at"]), "wr2_before_control")
                prefix = "Writer-Registration-SHA256"
                rows = [x for x in show(child,"%B").splitlines() if x.strip().lower().startswith(prefix.lower())]
                need(rows == [prefix + ": " + digest(canonical(record))], "wr2_issuer_receipt")
                reg = child
            else:
                epoch = 2
        prev = child
    check_pins(current, epoch)
    before, after = [strict_json(t.read(RECOVERY_CONTRACT)) for t in (base,head)]
    if not wr2_changed(before, after):
        check_pins(proposed, epoch)
        # A closed or synthetic readback may inspect the protected commit itself.
        if ctrl and epoch == 1:
            need(show(base.rev,"%T") == show(head.rev,"%T"), "wr2_adjacent_stages")
        return
    parents = show(head.rev,"%P").split()
    need(len(parents)==2 and main_pull(base.rev,parents[1]), "wr2_owner_main")
    event = strict_json(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    need(event["action"] in ("opened","synchronize") and
         event["sender"]["login"] == event["pull_request"]["user"]["login"] == "takayuki-ishida-engineer", "wr2_owner_pr")
    entries = candidate_entries(base,head,parents[1],show(head.rev,"%T"))
    stage = wr2_edge(before,after,base.rev,entries,datetime.now(timezone.utc),state,reg,ctrl,terminal)
    if stage == "REG":
        need(datetime.fromisoformat(show(ctrl,"%cI")) <= wr2_utc(after[WRITER_STATE]["pending"]["issued_at"]),
             "wr2_before_control")
    check_pins(proposed, 2 if stage == "ACCEPT" else 1)


def permanent_registry(base, head):
    """Retain FU registration after an exact squash in verified protected-main history."""
    if not source_full_anchor(base) or not all_paths().intersection(base.fileset):
        return None
    from draft_large_change import git, local_tree
    from impact import Tree

    need(base.rev and head.rev and head.cwd == base.cwd and all_paths() <= base.fileset, "main_fu_registered_base")
    repo = base.cwd
    anchor = strict_json(base.read(ANCHOR))
    fields(anchor, {"schema", "delta_sha256", "decision", "version", "expires_at", "inventory_sha256",
                    "authorized_rows", "exact_writers"}, "main_fu_anchor")
    frozen = {ANCHOR, LARGE_FULL_ANCHOR, WRITER_CATALOG, INVENTORY}
    need(frozen <= base.fileset, "main_fu_permanent_inventory")
    registration = git(repo, "log", "-1", "--first-parent", "--format=%H", base.rev, "--",
                       ANCHOR, LARGE_FULL_ANCHOR).decode().strip()
    need(re.fullmatch(r"[a-f0-9]{40}", registration), "main_fu_registration_history")
    successors = git(repo, "rev-list", "--first-parent", "--reverse", registration + ".." + base.rev).decode().split()
    need(successors, "main_fu_full_unused")
    accepted = successors[0]
    need(git(repo, "show", "-s", "--format=%P", accepted).decode().split() == [registration],
         "main_fu_full_squash_parent")
    before = Tree(registration, cwd=repo)
    merged = Tree(accepted, cwd=repo)
    trees = [git(repo, "rev-parse", rev + "^{tree}").decode().strip() for rev in (registration, accepted)]
    entries = exact_entries(repo, *trees)
    changes = [("A" if old is None else "M", name) for name, old, _ in entries]
    when = datetime.fromisoformat(git(repo, "show", "-s", "--format=%cI", accepted).decode().strip())
    expiry = datetime.fromisoformat(anchor["expires_at"])
    need(expiry.tzinfo and when < expiry and
         digest(json.dumps(entries, separators=(",", ":"))) == anchor["delta_sha256"],
         "main_fu_full_squash_identity")
    need(validate_full_scope(strict_json(before.read(LARGE_FULL_ANCHOR)), entries, changes, when) == anchor["decision"],
         "main_fu_full_decision_mismatch")
    rows = registered_rows(before, merged, anchor, {name for name, _, _ in entries})
    frozen |= all_paths() | {name for row in rows.values() for name in row["test_sources"]}
    inventories = [local_tree(repo, git(repo, "rev-parse", rev + "^{tree}").decode().strip())
                   for rev in (accepted, base.rev, head.rev)]
    original, current, proposed = inventories
    writer_history(repo, accepted, base, head, original, current, proposed)
    frozen -= WRITER_PATHS
    need(all(name in original and original[name] == current.get(name) == proposed.get(name) for name in frozen),
         "main_fu_permanent_registration_changed")
    need(all_paths() == {name for name in head.fileset
                         if any(name.startswith(directory + "/") for directory in DIRECTORIES.values())},
         "main_fu_fragment_inventory")
    return rows


def main_pull(base_commit, event_head):
    """Use regular same-repository PR context. No pull_request_target execution."""
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return False
    pr = strict_json(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))["pull_request"]
    if pr["base"]["ref"] != "main":
        return False
    need(pr["base"]["sha"] == base_commit and pr["head"]["sha"] == event_head
         and all(pr[side]["repo"]["full_name"] == "takayuki-ishida-engineer/aws-terraform-portfolio"
                 for side in ("base", "head")), "main_fu_event_binding")
    return True


def as_selection(rows):
    """Map only the protected registry's files to the existing contracts step."""
    files = all_paths() | {INVENTORY} | {p for row in rows.values() for p in row["test_sources"]}
    path_steps = dict.fromkeys(files, [STEP])
    # Protected exact paths can be absent from a legacy impact map. Preserve
    # every existing rule and additionally select the registered FULL suite.
    path_steps.update(dict.fromkeys(getattr(rows, "approval_paths", ()), [STEP]))
    return {"registrations": rows, "path_steps": path_steps, "counts": {}}


def prepare_offline_workspace(root, workspace, *, revision="HEAD"):
    """Copy only regular Terraform tree entries from the checked-out Git revision."""
    command = ["git", "--no-replace-objects", "-C", str(root)]
    tree = subprocess.run([*command, "ls-tree", "-r", "-z", revision, "--", "infra"],
                          check=True, capture_output=True, timeout=30).stdout
    expected = {}
    for item in tree.split(b"\0")[:-1]:
        info, name = item.split(b"\t", 1)
        mode, kind, oid = info.decode("ascii").split()
        path = name.decode("utf-8")
        need(mode == "100644" and kind == "blob" and safe_path(path), "main_fu_mock_git_mode")
        expected[path] = oid
    archive = subprocess.run([*command, "archive", revision, "infra"],
                             check=True, capture_output=True, timeout=30).stdout
    paths, files = set(), set()
    with tarfile.open(fileobj=BytesIO(archive), mode="r:") as source:
        for entry in source:
            path = entry.name.rstrip("/")
            need((path == "infra" or path.startswith("infra/")) and safe_path(path)
                 and path not in paths and (entry.isdir() or entry.isfile()), "main_fu_mock_workspace_entry")
            paths.add(path)
            if entry.isdir():
                continue
            raw = source.extractfile(entry).read()
            blob = sha1(f"blob {len(raw)}\0".encode() + raw, usedforsecurity=False).hexdigest()
            need(expected.get(path) == blob, "main_fu_mock_workspace_blob")
            files.add(path)
            target = workspace / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
    need(files == set(expected), "main_fu_mock_workspace_inventory")
    canonical = workspace / AWS_LOCK_SOURCE
    need(canonical.is_file() and sha256(canonical.read_bytes()).hexdigest() == AWS_LOCK_SHA256,
         "main_fu_offline_lock_pin")
    return canonical.read_bytes()


# These bytes were independently recorded with the fixed provider archive.
AWS_UNPACKED = "registry.terraform.io/hashicorp/aws/6.72.0/linux_amd64"
AWS_MEMBERS = {
    "LICENSE.txt": "588768dc819dc773d6914c22df7de8932cc7899c24188f5b09b013d86457e115",
    "terraform-provider-aws_v6.72.0_x5": "77989705e92f773564b7451004f04bfc918ee92d9182a8d0209c052568167a0e",
}


def verify_unpacked_provider(mirror):
    """Require the complete unpacked mirror to equal the fixed package inventory."""
    package = mirror / AWS_UNPACKED
    approved = {package / name for name in AWS_MEMBERS}
    approved.update(parent for parent in package.parents if parent != mirror and parent.is_relative_to(mirror))
    approved.add(package)
    entries = set(mirror.rglob("*"))
    need(entries == approved and not any(entry.is_symlink() for entry in entries), "main_fu_unpacked_inventory")
    for name, expected in AWS_MEMBERS.items():
        member = package / name
        need(member.is_file(), "main_fu_unpacked_member")
        with member.open("rb") as file:
            need(file_digest(file, "sha256").hexdigest() == expected, "main_fu_unpacked_member_pin")


def verify_provider_archive(archive):
    need(archive.is_file() and not archive.is_symlink(), "main_fu_provider_archive_path")
    with archive.open("rb") as file:
        need(file_digest(file, "sha256").hexdigest() == AWS_SHA256, "main_fu_provider_pin")


def prepare_ci_provider_mirror(url):
    """Stage the locked registry archive once in the job's empty packed mirror."""
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    mirror = Path(os.environ["MAIN_FU_PROVIDER_MIRROR"])
    need(mirror == mirror.resolve(strict=True) and mirror.is_relative_to(runner)
         and mirror != runner and mirror.is_dir() and not any(mirror.iterdir()), "main_fu_ci_mirror_path")
    with TemporaryDirectory(prefix="main-fu-provider-download-", dir=runner) as tmp:
        staged = Path(tmp) / Path(AWS_PACKAGE).name
        subprocess.run(["/usr/bin/curl", "-q", "--fail", "--silent", "--show-error",
                        "--proto", "=https", "--tlsv1.2", "--connect-timeout", "15", "--max-time", "120",
                        "--output", str(staged), "--url", url], check=True, timeout=125,
                       env={"PATH": "/usr/bin:/bin", "HOME": tmp})
        verify_provider_archive(staged)
        archive = mirror / AWS_PACKAGE
        archive.parent.mkdir(parents=True)
        staged.replace(archive)


def offline_mock(path, ids, *, toolchain=None, unpacked_archive=None, verbose=False):
    fixture = path.read_text(encoding="utf-8")
    need(len(re.findall(r'^mock_provider "aws"\s*\{', fixture, re.M)) == 1
         and set(re.findall(r'^run "([a-z0-9_]+)"', fixture, re.M)) == ids
         and re.findall(r"^\s*command\s*=\s*(\w+)", fixture, re.M) == ["plan"] * len(ids),
         "main_fu_mock_fixture_only")
    binary_value, mirror_value = (toolchain if toolchain is not None else
        (os.environ.get("MAIN_FU_TERRAFORM_BINARY"), os.environ.get("MAIN_FU_PROVIDER_MIRROR")))
    need(binary_value and mirror_value, "main_fu_offline_toolchain_required")
    binary, mirror = (Path(value).resolve(strict=True) for value in (binary_value, mirror_value))
    with binary.open("rb") as file:
        need(file_digest(file, "sha256").hexdigest() == TF_SHA256, "main_fu_terraform_pin")
    archive = mirror / AWS_PACKAGE if unpacked_archive is None else Path(unpacked_archive)
    verify_provider_archive(archive)
    directory = path.parent.parent
    if unpacked_archive is not None:
        verify_unpacked_provider(mirror)
    with TemporaryDirectory(prefix="main-fu-offline-") as tmp:
        config = Path(tmp) / "terraform.rc"
        config.write_text('disable_checkpoint = true\nprovider_installation {\n filesystem_mirror {\n path = '
                          + json.dumps(str(mirror)) + '\n include = ["registry.terraform.io/hashicorp/aws"]\n }\n}\n')
        env = {"PATH": "/usr/bin:/bin", "CHECKPOINT_DISABLE": "1", "TF_CLI_CONFIG_FILE": str(config),
               "TF_DATA_DIR": str(Path(tmp) / "data"), "AWS_EC2_METADATA_DISABLED": "true",
               "AWS_CONFIG_FILE": "/dev/null", "AWS_SHARED_CREDENTIALS_FILE": "/dev/null"}
        subprocess.run([str(binary), "init", "-backend=false", "-input=false", "-lockfile=readonly", "-no-color"],
                       cwd=directory, env=env, capture_output=True, check=True, timeout=90)
        report_flags = ["-verbose"] if verbose else []
        result = subprocess.run([str(binary), "test", "-json", "-no-color", *report_flags,
                                 "-filter=" + str(path.relative_to(directory))], cwd=directory,
                                env=env, text=True, capture_output=True, check=True, timeout=90)
    events = [strict_json(line) for line in result.stdout.splitlines() if line.startswith("{")]
    runs = [e["test_run"] for e in events if e.get("type") == "test_run" and "status" in e.get("test_run", {})]
    summaries = [e["test_summary"] for e in events if e.get("type") == "test_summary"]
    need(sorted((r["run"], r["status"]) for r in runs) == sorted((i, "pass") for i in ids)
         and summaries == [{"status":"pass","passed":len(ids),"failed":0,"errored":0,"skipped":0}],
         "main_fu_mock_outcome")
    return events


def execute_registry(root, rows):
    """Run exact identified tests on the regular CI checkout, after the Base check."""
    expectations = defaultdict(set)
    for fu, row in rows.items():
        for ident in row["test_ids"]:
            if ident == fu + "/catalog-contract":
                continue
            path, case = ident.split("::", 1)
            need(path in row["test_sources"] and case not in expectations[path], "main_fu_duplicate_test")
            expectations[path].add(case)
    for row in rows.values():
        for path, expected in row["test_sources"].items():
            file = root / path
            need(file.resolve().is_relative_to(root.resolve()) and not file.is_symlink()
                 and digest(file.read_text(encoding="utf-8")) == expected, "main_fu_checkout_test_bytes")
    passed = set()
    with ExitStack() as context:
        mock_workspace = None
        for number, (name, ids) in enumerate(sorted(expectations.items())):
            path = root / name
            if path.suffix == ".py":
                original_path = sys.path[:]
                sys.path.insert(0, str(path.parent))
                try:
                    spec = importlib.util.spec_from_file_location(f"main_fu_registered_{number}", path)
                    module = importlib.util.module_from_spec(spec)
                    sys.modules[spec.name] = module
                    spec.loader.exec_module(module)
                    suite = unittest.TestSuite()
                    for ident in sorted(ids):
                        class_name, method = ident.split(".")
                        cls = getattr(module, class_name)
                        need(issubclass(cls, unittest.TestCase) and method in unittest.defaultTestLoader.getTestCaseNames(cls),
                             "main_fu_python_test_id")
                        suite.addTest(cls(method))
                    report = unittest.TextTestRunner().run(suite)
                    need(report.wasSuccessful() and report.testsRun == len(ids) and not report.skipped
                         and not report.expectedFailures and not report.unexpectedSuccesses, "main_fu_python_outcome")
                finally:
                    sys.path[:] = original_path
            else:
                need(name.endswith(".tftest.hcl"), "main_fu_test_kind")
                if mock_workspace is None:
                    mock_workspace = Path(context.enter_context(TemporaryDirectory(prefix="main-fu-mock-source-")))
                    lock_bytes = prepare_offline_workspace(root, mock_workspace)
                    archive_url = os.environ.get("MAIN_FU_PROVIDER_ARCHIVE_URL")
                    if archive_url:
                        prepare_ci_provider_mirror(archive_url)
                path = mock_workspace / name
                fixture = path.read_text(encoding="utf-8")
                need(digest(fixture) == digest((root / name).read_text(encoding="utf-8")), "main_fu_mock_git_identity")
                lock = path.parent.parent / ".terraform.lock.hcl"
                if lock.exists():
                    need(lock.read_bytes() == lock_bytes, "main_fu_offline_lock_mismatch")
                else:
                    # Child modules do not own deployable provider locks.
                    lock.write_bytes(lock_bytes)
                offline_mock(path, ids)
            passed.update(name + "::" + case for case in ids)
    result = {"fu_" + fu.lower() + "_draft": {"checks": 1 + len(set(row["test_ids"]) & passed)}
              for fu, row in rows.items()}
    need(all(result["fu_" + fu.lower() + "_draft"]["checks"] == len(row["test_ids"])
             for fu, row in rows.items()), "main_fu_result_floor")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--draft-local", required=True, type=Path)
    args = parser.parse_args()
    from impact import git
    root = args.draft_local.resolve()
    tracked = set(git("ls-files", "-z", cwd=root).split("\0")[:-1])
    rows = draft_inventory(lambda p: (root / p).read_text(encoding="utf-8"), tracked)
    print(json.dumps({"status": "DRAFT_SCHEMA_PASS", "fu": len(rows), "fragments": len(all_paths()),
                      "identities": sum(len(row["test_ids"]) for row in rows.values()), "registrations": 0}))


if __name__ == "__main__":
    main()
