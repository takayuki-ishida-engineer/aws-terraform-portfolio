"""Synthetic denial examples. Offline stubs do not prove certificate or JWT validity."""
import unittest
from copy import deepcopy
import authorize as a


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(api="apiid", account="000000000000", region="ca-central-1", stage="prod",
                        target="origin.invalid", identifier="urn:service", generation=1)
        self.req = dict(accountId=self.cfg["account"], apiId="apiid", stage="prod", domainName="origin.invalid")
        self.state = dict(pk="origin.invalid", stopped=False, pending=False, slots={}, generation=2,
                          applied=3, received=3, until_epoch=145, signature="stub")
        self.state["slots"] = {"B": dict(ca="ca", serial="2", status="approved", issued_generation=2, until=210)}
        self.state["proof"] = dict(schema="origin-proof-v1", env="prod", target="origin.invalid", seq=3,
                                   generation=2, slots=a.sha(a.canonical(self.state["slots"])), nonce="a"*32,
                                   pulse=100, start=100, until=145, stopped=False)

    def path(self, group, verb, tail="x"):
        path = "/" + group + "/" + tail
        resource = "/" + group + "/{proxy+}"
        return dict(type="REQUEST", httpMethod=verb, path=path, resource=resource,
                    requestContext=dict(self.req, httpMethod=verb, resourcePath=resource),
                    methodArn=f"arn:aws:execute-api:ca-central-1:000000000000:apiid/prod/{verb}{path}")

    def test_user_requires_an_explicit_mode_and_exact_audience(self):
        import sys
        from unittest.mock import Mock, patch

        def segment(value):
            return a.base64.urlsafe_b64encode(a.canonical(value)).rstrip(b"=").decode()

        key = dict(kid="K", kty="RSA", alg="RS256", use="sig")
        header = dict(kid="K", alg="RS256")
        config = dict(self.cfg, issuer="https://issuer.invalid", client_id="app", jwks_until=125, jwks={"keys": [key]})
        scope = "urn:service/read"
        expected = "https://app.invalid"
        claims = dict(iss=config["issuer"], iat=100, exp=120, token_use="access", client_id="app", sub="s", scope=scope)

        def check(mode, attributes, metadata=header, now=110, failure=False):
            body = {**claims, **attributes}
            token = ".".join([segment(metadata), segment(body), "c3R1Yg"])
            jwt = Mock()
            jwt.decode.return_value = body
            if failure:
                jwt.decode.side_effect = ValueError("decoder refused")
            with patch.dict(sys.modules, {"jwt": jwt}):
                result = a.user(token, {**config, **mode}, scope, now)
            jwt.PyJWK.from_dict.assert_called_once_with(key, algorithm="RS256")
            jwt.decode.assert_called_once_with(token, jwt.PyJWK.from_dict.return_value.key,
                                               algorithms=["RS256"], issuer=config["issuer"], audience=mode["aud"],
                                               options={"require": ["iss", "iat", "exp", "token_use", "client_id", "sub", "scope"]})
            self.assertEqual(result, body)

        fixed, unbound = {"aud": expected}, {"aud": None}
        check(fixed, fixed)
        check(unbound, {})
        for mode, body in (({}, {}), (unbound, unbound), (unbound, fixed), (fixed, {}), (fixed, unbound),
                           (fixed, {"aud": "other"}), (fixed, {"aud": [expected]}),
                           ({"aud": ""}, {"aud": ""}), ({"aud": "a b"}, {"aud": "a b"}),
                           ({"aud": [expected]}, {"aud": [expected]}), ({"aud": 1}, {"aud": 1})):
            with self.subTest(mode=mode, body=body), self.assertRaises(ValueError):
                check(mode, body)
        for change in (dict(client_id="other"), dict(token_use="id"), dict(exp=110),
                       dict(iat=111), dict(scope=scope + "more")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(unbound, change)
        for metadata in (dict(header, kid="other"), dict(header, alg="other")):
            with self.assertRaises(ValueError):
                check(fixed, fixed, metadata)
        with self.assertRaises(ValueError):
            check(unbound, {"exp": 130}, now=125)
        with self.assertRaisesRegex(ValueError, "decoder refused"):
            check(unbound, {}, failure=True)

    def test_methods_and_scopes(self):
        expected = {("api", m): "read" for m in ("GET", "HEAD")}
        expected.update({("api", m): "write" for m in ("POST", "PATCH", "PUT", "DELETE")})
        expected.update({("admin", m): "admin" for m in ("GET", "POST", "PATCH", "PUT", "DELETE")})
        self.assertEqual(expected, a.SCOPE)
        for (group, verb), scope in expected.items():
            event = self.path(group, verb)
            self.assertEqual(a.route(event, self.cfg), (event["methodArn"], "urn:service/" + scope))
            width = 513 - len(event["methodArn"])
            self.assertEqual(len(a.route(self.path(group, verb, "x"*width), self.cfg)[0]), 512)
            with self.assertRaises(ValueError):
                a.route(self.path(group, verb, "x"*(width+1)), self.cfg)
            for prop in ("apiId", "domainName", "stage", "accountId"):
                bad = deepcopy(event)
                bad["requestContext"][prop] = "other"
                with self.assertRaises(ValueError):
                    a.route(bad, self.cfg)

    def test_duplicate_or_internal_identity_is_refused(self):
        token = "Bearer x.y.z"
        event = dict(headers={"Authorization": token}, multiValueHeaders={"authorization": [token]})
        self.assertEqual(a.bearer(event), "x.y.z")
        for extra in ("authorization", "X-Authenticated-Subject", "X_AUTHENTICATED_CLIENT", "x-authenticated-scope"):
            with self.assertRaises(ValueError):
                a.bearer(dict(event, headers={**event["headers"], extra: token}))
        with self.assertRaises(ValueError):
            a.bearer(dict(event, multiValueHeaders={"authorization": [token, token]}))

    def test_revoke_one_and_reject_stale_proof(self):
        leaf = ("B", "ca", "2", 240)
        def admit(row, identity=leaf, at=101):
            a.permitted(row, self.cfg, identity, at, lambda *_: None)
        admit(self.state)
        for other in [("A", "ca", "1", 240), ("B", "other", "2", 240), ("B", "ca", "2", 99)]:
            with self.assertRaises((ValueError, KeyError)):
                admit(self.state, other)
        for change in [dict(generation=3), dict(pending=True), dict(stopped=True), dict(received=4),
                       dict(until_epoch=146), dict(slots={}), dict(proof={})]:
            with self.assertRaises((ValueError, KeyError)):
                admit(dict(self.state, **change))
        for at in (99, 145, 160):
            with self.assertRaises(ValueError):
                admit(self.state, at=at)

    def rows(self):
        state = deepcopy(self.state)
        proof = {name: state.pop(name) for name in ("signature", "until_epoch", "proof")}
        return state, dict(proof, pk="proof#origin.invalid")

    def read_pair(self, *records):
        from unittest.mock import Mock
        db = Mock()
        db.transact_get_items.return_value = {"Responses": [{"Item": x} if x is not None else {} for x in records]}
        cfg = dict(self.cfg, table="state")
        row = a.snapshot(db, cfg, lambda item: item)
        db.transact_get_items.assert_called_once_with(TransactItems=[
            {"Get": {"TableName": "state", "Key": {"pk": {"S": key}}}}
            for key in ("origin.invalid", "proof#origin.invalid")])
        db.get_item.assert_not_called()
        return row

    def test_atomic_pair_cannot_override_control(self):
        state, proof = self.rows()
        self.assertEqual(self.read_pair(state, proof), self.state)
        for records in ((state,), (state, None), (None, proof), (proof, state),
                        (dict(state, pk="wrong"), proof), (state, dict(proof, pk="wrong")),
                        (state, dict(proof, until_epoch=True)), (state, dict(proof, stopped=False)),
                        (state, dict(proof, slots={})), (self.state, proof), (self.state, None)):
            with self.assertRaises((KeyError, ValueError)):
                self.read_pair(*records)

    def test_retired_a_stays_denied_and_b_requires_new_proof(self):
        state, old = self.rows()
        a_id, b_id = ("A", "ca", "1", 240), ("B", "ca", "2", 240)
        def decide(control, record, identity):
            a.permitted(self.read_pair(control, record), self.cfg, identity, 112, lambda *_: None)
        decide(state, old, b_id)
        waiting = dict(state, received=4, pending=True)
        applied = dict(waiting, applied=4, pending=False, generation=3)
        fresh = dict(old, until_epoch=155, proof=dict(old["proof"], generation=3, seq=4, start=110, pulse=110, until=155))
        for control, record in ((waiting, old), (applied, None), (applied, old),
                                (dict(applied, stopped=True), fresh), (dict(applied, pending=True), fresh)):
            with self.assertRaises((KeyError, ValueError)):
                decide(control, record, b_id)
        with self.assertRaises((KeyError, ValueError)):
            decide(applied, fresh, a_id)
        decide(applied, fresh, b_id)

    def test_snapshot_failure_never_uses_inline_or_cached_proof(self):
        from unittest.mock import Mock
        db = Mock()
        db.transact_get_items.side_effect = RuntimeError("conflict")
        with self.assertRaises(RuntimeError):
            a.snapshot(db, dict(self.cfg, table="state"), lambda item: item)
        db.transact_get_items.assert_called_once()
        db.get_item.assert_not_called()
