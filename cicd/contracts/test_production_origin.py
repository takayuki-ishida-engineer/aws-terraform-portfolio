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

    def test_explicit_audience_mode_bound_to_bundle(self):
        import base64
        import hashlib
        import io
        import json
        import zipfile

        scope = dict(environment="prod", account_id="000000000000", region="ca-central-1", project="fixture")
        edge = dict(scope=scope, module='module.waf_protection["api"]', arn="acl", blocked=True)
        materials = {"A": b"first", "B": b"second"}
        pins = {lane: origin.digest(data) for lane, data in materials.items()}
        keys = {lane: dict(arn="key-" + lane, der=base64.b64encode(data).decode()) for lane, data in materials.items()}
        identity = dict(target="origin.invalid", api="offline", generation=1, client_id="fixture",
                        issuer="https://cognito-idp.ca-central-1.amazonaws.com/fixture", identifier="urn:app",
                        key_fingerprints=pins)
        cfg = dict(identity, table="fixture-prod-ddb-origin-state", account=scope["account_id"], region=scope["region"],
                   stage="prod", keys=keys, cas={pins["A"]: keys["A"]["der"]}, jwks_until=13, jwks={"keys": ["fixture"]})
        receipt = b"synthetic receipt"
        evidence = dict(decision="21b", issued=10, expiry=14, edge=edge, stage_association=None,
                        bundle_version="fixture", target=identity["target"], key_arns={k: v["arn"] for k, v in keys.items()},
                        duplicate_headers_rejected=True, downstream_context_enforced=True, no_test_invoke=True,
                        exact_routes=True, waf_ref="acl", regional_acl="acl")

        def bind(extra):
            data = json.dumps({**cfg, **extra}, sort_keys=True).encode()
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w") as archive:
                archive.writestr("auth-config.json", data)
            bundle = stream.getvalue()
            request = dict(identity, edge=edge, stage_association=None, bundle_version="fixture", create_domain=False,
                           approval_sha256=origin.digest(receipt), config_sha256=origin.digest(data),
                           table_arn="arn:aws:dynamodb:ca-central-1:000000000000:table/" + cfg["table"],
                           bundle_key="origin-admission/" + origin.digest(bundle) + ".zip",
                           bundle_sha256_base64=base64.b64encode(hashlib.sha256(bundle).digest()).decode())
            return origin.check_binding(request, data, bundle, receipt, lambda payload, proof: evidence, 11)

        self.assertNotEqual(bind({"aud": None}), bind({"aud": "https://app.invalid"}))
        for extra in ({}, {"aud": ""}, {"aud": "a b"}, {"aud": []}, {"aud": False}, {"aud": 1}):
            with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, "origin_binding_refused"):
                bind(extra)

    def test_no_signed_receipt_no_authorization(self):
        with self.assertRaises(ValueError):
            origin.check_binding({"approval_sha256": "0"*64}, b"{}", b"", b"untrusted", None, 1)
        with self.assertRaises(ValueError):
            origin.unique([("issuer", "a"), ("issuer", "b")])
