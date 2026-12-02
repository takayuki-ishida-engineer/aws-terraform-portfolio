"""A4 draft private domain configuration rules."""
import unittest


def review(*, selected, private, internal_db, master, application, endpoint, encrypted, https, existing, restore_same):
    if not selected:
        return None
    if not private or internal_db or not encrypted or not https:
        raise ValueError("domain security")
    if not master or master == application or endpoint != "approved-private":
        raise ValueError("role or endpoint")
    if existing or restore_same:
        raise ValueError("existing domain identity")
    return "iam-fgac"


class Draft(unittest.TestCase):
    def decide(self, **changes):
        return review(**({"selected": True, "private": True, "internal_db": False, "master": "fixture-master",
                          "application": "fixture-app", "endpoint": "approved-private", "encrypted": True,
                          "https": True, "existing": False, "restore_same": False} | changes))

    def test_A4_B05_01(self):
        self.assertIsNone(self.decide(selected=False))
        self.assertEqual(self.decide(), "iam-fgac")

    def test_A4_B05_02(self):
        for change in ({"private": False}, {"internal_db": True}, {"encrypted": False}, {"https": False}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "domain security"):
                self.decide(**change)

    def test_A4_B05_03(self):
        for change in ({"master": None}, {"application": "fixture-master"}, {"endpoint": "unknown"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "role or endpoint"):
                self.decide(**change)

    def test_A4_B05_04(self):
        for change in ({"existing": True}, {"restore_same": True}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "existing domain"):
                self.decide(**change)
