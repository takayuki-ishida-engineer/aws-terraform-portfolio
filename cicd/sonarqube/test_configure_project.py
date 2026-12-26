"""Offline tests for configure_project.py (pass 11, revised for Batch 12A SA05; not run). No network.

Only explicit boundaries are fake: the configuration file read (for mutated configs),
a thin read-only observation client for read_state, and stdout. Expected values are
independent literals from Batch 12A SA05 section 3 (S-fixture). The state and
ownership documents are an offline observation model, never writer authority.
Trace IDs (SON-xx) refer to Batch 12A SA05 section 3.

Held, not implemented as a positive case:
- SON-06 (TransportFence.test_read_protocol_after_authorization): the authorized read
  protocol needs the real constructor and an independent host, which the closed
  activation gate does not reach. No unauthenticated Client is built to test GET.
"""
import contextlib
import copy
import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import configure_project as cp  # noqa: E402

KEYS = ["demo-sample-api", "demo-dbt", "demo-platform-scripts"]
NAMES = {"demo-sample-api": "demo sample-api", "demo-dbt": "demo dbt",
         "demo-platform-scripts": "demo platform-scripts"}
CONDITIONS = [  # metric, op, error, id
    ("new_violations", "GT", "0", "C1"),
    ("new_security_hotspots_reviewed", "LT", "100", "C2"),
    ("new_coverage", "LT", "80", "C3"),
    ("new_duplicated_lines_density", "GT", "3", "C4"),
]
PLAN = [
    ("POST", "api/projects/create", {"project": "demo-sample-api", "name": "demo sample-api",
                                     "visibility": "private", "mainBranch": "main"}),
    ("POST", "api/projects/create", {"project": "demo-dbt", "name": "demo dbt",
                                     "visibility": "private", "mainBranch": "main"}),
    ("POST", "api/projects/create", {"project": "demo-platform-scripts", "name": "demo platform-scripts",
                                     "visibility": "private", "mainBranch": "main"}),
    ("POST", "api/qualitygates/create", {"name": "demo-gate"}),
    ("POST", "api/qualitygates/create_condition",
     {"gateName": "demo-gate", "metric": "new_violations", "op": "GT", "error": "0"}),
    ("POST", "api/qualitygates/create_condition",
     {"gateName": "demo-gate", "metric": "new_security_hotspots_reviewed", "op": "LT", "error": "100"}),
    ("POST", "api/qualitygates/create_condition",
     {"gateName": "demo-gate", "metric": "new_coverage", "op": "LT", "error": "80"}),
    ("POST", "api/qualitygates/create_condition",
     {"gateName": "demo-gate", "metric": "new_duplicated_lines_density", "op": "GT", "error": "3"}),
    ("POST", "api/qualitygates/select", {"projectKey": "demo-sample-api", "gateName": "demo-gate"}),
    ("POST", "api/qualitygates/select", {"projectKey": "demo-dbt", "gateName": "demo-gate"}),
    ("POST", "api/qualitygates/select", {"projectKey": "demo-platform-scripts", "gateName": "demo-gate"}),
    ("POST", "api/new_code_periods/set", {"project": "demo-sample-api", "type": "PREVIOUS_VERSION"}),
    ("POST", "api/new_code_periods/set", {"project": "demo-dbt", "type": "PREVIOUS_VERSION"}),
    ("POST", "api/new_code_periods/set", {"project": "demo-platform-scripts", "type": "PREVIOUS_VERSION"}),
]


def project_state(key):
    return {"name": NAMES[key], "visibility": "private", "gate_name": "demo-gate", "gate_default": False,
            "new_code_type": "PREVIOUS_VERSION", "new_code_inherited": False}


def state():
    return {"schema": "sonarqube-state/v1",
            "projects": {key: project_state(key) for key in KEYS},
            "gate": {"name": "demo-gate", "is_built_in": False, "is_default": False,
                     "conditions": [{"id": i, "metric": m, "op": o, "error": e} for m, o, e, i in CONDITIONS]}}


def ownership():
    return {"schema": "sonarqube-ownership/v1", "project_keys": list(KEYS), "gate_name": "demo-gate",
            "gate_exclusive_reviewed": True}


