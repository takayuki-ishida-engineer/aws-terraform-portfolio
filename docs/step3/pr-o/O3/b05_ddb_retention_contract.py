"""O3 draft approval and audit item rules."""
import unittest


def append_only(*, operation, key_present, condition, ttl_enabled, valid_until, as_of):
    if operation != "PutItem" or key_present or condition != "attribute_not_exists(PK)":
        raise ValueError("append only")
    if ttl_enabled is not False:
        raise ValueError("no item TTL")
    return as_of < valid_until


class Draft(unittest.TestCase):
    def decide(self, **changes):
        return append_only(**({"operation": "PutItem", "key_present": False,
                               "condition": "attribute_not_exists(PK)", "ttl_enabled": False,
                               "valid_until": 100, "as_of": 99} | changes))

    def test_O3_B05_01(self):
        self.assertTrue(self.decide())

    def test_O3_B05_02(self):
        for change in ({"key_present": True}, {"operation": "UpdateItem"}, {"operation": "DeleteItem"},
                       {"condition": None}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "append only"):
                self.decide(**change)

    def test_O3_B05_03(self):
        with self.assertRaisesRegex(ValueError, "no item TTL"):
            self.decide(ttl_enabled=True)

    def test_O3_B05_04(self):
        self.assertFalse(self.decide(as_of=100))
