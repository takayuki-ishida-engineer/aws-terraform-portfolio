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
