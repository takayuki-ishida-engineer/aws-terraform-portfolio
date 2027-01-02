"""The route catalog against this repository and against wrong rows."""
import copy
import importlib.util
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

import event_routes

CATALOG = event_routes.catalog()


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = event_routes.routes(event_routes.files())

    def changed(self, name, **changes):
        document = copy.deepcopy(CATALOG)
        next(row for row in document["routes"] if row["id"] == name).update(changes)
        return event_routes.problems(document, self.source)

    def test_repository(self):
        self.assertEqual(event_routes.problems(CATALOG, self.source), [])

    def test_a_new_route_needs_a_row(self):
        found = event_routes.problems(CATALOG, self.source | {"infra/modules/new/main.tf#pipes_pipe.new"})
        self.assertEqual(found, ["not listed: infra/modules/new/main.tf#pipes_pipe.new"])
        self.assertEqual(len(event_routes.problems(CATALOG, self.source - {CATALOG["routes"][0]["source"]})), 1)

    def test_wrong_rows(self):
        for name, changes, reason in (("ER-12", {"queue": "fifo"}, "ER-12: sns.amazonaws.com does not keep the order of a FIFO queue"), ("ER-01", {"queue": None}, "ER-01: queue type is missing"),
                                      ("ER-13", {"role": None}, "ER-13: execution role is missing"), ("ER-08", {"key": None}, "ER-08: key is missing"), ("ER-07", {"kept_in": " "}, "ER-07: fields"),
                                      ("ER-07", {"principal": "*"}, "ER-07: fields")):
            with self.subTest(reason=reason):
                self.assertEqual(self.changed(name, **changes), [reason])

    def test_resources_are_found_in_both_formats(self):
        text = 'resource "aws_pipes_pipe" "a" {\n}\n# resource "aws_pipes_pipe" "b" {\n'
        self.assertEqual(event_routes.routes({"x.tf": text, "y.tf.json": '{"resource": {"aws_pipes_pipe": {"c": {}}}}'}), {"x.tf#pipes_pipe.a", "y.tf.json#pipes_pipe.c"})


class EnvelopeTests(unittest.TestCase):
    def forwarder(self):
        path = event_routes.ROOT / "ops/lambdas/event_forwarder/forwarder.py"
        spec = importlib.util.spec_from_file_location("forwarder_under_test", path)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"boto3": ModuleType("boto3")}):
            spec.loader.exec_module(module)
        return module

    def test_forwarder_adds_the_version(self):
        event = self.forwarder().normalize({"AlarmName": "a", "AlarmArn": "arn", "NewStateValue": "ALARM", "StateChangeTime": "2027-01-04T00:00:00Z"}, "prod")[0]
        self.assertEqual(event_routes.envelope(CATALOG, event), "OK")
        for wrong in (0, 2, "1", 1.0, True, [1]):
            self.assertEqual(event_routes.envelope(CATALOG, {**event, "schema_version": wrong}), "OTHER_VERSION", wrong)
        without = {key: value for key, value in event.items() if key != "schema_version"}
        self.assertEqual(event_routes.envelope(CATALOG, without), "MISSING:schema_version")
        self.assertEqual(event_routes.envelope(CATALOG, {**event, "dedupe_key": ""}), "MISSING:dedupe_key")

    def test_a_message_cannot_choose_its_source(self):
        """A CloudWatch alarm that names another source in its text stays a CloudWatch alarm."""
        event = self.forwarder().normalize({"AlarmName": "a", "NewStateValue": "ALARM", "StateChangeTime": "2027-01-04T00:00:00Z", "source": "alertmanager"}, "prod")[0]
        self.assertEqual(event["source"], "cloudwatch")
        topic, body = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-alerts", {"title": "a", "source": "cloudwatch", "occurred_at": "2027-01-04T00:00:00Z"}
        event = self.forwarder().normalize({"normalized": body}, "prod", topic)[0]
        self.assertEqual((event["source"], event_routes.envelope(CATALOG, event)), (topic, "OK"))
        event = self.forwarder().normalize("plain text", "prod", topic, "2027-01-04T00:00:00Z")[0]
        self.assertEqual((event["source"], event_routes.envelope(CATALOG, event)), (topic, "OK"))


if __name__ == "__main__":
    unittest.main()
