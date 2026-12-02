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


def active_registry(base, head, *, base_ref, event_head, tested_tree, now):
    """Only a protected-base registry activates the main route. A proposed anchor is ignored."""
    need(base_ref == "main" and ANCHOR in base.fileset, "main_fu_not_registered")
    raw_anchor = base.read(ANCHOR)
    need(ANCHOR in head.fileset and head.read(ANCHOR) == raw_anchor, "main_fu_anchor_mutated")
    anchor = strict_json(raw_anchor)
    fields(anchor, {"schema","delta_sha256","decision","version","expires_at","inventory_sha256","authorized_rows"},
           "main_fu_anchor")
    need(anchor["schema"] == "main-fu-registry-v1" and type(anchor["version"]) is int and anchor["version"] >= 1
         and re.fullmatch(r"OD-[A-Z0-9-]+", anchor["decision"])
         and all(isinstance(s, str) and re.fullmatch(r"[a-f0-9]{40}", s) for s in (event_head, tested_tree))
         and isinstance(anchor["delta_sha256"], str) and HEX.fullmatch(anchor["delta_sha256"]), "main_fu_anchor_identity")
    expiry = datetime.fromisoformat(anchor["expires_at"])
    need(expiry.tzinfo and now.tzinfo and now < expiry, "main_fu_anchor_expired")
    need(candidate_delta(base, head, event_head, tested_tree) == anchor["delta_sha256"], "main_fu_delta_pin")
    need(digest(head.read(INVENTORY)) == anchor["inventory_sha256"] and set(anchor["authorized_rows"]) == FUS,
         "main_fu_anchor_inventory")
    draft = draft_inventory(head.read, head.fileset)
    preserve_protected_tests(base, draft)
    for fu, expected in anchor["authorized_rows"].items():
        fields(expected, {"status","gates","fragment_sha256"}, "main_fu_qualified_row")
        need(expected["status"] == "CLOSED_FOR_SCOPE" and set(expected["gates"]) == set(draft[fu]["gates"])
             and expected["fragment_sha256"] == {kind:digest(head.read(path(kind, fu))) for kind in DIRECTORIES},
             "main_fu_qualified_row_identity")
    return draft


def candidate_entries(base, head, event_head, tested_tree):
    """Pin the proposed change independently of the commit containing the anchor."""
    from draft_large_change import git, local_tree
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
    fields(record, {"schema", "decision", "expires_at", "paths", "delta_sha256"}, "main_large_anchor")
    need(record["schema"] == "main-large-full-v1" and isinstance(record["decision"], str)
         and re.fullmatch(r"OD-[A-Z0-9-]+", record["decision"]), "main_large_authority")
    need(isinstance(record["expires_at"], str), "main_large_expiry_format")
    try:
        expiry = datetime.fromisoformat(record["expires_at"])
    except ValueError as exc:
        raise CatalogError("main_large_expiry_format") from exc
    need(expiry.tzinfo and now.tzinfo and now < expiry, "main_large_expired")
    entries = candidate_entries(base, head, event_head, tested_tree)
    expected = [[("A" if old is None else "M"), name] for name, old, _new in entries]
    ordered_changes = [list(change) for change in sorted(changes, key=lambda pair: pair[1])]
    need(len(expected) > 300 and expected == record["paths"] == ordered_changes
         and digest(json.dumps(entries, separators=(",", ":"))) == record["delta_sha256"], "main_large_exact_delta")
    return record["decision"]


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
    return {"registrations": rows, "path_steps": dict.fromkeys(files, [STEP]), "counts": {}}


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
    with archive.open("rb") as file:
        need(file_digest(file, "sha256").hexdigest() == AWS_SHA256, "main_fu_provider_pin")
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
            else:
                need(name.endswith(".tftest.hcl"), "main_fu_test_kind")
                if mock_workspace is None:
                    mock_workspace = Path(context.enter_context(TemporaryDirectory(prefix="main-fu-mock-source-")))
                    lock_bytes = prepare_offline_workspace(root, mock_workspace)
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
