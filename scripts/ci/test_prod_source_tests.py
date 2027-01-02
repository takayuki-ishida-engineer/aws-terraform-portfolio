"""Offline contract tests for the PROD source test register. No Terraform, network or cloud access."""
import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from integration_catalog import CatalogError
import prod_source_tests as subject

DIGEST = "a" * 64
FIXTURE = "infra/modules/sample_module/tests/sample.tftest.hcl"
VENDOR = "infra/modules/vendor_module/tests/vendor.tftest.hcl"
ROOT_FIXTURE = "infra/services/prod/ca-central-1/sample-root/tests/sample.tftest.hcl"
READER = "infra/services/prod/ca-central-1/sample-root/tests/check_sample.py"
GATED = "infra/modules/sample_module/tests/gated/sample.tftest.hcl"
CASE = "ops/sample/test_sample.py"
AWS = 'mock_provider "aws" {}\n\nrun "first" {\n  command = plan\n}\n\nrun "second" {\n  command = plan\n}\n'


def register():
    return {
        "schema": "prod-source-tests-v1",
        "static_only": [VENDOR],
        "tests": {
            GATED: {"gates": [{"condition": "var.prepared == null", "path": "infra/modules/sample_module/main.tf.json"},
                              {"condition": "var.inner == null", "path": "infra/modules/inner_module/main.tf"}],
                    "sha256": DIGEST, "tests": ["first"]},
            FIXTURE: {"sha256": DIGEST, "tests": ["first", "second"]},
            ROOT_FIXTURE: {"sha256": DIGEST, "tests": ["first"],
                           "reader": {"path": READER, "sha256": DIGEST, "report": {"status": "passed"}}},
            CASE: {"sha256": DIGEST, "tests": ["Case.test_one"]},
            subject.SELF_TEST: {"sha256": DIGEST, "tests": ["RegisterTests.test_reads_the_exact_shape"]},
        },
    }


