"""Offline tests for forwarder.py (written in pass 7, revised for Batch 12A SA05; not run).

Run: python3 -I -m unittest discover -s ops/lambdas/event_forwarder -p 'test_*.py'

Only explicit boundaries are fake: the clock, the HTTP opener, Secrets Manager, the
DynamoDB table, the Lambda context and its route authority, and stdout/logging. No
network, AWS credentials provider, subprocess, real sleep or file write is allowed;
an attempt is recorded in VIOLATIONS and fails the test in its cleanup. Expected
values are independent literals from Batch 12A SA05, never copied producer output.
Trace IDs (EVT-xx) refer to Batch 12A SA05 section 2.

Held, not implemented as a positive case:
- PD-BODY (SOURCE_GAP): the source checks only the size of a PagerDuty 202 body. The
  meaning of that body is verified only after an API version, fixture and body
  validation are supplied.
- The route authority fake scripts the consumer side only. It does not show that a
  real authority, tenant visibility or owner was issued (EVT-03a/03b limitation).
"""
import contextlib
import copy
import hashlib
import io
import json
import logging
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forwarder  # noqa: E402

VIOLATIONS = []

T = 1_800_000_000
GENERIC_TOKEN = "fixture-generic-token-7f3a"
PD_KEY = "abcdefghijklmnopqrstuvwxyz012345"
BODY_SENTINEL = "fixture-body-sentinel-91c2"

ENV = {"ENDPOINT_URL": "https://events.example.invalid/api", "ALLOWED_HOSTS": "events.example.invalid",
       "ENVIRONMENT": "dev", "SECRET_ARN": "arn:aws:secretsmanager:ca-central-1:000000000000:secret:x"}
PD_ARN = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:pd"
PD_ENV = {"ENDPOINT_URL": "https://events.pagerduty.com/v2/enqueue", "ALLOWED_HOSTS": "events.pagerduty.com",
          "ENVIRONMENT": "dev", "DELIVERY_MODE": "pagerduty_v2", "SECRET_ARN": PD_ARN}

ALARM_ARN_G = "arn:aws:cloudwatch:ca-central-1:111111111111:alarm:demo"
ALARM_KEY = "cloudwatch:arn:aws:cloudwatch:ca-central-1:111111111111:alarm:demo"
ALARM = {"AlarmName": "db-cpu", "AlarmArn": ALARM_ARN_G, "NewStateValue": "ALARM",
         "NewStateReason": "bound", "StateChangeTime": "2026-12-01T00:01:00Z",
         "Trigger": {"MetricName": "CPU"}}
ALARM_OK = dict(ALARM, NewStateValue="OK")
EVENT_OPEN = {"schema_version": 1, "source": "cloudwatch", "title": "db-cpu", "description": "bound", "resource": "CPU",
              "severity": "major", "status": "open", "environment": "dev",
              "occurred_at": "2026-12-01T00:01:00Z", "dedupe_key": ALARM_KEY, "labels": {}}
EVENT_CLOSED = dict(EVENT_OPEN, severity="ok", status="closed")
AM = {"alerts": [{"status": "firing",
                  "labels": {"alertname": "PodCrash", "severity": "critical", "namespace": "demo"},
                  "annotations": {"summary": "short"}, "fingerprint": "abc",
                  "startsAt": "2026-12-01T00:01:00Z"}]}
AM_EVENT = {"schema_version": 1, "source": "alertmanager", "title": "PodCrash", "description": "short", "severity": "critical",
            "status": "open", "resource": "demo", "environment": "dev",
            "occurred_at": "2026-12-01T00:01:00Z", "dedupe_key": "alertmanager:abc",
            "labels": {"alertname": "PodCrash", "severity": "critical", "namespace": "demo"}}

HELIX_ORIGIN = "https://helix.example.invalid"
LOGIN = "/ims/api/v1/access_keys/login"
SEARCH = "/events-service/api/v1.0/events/msearch"
CREATE = "/events-service/api/v2.0/events"
CLOSE = "/events-service/api/v1.0/events/"
WRITER_ARN = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:demo-dev-helix-writer-Ab12Cd"
READER_ARN = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:demo-dev-helix-reader-Ef34Gh"
WRITER_SECRET = "fixture-tenant::fixture-writer-key::fixture-writer-secret"
READER_KEY = "fixture-reader-ak"
READER_SECRET = "fixture-reader-sk"
ALARM_ARN = "arn:aws:cloudwatch:ca-central-1:111111111111:alarm:demo-dev-db-composite"
QUEUE_ARN = "arn:aws:sqs:ca-central-1:111111111111:demo-dev-sqs-helix"
T0, T1, T2, T3 = ("2026-12-01T00:00:00Z", "2026-12-01T00:01:00Z",
                  "2026-12-01T00:02:00Z", "2026-12-01T00:03:00Z")
N0, N1, N2, N3 = ("2026-12-01T00:00:00.000000Z", "2026-12-01T00:01:00.000000Z",
                  "2026-12-01T00:02:00.000000Z", "2026-12-01T00:03:00.000000Z")
EVENT_ID_1 = "6f1c2b3a-0000-4000-8000-000000000001"
EVENT_ID_2 = "6f1c2b3a-0000-4000-8000-000000000002"
EVENT_ID_3 = "6f1c2b3a-0000-4000-8000-000000000003"


class Forbidden:
    """A boundary that must not be touched in these tests."""

    def __init__(self, name):
        self._name = name

    def __getattr__(self, attr):
        if attr.startswith("__"):
            raise AttributeError(attr)
        VIOLATIONS.append(self._name + "." + attr)
        raise AssertionError(self._name + " must not be used")

    def __call__(self, *args, **kwargs):
        VIOLATIONS.append(self._name + "()")
        raise AssertionError(self._name + " must not be used")


class Clock:
    """Fake of the module's time boundary: an independent integer clock T, no sleep."""

    def __init__(self, now):
        self.now = now

    def time(self):
        return float(self.now)

    def sleep(self, _seconds):
        VIOLATIONS.append("sleep")
        raise AssertionError("sleep is not allowed")


class Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage() + (record.exc_text or ""))


class Response:
    """Context manager with a bounded read(n), like the urllib response."""

    def __init__(self, status, body=b"", headers=None):
        self.status, self.body, self.headers = status, body, dict(headers or {})

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, n):
        if type(n) is not int or n < 0:
            VIOLATIONS.append("unbounded read")
            raise AssertionError("bounded read required")
        return self.body[:n]


class Opener:
    """Records URL, method, body, headers and timeout. Errors are raised after dispatch."""

    def __init__(self, status=200, body=b"", error=None, on_send=None):
        self.status, self.body, self.error, self.on_send = status, body, error, on_send
        self.requests = []

    def __call__(self, request, timeout):
        self.requests.append({"request": request, "url": request.full_url, "method": request.get_method(),
                              "body": request.data, "timeout": timeout,
                              "headers": {k.lower(): v for k, v in request.header_items()}})
        if self.on_send is not None:
            self.on_send(request)
        if self.error is not None:
            raise self.error
        if self.status >= 300:
            raise urllib.error.HTTPError(request.full_url, self.status, "fixture", {}, None)
        return Response(self.status, self.body)


