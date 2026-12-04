#!/usr/bin/env python3
"""Synthetic fixtures and formal runner for GUARD-01, plus archived replay modes."""

import argparse
import ast
from contextlib import contextmanager
from datetime import datetime, timedelta
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


SYNTHETIC_STATE = {"lineage": "fixture-lineage", "serial": 1}
# A tail beyond the first MiB detects truncated inspection of the saved plan.
PLAN_BYTES = b"synthetic-saved-plan:" + b"x" * (1024 * 1024) + b":end"
F_GET_SEALS = getattr(fcntl, "F_GET_SEALS", 1034)
F_ADD_SEALS = getattr(fcntl, "F_ADD_SEALS", 1033)
SEALS = 0x000F


def digest(data):
    return hashlib.sha256(data).hexdigest()


def record(path, row):
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, sort_keys=True) + "\n")


def records(path):
    path = Path(path)
    return [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []


def apply_proof(args, plan, state, expected_state):
    if len(args) != 3 or args[1] != "-input=false" or not re.fullmatch(r"/proc/self/fd/[0-9]+", args[2]):
        return {"result": "reject", "reason": "non_fd"}
    fd = int(args[2].rsplit("/", 1)[1])
    try:
        seals = fcntl.fcntl(fd, F_GET_SEALS)
        if seals & SEALS != SEALS:
            return {"result": "reject", "reason": "unsealed_fd"}
        with open(args[2], "rb") as stream:
            data = stream.read()
    except OSError:
        return {"result": "reject", "reason": "unreadable_snapshot"}
    identity = digest(data)
    if data != PLAN_BYTES or len(data) != plan.get("size") or identity != plan.get("sha256"):
        return {"result": "reject", "reason": "changed_plan_bytes"}
    if state is None or state != expected_state:
        return {"result": "reject", "reason": "changed_state"}
    return {"result": "pass", "plan_path": plan["path"], "plan_sha256": identity,
            "plan_bytes": len(data), "seals": seals, "state": state}


def fixture_hook():
    """Observe unmodified subprocess argv before delegating or exiting."""
    argv = sys.argv[1:]
    args = [a for a in argv if not a.startswith("-chdir=")]
    command = args[0]
    worktree = Path(os.environ["FAKE_WORKTREE"])
    scratch = Path(os.environ["FAKE_FIXTURE_DIR"])
    evidence = os.environ["FAKE_G2_EVIDENCE"]
    row = {"workspace": scratch.name, "argv": argv, "command": command}
    if args == ["state", "pull"]:
        value = json.loads(os.environ["FAKE_STATE_JSON"])
        (scratch / "last-state.json").write_text(json.dumps(value))
        record(evidence, row | {"state": value, "result": "pass"})
        print(json.dumps(value))
        return 0

    if command == "init":
        configs = [a.split("=", 1)[1] for a in args if a.startswith("-backend-config=")]
        if configs:
            root = Path(next(a.split("=", 1)[1] for a in argv if a.startswith("-chdir=")))
            config = {}
            for line in (root / configs[0]).read_text().splitlines():
                line = line.strip()
                if line and not line.startswith(("#", "//")):
                    key, value = line.split("=", 1)
                    config[key.strip()] = json.loads(value.strip())
            destination = root / ".terraform/terraform.tfstate"
            destination.parent.mkdir(exist_ok=True)
            destination.write_text(json.dumps({"backend": {"type": "s3", "config": config}}))
        return None

    if command == "plan":
        output = Path(next(a.split("=", 1)[1] for a in args if a.startswith("-out=")))
        runtime = Path(os.environ["FAKE_PLAN_RUNTIME"])
        if (not output.is_absolute() or output.is_relative_to(worktree)
                or output.parent.parent != runtime or not output.parent.is_dir()
                or output.parent.stat().st_mode & 0o777 != 0o700
                or output.exists() or output.is_symlink()):
            record(evidence, row | {"result": "reject", "reason": "unsafe_private_plan"})
            return 97
        with output.open("xb") as stream:
            stream.write(PLAN_BYTES)
        plan = {"path": str(output), "size": len(PLAN_BYTES), "sha256": digest(PLAN_BYTES)}
        (scratch / "plan.json").write_text(json.dumps(plan))
        record(evidence, row | {"result": "pass", "plan": plan})
    elif command == "apply":
        plan_path = scratch / "plan.json"
        state_path = scratch / "last-state.json"
        plan = json.loads(plan_path.read_bytes()) if plan_path.is_file() else {}
        state = json.loads(state_path.read_bytes()) if state_path.is_file() else None
        proof = apply_proof(args, plan, state, json.loads(os.environ["FAKE_APPROVED_STATE"]))
        record(evidence, row | proof)
        if proof["result"] != "pass":
            return 97
    else:
        return None

    # Keep the original log raw. Only the assertion view will project legacy argv.
    record(os.environ["FAKE_LOG"], ["terraform", *argv])
    return int(os.environ.get("FAKE_TF_EXIT_" + command.upper(), "0"))


def load_original(candidate, fixture):
    # Import only the reviewed production modules and the unmodified test file.
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(candidate), str(fixture.parent)]
    for name in ("handoff", "run"):
        spec = importlib.util.spec_from_file_location(name, candidate / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    spec = importlib.util.spec_from_file_location("guard_original_fixture", fixture)
    original = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = original
    spec.loader.exec_module(original)
    return original


@contextmanager
def fixtures(original, temp, evidence):
    original_init = original.Workspace.__init__
    original_calls = original.Workspace.calls

    def initialize(workspace, *args, **kwargs):
        original_init(workspace, *args, **kwargs)
        folder = Path(workspace.temporary.name)
        runtime = original.run.private_plan_runtime(workspace.root)
        workspace.env.update(
            FAKE_STATE_JSON=json.dumps(SYNTHETIC_STATE),
            FAKE_APPROVED_STATE=json.dumps(SYNTHETIC_STATE),
            FAKE_WORKTREE=str(workspace.root.parents[4]),
            FAKE_FIXTURE_DIR=str(folder),
            FAKE_PLAN_RUNTIME=str(runtime),
            FAKE_G2_EVIDENCE=str(evidence),
        )
        # Only the fixture executable is extended, with the original fallback.
        body = original.FAKE_TERRAFORM.split("\n", 1)[1]
        hook = (
            "#!/usr/bin/env python3\n"
            "import runpy,sys\n"
            f"code = runpy.run_path({str(Path(__file__).resolve())!r})\n"
            "rc = code['fixture_hook']()\n"
            "if rc is not None:\n"
            "    sys.exit(rc)\n"
        )
        Path(workspace.terraform).write_text(hook + body)

    def assertion_view(workspace):
        path = Path(workspace.temporary.name)
        plan = path / "plan.json"
        trace = records(evidence)
        view = []
        for raw in original_calls(workspace):
            args = [a for a in raw[1:] if not a.startswith("-chdir=")]
            if raw[0] != "terraform" or not args or args[0] != "apply":
                view.append(raw)
                continue
            proof = next((r for r in reversed(trace) if r["workspace"] == path.name and r["argv"] == raw[1:]
                          and r["command"] == "apply"), None)
            expected = json.loads(plan.read_bytes()) if plan.is_file() else {}
            if (not proof or proof["result"] != "pass" or proof["plan_path"] != expected.get("path")
                    or proof["plan_sha256"] != expected.get("sha256") or proof["plan_bytes"] != len(PLAN_BYTES)
                    or proof["seals"] & SEALS != SEALS or proof["state"] != SYNTHETIC_STATE):
                raise AssertionError("legacy argv projection requires the exact validated child trace")
            view.append([*raw[:-1], original.run.PLAN_FILE])
        return view

    with (patch.object(original.Workspace, "__init__", initialize),
          patch.object(original.Workspace, "calls", assertion_view),
          patch.object(original.run, "PLAN_RUNTIME_PARENT", temp)):
        yield


# SHA-256 of the sorted historical Class.test roster, one ID per line.
HISTORICAL_ROSTER_SHA256 = "8154d9986788fe213e880bfbdf62c28c52e2a4ac64dd91707712cad94f02c9bf"
ADDITIONS = {
    "HandoffTests.test_handoff_parser_preserves_legacy_bytes_and_refuses_partial_writes",
    "PreflightTests.test_offline_console_refuses_initialized_backend_before_any_process",
}


def run_formal(original):
    suite = unittest.defaultTestLoader.loadTestsFromModule(original)
    names = [type(case).__name__ + "." + case._testMethodName for group in suite for case in group]
    historical = sorted(set(names) - ADDITIONS)
    if (len(names) != 61 or len(set(names)) != 61 or not ADDITIONS <= set(names)
            or len(historical) != 59 or digest(("\n".join(historical) + "\n").encode())
            != HISTORICAL_ROSTER_SHA256):
        raise SystemExit("GUARD-01 historical and additive test IDs required")
    with TemporaryDirectory(prefix="guard-04-") as folder:
        directory = Path(folder)
        evidence = directory / "fixture-argv.jsonl"
        with fixtures(original, directory, evidence):
            result = unittest.TextTestRunner(verbosity=2).run(suite)
            if (result.testsRun != 61 or result.skipped or result.expectedFailures
                    or result.unexpectedSuccesses or not result.wasSuccessful()):
                raise SystemExit("GUARD-01 test contract failed")
            negatives(original, evidence)
    print("GUARD-01: 59 historical + 2 additions + 6 dispatch negatives passed.")


def execute_original_main(original, fixture):
    """Execute the original count guards, after fixtures are installed."""
    source = ast.parse(fixture.read_bytes(), filename=str(fixture))
    main_blocks = [node for node in source.body if isinstance(node, ast.If)
                   and ast.unparse(node.test) == "__name__ == '__main__'"]
    if len(main_blocks) != 2 or not any(isinstance(n, ast.Constant) and n.value == 59
                                       for n in ast.walk(main_blocks[0])):
        raise SystemExit("original __main__ count guards changed")
    test_code = compile(ast.Module(body=main_blocks, type_ignores=[]), str(fixture), "exec")
    with (patch.dict(sys.modules, {"__main__": original}), patch.object(original, "__name__", "__main__")):
        try:
            exec(test_code, original.__dict__)
        except SystemExit as error:
            if error.code != 0:
                raise
            return
    raise SystemExit("original count guard did not exit")


def execute_fixed_base(original, fixture, roster):
    """Run all immutable Base assertions and record the frozen guard mismatch."""
    suite = unittest.defaultTestLoader.loadTestsFromModule(original)
    names = sorted(type(case).__name__ + "." + case._testMethodName for group in suite for case in group)
    historical = set(roster["historical_roster"])
    if (names != roster["current_roster"] or len(names) != 61 or len(historical) != roster["original_count_guard"]
            or roster["original_count_guard"] != 59 or set(names) - historical != set(roster["current_additions"])):
        raise SystemExit("fixed Base test roster changed")
    try:
        execute_original_main(original, fixture)
    except SystemExit as error:
        if str(error) != "GUARD-01 test count must be the fixed 55+4=59":
            raise
        print("Original count guard retained: 59 required, 61 declared; guard refused the original entry point.", flush=True)
    else:
        raise SystemExit("expected guard refusal was not detected")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if (result.testsRun != len(names) or result.skipped or result.expectedFailures
            or result.unexpectedSuccesses or not result.wasSuccessful()):
        raise SystemExit(1)


def negatives(original, evidence):
    class RejectUnverifiedPlan(unittest.TestCase):
        def direct_apply(self, kind, reason):
            workspace = original.Workspace()
            self.addCleanup(workspace.close)
            runtime = Path(workspace.env["FAKE_PLAN_RUNTIME"])
            with original.run.private_plan(runtime, "negative") as path:
                os.chmod(path.parent, 0o700)
                commands = [workspace.terraform, "-chdir=" + str(workspace.root)]
                result = subprocess.run([*commands, "plan", "-out=" + str(path)], env=workspace.env, check=False)
                self.assertEqual(result.returncode, 0)
                subprocess.run([*commands, "state", "pull"], env=workspace.env, check=True, capture_output=True)
                fd = os.memfd_create("synthetic-guard-negative", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
                self.addCleanup(os.close, fd)
                with os.fdopen(os.dup(fd), "wb") as snapshot:
                    snapshot.write(PLAN_BYTES[:-1] + b"!" if kind == "changed" else PLAN_BYTES)
                if kind != "unsealed":
                    fcntl.fcntl(fd, F_ADD_SEALS, SEALS)
                argument = str(path) if kind == "path" else f"/proc/self/fd/{fd}"
                result = subprocess.run([*commands, "apply", "-input=false", argument], env=workspace.env,
                                        pass_fds=(fd,), check=False)
                self.assertEqual(result.returncode, 97)
                proof = records(evidence)[-1]
                self.assertEqual((proof["command"], proof["result"], proof["reason"]), ("apply", "reject", reason))
                self.assertEqual(proof["argv"][-1], argument)

        def test_non_fd(self):
            self.direct_apply("path", "non_fd")

        def test_unsealed_fd(self):
            self.direct_apply("unsealed", "unsealed_fd")

        def test_changed_fd_tail(self):
            self.direct_apply("changed", "changed_plan_bytes")

        def attempt(self, expected, *, change_plan=False, change_state=False, expire_approval=False):
            workspace = original.Workspace()
            self.addCleanup(workspace.close)
            if change_state:
                workspace.env["FAKE_STATE_JSON"] = json.dumps(SYNTHETIC_STATE | {"serial": 2})
            authorize = original.run.authorize_saved_plan

            def after_authorization(*args, **kwargs):
                result = authorize(*args, **kwargs)
                if change_plan:
                    args[3].write_bytes(PLAN_BYTES[:-1] + b"!")
                if expire_approval:
                    deadline = result["approval_expires_at"]
                    clock = patch.object(original.run, "datetime", wraps=datetime)
                    clock.start().now.return_value = deadline + timedelta(seconds=1)
                    self.addCleanup(clock.stop)
                return result

            with (patch.object(original.run, "authorize_saved_plan", side_effect=after_authorization),
                  self.assertRaisesRegex(original.preflight.Rejected, "^" + expected + "$")):
                self.guarded_attempt(workspace)
            events = [row for row in records(evidence) if row.get("workspace") == Path(workspace.temporary.name).name]
            self.assertFalse(any(row["command"] == "apply" for row in events))
            self.assertTrue(any(row["command"] == "plan" for row in events))
            if change_state:
                self.assertEqual(events[-1]["state"]["serial"], 2)
            record(evidence, {"event": "production_guard", "reason": expected, "apply_dispatches": 0})

        def guarded_attempt(self, workspace):
            original.guard_regression_run(
                original.run.run, "platform", "apply", workspace.terraform, workspace.aws,
                services=workspace.services, env=workspace.env, confirm=lambda _: "platform", out=lambda _: None,
                _guard_require_binding=False,
            )

        def test_plan_changed_after_approval(self):
            self.attempt("saved_plan_changed_after_approval", change_plan=True)

        def test_approval_expires_before_dispatch(self):
            self.attempt("approval_expired_before_dispatch", expire_approval=True)

        def test_state_changed_before_dispatch(self):
            self.attempt("state_changed_before_dispatch", change_state=True)

    original.guard_install_environment_fixture(RejectUnverifiedPlan)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RejectUnverifiedPlan)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.testsRun != 6 or result.skipped or result.expectedFailures or not result.wasSuccessful():
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    directory = Path(__file__).resolve().parent
    parser.add_argument("--fixture", type=Path, default=directory / "test_local_workflow.py")
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--roster", type=Path, help="independently pinned fixed-Base test names")
    parser.add_argument("suite", choices=("legacy", "fixed-base", "negative"))
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    with evidence.open("x", encoding="utf-8"):
        pass
    fixture = args.fixture.resolve()
    roster = None
    if args.suite == "fixed-base":
        if args.roster is None:
            parser.error("--roster is required for fixed-base")
        roster = json.loads(args.roster.read_bytes())
        if digest(fixture.read_bytes()) != roster["fixed_baseline_sha256"]:
            raise SystemExit("fixed Base fixture digest changed")
    original = load_original(directory, fixture)
    with TemporaryDirectory(prefix="guard-04-") as folder, fixtures(original, Path(folder), evidence):
        if args.suite == "legacy":
            execute_original_main(original, fixture)
        elif args.suite == "fixed-base":
            execute_fixed_base(original, fixture, roster)
        else:
            negatives(original, evidence)


if __name__ == "__main__":
    main()
