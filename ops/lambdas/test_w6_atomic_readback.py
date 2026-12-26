"""Synthetic O4 transaction and PD notification contracts. No clients, URLs or SDK."""
import copy
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from m2a_approval_contract import (
    Approval, Scope, Consumption, ConsumptionExpectation, Refused,
    consume_intent, first_effect,
)
from event_forwarder.forwarder import _prod_delivery_keys


T = datetime(2026, 1, 1, tzinfo=timezone.utc)
BIND = "3" * 64
AUTHOR = "issuer-fixture"
READER = "review-fixture"
WRITER = "dispatcher-fixture"
LEASE = "lease-fixture"
BASE_APPROVAL = Approval(Scope("sample", "prod", "aws", "000000000000", "ca-central-1"),
                         "1"*64, "2"*64, "offline-target", T, 900, "a1", "op1")
BASE_EXPECTED = ConsumptionExpectation("r1", "tx1", LEASE, 4, 2, 6)


class Conflict(Exception):
    pass


class Unknown(Exception):
    pass


def need(condition):
    if not condition:
        raise Refused("fixture contract")


class AtomicPair:
    """Minimal specification model, not a DynamoDB or authorization emulator."""
    def __init__(self):
        self.lock = threading.Lock()
        self.rows, self.ops = {}, {}
        self.approvals, self.registry = {}, {}
        self.uncertain = set()
        self.submissions = 0
        self.seen = {}  # independent synthetic observer, not an AWS timestamp

    def seed(self, approval=BASE_APPROVAL, x=BASE_EXPECTED):
        k = ("OP#" + approval.operation_id, "APPROVAL#" + approval.approval_id)
        need(k not in self.rows)
        self.approvals[k] = approval
        self.registry[k] = (AUTHOR, READER, WRITER, BIND, x)
        self.rows[k] = dict(binding=BIND, state="APPROVED", issued=approval.issued_at,
                            expires=approval.issued_at + timedelta(seconds=approval.ttl_seconds),
                            fence=x.fence, claim_version=x.claim_version,
                            state_version=x.state_version, lease_owner=x.lease_owner,
                            transaction_id=x.transaction_id)
        return k

    def build(self, approval, x, now):
        k = ("OP#" + approval.operation_id, "APPROVAL#" + approval.approval_id)
        need(k in self.registry and self.approvals[k] == approval)
        need(self.registry[k] == (AUTHOR, READER, WRITER, BIND, x))
        return consume_intent(approval, binding=BIND, now=now,
                              receipt_id=x.consumption_id, expected=x)

    def submit(self, req, now, fault="", actor=WRITER):
        # Exact supported language. Never "interpret" unrecognized expressions as true.
        need(actor == WRITER and actor not in (AUTHOR, READER))
        need(fault in ("", "before", "after"))
        need(now.utcoffset() == timedelta(0) and now.microsecond == 0)
        need(set(req) == {"TransactItems"} and len(req["TransactItems"]) == 2)
        ubox, pbox = req["TransactItems"]
        need(set(ubox) == {"Update"} and set(pbox) == {"Put"})
        u, p = ubox["Update"], pbox["Put"]
        need(set(u) == {"TableName","Key","ConditionExpression","UpdateExpression",
                        "ExpressionAttributeNames","ExpressionAttributeValues"})
        need(set(p) == {"TableName","Item","ConditionExpression"})
        need((u["TableName"],p["TableName"]) == ("ops-operations","ops-idempotency"))
        need(u["ConditionExpression"] ==
             "#b = :b AND #s = :a AND #e > :n AND #f = :f AND #c = :c AND #v = :v AND #l = :l AND #t = :t")
        need(u["UpdateExpression"] == "SET #s = :d, #r = :r")
        need(p["ConditionExpression"] == "attribute_not_exists(PK)")
        need(u["ExpressionAttributeNames"] ==
             {"#b":"binding","#s":"state","#e":"expires_at","#r":"receipt","#f":"fence",
              "#c":"claim_version","#v":"state_version","#l":"lease_owner","#t":"transaction_id"})
        uk = u["Key"]
        need(set(uk) == {"PK","SK"} and set(uk["PK"]) == {"S"} and set(uk["SK"]) == {"S"})
        k = (uk["PK"]["S"], uk["SK"]["S"])
        with self.lock:  # one snapshot, private copies; the pair is published in one critical section
            need(k in self.registry and k in self.rows)
            issuer, reader, writer, binding, x = self.registry[k]
            need((issuer,reader,writer) == (AUTHOR,READER,actor) and len({issuer,reader,writer}) == 3)
            need(k[0] not in self.uncertain)
            a = self.approvals[k]
            v = u["ExpressionAttributeValues"]
            expected = {":b":{"S":binding}, ":a":{"S":"APPROVED"}, ":d":{"S":"CONSUMED"},
                        ":n":{"N":str(int(now.timestamp()))}, ":r":{"S":x.consumption_id},
                        ":f":{"N":str(x.fence)}, ":c":{"N":str(x.claim_version)},
                        ":v":{"N":str(x.state_version)}, ":l":{"S":x.lease_owner},
                        ":t":{"S":x.transaction_id}}
            need(v == expected)
            expected_item = {"PK":uk["PK"], "receipt":{"S":x.consumption_id},
                             "binding":{"S":binding}}
            need(p["Item"] == expected_item)
            self.submissions += 1
            if fault == "before":
                self.uncertain.add(k[0])
                raise Unknown()
            row = self.rows[k]
            match = (row["binding"], row["state"], row["fence"], row["claim_version"],
                     row["state_version"], row["lease_owner"], row["transaction_id"])
            need(type(a.ttl_seconds) is int and 1 <= a.ttl_seconds <= 900)
            need(row["issued"] <= now < row["expires"])
            if match != (binding,"APPROVED",x.fence,x.claim_version,x.state_version,
                         x.lease_owner,x.transaction_id) or k[0] in self.ops:
                raise Conflict()
            new_rows, new_ops = dict(self.rows), dict(self.ops)
            new_rows[k] = dict(row, state="CONSUMED", receipt=x.consumption_id)
            new_ops[k[0]] = copy.deepcopy(expected_item)
            self.rows, self.ops = new_rows, new_ops
            self.seen[k] = now
            if fault == "after":
                self.uncertain.add(k[0])
                raise Unknown()

    def read(self, k, actor=READER):
        need(actor == READER and actor not in (WRITER, AUTHOR))
        with self.lock:
            # No unblocking or retry here, even if the pair is still absent.
            need(k in self.registry)
            a, op = copy.deepcopy((self.rows.get(k), self.ops.get(k[0])))
            expected = self.registry[k][4]
            exact = {"PK":{"S":k[0]}, "receipt":{"S":expected.consumption_id},
                     "binding":{"S":self.registry[k][3]}}
            if (a and op == exact and a["state"] == "CONSUMED"
                    and a.get("receipt") == expected.consumption_id
                    and a["binding"] == self.registry[k][3]
                    and (a["transaction_id"],a["lease_owner"],a["fence"],a["claim_version"],a["state_version"])
                    == (expected.transaction_id,expected.lease_owner,expected.fence,
                        expected.claim_version,expected.state_version)):
                return "RECORDED_ONLY"
            return "UNKNOWN"

    def witness(self, k, actor=READER):
        # Immutable pair after consumption, read by the simulated independent observer.
        need(self.read(k,actor) == "RECORDED_ONLY")
        with self.lock:
            row, a = self.rows[k], self.approvals[k]
            return Consumption(row["receipt"],a.approval_id,a.operation_id,self.seen[k],
                               row["fence"],row["claim_version"],row["transaction_id"],
                               a.policy_digest,row["lease_owner"],row["state_version"])