class Secrets:
    """Secrets Manager fake. Records the SecretId and VersionStage of every call."""

    def __init__(self, documents):
        self.documents = documents
        self.calls = []

    def get_secret_value(self, SecretId, VersionStage=None):
        self.calls.append((SecretId, VersionStage))
        return copy.deepcopy(self.documents[SecretId])


def generic_secrets():
    return Secrets({ENV["SECRET_ARN"]: {"SecretString": GENERIC_TOKEN}})


def pd_secrets(value=PD_KEY):
    return Secrets({PD_ARN: {"SecretString": value}})


class ConditionalCheckFailed(Exception):
    """Stand-in for the DynamoDB conditional check failure."""


class ServiceUnavailable(Exception):
    """Stand-in for an AWS service error."""


GENERAL = ("attribute_not_exists(dedupe_key) OR (expires_at <= :now AND "
           "(attribute_not_exists(disposition) OR disposition = :sent))")
FINISH = "claim_id = :id AND disposition = :pending"
HELIX_NEW = "attribute_not_exists(dedupe_key) AND attribute_not_exists(#sk)"
HELIX_CAS = ("revision", "generation", "generation_sha256", "disposition", "claim_id",
             "last_transition_state", "last_transition_utc")


class Table:
    """DynamoDB fake with the composite key (dedupe_key, status).

    get_item needs ConsistentRead=True and returns a copy. put_item knows exactly the
    general claim, the finish, the Helix create and the 7-value Helix CAS conditions; it
    stores atomically only when the condition holds. Any other expression is a test error.
    after_get and after_put let a test script a deterministic competing writer.
    """

    def __init__(self):
        self.items = {}
        self.puts = []
        self.refused = []
        self.after_get = None
        self.after_put = None
        self.put_error = None

    def _protocol(self, message):
        VIOLATIONS.append("table: " + message)
        raise AssertionError(message)

    def get_item(self, Key, ConsistentRead=False):
        if ConsistentRead is not True:
            self._protocol("consistent read required")
        if set(Key) != {"dedupe_key", "status"}:
            self._protocol("unexpected key")
        item = self.items.get((Key["dedupe_key"], Key["status"]))
        result = {"Item": copy.deepcopy(item)} if item is not None else {}
        hook, self.after_get = self.after_get, None
        if hook is not None:
            hook()
        return result

    def put_item(self, Item, ConditionExpression, ExpressionAttributeNames=None, ExpressionAttributeValues=None):
        if self.put_error is not None:
            error, self.put_error = self.put_error, None
            raise error
        names = ExpressionAttributeNames or {}
        values = ExpressionAttributeValues or {}
        row = self.items.get((Item["dedupe_key"], Item["status"]))
        if ConditionExpression == GENERAL:
            if names or set(values) != {":now", ":sent"}:
                self._protocol("general claim attributes")
            ok = row is None or ("expires_at" in row and row["expires_at"] <= values[":now"]
                                 and ("disposition" not in row or row["disposition"] == values[":sent"]))
        elif ConditionExpression == FINISH:
            if names or set(values) != {":id", ":pending"}:
                self._protocol("finish attributes")
            ok = (row is not None and row.get("claim_id") == values[":id"]
                  and row.get("disposition") == values[":pending"])
        elif ConditionExpression == HELIX_NEW:
            if names != {"#sk": "status"} or values:
                self._protocol("helix create attributes")
            ok = row is None
        else:
            attrs = []
            ok = row is not None
            for term in ConditionExpression.split(" AND "):
                left, sep, right = term.partition(" = ")
                if not sep or left not in names or right not in values or left[1:] != right[1:]:
                    self._protocol("unrecognised condition " + ConditionExpression)
                attrs.append(names[left])
                ok = ok and row.get(names[left]) == values[right]
            if sorted(attrs) != sorted(HELIX_CAS) or len(names) != 7 or len(values) != 7:
                self._protocol("helix CAS must name exactly 7 attributes")
        if not ok:
            self.refused.append(copy.deepcopy(Item))
            raise ConditionalCheckFailed("conditional check failed")
        key = (Item["dedupe_key"], Item["status"])
        self.items[key] = copy.deepcopy(Item)
        self.puts.append(copy.deepcopy(Item))
        hook, self.after_put = self.after_put, None
        if hook is not None:
            hook(self.items[key])


TOPIC = "arn:aws:sns:ca-central-1:111111111111:demo-dev-sns-alerts"
SENT_AT = "2026-12-01T00:02:00.000Z"


def record(message, message_id="m1"):
    """SNS notification inside an SQS message."""
    return {"Records": [{"messageId": message_id, "body": json.dumps({
        "Type": "Notification", "TopicArn": TOPIC, "Timestamp": SENT_AT, "Message": message if isinstance(message, str) else json.dumps(message)})}]}


def raw_record(body, message_id):
    return {"messageId": message_id, "body": body}


class Boundaries(unittest.TestCase):
    def setUp(self):
        del VIOLATIONS[:]
        forwarder._secret_cache.clear()
        forwarder._secret_cache.update(value=None, expires=0.0)
        self.clock = Clock(T)
        self.stdout = io.StringIO()
        self.logs = Capture()
        root = logging.getLogger()
        root.addHandler(self.logs)
        self.addCleanup(root.removeHandler, self.logs)
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.addCleanup(self._no_violations)
        self.stack.enter_context(mock.patch.object(forwarder, "time", self.clock))
        self.stack.enter_context(mock.patch.object(forwarder, "_OPENER", Forbidden("production opener")))
        self.stack.enter_context(mock.patch.dict(sys.modules, {"boto3": Forbidden("boto3")}))
        self.stack.enter_context(mock.patch("subprocess.Popen", Forbidden("subprocess")))
        self.stack.enter_context(mock.patch("socket.create_connection", Forbidden("network")))
        self.stack.enter_context(contextlib.redirect_stdout(self.stdout))

    def _no_violations(self):
        self.assertEqual(VIOLATIONS, [])

    def metrics(self):
        names = []
        for line in self.stdout.getvalue().splitlines():
            names.extend(k for k in json.loads(line) if k != "_aws")
        return names

    def assertNoLeak(self, *sentinels, result=None):
        text = self.stdout.getvalue() + "\n".join(self.logs.messages) + json.dumps(result or {})
        for sentinel in sentinels:
            self.assertNotIn(sentinel, text)


