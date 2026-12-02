"""O5 draft disabled Scheduler and standalone target contract."""
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


SCHEDULES = ("cron(0 8 ? * MON-FRI *)", "cron(0 19 ? * MON-FRI *)")


def review(schedules, zone, state, owner, repository):
    if (schedules, zone, state) != (SCHEDULES, "America/Toronto", "DISABLED"):
        raise ValueError("disabled local-time schedule")
    if (owner, repository) != ("standalone-ec2", "reviewed"):
        raise ValueError("patch target")
    return True


def review_asg_capacity(*, current, scheduled, writers, target_id, policy_target):
    """Check disjoint writers and explicit unchanged values for one disabled fixture."""
    fields = {"min", "desired", "max"}
    if (not isinstance(target_id, str) or not target_id or target_id != policy_target
            or not all(isinstance(record, dict) and set(record) == fields
                       for record in (current, scheduled, writers))):
        raise ValueError("asg capacity scope")
    if any(type(n) is not int or n < 0 for n in current.values()) or not current["min"] <= current["desired"] <= current["max"]:
        raise ValueError("asg current bounds")
    if any(owner not in ("baseline", "schedule", "scaling-policy") for owner in writers.values()):
        raise ValueError("asg capacity owner")
    for field, value in scheduled.items():
        if type(value) is not int or value < -1:
            raise ValueError("asg schedule sentinel")
        if value != -1 and writers[field] != "schedule":
            raise ValueError("asg competing capacity writer")
    result = {field: current[field] if scheduled[field] == -1 else scheduled[field] for field in current}
    if not result["min"] <= result["desired"] <= result["max"]:
        raise ValueError("asg scheduled bounds")
    if current["desired"] > 0 and result["desired"] == 0:
        raise ValueError("asg zero capacity")
    return {"capacity": result, "state": "DISABLED"}


class Draft(unittest.TestCase):
    def test_O5_B05_01(self):
        self.assertTrue(review(SCHEDULES, "America/Toronto", "DISABLED", "standalone-ec2", "reviewed"))

    def test_O5_B05_02(self):
        for schedule, zone, state in ((SCHEDULES, "UTC", "DISABLED"), (SCHEDULES, "America/Toronto", "ENABLED"),
                                      (("rate(1 day)",), "America/Toronto", "DISABLED"),
                                      (("cron(0 8 ? * SAT *)",), "America/Toronto", "DISABLED")):
            with self.subTest(schedule=schedule, zone=zone, state=state), self.assertRaises(ValueError):
                review(schedule, zone, state, "standalone-ec2", "reviewed")

    def test_O5_B05_03(self):
        zone = ZoneInfo("America/Toronto")
        observed = [datetime(2026, month, 5, hour, tzinfo=zone).astimezone(timezone.utc).hour
                    for month in (1, 7) for hour in (8, 19)]
        self.assertEqual(observed, [13, 0, 12, 23])

    def test_O5_B05_04(self):
        for owner, repo in (("MNG", "reviewed"), ("Karpenter", "reviewed"), ("ASG", "reviewed"),
                            ("standalone-ec2", "unknown"), (None, "reviewed")):
            with self.subTest(owner=owner, repo=repo), self.assertRaisesRegex(ValueError, "patch target"):
                review(SCHEDULES, "America/Toronto", "DISABLED", owner, repo)


    def test_OP_14_SC_03_AUD38_rejects_zero_and_competing_writers(self):
        baseline = dict(current={"min": 1, "desired": 2, "max": 4},
                        scheduled={"min": -1, "desired": -1, "max": 3},
                        writers={"min": "baseline", "desired": "scaling-policy", "max": "schedule"},
                        target_id="fixture-dev-asg", policy_target="fixture-dev-asg")
        self.assertEqual(review_asg_capacity(**baseline), {"capacity": {"min": 1, "desired": 2, "max": 3},
                                                          "state": "DISABLED"})
        for change, reason in (
            ({"scheduled": {"min": -1, "desired": 1, "max": 3}}, "competing capacity writer"),
            ({"scheduled": {"min": -1, "desired": -1, "max": -2}}, "schedule sentinel"),
            ({"scheduled": {"min": -1, "desired": -1, "max": 1}}, "scheduled bounds"),
            ({"policy_target": "different-asg"}, "capacity scope"),
            ({"current": {"min": 0, "desired": 2, "max": 4},
              "scheduled": {"min": -1, "desired": 0, "max": 3},
              "writers": baseline["writers"] | {"desired": "schedule"}}, "zero capacity"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                review_asg_capacity(**(baseline | change))
