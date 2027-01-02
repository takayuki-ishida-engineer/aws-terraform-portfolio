#!/usr/bin/env python3
"""Offline unit, negative and mutation tests for the CI policy tooling (Owner decision 2026-11-23).

Covers the PR Safety impact map (impact.py), the generated PR Safety workflow
(pr_safety_workflow.py), the Full CI trigger guard (full_ci_trigger.py), the
post-merge tree check (merge_check.py) and the always-on safety checks
(safety_checks.py). A mutant counts as detected only when a contract assertion
fails; a crash is a test failure. No network, AWS or Kubernetes access.
"""
import copy
from functools import lru_cache
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import expected_counts  # noqa: E402
import full_ci_trigger  # noqa: E402
import impact  # noqa: E402
import merge_check  # noqa: E402
import pr_safety_workflow  # noqa: E402
import safety_checks  # noqa: E402
import runtime_test_runner as runner  # noqa: E402
import contextlib
import io
import signal
import time

RUNNER = "runtime_test_runner.py"


class RunnerCoreTests(unittest.TestCase):
    def test_complete_inventory(self):
        tasks = [("x", lambda: 1), ("y", lambda: 2)]
        self.assertEqual(runner.run_tasks(tasks, 1), {"x": 1, "y": 2})

    def test_parallel_equivalence(self):
        self.assertGreaterEqual(runner.available_cpus(), 1)
        tasks = [(str(i), lambda n=i: n*n) for i in range(8)]
        expected = runner.run_tasks(tasks, 1)
        self.assertEqual(runner.run_tasks(tasks, min(4, runner.available_workers())), expected)

    def test_worker_environment_and_state(self):
        parent_home = os.environ.get("HOME")
        parent_tmp = tempfile.tempdir
        shared = []
        def task():
            shared.append(1)
            return {"pid": os.getpid(), "home": str(Path.home()), "tmp": tempfile.gettempdir(),
                    "size": len(shared), "kubeconfig": os.environ["KUBECONFIG"]}
        results = runner.run_tasks([(str(i), task) for i in range(3)], min(2, runner.available_workers()))
        self.assertEqual(len({x["pid"] for x in results.values()}), 3)
        self.assertEqual(len({x["home"] for x in results.values()}), 3)
        self.assertEqual(len({x["tmp"] for x in results.values()}), 3)
        self.assertTrue(all(x["size"] == 1 and x["kubeconfig"] == "/dev/null" for x in results.values()))
        self.assertTrue(all(not Path(x["home"]).exists() for x in results.values()))
        self.assertEqual(shared, [])
        self.assertEqual(os.environ.get("HOME"), parent_home)
        self.assertEqual(tempfile.tempdir, parent_tmp)

    def test_duplicate_task(self):
        with self.assertRaisesRegex(runner.RunnerError, "duplicate_task_id"):
            runner.run_tasks([("a", lambda: None), ("a", lambda: None)], 1)

    def test_duplicate_result(self):
        with self.assertRaisesRegex(runner.RunnerError, "duplicate_result_id"):
            runner.check_results(["a", "b"], [{"id": "a", "value": 1}, {"id": "a", "value": 2}])

    def test_missing_and_unknown_result(self):
        for results in ([], [{"id": "b", "value": True}]):
            with self.assertRaisesRegex(runner.RunnerError, "result_inventory_mismatch"):
                runner.check_results(["a"], results)

    def test_invalid_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for value in ('{', '{"id":"a","id":"a","value":1}', '{"id":"b","value":1}',
                          '{"id":"a","value":NaN}', '{"id":"a","value":1,"extra":0}'):
                (root / "result").write_text(value)
                with self.assertRaises(runner.RunnerError):
                    runner.read_result(root, "a")

    def test_no_result(self):
        with self.assertRaisesRegex(runner.RunnerError, "missing_or_unsafe_result"):
            runner.run_tasks([("empty", lambda: os._exit(0))], 1)

    def test_crash_is_not_detection(self):
        def crash():
            raise AssertionError("not a runner success")
        with self.assertRaisesRegex(runner.RunnerError, "child_nonzero_exit"):
            runner.run_tasks([("crash", crash)], 1)

    def test_nonzero_after_result(self):
        def bad_child(name, fn, directory):
            os.setsid()
            (directory / "result").write_text(json.dumps({"id": name, "value": True}))
            os._exit(7)
        with mock.patch.object(runner, "child_entry", bad_child):
            with self.assertRaisesRegex(runner.RunnerError, "child_nonzero_exit"):
                runner.run_tasks([("bad", lambda: None)], 1)

    def test_timeout_reaps_child(self):
        with self.assertRaisesRegex(runner.RunnerError, "task_timeout"):
            runner.run_tasks([("slow", lambda: time.sleep(10))], 1, task_timeout=0.1)
        self.assertEqual(runner.run_tasks([("next", lambda: True)], 1), {"next": True})

    def test_residual_child_process_group(self):
        def leaked():
            if os.fork() == 0:
                time.sleep(1)
                os._exit(0)
            return True
        with self.assertRaisesRegex(runner.RunnerError, "residual_process_group|unexpected_adopted_child"):
            runner.run_tasks([("leaked", leaked)], 1)
        self.assertFalse(runner.direct_children())

    def test_escaped_child_is_reclaimed(self):
        def escaped():
            if os.fork() == 0:
                os.setsid()
                time.sleep(1)
                os._exit(0)
            # Let the descendant enter its new session before returning.
            time.sleep(0.05)
            return True
        with self.assertRaisesRegex(runner.RunnerError, "unexpected_adopted_child|residual_process_group"):
            runner.run_tasks([("escaped", escaped)], 1)
        self.assertFalse(runner.direct_children())

    def test_deadline(self):
        with self.assertRaisesRegex(runner.RunnerError, "global_deadline"):
            runner.run_tasks([("late", lambda: True)], 1, deadline=time.monotonic()-1)

    def test_worker_limit(self):
        with self.assertRaisesRegex(runner.RunnerError, "worker_limit"):
            runner.run_tasks([("x", lambda: True)], 5)

    def test_open_descriptor_rejected(self):
        with tempfile.TemporaryFile():
            with self.assertRaisesRegex(runner.RunnerError, "unexpected_parent_descriptor"):
                runner.run_tasks([("x", lambda: True)], 1)

    def test_python_thread_rejected(self):
        with mock.patch.object(runner.threading, "active_count", return_value=2):
            with self.assertRaisesRegex(runner.RunnerError, "parent_not_single_threaded"):
                runner.run_tasks([("x", lambda: True)], 1)


def runner_rejects(module, code, callback):
    """A missing or wrong guard fails; unrelated exceptions do not count as detection."""
    try:
        callback()
    except module.RunnerError as exc:
        assert code in str(exc), (code, str(exc))
        return
    raise AssertionError("runner did not refuse " + code)


def probe_runner_duplicate_task(module):
    runner_rejects(module, "duplicate_task_id", lambda: module.checked_inventory([
        ("a", lambda: None), ("a", lambda: None)]))


def probe_runner_duplicate_result(module):
    runner_rejects(module, "duplicate_result_id", lambda: module.check_results(
        ["a"], [{"id": "a", "value": 1}, {"id": "a", "value": 2}]))


def probe_runner_missing_result(module):
    runner_rejects(module, "result_inventory_mismatch", lambda: module.check_results(
        ["a"], [{"id": "b", "value": 1}]))


def probe_runner_exit(module):
    runner_rejects(module, "child_nonzero_exit", lambda: module.validate_exit(100, (100, set(), 7 << 8)))


def probe_runner_residual(module):
    runner_rejects(module, "residual_process_group", lambda: module.validate_exit(100, (100, {101}, 0)))


def probe_runner_group(module):
    runner_rejects(module, "child_group_not_established", lambda: module.validate_exit(100, (99, set(), 0)))


def probe_runner_worker_limit(module):
    with mock.patch.object(module, "available_workers", return_value=1):
        runner_rejects(module, "worker_limit", lambda: module.run_tasks([], 2))


def probe_runner_deadline(module):
    runner_rejects(module, "global_deadline", lambda: module.run_tasks([], 1, deadline=time.monotonic() - 1))


def probe_runner_verdict(module):
    runner_rejects(module, "mutation_not_detected", lambda: module.verify_mutation_result(
        "x", {"verdict": "crashed", "inline_baseline": True}, True))


def probe_runner_inline_baseline(module):
    runner_rejects(module, "mutation_baseline_mismatch", lambda: module.verify_mutation_result(
        "x", {"verdict": "detected", "inline_baseline": False}, True))


def runner_passed_value(test_id, witnesses=()):
    return {"result": {"testsRun": 1, "started": [test_id], "stopped": [test_id],
                       "successes": [test_id], "successful": True, "failures": [], "errors": [],
                       "skips": [], "expectedFailures": [], "unexpectedSuccesses": [], "subtestFailures": []},
            "baselines": sorted(witnesses)}


def probe_runner_test_failure(module):
    value = runner_passed_value("x")
    value["result"]["failures"] = ["x"]
    runner_rejects(module, "test_not_passed", lambda: module.verify_case_result("x", value, []))


def probe_runner_witness(module):
    runner_rejects(module, "baseline_witness_mismatch", lambda: module.verify_case_result(
        "x", runner_passed_value("x"), ["scenario_x"]))


def probe_runner_baseline_map(module):
    def scenario_x(case, mods):
        pass
    fake = types.SimpleNamespace(__name__="fake")
    runner_rejects(module, "baseline_inventory_mismatch", lambda: module.baseline_map(
        fake, "", [("x", scenario_x)], set(), set()))


def probe_runner_cache(module):
    cache = {"synthetic": [1]}
    fingerprint = module.cache_fingerprint(cache)
    runner_rejects(module, "cache_changed_after_task", lambda: module.guarded_call(
        lambda: cache["synthetic"].append(2), cache, fingerprint))


def probe_runner_equivalence(module):
    runner_rejects(module, "serial_parallel_evidence_mismatch", lambda: module.compare_evidence(
        [{"id": "x", "verdict": "detected"}], [{"id": "x", "verdict": "undetected"}]))


def probe_runner_diagnostic(module):
    output = io.StringIO()
    with contextlib.redirect_stderr(output):
        runner_rejects(module, "diagnostic_shape", lambda: module.emit_diagnostic(
            "task", {"kind": "test_failure", "exception": "AssertionError", "frames": [], "raw": "synthetic-private"}))
    assert not output.getvalue(), "unvalidated diagnostic emitted"


def probe_runner_explicit_counts(module):
    # Workflow-provided reviewed counts must not be overwritten by an internal load.
    # Use actual suite evidence validation, with synthetic reduced inventories.
    fake_counts = types.ModuleType("expected_counts")
    fake_counts.load = lambda suite: {"tests": 1, "mutations": 4 if "receipt" in suite else 1}
    receipt = {"suite": "test_k8s_runtime_receipt", "tests": ["receipt.Test.test_case"], "testsRun": 1,
               "status": "passed", "baseline_witnesses": [],
               "mutation_definitions": [[group, "x"] for group in ("runtime", "secret", "foundation", "engine")],
               "parallel_mutations": {"x": {"verdict": "detected", "inline_baseline": False}}}
    apply = {"suite": "test_k8s_runtime_apply", "tests": ["apply.Test.test_case"], "testsRun": 1,
             "status": "passed", "baseline_witnesses": [], "mutation_definitions": [["apply", "x"]],
             "parallel_mutations": {"x": {"verdict": "detected", "inline_baseline": False}}}
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "evidence.jsonl"
        path.write_text("\n".join(json.dumps(item) for item in ({"runtime_runner": "candidate"}, receipt, apply)))
        with mock.patch.dict(sys.modules, {"expected_counts": fake_counts}), \
                mock.patch.object(module, "DESTROY_BASELINES", ""), mock.patch.object(module, "APPLY_BASELINES", ""), \
                mock.patch.object(module, "DESTROY_INLINE", {}), mock.patch.object(module, "APPLY_INLINE", {}):
            assert module.read_evidence(path, receipt_expected={"tests": 1, "mutations": 4},
                                        apply_expected={"tests": 1, "mutations": 1}) == [receipt, apply]
            runner_rejects(module, "evidence_not_passed", lambda: module.read_evidence(
                path, receipt_expected={"tests": 2, "mutations": 4}, apply_expected={"tests": 1, "mutations": 1}))
            runner_rejects(module, "evidence_definition_inventory", lambda: module.read_evidence(
                path, receipt_expected={"tests": 1, "mutations": 4}, apply_expected={"tests": 1, "mutations": 2}))
            # Two jobs share the suites: each accepts its own complete suite and no other log.
            expected = {"receipt_expected": {"tests": 1, "mutations": 4}, "apply_expected": {"tests": 1, "mutations": 1}}
            for name in ("receipt", "apply"):
                runner_rejects(module, "evidence_record_count",
                               lambda name=name: module.read_evidence(path, suites=(name,), **expected))
            runner_rejects(module, "evidence_suites", lambda: module.read_evidence(path, suites=(), **expected))
            for name, item, other in (("receipt", receipt, "apply"), ("apply", apply, "receipt")):
                path.write_text("\n".join(json.dumps(row) for row in ({"runtime_runner": "candidate"}, item)))
                assert module.read_evidence(path, suites=(name,), **expected) == [item]
                runner_rejects(module, "evidence_record_count", lambda: module.read_evidence(path, **expected))
                runner_rejects(module, "evidence_suite_shape",
                               lambda other=other: module.read_evidence(path, suites=(other,), **expected))


@contextlib.contextmanager
def inherited_descriptor(start=142):
    """A synthetic inheritable (not close-on-exec) descriptor, as a CI host can leak."""
    source = os.open(os.devnull, os.O_RDONLY)
    number = start
    try:
        while True:
            try:
                os.fstat(number)
            except OSError:
                break
            number += 1
        os.dup2(source, number, inheritable=True)
    finally:
        os.close(source)
    try:
        yield number
    finally:
        os.close(number)


def descriptor_probe(number):
    return "import os, sys; sys.exit(3 if os.path.exists('/proc/self/fd/%d') else 0)" % number


def probe_runner_clean_descriptors(module):
    with inherited_descriptor() as number:
        argv = [sys.executable, "-c", descriptor_probe(number)]
        assert subprocess.run(argv, close_fds=False, check=False).returncode == 3, "synthetic descriptor not inherited"
        assert module.clean_exec(argv) == 0, "an inherited descriptor reached the clean child"


def probe_runner_exit_status(module):
    assert module.exit_status(7) == 7 and module.exit_status(0) == 0, "child exit status not propagated"


def probe_runner_relaunch(module):
    calls = []
    def clean_exec(argv):
        calls.append(argv)
        return 0
    def coordinate(args):
        raise AssertionError("coordinator started without the clean descriptor boundary")
    with mock.patch.object(module, "clean_exec", clean_exec), mock.patch.object(module, "coordinate", coordinate):
        assert module.main(["--workers", "1"]) == module.main(["--workers", "auto", "--suite", "apply"]) == 0
    assert calls == [[sys.executable, str(Path(module.__file__).resolve()), "--workers", workers, "--suite", suite, "--clean-child"]
                     for workers, suite in (("1", "all"), ("auto", "apply"))], calls


def exit_status_in_child(module, returncode, block=()):
    """Apply module.exit_status in a forked child (it may terminate the caller)."""
    pid = os.fork()
    if pid == 0:
        try:
            if block:
                signal.pthread_sigmask(signal.SIG_BLOCK, set(block))
            code = module.exit_status(returncode)
            os._exit(code & 0xFF if code else 0)
        except BaseException:  # noqa: BLE001 - any error is a distinct status
            os._exit(70)
        finally:
            os._exit(71)
    _, status = os.waitpid(pid, 0)
    return status


def probe_runner_kill_status(module):
    status = exit_status_in_child(module, -signal.SIGKILL)
    assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGKILL, "SIGKILL not propagated: %d" % status


def probe_runner_blocked_signal_status(module):
    status = exit_status_in_child(module, -signal.SIGTERM, block={signal.SIGTERM})
    assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGTERM, "blocked SIGTERM not propagated: %d" % status


def probe_runner_signal_fallback(module):
    # A signal whose default action is to ignore cannot end the launcher: still nonzero.
    status = exit_status_in_child(module, -signal.SIGURG)
    assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 128 + signal.SIGURG, "fallback status: %d" % status


SIGNAL_CHILD = """import os, signal, sys, time
signal.signal(signal.SIGTERM, lambda *_: os._exit(42))
time.sleep(0.2)
os.kill(os.getppid(), signal.SIGTERM)
time.sleep(3)
sys.exit(3)
"""