class ForwarderTest(Boundaries):
    def setUp(self):
        super().setUp()
        self.config = forwarder.load_config(ENV)

    # EVT-09: HTTPS and the hostname allowlist; a PagerDuty endpoint is fixed exactly.
    def test_refuses_plain_http_and_unlisted_host(self):
        with self.assertRaises(ValueError):
            forwarder.load_config({**ENV, "ENDPOINT_URL": "http://events.example.invalid/api"})
        with self.assertRaises(ValueError):
            forwarder.load_config({**ENV, "ENDPOINT_URL": "https://other.example.invalid/api"})
        for endpoint in ("https://events.pagerduty.com:8443/v2/enqueue", "https://events.pagerduty.com:443/v2/enqueue"):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                forwarder.load_config({**PD_ENV, "ENDPOINT_URL": endpoint})

    # EVT-01a: the generic secret goes only into the header, one POST, SENT row.
    def test_alarm_is_delivered_with_the_secret_header(self):
        opener, table, secrets = Opener(status=200), Table(), generic_secrets()
        result = forwarder.handler(record(ALARM), None, self.config, table, opener, secrets)
        self.assertEqual(result, {"batchItemFailures": []})
        self.assertEqual(len(opener.requests), 1)
        sent = opener.requests[0]
        self.assertEqual((sent["url"], sent["method"], sent["timeout"]),
                         ("https://events.example.invalid/api", "POST", 5.0))
        self.assertEqual(sent["request"].get_header("Authorization"), GENERIC_TOKEN)
        self.assertEqual(json.loads(sent["body"]), EVENT_OPEN)
        self.assertNotIn(GENERIC_TOKEN, sent["body"].decode())
        self.assertEqual(secrets.calls, [(ENV["SECRET_ARN"], None)])
        row = table.items[(ALARM_KEY, "open")]
        self.assertEqual({k: v for k, v in row.items() if k != "claim_id"},
                         {"dedupe_key": ALARM_KEY, "status": "open", "disposition": "SENT", "expires_at": T + 3600})
        self.assertEqual(self.metrics(), ["Delivered"])
        self.assertNoLeak(GENERIC_TOKEN, result=result)

    # EVT-01a: CloudWatch normalization; an unrecognised shape is refused before any claim.
    def test_cloudwatch_normalization(self):
        self.assertEqual(forwarder.normalize(ALARM, "dev"), [EVENT_OPEN])
        self.assertEqual(forwarder.normalize(ALARM_OK, "dev"), [EVENT_CLOSED])
        with self.assertRaises(forwarder.Permanent):
            forwarder.normalize({}, "dev")
        with self.assertRaises(forwarder.Permanent):
            forwarder.normalize("[1]", "dev")
        opener, table = Opener(status=200), Table()
        result = forwarder.handler(record({}), None, self.config, table, opener, generic_secrets())
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual((opener.requests, table.puts), ([], []))
        # The generic route turns a non-JSON SNS string into a warning by explicit design.
        # This is not a claim that every unknown source is refused.
        plain = {"schema_version": 1, "source": TOPIC, "title": "plain text", "description": "", "severity": "warning",
                 "status": "open", "resource": "", "environment": "dev", "occurred_at": SENT_AT,
                 "dedupe_key": hashlib.sha256(b"plain text").hexdigest(), "labels": {}}
        self.assertEqual(forwarder.normalize("plain text", "dev", TOPIC, SENT_AT), [plain])
        opener = Opener(status=200)
        result = forwarder.handler(record("plain text"), None, self.config, Table(), opener, generic_secrets())
        self.assertEqual((result, json.loads(opener.requests[0]["body"])), ({"batchItemFailures": []}, plain))

    # EVT-01d: the time of occurrence is required in every shape; nothing is claimed or sent without it.
    def test_event_without_a_time_is_refused(self):
        first, second = copy.deepcopy(AM["alerts"][0]), dict(AM["alerts"][0], fingerprint="f2")
        del second["startsAt"]
        for name, message in {"alarm": {k: v for k, v in ALARM.items() if k != "StateChangeTime"}, "alarm_empty": dict(ALARM, StateChangeTime=""),
                              "one_of_two_alerts": {"alerts": [first, second]}, "normalized": {"normalized": dict(EVENT_OPEN, occurred_at=None)}}.items():
            with self.subTest(name):
                with self.assertRaisesRegex(forwarder.Permanent, "event without a time"):
                    forwarder.normalize(message, "dev", TOPIC, SENT_AT)
                opener, table = Opener(status=200), Table()
                result = forwarder.handler(record(message), None, self.config, table, opener, generic_secrets())
                self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
                self.assertEqual((opener.requests, table.puts), ([], []))
        with self.assertRaisesRegex(forwarder.Permanent, "event without a time"):
            forwarder.normalize("plain text", "dev", TOPIC)

    # EVT-01c: the version of an event that another publisher has already normalised.
    def test_version_of_a_normalised_event(self):
        bare = {key: value for key, value in EVENT_OPEN.items() if key != "schema_version"}
        for name, event in {"version_1": EVENT_OPEN, "no_version_is_the_form_before_version_1": bare}.items():
            with self.subTest(name):
                self.assertEqual(forwarder.normalize({"normalized": event}, "dev", TOPIC), [dict(EVENT_OPEN, source=TOPIC)])
        for wrong in (0, 2, -1, "1", 1.0, True, None, [], {}):
            with self.subTest(version=wrong), self.assertRaisesRegex(forwarder.Permanent, "unsupported event version"):
                forwarder.normalize({"normalized": {**bare, "schema_version": wrong}}, "dev")
        with self.assertRaisesRegex(forwarder.Permanent, "unsupported event version"):
            forwarder.normalize({"normalized": "text"}, "dev")
        opener, table = Opener(status=200), Table()
        result = forwarder.handler(record({"normalized": {**bare, "schema_version": 2}}), None, self.config, table, opener, generic_secrets())
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual((opener.requests, table.puts), ([], []))

    # EVT-01d: the source of a normalised event is its topic or queue, never its own text.
    def test_source_of_a_normalised_event_is_its_transport(self):
        opener = Opener(status=200)
        forwarder.handler(record({"normalized": EVENT_OPEN}), None, self.config, Table(), opener, generic_secrets())
        self.assertEqual(json.loads(opener.requests[0]["body"])["source"], TOPIC)
        raw = {"messageId": "m1", "eventSourceARN": QUEUE_ARN, "body": json.dumps({"normalized": EVENT_OPEN, "TopicArn": TOPIC})}
        opener = Opener(status=200)  # raw delivery has no notification around it, so a TopicArn in the text proves nothing
        forwarder.handler({"Records": [raw]}, None, self.config, Table(), opener, generic_secrets())
        self.assertEqual(json.loads(opener.requests[0]["body"])["source"], QUEUE_ARN)
        del raw["eventSourceARN"]
        opener, table = Opener(status=200), Table()
        result = forwarder.handler({"Records": [raw]}, None, self.config, table, opener, generic_secrets())
        self.assertEqual((result, opener.requests, table.puts), ({"batchItemFailures": [{"itemIdentifier": "m1"}]}, [], []))

    # EVT-01b: generic field mapping of an Alertmanager notification.
    def test_mapping_and_alertmanager_shape(self):
        config = forwarder.load_config({**ENV, "MAPPING_JSON": json.dumps({
            "fields": {"msg": "title", "severity": "severity"}, "severity_map": {"critical": "CRITICAL"},
            "static": {"class": "EVENT"}})})
        opener = Opener(status=200)
        message = {"alerts": [{"status": "firing", "labels": {"alertname": "PodCrash", "severity": "critical"},
                               "fingerprint": "abc", "startsAt": "2026-12-01T00:01:00Z"}]}
        result = forwarder.handler(record(message), None, config, Table(), opener, generic_secrets())
        self.assertEqual(result, {"batchItemFailures": []})
        self.assertEqual(len(opener.requests), 1)
        self.assertEqual(json.loads(opener.requests[0]["body"]), {"class": "EVENT", "msg": "PodCrash", "severity": "CRITICAL"})

    # EVT-01b: Alertmanager firing and resolved normalization.
    def test_alertmanager_resolved(self):
        self.assertEqual(forwarder.normalize(AM, "dev"), [AM_EVENT])
        resolved = copy.deepcopy(AM)
        resolved["alerts"][0]["status"] = "resolved"
        self.assertEqual(forwarder.normalize(resolved, "dev"), [dict(AM_EVENT, severity="ok", status="closed")])
        many = {"alerts": [dict(AM["alerts"][0], fingerprint="f%d" % i) for i in range(101)]}
        self.assertEqual(len(forwarder.normalize(many, "dev")), 101)
        # Observed truncation (30 labels). This is not completeness.
        wide = copy.deepcopy(AM)
        wide["alerts"][0]["labels"] = {"l%02d" % i: "v" for i in range(31)}
        self.assertEqual(len(forwarder.normalize(wide, "dev")[0]["labels"]), 30)

    # EVT-01e: no alert of a large message is lost. One run sends at most 100 new ones, the next receive sends the rest.
    def test_large_message_is_delivered_over_several_receives(self):
        for settings, secrets, status in ((ENV, generic_secrets, 200), (PD_ENV, pd_secrets, 202)):
            with self.subTest(mode=settings.get("DELIVERY_MODE", "generic")):
                config, table, sent = forwarder.load_config(settings), Table(), []
                message = {"alerts": [dict(AM["alerts"][0], fingerprint="f%d" % i) for i in range(250)]}
                for new, failures in ((100, [{"itemIdentifier": "m1"}]), (100, [{"itemIdentifier": "m1"}]), (50, [])):
                    opener = Opener(status=status)
                    result = forwarder.handler(record(message), None, config, table, opener, secrets())
                    self.assertEqual((result, len(opener.requests)), ({"batchItemFailures": failures}, new))
                    sent += [request["body"] for request in opener.requests]
                self.assertEqual((len(set(sent)), {row["disposition"] for row in table.items.values()}), (250, {"SENT"}))
                self.assertIn("RetryLater", self.metrics())
        # The function has 30 seconds. No claim starts that it may not finish.
        clock, opener, table = mock.Mock(), Opener(status=200), Table()
        clock.get_remaining_time_in_millis.side_effect = [30000, 9000, 8999]
        result = forwarder.handler(record({"alerts": message["alerts"][:3]}), clock, self.config, table, opener, generic_secrets())
        self.assertEqual((result, len(opener.requests)), ({"batchItemFailures": [{"itemIdentifier": "m1"}]}, 2))
        self.assertEqual([row["disposition"] for row in table.items.values()], ["SENT", "SENT"])
        exact = {"alerts": message["alerts"][:100]}
        result = forwarder.handler(record(exact), None, self.config, Table(), Opener(status=200), generic_secrets())
        self.assertEqual(result, {"batchItemFailures": []})

    # EVT-01b: an unknown mapping field is permanent; no claim and no POST.
    def test_unknown_mapping_field_is_permanent(self):
        config = forwarder.load_config({**ENV, "MAPPING_JSON": json.dumps({"fields": {"x": "nope"}})})
        opener, table = Opener(status=200), Table()
        result = forwarder.handler(record(ALARM), None, config, table, opener, generic_secrets())
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual((opener.requests, table.puts), ([], []))
        self.assertEqual(self.metrics(), ["PermanentFailure"])

    # EVT-02: PagerDuty trigger and resolve bodies; the routing key is only in the body.
    # PD-BODY stays held: the 202 body is not given a meaning here.
    def test_pagerduty_trigger_resolve(self):
        config = forwarder.load_config(PD_ENV)
        secrets = pd_secrets()
        dedup = hashlib.sha256(
            b'["dev","cloudwatch","cloudwatch:arn:aws:cloudwatch:ca-central-1:111111111111:alarm:demo"]').hexdigest()
        opener = Opener(status=202, body=b'{"status":"success"}')
        forwarder.deliver(dict(EVENT_OPEN), config, opener, secrets)
        forwarder.deliver(dict(EVENT_CLOSED), config, opener, secrets)
        self.assertEqual([(r["url"], r["method"]) for r in opener.requests],
                         [("https://events.pagerduty.com/v2/enqueue", "POST")] * 2)
        self.assertEqual(json.loads(opener.requests[0]["body"]), {
            "routing_key": PD_KEY, "event_action": "trigger", "dedup_key": dedup,
            "payload": {"summary": "db-cpu", "source": "CPU", "severity": "error", "group": "dev",
                        "custom_details": {"description": "bound"}}})
        self.assertEqual(json.loads(opener.requests[1]["body"]),
                         {"routing_key": PD_KEY, "event_action": "resolve", "dedup_key": dedup})
        for sent in opener.requests:
            self.assertEqual(sent["headers"], {"content-type": "application/json"})
        self.assertEqual(secrets.calls, [(PD_ARN, None)])
        with self.assertRaises(forwarder.Permanent):
            forwarder.deliver(dict(EVENT_OPEN), config, Opener(status=202, body=b"x" * 65537), pd_secrets())
        # A 200 is not the PagerDuty acceptance status: RetryLater, no SENT row.
        forwarder._secret_cache.update(value=None, expires=0.0)
        table = Table()
        result = forwarder.handler(record(ALARM), None, config, table, Opener(status=200), pd_secrets())
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        (row,) = table.items.values()
        self.assertEqual(row["disposition"], "UNKNOWN")
        self.assertNotIn("expires_at", row)
        # A 31-character key is refused before any send, and the cache is cleared.
        forwarder._secret_cache.update(value=None, expires=0.0)
        short = Opener(status=202)
        with self.assertRaises(forwarder.Permanent):
            forwarder.deliver(dict(EVENT_OPEN), config, short, pd_secrets(PD_KEY[:31]))
        self.assertEqual(short.requests, [])
        self.assertIsNone(forwarder._secret_cache["value"])
        self.assertNoLeak(PD_KEY, PD_KEY[:31], result=result)

    # EVT-04: an unexpired SENT row suppresses the second POST.
    def test_duplicate_is_suppressed(self):
        table, opener = Table(), Opener(status=200)
        first = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
        second = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
        self.assertEqual((first, second), ({"batchItemFailures": []}, {"batchItemFailures": []}))
        self.assertEqual(len(opener.requests), 1)
        self.assertEqual(self.metrics(), ["Delivered", "Duplicate"])

    # EVT-04: expiry boundary, status dimension and a refused prior disposition.
    def test_expiry_and_status_dimension(self):
        def seeded(**row):
            table = Table()
            table.items[(ALARM_KEY, "open")] = dict({"dedupe_key": ALARM_KEY, "status": "open",
                                                     "disposition": "SENT", "claim_id": "c0"}, **row)
            return table

        opener = Opener(status=200)
        forwarder.handler(record(ALARM), None, self.config, seeded(expires_at=T + 1), opener, generic_secrets())
        self.assertEqual(opener.requests, [])
        table, opener = seeded(expires_at=T), Opener(status=200)
        result = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
        self.assertEqual((result, len(opener.requests)), ({"batchItemFailures": []}, 1))
        self.assertEqual(table.items[(ALARM_KEY, "open")]["expires_at"], T + 3600)
        table, opener = seeded(expires_at=T + 1), Opener(status=200)
        forwarder.handler(record(ALARM_OK), None, self.config, table, opener, generic_secrets())
        self.assertEqual(len(opener.requests), 1)
        self.assertEqual(table.items[(ALARM_KEY, "closed")]["disposition"], "SENT")
        table, opener = seeded(expires_at=T - 1, disposition="UNKNOWN"), Opener(status=200)
        result = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual((opener.requests, table.puts), ([], []))

    # EVT-05: deterministic two-writer schedule: both read, the winner writes first.
    def test_conditional_winner(self):
        table, winner = Table(), {}

        def competitor():
            winner["claim"] = forwarder._claim_delivery(table, {"dedupe_key": ALARM_KEY, "status": "open"})

        table.after_get = competitor
        opener = Opener(status=200)
        result = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual(winner["claim"]["disposition"], "IN_FLIGHT")
        self.assertEqual(table.items[(ALARM_KEY, "open")], winner["claim"])
        self.assertEqual((len(table.puts), len(table.refused), opener.requests), (1, 1, []))
        # A changed claim_id on readback is refused.
        table = Table()
        table.after_put = lambda row: row.update(claim_id="00000000-0000-4000-8000-00000000dead")
        with self.assertRaises(forwarder.Permanent):
            forwarder._claim_delivery(table, {"dedupe_key": ALARM_KEY, "status": "open"})
        # IN_FLIGHT is not a lease, and UNKNOWN or an unexpiring SENT row is not SENT.
        for row in ({"disposition": "IN_FLIGHT", "claim_id": "c1"},
                    {"disposition": "UNKNOWN", "claim_id": "c1", "expires_at": T - 1},
                    {"disposition": "SENT", "claim_id": "c1"}):
            with self.subTest(row=row):
                table, opener = Table(), Opener(status=200)
                table.items[(ALARM_KEY, "open")] = dict(row, dedupe_key=ALARM_KEY, status="open")
                result = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
                self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
                self.assertEqual((opener.requests, table.puts), ([], []))

    # EVT-06: a timeout after dispatch is UNKNOWN and is never resent automatically.
    def test_ambiguous_request_not_resent(self):
        for env, secrets in ((ENV, generic_secrets), (PD_ENV, pd_secrets)):
            with self.subTest(mode=env.get("DELIVERY_MODE", "generic")):
                config, table = forwarder.load_config(env), Table()
                opener = Opener(error=TimeoutError("fixture timeout"))
                result = forwarder.handler(record(ALARM), None, config, table, opener, secrets())
                self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
                self.assertEqual(len(opener.requests), 1)
                (row,) = table.items.values()
                self.assertEqual(row["disposition"], "UNKNOWN")
                self.assertNotIn("expires_at", row)
                again = Opener(status=202)
                result = forwarder.handler(record(ALARM), None, config, table, again, secrets())
                self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
                self.assertEqual(again.requests, [])

    # EVT-07: retryable and permanent failures are both returned and left UNKNOWN.
    def test_retryable_and_permanent_failures_are_returned(self):
        for opener in (Opener(status=503), Opener(error=urllib.error.URLError("down")), Opener(status=400)):
            table = Table()
            result = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
            self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
            self.assertEqual(len(opener.requests), 1)
            self.assertEqual(table.items[(ALARM_KEY, "open")]["disposition"], "UNKNOWN")
        self.assertEqual(self.metrics(), ["RetryLater", "RetryLater", "PermanentFailure"])

    # EVT-07: 401/403 drop the cached secret; generic 400 keeps it; PagerDuty 400 drops it.
    def test_auth_failure_drops_cached_secret(self):
        forwarder.handler(record(ALARM), None, self.config, Table(), Opener(status=401), generic_secrets())
        self.assertIsNone(forwarder._secret_cache["value"])
        with self.assertRaises(forwarder.Permanent):
            forwarder.deliver(dict(EVENT_OPEN), self.config, Opener(status=403), generic_secrets())
        self.assertIsNone(forwarder._secret_cache["value"])
        with self.assertRaises(forwarder.Permanent):
            forwarder.deliver(dict(EVENT_OPEN), self.config, Opener(status=400), generic_secrets())
        self.assertEqual(forwarder._secret_cache["value"], GENERIC_TOKEN)
        with self.assertRaises(forwarder.Permanent):
            forwarder.deliver(dict(EVENT_OPEN), forwarder.load_config(PD_ENV), Opener(status=400), pd_secrets())
        self.assertIsNone(forwarder._secret_cache["value"])
        self.assertNoLeak(GENERIC_TOKEN, PD_KEY)

    # EVT-07: status classes per mode; a 3xx is never followed and is not success.
    def test_status_classes(self):
        pd = forwarder.load_config(PD_ENV)
        for status in (408, 429, 500, 502, 503, 504):
            with self.subTest(mode="generic", status=status), self.assertRaises(forwarder.RetryLater):
                forwarder.deliver(dict(EVENT_OPEN), self.config, Opener(status=status), generic_secrets())
        for status, error in ((501, forwarder.Permanent), (302, forwarder.Permanent)):
            with self.subTest(mode="generic", status=status):
                opener = Opener(status=status)
                with self.assertRaises(error):
                    forwarder.deliver(dict(EVENT_OPEN), self.config, opener, generic_secrets())
                self.assertEqual(len(opener.requests), 1)
        for status in (200, 204):
            with self.subTest(mode="generic", status=status):
                forwarder.deliver(dict(EVENT_OPEN), self.config, Opener(status=status), generic_secrets())
        with self.assertRaises(forwarder.Permanent):
            forwarder.deliver(dict(EVENT_OPEN), self.config, Opener(status=200, body=b"x" * 65537), generic_secrets())
        for status, error in ((501, forwarder.RetryLater), (201, forwarder.RetryLater), (302, forwarder.Permanent)):
            with self.subTest(mode="pagerduty_v2", status=status), self.assertRaises(error):
                forwarder.deliver(dict(EVENT_OPEN), pd, Opener(status=status), pd_secrets())
        forwarder.deliver(dict(EVENT_OPEN), pd, Opener(status=202), pd_secrets())

    # EVT-08: one invalid record fails alone; the others are delivered once.
    def test_batch_limits_and_sanitized_failure(self):
        good_m1 = record(ALARM, "m1")["Records"][0]
        good_m2 = record(AM, "m2")["Records"][0]
        opener = Opener(status=200)
        result = forwarder.handler({"Records": [good_m1, good_m2]}, None, self.config, Table(), opener, generic_secrets())
        self.assertEqual((result, len(opener.requests)), ({"batchItemFailures": []}, 2))
        deep = BODY_SENTINEL
        for _ in range(25):
            deep = [deep]
        bad_bodies = {
            "not_json": "not json " + BODY_SENTINEL,
            "duplicate_key": '{"Message": "%s", "Message": "%s"}' % (BODY_SENTINEL, BODY_SENTINEL),
            "oversize": json.dumps({"Message": json.dumps(AM), "pad": BODY_SENTINEL + "y" * 262200}),
            "too_deep": json.dumps({"Message": deep}),
            "too_many_elements": json.dumps({"Message": json.dumps(AM), "items": list(range(257)), "s": BODY_SENTINEL}),
            "long_string": json.dumps({"Message": json.dumps(AM), "pad": BODY_SENTINEL + "z" * 65537}),
        }
        for name, body in bad_bodies.items():
            with self.subTest(body=name):
                opener = Opener(status=200)
                event = {"Records": [good_m1, raw_record(body, "m2")]}
                result = forwarder.handler(event, None, self.config, Table(), opener, generic_secrets())
                self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m2"}]})
                self.assertEqual(len(opener.requests), 1)
                self.assertEqual(json.loads(opener.requests[0]["body"])["title"], "db-cpu")
        self.assertNoLeak(BODY_SENTINEL, GENERIC_TOKEN)

    # EVT-10: the finish needs the owner claim and IN_FLIGHT; it never overwrites a competitor.
    def test_finish_claim_owner_and_error(self):
        table = Table()

        def competitor(_request):
            table.items[(ALARM_KEY, "open")]["claim_id"] = "00000000-0000-4000-8000-0000000000c2"

        opener = Opener(status=200, on_send=competitor)
        result = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        row = table.items[(ALARM_KEY, "open")]
        self.assertEqual((row["claim_id"], row["disposition"]), ("00000000-0000-4000-8000-0000000000c2", "IN_FLIGHT"))
        self.assertNotIn("expires_at", row)
        self.assertEqual(len(table.refused), 1)
        self.assertEqual(table.refused[0]["disposition"], "SENT")
        self.assertNotIn("Delivered", self.metrics())
        table = Table()

        def unavailable(_request):
            table.put_error = ServiceUnavailable("fixture service error")

        opener = Opener(status=200, on_send=unavailable)
        result = forwarder.handler(record(ALARM), None, self.config, table, opener, generic_secrets())
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual(table.items[(ALARM_KEY, "open")]["disposition"], "IN_FLIGHT")
        self.assertNotIn("Delivered", self.metrics())


