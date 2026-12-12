"""Offline tests for forwarder.py (written in pass 7, not run).

Run: python3 -I -m unittest discover -s ops/lambdas/event_forwarder -p 'test_*.py'
"""
import json
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forwarder  # noqa: E402

ENV = {"ENDPOINT_URL": "https://events.example.invalid/api", "ALLOWED_HOSTS": "events.example.invalid",
       "ENVIRONMENT": "dev", "SECRET_ARN": "arn:aws:secretsmanager:ca-central-1:000000000000:secret:x"}


class Response:
    def __init__(self, status):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Opener:
    def __init__(self, status=202, error=None):
        self.status, self.error, self.requests = status, error, []

    def __call__(self, request, timeout):
        self.requests.append(request)
        if self.error:
            raise self.error
        if self.status >= 400:
            raise urllib.error.HTTPError(request.full_url, self.status, "x", {}, None)
        return Response(self.status)


class Secrets:
    calls = 0

    def get_secret_value(self, SecretId):
        Secrets.calls += 1
        return {"SecretString": "token-value"}


class Table:
    def __init__(self):
        self.items = {}

    def get_item(self, Key):
        item = self.items.get((Key["dedupe_key"], Key["status"]))
        return {"Item": item} if item else {}

    def put_item(self, Item):
        self.items[(Item["dedupe_key"], Item["status"])] = Item


def record(message, message_id="m1"):
    return {"Records": [{"messageId": message_id, "body": json.dumps({"Message": json.dumps(message)})}]}


ALARM = {"AlarmName": "db-cpu", "AlarmArn": "arn:x", "NewStateValue": "ALARM", "NewStateReason": "high"}


class ForwarderTest(unittest.TestCase):
    def setUp(self):
        forwarder._secret_cache.update(value=None, expires=0.0)
        self.config = forwarder.load_config(ENV)

    def test_refuses_plain_http_and_unlisted_host(self):
        with self.assertRaises(ValueError):
            forwarder.load_config({**ENV, "ENDPOINT_URL": "http://events.example.invalid/api"})
        with self.assertRaises(ValueError):
            forwarder.load_config({**ENV, "ENDPOINT_URL": "https://other.example.invalid/api"})

    def test_alarm_is_delivered_with_the_secret_header(self):
        opener = Opener()
        result = forwarder.handler(record(ALARM), None, self.config, Table(), opener, Secrets())
        self.assertEqual(result, {"batchItemFailures": []})
        self.assertEqual(opener.requests[0].get_header("Authorization"), "token-value")
        self.assertEqual(json.loads(opener.requests[0].data)["severity"], "major")

    def test_duplicate_is_suppressed(self):
        table, opener = Table(), Opener()
        forwarder.handler(record(ALARM), None, self.config, table, opener, Secrets())
        forwarder.handler(record(ALARM), None, self.config, table, opener, Secrets())
        self.assertEqual(len(opener.requests), 1)

    def test_retryable_and_permanent_failures_are_returned(self):
        for opener in (Opener(status=503), Opener(error=urllib.error.URLError("down")), Opener(status=400)):
            result = forwarder.handler(record(ALARM), None, self.config, Table(), opener, Secrets())
            self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})

    def test_mapping_and_alertmanager_shape(self):
        config = forwarder.load_config({**ENV, "MAPPING_JSON": json.dumps({
            "fields": {"msg": "title", "severity": "severity"}, "severity_map": {"critical": "CRITICAL"},
            "static": {"class": "EVENT"}})})
        opener = Opener()
        message = {"alerts": [{"status": "firing", "labels": {"alertname": "PodCrash", "severity": "critical"},
                               "fingerprint": "abc"}]}
        forwarder.handler(record(message), None, config, Table(), opener, Secrets())
        self.assertEqual(json.loads(opener.requests[0].data), {"class": "EVENT", "msg": "PodCrash", "severity": "CRITICAL"})

    def test_unknown_mapping_field_is_permanent(self):
        config = forwarder.load_config({**ENV, "MAPPING_JSON": json.dumps({"fields": {"x": "nope"}})})
        result = forwarder.handler(record(ALARM), None, config, Table(), Opener(), Secrets())
        self.assertEqual(len(result["batchItemFailures"]), 1)

    def test_auth_failure_drops_cached_secret(self):
        forwarder.handler(record(ALARM), None, self.config, Table(), Opener(status=401), Secrets())
        self.assertIsNone(forwarder._secret_cache["value"])


class RedirectRefused(unittest.TestCase):
    def test_redirects_are_not_followed(self):
        handler = forwarder._NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://elsewhere.example/"))


if __name__ == "__main__":
    unittest.main()