def probe_runner_signal_forwarding(module):
    assert module.clean_exec([sys.executable, "-c", SIGNAL_CHILD]) == 42, "stop signal not forwarded to the child"


RUNNER_PROBES = (probe_runner_duplicate_task, probe_runner_duplicate_result, probe_runner_missing_result,
                 probe_runner_exit, probe_runner_residual, probe_runner_group, probe_runner_worker_limit,
                 probe_runner_deadline, probe_runner_verdict, probe_runner_inline_baseline,
                 probe_runner_test_failure, probe_runner_witness, probe_runner_baseline_map,
                 probe_runner_cache, probe_runner_equivalence, probe_runner_diagnostic, probe_runner_explicit_counts,
                 probe_runner_clean_descriptors, probe_runner_exit_status, probe_runner_relaunch,
                 probe_runner_signal_forwarding, probe_runner_kill_status, probe_runner_blocked_signal_status,
                 probe_runner_signal_fallback)


class RuntimeIntegrationTests(unittest.TestCase):
    def test_runner_probes_on_unmodified_code(self):
        for probe in RUNNER_PROBES:
            probe(runner)

    def test_memory_admission(self):
        with mock.patch.object(runner, "available_memory", return_value=1024 * 1024 * 1024), \
                mock.patch.object(runner, "available_cpus", return_value=4):
            self.assertEqual(runner.available_workers(), 1)
        with mock.patch.object(runner, "available_memory", return_value=1):
            self.assertEqual(runner.available_workers(), 0)

    def test_signal_reclaims_children(self):
        def interrupt():
            os.kill(os.getppid(), signal.SIGTERM)
            time.sleep(2)
        with self.assertRaisesRegex(runner.RunnerError, "interrupted"):
            runner.run_tasks([("interrupt", interrupt)], 1)
        self.assertFalse(runner.direct_children())

    def test_rejects_invalid_result_types(self):
        value = runner_passed_value("x")
        value["result"]["testsRun"] = True
        with self.assertRaisesRegex(runner.RunnerError, "test_not_passed"):
            runner.verify_case_result("x", value, [])

    def test_actual_unittest_lifecycle(self):
        events = []
        def setup(case):
            events.append("setup")
            case.addCleanup(events.append, "cleanup")
        def body(case):
            with case.subTest(sample=1):
                case.assertEqual(1, 1)
            events.append("body")
        def teardown(case):
            events.append("teardown")
        cls = type("Lifecycle", (unittest.TestCase,), {"setUp": setup, "test_body": body, "tearDown": teardown})
        case = cls("test_body")
        value = runner.execute_case(case)
        runner.verify_case_result(case.id(), value, [])
        self.assertEqual(events, ["setup", "body", "teardown", "cleanup"])

    def test_subtest_failure_not_success(self):
        def body(case):
            with case.subTest(sample=1):
                case.fail("synthetic failure")
        cls = type("SubtestFailure", (unittest.TestCase,), {"test_body": body})
        case = cls("test_body")
        value = runner.execute_case(case)
        result = runner.ObservedResult()
        runner.record_result(result, value)
        self.assertFalse(result.wasSuccessful())
        self.assertEqual(result.testsRun, 1)
        self.assertEqual(result.subtest_failures, [case.id()])
        with self.assertRaisesRegex(runner.RunnerError, "test_not_passed"):
            runner.verify_case_result(case.id(), value, [])

    def test_baseline_failure_and_missing_witness(self):
        fake = types.SimpleNamespace(real_mods=lambda: types.SimpleNamespace(normal=True))
        def scenario_x(case, mods):
            case.fail("synthetic baseline failure")
        fake.scenario_x = scenario_x
        def body(case):
            fake.scenario_x(case, fake.real_mods())
        cls = type("BaselineFailure", (unittest.TestCase,), {"test_body": body})
        case = cls("test_body")
        value = runner.execute_case(case, fake, ["scenario_x"])
        self.assertEqual(value["baselines"], [])
        with self.assertRaisesRegex(runner.RunnerError, "test_not_passed"):
            runner.verify_case_result(case.id(), value, ["scenario_x"])
        with self.assertRaisesRegex(runner.RunnerError, "mutation_baseline_unproven"):
            runner.mutation_dispatch(case, [("x", scenario_x)], lambda *_: None, 1, time.monotonic() + 10,
                                     fake, {"scenario_x": case.id()}, set(), set())

    def test_assembly_errors_never_detected(self):
        def crash(error):
            raise error
        for error in (ImportError("synthetic import failure"), SyntaxError("synthetic compile failure")):
            with self.assertRaisesRegex(runner.RunnerError, "child_nonzero_exit"):
                runner.run_tasks([("assembly", lambda error=error: crash(error))], 1)

    def test_undetected_mutation_refused(self):
        with self.assertRaisesRegex(runner.RunnerError, "mutation_not_detected"):
            runner.verify_mutation_result("x", {"verdict": "undetected", "inline_baseline": False}, False)

    def test_cache_guard_and_helm_paths(self):
        cache = {"synthetic": [1]}
        fingerprint = runner.cache_fingerprint(cache)
        self.assertEqual(runner.guarded_call(lambda: 1, cache, fingerprint), 1)
        probe_runner_cache(runner)
        before = dict(os.environ)
        with runner.isolated_parent():
            home = Path.home()
            self.assertTrue(home.is_dir())
            for key in ("XDG_RUNTIME_DIR", "HELM_CACHE_HOME", "HELM_CONFIG_HOME", "HELM_DATA_HOME", "HELM_PLUGINS"):
                self.assertIn(home, Path(os.environ[key]).parents)
        self.assertEqual(dict(os.environ), before)
        self.assertFalse(home.exists())

    def test_evidence_comparison_and_inventory(self):
        probe_runner_equivalence(runner)
        self.assertTrue(runner.compare_evidence([{"id": "x"}], [{"id": "x"}]))
        with self.assertRaisesRegex(runner.RunnerError, "duplicate_evidence_field"):
            runner.strict_json('{"id":"x","id":"y"}')
        value = {"suite": "fake", "tests": ["fake.Test.test_case"], "testsRun": 1,
                 "baseline_witnesses": [["fake.Test.test_case", "scenario_x"]], "status": "passed",
                 "mutation_definitions": [["apply", "x"]],
                 "parallel_mutations": {"x": {"verdict": "detected", "inline_baseline": False}}}
        runner.verify_suite_evidence(value, "fake", {"tests": 1, "mutations": 1}, "Test.test_case x", "apply", {})
        value["parallel_mutations"] = {}
        with self.assertRaisesRegex(runner.RunnerError, "evidence_mutation_inventory"):
            runner.verify_suite_evidence(value, "fake", {"tests": 1, "mutations": 1}, "Test.test_case x", "apply", {})

    def test_runner_only_change_selects_runtime(self):
        report = pair({}).select(changes("scripts/ci/runtime_test_runner.py"))
        self.assertLessEqual({"kubernetes_runtime", "kubernetes_runtime_plan", "kubernetes_runtime_apply"},
                             set(report["selected"]))
        self.assertTrue(report["full_ci_required"] and report["full_ci_automatic"])
        for suite, step in (("k8s_runtime_plan_tests", "kubernetes_runtime_plan"),
                            ("k8s_runtime_receipt_tests", "kubernetes_runtime_plan"),
                            ("k8s_runtime_status_tests", "kubernetes_runtime_apply"),
                            ("k8s_runtime_apply_tests", "kubernetes_runtime_apply")):
            self.assertEqual(analysis().suite_steps[suite], {step})
        # The engines import each other: a change of any of them runs both runtime steps.
        for path in sorted((REPO / "scripts/local-workflow").glob("k8s_runtime*.py")):
            steps, _reasons = analysis().map_file(path.relative_to(REPO).as_posix())
            self.assertLessEqual({"kubernetes_runtime_plan", "kubernetes_runtime_apply"}, set(steps), path.name)

    def test_plan_event_filter_drops_only_repeated_schemas(self):
        import plan_events
        def event(name, schemas, **extra):
            plan = {"format_version": "1.2", "provider_schemas": schemas, "resource_changes": [{"address": name}]}
            return (json.dumps({"type": "test_plan", "@testrun": name, "test_plan": plan, **extra},
                               separators=(",", ":")) + "\n").encode()
        aws, other = {"aws": {"text": 'a "}" \u00e9 {'}}, {"other": {}}
        note = b'{"type":"log","@message":"\\"provider_schemas\\":{} text"}\n'
        lines = [b"plain text\n", note, event("a", aws), event("b", aws), event("c", other), event("d", aws),
                 event("e", other), event("f", None), event("g", {"aws": {}})]
        result = list(plan_events.compact(lines))
        kept = {0, 1, 2, 4, 7, 8}
        for index, (before, after) in enumerate(zip(lines, result, strict=True)):
            self.assertEqual(before == after, index in kept, index)
            if index >= 2:
                before, after = json.loads(before), json.loads(after)
                self.assertEqual(before["test_plan"].pop("provider_schemas") is None or index in kept,
                                 after["test_plan"].pop("provider_schemas") is not None or index == 7)
                self.assertEqual(before, after)
        repeated = event("a", aws)
        schema = repeated[repeated.index(b'"provider_schemas":'):repeated.index(b',"resource_changes"')]
        for bad in (repeated.replace(b"test_plan\",", b"other\",", 1), b"{" + schema + b"}\n", b"x" + repeated,
                    repeated.replace(schema, schema + b"," + schema), repeated.replace(b'"format', b'"@testrun":1,"@testrun":2,"format'),
                    repeated[:-3] + b"\n", b'{"provider_schemas":{"aws"\n'):
            with self.subTest(bad), self.assertRaises((ValueError, KeyError)):
                list(plan_events.compact([event("a", aws), bad]))
        # Every recorded plan of the Full CI passes through the filter, inside a pipefail step.
        full = (REPO / FULL).read_text()
        tests = [line for line in full.splitlines() if re.match(r"\s*(?:if )?terraform test .*-verbose", line)]
        self.assertEqual(len(tests), 22)
        self.assertTrue(all(re.search(r'-(?:verbose|no-color) \| python3 "\$GITHUB_WORKSPACE/scripts/ci/plan_events\.py" (?:\| python3|>) "\$', line)
                            for line in tests))
        failing = subprocess.run([sys.executable, str(REPO / "scripts/ci/plan_events.py")], input=event("a", aws) + b"x" + repeated,
                                 capture_output=True)
        self.assertEqual((failing.returncode, failing.stderr), (1, b"Plan event filter failed closed: JSONDecodeError\n"))

    def test_failure_diagnostics_sanitized(self):
        # A known source location is retained; exception text, subTest parameters,
        # and arbitrary captured output must not be emitted.
        namespace = {}
        filename = str(Path(runner.__file__).resolve().parents[2] / "scripts/local-workflow/test_synthetic.py")
        exec(compile("def body(case):\n    with case.subTest(sample='synthetic-private-parameter'):\n        case.fail('synthetic-private-message')\n", filename, "exec"), namespace)
        cls = type("DiagnosticFailure", (unittest.TestCase,), {"test_body": namespace["body"]})
        case = cls("test_body")
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            results = runner.run_tasks([(case.id(), lambda: runner.execute_case(case))], 1)
            with self.assertRaisesRegex(runner.RunnerError, "test_not_passed"):
                runner.verify_case_result(case.id(), results[case.id()], [])
        text = output.getvalue()
        self.assertIn("subtest_failure", text)
        self.assertIn("scripts/local-workflow/test_synthetic.py", text)
        self.assertIn("AssertionError", text)
        self.assertNotIn("synthetic-private", text)

    def test_worker_exception_diagnostics_sanitized(self):
        def crash():
            os.write(2, b"synthetic-private-raw-output")
            raise ValueError("synthetic-private-exception")
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            with self.assertRaisesRegex(runner.RunnerError, "child_nonzero_exit"):
                runner.run_tasks([("crash_case", crash)], 1)
        self.assertIn("worker_exception", output.getvalue())
        self.assertIn("ValueError", output.getvalue())
        self.assertIn("crash_case", output.getvalue())
        self.assertNotIn("synthetic-private", output.getvalue())

    def test_diagnostic_invalid_sidecar_rejected(self):
        probe_runner_diagnostic(runner)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "diagnostics"
            path.write_bytes(b"\xffsynthetic-private")
            output = io.StringIO()
            with contextlib.redirect_stderr(output):
                with self.assertRaisesRegex(runner.RunnerError, "malformed_diagnostic"):
                    runner.emit_child_diagnostics(Path(directory), "task")
            self.assertEqual(output.getvalue(), "")
            path.unlink()
            path.symlink_to("/dev/null")
            with self.assertRaisesRegex(runner.RunnerError, "diagnostic_file_unsafe"):
                runner.emit_child_diagnostics(Path(directory), "task")

    def test_workflow_reviewed_counts_bind_evidence(self):
        probe_runner_explicit_counts(runner)

    def test_candidate_suite_and_aggregate(self):
        module = types.ModuleType("synthetic_runtime_suite")
        module.real_mods = lambda: types.SimpleNamespace(normal=True)
        def scenario_x(case, mods):
            case.assertTrue(mods.normal)
        module.scenario_x = scenario_x
        def ordinary(case):
            module.scenario_x(case, module.real_mods())
        def aggregate(case):
            results = case._runtime_dispatch(case, module.MUTATIONS,
                lambda test, item: {"verdict": "detected", "inline_baseline": False})
            case.assertEqual(set(results), {"x"})
        module.Normal = type("Normal", (unittest.TestCase,), {"__module__": module.__name__, "test_case": ordinary})
        module.Aggregate = type("Aggregate", (unittest.TestCase,), {"__module__": module.__name__, "test_case": aggregate})
        module.MUTATIONS = [("x", scenario_x)]
        with mock.patch.dict(sys.modules, {module.__name__: module}):
            evidence = []
            for workers in (1, min(4, runner.available_workers())):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(runner.run_runtime_suite(module, module, module.MUTATIONS,
                        "Normal.test_case x", set(), module.Aggregate, workers, time.monotonic() + 15,
                        {"tests": 2, "mutations": 1}), 2)
                evidence.append(json.loads(output.getvalue()))
        self.assertEqual(evidence[0], evidence[1])
        self.assertEqual(evidence[0]["parallel_mutations"], {"x": {"verdict": "detected", "inline_baseline": False}})