class RedirectRefused(unittest.TestCase):
    # EVT-09: redirects are refused and the production opener uses no environment proxy.
    def test_redirects_are_not_followed(self):
        handler = forwarder._NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://elsewhere.example/"))
        handlers = forwarder._OPENER.handlers
        # An opener keeps a proxy handler only when it has a proxy. The default handler would read the environment.
        environment = {"https_proxy": "http://proxy.example.invalid:3128"}
        with mock.patch.dict("os.environ", environment, clear=True):
            built = urllib.request.build_opener()
            self.assertTrue([h for h in built.handlers if isinstance(h, urllib.request.ProxyHandler)])
            source = Path(forwarder.__file__).read_text(encoding="utf-8")
            again = {"__name__": "forwarder_with_proxy", "__file__": forwarder.__file__}
            exec(compile(source, forwarder.__file__, "exec"), again)
        for opener in (forwarder._OPENER, again["_OPENER"]):
            self.assertEqual([h for h in opener.handlers if isinstance(h, urllib.request.ProxyHandler)], [])
        redirects = [h for h in handlers if isinstance(h, urllib.request.HTTPRedirectHandler)]
        self.assertTrue(redirects)
        self.assertTrue(all(isinstance(h, forwarder._NoRedirect) for h in redirects))


def helix_route(**changes):
    route = {
        "schema_version": 1,
        "scope": {"project": "demo", "environment": "dev", "partition": "aws",
                  "account_id": "111111111111", "region": "ca-central-1"},
        "route_id": "helix", "queue_arn": QUEUE_ARN,
        "dispatch_rule_arn": "arn:aws:events:ca-central-1:111111111111:rule/demo-dev-eventbus-ops/demo-dev-rule-helix-dispatch",
        "alarm_arns": [ALARM_ARN], "origin": HELIX_ORIGIN,
        "readback": {"secret_arn": READER_ARN,
                     "secret_kms_key_arn": "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-4000-8000-0000000000aa",
                     "tenant_id": "fixture-tenant", "user_id": "fixture-user", "principal_id": "fixture-principal",
                     "api_version": "v2.0/v1.0", "owner_receipt_sha256": "a" * 64,
                     "visibility_receipt_sha256": "b" * 64},
        "baseline_receipt_sha256": "c" * 64,
    }
    route.update(changes)
    return route


