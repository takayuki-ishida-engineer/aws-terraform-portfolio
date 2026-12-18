"""Offline tests for configure_controller.py (Batch 12A SA05 section 4; written, not run).

Run: python3 -I -m unittest discover -s cicd/appdynamics -p 'test_*.py'

Only explicit boundaries are fake: a recording host spy, the HTTP opener/TLS/sleep
boundary (which must stay untouched), stdout and stderr. Expected values are
independent literals from the A-fixture. The fixture's unit name and action string do
not show that a notification target or real principal is owned.
Trace IDs (APP-xx) refer to Batch 12A SA05 section 4.

Held, not implemented as a positive case:
- APP-05 (Protocol.test_scoped_oauth_and_one_mutation): the OAuth exchange and the
  single mutation are behind the closed activation gate and the trusted host; no
  unapproved positive client or lock is opened artificially.
- APP-06 (Routes.test_approved_otis_before_cutoff / test_otig_no_implicit_fallback):
  the Controller code has no route selector or clock; OTIS/OTIG approval and actual
  ingestion are a SOURCE_GAP for later work.
"""
import contextlib
import copy
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import configure_controller as cc  # noqa: E402


def fixture():
    return {
        "schema": "appdynamics-controller-config/v1",
        "selection": "splunk_appdynamics",
        "project": "demo",
        "environment": "dev",
        "application_id": 41,
        "application_name": "app-one",
        "notification_action_name": "fixture-action",
        "rules": {
            "error-ratio": {"metric_path": "Fixture|Errors", "unit": "percent", "critical_threshold": 5},
            "p95-latency": {"metric_path": "Fixture|P95", "unit": "ms", "critical_threshold": 1000},
        },
        "evaluation_minutes": 10,
        "wait_after_violation_minutes": 5,
        "owned_ids": {"error-ratio": 101, "p95-latency": 102, "policy": 201},
    }


def rule(name, metric_path, threshold):
    return {
        "name": name,
        "enabled": False,
        "useDataFromLastNMinutes": 10,
        "waitTimeAfterViolation": 5,
        "scheduleName": "Always",
        "affects": {
            "affectedEntityType": "BUSINESS_TRANSACTION_PERFORMANCE",
            "affectedBusinessTransactions": {"businessTransactionScope": "ALL_BUSINESS_TRANSACTIONS"},
        },
        "evalCriterias": {
            "criticalCriteria": {
                "conditionAggregationType": "ALL",
                "conditions": [{
                    "name": name.rsplit("-dev-", 1)[1],
                    "shortName": "A",
                    "evaluateToTrueOnNoData": False,
                    "evalDetail": {
                        "evalDetailType": "SINGLE_METRIC",
                        "metricAggregateFunction": "VALUE",
                        "metricPath": metric_path,
                        "metricEvalDetail": {
                            "metricEvalDetailType": "SPECIFIC_TYPE",
                            "compareCondition": "GREATER_THAN_SPECIFIC_VALUE",
                            "compareValue": threshold,
                        },
                    },
                    "triggerEnabled": False,
                    "minimumTriggers": 0,
                }],
                "evalMatchingCriteria": {"matchType": "ANY_NODE"},
            },
            "warningCriteria": None,
        },
    }


EXPECTED_POLICY = {
    "name": "demo-dev-apm-notify",
    "enabled": False,
    "executeActionsInBatch": True,
    "actions": [{"actionName": "fixture-action", "actionType": "EMAIL"}],
    "events": {"healthRuleEvents": {
        "healthRuleEventTypes": ["HEALTH_RULE_OPEN_CRITICAL", "HEALTH_RULE_UPGRADED"],
        "healthRuleScope": {"healthRuleScopeType": "SPECIFIC_HEALTH_RULES",
                            "healthRules": ["demo-dev-error-ratio", "demo-dev-p95-latency"]},
    }},
    "selectedEntities": {"selectedEntityType": "ANY_ENTITY"},
}


class HostSpy:
    """Records any use. A closed gate must leave it untouched."""

    app_id = 41

    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: self.calls.append((name, a, k))


class Isolated(unittest.TestCase):
    def setUp(self):
        self.touched = []
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.addCleanup(lambda: self.assertEqual(self.touched, []))
        for name in ("build_opener", "urlopen"):
            stack.enter_context(mock.patch.object(cc.urllib.request, name,
                                                  side_effect=lambda *a, **k: self.touched.append(a)))
        stack.enter_context(mock.patch.object(cc.ssl, "create_default_context",
                                              side_effect=lambda *a, **k: self.touched.append(a)))
        stack.enter_context(mock.patch.object(cc.time, "sleep",
                                              side_effect=lambda *a: self.touched.append(("sleep",) + a)))