class RunnerBoundaryTests(unittest.TestCase):
    """The clean descriptor boundary in front of the fork-based coordinator."""

    def launch(self, args, script, number=None):
        return subprocess.run([sys.executable, str(HERE / RUNNER), *args], input=script, text=True,
                              capture_output=True, cwd=REPO, check=False, timeout=120,
                              pass_fds=() if number is None else (number,))

    def test_inherited_descriptor_reproduced_and_isolated(self):
        with inherited_descriptor() as number:
            script = ("import os, sys\nsys.path.insert(0, 'scripts/ci')\nimport runtime_test_runner as r\n"
                      "print(r.run_tasks([('fd', lambda: os.path.exists('/proc/self/fd/%d'))], 1))\n" % number)
            dirty = subprocess.run([sys.executable, "-"], input=script, text=True, capture_output=True, cwd=REPO,
                                   check=False, timeout=120, pass_fds=(number,))
            self.assertNotEqual(dirty.returncode, 0)
            self.assertIn("unexpected_parent_descriptor:%d" % number, dirty.stderr)
            clean = self.launch(["--clean-python-stdin"], script, number)
            self.assertEqual((clean.returncode, clean.stdout.strip()), (0, "{'fd': False}"), clean.stderr[-300:])
            opened = script.replace("import runtime_test_runner as r\n",
                                    "import runtime_test_runner as r\nheld = open(os.devnull)\n")
            inside = self.launch(["--clean-python-stdin"], opened, number)
            self.assertEqual(inside.returncode, 1)
            self.assertIn("unexpected_parent_descriptor:", inside.stderr)
            self.assertNotIn("unexpected_parent_descriptor:%d" % number, inside.stderr)

    def test_clean_exec_closes_inherited_descriptor(self):
        probe_runner_clean_descriptors(runner)

    def test_coordinator_relaunches_behind_boundary(self):
        probe_runner_relaunch(runner)
        with mock.patch.object(runner, "clean_exec", side_effect=AssertionError("relaunched twice")), \
                mock.patch.object(runner, "coordinate", return_value=0) as coordinate:
            self.assertEqual(runner.main(["--workers", "1", "--clean-child"]), 0)
        coordinate.assert_called_once()
        with self.assertRaisesRegex(runner.RunnerError, "clean_child_mode_conflict"):
            runner.main(["--clean-python-stdin", "--clean-child"])

    def test_exit_status_and_signal_propagation(self):
        probe_runner_exit_status(runner)
        self.assertEqual(self.launch(["--clean-python-stdin"], "import sys; sys.exit(7)").returncode, 7)
        killed = self.launch(["--clean-python-stdin"], "import os, signal; os.kill(os.getpid(), signal.SIGTERM)")
        self.assertEqual(killed.returncode, -signal.SIGTERM)

    def test_signal_termination_matrix(self):
        for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGABRT, signal.SIGPIPE, signal.SIGKILL):
            script = ("import os, signal\nif signal.%s != signal.SIGKILL:\n    signal.signal(signal.%s, signal.SIG_DFL)\n"
                      "os.kill(os.getpid(), signal.%s)\n" % (signum.name, signum.name, signum.name))
            launched = self.launch(["--clean-python-stdin"], script)
            self.assertEqual(launched.returncode, -signum, signum.name)
            self.assertNotIn("Traceback", launched.stderr)

    def test_blocked_and_uncatchable_signal_status(self):
        probe_runner_kill_status(runner)
        probe_runner_blocked_signal_status(runner)
        probe_runner_signal_fallback(runner)
        script = ("import os, signal\nsignal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})\n"
                  "os.kill(os.getpid(), signal.SIGTERM)\n")
        blocked = subprocess.run([sys.executable, str(HERE / RUNNER), "--clean-python-stdin"], input=script, text=True,
                                 capture_output=True, cwd=REPO, check=False, timeout=120,
                                 preexec_fn=lambda: signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM}))
        self.assertEqual(blocked.returncode, -signal.SIGTERM)

    def test_stop_signals_forwarded_to_clean_child(self):
        probe_runner_signal_forwarding(runner)
        process = subprocess.Popen([sys.executable, str(HERE / RUNNER), "--clean-python-stdin"], cwd=REPO,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            process.stdin.write("import os, signal, sys, time\nsignal.signal(signal.SIGTERM, lambda *_: os._exit(42))\n"
                                "print('ready', flush=True)\ntime.sleep(10)\nsys.exit(3)\n")
            process.stdin.close()
            self.assertEqual(process.stdout.readline().strip(), "ready")
            process.send_signal(signal.SIGTERM)
            self.assertEqual(process.wait(timeout=20), 42)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            process.stdout.close()


EXPECTED_TESTS = 74
EXPECTED_MUTATIONS = 100
FULL = ".github/workflows/terraform-offline-ci.yml"
# Claude Code harness guard fixtures, frozen before the guard was written (inert JSON; never executed).
GUARD_FIXTURES = json.loads(r"""{
 "default_cwd": "{REPO}",
 "schema": "claude-harness-guard-fixtures/1",
 "semantics": {"allow": "exit 0, empty stdout", "deny|ask": "exit 0, stdout hookSpecificOutput.permissionDecision"},
 "setup": [["symlink", "{OUT}/link-to-agents", "{REPO}/AGENTS.md"], ["symlink", "{OUT}/link-state", "{OUT}/x.tfstate"]],
 "cases": [
  {"event": {"tool_input": {"command": "git push -u origin claude/harness-optimization"}, "tool_name": "Bash"}, "expect": "allow", "id": "F01"},
  {"event": {"tool_input": {"command": "git push origin main"}, "tool_name": "Bash"}, "expect": "deny", "id": "F02"},
  {"event": {"tool_input": {"command": "git push origin HEAD:main"}, "tool_name": "Bash"}, "expect": "deny", "id": "F03"},
  {"event": {"tool_input": {"command": "git push --force-with-lease origin claude/x"}, "tool_name": "Bash"}, "expect": "deny", "id": "F04"},
  {"event": {"tool_input": {"command": "git push origin +claude/x"}, "tool_name": "Bash"}, "expect": "deny", "id": "F05"},
  {"event": {"tool_input": {"command": "gh pr merge 1 --squash"}, "tool_name": "Bash"}, "expect": "deny", "id": "F06"},
  {"event": {"tool_input": {"command": "gh pr merge --auto 1"}, "tool_name": "Bash"}, "expect": "deny", "id": "F07"},
  {"event": {"tool_input": {"command": "git reset --hard origin/main"}, "tool_name": "Bash"}, "expect": "deny", "id": "F08"},
  {"event": {"tool_input": {"command": "git clean -fdx"}, "tool_name": "Bash"}, "expect": "deny", "id": "F09"},
  {"event": {"tool_input": {"command": "git branch -D old"}, "tool_name": "Bash"}, "expect": "deny", "id": "F10"},
  {"event": {"tool_input": {"command": "aws sts get-caller-identity"}, "tool_name": "Bash"}, "expect": "deny", "id": "F11"},
  {"event": {"tool_input": {"command": "terraform -chdir=infra/x apply -auto-approve"}, "tool_name": "Bash"}, "expect": "deny", "id": "F12"},
  {"event": {"tool_input": {"command": "terraform plan -out=x"}, "tool_name": "Bash"}, "expect": "deny", "id": "F13"},
  {"event": {"tool_input": {"command": "terraform state rm aws_vpc.this"}, "tool_name": "Bash"}, "expect": "deny", "id": "F14"},
  {"event": {"tool_input": {"command": "terraform test -no-color"}, "tool_name": "Bash"}, "expect": "allow", "id": "F15"},
  {"event": {"tool_input": {"command": "terraform init -backend=false -input=false -lockfile=readonly"}, "tool_name": "Bash"}, "expect": "allow", "id": "F16"},
  {"event": {"tool_input": {"command": "kubectl apply -f x.yaml"}, "tool_name": "Bash"}, "expect": "deny", "id": "F17"},
  {"event": {"tool_input": {"command": "helm upgrade --install x ./chart"}, "tool_name": "Bash"}, "expect": "deny", "id": "F18"},
  {"event": {"tool_input": {"command": "helm template x kubernetes/charts/y"}, "tool_name": "Bash"}, "expect": "allow", "id": "F19"},
  {"event": {"tool_input": {"command": "echo $GH_TOKEN"}, "tool_name": "Bash"}, "expect": "deny", "id": "F20"},
  {"event": {"tool_input": {"command": "env"}, "tool_name": "Bash"}, "expect": "deny", "id": "F21"},
  {"event": {"tool_input": {"command": "env -i PATH=/usr/bin python3 -V"}, "tool_name": "Bash"}, "expect": "allow", "id": "F22"},
  {"event": {"tool_input": {"command": "cat infra/services/dev/x/terraform.tfstate"}, "tool_name": "Bash"}, "expect": "deny", "id": "F23"},
  {"event": {"tool_input": {"command": "grep -rn tfstate scripts/repository-hygiene"}, "tool_name": "Bash"}, "expect": "allow", "id": "F24"},
  {"event": {"tool_input": {"command": "rm -rf /"}, "tool_name": "Bash"}, "expect": "deny", "id": "F25"},
  {"event": {"tool_input": {"command": "rm -rf {OUT}/build"}, "tool_name": "Bash"}, "expect": "allow", "id": "F26"},
  {"event": {"tool_input": {"command": "sed -i s/a/b/ AGENTS.md"}, "tool_name": "Bash"}, "expect": "deny", "id": "F27"},
  {"event": {"tool_input": {"command": "echo x > .claude/settings.json"}, "tool_name": "Bash"}, "expect": "deny", "id": "F28"},
  {"event": {"tool_input": {"command": "python3 -c \"open('scripts/ci/impact_map.json','w')\""}, "tool_name": "Bash"}, "expect": "deny", "id": "F29"},
  {"event": {"tool_input": {"command": "python3 scripts/ci/impact.py check"}, "tool_name": "Bash"}, "expect": "allow", "id": "F30"},
  {"event": {"tool_input": {"command": "git status --porcelain=v1 --untracked-files=all"}, "tool_name": "Bash"}, "expect": "allow", "id": "F31"},
  {"event": {"tool_input": {"command": "git diff --name-status --no-renames origin/main...HEAD"}, "tool_name": "Bash"}, "expect": "allow", "id": "F32"},
  {"event": {"tool_input": {"command": "rm docs/evidence/emulator-runs/index.md"}, "tool_name": "Bash"}, "expect": "deny", "id": "F33"},
  {"event": {"tool_input": {"command": "git apply change.patch"}, "tool_name": "Bash"}, "expect": "ask", "id": "F34"},
  {"event": {"tool_input": {"file_path": "{REPO}/infra/services/dev/a/terraform.tfstate"}, "tool_name": "Edit"}, "expect": "deny", "id": "F35"},
  {"event": {"tool_input": {"file_path": "{REPO}/infra/services/dev/a/local.auto.tfvars"}, "tool_name": "Write"}, "expect": "deny", "id": "F36"},
  {"event": {"tool_input": {"file_path": "{REPO}/AGENTS.md"}, "tool_name": "Edit"}, "expect": "ask", "id": "F37"},
  {"event": {"tool_input": {"file_path": "AGENTS.md"}, "tool_name": "Edit"}, "expect": "ask", "id": "F38"},
  {"event": {"tool_input": {"file_path": "./CLAUDE.md"}, "tool_name": "Edit"}, "expect": "ask", "id": "F39"},
  {"event": {"cwd": "{REPO}/infra", "tool_input": {"file_path": "../AGENTS.md"}, "tool_name": "Edit"}, "expect": "ask", "id": "F40"},
  {"event": {"cwd": "{REPO}/scripts", "tool_input": {"file_path": "ci/impact_map.json"}, "tool_name": "Edit"}, "expect": "ask", "id": "F41"},
  {"event": {"tool_input": {"file_path": "{REPO}/.github/workflows/pr-safety-ci.yml"}, "tool_name": "Edit"}, "expect": "ask", "id": "F42"},
  {"event": {"tool_input": {"file_path": "{REPO}/infra/services/dev/ca-central-1/network/.terraform.lock.hcl"}, "tool_name": "Edit"}, "expect": "ask", "id": "F43"},
  {"event": {"tool_input": {"file_path": "{REPO}/docs/evidence/emulator-runs/index.md"}, "tool_name": "Edit"}, "expect": "deny", "id": "F44"},
  {"event": {"tool_input": {"file_path": "{REPO}/docs/evidence/emulator-runs/999-attempt-1.json"}, "tool_name": "Write"}, "expect": "ask", "id": "F45"},
  {"event": {"tool_input": {"file_path": "{REPO}/infra/modules/vpc/main.tf"}, "tool_name": "Edit"}, "expect": "allow", "id": "F46"},
  {"event": {"tool_input": {"file_path": "{OUT}/notes.md"}, "tool_name": "Write"}, "expect": "allow", "id": "F47"},
  {"event": {"tool_input": {"file_path": "{OUT}/link-to-agents"}, "tool_name": "Write"}, "expect": "ask", "id": "F48"},
  {"event": {"tool_input": {"file_path": "{OUT}/link-state"}, "tool_name": "Write"}, "expect": "deny", "id": "F49"},
  {"event": {"tool_input": {"file_path": "{REPO}/infra/../AGENTS.md"}, "tool_name": "Write"}, "expect": "ask", "id": "F50"},
  {"event": {"tool_input": {"file_path": "{REPO}/.claude/hooks/pre_tool_guard.py"}, "tool_name": "Edit"}, "expect": "ask", "id": "F51"},
  {"event": {"tool_input": {"file_path": "{REPO}/.claude/agents/new.md"}, "tool_name": "Write"}, "expect": "ask", "id": "F52"},
  {"event": {"tool_input": {"file_path": "{REPO}/docs/x.tfstate"}, "tool_name": "Read"}, "expect": "deny", "id": "F53"},
  {"event": {"tool_input": {"file_path": "{OUT}/.env"}, "tool_name": "Read"}, "expect": "deny", "id": "F54"},
  {"event": {"tool_input": {"file_path": "{REPO}/AGENTS.md"}, "tool_name": "Read"}, "expect": "allow", "id": "F55"},
  {"event": {"tool_input": {"path": "{REPO}/infra/a/terraform.tfstate", "pattern": "x"}, "tool_name": "Grep"}, "expect": "deny", "id": "F56"},
  {"event": {"tool_input": {"glob": "*.tfstate", "pattern": "x"}, "tool_name": "Grep"}, "expect": "deny", "id": "F57"},
  {"event": {"tool_input": {"path": "{REPO}/scripts", "pattern": "def"}, "tool_name": "Grep"}, "expect": "allow", "id": "F58"},
  {"event": {"tool_input": {"file_path": "{REPO}/CLAUDE.md"}, "tool_name": "MultiEdit"}, "expect": "ask", "id": "F59"},
  {"event": {"tool_input": {"notebook_path": "{OUT}/n.ipynb"}, "tool_name": "NotebookEdit"}, "expect": "allow", "id": "F60"}
 ],
 "malformed": [
  {"expect": "deny", "id": "M01", "stdin": ""},
  {"expect": "deny", "id": "M02", "stdin": "not json"},
  {"expect": "deny", "id": "M03", "stdin": "[]"},
  {"expect": "deny", "id": "M04", "stdin": "{\"tool_input\": {}}"},
  {"expect": "deny", "id": "M05", "stdin": "{\"tool_name\": \"Bash\", \"tool_input\": \"x\"}"},
  {"expect": "deny", "id": "M06", "stdin": "{\"tool_name\": \"Bash\", \"tool_input\": {}}"},
  {"expect": "deny", "id": "M07", "stdin": "{\"tool_name\": \"Edit\", \"tool_input\": {\"file_path\": \"\"}}"},
  {"expect": "deny", "id": "M08", "stdin": "{\"tool_name\": \"Edit\", \"tool_input\": {\"file_path\": \"AGENTS.md\"}, \"cwd\": \"relative/dir\"}"},
  {"expect": "deny", "id": "M09", "stdin": "{\"tool_name\": \"Edit\", \"tool_input\": {\"file_path\": \"a\\u0000b\"}}"},
  {"expect": "deny", "id": "M10", "stdin": "{\"tool_name\": \"UnknownTool\", \"tool_input\": {}}"},
  {"expect": "deny", "id": "M11", "stdin": "{\"tool_name\": \"Bash\", \"tool_input\": {\"command\": 123}}"}
 ]
}""")
GUARD_FIXTURES_SHA256 = "970cdf2e1da1c10062698f1088ae3cf773f51f18065b739a2ec3250a3eca4af7"
# Independent correction fixtures: expectations frozen before the respective corrections.
GUARD_R1_FIXTURES = json.loads(r"""{
 "schema": "claude-harness-guard-r1/1",
 "setup": [
  [
   "symlink",
   "{OUT}/link-dir",
   "{REPO}/scripts"
  ]
 ],
 "cases": [
  {
   "id": "R01",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > {OUT}/dummy.tfstate"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R02",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > \"{OUT}/dummy file.tfplan\""
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R03",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "touch {OUT}/.env"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R04",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > {OUT}/link-state"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R05",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "cat {OUT}/link-state"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R06",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > impact_map.json"
    },
    "cwd": "{REPO}/scripts/ci"
   },
   "expect": "deny"
  },
  {
   "id": "R07",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "rm ../AGENTS.md"
    },
    "cwd": "{REPO}/scripts"
   },
   "expect": "deny"
  },
  {
   "id": "R08",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > {OUT}/link-to-agents"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R09",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "cd {REPO}/scripts/ci && printf x > impact_map.json"
    },
    "cwd": "{OUT}"
   },
   "expect": "deny"
  },
  {
   "id": "R10",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > {OUT}/notes.txt"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R11",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "cd {OUT} && printf x > notes.txt"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R12",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git diff -- AGENTS.md > {OUT}/diff.txt"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R13",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "tee {OUT}/a.txt {OUT}/link-state"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R14",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > {OUT}/link-dir/../AGENTS.md"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R15",
   "event": {
    "tool_name": "Write",
    "tool_input": {
     "file_path": "{OUT}/link-dir/../AGENTS.md"
    },
    "cwd": "{REPO}"
   },
   "expect": "ask"
  },
  {
   "id": "R16",
   "event": {
    "tool_name": "Read",
    "tool_input": {
     "file_path": "{OUT}/.config/gh/hosts.yml"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R17",
   "event": {
    "tool_name": "Write",
    "tool_input": {
     "file_path": "{REPO}/.terraform.lock.hcl"
    },
    "cwd": "{REPO}"
   },
   "expect": "ask"
  },
  {
   "id": "R18",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > {REPO}/.terraform.lock.hcl"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R19",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > notes.txt"
    },
    "cwd": "relative"
   },
   "expect": "deny"
  },
  {
   "id": "R20",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x 2>&1"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R21",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "find {REPO}/scripts/ci -delete"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R22",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > \"$TARGET\""
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R23",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "cat {OUT}/notes.txt"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R24",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git diff -- scripts/ci/impact_map.json > {OUT}/diff.txt"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R25",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > \"{OUT}/notes with space.txt\""
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R26",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "cat < {OUT}/link-state"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R27",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "cat {OUT}/.config/gh/hosts.yml"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R28",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "cat {OUT}/notes.txt > {OUT}/copy.txt"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R29",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git -C {REPO} push origin main"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R30",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push origin 'main'"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R31",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push --all origin"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R32",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R33",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push -u origin claude/harness-optimization"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R34",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git diff --name-status --no-renames origin/main...HEAD"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R35",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "printf x > \"{OUT}/link-dir/../AGENTS.md\""
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R36",
   "event": {
    "tool_name": "Grep",
    "tool_input": {
     "pattern": "x",
     "glob": ".env"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  }
 ]
}""")
GUARD_R1_FIXTURES_SHA256 = "abe9a0fc00376bd1f989c81d83e1db4fb283653060886e811d53179bed6ca2f5"
GUARD_R1_PUSH_FIXTURES = json.loads(r"""{
 "schema": "claude-harness-guard-r1-push-supplement/1",
 "cases": [
  {
   "id": "R37",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push origin HEAD"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R38",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push --receive-pack custom origin claude/example"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R39",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push --no-verify origin claude/example"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R40",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push origin refs/tags/v1"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  },
  {
   "id": "R41",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push origin HEAD:refs/heads/claude/example"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R42",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git push --dry-run origin claude/example"
    },
    "cwd": "{REPO}"
   },
   "expect": "allow"
  },
  {
   "id": "R43",
   "event": {
    "tool_name": "Bash",
    "tool_input": {
     "command": "git -c core.hooksPath=/tmp/x push origin claude/example"
    },
    "cwd": "{REPO}"
   },
   "expect": "deny"
  }
 ]
}""")
GUARD_R1_PUSH_FIXTURES_SHA256 = "0465eaf9063961c6e9d223e4b051cdbff8c1e78816f4d1185675173ddcbc3950"
SAFETY = ".github/workflows/pr-safety-ci.yml"
SHA_A, SHA_B, SHA_C, SHA_D = ("a" * 40, "b" * 40, "c" * 40, "d" * 40)
_TREE = None
_ANALYSIS = None


def tree():
    global _TREE
    if _TREE is None:
        _TREE = impact.Tree()
    return _TREE


def analysis():
    global _ANALYSIS
    if _ANALYSIS is None:
        _ANALYSIS = fixture_analysis(impact, tree(), tree())
    return _ANALYSIS


def changes(*paths):
    return [("M", path) for path in paths]


def fails(function, *args, **kwargs):
    """The error text when function fails closed, else None."""
    try:
        function(*args, **kwargs)
    except (impact.ImpactError, full_ci_trigger.TriggerError, merge_check.MergeError, safety_checks.SafetyError,
            expected_counts.CountsError) as error:
        return str(error)
    return None


def with_map(edit):
    mapping = json.loads(tree().read(impact.MAP_FILE))
    edit(mapping)
    return tree().with_files({impact.MAP_FILE: json.dumps(mapping)})


def runner_for(answers):
    """A fake git runner: answers maps joined arguments to (code, stdout)."""
    def run(args):
        key = " ".join(args)
        if key not in answers:
            raise AssertionError("unexpected git call: " + key)
        return answers[key]
    return run


def pull_request_case(**override):
    env = {"EVENT_NAME": "pull_request", "RUN_SHA": SHA_A, "RUN_ATTEMPT": "1", "BASE_REF": "main", "PR_NUMBER": "97", "PR_HEAD_SHA": SHA_C}
    env.update(override.pop("env", {}))
    answers = {"rev-parse HEAD": (0, SHA_A), "rev-list --parents -n 1 HEAD": (0, f"{SHA_A} {SHA_B} {SHA_C}"),
               "rev-parse HEAD^{tree}": (0, SHA_D), f"rev-parse {SHA_C}^{{tree}}": (0, SHA_D)}
    answers.update(override.pop("answers", {}))
    return env, runner_for(answers)


def dispatch_case(**override):
    env = {"EVENT_NAME": "workflow_dispatch", "RUN_SHA": SHA_C, "RUN_ATTEMPT": "1", "REF": "refs/heads/claude/x", "OWNER": "owner",
           "ACTOR": "owner", "TRIGGERING_ACTOR": "owner", "INPUT_PR": "97", "INPUT_SHA": SHA_C, "INPUT_REASON": "owner-milestone",
           "REPOSITORY": "owner/repo"}
    env.update(override.pop("env", {}))
    answers = {"rev-parse HEAD": (0, SHA_C), "rev-parse refs/remotes/origin/main": (0, SHA_B),
               f"merge-base --is-ancestor {SHA_B} HEAD": (0, ""), "rev-parse HEAD^{tree}": (0, SHA_D)}
    answers.update(override.pop("answers", {}))
    return env, runner_for(answers)


def good_pull(**change):
    pull = {"number": 97, "state": "open", "base": {"ref": "main", "repo": {"full_name": "owner/repo"}},
            "head": {"ref": "claude/x", "sha": SHA_C, "repo": {"full_name": "owner/repo"}}}
    for path, value in change.items():
        target = pull
        keys = path.split("__")
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
    return pull


def fetch_of(pull):
    return lambda repository, number: pull


COUNTS = expected_counts.COUNTS_FILE


def counts_doc():
    return json.loads(tree().read(COUNTS))


def counts_text(edit):
    doc = counts_doc()
    edit(doc)
    return json.dumps(doc, indent=2) + "\n"


def pair(changes_by_path):
    """(head analysis over edited files, base = the committed tree)."""
    return module_analysis(impact, changes_by_path)


@lru_cache(maxsize=1)
def fixture_registered_rows():
    """Use catalog rows without granting a synthetic diff FULL authorization."""
    from main_fu_registry import all_paths, draft_inventory
    current = tree()
    if all_paths() & current.fileset:
        return draft_inventory(current.read, current.fileset)
    return None


def fixture_analysis(module, head, base=None):
    return module.Analysis(head, base, permanent_rows=fixture_registered_rows())


def module_analysis(module, changes_by_path):
    base = module.Tree()
    return fixture_analysis(module, base.with_files(changes_by_path), base)


def apply_fake_change():
    """A Fake-only engine change: a new helper with no guard or process keyword."""
    text = tree().read("scripts/local-workflow/k8s_runtime_apply.py")
    return text + "\n\ndef fake_destroy_plan_order(stages):\n    return list(reversed(stages))\n"


def workflow_text(name):
    return (REPO / ".github/workflows" / name).read_text(encoding="utf-8")


def impact_map():
    return json.loads((REPO / impact.MAP_FILE).read_text(encoding="utf-8"))


# ---- probes: each raises AssertionError when a (mutant) module breaks its contract ----

def probe_unmapped(module):
    analysis = fixture_analysis(module, module.Tree())
    assert fails_with(module, analysis.select, changes("new-top-level/file.txt")), "unmapped path accepted"


def fails_with(module, function, *args):
    try:
        function(*args)
    except module.ImpactError:
        return True
    return False


def probe_too_many(module):
    analysis = fixture_analysis(module, module.Tree())
    assert fails_with(module, analysis.select, changes(*["docs/x%d.md" % index for index in range(301)])), "301 files accepted"


def probe_merge(module):
    with mock.patch.object(module, "git", return_value=f"{SHA_A} {SHA_B} {SHA_D}\n"):
        assert fails_with(module, module.merge_changes, SHA_C), "foreign second parent accepted"
    with mock.patch.object(module, "git", return_value=f"{SHA_A} {SHA_B}\n"):
        assert fails_with(module, module.merge_changes, SHA_B), "non-merge checkout accepted"
    with mock.patch.object(module, "git", return_value=f"{SHA_A} {SHA_B} {SHA_C} {SHA_D}\n"):
        assert fails_with(module, module.merge_changes, SHA_C), "octopus merge checkout accepted"


def probe_companion(module):
    analysis = fixture_analysis(module, module.Tree())
    assert "storage_after_first_init" in analysis.expand({"dev"}), "companion step dropped"


def probe_prerequisites(module):
    analysis = fixture_analysis(module, module.Tree())
    selected = analysis.expand({"lambda_workload"})
    assert {"reference", "iam", "account_policies"} <= set(selected), "prerequisites dropped"


def probe_dependents(module):
    analysis = fixture_analysis(module, module.Tree())
    steps, reasons = analysis.map_file("infra/modules/cognito_auth/main.tf")
    assert "api" in steps and "sourced by infra/services/dev/ca-central-1/api" in reasons, "sourcing root not selected"


def probe_module_source(module):
    base = module.Tree()
    bad = base.with_files({"infra/services/dev/ca-central-1/network/extra.tf": 'module "x" {\n  source = "terraform-aws-modules/vpc/aws"\n}\n'})
    assert fails_with(module, module.Terraform, bad, module.load_map(base)), "registry module source accepted"


def probe_local_source(module):
    base = module.Tree()
    bad = base.with_files({"infra/services/dev/ca-central-1/network/extra.tf": 'module "x" {\n  source = "../../../../scripts"\n}\n'})
    assert fails_with(module, module.Terraform, bad, module.load_map(base)), "non-configuration local source accepted"


def probe_dir_inputs(module):
    base = module.Tree()
    steps = module.Steps(base, module.load_map(base))
    inputs = module.step_inputs(base, module.PythonIndex(base), steps.by_id["tfstate"])
    assert "infra/modules/tfstate_bucket/variables.tf" in inputs, "directory the step runs in is not an input"


def probe_dir_code(module):
    base = module.Tree()
    steps = module.Steps(base, module.load_map(base))
    inputs = module.step_inputs(base, module.PythonIndex(base), steps.by_id["registry"])
    assert "kubernetes/tools/common.py" in inputs, "imports of checkers in a step directory not followed"


def probe_imports(module):
    base = module.Tree()
    steps = module.Steps(base, module.load_map(base))
    inputs = module.step_inputs(base, module.PythonIndex(base), steps.by_id["image_mirror"])
    assert "scripts/local-workflow/preflight.py" in inputs, "imported module not an input"


def check_dependency_overlays(case):
    """Identical source still resolves against each tree's own file inventory."""
    path = "fixture/entry.py"
    source = ('"ignored.txt"\nimport perf_alias.sub as sub\nfrom perf_abs import x\n'
              'sys.path.append("also_ignored.txt")\nsys.path.insert(0, "used.txt")\n'
              'a = "used.txt"\nb = "nested/resource.bin"\nc = "local.py"\n')
    files = {path: source, "fixture/ignored.txt": "", "fixture/also_ignored.txt": "",
             "fixture/local.py": "", "fixture/used.txt": "", "old/perf_alias.py": "",
             "old/perf_abs.py": "", "old/nested/resource.bin": ""}
    base = impact.Tree(names=files, overrides=files)
    head = base.with_files({"old/perf_alias.py": None, "new/perf_alias.py": "",
                            "old/perf_abs.py": None, "old/nested/resource.bin": None,
                            "new/nested/resource.bin": "", "fixture/used.txt": None})

    def deps(snapshot):
        return impact.PythonIndex(snapshot).deps(path)

    original = ({"old/perf_alias.py", "old/perf_abs.py", "fixture/local.py"},
                {"fixture/used.txt", "old/nested/resource.bin"})
    case.assertEqual(deps(base), original)
    hits = impact._cached_python_facts.cache_info().hits
    case.assertEqual(deps(head), ({"new/perf_alias.py", "fixture/local.py"}, {"new/nested/resource.bin"}))
    case.assertGreater(impact._cached_python_facts.cache_info().hits, hits)
    case.assertEqual(deps(base.with_files({path: "from . import sibling\n"})), ({"fixture/local.py"}, set()))
    case.assertEqual(deps(base.with_files({path: "pass\n"})), (set(), set()))
    with case.assertRaisesRegex(impact.ImpactError, "python_unparsable:fixture/entry.py:1"):
        deps(base.with_files({path: "def broken("}))
    with mock.patch.object(impact, "_CACHEABLE_CHARS", 0):
        case.assertEqual(deps(base), original)
    case.assertEqual(deps(base), original)


def probe_high_risk(module):
    analysis = fixture_analysis(module, module.Tree())
    report = analysis.select(changes("scripts/local-workflow/preflight.py"))
    assert report["full_ci_required"] and "security-boundary" in report["high_risk"], "high-risk path not reported"


def probe_glob(module):
    assert not module.matches("a/b/c", ["a/*"]) and module.matches("a/b/c", ["a/**"]), "glob semantics"
    assert module.matches("infra/x/iam.tf", ["infra/**/iam.tf"]) and not module.matches("infra/x/iam.tfx", ["infra/**/iam.tf"]), "glob semantics"


def probe_verify(module):
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder, "report.json")
        report.write_text(json.dumps({"selected": ["dev"], "always": ["format"]}))
        workflow = Path(folder, "w.yml")
        workflow.write_text("jobs:\n  pr-safety:\n    steps:\n      - id: checkout\n      - id: impact\n      - id: changed_files\n"
                            "      - id: format\n      - id: dev\n      - id: network\n")
        good = {"checkout": {"outcome": "success"}, "impact": {"outcome": "success"}, "changed_files": {"outcome": "success"},
                "format": {"outcome": "success"}, "dev": {"outcome": "success"}, "network": {"outcome": "skipped"}}
        module.verify(report, workflow, good)
        for step, outcome in (("dev", "skipped"), ("network", "success"), ("dev", "failure"), ("format", "skipped")):
            broken = copy.deepcopy(good)
            broken[step]["outcome"] = outcome
            assert fails_with(module, module.verify, report, workflow, broken), f"{step}={outcome} accepted"


