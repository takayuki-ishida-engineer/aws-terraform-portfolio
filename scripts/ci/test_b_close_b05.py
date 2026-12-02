from datetime import datetime, timezone
from hashlib import sha256
import json
import unittest

from draft_interface_binding import B05_PROFILES, BindingError, bind_effective_b05, digest


class EffectiveB05(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,2,12,0,tzinfo=timezone.utc)
        self.scope={"project":"fixture","account_id":"000000000000","environment":"dev","region":"ca-central-1","partition":"aws"}
        self.inputs={"key_ref":"arn:aws:kms:ca-central-1:000000000000:key/11111111-1111-1111-1111-111111111111",
                     "administrator":"arn:aws:iam::000000000000:role/fixture-dev-kms"}
        self.review={"schema":"b05-operator-readback-v1","decision":"OD-FIXTURE","fu":"S1","scope":self.scope,
                     "status":"VERIFIED_OFFLINE","issued_at":"2026-12-02T11:55:00Z","expires_at":"2026-12-02T12:15:00Z",
                     "design_sha256":digest(B05_PROFILES["S1"][0]),"operator_inputs_sha256":digest(self.inputs),
                     "unresolved":[]}
        self.raw=json.dumps(self.review).encode()
        self.pin=sha256(self.raw).hexdigest()
        self.observed={"fu":"S1","scope":self.scope,"review_sha256":self.pin,"effective_design":B05_PROFILES["S1"][0],
              "effective_inputs":self.inputs,"resource_identities":self.inputs,"existing_mutation":False,"unresolved":[],
              "issued_at":"2026-12-02T11:57:00Z","expires_at":"2026-12-02T12:10:00Z"}

    def bind(self, observed, *, inputs=None, expected=None):
        raw=json.dumps(observed).encode()
        return bind_effective_b05("S1",self.scope,self.inputs if inputs is None else inputs,
                                  review_bytes=self.raw,review_sha256=self.pin,now=self.now,
                                  observation_bytes=raw,observation_sha256=expected or sha256(raw).hexdigest())

    def test_B05_independent_readback_and_separate_operator_values(self):
        result=self.bind(self.observed)
        self.assertEqual((result["status"],result["activation"]),("EFFECTIVE_OFFLINE","BLOCKED"))
        self.assertFalse(set(result["design"]) & set(result["operator_inputs"]))
        base = "arn:aws:"
        account = "ca-central-1:000000000000:"
        iam = base+"iam::000000000000:role/"
        key = self.inputs["key_ref"]
        profiles = {
            "C4":{"target":base+"elasticloadbalancing:"+account+"loadbalancer/net/fixture/1111111111111111",
                  "origin_host":"origin.fixture.invalid"},
            "O3":{"table":base+"dynamodb:"+account+"table/fixture-dev-approval","key_ref":key},
            "O5":{"instance":base+"ec2:"+account+"instance/i-11111111111111111","role":iam+"fixture-dev-ssm"},
            "O6":{"source":base+"rds:"+account+"db:fixture-dev","recovery_key":key,"retention_days":30},
            "A4":{"master":iam+"fixture-dev-admin","application":iam+"fixture-dev-app",
                  "vpc_endpoint":base+"ec2:"+account+"vpc-endpoint/vpce-11111111111111111","key_ref":key},
        }
        self.assertEqual(set(profiles)|{"S1"},set(B05_PROFILES))
        for fu, inputs in profiles.items():
            with self.subTest(fu=fu):
                design, shape = B05_PROFILES[fu]
                review = json.dumps(self.review|{"fu":fu,"design_sha256":digest(design),
                                                "operator_inputs_sha256":digest(inputs)}).encode()
                pin=sha256(review).hexdigest()
                readback=json.dumps(self.observed|{"fu":fu,"review_sha256":pin,"effective_design":design,
                    "effective_inputs":inputs,"resource_identities":{key:inputs[key] for key,(service,_) in shape.items()
                                                                    if service}}).encode()
                effective=bind_effective_b05(fu,self.scope,inputs,review_bytes=review,review_sha256=pin,
                                            observation_bytes=readback,observation_sha256=sha256(readback).hexdigest(),
                                            now=self.now)
                self.assertEqual((effective["status"],effective["activation"]),("EFFECTIVE_OFFLINE","BLOCKED"))
                self.assertFalse(set(effective["design"]) & set(effective["operator_inputs"]))

    def test_B05_reject_scope_resource_or_mutation_and_unresolved(self):
        for changes,reason in (({"existing_mutation":True},"effective-binding"),
                               ({"resource_identities":{}},"effective-binding"),
                               ({"scope":self.scope|{"account_id":"000000000123"}},"effective-binding"),
                               ({"unresolved":["readback pending"]},"observation-open")):
            with self.subTest(reason=reason), self.assertRaisesRegex(BindingError,reason):
                self.bind(self.observed|changes)
        with self.assertRaisesRegex(BindingError,"observation-digest"):
            self.bind(self.observed,expected="0"*64)