def helix_env(route=None, **changes):
    env = {"ENDPOINT_URL": HELIX_ORIGIN + CREATE, "ALLOWED_HOSTS": "helix.example.invalid",
           "ENVIRONMENT": "dev", "DELIVERY_MODE": "bmc_helix_v2", "SECRET_ARN": WRITER_ARN,
           "DEDUPE_TABLE": "demo-dev-dynamodb-helix",
           "HELIX_ROUTE_JSON": json.dumps(route or helix_route(), separators=(",", ":"))}
    env.update(changes)
    return env


def helix_record(message_id="m1", event_id=EVENT_ID_1, previous=("OK", T0), current=("ALARM", T1),
                 mutate_body=None, **record_changes):
    body = {"version": "0", "id": event_id, "source": "aws.cloudwatch",
            "detail-type": "CloudWatch Alarm State Change", "account": "111111111111",
            "region": "ca-central-1", "resources": [ALARM_ARN], "time": current[1],
            "detail": {"alarmName": "demo-dev-db-composite",
                       "previousState": {"value": previous[0], "timestamp": previous[1]},
                       "state": {"value": current[0], "timestamp": current[1]}}}
    if mutate_body is not None:
        mutate_body(body)
    item = {"eventSource": "aws:sqs", "eventSourceARN": QUEUE_ARN, "awsRegion": "ca-central-1",
            "messageId": message_id, "body": json.dumps(body)}
    item.update(record_changes)
    return item


