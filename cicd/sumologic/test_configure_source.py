"""Offline tests for configure_source.py (Batch 12A SA05 section 5; written, not run).

Run: python3 -I -m unittest discover -s cicd/sumologic -p 'test_*.py'

Only explicit boundaries are fake: an in-memory configuration file, a recording host
spy, the HTTP opener/TLS/sleep boundary (which must stay untouched), stdout and stderr.
Expected values are independent literals from the U-fixture. A role ARN that matches
the pattern does not certify the tenant, bucket ownership, KMS key or exclusivity.
Trace IDs (SUM-xx) refer to Batch 12A SA05 section 5.

Held, not implemented as a positive case:
- SUM-04 (Protocol.test_exact_inventory_then_single_create): inventory, single create
  and readback need the trusted host behind the closed gate. A Refused result is never
  promoted to an ownership finding or native CSE acceptance.
- SUM-05 (Native.test_complementary_disjointness): native feed, KMS key, collector
  principal approval and range disjointness are not configuration keys of this tool.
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
import configure_source as cs  # noqa: E402


def fixture():
    return {
        "schema": "sumologic-cloudtrail-source/v1",
        "project": "demo",
        "environment": "dev",
        "deployment": "ca",
        "collector_id": "17",
        "name": "demo-dev-cloudtrail",
        "category": "demo/dev/aws/cloudtrail",
        "bucket_name": "fixture-cloudtrail",
        "path_expression": "AWSLogs/demo/*",
        "role_arn": "arn:aws:iam::111111111111:role/fixture",
        "scan_interval_ms": 300000,
        "owned_source_id": None,
    }


EXPECTED = {"api.version": "v1", "source": {
    "name": "demo-dev-cloudtrail",
    "category": "demo/dev/aws/cloudtrail",
    "description": "CloudTrail of demo-dev (role-based access)",
    "sourceType": "Polling",
    "contentType": "AwsCloudTrailBucket",
    "scanInterval": 300000,
    "paused": True,
    "fields": {"_siemForward": "true", "_parser": "/Parsers/System/AWS/CloudTrail"},
    "thirdPartyRef": {"resources": [{
        "serviceType": "AwsCloudTrailBucket",
        "path": {"type": "S3BucketPathExpression", "bucketName": "fixture-cloudtrail",
                 "pathExpression": "AWSLogs/demo/*"},
        "authentication": {"type": "AWSRoleBasedAuthentication",
                           "roleARN": "arn:aws:iam::111111111111:role/fixture"},
    }]},
}}


class MemoryFile:
    """Fake of a configuration path: open("rb") returns fixed bytes, writes nothing."""

    def __init__(self, raw):
        self.raw = raw

    def open(self, mode):
        if mode != "rb":
            raise AssertionError("read-only access expected")
        return io.BytesIO(self.raw)


class HostSpy:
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
            stack.enter_context(mock.patch.object(cs.urllib.request, name,
                                                  side_effect=lambda *a, **k: self.touched.append(a)))
        stack.enter_context(mock.patch.object(cs.ssl, "create_default_context",
                                              side_effect=lambda *a, **k: self.touched.append(a)))
        stack.enter_context(mock.patch.object(cs.time, "sleep",
                                              side_effect=lambda *a: self.touched.append(("sleep",) + a)))

    def assertRefused(self, reason, function, *args, **kwargs):
        with self.assertRaises(cs.Refused) as refused:
            function(*args, **kwargs)
        self.assertEqual(str(refused.exception), reason)


class Config(Isolated):
    # SUM-01: strict decode, validation and the offline plan of the committed example.
    def test_decode_validate_plan(self):
        numeric = dict(fixture(), collector_id=17)
        self.assertEqual(cs.validate_config(numeric, complete=True), fixture())
        self.assertEqual(cs.missing_inputs(cs.validate_config(fixture(), complete=True)), [])
        self.assertEqual(cs.load_config(MemoryFile(json.dumps(fixture()).encode())), fixture())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cs.main(["plan"]), 0)
        self.assertEqual(json.loads(out.getvalue()), {
            "status": "EXTERNAL_INPUT_REQUIRED", "offline": True,
            "missing": ["collector_id", "bucket_name", "path_expression", "role_arn"],
            "paused": True, "intent": "CREATE", "deployment": "ca", "scan_interval_ms": 300000})
        # A selectable deployment without a known origin is refused for completion and in the preview.
        jp = dict(fixture(), deployment="jp")
        self.assertRefused("UNSUPPORTED_DEPLOYMENT", cs.validate_config, jp, complete=True)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.object(
                cs, "Path", lambda value: MemoryFile(json.dumps(jp).encode())):
            self.assertEqual(cs.main(["plan", "--config", "fixture.json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "UNSUPPORTED_DEPLOYMENT")
        mutations = {
            "category": dict(fixture(), category="demo/dev/aws/other"),
            "role_syntax": dict(fixture(), role_arn="arn:aws:iam::12:role/fixture"),
            "short_interval": dict(fixture(), scan_interval_ms=59999),
            "bool_id": dict(fixture(), collector_id=True),
        }
        for name, cfg in mutations.items():
            with self.subTest(mutation=name), self.assertRaises(cs.Refused):
                cs.validate_config(cfg, complete=True)
        self.assertRefused("INVALID_CONFIG", cs.load_config, MemoryFile(b" " * 65537))
        self.assertRefused("INVALID_JSON", cs.decode, b'{"a": 1, "a": 2}')
        self.assertRefused("INVALID_JSON", cs.decode, b'{"a": NaN}')


class Source(Isolated):
    # SUM-02: the desired paused Polling source and an exact, type-sensitive comparison.
    def test_desired_and_exact_managed_compare(self):
        desired = cs.build_desired(fixture())
        self.assertEqual(desired, EXPECTED)
        source = EXPECTED["source"]
        self.assertTrue(cs.identical(copy.deepcopy(source), source))

        def changed(change):
            actual = copy.deepcopy(source)
            change(actual)
            return actual

        mutations = {
            "paused_is_int": changed(lambda s: s.update(paused=1)),
            "path_expression": changed(lambda s: s["thirdPartyRef"]["resources"][0]["path"].update(
                pathExpression="AWSLogs/other/*")),
            "other_account_role": changed(lambda s: s["thirdPartyRef"]["resources"][0]["authentication"].update(
                roleARN="arn:aws:iam::222222222222:role/fixture")),
            "extra_field": changed(lambda s: s.update(extra="x")),
        }
        for name, actual in mutations.items():
            with self.subTest(mutation=name):
                self.assertFalse(cs.identical(actual, source))

    # SUM-03: identifiers and the closed activation gate; no HTTP and no credential.
    def test_ids_and_gate(self):
        self.assertEqual(cs.identifier(17), "17")
        self.assertEqual(cs.identifier("17"), "17")
        for value in ("017", True):
            with self.subTest(value=value):
                self.assertRefused("INVALID_ID", cs.identifier, value)
        self.assertIsNone(cs.NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://elsewhere.example/"))
        spy = HostSpy()
        self.assertRefused("ACTIVATION_BLOCKED", cs.Client, fixture(), host=spy)
        self.assertRefused("ACTIVATION_BLOCKED", cs.reconcile, spy, fixture())
        self.assertEqual(spy.calls, [])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(cs.main(["apply"]), 1)
        self.assertEqual(err.getvalue(), "ACTIVATION_BLOCKED\n")


if __name__ == "__main__":
    unittest.main()