class Config(Isolated):
    # APP-01: the complete fixture is strict; the committed default lists its missing inputs.
    def test_strict_and_preview(self):
        self.assertEqual(cc.validate_config(fixture(), require_external=True), [])
        default = cc.decode(cc.DEFAULT_CONFIG.read_bytes())
        missing = ["project", "application_id", "application_name", "notification_action_name",
                   "rules.error-ratio.metric_path", "rules.p95-latency.metric_path"]
        self.assertEqual(cc.validate_config(default), missing)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cc.main(["plan"]), 0)
        self.assertEqual(json.loads(out.getvalue()), {
            "scope": ["dev", "dedicated application", "all business transactions"],
            "required_fields": missing,
            "thresholds": {"error-ratio": {"unit": "percent", "critical_threshold": 5},
                           "p95-latency": {"unit": "ms", "critical_threshold": 1000}},
            "preview": [{"kind": "health-rules", "name": "project-dev-error-ratio", "operation": "CREATE candidate"},
                        {"kind": "health-rules", "name": "project-dev-p95-latency", "operation": "CREATE candidate"},
                        {"kind": "policies", "name": "project-dev-apm-notify", "operation": "CREATE candidate"}],
        })

        def mutate(change):
            cfg = fixture()
            change(cfg)
            return cfg

        mutations = {
            "id_is_bool": mutate(lambda c: c.update(application_id=True)),
            "id_is_str": mutate(lambda c: c.update(application_id="41")),
            "threshold": mutate(lambda c: c["rules"]["error-ratio"].update(critical_threshold=6)),
            "unknown_key": mutate(lambda c: c.update(extra=1)),
            "id_collision": mutate(lambda c: c["owned_ids"].update({"p95-latency": 101})),
            "external_missing": mutate(lambda c: c.update(application_name=None)),
        }
        for name, cfg in mutations.items():
            with self.subTest(mutation=name), self.assertRaises(ValueError):
                cc.validate_config(cfg, require_external=True)
        for raw in (b'{"a": 1, "a": 2}', b'{"a": NaN}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                cc.decode(raw)


class Desired(Isolated):
    # APP-02: two disabled health rules and one disabled policy linked by exact names.
    def test_rule_policy_exact_link(self):
        desired = cc.build_desired(fixture())
        self.assertEqual(desired, {
            "error-ratio": rule("demo-dev-error-ratio", "Fixture|Errors", 5),
            "p95-latency": rule("demo-dev-p95-latency", "Fixture|P95", 1000),
            "policy": EXPECTED_POLICY,
        })
        wanted = rule("demo-dev-error-ratio", "Fixture|Errors", 5)
        self.assertTrue(cc.equivalent(copy.deepcopy(wanted), wanted))
        drifted = copy.deepcopy(wanted)
        drifted["evalCriterias"]["criticalCriteria"]["conditions"][0]["evalDetail"]["metricEvalDetail"]["compareValue"] = 6
        self.assertFalse(cc.equivalent(drifted, wanted))
        # Only documented defaults at their exact locations are ignored.
        omitted = copy.deepcopy(wanted)
        del omitted["evalCriterias"]["criticalCriteria"]["conditions"][0]["triggerEnabled"]
        self.assertTrue(cc.equivalent(omitted, wanted))
        defaulted = copy.deepcopy(EXPECTED_POLICY)
        defaulted["events"]["otherEvents"] = []
        self.assertTrue(cc.equivalent(defaulted, EXPECTED_POLICY))
        extra = copy.deepcopy(EXPECTED_POLICY)
        extra["unexpected"] = 1
        with self.assertRaises(ValueError):
            cc.equivalent(extra, EXPECTED_POLICY)
        misplaced = copy.deepcopy(EXPECTED_POLICY)
        misplaced["otherEvents"] = []
        with self.assertRaises(ValueError):
            cc.equivalent(misplaced, EXPECTED_POLICY)


class Ownership(Isolated):
    # APP-03: exact inventory and identity; no adoption of a different or enabled object.
    def test_inventory_identity_no_adoption(self):
        self.assertEqual(cc.inventory([{"id": 101, "name": "demo-dev-error-ratio"}]),
                         ({"demo-dev-error-ratio": 101}, {101}))
        doc = {"id": 101, "name": "demo-dev-error-ratio", "enabled": False}
        self.assertEqual(cc.identity(doc, "demo-dev-error-ratio", 101), 101)
        inventories = {
            "duplicate_name": [{"id": 101, "name": "demo-dev-error-ratio"}, {"id": 102, "name": "demo-dev-error-ratio"}],
            "duplicate_id": [{"id": 101, "name": "demo-dev-error-ratio"}, {"id": 101, "name": "demo-dev-p95-latency"}],
            "id_is_bool": [{"id": True, "name": "demo-dev-error-ratio"}],
        }
        for name, items in inventories.items():
            with self.subTest(inventory=name), self.assertRaises(ValueError):
                cc.inventory(items)
        identities = {
            "enabled": (dict(doc, enabled=True), "demo-dev-error-ratio", 101),
            "expected_other_id": (doc, "demo-dev-error-ratio", 102),
            "id_is_bool": (dict(doc, id=True), "demo-dev-error-ratio", 101),
            "name_conflict": (doc, "demo-dev-p95-latency", 101),
        }
        for name, args in identities.items():
            with self.subTest(identity=name), self.assertRaises(ValueError):
                cc.identity(*args)


class TransportFence(Isolated):
    # APP-04: origin normalization and the closed entry; no credential, application or opener use.
    def test_origin_and_closed_entry(self):
        self.assertEqual(cc.origin("https://apm.example.invalid:8443/"), "https://apm.example.invalid:8443")
        self.assertIsNone(cc.NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://elsewhere.example/"))
        for value in ("https://user@apm.example.invalid", "https://apm.example.invalid/?q=1",
                      "https://apm.example.invalid/path", "https://apm.example.invalid:70000"):
            with self.subTest(origin=value), self.assertRaises(ValueError):
                cc.origin(value)
        spy = HostSpy()
        with self.assertRaises(PermissionError):
            cc.Client(fixture(), host=spy)
        with self.assertRaises(PermissionError):
            cc.reconcile(spy, fixture())
        self.assertEqual(spy.calls, [])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(cc.main(["apply"]), 1)
        self.assertEqual(err.getvalue(), "Activation blocked.\n")


if __name__ == "__main__":
    unittest.main()
