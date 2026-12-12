"""Offline unit tests for the instance schedule Lambdas (written, not yet run).

boto3 is replaced by a fake module before import, so the tests need no AWS access,
credentials or network.
"""

import datetime
import json
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


class FakeClient:
    def __init__(self):
        self.calls = []
        self.states = {}
        self.online = set()

    def describe_instances(self, InstanceIds):
        self.calls.append(("describe_instances", tuple(InstanceIds)))
        return {"Reservations": [{"Instances": [{"InstanceId": i, "State": {"Name": self.states[i]}}
                                                for i in InstanceIds if i in self.states]}]}

    def start_instances(self, InstanceIds):
        self.calls.append(("start_instances", tuple(InstanceIds)))

    def stop_instances(self, InstanceIds):
        self.calls.append(("stop_instances", tuple(InstanceIds)))

    def describe_instance_information(self, Filters):
        ids = Filters[0]["Values"]
        return {"InstanceInformationList": [{"InstanceId": i, "PingStatus": "Online"} for i in ids if i in self.online]}

    def put_metric_data(self, **kwargs):
        self.calls.append(("put_metric_data", kwargs["MetricData"][0]["MetricName"]))

    def publish(self, **kwargs):
        self.calls.append(("publish", kwargs["TopicArn"]))


FAKE = FakeClient()
sys.modules["boto3"] = types.SimpleNamespace(client=lambda name: FAKE)

import controller  # noqa: E402
import schedule  # noqa: E402
import watchdog  # noqa: E402

ENV = {
    "SCHEDULE_TIMEZONE": "America/Toronto",
    "SCHEDULE_START_HOUR": "8",
    "SCHEDULE_STOP_HOUR": "19",
    "SCHEDULE_WEEKDAYS": "MON,TUE,WED,THU,FRI",
    "SCHEDULE_GRACE_MINUTES": "20",
    "INSTANCE_IDS": json.dumps(["i-0123456789abcdef0"]),
    "METRIC_NAMESPACE": "project/dev/InstanceSchedule",
}
INSTANCE = "i-0123456789abcdef0"


def at(local_iso):
    """America/Toronto local wall time -> aware UTC datetime."""
    from zoneinfo import ZoneInfo
    local = datetime.datetime.fromisoformat(local_iso).replace(tzinfo=ZoneInfo("America/Toronto"))
    return local.astimezone(datetime.timezone.utc)


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.config = schedule.load_config(ENV)

    def test_weekday_window(self):
        self.assertEqual(schedule.expected_state(self.config, at("2026-12-14T10:00:00")), "running")
        self.assertEqual(schedule.expected_state(self.config, at("2026-12-14T07:59:00")), "stopped")
        self.assertEqual(schedule.expected_state(self.config, at("2026-12-14T19:30:00")), "stopped")

    def test_grace_windows(self):
        self.assertEqual(schedule.expected_state(self.config, at("2026-12-14T08:10:00")), "transition")
        self.assertEqual(schedule.expected_state(self.config, at("2026-12-14T19:05:00")), "transition")

    def test_weekend_stopped(self):
        self.assertEqual(schedule.expected_state(self.config, at("2026-12-12T10:00:00")), "stopped")

    def test_daylight_saving_day_uses_local_time(self):
        # 2027-03-15 is the Monday after the DST change (2027-03-14).
        self.assertEqual(schedule.expected_state(self.config, at("2027-03-15T08:30:00")), "running")

    def test_invalid_configuration_refused(self):
        for key, value in (("SCHEDULE_START_HOUR", "20"), ("SCHEDULE_WEEKDAYS", "MON,XYZ"),
                           ("INSTANCE_IDS", "[]"), ("SCHEDULE_GRACE_MINUTES", "500")):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    schedule.load_config({**ENV, key: value})

    def test_naive_datetime_refused(self):
        with self.assertRaises(ValueError):
            schedule.expected_state(self.config, datetime.datetime(2026, 12, 14, 10))


class ControllerTests(unittest.TestCase):
    def setUp(self):
        FAKE.calls.clear()
        controller.os.environ.update(ENV)

    def record(self, body, age_seconds=10):
        import time
        sent = int((time.time() - age_seconds) * 1000)
        return {"messageId": "m1", "body": json.dumps(body), "attributes": {"SentTimestamp": str(sent)}}

    def test_start_stopped_instance(self):
        FAKE.states = {INSTANCE: "stopped"}
        result = controller.handler({"Records": [self.record({"operation": "start"})]}, None)
        self.assertEqual(result, {"batchItemFailures": []})
        self.assertIn(("start_instances", (INSTANCE,)), FAKE.calls)

    def test_start_is_idempotent(self):
        FAKE.states = {INSTANCE: "running"}
        controller.handler({"Records": [self.record({"operation": "start"})]}, None)
        self.assertNotIn("start_instances", [c[0] for c in FAKE.calls])

    def test_transition_is_retried(self):
        FAKE.states = {INSTANCE: "stopping"}
        result = controller.handler({"Records": [self.record({"operation": "start"})]}, None)
        self.assertEqual(result, {"batchItemFailures": [{"itemIdentifier": "m1"}]})

    def test_stale_command_dropped(self):
        FAKE.states = {INSTANCE: "stopped"}
        result = controller.handler({"Records": [self.record({"operation": "start"}, age_seconds=7200)]}, None)
        self.assertEqual(result, {"batchItemFailures": []})
        self.assertNotIn("start_instances", [c[0] for c in FAKE.calls])
        self.assertIn(("put_metric_data", "StaleCommand"), FAKE.calls)

    def test_message_cannot_name_instances(self):
        FAKE.states = {INSTANCE: "running"}
        controller.handler({"Records": [self.record({"operation": "stop", "instance_ids": ["i-0fffffffffffffff0"]})]}, None)
        self.assertNotIn("stop_instances", [c[0] for c in FAKE.calls])
        self.assertIn(("put_metric_data", "CommandRejected"), FAKE.calls)


class WatchdogTests(unittest.TestCase):
    def test_drift_detection(self):
        self.assertEqual(watchdog.drift("stopped", {INSTANCE: "running"}, {INSTANCE}, (INSTANCE,))[0]["actual"], "running")
        self.assertEqual(watchdog.drift("running", {INSTANCE: "running"}, set(), (INSTANCE,))[0]["actual"], "running+ssm-not-online")
        self.assertEqual(watchdog.drift("running", {INSTANCE: "running"}, {INSTANCE}, (INSTANCE,)), [])
        self.assertEqual(watchdog.drift("stopped", {}, set(), (INSTANCE,))[0]["actual"], "missing")


if __name__ == "__main__":
    unittest.main()