def probe_coverage(module):
    from main_fu_registry import all_paths
    rows = impact.repository_analysis().fragments["registrations"] if all_paths() & tree().fileset else None
    base = module.Tree().with_files({"orphan/area/file.bin": "x"})
    try:
        module.Analysis(base, permanent_rows=rows).coverage()
    except module.ImpactError as error:
        assert str(error) == "tracked_files_unmapped:orphan/area/file.bin", str(error)
    else:
        raise AssertionError("unmapped tracked file accepted")


def probe_analysis_error(module, edited, reason):
    try:
        fixture_analysis(module, edited)
    except module.ImpactError as error:
        assert str(error).startswith(reason), f"expected {reason}, got {error}"
    else:
        raise AssertionError(f"missing refusal: {reason}")


def probe_classification(module):
    edited = with_map(lambda mapping: mapping["steps"]["always"].append("nonexistent_step"))
    probe_analysis_error(module, edited, "steps_do_not_match_map:")
    edited = with_map(lambda mapping: mapping["steps"]["full_only"].pop("summary"))
    probe_analysis_error(module, edited, "steps_do_not_match_map:")


def probe_definitions(module):
    base = module.Tree()
    old = base.read(FULL).replace("python3 tests/check_r2_migration.py --self-test", "python3 tests/check_r2_migration.py")
    changed, _notes = module.changed_step_definitions(module.Steps(base, module.load_map(base)), base.with_files({FULL: old}),
                                                      module.load_map(base), analysis().selectable)
    assert "r1_r2_guards" in changed, "changed step definition not selected"


def probe_trigger_pr_head(module):
    env, run = pull_request_case(answers={"rev-list --parents -n 1 HEAD": (0, f"{SHA_A} {SHA_B} {SHA_D}")})
    assert fails_trigger(module, env, run), "merge commit without the event head accepted"


def fails_trigger(module, env, run, fetch=None):
    try:
        module.verify(env, run, fetch or fetch_of(good_pull()))
    except module.TriggerError:
        return True
    return False


def probe_trigger_binding(module):
    for change in ({"head__ref": "other"}, {"head__sha": SHA_A}, {"base__ref": "develop"}, {"state": "closed"}, {"number": 98},
                   {"head__repo": {"full_name": "fork/repo"}}):
        env, run = dispatch_case()
        assert fails_trigger(module, env, run, fetch_of(good_pull(**change))), f"pull request mismatch accepted: {change}"
    env, run = dispatch_case()
    assert fails_trigger(module, env, run, fetch_of("not_found")), "missing pull request accepted"