def config_document():
    return {
        "schema": "sonarqube-project-config/v1",
        "project": {"key_template": "{project}-{application}", "name_template": "{project} {application}",
                    "visibility": "private", "main_branch": "main"},
        "applications": ["sample-api", "dbt", "platform-scripts"],
        "new_code_period": {"type": "PREVIOUS_VERSION"},
        "quality_gate": {"name_template": "{project}-gate",
                         "conditions": [{"metric": m, "op": o, "error": e} for m, o, e, _ in CONDITIONS]},
    }


class MemoryPath:
    """Fake of the configuration file boundary: returns fixed bytes, writes nothing."""

    documents = {}

    def __init__(self, name):
        self.name = str(name)

    def read_bytes(self):
        return MemoryPath.documents[self.name]


def load_bytes(raw):
    MemoryPath.documents = {"fixture.json": raw}
    with mock.patch.object(cp, "Path", MemoryPath):
        return cp.load("fixture.json")


class Isolated(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.opened = []
        self.stack.enter_context(mock.patch.object(cp.urllib.request, "build_opener",
                                                   side_effect=lambda *a: self.opened.append(a)))
        self.stack.enter_context(mock.patch.object(cp.urllib.request, "urlopen",
                                                   side_effect=lambda *a, **k: self.opened.append(a)))
        self.stack.enter_context(mock.patch.object(cp.ssl, "create_default_context",
                                                   side_effect=lambda *a, **k: self.opened.append(a)))
        self.addCleanup(lambda: self.assertEqual(self.opened, []))

    def want(self):
        return cp.desired(cp.load(), "demo")


class Plan(Isolated):
    # SON-01: names and fixed project settings from the committed configuration.
    def test_names(self):
        want = self.want()
        self.assertEqual(want["gate"], "demo-gate")
        self.assertIn({"key": "demo-sample-api", "name": "demo sample-api"}, want["projects"])
        self.assertEqual(want["projects"], [{"key": k, "name": NAMES[k]} for k in KEYS])
        self.assertEqual((want["visibility"], want["main_branch"], want["new_code"]),
                         ("private", "main", "PREVIOUS_VERSION"))
        self.assertEqual(want["conditions"], [{"metric": m, "op": o, "error": e} for m, o, e, _ in CONDITIONS])

    # SON-01: the whole ordered 14-proposal plan; POST only, no delete or global default.
    def test_plan_mode_writes_everything(self):
        calls = cp.plan_calls(self.want())
        self.assertEqual(calls, PLAN)
        paths = [c[1] for c in calls]
        self.assertEqual(paths.count("api/projects/create"), 3)
        self.assertEqual(paths.count("api/qualitygates/create_condition"), 4)
        self.assertTrue(all(c[2].get("visibility", "private") == "private" for c in calls))
        self.assertTrue(all(c[0] == "POST" for c in calls))
        self.assertFalse(any("delete" in p or "set_as_default" in p for p in paths))

    # SON-02: the normalized state with ownership needs no proposal.
    def test_idempotent_when_state_matches(self):
        self.assertEqual(cp.plan_calls(self.want(), state(), ownership()), [])

    # SON-02: one drifted condition yields exactly one update for that condition.
    def test_drifted_condition_is_updated(self):
        drifted = state()
        drifted["gate"]["conditions"][2]["error"] = "50"
        self.assertEqual(cp.plan_calls(self.want(), drifted, ownership()), [
            ("POST", "api/qualitygates/update_condition",
             {"id": "C3", "metric": "new_coverage", "op": "LT", "error": "80"})])

    # SON-02: a temporary drift on one project touches only that project.
    def test_project_drift_is_local(self):
        drifted = state()
        drifted["projects"]["demo-dbt"]["gate_default"] = True
        self.assertEqual(cp.plan_calls(self.want(), drifted, ownership()), [
            ("POST", "api/qualitygates/select", {"projectKey": "demo-dbt", "gateName": "demo-gate"})])
        drifted = state()
        drifted["projects"]["demo-dbt"]["new_code_inherited"] = True
        self.assertEqual(cp.plan_calls(self.want(), drifted, ownership()), [
            ("POST", "api/new_code_periods/set", {"project": "demo-dbt", "type": "PREVIOUS_VERSION"})])

    # SON-02: each single mutation of state or ownership is refused.
    def test_state_and_ownership_refusals(self):
        def external_project(s, o):
            s["projects"]["demo-other"] = dict(project_state("demo-dbt"), name="demo other")

        def duplicate_condition_id(s, o):
            s["gate"]["conditions"][1]["id"] = "C1"

        def unknown_metric(s, o):
            s["gate"]["conditions"][0]["metric"] = "new_bugs"

        def owner_misses_project(s, o):
            o["project_keys"].remove("demo-dbt")

        mutations = {
            "gate_is_default": lambda s, o: s["gate"].update(is_default=True),
            "gate_is_built_in": lambda s, o: s["gate"].update(is_built_in=True),
            "external_project": external_project,
            "duplicate_condition_id": duplicate_condition_id,
            "unknown_metric": unknown_metric,
            "owner_misses_project": owner_misses_project,
            "not_exclusive": lambda s, o: o.update(gate_exclusive_reviewed=False),
        }
        for name, mutate in mutations.items():
            with self.subTest(mutation=name):
                s, o = state(), ownership()
                mutate(s, o)
                with self.assertRaises(cp.ConfigError):
                    cp.plan_calls(self.want(), s, o)

    # SON-01: refusals of the project token, configuration document and strict JSON.
    def test_refusals(self):
        with self.assertRaises(cp.ConfigError):
            cp.desired(cp.load(), "Bad_Project")
        with self.assertRaises(cp.ConfigError):
            cp.Client("http://sonar.example.invalid", "x")
        self.assertEqual(cp.desired(load_bytes(json.dumps(config_document()).encode()), "demo")["gate"], "demo-gate")
        unknown = config_document()
        unknown["extra"] = True
        nonfinite = json.dumps(config_document()).replace('"error": "0"', '"error": NaN').encode()
        duplicate = json.dumps(config_document()).replace(
            '"schema": "sonarqube-project-config/v1"',
            '"schema": "sonarqube-project-config/v1", "schema": "sonarqube-project-config/v1"').encode()
        for name, raw in (("unknown_key", json.dumps(unknown).encode()), ("non_finite", nonfinite),
                          ("duplicate_key", duplicate)):
            with self.subTest(document=name), self.assertRaises(cp.ConfigError):
                load_bytes(raw)


class FakeReader:
    """Thin read-only observation fake for read_state: answers GET calls by path."""

    def __init__(self, responses):
        self.responses, self.calls = responses, []

    def call(self, method, path, params):
        self.calls.append((method, path, dict(params)))
        if method != "GET":
            raise AssertionError("read_state must only read")
        response = self.responses[path]
        if isinstance(response, Exception):
            raise response
        return copy.deepcopy(response)


def reader_responses():
    return {
        "api/projects/search": {"components": [{"key": "demo-sample-api", "name": "demo sample-api",
                                                "visibility": "private"}], "paging": {"total": 1}},
        "api/qualitygates/get_by_project": {"qualityGate": {"name": "demo-gate", "default": False}},
        "api/new_code_periods/show": {"projectKey": "demo-sample-api", "type": "PREVIOUS_VERSION",
                                      "inherited": False},
        "api/qualitygates/show": {"name": "demo-gate", "isBuiltIn": False, "isDefault": False,
                                  "conditions": [{"id": i, "metric": m, "op": o, "error": e}
                                                 for m, o, e, i in CONDITIONS]},
    }


class Ownership(Isolated):
    # SON-03: selected assignment pages compared with an independent key set.
    def test_selected_assignment_pages(self):
        reader = FakeReader({"api/qualitygates/search": {"page": 1}})
        self.assertEqual(cp._selected_assignments(reader, "demo-gate", 1), {"page": 1})
        self.assertEqual(reader.calls, [("GET", "api/qualitygates/search",
                                         {"gateName": "demo-gate", "selected": "selected", "page": 1,
                                          "pageSize": 100})])

        def pages(rows):
            return [(1, 100, 3, rows)]

        rows = [{"key": k, "selected": True} for k in KEYS]
        projects = state()["projects"]
        self.assertIsNone(cp._compare_assignments(pages(rows), list(KEYS), ownership(), projects))
        mutations = {
            "not_selected": (pages([dict(rows[0], selected=False)] + rows[1:]), list(KEYS)),
            "page_ordinal": ([(2, 100, 3, rows)], list(KEYS)),
            "duplicate_key": (pages([rows[0], rows[0], rows[2]]), list(KEYS)),
            "independent_missing": (pages(rows), KEYS[:2]),
            "unowned": (pages(rows[:2] + [{"key": "demo-foreign", "selected": True}]),
                        KEYS[:2] + ["demo-foreign"]),
        }
        for name, (candidate, independent) in mutations.items():
            with self.subTest(mutation=name), self.assertRaises(cp.ConfigError):
                cp._compare_assignments(candidate, independent, ownership(), projects)


class ReadState(Isolated):
    # SON-04: four ordered GETs build the normalized state of the visible project only.
    def test_complete_normalized_and_get_only(self):
        want = self.want()
        reader = FakeReader(reader_responses())
        expected = state()
        expected["projects"] = {"demo-sample-api": project_state("demo-sample-api")}
        self.assertEqual(cp.read_state(reader, want), expected)
        self.assertEqual(reader.calls, [
            ("GET", "api/projects/search", {"projects": "demo-sample-api,demo-dbt,demo-platform-scripts", "ps": 100}),
            ("GET", "api/qualitygates/get_by_project", {"project": "demo-sample-api"}),
            ("GET", "api/new_code_periods/show", {"project": "demo-sample-api"}),
            ("GET", "api/qualitygates/show", {"name": "demo-gate"}),
        ])
        responses = reader_responses()
        responses["api/projects/search"]["paging"]["total"] = 2
        with self.assertRaises(cp.ConfigError):
            cp.read_state(FakeReader(responses), want)
        responses = reader_responses()
        responses["api/qualitygates/get_by_project"]["qualityGate"]["default"] = True
        with self.assertRaises(cp.ConfigError):
            cp.read_state(FakeReader(responses), want)
        responses = reader_responses()
        responses["api/qualitygates/show"] = urllib.error.HTTPError("https://sonar.example.invalid", 404, "x", {}, None)
        with self.assertRaises(cp.ConfigError) as refused:
            cp.read_state(FakeReader(responses), want)
        self.assertEqual(str(refused.exception), "Quality gate absence requires independent visibility")
        for code in (401, 403):
            with self.subTest(code=code):
                responses = reader_responses()
                responses["api/qualitygates/show"] = urllib.error.HTTPError(
                    "https://sonar.example.invalid", code, "x", {}, None)
                reader = FakeReader(responses)
                with self.assertRaises(urllib.error.HTTPError) as raised:
                    cp.read_state(reader, want)
                self.assertEqual(raised.exception.code, code)
                self.assertTrue(all(c[0] == "GET" for c in reader.calls))


class OperatorSpy:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: self.calls.append((name, a, k))


class TransportFence(Isolated):
    # SON-05: plan prints the 14 proposals offline; apply and the Client stop before any I/O.
    def test_apply_precedes_io(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cp.main(["plan", "--project", "demo"]), 0)
        self.assertEqual(out.getvalue().splitlines(),
                         [f"{m} {p} {json.dumps(q, sort_keys=True)}" for m, p, q in PLAN])
        with self.assertRaises(cp.ConfigError):
            cp.main(["apply", "--project", "demo"])
        spy = OperatorSpy()
        with self.assertRaises(cp.ConfigError):
            cp.Client("https://sonar.example.invalid", operator=spy)
        for host in ("http://sonar.example.invalid", "https://user@sonar.example.invalid",
                     "https://sonar.example.invalid/#fragment"):
            with self.subTest(host=host), self.assertRaises(cp.ConfigError):
                cp.Client(host, operator=spy)
        self.assertEqual(spy.calls, [])
        self.assertIsNone(cp._NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://elsewhere.example/"))
        for raw in (b'{"a": 1, "a": 2}', b'{"a": NaN}', b'{"a": Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(cp.ConfigError):
                cp.decode(raw)


if __name__ == "__main__":
    unittest.main()