class Incident:
    """Single synthetic resource and authority-registered generation; never sends."""
    def __init__(self):
        self.g = "4"*64
        self.status = None
        self.written = set()

    def event(self, proof, status, transport_id, unknown=False):
        # Input keys only model equality. Registration is fixed outside each message.
        need(type(transport_id) is str and bool(transport_id))
        need(proof == {"scope_sha256":"1"*64, "tenant_sha256":"2"*64,
                       "resource_sha256":"3"*64, "generation_sha256":self.g, "status":status})
        incident, delivery = _prod_delivery_keys(proof,status)
        if self.status in ("UNKNOWN","QUARANTINED"):
            return self.status
        if delivery in self.written:
            return "DUPLICATE"
        if (status,self.status) not in (("open",None),("closed","open")):
            self.status = "QUARANTINED"
            return self.status
        self.written.add(delivery)
        self.status = "UNKNOWN" if unknown else status
        return self.status

    def advance(self, registered_generation, actor):
        need(actor == READER and self.status == "closed" and registered_generation != self.g)
        self.g, self.status = registered_generation, None


class W6AtomicReadbackTests(unittest.TestCase):
    def setUp(self):
        self.db = AtomicPair()
        self.a, self.x = BASE_APPROVAL, BASE_EXPECTED
        self.k = self.db.seed()
        self.req = self.db.build(self.a,self.x,T)

    def test_pair_and_independent_read(self):
        self.db.submit(self.req,T)
        self.assertEqual(self.db.read(self.k), "RECORDED_ONLY")
        # The fake observer witnesses the linearization at T; no asserted AWS timestamp.
        witness = self.db.witness(self.k)
        def check(w):
            return first_effect(approval=self.a,approved_scope=self.a.scope,
                                policy_digest="1"*64,request_digest="2"*64,target="offline-target",
                                latest_consumption_receipt=w,expected_consumption=self.x,now=T)
        self.assertEqual(check(witness),{"eligibility":"DRAFT_ONLY","side_effect":"PROHIBITED"})
        with self.assertRaises(Refused):
            check(replace(witness,state_version=7))
        for wrong in (WRITER,AUTHOR):
            with self.assertRaises(Refused):
                self.db.read(self.k,wrong)
        self.assertEqual(self.db.submissions,1)

    def test_duplicate_retry_no_second_consumption(self):
        self.db.submit(self.req,T)
        with self.assertRaises(Conflict):
            self.db.submit(self.req,T)
        self.assertEqual(len(self.db.ops),1)
        self.assertEqual(self.db.read(self.k),"RECORDED_ONLY")

    def test_other_approval_same_operation_rolls_back(self):
        a2 = replace(self.a,approval_id="a2")
        x2 = replace(self.x,consumption_id="r2",transaction_id="tx2",lease_owner="lease2")
        k2 = self.db.seed(a2,x2)
        q2 = self.db.build(a2,x2,T)
        self.db.submit(self.req,T)
        with self.assertRaises(Conflict):
            self.db.submit(q2,T)
        self.assertEqual(self.db.rows[k2]["state"],"APPROVED")
        self.assertEqual(self.db.read(k2),"UNKNOWN")
        self.assertEqual(self.db.read(self.k),"RECORDED_ONLY")

    def test_concurrent_two_claimants_one_winner(self):
        a2 = replace(self.a,approval_id="a2")
        x2 = replace(self.x,consumption_id="r2",transaction_id="tx2",lease_owner="lease2")
        k2 = self.db.seed(a2,x2)
        q2 = self.db.build(a2,x2,T)
        start = threading.Barrier(2,timeout=5)
        def claim(q):
            start.wait()
            try:
                self.db.submit(q,T)
                return "WON"
            except Conflict:
                return "LOST"
        with ThreadPoolExecutor(max_workers=2) as pool:
            fs = [pool.submit(claim,q) for q in (self.req,q2)]
            self.assertCountEqual([f.result(timeout=8) for f in fs],["WON","LOST"])
        self.assertCountEqual([self.db.rows[k]["state"] for k in (self.k,k2)],["CONSUMED","APPROVED"])
        self.assertCountEqual([self.db.read(k) for k in (self.k,k2)],["RECORDED_ONLY","UNKNOWN"])
        self.assertEqual(len(self.db.ops),1)

    def test_term_boundaries_and_stale_request(self):
        for ttl in (1,900):
            a = replace(self.a,ttl_seconds=ttl)
            d = AtomicPair()
            k = d.seed(a)
            before = T + timedelta(seconds=ttl-1)
            d.submit(d.build(a,self.x,before),before)
            self.assertEqual(d.read(k),"RECORDED_ONLY")
            for bad in (T-timedelta(seconds=1),T+timedelta(seconds=ttl)):
                with self.assertRaises(Refused):
                    d.build(a,self.x,bad)
        for ttl in (0,901,True):
            d = AtomicPair()
            a = replace(self.a,ttl_seconds=ttl)
            d.seed(a)
            with self.assertRaises(Refused):
                d.build(a,self.x,T)
        with self.assertRaises(Refused):
            self.db.submit(self.req,T+timedelta(seconds=900))
        self.assertEqual(self.db.rows[self.k]["state"],"APPROVED")
        self.assertFalse(self.db.ops)

    def test_binding_fence_and_incomplete_pair(self):
        with self.assertRaises(Refused):
            self.db.build(replace(self.a,target="other"),self.x,T)
        with self.assertRaises(Refused):
            self.db.build(self.a,replace(self.x,fence=5),T)
        for patch in ("no_put","wrong_partition","wrong_guard","missing_version"):
            q = copy.deepcopy(self.req)
            u = q["TransactItems"][0]["Update"]
            if patch == "no_put":
                q["TransactItems"].pop()
            elif patch == "wrong_partition":
                q["TransactItems"][1]["Put"]["Item"]["PK"] = {"S":"OP#different"}
            elif patch == "wrong_guard":
                q["TransactItems"][1]["Put"]["ConditionExpression"] = "attribute_exists(PK)"
            else:
                u["ExpressionAttributeValues"].pop(":v")
            with self.subTest(patch=patch), self.assertRaises(Refused):
                self.db.submit(q,T)
        self.assertEqual(self.db.rows[self.k]["state"],"APPROVED")
        self.assertFalse(self.db.ops)

    def test_unknown_before_and_after_commit_read_only(self):
        for phase,answer in (("before","UNKNOWN"),("after","RECORDED_ONLY")):
            with self.subTest(phase=phase):
                d = AtomicPair()
                k = d.seed()
                q = d.build(self.a,self.x,T)
                with self.assertRaises(Unknown):
                    d.submit(q,T,fault=phase)
                for _ in range(2):
                    self.assertEqual(d.read(k),answer)
                with self.assertRaises(Refused):
                    d.submit(q,T)
                self.assertEqual(d.submissions,1)
                self.assertEqual(len(d.ops),int(phase == "after"))

    def test_partial_or_stale_snapshot_never_confirms(self):
        self.db.submit(self.req,T)
        self.db.ops[self.k[0]]["binding"] = {"S":"9"*64}  # deliberately inconsistent fake
        self.assertEqual(self.db.read(self.k),"UNKNOWN")
        del self.db.ops[self.k[0]]
        self.assertEqual(self.db.read(self.k),"UNKNOWN")

    @staticmethod
    def proof(status,g="4"*64):
        return {"scope_sha256":"1"*64,"tenant_sha256":"2"*64,"resource_sha256":"3"*64,
                "generation_sha256":g,"status":status}

    def test_delivery_id_independent_of_transport(self):
        s = Incident()
        self.assertEqual(s.event(self.proof("open"),"open","sqs-1"),"open")
        self.assertEqual(s.event(self.proof("open"),"open","sqs-2"),"DUPLICATE")
        self.assertEqual(s.event(self.proof("closed"),"closed","sqs-3"),"closed")
        self.assertEqual(s.event(self.proof("open"),"open","sqs-4"),"DUPLICATE")
        self.assertEqual(s.status,"closed")
        s.advance("5"*64,READER)
        with self.assertRaises(Refused):
            s.event(self.proof("open"),"open","stale")
        self.assertEqual(s.event(self.proof("open","5"*64),"open","new"),"open")
        self.assertEqual(len(s.written),3)

    def test_closed_first_or_unknown_is_quarantined(self):
        s = Incident()
        self.assertEqual(s.event(self.proof("closed"),"closed","first"),"QUARANTINED")
        self.assertEqual(s.event(self.proof("open"),"open","late"),"QUARANTINED")
        self.assertFalse(s.written)
        s = Incident()
        self.assertEqual(s.event(self.proof("open"),"open","x",unknown=True),"UNKNOWN")
        self.assertEqual(s.event(self.proof("open"),"open","y"),"UNKNOWN")
        self.assertEqual(s.event(self.proof("closed"),"closed","z"),"UNKNOWN")
        self.assertEqual(len(s.written),1)


if __name__ == "__main__":
    unittest.main()