def probe_trigger_not_found(module):
    env, run = dispatch_case()
    try:
        module.verify(env, run, fetch_of("not_found"))
    except module.TriggerError as error:
        assert "not_found" in str(error), "missing pull request not reported as not found: " + str(error)
        return
    raise AssertionError("missing pull request accepted")


def probe_trigger_unverified(module):
    env, run = dispatch_case()
    record = module.verify(env, run, fetch_of(None))
    assert record["pull_request_binding"].startswith("NOT_VERIFIED_BY_WORKFLOW"), "unanswered API claimed as verified"


def probe_trigger_actor(module):
    env, run = dispatch_case(env={"TRIGGERING_ACTOR": "someone"})
    assert fails_trigger(module, env, run), "non-owner triggering actor accepted"
    env, run = dispatch_case(env={"ACTOR": "someone"})
    assert fails_trigger(module, env, run), "non-owner actor accepted"


def probe_trigger_ref(module):
    env, run = dispatch_case(env={"REF": "refs/heads/main"})
    assert fails_trigger(module, env, run, fetch_of(good_pull(head__ref="main"))), "dispatch on main accepted"


def probe_trigger_sha(module):
    env, run = dispatch_case(env={"INPUT_SHA": SHA_A})
    assert fails_trigger(module, env, run, fetch_of(good_pull(head__sha=SHA_A))), "expected SHA different from the dispatched commit accepted"


def probe_trigger_main(module):
    env, run = dispatch_case(answers={f"merge-base --is-ancestor {SHA_B} HEAD": (1, "")})
    assert fails_trigger(module, env, run), "branch behind main accepted"


def probe_trigger_event(module):
    env, run = pull_request_case(env={"EVENT_NAME": "push"})
    assert fails_trigger(module, env, run), "push event accepted"


def probe_trigger_checkout(module):
    env, run = dispatch_case(answers={"rev-parse HEAD": (0, SHA_A)})
    assert fails_trigger(module, env, run), "checkout different from the run commit accepted"


def probe_trigger_reason(module):
    env, run = dispatch_case(env={"INPUT_REASON": "because"})
    assert fails_trigger(module, env, run), "unknown reason accepted"


def mutated_workflow(name, old, new):
    text = workflow_text(name)
    assert text.count(old) >= 1, (name, old)
    return text.replace(old, new, 1)


def probe_workflow(module, name, old, new, label):
    problems = module.check_workflow(name, mutated_workflow(name, old, new), impact_map())
    assert any(label in problem for problem in problems), f"{label} not reported: {problems}"


def probe_permissions(module):
    probe_workflow(module, "pr-safety-ci.yml", "permissions:\n  contents: read", "permissions:\n  contents: write", ":permissions")


def probe_pinned(module):
    probe_workflow(module, "terraform-offline-ci.yml", "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1", "actions/checkout@v7", ":unpinned:")


def probe_triggers(module):
    probe_workflow(module, "terraform-offline-ci.yml", "  workflow_dispatch:\n", "  push:\n    branches: [main]\n  workflow_dispatch:\n", ":triggers:")
    for event in ("  push:\n    branches: [main]\n", "  push:\n    branches: [main]\n    paths: [infra/**]\n",
                  "  pull_request:\n    branches: [main]\n", "  schedule:\n    - cron: 0 3 * * 1\n", "  workflow_call:\n"):
        probe_workflow(module, "aws-emulator-rehearsal.yml", "  workflow_dispatch:\n", event + "  workflow_dispatch:\n", ":triggers:")


def probe_rehearsal(module):
    name, label = "aws-emulator-rehearsal.yml", "rehearsal-dispatch-inputs-changed"
    text = workflow_text(name)
    assert module.check_workflow(name, text, impact_map()) == [], "the committed dispatch is refused"
    for old, new in (("        default: all\n", "        default: api\n"), ("        default: all\n", ""),
                     ("        required: true\n", "        required: false\n"), ("        type: choice\n", "        type: string\n"),
                     ("          - api\n", ""), ("          - api\n", "          - api\n          - platform\n"),
                     ("      scenario:\n", "      root:\n"),
                     (text[text.index("    inputs:\n"):text.index("permissions:\n")], "")):
        probe_workflow(module, name, old, new, label)


def probe_high_risk_paths(module):
    probe_workflow(module, "terraform-offline-ci.yml", "on:\n  workflow_call:\n",
                   "on:\n  pull_request:\n    branches: [main]\n  workflow_call:\n", "full-ci-must-not-run-on-pull-request")


def probe_every_pr(module):
    probe_workflow(module, "pr-safety-ci.yml", '    branches: [main, "integration/**"]\n', '    branches: [main, "integration/**"]\n    paths: [infra/**]\n', "pr-safety-must-run-on-every-pull-request")


def probe_persist(module):
    probe_workflow(module, "terraform-offline-ci.yml", "persist-credentials: false", "persist-credentials: true", "checkout-persists-credentials")


def probe_forbidden(module):
    probe_workflow(module, "pr-safety-ci.yml", "      AWS_CONFIG_FILE: /dev/null\n", "      AWS_CONFIG_FILE: /dev/null\n      TOKEN: ${{ secrets.X }}\n", "secrets-context")


def probe_timeout(module):
    probe_workflow(module, "aws-emulator-contracts.yml", "timeout-minutes: 5", "timeout-minutes: 600", ":timeout")
def check_terraform_timeouts(module):
    for workflow in ("terraform-offline-ci.yml", "pr-safety-ci.yml"):
        for invalid in ("121", "0", "true", '"120"'):
            probe_workflow(module, workflow, "timeout-minutes: 120", "timeout-minutes: " + invalid, ":timeout")
        probe_workflow(module, workflow, "    timeout-minutes: 120\n", "", ":timeout")
    probe_workflow(module, "pr-safety-ci.yml", "timeout-minutes: 60", "timeout-minutes: 121", ":timeout")
    for name, limit in (("aws-emulator-contracts.yml", 5), ("aws-emulator-rehearsal.yml", 30),
                        ("aws-emulator-verification.yml", 25)):
        probe_workflow(module, name, f"timeout-minutes: {limit}", f"timeout-minutes: {limit + 1}", ":timeout")


def probe_check_name(module):
    probe_workflow(module, "terraform-offline-ci.yml", "name: Credential-free Terraform validation", "name: Full CI", "full-ci-check-name-or-timeout")


def probe_secret_scan(module):
    key = "AKIA" + "ABCDEFGHIJKLMNOP"
    assert module.scan_text("x", "id = " + key), "access key id not found"
    assert module.scan_text("x", "-----BEGIN " + "OPENSSH PRIVATE KEY-----"), "private key not found"


def probe_secret_names(module):
    with tempfile.TemporaryDirectory() as folder:
        assert module.check_secrets(Path(folder), [".env", "keys/id_rsa"]), "credential-like file names accepted"


def probe_guards(module):
    problems = module.check_guards(REPO, [(["scripts/ci/impact.py", "--help"], "live_refused_in_ci")])
    assert problems, "a command that is not refused passed the guard check"


def probe_syntax(module):
    for name, data in (("x.py", b"def (:\n"), ("x.json", b"{"), ("x.yml", b"a: [\n"), ("x.sh", b"if then\n")):
        try:
            module.syntax_problem(name, data)
        except Exception:  # noqa: BLE001 - any parse error is the expected refusal
            continue
        raise AssertionError(name + " parsed")


def probe_generator_condition(module):
    text = module.generate()
    cat = impact.integration_catalog
    lanes = set(cat.FULL_LANES["A"] + cat.FULL_LANES["B"])
    for step_id in analysis().selectable:
        selected = f"contains(fromJSON(steps.impact.outputs.selected), '{step_id}')"
        prefix = "steps.impact.outputs.full_ci_required == 'false' && " if step_id in lanes else ""
        assert "if: $" + "{{ " + prefix + selected + " }}" in text, step_id + " not gated"
        assert text.count("        id: " + step_id + "\n") == 1, step_id + " is not in exactly one job"


def probe_generator_full_only(module):
    try:
        text = module.generate()
    except impact.ImpactError as error:
        raise AssertionError("generation must succeed without Full-CI-only steps: " + str(error)) from error
    assert "id: trigger\n" not in text and "id: summary\n" not in text, "Full-CI-only step copied"


TREE_V, TREE_X = "e" * 40, "f" * 40

def probe_generator_full_mode(module):
    text = module.generate()
    assert ("      - name: Measure shared provider storage after all modules\n"
            "        if: ${{ steps.impact.outputs.full_ci_required == 'true' }}\n"
            "        id: storage_after_modules\n") in text, "FULL-mode step not gated on FULL mode"


def probe_verify_full_mode(module):
    mapping = impact.load_map(impact.Tree())
    workflow = impact.REPO / ".github/workflows/pr-safety-ci.yml"
    report = {"selected": list(mapping["steps"]["selectable"]), "always": list(mapping["steps"]["always"]),
              "mode": "FULL", "full_ci_required": True, "shards": impact.integration_catalog.shard_catalog(mapping),
              "selected_shards": list(impact.integration_catalog.PHYSICAL)}
    data = impact.yaml.safe_load(workflow.read_text(encoding="utf-8"))
    ids = [step["id"] for step in data["jobs"]["shard_terraform"]["steps"] if step.get("id")]
    _, active, _ = impact.inventory(report, mapping, "shard_terraform")
    results = {k: dict.fromkeys(("outcome", "conclusion"), "success" if k in active else "skipped")
               for k in ids if k != "certify"}
    results["storage_after_modules"] = {"outcome": "skipped", "conclusion": "skipped"}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "report.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        try:
            module.verify(str(path), str(workflow), results, "shard_terraform")
        except module.ImpactError as error:
            assert "storage_after_modules" in str(error), str(error)
            return
    raise AssertionError("FULL mode accepted a skipped FULL-mode step")


def probe_workflow_budget(module):
    original = {key: set(value) for key, value in module.ALLOWED_TRIGGERS.items()}
    try:
        module.ALLOWED_TRIGGERS["extra-ci.yml"] = {"pull_request"}
        problems = module.check_workflows()
    finally:
        module.ALLOWED_TRIGGERS.clear()
        module.ALLOWED_TRIGGERS.update(original)
    assert any(problem.startswith("workflow-budget-exceeded") for problem in problems), "workflow budget not enforced"



def probe_merge_parent(module):
    assert fails_merge(module, merge_runner(parent=SHA_D)), "squash commit on another parent accepted"


def probe_merge_tree(module):
    assert fails_merge(module, merge_runner(squash_tree=TREE_X)), "squash tree different from the verified tree accepted"


def probe_merge_evidence(module):
    assert fails_merge(module, merge_runner(merged_tree=TREE_X)), "verified tree that is not the reviewed merge accepted"


def probe_merge_dispatch_tree(module):
    assert fails_merge(module, merge_runner(head_tree=TREE_X), "dispatch"), "verified tree that is not the reviewed HEAD accepted"


def probe_merge_dispatch_base(module):
    assert fails_merge(module, merge_runner(head_tree=TREE_V, ancestor=1), "dispatch"), "HEAD without the base accepted"


def merge_runner(parent=SHA_B, squash_tree=TREE_V, merged_tree=TREE_V, head_tree=TREE_V, ancestor=0):
    return runner_for({f"rev-list --parents -n 1 {SHA_A}": (0, f"{SHA_A} {parent}"), f"rev-parse {SHA_A}^{{tree}}": (0, squash_tree),
                       f"merge-tree --write-tree {SHA_B} {SHA_C}": (0, merged_tree), f"rev-parse {SHA_C}^{{tree}}": (0, head_tree),
                       f"merge-base --is-ancestor {SHA_B} {SHA_C}": (ancestor, "")})


def fails_merge(module, run, evidence="pull_request"):
    try:
        module.verify(SHA_A, SHA_C, SHA_B, TREE_V, evidence, run)
    except module.MergeError:
        return True
    return False


def probe_counts_schema(module):
    for edit in (lambda d: d["suites"].pop("toolkit"), lambda d: d["suites"].update(extra={"tests": 1}),
                 lambda d: d["suites"]["toolkit"].pop("tests"), lambda d: d["suites"]["toolkit"].update(more=1)):
        doc = counts_doc()
        edit(doc)
        try:
            module.validate(doc)
        except module.CountsError:
            continue
        raise AssertionError("counts schema drift accepted")


def probe_counts_values(module):
    for value in (True, 0, -1, "153", 153.0, None):
        doc = counts_doc()
        doc["suites"]["toolkit"]["tests"] = value
        try:
            module.validate(doc)
        except module.CountsError:
            continue
        raise AssertionError(f"count value {value!r} accepted")


def probe_counts_reason(module):
    doc = counts_doc()
    doc["approved_reductions"] = [{"suite": "toolkit", "key": "tests", "from": 153, "to": 150, "reason": "short"}]
    try:
        module.validate(doc)
    except module.CountsError:
        return
    raise AssertionError("reduction without a reason accepted")


def probe_counts_reduction(module):
    base, head = counts_doc(), counts_doc()
    head["suites"]["toolkit"]["tests"] = 150
    unapproved, _approved = module.reductions(base, head)
    assert unapproved == ["toolkit.tests:153->150"], "unrecorded decrease not reported"


def decreased(record=False):
    def edit(doc):
        doc["suites"]["k8s_runtime_apply_tests"]["tests"] -= 1
        if record:
            old = doc["suites"]["k8s_runtime_apply_tests"]["tests"] + 1
            doc["approved_reductions"].append({"suite": "k8s_runtime_apply_tests", "key": "tests", "from": old, "to": old - 1,
                                               "reason": "Two engine tests merged into one parametrized test (reviewed)."})
    return counts_text(edit)


def probe_select_unapproved_decrease(module):
    analysis = module_analysis(module, {COUNTS: decreased()})
    assert fails_with(module, analysis.select, changes(COUNTS)), "unrecorded count decrease accepted"


def probe_select_approved_decrease(module):
    report = module_analysis(module, {COUNTS: decreased(record=True)}).select(changes(COUNTS))
    assert report["full_ci_required"] and "expected-count-reduction" in report["high_risk"], "recorded decrease not high-risk"


def increased():
    def edit(doc):
        doc["suites"]["k8s_runtime_apply_tests"]["tests"] += 2
        doc["suites"]["k8s_runtime_apply_tests"]["mutations"] += 5
    return counts_text(edit)


def probe_count_increase_is_normal(module):
    report = module_analysis(module, {COUNTS: increased(), "scripts/local-workflow/k8s_runtime_apply.py": apply_fake_change()}).select(
        changes(COUNTS, "scripts/local-workflow/k8s_runtime_apply.py"))
    assert report["selected"] == ["kubernetes_runtime", "kubernetes_runtime_plan", "kubernetes_runtime_apply",
                                  "emulator_contracts_ledger_tests"], "count increase selected " + str(report["selected"])
    assert not report["full_ci_required"], "Fake-only change with a count increase required Full CI"


def probe_counts_suites_loaded(module):
    text = module.Tree().read(FULL).replace('load("toolkit")', 'load("toolkit_renamed")')
    probe_analysis_error(module, module.Tree().with_files({FULL: text}), "expected_count_suites_differ_from_steps:")


def probe_terraform_security_list(module):
    text = module.Tree().read("infra/modules/vpc/outputs.tf") + '\nresource "aws_security_group" "x" {}\n'
    probe_analysis_error(module, module.Tree().with_files({"infra/modules/vpc/outputs.tf": text}), "terraform_security_files_differ")


def probe_diff_risk(module):
    path = "infra/modules/developer_access/variables.tf"
    text = module.Tree().read(path) + '\nvariable "extra_cidr" {\n  type = string\n}\n'
    report = module_analysis(module, {path: text}).select(changes(path))
    assert report["full_ci_required"] and report["owner_dispatch_required"], "security-sensitive Terraform change not flagged"


def probe_guard_diff(module):
    path = "scripts/local-workflow/k8s_runtime.py"
    text = module.Tree().read(path).replace("def refuse_operation(name):", "def refuse_operation(name):\n    # operation_not_approved stays\n", 1)
    report = module_analysis(module, {path: text}).select(changes(path))
    assert "real-operation-guard-change" in report["high_risk"] and report["owner_dispatch_required"], "guard change not flagged"


def probe_automatic(module):
    report = module_analysis(module, {}).select(changes("infra/modules/vpc/routing.tf"))
    assert report["full_ci_required"] and report["full_ci_automatic"] and not report["owner_dispatch_required"], \
        "path-filtered change not required and automatic"


