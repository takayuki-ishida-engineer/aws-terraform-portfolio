"""O6 draft tests for backup writer and key ownership."""
import unittest


def review(*, native, continuous, new, resource, selection, recovery_key, recovery_key_verified):
    if native and continuous or resource == "rds-multi-az-db-cluster" and continuous:
        raise ValueError("PITR writer support")
    if not new or selection != "exact":
        raise ValueError("existing or unknown selection")
    if not recovery_key or not recovery_key_verified:
        raise ValueError("recovery key provenance")
    return "native+periodic" if native else "reviewed-backup"


class Draft(unittest.TestCase):
    def decide(self, **changes):
        return review(**({"native": True, "continuous": False, "new": True, "resource": "rds-instance",
                          "selection": "exact", "recovery_key": "fixture-key", "recovery_key_verified": True} | changes))

    def test_O6_B05_01(self):
        self.assertEqual(self.decide(), "native+periodic")

    def test_O6_B05_02(self):
        with self.assertRaisesRegex(ValueError, "PITR"):
            self.decide(continuous=True)
        with self.assertRaisesRegex(ValueError, "PITR"):
            self.decide(native=False, continuous=True, resource="rds-multi-az-db-cluster")

    def test_O6_B05_03(self):
        for change in ({"new": False}, {"selection": None}, {"selection": "wildcard"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "selection"):
                self.decide(**change)

    def test_O6_B05_04(self):
        for change in ({"recovery_key": None}, {"recovery_key_verified": False}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "key provenance"):
                self.decide(**change)
