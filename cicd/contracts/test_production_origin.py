import unittest
import production_origin as origin


class OriginTests(unittest.TestCase):
    def test_a_normal_api_update_preserves_the_emergency_block(self):
        blocked = dict(priority=0, action="block", field="uri_path", op="GE", size=0, transformation="NONE")
        before = dict(stage="s", acl="a", rules=[blocked], generation=5, blocked=True,
                      association="a", association_writer="api", rules_writer="edge")
        self.assertTrue(origin.validate_change(before, before.copy(), "api"))
        for edits in (dict(acl="b", association="b"), dict(association=None), dict(blocked=False),
                      dict(association_writer="edge"), dict(rules=[]), dict(generation=4), dict(rules_writer="api")):
            with self.assertRaises(ValueError):
                origin.validate_change(before, dict(before, **edits), "api")
        active = dict(before, blocked=False, rules=[], generation=4)
        self.assertTrue(origin.validate_change(active, before, "edge"))
        for left, right, actor in [(active, before, "api"), (before, active, "edge"),
                                   (before, dict(before, generation=4), "edge"),
                                   (active, dict(before, generation=4), "edge"),
                                   (active, dict(before, rules=[]), "edge")]:
            with self.assertRaises(ValueError):
                origin.validate_change(left, right, actor)

    def test_no_signed_receipt_no_authorization(self):
        with self.assertRaises(ValueError):
            origin.check_binding({"approval_sha256": "0"*64}, b"{}", b"", b"untrusted", None, 1)
        with self.assertRaises(ValueError):
            origin.unique([("issuer", "a"), ("issuer", "b")])