def helix_secrets():
    return Secrets({
        READER_ARN: {"ARN": READER_ARN, "VersionId": "reader-v1", "VersionStages": ["AWSCURRENT"],
                     "SecretString": json.dumps({"access_key": READER_KEY, "access_secret_key": READER_SECRET})},
        WRITER_ARN: {"ARN": WRITER_ARN, "VersionId": "writer-v1", "VersionStages": ["AWSCURRENT"],
                     "SecretString": WRITER_SECRET},
    })


class Authority:
    """Scripted consumer-side reads of an already granted route authority."""

    writer_version = "writer-v1"
    reader_version = "reader-v1"

    def __init__(self):
        self.calls = []

    def require_current(self, route, action):
        self.calls.append(("current", action, route["route_id"]))

    def require_incident_free(self, route, prior, previous):
        self.calls.append(("incident_free", prior, previous))


class Context:
    def __init__(self, authority, remaining=()):
        self.helix_route_authority = authority
        self.remaining = list(remaining)

    def get_remaining_time_in_millis(self):
        return self.remaining.pop(0) if self.remaining else 30000


class HelixServer:
    """Fake of forwarder._OPENER for the native Helix lifecycle (LOGIN, SEARCH, CREATE, CLOSE)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.requests, self.events = [], {}
        self.create_mutator = self.search_mutator = None

    def actions(self):
        return [(r["method"], r["path"]) for r in self.requests]

    def open(self, request, timeout):
        url, method = request.full_url, request.get_method()
        if not url.startswith(HELIX_ORIGIN + "/"):
            VIOLATIONS.append("helix destination " + url)
            raise AssertionError("unexpected destination")
        path, data = url[len(HELIX_ORIGIN):], json.loads(request.data)
        self.requests.append({"method": method, "path": path, "body": data, "timeout": timeout,
                              "headers": {k.lower(): v for k, v in request.header_items()}})
        if (method, path) == ("POST", LOGIN):
            doc = {"tenant_id": "fixture-tenant", "user_id": "fixture-user",
                   "principal_id": "fixture-principal", "json_web_token": "aaa.bbb.ccc"}
        elif (method, path) == ("POST", SEARCH):
            generation = data["query"]["bool"]["filter"][0]["query_string"]["query"].split(":", 1)[1]
            hits = [{"_source": {"source_identifier": e["generation"], "_tenant_id": "fixture-tenant",
                                 "_identifier": ident, "class": "EVENT", "status": e["status"]}}
                    for ident, e in self.events.items() if e["generation"] == generation]
            doc = {"status": 200, "timed_out": False, "responses": [{
                "status": 200, "timed_out": False, "_shards": {"total": 1, "successful": 1, "failed": 0},
                "hits": {"total": {"relation": "eq", "value": len(hits)}, "hits": hits}}]}
            if self.search_mutator is not None:
                self.search_mutator(doc)
        elif (method, path) == ("POST", CREATE):
            ident = "event-%d" % (len(self.events) + 1)
            self.events[ident] = {"generation": data[0]["source_identifier"], "status": "OPEN"}
            doc = {"responseTimeStamp": 1, "statusCode": "200", "statusMsg": "OK",
                   "results": [{"position": 1, "id": ident, "status": "SUCCESS"}]}
            if self.create_mutator is not None:
                self.create_mutator(doc)
        elif method == "PATCH" and path.startswith(CLOSE) and path[len(CLOSE):] in self.events:
            ident = path[len(CLOSE):]
            if data != {"status": "CLOSED"}:
                VIOLATIONS.append("close body")
                raise AssertionError("unexpected close body")
            self.events[ident]["status"] = "CLOSED"
            doc = {"responseTimeStamp": 1, "statusCode": "200", "statusMsg": "OK", "successfullEventIds": [ident]}
        else:
            VIOLATIONS.append("helix request %s %s" % (method, path))
            raise AssertionError("unexpected Helix request")
        return Response(200, json.dumps(doc).encode())


class HelixLifecycle(Boundaries):
    def setUp(self):
        super().setUp()
        self.server = HelixServer()
        self.stack.enter_context(mock.patch.object(forwarder, "_OPENER", self.server))
        self.fresh()

    def fresh(self, env=None):
        self.server.reset()
        self.config = forwarder.load_config(env or helix_env())
        self.table, self.secrets, self.authority = Table(), helix_secrets(), Authority()

    def deliver_batch(self, records, context=None):
        return forwarder.handler({"Records": records}, context or Context(self.authority), self.config,
                                 self.table, Forbidden("generic opener"), self.secrets)

    def row(self):
        (row,) = self.table.items.values()
        return row

    # EVT-03a: typed SQS / CloudWatch Alarm State Change ingress and the INGRESS authority read.
    def test_ingress_and_current_authority(self):
        route = forwarder._helix_route(self.config)
        self.assertEqual(forwarder._normalize_helix_record(helix_record(), route), {
            "arn": ALARM_ARN, "title": "demo-dev-db-composite", "state": "ALARM", "prior": "OK",
            "stamp": N1, "previous": N0, "event_id": EVENT_ID_1})
        self.assertEqual(self.deliver_batch([helix_record()]), {"batchItemFailures": []})
        self.assertEqual(self.authority.calls[0], ("current", "INGRESS", "helix"))
        other_alarm = ALARM_ARN.replace("db-composite", "web-composite")
        mutations = {
            "queue": helix_record(eventSourceARN=QUEUE_ARN + "-other"),
            "region": helix_record(awsRegion="us-east-1"),
            "second_alarm": helix_record(mutate_body=lambda b: b.update(resources=[ALARM_ARN, other_alarm])),
            "not_newer": helix_record(previous=("OK", T1)),
            "unknown_state": helix_record(current=("PENDING", T1)),
            "generic_sns_body": dict(helix_record(), body=json.dumps({"Message": json.dumps(ALARM)})),
        }
        for name, item in mutations.items():
            with self.subTest(mutation=name):
                self.fresh()
                with self.assertRaises(forwarder.Permanent):
                    forwarder._normalize_helix_record(copy.deepcopy(item), route)
                self.assertEqual(self.deliver_batch([item]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
                self.assertEqual((self.server.requests, self.secrets.calls, self.table.puts), ([], [], []))
        same_secret = helix_route()
        same_secret["readback"]["secret_arn"] = WRITER_ARN
        self.fresh(helix_env(same_secret))
        with self.assertRaises(forwarder.Permanent):
            forwarder._helix_route(self.config)
        self.assertEqual(self.deliver_batch([helix_record()]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual((self.server.requests, self.secrets.calls), ([], []))
        self.fresh()
        result = self.deliver_batch([helix_record()], Context(None))
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual((self.server.requests, self.secrets.calls), ([], []))

    # EVT-03b / EVT-04: open, close and reopen with separate writer and reader credentials.
    def test_open_close_generation_and_readback(self):
        r1 = helix_record("m1", EVENT_ID_1, ("OK", T0), ("ALARM", T1))
        r2 = helix_record("m2", EVENT_ID_2, ("ALARM", T1), ("OK", T2))
        r3 = helix_record("m3", EVENT_ID_3, ("OK", T2), ("ALARM", T3))
        for item in (r1, r2, r3):
            self.assertEqual(self.deliver_batch([item]), {"batchItemFailures": []})
        self.assertEqual(self.server.actions(), [
            ("POST", CREATE), ("POST", LOGIN), ("POST", SEARCH),
            ("POST", LOGIN), ("POST", SEARCH), ("POST", LOGIN), ("POST", SEARCH),
            ("PATCH", CLOSE + "event-1"), ("POST", LOGIN), ("POST", SEARCH),
            ("POST", CREATE), ("POST", LOGIN), ("POST", SEARCH)])
        puts = self.table.puts
        self.assertEqual([p["disposition"] for p in puts], [
            "OPEN_CLAIMED", "OPEN_ACCEPTED", "OPEN_RECONCILED", "CLOSE_CLAIMED", "CLOSE_ACCEPTED", "CLOSED",
            "OPEN_CLAIMED", "OPEN_ACCEPTED", "OPEN_RECONCILED"])
        self.assertEqual([p["revision"] for p in puts], list(range(1, 10)))
        self.assertEqual([p["generation"] for p in puts], [1] * 6 + [2] * 3)
        for put in puts:
            terminal = put["disposition"] in ("OPEN_RECONCILED", "CLOSED")
            self.assertEqual(put["claim_id"] is None, terminal)
        self.assertEqual([puts[i]["accepted_event_id"] for i in (1, 4, 7)], ["event-1", "event-1", "event-2"])
        self.assertEqual(puts[0]["generation_sha256"], puts[5]["generation_sha256"])
        self.assertNotEqual(puts[0]["generation_sha256"], puts[6]["generation_sha256"])
        creates = [r for r in self.server.requests if r["path"] == CREATE]
        self.assertEqual(creates[0]["body"], [{"class": "EVENT", "severity": "MAJOR", "status": "OPEN",
                                               "object": ALARM_ARN, "msg": "demo-dev-db-composite",
                                               "source_identifier": puts[0]["generation_sha256"]}])
        searched = [r["body"]["query"]["bool"]["filter"][0]["query_string"]["query"]
                    for r in self.server.requests if r["path"] == SEARCH]
        self.assertEqual(searched, ["source_identifier.keyword:" + puts[0]["generation_sha256"]] * 4
                         + ["source_identifier.keyword:" + puts[6]["generation_sha256"]])
        self.assertEqual(self.secrets.calls, [(arn, "AWSCURRENT") for arn in (
            WRITER_ARN, READER_ARN, READER_ARN, READER_ARN, WRITER_ARN, READER_ARN, WRITER_ARN, READER_ARN)])
        for sent in self.server.requests:
            expected = {LOGIN: None, SEARCH: "Bearer aaa.bbb.ccc"}.get(sent["path"], "apiKey " + WRITER_SECRET)
            self.assertEqual(sent["headers"].get("authorization"), expected)
            if sent["path"] == LOGIN:
                self.assertEqual(sent["body"], {"access_key": READER_KEY, "access_secret_key": READER_SECRET})
        incident_free = [c for c in self.authority.calls if c[0] == "incident_free"]
        self.assertEqual(incident_free, [("incident_free", "OK", N0), ("incident_free", "OK", N2)])
        self.assertNoLeak(WRITER_SECRET, READER_KEY, READER_SECRET)
        # EVT-04: a terminal replay with the same stamp sends nothing; an older stamp is not new.
        sent_before, puts_before = len(self.server.requests), len(self.table.puts)
        self.assertEqual(self.deliver_batch([r3]), {"batchItemFailures": []})
        self.assertEqual(self.deliver_batch([r1]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual((len(self.server.requests), len(self.table.puts)), (sent_before, puts_before))

        # EVT-03b refusals. An ambiguous CREATE result stays OPEN_CLAIMED and is never re-created.
        self.fresh()
        self.server.create_mutator = lambda doc: doc["results"][0].update(position=2)
        self.assertEqual(self.deliver_batch([r1]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.server.create_mutator = None
        self.assertEqual([p["disposition"] for p in self.table.puts], ["OPEN_CLAIMED"])
        self.assertEqual(self.deliver_batch([r1]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual(self.server.actions().count(("POST", CREATE)), 1)
        readback_mutations = {
            "tenant": lambda d: d["responses"][0]["hits"]["hits"][0]["_source"].update(_tenant_id="other-tenant"),
            "shard_failed": lambda d: d["responses"][0]["_shards"].update(failed=1),
            "total_not_one": lambda d: d["responses"][0]["hits"]["total"].update(value=2),
            "partial": lambda d: d["responses"][0].update(partial=True),
            "other_id": lambda d: d["responses"][0]["hits"]["hits"][0]["_source"].update(_identifier="event-9"),
        }
        for name, mutate in readback_mutations.items():
            with self.subTest(readback=name):
                self.fresh()
                self.server.search_mutator = mutate
                self.assertEqual(self.deliver_batch([r1]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
                self.assertEqual(self.row()["disposition"], "OPEN_ACCEPTED")
                self.assertEqual(self.server.actions().count(("POST", CREATE)), 1)

    # EVT-06: a pending acceptance is reconciled by reads only, without a second mutation.
    def test_pending_reconciles_without_second_mutation(self):
        r1 = helix_record()
        self.server.search_mutator = lambda d: d["responses"][0].update(partial=True)
        self.assertEqual(self.deliver_batch([r1]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual(self.row()["disposition"], "OPEN_ACCEPTED")
        self.server.search_mutator = None
        before = len(self.server.requests)
        self.assertEqual(self.deliver_batch([r1]), {"batchItemFailures": []})
        self.assertEqual(self.server.actions()[before:], [("POST", LOGIN), ("POST", SEARCH)])
        self.assertEqual(self.row()["disposition"], "OPEN_RECONCILED")
        self.assertEqual(self.server.actions().count(("POST", CREATE)), 1)
        # Turning only ACCEPTED into CLAIMED is refused, with no CREATE or CLOSE.
        self.fresh()
        self.server.search_mutator = lambda d: d["responses"][0].update(partial=True)
        self.deliver_batch([r1])
        self.server.search_mutator = None
        self.row()["disposition"] = "OPEN_CLAIMED"
        before = self.server.actions()
        self.assertEqual(self.deliver_batch([r1]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual(self.server.actions(), before)

    # EVT-09: the Helix endpoint must be exactly the route origin plus the fixed path.
    def test_bound_origin(self):
        self.fresh(helix_env(helix_route(origin="https://helix-other.example.invalid")))
        self.assertEqual(self.deliver_batch([helix_record()]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual(self.server.requests, [])
        self.fresh(helix_env(ENDPOINT_URL=HELIX_ORIGIN + ":443" + CREATE))
        self.assertEqual(self.deliver_batch([helix_record()]), {"batchItemFailures": [{"itemIdentifier": "m1"}]})
        self.assertEqual(self.server.requests, [])
        with self.assertRaises(ValueError):
            forwarder.load_config(helix_env(ENDPOINT_URL=HELIX_ORIGIN + "/events-service/api/v1.0/events"))

    # EVT-08 (Helix): invalid message IDs fail the whole call; a low budget returns unstarted IDs once.
    def test_batch_budget_and_message_ids(self):
        with self.assertRaises(forwarder.Permanent):
            self.deliver_batch([helix_record("m1"), helix_record("bad id")])
        self.assertEqual(self.server.requests, [])
        first = helix_record("m1", eventSourceARN=QUEUE_ARN + "-other")
        records = [first, helix_record("m2"), helix_record("m2")]
        result = self.deliver_batch(records, Context(self.authority, remaining=[30000, 4999]))
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}, {"itemIdentifier": "m2"}]})
        self.assertEqual(self.server.requests, [])



class W6ProdDesignTests(unittest.TestCase):
    def test_incident_and_delivery_identity(self):
        p = dict(scope_sha256="1"*64, tenant_sha256="2"*64, resource_sha256="3"*64,
                 generation_sha256="4"*64, status="open")
        op = forwarder._prod_delivery_keys(p, "open")
        self.assertEqual(op, forwarder._prod_delivery_keys(dict(p), "open"))
        cl = forwarder._prod_delivery_keys(dict(p,status="closed"), "closed")
        self.assertEqual(op[0], cl[0])
        self.assertNotEqual(op[1], cl[1])
        self.assertNotEqual(op[0], forwarder._prod_delivery_keys(dict(p,generation_sha256="5"*64),"open")[0])

    def test_mismatch_refused(self):
        with self.assertRaises(forwarder.Permanent):
            forwarder._prod_delivery_keys({"status":"open"}, "closed")

    def test_prod_stops_before_any_client(self):
        for mode in ("bmc_helix_v2","pagerduty_v2"):
            with self.subTest(mode=mode):
                with self.assertRaises(forwarder.Permanent):
                    forwarder.handler({}, None, config={"environment":"prod","delivery_mode":mode})

if __name__ == "__main__":
    unittest.main()