class RegisterTests(unittest.TestCase):
    def refused(self, call, *arguments):
        with self.assertRaises(CatalogError):
            call(*arguments)

    def test_reads_the_exact_shape(self):
        document = subject.parse(json.dumps(register()))
        self.assertEqual(document, register())
        self.assertEqual(set(subject.pins(document)), {FIXTURE, GATED, ROOT_FIXTURE, READER, CASE, subject.SELF_TEST})

    def test_a_root_may_have_several_gates_of_its_own(self):
        top = "infra/services/prod/ca-central-1/sample-root"
        document, name = register(), top + "/tests/gated/sample.tftest.hcl"
        row = {"gates": [{"condition": "var.first == null", "path": top + "/first.tf"},
                         {"condition": "var.second == null", "path": top + "/second.tf"},
                         {"condition": "var.prepared == null", "path": "infra/stacks/sample/main.tf.json"}],
               "sha256": DIGEST, "tests": ["first"]}
        document["tests"] = dict(sorted({**document["tests"], name: row}.items()))
        self.assertEqual(subject.parse(json.dumps(document)), document)
        row["gates"][1]["path"] = "infra/services/prod/ca-central-1/other-root/second.tf"
        self.refused(subject.parse, json.dumps(document))

    def test_refuses_ambiguous_rows(self):
        def edit(change):
            document = register()
            change(document)
            return json.dumps(document)
        changes = {
            "schema": lambda d: d.update(schema="prod-source-tests-v2"),
            "extra_key": lambda d: d.update(waiver=[]),
            "static_and_executed": lambda d: d["static_only"].append(FIXTURE) or d["static_only"].sort(),
            "static_order": lambda d: d["static_only"].insert(0, "infra/modules/z/tests/z.tftest.hcl"),
            "test_order": lambda d: d.update(tests=dict(reversed(d["tests"].items()))),
            "unknown_tree": lambda d: d.update(tests=dict(sorted({**d["tests"], "docs/test_a.py": d["tests"][CASE]}.items()))),
            "digest": lambda d: d["tests"][FIXTURE].update(sha256="A" * 64),
            "no_ids": lambda d: d["tests"][FIXTURE].update(tests=[]),
            "id_order": lambda d: d["tests"][FIXTURE].update(tests=["second", "first"]),
            "id_twice": lambda d: d["tests"][FIXTURE].update(tests=["first", "first"]),
            "python_id": lambda d: d["tests"][CASE].update(tests=["Case.helper"]),
            "python_reader": lambda d: d["tests"][CASE].update(reader=d["tests"][ROOT_FIXTURE]["reader"]),
            "foreign_reader": lambda d: d["tests"][ROOT_FIXTURE]["reader"].update(path=READER.replace("sample-root", "other")),
            "gate_missing": lambda d: d["tests"][GATED].pop("gates"),
            "gate_none": lambda d: d["tests"][GATED]["gates"].clear(),
            "gate_too_many": lambda d: d["tests"][GATED]["gates"].extend(
                {"condition": f"var.other_{i} == null", "path": "infra/modules/sample_module/main.tf.json"} for i in range(11)),
            "gate_elsewhere": lambda d: d["tests"][FIXTURE].update(gates=d["tests"][GATED]["gates"]),
            "gate_foreign_first": lambda d: d["tests"][GATED]["gates"].reverse(),
            "gate_outside_modules": lambda d: d["tests"][GATED]["gates"][1].update(path="scripts/ci/main.tf"),
            "gate_twice": lambda d: d["tests"][GATED]["gates"].append(d["tests"][GATED]["gates"][1]),
            "gate_other_condition": lambda d: d["tests"][GATED]["gates"][0].update(condition="var.prepared != null"),
            "second_scope_off": lambda d: d["tests"][FIXTURE].update(second_scope=False),
            "second_scope_python": lambda d: d["tests"][CASE].update(second_scope=True),
            "failed_report": lambda d: d["tests"][ROOT_FIXTURE]["reader"].update(report={"status": "failed"}),
            "self_test": lambda d: d["tests"].pop(subject.SELF_TEST),
        }
        for name, change in changes.items():
            with self.subTest(name):
                self.refused(subject.parse, edit(change))
        self.refused(subject.parse, json.dumps(register()).replace('"static_only"', '"schema": "x", "static_only"', 1))

    def test_never_drops_a_test(self):
        before = register()
        grown = copy.deepcopy(before)
        grown["tests"][FIXTURE] = {"sha256": "b" * 64, "tests": ["first", "second", "third"]}
        grown["static_only"], grown["tests"][VENDOR] = [], {"sha256": DIGEST, "tests": ["vendor"]}
        subject.carry_forward(before, grown)
        for name, change in {
            "path": lambda d: d["tests"].pop(CASE),
            "test": lambda d: d["tests"][FIXTURE].update(tests=["first"]),
            "reader": lambda d: d["tests"][ROOT_FIXTURE].pop("reader"),
            "gate": lambda d: d["tests"][GATED].pop("gates"),
            "static": lambda d: d["static_only"].clear(),
        }.items():
            with self.subTest(name):
                after = copy.deepcopy(before)
                change(after)
                self.refused(subject.carry_forward, before, after)

    def test_new_test_files_need_a_row(self):
        before = {"ops/old/test_old.py"}
        added = {FIXTURE, CASE, READER, "kubernetes/tests/check_sample.py", "cicd/sample/configure.py"}
        self.assertEqual(subject.unregistered(before, before | added, {FIXTURE}),
                         sorted({CASE, READER, "kubernetes/tests/check_sample.py"}))
        self.assertEqual(subject.unregistered(before, before | added, added), [])

    def test_every_prod_root_needs_a_fixture(self):
        top = "infra/services/prod/ca-central-1/"
        files = {top + "sample-root/main.tf", top + "json-root/main.tf.json", ROOT_FIXTURE, "infra/modules/sample_module/main.tf",
                 top + "later-root/technology-selection-input.tf"}
        self.assertEqual(subject.roots_without_fixture(files, {ROOT_FIXTURE}), ["json-root"])
        self.assertEqual(subject.roots_without_fixture(files, {READER, FIXTURE}), ["json-root", "sample-root"])
        self.assertEqual(subject.roots_without_fixture(files, {ROOT_FIXTURE, top + "json-root/tests/json.tftest.hcl"}), [])

    def test_accepts_only_offline_plan_fixtures(self):
        names = ["first", "second"]
        self.assertTrue(subject.native_shape(AWS, names))
        self.assertFalse(subject.native_shape(AWS.replace('mock_provider "aws" {}\n', ""), names))
        for name, text in {
            "vendor": 'mock_provider "vendor" {}\n' + AWS,
            "two_mocks": 'mock_provider "aws" {}\n' + AWS,
            "real_provider": 'provider "aws" {}\n' + AWS,
            "apply": AWS.replace("command = plan", "command = apply", 1),
            "implicit_apply": AWS.replace("  command = plan\n", "", 1),
            "missing_run": AWS.replace('run "second"', 'run "other"'),
        }.items():
            with self.subTest(name):
                self.refused(subject.native_shape, text, names)

    def test_a_second_scope_changes_only_project_and_account(self):
        text = 'scope = { project = "project", account_id = "000000000000" }\nname = "project-prod-queue"\nnote = "a project of its own"\n'
        self.assertEqual(subject.second_scope(text),
                         'scope = { project = "zeta", account_id = "777777777777" }\nname = "zeta-prod-queue"\nnote = "a project of its own"\n')
        for wrong in (text + "777777777777", text + "zeta", text.replace("000000000000", "111111111111")):
            with self.subTest(wrong[-20:]):
                self.refused(subject.second_scope, wrong)
        document = register()
        document["tests"][FIXTURE]["second_scope"] = True
        self.assertEqual(subject.parse(json.dumps(document)), document)
        self.refused(subject.carry_forward, document, register())

    def test_opens_exactly_one_gate(self):
        condition = "var.prepared == null"
        cases = {
            "json": '{"validation": {"condition": "${var.prepared == null}", "error_message": "Stays closed."}}',
            "hcl": 'validation {\n    condition     = var.prepared == null\n    error_message = "Stays closed."\n  }\n',
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.assertEqual(subject.labelled(text, condition, "[gate 1] "), text.replace('"Stays', '"[gate 1] Stays'))
                changed = subject.opened(text, condition)
                self.assertEqual(changed.replace(condition + " || true", condition), text)
                self.assertEqual(changed.count(condition + " || true"), 1)
                self.refused(subject.opened, text + text, condition)
                self.refused(subject.opened, text, "var.other == null")
                self.refused(subject.labelled, text.replace("error_message", "note"), condition, "[gate 1] ")
        # Two gates with one message: only the label of the named condition is added.
        two = cases["hcl"] + cases["hcl"].replace("prepared", "next")
        second = subject.labelled(two, "var.next == null", "[gate 1] ")
        self.assertEqual(second, cases["hcl"] + cases["hcl"].replace("prepared", "next").replace('"Stays', '"[gate 1] Stays'))
        self.refused(subject.opened, cases["hcl"].replace(condition, condition + " || var.other"), condition)
        empty = "length(var.purposes) == 0"
        self.assertIsNotNone(subject.GATE.fullmatch(empty))
        self.assertIn(empty + " || true", subject.opened(cases["hcl"].replace(condition, empty), empty))

    def test_closed_gate_must_refuse(self):
        def events(statuses, *details, run="0"):
            return [{"type": "test_run", "test_run": {"run": str(i), "status": s}} for i, s in enumerate(statuses)] + [
                {"type": "diagnostic", "@testrun": run, "diagnostic": {"summary": "Invalid value for variable", "detail": detail}}
                for detail in details]
        one, both = ["Stays closed."], ["Stays closed.", "Other gate."]
        self.assertEqual(subject.refusals(events(["error", "skip"], "x\nStays closed.\ny"), one), [0])
        self.assertEqual(subject.refusals(events(["error"], "Stays closed."), both), [0])
        self.assertEqual(subject.refusals(events(["error"], "Other gate.", "Stays closed."), both), [0, 1])
        # Three gates with one message: the label names the gate, also when another one refuses twice.
        labels = ["[gate 0] ", "[gate 1] ", "[gate 11] "]
        first, second, third = (label + "Stays closed." for label in labels)
        self.assertEqual(subject.refusals(events(["error"], first), labels), [0])
        self.assertEqual(subject.refusals(events(["error"], third, first), labels), [0, 2])
        self.assertEqual(subject.refusals(events(["error"], first, first), labels), [0])
        for details in ((second,), (third, second), (second, second, second), ("Stays closed.",)):
            self.refused(subject.refusals, events(["error"], *details), labels)
        for name, wrong in {"passed": events(["pass"], "Stays closed."), "passed_first": events(["pass", "error"], "Stays closed."),
                            "other_reason": events(["error"], "Another rule."), "no_run": events([], "Stays closed."),
                            "other_run": events(["error", "error"], "Stays closed.", run="1"),
                            "only_the_inner_gate": events(["error"], "Other gate.")}.items():
            with self.subTest(name):
                self.refused(subject.refusals, wrong, both)

    def test_every_run_must_pass_once(self):
        def events(*runs, **totals):
            summary = {"status": "pass", "passed": len(runs), "failed": 0, "errored": 0, "skipped": 0, **totals}
            rows = [{"type": "test_run", "test_run": {"run": run, "status": status}} for run, status in runs]
            return rows + [{"type": "test_summary", "test_summary": summary}]
        names, passed = ["first", "second"], (("first", "pass"), ("second", "pass"))
        subject.native_outcome(events(*passed), names)
        for name, wrong in {
            "missing": events(passed[0]),
            "extra": events(*passed, ("third", "pass")),
            "twice": events(*passed, passed[0]),
            "failed": events(passed[0], ("second", "fail"), status="fail", passed=1, failed=1),
            "skipped": events(passed[0], ("second", "skip"), passed=1, skipped=1),
            "no_summary": events(*passed)[:-1],
        }.items():
            with self.subTest(name):
                self.refused(subject.native_outcome, wrong, names)
        stream = '{"type":"test_plan","test_plan":{"provider_schemas":{"a":1},"resource_changes":[]}}\nplain text\n'
        self.assertEqual(subject.native_events(stream), [{"type": "test_plan", "test_plan": {"resource_changes": []}}])

    def test_terraform_sees_one_mirror_and_no_account(self):
        with TemporaryDirectory(prefix="prod-register-") as directory:
            private = Path(directory).resolve()
            values = subject.offline_environment(private, private / "mirror", private / "root", private / "cache")
            config = Path(values["TF_CLI_CONFIG_FILE"]).read_text(encoding="utf-8")
        self.assertIn('plugin_cache_dir = "%s"\n' % (private / "cache"), config)
        self.assertIn('filesystem_mirror {\n    path = "%s"\n    include = ["registry.terraform.io/hashicorp/aws"]\n'
                      % (private / "mirror"), config)
        for block in ("direct {", "network_mirror {", "dev_overrides {", "credentials ", "host "):
            self.assertNotIn(block, config)
        self.assertEqual({name: value for name, value in values.items() if name.startswith("AWS_")},
                         {"AWS_CONFIG_FILE": "/dev/null", "AWS_EC2_METADATA_DISABLED": "true",
                          "AWS_SHARED_CREDENTIALS_FILE": "/dev/null"})
        self.assertEqual((values["GOGC"], values["GOMEMLIMIT"]), ("off", "1GiB"))

    def test_python_files_run_alone_and_exactly(self):
        source = ("import os\nimport unittest\n\n\nclass Case(unittest.TestCase):\n"
                  "    def test_one(self):\n        self.assertNotIn('MAIN_FU_PROVIDER_MIRROR', os.environ)\n")
        with TemporaryDirectory(prefix="prod-register-") as directory:
            root = Path(directory).resolve()
            file = root / "test_sample.py"

            def run(text, tests):
                file.write_text(text, encoding="utf-8")
                subject.run_python(root, file.name, {"sha256": hashlib.sha256(source.encode()).hexdigest(), "tests": tests})
            run(source, ["Case.test_one"])
            self.refused(run, source, ["Case.test_one", "Case.test_two"])
            self.refused(run, source.replace("test_one", "test_two"), ["Case.test_two"])


class LocalEvidenceTests(unittest.TestCase):
    def test_local_checkout_rejects_hosted_context_and_wrong_tree(self):
        from unittest.mock import patch
        import impact
        import integration_evidence
        commit, tree = "a" * 40, "b" * 40
        with patch.dict(impact.os.environ, {"GITHUB_ACTIONS": "true"}, clear=True):
            with self.assertRaisesRegex(impact.ImpactError, "hosted_or_overridden"):
                with impact.local_adopted_main(commit, tree):
                    self.fail("hosted")
        def read(*args):
            if args[0] == "replace":
                return ""
            if args[1] == "--is-shallow-repository":
                return "false"
            if args[1] == "--git-path":
                return args[-1]
            return commit if args[-1] == "HEAD^{commit}" else "c" * 40
        with TemporaryDirectory() as tmp, patch.dict(impact.os.environ, {}, clear=True), \
                patch.object(impact, "REPO", Path(tmp)), patch.object(impact, "git", read), \
                patch.object(integration_evidence, "comparison_base", return_value=commit):
            with self.assertRaisesRegex(impact.ImpactError, "local_impact_target"):
                with impact.local_adopted_main(commit, tree):
                    self.fail("wrong tree")

    def test_local_checkout_requires_registration_and_restores_scope(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        import impact
        commit, tree = "a" * 40, "b" * 40
        view = SimpleNamespace(permanent_rows={"S1": {}})
        with patch.object(impact, "_local_identity") as identity, \
                patch.object(impact, "protected_main_analysis", return_value=view) as read:
            with self.assertRaisesRegex(impact.ImpactError, "registration_required"):
                with impact.local_adopted_main(commit, tree):
                    self.assertIs(impact.repository_analysis(), view)
                    read.assert_called_once_with(commit, "HEAD")
                    with self.assertRaisesRegex(impact.ImpactError, "nested"):
                        with impact.local_adopted_main(commit, tree):
                            self.fail("nested")
                    view.permanent_rows = {}
                    impact.repository_analysis()
            self.assertIsNone(impact._LOCAL_MAIN.get())
            self.assertEqual(identity.call_count, 4)

    def test_existing_candidates_outside_the_delta_are_visible(self):
        paths = {"scripts/ci/test_legacy.py", "kubernetes/tools/test_render.py",
                 "misc/tests/check_custom.py", "infra/modules/old/tests/x.tftest.hcl"}
        self.assertEqual(subject.local_remainder(paths | {CASE, "docs/a.md"}, {CASE}), sorted(paths))
        self.assertEqual(subject.local_remainder(paths, paths), [])

    def test_child_protocol_and_partial_results(self):
        case = "Case.test_one"
        def event(state):
            return "LOCAL_CASE=" + json.dumps([case, state]) + "\n"
        received = []
        def read(output, complete=True):
            subject.local_child_events(output, CASE, [case], lambda *a: received.append(a), complete=complete)
        prefix = event("found") + event("start")
        read(prefix.encode(), False)
        self.assertEqual([r[-1] for r in received], ["found", "start"])
        received.clear()
        read(prefix + event("pass"))
        self.assertEqual(received[-1], ("prod-python", CASE, case, "pass"))
        for invalid in ("", prefix, event("pass"), event("found") * 2, prefix + event("fail"),
                        prefix + event("skip"), prefix + event("pass") * 2,
                        prefix.replace("test_one", "test_unknown"), "LOCAL_CASE=[]"):
            with self.assertRaises(CatalogError):
                read(invalid)

    def test_local_child_keeps_the_original_pass_contract(self):
        source = "import unittest\nclass Case(unittest.TestCase):\n    def test_one(self):\n        pass\n"
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "test_local.py"
            received = []
            for failure in (False, True):
                text = source.replace("pass", "self.fail()") if failure else source
                path.write_text(text, encoding="utf-8")
                row = {"tests": ["Case.test_one"], "sha256": hashlib.sha256(text.encode()).hexdigest()}
                received.clear()
                def invoke():
                    subject.run_python(root, path.name, row, observe=lambda *a: received.append(a))
                if failure:
                    self.assertRaises(CatalogError, invoke)
                else:
                    invoke()
                self.assertEqual([a[-1] for a in received], ["found", "start", "fail" if failure else "pass"])

    def test_native_status_comes_from_events_only(self):
        def line(name, **fields):
            return json.dumps({"type": "test_run", "test_run": {"run": name, **fields}}) + "\n"
        received = []
        def consume(data):
            subject.local_native(data, lambda *a: received.append(a), "second", FIXTURE, ["first", "second"])
        consume(line("first", progress="starting") + line("first", status="pass") + line("second", status="error"))
        self.assertEqual([(a[2], a[3]) for a in received],
                         [("first", "start"), ("first", "pass"), ("second", "error")])
        for bad in (line("unknown", status="pass"), line("first", status="unknown")):
            with self.assertRaises(CatalogError):
                consume(bad)
        received.clear()
        consume(None)
        self.assertEqual(received, [])

    def test_fu_failure_skip_and_success_are_distinct(self):
        import io
        from integration_catalog import local_suite
        class Fixture(unittest.TestCase):
            def ok(self):
                pass
            def failed(self):
                self.fail()
            def skipped(self):
                self.skipTest("offline")
        suite = unittest.TestSuite(Fixture(method) for method in ("ok", "failed", "skipped"))
        received = []
        result = local_suite(suite, lambda *a: received.append(a), "fu-present", CASE, stream=io.StringIO())
        self.assertFalse(result.wasSuccessful())
        self.assertEqual(len(result.skipped), 1)
        self.assertEqual({a[2]: a[3] for a in received}, {"Fixture.ok": "pass",
                         "Fixture.failed": "fail", "Fixture.skipped": "skip"})


if __name__ == "__main__":
    unittest.main()