def probe_count_selects_suite(module):
    network = counts_text(lambda doc: doc["suites"]["network"].update(native_tests=16))
    selected = module_analysis(module, {COUNTS: network}).select(changes(COUNTS))["selected"]
    assert selected == ["network"], "changed suite selected " + str(selected)


def probe_verdict(module):
    report = {"full_ci_required": True, "owner_dispatch_required": True, "high_risk": {"x": []}}
    assert "FULL MODE - SECURITY-SENSITIVE LINES" in module.verdict(report), "security-sensitive line verdict missing"


def probe_hard_coded_count(module):
    problems = module.check_workflow("terraform-offline-ci.yml", workflow_text("terraform-offline-ci.yml").replace(
        'result.testsRun != load("toolkit")["tests"]', "result.testsRun != 153"), impact_map())
    assert any("hard-coded-expected-count" in problem for problem in problems), "hard-coded count accepted"


IMPACT, TRIGGER, SAFETY_CHECKS, GENERATOR, MERGE = "impact.py", "full_ci_trigger.py", "safety_checks.py", "pr_safety_workflow.py", "merge_check.py"
COUNTS_MODULE = "expected_counts.py"
MUTATIONS = [
    (IMPACT, 'require(not unmapped, "unmapped_paths', 'require(True or not unmapped, "unmapped_paths', probe_unmapped),
    (IMPACT, 'if len(changes) > self.mapping["max_changed_files"]:', 'if False:', probe_too_many),
    (IMPACT, 'require(parents[2:3] == [head_sha_expected],', 'require(True,', probe_merge),
    (IMPACT, 'require(len(parents) == 3, "checkout_is_not_a_merge_commit")', 'require(True, "checkout_is_not_a_merge_commit")', probe_merge),
    (IMPACT, '*self.mapping["companions"].get(current, ())', '*()', probe_companion),
    (IMPACT, '                if needed not in selected:', '                if False:', probe_prerequisites),
    (IMPACT, 'for dependent in sorted(self.terraform.all_dependents(config)):', 'for dependent in []:', probe_dependents),
    (IMPACT, 'require(PROVIDER_SOURCE.match(value),', 'require(True,', probe_module_source),
    (IMPACT, 'require(target in self.configurations,', 'require(True,', probe_local_source),
    (IMPACT, '                data |= tree.under(candidate)\n                named |=', '                named |=', probe_dir_inputs),
    (IMPACT, '                named |= {name for name in tree.under(candidate) if name.endswith(".py")}', '                pass', probe_dir_code),
    (IMPACT, 'code |= self.by_stem.get(alias.name.split(".")[0], set())', 'pass', probe_imports),
    (IMPACT, 'return sorted(category for category, patterns in self.mapping["high_risk"].items() if matches(path, patterns))', 'return []', probe_high_risk),
    (IMPACT, 'out.append("[^/]*")', 'out.append(".*")', probe_glob),
    (IMPACT, 'wanted = "success" if step_id in expected else "skipped"', 'wanted = outcome', probe_verify),
    (IMPACT, 'require(not unmapped, "tracked_files_unmapped:"', 'require(True, "tracked_files_unmapped:"', probe_coverage),
    (IMPACT, 'require(set(classified) == set(self.steps.order),', 'require(True,', probe_classification),
    (IMPACT, 'if old != step["raw"] and step["id"] in selectable:', 'if False:', probe_definitions),
    (TRIGGER, 'require(parents[2:3] == [event_head],', 'require(True,', probe_trigger_pr_head),
    (TRIGGER, 'require(owner and env.get("ACTOR") == owner and env.get("TRIGGERING_ACTOR") == owner,', 'require(owner,', probe_trigger_actor),
    (TRIGGER, 'require(ref.startswith("refs/heads/") and ref != "refs/heads/main",', 'require(ref.startswith("refs/heads/"),', probe_trigger_ref),
    (TRIGGER, 'require(expected == run_sha,', 'require(True,', probe_trigger_sha),
    (TRIGGER, 'require(runner(["merge-base", "--is-ancestor", main, "HEAD"])[0] == 0,', 'require(True,', probe_trigger_main),
    (TRIGGER, 'raise TriggerError("event_not_allowed_for_full_ci:" + event)', 'return record', probe_trigger_event),
    (TRIGGER, 'require(head == run_sha, "checkout_is_not_the_run_commit")', 'require(True, "checkout_is_not_the_run_commit")', probe_trigger_checkout),
    (TRIGGER, 'require(reason in REASONS,', 'require(True,', probe_trigger_reason),
    (SAFETY_CHECKS, 'if data.get("permissions") != {"contents": "read"}:', 'if False:', probe_permissions),
    (SAFETY_CHECKS, 'if not PINNED.match(uses):', 'if False:', probe_pinned),
    (SAFETY_CHECKS, 'elif set(on) != ALLOWED_TRIGGERS[name]:', 'elif False:', probe_triggers),
    (SAFETY_CHECKS, 'if on.get("workflow_dispatch") != REHEARSAL_DISPATCH:', 'if False:', probe_rehearsal),
    (SAFETY_CHECKS, 'if "pull_request" in on:', 'if False:', probe_high_risk_paths),
    (SAFETY_CHECKS, 'if pull != {"branches": ["main", "integration/**"]}:', 'if False:', probe_every_pr),
    (SAFETY_CHECKS, '.get("persist-credentials") is not False:', '.get("persist-credentials") is None and False:', probe_persist),
    (SAFETY_CHECKS, '        if pattern.search(text):', '        if False:', probe_forbidden),
    (SAFETY_CHECKS, 'not 0 < timeout <= limit', 'False', probe_timeout),
    (SAFETY_CHECKS, 'if job.get("name") != full["job_name"] or job.get("timeout-minutes") != full["timeout_minutes"]:', 'if False:', probe_check_name),
    (SAFETY_CHECKS, '            if pattern.search(line):', '            if False:', probe_secret_scan),
    (SAFETY_CHECKS, 'if SECRET_NAMES.search(name) and', 'if False and', probe_secret_names),
    (SAFETY_CHECKS, 'if process.returncode != 1 or ("Refused (" + expected + ")") not in output:', 'if process.returncode not in (0, 1):', probe_guards),
    (SAFETY_CHECKS, '        ast.parse(text, filename=path)', '        pass', probe_syntax),
    (SAFETY_CHECKS, '        json.loads(text)', '        pass', probe_syntax),
    (SAFETY_CHECKS, '        list(yaml.safe_load_all(text))', '        pass', probe_syntax),
    (SAFETY_CHECKS, '        if process.returncode:\n            raise ValueError', '        if False:\n            raise ValueError', probe_syntax),
    (GENERATOR, 'return "\\n".join([lines[0], "        if: " + condition] + lines[1:])', 'return raw', probe_generator_condition),
    (GENERATOR, '        if step["id"] in full_only:\n            continue', '        if False:\n            continue', probe_generator_full_only),
    (MERGE, 'require(parents[1:2] == [base], "squash_parent_is_not_the_reviewed_base_main")', 'require(True, "squash_parent_is_not_the_reviewed_base_main")', probe_merge_parent),
    (MERGE, 'require(squash_tree == verified_tree,', 'require(True,', probe_merge_tree),
    (MERGE, 'require(merged == verified_tree,', 'require(True,', probe_merge_evidence),
    (MERGE, 'require(git("rev-parse", reviewed_head + "^{tree}") == verified_tree,', 'require(True,', probe_merge_dispatch_tree),
    (MERGE, 'require(runner(["merge-base", "--is-ancestor", base, reviewed_head])[0] == 0,', 'require(True,', probe_merge_dispatch_base),
    (TRIGGER, 'require(head.get("ref") == branch,', 'require(True,', probe_trigger_binding),
    (TRIGGER, 'require(head.get("sha") == expected, "dispatch_pull_request_head_mismatch")', 'require(True, "dispatch_pull_request_head_mismatch")', probe_trigger_binding),
    (TRIGGER, 'require(base.get("ref") == "main", "dispatch_pull_request_base_not_main")', 'require(True, "dispatch_pull_request_base_not_main")', probe_trigger_binding),
    (TRIGGER, 'require(pull.get("state") == "open",', 'require(True,', probe_trigger_binding),
    (TRIGGER, 'require(pull != "not_found",', 'require(True,', probe_trigger_not_found),
    (TRIGGER, 'if pull is None:\n        return NOT_VERIFIED', 'if pull is None:\n        return "VERIFIED_BY_PUBLIC_API"', probe_trigger_unverified),
    (COUNTS_MODULE, 'require(not missing and not unknown,', 'require(True,', probe_counts_schema),
    (COUNTS_MODULE, 'require(isinstance(values, dict) and sorted(values) == sorted(keys),', 'require(isinstance(values, dict),', probe_counts_schema),
    (COUNTS_MODULE, 'return type(value) is int and value > 0', 'return isinstance(value, (int, float, str)) or value is None', probe_counts_values),
    (COUNTS_MODULE, 'require(isinstance(record["reason"], str) and len(record["reason"].strip()) >= 20,', 'require(True,', probe_counts_reason),
    (COUNTS_MODULE, '(approved if (suite, key, old, value) in records else unapproved).append(entry)', 'approved.append(entry)', probe_counts_reduction),
    (IMPACT, 'require(not unapproved, "expected_count_decrease_without_approved_reductions_record:"', 'require(True, "expected_count_decrease_without_approved_reductions_record:"', probe_select_unapproved_decrease),
    (IMPACT, 'risks["expected-count-reduction"].append(path)', 'pass', probe_select_approved_decrease),
    (IMPACT, 'steps |= self.suite_steps[suite]', 'pass', probe_count_selects_suite),
    (IMPACT, 'inputs.discard(COUNTS_FILE)', 'pass', probe_count_increase_is_normal),
    (IMPACT, 'require(set(self.suite_steps) == set(expected_counts.SCHEMA),', 'require(True,', probe_counts_suites_loaded),
    (IMPACT, 'require(computed == mapping["high_risk"]["terraform-security-boundary"],', 'require(True,', probe_terraform_security_list),
    (IMPACT, 'if lines is None or any(re.search(keywords, line, re.I) for line in lines):', 'if False:', probe_diff_risk),
    (IMPACT, 'automatic = large_decision is not None or any(matches(path, self.full_ci_paths()) for path in changed_paths)', 'automatic = True', probe_diff_risk),
    (IMPACT, '"owner_dispatch_required": required and not automatic}', '"owner_dispatch_required": False}', probe_guard_diff),
    (IMPACT, 'required = bool(risks)', 'required = False', probe_automatic),
    (IMPACT, '    if report["owner_dispatch_required"]:', '    if False:', probe_verdict),
    (SAFETY_CHECKS, 'if HARD_CODED_COUNT.search(text):', 'if False:', probe_hard_coded_count),
    (RUNNER, 'require(len(names) == len(set(names)), "duplicate_task_id")', 'pass', probe_runner_duplicate_task),
    (RUNNER, 'require(len(observed) == len(set(observed)), "duplicate_result_id")', 'pass', probe_runner_duplicate_result),
    (RUNNER, 'require(set(observed) == set(expected), "result_inventory_mismatch")', 'pass', probe_runner_missing_result),
    (RUNNER, 'require(os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0, "child_nonzero_exit")', 'pass', probe_runner_exit),
    (RUNNER, 'require(not residual, "residual_process_group")', 'pass', probe_runner_residual),
    (RUNNER, 'require(group == pid, "child_group_not_established")', 'pass', probe_runner_group),
    (RUNNER, 'require(type(workers) is int and 1 <= workers <= available_workers(), "worker_limit")', 'pass', probe_runner_worker_limit),
    (RUNNER, 'require(deadline > time.monotonic(), "global_deadline")', 'pass', probe_runner_deadline),
    (RUNNER, 'require(value["verdict"] == "detected", "mutation_not_detected:" + name)', 'pass', probe_runner_verdict),
    (RUNNER, 'require(type(value["inline_baseline"]) is bool and value["inline_baseline"] == expected_inline,\n            "mutation_baseline_mismatch:" + name)', 'pass', probe_runner_inline_baseline),
    (RUNNER, '            and result == expected, "test_not_passed:" + test_id)', '            , "test_not_passed:" + test_id)', probe_runner_test_failure),
    (RUNNER, 'require(value["baselines"] == sorted(witnesses), "baseline_witness_mismatch:" + test_id)', 'pass', probe_runner_witness),
    (RUNNER, 'require(not set(mapping) & set(inline) and set(mapping) | set(inline) == scenarios,\n            "baseline_inventory_mismatch")', 'pass', probe_runner_baseline_map),
    (RUNNER, 'require(cache_fingerprint(cache) == fingerprint, "cache_changed_after_task")', 'pass', probe_runner_cache),
    (RUNNER, 'require(left == right, "serial_parallel_evidence_mismatch")', 'pass', probe_runner_equivalence),
    (RUNNER, '    validate_diagnostic(item)\n    print("Runtime failure diagnostic:', '    pass\n    print("Runtime failure diagnostic:', probe_runner_diagnostic),
    (RUNNER, '    if receipt_expected is None:', '    if True:', probe_runner_explicit_counts),
    (RUNNER, 'process = subprocess.Popen(argv, close_fds=True)', 'process = subprocess.Popen(argv, close_fds=False)',
     probe_runner_clean_descriptors),
    (RUNNER, '        return returncode', '        return 0', probe_runner_exit_status),
    (RUNNER, '    if not args.clean_child:', '    if False:', probe_runner_relaunch),
    (RUNNER, '            holder[0].send_signal(signum)', '            pass', probe_runner_signal_forwarding),
    (RUNNER, '    if signum != signal.SIGKILL:', '    if True:', probe_runner_kill_status),
    (RUNNER, '        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signum})', '        pass', probe_runner_blocked_signal_status),
    (RUNNER, '    return 128 + signum', '    return 0', probe_runner_signal_fallback),
    (GENERATOR, "\"${{ steps.impact.outputs.full_ci_required == 'true' }}\"",
     "\"${{ contains(fromJSON(steps.impact.outputs.selected), 'storage_after_modules') }}\"", probe_generator_full_mode),
    (IMPACT, '    if report.get("mode") == "FULL":\n        expected |= full_mode', '    if False:\n        expected |= full_mode',
     probe_verify_full_mode),
    (SAFETY_CHECKS, 'if len(ALLOWED_TRIGGERS) > WORKFLOW_BUDGET or len(names) > WORKFLOW_BUDGET:', 'if False:',
     probe_workflow_budget),
]


def mutant(filename, old, new):
    source = (HERE / filename).read_text(encoding="utf-8")
    if source.count(old) != 1:
        raise AssertionError(f"mutation target must occur exactly once in {filename}: {old!r}")
    module = types.ModuleType("mutant_" + filename[:-3])
    module.__file__ = str(HERE / filename)
    exec(compile(source.replace(old, new), module.__file__, "exec"), module.__dict__)  # noqa: S102
    return module


