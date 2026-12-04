"""S1 draft tests for the bounded KMS design. No AWS client."""
import unittest


def candidate(scope, *, mode, key_type, origin, rotating, deletion_days, actions, state, dependencies):
    if scope != "fixture":
        raise ValueError("scope")
    if (mode, key_type, origin, rotating, deletion_days) != (
            "customer_managed", "SYMMETRIC_DEFAULT", "AWS_KMS", True, 30):
        raise ValueError("unsupported key profile")
    if {"kms:*", "kms:ScheduleKeyDeletion"} & set(actions):
        raise ValueError("retirement permission")
    if state != "Enabled" or dependencies != "verified":
        raise ValueError("key dependency")
    return True


class Draft(unittest.TestCase):
    def decide(self, **changes):
        return candidate(**({"scope": "fixture", "mode": "customer_managed", "key_type": "SYMMETRIC_DEFAULT",
                             "origin": "AWS_KMS", "rotating": True, "deletion_days": 30, "actions": [],
                             "state": "Enabled", "dependencies": "verified"} | changes))

    def test_S1_B05_01(self):
        self.assertTrue(self.decide())

    def test_S1_B05_02(self):
        for values in ({"key_type": "HMAC_256"}, {"origin": "EXTERNAL"}, {"origin": "CUSTOM"},
                       {"rotating": False}, {"deletion_days": 7}, {"mode": "aws_managed"}):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, "unsupported key profile"):
                self.decide(**values)

    def test_S1_B05_03(self):
        for forbidden in ("kms:*", "kms:ScheduleKeyDeletion"):
            with self.subTest(action=forbidden), self.assertRaisesRegex(ValueError, "retirement permission"):
                self.decide(actions=[forbidden])

    def test_S1_B05_04(self):
        for values in ({"state": "PendingDeletion"}, {"state": "Disabled"}, {"dependencies": None}):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, "key dependency"):
                self.decide(**values)
