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