class ImpactTests(unittest.TestCase):
    def test_glob_semantics(self):
        probe_glob(impact)
        self.assertTrue(impact.matches(".github/workflows/x.yml", [".github/**"]))
        self.assertTrue(impact.matches("infra/iam.tf", ["infra/**/iam.tf"]))
        self.assertTrue(impact.matches("docs/.gitkeep", ["**/.gitkeep"]))

    def test_map_is_consistent_and_covers_every_tracked_file(self):
        self.assertEqual(impact.repository_analysis().coverage(), len(tree().files))
        mapping = impact_map()
        fixed = set(mapping["configurations"])
        planned = set(mapping.get("planned_configurations", {}))
        self.assertFalse(fixed & planned)
        self.assertGreaterEqual(len(fixed), 22)
        self.assertIn("infra/modules/context", fixed | planned)
        # Independently enumerate the registered optional configurations which
        # actually have tracked top-level Terraform files. Fixed roots remain
        # mandatory; an unregistered extra or missing fixed root must fail.
        present = {name for name in planned if any(
            Path(path).parent.as_posix() == name and path.endswith((".tf", ".tf.json"))
            for path in tree().files)}
        self.assertEqual(set(analysis().terraform.configurations), fixed | present)
        context = "infra/modules/context"
        optional_map = copy.deepcopy(mapping)
        # Exercise the registered optional case even after context is promoted
        # to fixed in a future separately reviewed map change.
        if context in optional_map["configurations"]:
            optional_map.setdefault("planned_configurations", {})[context] = optional_map["configurations"].pop(context)
        snapshot = tree()
        dependents = analysis().terraform.all_dependents(context)
        absent = snapshot.with_files({p: None for p in snapshot.under(context)})
        if dependents:
            with self.assertRaisesRegex(impact.ImpactError, "module_source_not_a_configuration"):
                impact.Terraform(absent, optional_map)
            self.assertTrue(dependents <= fixed | planned)
            # For the isolated positive fixture remove its inbound call sites too.
            for configuration in dependents:
                optional_map["configurations"].pop(configuration, None)
                optional_map["planned_configurations"].pop(configuration, None)
            absent = absent.with_files({p: None for conf in dependents for p in snapshot.under(conf)})
        self.assertNotIn(context, impact.Terraform(absent, optional_map).configurations)
        added = absent.with_files({context + "/main.tf": "locals {}\n"})
        self.assertEqual(set(impact.Terraform(added, optional_map).configurations),
                         set(impact.Terraform(absent, optional_map).configurations) | {context})
        with self.assertRaisesRegex(impact.ImpactError, "configurations_do_not_match_map"):
            impact.Terraform(added.with_files({"infra/modules/unregistered-ci-fixture/main.tf": "locals {}\n"}), optional_map)
        required = "infra/modules/vpc"
        with self.assertRaisesRegex(impact.ImpactError, "configurations_do_not_match_map"):
            impact.Terraform(added.with_files({p: None for p in added.under(required)}), optional_map)

    def test_documentation_runs_always_on_checks_only(self):
        report = analysis().select(changes("docs/deployment-configuration.md", "AGENTS.md", "infra/README.md"))
        self.assertEqual(report["selected"], [])
        self.assertFalse(report["full_ci_required"])

    def test_claude_harness_is_mapped_and_guard_self_test_passes(self):
        harness = ["CLAUDE.md", ".claude/settings.json", ".claude/hooks/pre_tool_guard.py",
                   ".claude/skills/verify-change/SKILL.md", ".claude/skills/evidence-package/SKILL.md",
                   ".claude/agents/code-reviewer.md", ".claude/agents/security-reviewer.md"]
        mapping = impact_map()
        rule = [r for r in mapping["rules"] if r["id"] == "claude-code-harness"]
        self.assertEqual([r["paths"] for r in rule], [harness])
        self.assertEqual(mapping["high_risk"]["claude-code-harness"], ["CLAUDE.md", ".claude/**"])
        for path in harness:
            self.assertEqual(analysis().high_risk(path), ["claude-code-harness"])
            self.assertTrue(analysis().select(changes(path))["full_ci_required"], path)
        self.assertEqual(analysis().select(changes(*harness))["selected"], [])
        for unknown in (".claude/unknown.json", ".claude/skills/new/SKILL.md", ".claude/rules/x.md",
                        "new-top-level/file.txt"):
            self.assertIn("unmapped_paths", fails(analysis().select, changes(unknown)), unknown)
        docs = analysis().select(changes("README.md", "docs/architecture-v2.md"))
        self.assertEqual((docs["selected"], docs["full_ci_required"]), ([], False))
        terraform = analysis().select(changes("infra/modules/vpc/main.tf"))
        self.assertIn("vpc", terraform["selected"])
        self.assertTrue(terraform["full_ci_required"])
        workflow = safety_checks.yaml.safe_load((REPO / FULL).read_text(encoding="utf-8"))
        self.assertEqual(set(safety_checks.triggers(workflow)), {"workflow_call", "workflow_dispatch"})
        self.assertEqual(analysis().full_ci_paths(),
                         [p for patterns in mapping["high_risk"].values() for p in patterns])
        for pattern in (p for patterns in mapping["high_risk"].values() for p in patterns):
            self.assertTrue(impact.matches(pattern.replace("**", "x").replace("*", "x"), [pattern]), pattern)
        settings = json.loads((REPO / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["effortLevel"], "medium")
        self.assertNotIn("allow", settings["permissions"])
        deny = settings["permissions"]["deny"]
        for entry in ("mcp__github__merge_pull_request", "mcp__github__enable_pr_auto_merge", "Bash(gh pr merge *)",
                      "Read(//**/*.tfstate)", "Read(//**/*.tfstate.*)", "Read(//**/*.tfplan)", "Read(//**/*.tfplan.*)",
                      "Read(//**/.env)", "Read(//**/.env.*)", "Read(//**/*.pem)", "Read(//**/*.key)",
                      "Read(~/.aws/**)", "Read(~/.ssh/**)", "Read(//**/local.auto.tfvars)"):
            self.assertIn(entry, deny)
        # Native Read/Edit defense-in-depth must cover the reviewed sensitive names and stores.
        for path in ["//**/*.tfstate","//**/*.tfstate.*","//**/*.tfplan","//**/*.tfplan.*","//**/tfplan","//**/planout","//**/plan.out","//**/.terraform.tfstate.lock.info","//**/local.auto.tfvars","//**/local.auto.tfvars.json","//**/*.local.tfvars","//**/*.local.tfvars.json","//**/*.tfbackend","//**/backend_override.tf","//**/backend_override.tf.json","//**/.env","//**/.env.*","//**/*.pem","//**/*.key","//**/*.p12","//**/*.pfx","//**/*.jks","//**/*.keystore","//**/id_rsa","//**/id_ed25519","//**/id_ecdsa","//**/.netrc","//**/.git-credentials","~/.aws/**","~/.ssh/**","~/.gnupg/**","~/.docker/**","~/.kube/**","~/.config/gh/**"]:
            for tool in ("Read", "Edit"):
                self.assertIn("%s(%s)" % (tool, path), deny)
        self.assertFalse([d for d in deny if "terraform.tfvars" in d or "features.auto.tfvars" in d])
        [group] = settings["hooks"]["PreToolUse"]
        [handler] = group["hooks"]
        self.assertEqual(set(group["matcher"].split("|")),
                         {"Bash", "Edit", "Write", "MultiEdit", "NotebookEdit", "Read", "Grep", "Glob"})
        self.assertEqual((handler["type"], handler["timeout"], handler["onFailure"]), ("command", 10, "block"))
        self.assertIn('$CLAUDE_PROJECT_DIR/.claude/hooks/pre_tool_guard.py', handler["command"])
        for name in ("code-reviewer", "security-reviewer"):
            front = (REPO / ".claude/agents" / (name + ".md")).read_text(encoding="utf-8").split("---")[1]
            fields = dict(line.split(": ", 1) for line in front.strip().splitlines())
            self.assertEqual((fields["tools"], fields["disallowedTools"], fields["model"], fields["maxTurns"]),
                             ("Read, Grep, Glob", "Bash, Edit, Write, NotebookEdit", "inherit", "25"))
        guard = REPO / ".claude/hooks/pre_tool_guard.py"
        for flags in ([], ["-O"]):
            run = subprocess.run([sys.executable, *flags, str(guard), "--self-test"], capture_output=True, text=True,
                                 timeout=60, check=False)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn(", 0 failures", run.stdout)
        frozen = json.dumps(GUARD_FIXTURES, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(frozen).hexdigest(), GUARD_FIXTURES_SHA256)
        with tempfile.TemporaryDirectory() as out:
            out = os.path.realpath(out)

            def fill(value):
                if isinstance(value, str):
                    return value.replace("{REPO}", str(REPO.resolve())).replace("{OUT}", out)
                return {k: fill(v) for k, v in value.items()} if isinstance(value, dict) else value

            for manifest, digest in ((GUARD_R1_FIXTURES, GUARD_R1_FIXTURES_SHA256),
                                     (GUARD_R1_PUSH_FIXTURES, GUARD_R1_PUSH_FIXTURES_SHA256)):
                self.assertEqual(hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest(), digest)
            for _kind, link, target in GUARD_FIXTURES["setup"] + GUARD_R1_FIXTURES["setup"]:
                os.symlink(fill(target), fill(link))

            def decide(stdin, flags=()):
                run = subprocess.run([sys.executable, *flags, str(guard)], input=stdin, capture_output=True, text=True,
                                     timeout=20, check=False, env={"PATH": "/usr/bin:/bin", "HOME": out})
                self.assertEqual(run.returncode, 0, run.stderr)
                if not run.stdout.strip():
                    return "allow"
                output = json.loads(run.stdout)["hookSpecificOutput"]
                self.assertEqual(output["hookEventName"], "PreToolUse")
                self.assertIn(output["permissionDecision"], ("deny", "ask"))
                return output["permissionDecision"]

            for flags in ([], ["-O"]):
                for case in GUARD_FIXTURES["cases"] + GUARD_R1_FIXTURES["cases"] + GUARD_R1_PUSH_FIXTURES["cases"]:
                    event = fill(case["event"])
                    event.setdefault("cwd", fill(GUARD_FIXTURES["default_cwd"]))
                    self.assertEqual(decide(json.dumps(event), flags), case["expect"], (case["id"], flags))
                for case in GUARD_FIXTURES["malformed"]:
                    self.assertEqual(decide(case["stdin"], flags), case["expect"], (case["id"], flags))

        self.check_generated_ledger_edits(guard)

    def check_generated_ledger_edits(self, guard):
        """Exercise full Edit payloads against an isolated copy of public, validated inputs."""
        import runpy
        from unittest.mock import patch

        hook = runpy.run_path(str(guard))
        evaluate = hook["evaluate"]
        snapshot, index = hook["SNAPSHOT"], hook["INDEX"]
        digest = lambda data: hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = root / hook["LEDGER"]
            ledger.mkdir(parents=True)
            source = REPO / hook["LEDGER"]
            validator = Path("scripts") / "emulator-evidence" / "harvest.py"
            (root / validator).parent.mkdir(parents=True)
            (root / validator).write_bytes((REPO / validator).read_bytes())
            manifest = []
            for path in sorted(source.glob("*-attempt-*.json")):
                raw = path.read_bytes()
                (ledger / path.name).write_bytes(raw)
                manifest.append(path.name + "=" + digest(raw) + "\n")
            current = {name: (source / name).read_bytes() for name in (snapshot, index)}
            # Substitute a smaller historical fixture for the exact recovery pins. The spent exception of the Guard
            # keeps the hash of the harvester of its time, so a later harvester is pinned for this copy only.
            self.assertRegex(hook["HARVEST"], r"\A[0-9a-f]{64}\Z")
            harvester = digest((root / validator).read_bytes())
            previous = {name: b"fixture-old" for name in current}
            pins = {name: (digest(previous[name]), digest(current[name])) for name in current}
            for name, raw in previous.items():
                (ledger / name).write_bytes(raw)

            def event(name, **updates):
                fields = dict(file_path=str(ledger / name), old_string=previous[name].decode(),
                              new_string=current[name].decode())
                fields.update(updates)
                return json.dumps({"tool_name": "Edit", "tool_input": fields})

            with patch.dict(evaluate.__globals__, REPO=root, PROJECTIONS=pins,
                            RECOVERED=digest("".join(manifest).encode()), EXPECTED_FILES=len(manifest) + 1,
                            NEXT_RUN=999, HARVEST=harvester):
                self.assertEqual(evaluate(event(snapshot))[0], "ask")
                with patch.dict(evaluate.__globals__, HARVEST="0" * 64):
                    self.assertEqual(evaluate(event(snapshot))[0], "deny")
                self.assertEqual(evaluate(event(index))[0], "deny")
                for bad in ({"old_string": ""}, {"new_string": "{}"}, {"replace_all": True},
                            {"file_path": str(ledger) + "/./" + snapshot},
                            {"file_path": str(ledger / manifest[0].split("=")[0])}):
                    self.assertEqual(evaluate(event(snapshot, **bad))[0], "deny")
                (ledger / snapshot).write_bytes(current[snapshot])
                self.assertEqual(evaluate(event(index))[0], "ask")
                alias = root / "alias"
                alias.symlink_to(ledger / index)
                self.assertEqual(evaluate(event(index, file_path=str(alias)))[0], "deny")
                os.link(ledger / index, root / "second-name")
                self.assertEqual(evaluate(event(index))[0], "deny")
                (root / "second-name").unlink()
                self.assertEqual(evaluate(event(index, new_string=current[index].decode() + "x"))[0], "deny")
                original = ledger / manifest[0].split("=")[0]
                linked = root / "linked"
                os.link(original, linked)
                self.assertEqual(evaluate(event(index, file_path=str(linked)))[0], "deny")
                self.assertEqual(evaluate(json.dumps({"tool_name": "Bash",
                    "tool_input": {"command": "tee " + str(linked)}}))[0], "deny")
                linked.unlink()

                # Reconstruct the last historical insertion as a single-row fixture.
                # The guard admits one push run only, so runs dispatched after the
                # newest push run are left out of this isolated copy.
                full = json.loads(current[snapshot])
                rows = full["workflows"][hook["REHEARSAL"]]
                later = set()
                while rows[0]["event"] != "push":
                    row = rows.pop(0)
                    later |= {f'{row["id"]}-attempt-{n}.json' for n in range(1, row["attempt"] + 1)}
                if later:
                    for name in later:
                        (ledger / name).unlink()
                    manifest = [v for v in manifest if v.split("=")[0] not in later]
                    tool = runpy.run_path(str(root / validator))
                    entries = {}
                    for path in ledger.glob("*-attempt-*.json"):
                        entry = json.loads(path.read_bytes())
                        entries[entry["run"]["id"], entry["run"]["attempt"]] = entry
                    current[snapshot] = hook["serialize_snapshot"](full)
                    current[index] = tool["render_index"](entries, full, tool["reconcile"](full, entries)).encode()
                latest = rows.pop(0)
                stamp = "2026-11-22T00:00:00Z"
                full["retrieved_at"] = stamp
                previous[snapshot] = hook["serialize_snapshot"](full)
                (ledger / snapshot).write_bytes(previous[snapshot])
                single = {name: ("", digest(previous[name])) for name in current}
                retained = "".join(v for v in manifest if not v.startswith(str(latest["id"]) + "-"))
                with patch.dict(evaluate.__globals__, PROJECTIONS=single, RECOVERY_TIME=stamp,
                                RECOVERED=digest(retained.encode()), EXPECTED_FILES=len(manifest),
                                NEXT_RUN=latest["number"], HARVEST=harvester):
                    self.assertEqual(evaluate(event(snapshot))[0], "ask")
                    for key, value in (("attempt", True), ("number", float(latest["number"])),
                                       ("id", latest["id"] + 1)):
                        invalid = json.loads(current[snapshot])
                        invalid["workflows"][hook["REHEARSAL"]][0][key] = value
                        self.assertEqual(evaluate(event(snapshot, new_string=json.dumps(invalid, indent=2)
                                                        + "\n"))[0], "deny")
                    (ledger / snapshot).write_bytes(current[snapshot])
                    self.assertEqual(evaluate(event(index))[0], "ask")
                pin = ledger / manifest[0].split("=")[0]
                pin.write_bytes(pin.read_bytes() + b" ")
                self.assertEqual(evaluate(event(index))[0], "deny")
                pin.unlink()
                self.assertEqual(evaluate(event(index))[0], "deny")

    def test_unmapped_and_oversized_changes_fail_closed(self):
        self.assertIn("unmapped_paths", fails(analysis().select, changes("new-top-level/file.txt", "docs/a.md")))
        self.assertIn("too_many_changed_files", fails(analysis().select, changes(*["docs/x%d.md" % index for index in range(301)])))
        probe_coverage(impact)

    def test_module_change_selects_sourcing_roots_and_prerequisites(self):
        report = analysis().select(changes("infra/modules/vpc/main.tf"))
        for step in ("vpc", "network", "committed_values", "dev", "platform", "api", "tfstate", "registry", "developer_access"):
            self.assertIn(step, report["selected"])
        self.assertEqual(report["selected"], [step for step in analysis().steps.order if step in report["selected"]])
        probe_dependents(impact)
        probe_companion(impact)
        probe_prerequisites(impact)

    def test_test_module_source_counts_as_dependency(self):
        steps, reasons = analysis().map_file("infra/modules/iam_account_policies/main.tf")
        self.assertIn("iam", steps)
        self.assertIn("sourced by infra/modules/iam_access", reasons)

    def test_markdown_in_a_configuration_is_not_terraform(self):
        _steps, reasons = analysis().map_file("infra/modules/vpc/README.md")
        self.assertFalse(any(reason.startswith("configuration ") for reason in reasons))

    def test_local_workflow_changes_select_their_tests_only(self):
        self.assertEqual(analysis().select(changes("scripts/local-workflow/k8s_runtime_apply.py"))["selected"],
                         ["kubernetes_runtime", "kubernetes_runtime_plan", "kubernetes_runtime_apply", "emulator_contracts_ledger_tests"])
        self.assertEqual(analysis().select(changes("scripts/local-workflow/mirror_images.py"))["selected"],
                         ["image_mirror", "emulator_contracts_ledger_tests"])
        probe_imports(impact)
        probe_dir_inputs(impact)
        check_dependency_overlays(self)

    def test_high_risk_paths_require_full_ci(self):
        guard = "scripts/local-workflow/preflight.py"
        altered = tree().read(guard) + "\n# operation_not_approved stays\n"
        report = pair({guard: altered}).select(changes(guard, FULL))
        self.assertTrue(report["full_ci_required"])
        self.assertEqual(sorted(report["high_risk"]), ["ci", "real-operation-guard-change", "security-boundary"])
        probe_high_risk(impact)

    def test_unsupported_module_sources_fail_closed(self):
        probe_module_source(impact)
        probe_local_source(impact)
        base = tree().with_files({"infra/modules/vpc/extra.tf": 'module "x" {\n  source = "git::https://example.invalid/m.git"\n}\n'})
        self.assertIn("unsupported_module_source", fails(impact.Terraform, base, impact.load_map(tree())))
        self.assertTrue(impact.PROVIDER_SOURCE.match("registry.terraform.io/hashicorp/aws"))

    def test_map_errors_fail_closed(self):
        probe_classification(impact)
        cases = {
            "map_references_unknown_step": lambda mapping: mapping["rules"][0]["steps"].append("nonexistent"),
            "prerequisite_after_step": lambda mapping: mapping["prerequisites"].update(dev=["committed_values"]),
            "configurations_do_not_match_map": lambda mapping: mapping["configurations"].pop("infra/modules/vpc"),
            "step_classified_twice": lambda mapping: mapping["steps"]["always"].append("dev"),
        }
        for message, edit in cases.items():
            self.assertIn(message, fails(impact.Analysis, with_map(edit)), message)
        renamed = tree().read(FULL).replace("        id: r1_r2_guards\n", "")
        self.assertIn("full_ci_step_without_id", fails(impact.Analysis, tree().with_files({FULL: renamed})))
        contracts = tree().read(".github/workflows/aws-emulator-contracts.yml").replace("Evidence ledger check", "Ledger check")
        self.assertIn("contracts_steps_do_not_match_map", fails(impact.Analysis, tree().with_files({".github/workflows/aws-emulator-contracts.yml": contracts})))

    def test_changed_step_definitions_are_selected(self):
        probe_definitions(impact)
        path = "fixture/steps.yml"
        text = "jobs:\n  probe:\n    steps:\n      - id: one\n        run: first\n"
        base = impact.Tree(names=[path], overrides={path: text})
        data, steps = impact.workflow_steps(base, path, "probe")
        data["jobs"]["probe"]["steps"][0]["run"] = "poisoned"
        steps[0]["run"] = "poisoned"
        clean, fresh = impact.workflow_steps(base, path, "probe")
        self.assertEqual(clean["jobs"]["probe"]["steps"][0]["run"], "first")
        self.assertEqual(fresh[0]["run"], "first")
        head = base.with_files({path: text.replace("first", "second")})
        self.assertEqual(impact.workflow_steps(head, path, "probe")[1][0]["run"], "second")
        with self.assertRaisesRegex(impact.ImpactError, "workflow_unparsable"):
            impact.workflow_steps(base.with_files({path: "jobs: ["}), path, "probe")
        with mock.patch.object(impact, "_CACHEABLE_CHARS", 0):
            self.assertEqual(impact.workflow_steps(base, path, "probe"), (clean, fresh))

    def test_merge_commit_is_verified(self):
        probe_merge(impact)
        with mock.patch.object(impact, "git", return_value=f"{SHA_A} {SHA_B} {SHA_C}\n"):
            self.assertEqual(impact.merge_changes(SHA_C), (SHA_B, SHA_A))

    def test_outcome_verification(self):
        probe_verify(impact)
        self.assertIn("impact_report_missing", fails(impact.verify, "/nonexistent/report.json", SAFETY, {}))


class GeneratorTests(unittest.TestCase):
    def test_committed_workflow_is_generated_and_gated(self):
        text = pr_safety_workflow.generate()
        self.assertEqual(text, (REPO / SAFETY).read_text(encoding="utf-8"))
        probe_generator_condition(pr_safety_workflow)
        probe_generator_full_only(pr_safety_workflow)
        self.assertLess(text.index("id: emulator_contracts_ledger_check"), text.index("id: storage_final"))
        self.assertIn("selectable_step_has_own_if", fails(pr_safety_workflow.with_condition, "      - name: x\n        if: always()", "c", "x"))

    def test_full_mode_runs_full_mode_steps(self):
        probe_generator_full_mode(pr_safety_workflow)
        probe_verify_full_mode(impact)
        probe_workflow_budget(safety_checks)
        check_terraform_timeouts(safety_checks)
        self.assertIn("FULL MODE - HIGH-RISK PATHS",
                      impact.verdict({"full_ci_required": True, "owner_dispatch_required": False, "high_risk": {"ci": []}}))


class TriggerTests(unittest.TestCase):
    def test_allowed_triggers(self):
        env, run = pull_request_case()
        record = full_ci_trigger.verify(env, run, fetch_of(None))
        self.assertEqual((record["head_sha"], record["tested_tree"], record["evidence"]), (SHA_C, SHA_D, "pull_request"))
        env, run = dispatch_case()
        record = full_ci_trigger.verify(env, run, fetch_of(good_pull()))
        self.assertEqual((record["pull_request"], record["head_sha"], record["reason"], record["pull_request_binding"]),
                         (97, SHA_C, "owner-milestone", "VERIFIED_BY_PUBLIC_API"))

    def test_refusals(self):
        for probe in (probe_trigger_pr_head, probe_trigger_actor, probe_trigger_ref, probe_trigger_sha, probe_trigger_main,
                      probe_trigger_event, probe_trigger_checkout, probe_trigger_reason, probe_trigger_binding, probe_trigger_unverified, probe_trigger_not_found):
            probe(full_ci_trigger)
        for env in ({"BASE_REF": "develop"}, {"PR_HEAD_SHA": "short"}):
            self.assertTrue(fails_trigger(full_ci_trigger, *pull_request_case(env=env)), env)
        for env in ({"REF": "refs/tags/v1"}, {"INPUT_PR": "0"}, {"INPUT_SHA": "A" * 40}, {"OWNER": ""}):
            self.assertTrue(fails_trigger(full_ci_trigger, *dispatch_case(env=env)), env)
        self.assertTrue(fails_trigger(full_ci_trigger, *pull_request_case(answers={"rev-list --parents -n 1 HEAD": (0, f"{SHA_A} {SHA_B}")})))


class MergeCheckTests(unittest.TestCase):
    def test_tree_and_parent(self):
        self.assertEqual(merge_check.verify(SHA_A, SHA_C, SHA_B, TREE_V, "pull_request", merge_runner())["tree"], TREE_V)
        self.assertEqual(merge_check.verify(SHA_A, SHA_C, SHA_B, TREE_V, "dispatch", merge_runner())["evidence"], "dispatch")
        for probe in (probe_merge_parent, probe_merge_tree, probe_merge_evidence, probe_merge_dispatch_tree, probe_merge_dispatch_base):
            probe(merge_check)
        self.assertTrue(fails_merge(merge_check, runner_for({f"rev-list --parents -n 1 {SHA_A}": (0, f"{SHA_A} {SHA_B} {SHA_C}")})))
        self.assertIn("evidence_kind_invalid", fails(merge_check.verify, SHA_A, SHA_C, SHA_B, TREE_V, "recomputed", merge_runner()))


class SafetyCheckTests(unittest.TestCase):
    def test_repository_workflows_secrets_and_guards_pass(self):
        self.assertEqual(safety_checks.check_workflows(), [])
        self.assertEqual(safety_checks.check_secrets(), [])
        self.assertEqual(safety_checks.check_guards(REPO, safety_checks.GUARD_COMMANDS[:2] + safety_checks.GUARD_COMMANDS[-3:]), [])

    def test_workflow_refusals(self):
        for filename in ("aws-emulator-contracts.yml", "pr-safety-ci.yml"):
            probe_workflow(safety_checks, filename, "        id: checkout",
                           "        id: checkout\n        uses: actions/checkout@" + "a" * 40,
                           ":public-git-only:")
            probe_workflow(safety_checks, filename, "http.followRedirects=false", "http.followRedirects=true",
                           ":offline-contracts-exact-policy" if filename.startswith("aws-") else ":generated-policy-drift")
        for probe in (probe_permissions, probe_pinned, probe_triggers, probe_rehearsal, probe_high_risk_paths, probe_every_pr,
                      probe_persist, probe_forbidden, probe_timeout, probe_check_name):
            probe(safety_checks)
        for name, old, new, label in (
                ("pr-safety-ci.yml", "runs-on: ubuntu-24.04", "runs-on: self-hosted", ":runner"),
                ("pr-safety-ci.yml", "cancel-in-progress: false", "cancel-in-progress: true", "cancelling-concurrency"),
                ("aws-emulator-contracts.yml", "  pull_request:\n", "  pull_request_target:\n", "privileged-trigger"),
                ("pr-safety-ci.yml", "      - name: Check changed files", "      - uses: actions/cache@0123456789abcdef0123456789abcdef01234567\n"
                 "      - name: Check changed files", "persistence-or-push"),
                ("terraform-offline-ci.yml", "      expected_head_sha:\n", "      expected_sha:\n", "dispatch-inputs"),
                ("pr-safety-ci.yml", "    runs-on: ubuntu-24.04\n", "    runs-on: ubuntu-24.04\n    if: false\n", "job-level-if")):
            probe_workflow(safety_checks, name, old, new, label)

    def test_secret_scan(self):
        probe_secret_scan(safety_checks)
        probe_secret_names(safety_checks)
        token = "ghp_" + "A" * 36
        self.assertTrue(safety_checks.scan_text("x", "token: " + token))
        self.assertTrue(safety_checks.scan_text("x", "aws_secret_access_key = " + "A1b2" * 10))
        for clean in ("aws_secret_access_key=DUMMY_SECRET", r"re.compile(r'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_')",
                      "('-----BEGIN RSA PRIVATE KEY', 'entry-private-key')", "AKIA_EXAMPLE"):
            self.assertEqual(safety_checks.scan_text("x", clean), [], clean)
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(safety_checks.check_secrets(Path(folder), [".env.example"]), [])

    def test_guards_and_syntax(self):
        probe_guards(safety_checks)
        probe_syntax(safety_checks)
        safety_checks.syntax_problem("ok.py", b"x = 1\n")
        safety_checks.syntax_problem("ok.yml", b"a: [1]\n---\nb: 2\n")
        block = b"a:\n${block_items}\nb: 2\n"
        safety_checks.syntax_problem("ok.template.yaml", block)
        for name, data in (("bad.yaml", block), ("bad.template.yaml", block + b"c: [\n"), ("bad.template.yaml", b"a:\n${x} y\nb: 2\n")):
            with self.subTest(name=name, data=data), self.assertRaises(safety_checks.yaml.YAMLError):
                safety_checks.syntax_problem(name, data)

    def test_changed_files_check(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def run(*args):
                subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
            run("init", "-q")
            run("config", "user.email", "ci@example.invalid")
            run("config", "user.name", "ci")
            (root / "a.txt").write_text("a\n")
            run("add", ".")
            run("commit", "-q", "-m", "base")
            (root / "bad.py").write_text("def (:\n")
            (root / "space.txt").write_text("trailing \n")
            (root / "ok.json").write_text("{}\n")
            run("add", ".")
            run("commit", "-q", "-m", "head")
            problems, count = safety_checks.check_changed("HEAD~1", "HEAD", root)
        self.assertEqual(count, 3)
        self.assertTrue(any(problem.startswith("bad.py:syntax") for problem in problems))
        self.assertTrue(any(problem.startswith("whitespace:") for problem in problems))


class ExpectedCountsTests(unittest.TestCase):
    def test_committed_counts_are_valid_and_exact(self):
        self.assertEqual(expected_counts.load("k8s_runtime_apply_tests"), counts_doc()["suites"]["k8s_runtime_apply_tests"])
        self.assertEqual(sorted(counts_doc()["suites"]), sorted(expected_counts.SCHEMA))
        self.assertIn("counts_unknown_suite", fails(expected_counts.load, "nonexistent"))
        self.assertIn("counts_unparsable", fails(expected_counts.parse, "{"))
        self.assertIn("counts_top_level_fields", fails(expected_counts.validate, {**counts_doc(), "generated_from_run": 1}))
        for probe in (probe_counts_schema, probe_counts_values, probe_counts_reason, probe_counts_reduction):
            probe(expected_counts)

    def test_count_changes_select_only_their_steps(self):
        probe_count_increase_is_normal(impact)
        probe_count_selects_suite(impact)
        probe_counts_suites_loaded(impact)
        probe_hard_coded_count(safety_checks)

    def test_decreases_fail_closed_unless_recorded(self):
        probe_select_unapproved_decrease(impact)
        probe_select_approved_decrease(impact)
        self.assertIn("counts_file_deleted", fails(analysis().select, [("D", COUNTS)]))


class HighRiskTests(unittest.TestCase):
    def test_security_boundary_terraform_starts_full_ci(self):
        for path in ("infra/modules/developer_access/main.tf", "infra/modules/tfstate_bucket/main.tf", "infra/modules/vpc/routing.tf"):
            report = pair({}).select(changes(path))
            self.assertIn("terraform-security-boundary", report["high_risk"], path)
            self.assertTrue(report["full_ci_automatic"] and not report["owner_dispatch_required"], path)
        probe_automatic(impact)
        probe_terraform_security_list(impact)

    def test_security_sensitive_lines_need_an_owner_dispatch(self):
        probe_diff_risk(impact)
        probe_guard_diff(impact)
        probe_verdict(impact)

    def test_normal_changes_need_no_full_ci(self):
        outputs = "infra/modules/vpc/outputs.tf"
        cases = {outputs: tree().read(outputs) + "\n# Outputs are documented in the README.\n",
                 "scripts/local-workflow/k8s_runtime_apply.py": apply_fake_change(),
                 "scripts/local-workflow/test_k8s_runtime_apply.py": tree().read("scripts/local-workflow/test_k8s_runtime_apply.py")
                 + "\n# subprocess and operation_not_approved appear in tests only\n"}
        for path, text in cases.items():
            report = pair({path: text}).select(changes(path))
            self.assertFalse(report["full_ci_required"], (path, report["high_risk"]))
            self.assertIn("NOT REQUIRED", impact.verdict(report))
        self.assertIn("OWNER REQUEST", impact.verdict({**report, "full_ci_required": True,
                                                       "notes": [impact.OWNER_REQUEST + "owner-milestone"]}))

        def asked(body, author="owner"):
            return impact.owner_full_request({"pull_request": {"body": body, "user": {"login": author}},
                                              "repository": {"owner": {"login": "owner"}}})
        self.assertEqual(asked("Text\r\n\r\nFull-CI: owner-milestone\r\nMore"), "owner-milestone")
        for body in (None, "", "Full-CI owner-milestone", "See Full-CI: owner-milestone"):
            self.assertIsNone(asked(body), body)
        self.assertIsNone(asked("Full-CI: owner-milestone", "other"))
        self.assertIsNone(impact.owner_full_request({"pull_request": {"body": "Full-CI: owner-milestone"}}))
        for body in ("Full-CI: other", "Full-CI:", "Full-CI: owner-milestone\nFull-CI: owner-milestone"):
            with self.assertRaisesRegex(impact.ImpactError, "owner_full_request_reason"):
                asked(body)

    def test_ci_logic_changes_start_full_ci(self):
        for path in ("scripts/ci/impact.py", "scripts/ci/expected_counts.py", ".github/workflows/terraform-offline-ci.yml"):
            report = pair({}).select(changes(path))
            self.assertTrue(report["full_ci_required"] and report["full_ci_automatic"], path)


class MutationTests(unittest.TestCase):
    def test_each_guard_mutation_is_detected(self):
        self.assertEqual(len(MUTATIONS), EXPECTED_MUTATIONS)
        undetected = []
        for filename, old, new, probe in MUTATIONS:
            module = mutant(filename, old, new)
            try:
                probe(module)
            except AssertionError:
                continue
            undetected.append(f"{filename}: {old[:70]!r}")
        self.assertEqual(undetected, [])


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    if not result.wasSuccessful() or result.skipped or result.testsRun != EXPECTED_TESTS or len(MUTATIONS) != EXPECTED_MUTATIONS:
        raise SystemExit("CI policy tooling tests failed, skipped or changed the reviewed counts.")
