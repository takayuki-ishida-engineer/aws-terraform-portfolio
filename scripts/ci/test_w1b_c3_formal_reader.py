"""Disposable offline models only. Does not connect the service endpoint or register an identity."""
from copy import deepcopy
from pathlib import Path
import os
import tempfile
import unittest

import w1b_c3_formal_reader as f
from test_w1_c3_registered_reader import fixtures
from test_w1_c3_candidate_reader import NOW, END

class FormalOffline(unittest.TestCase):
    def setUp(self):
        p,b,v,a,g,c=fixtures()
        # Regenerate non-secret *synthetic* subject, never issue a real registration.
        scope={**p["scope"],"project":"drymodel"}
        self.p={k:deepcopy(p[k]) for k in ("generation","decision","not_before","end","principals","excluded",
                                           "graph","contracts","files")}
        self.p.update(scope=scope,retention_id="ARCH-TEST",reader_uid=290,clock_error_ms=0)
        self.p["files"].update({"scripts/ci/w1b_c3_formal_reader.py":"2"*64,"scripts/ci/w1b_r8_projection.py":"3"*64,
                                "scripts/ci/w1_c3_delivery.py":"4"*64})
        a["scope"]=scope;v["producer"]["state"]["scope"]=scope
        payload=v["producer_output"]["selection_reference_candidate"]; payload["scope"]=scope
        for e in f.EDGE:
            row=b["by_edge"][e];env=v["envelopes"][e];ctx=a["contexts"][e]
            row["technology_selection_reference"]=deepcopy(payload)
            env["payload"]=deepcopy(payload);env["payload_sha256"]=f.digest(payload)
            env["deployment_scope"]=env["resource_scope"]=scope;env["state_identity"]["scope"]=scope
            row["selection_receipt_candidate"]["payload_sha256"]=f.digest(payload)
            consumer=v["consumers"][e];consumer["expected_scope"]={"project":scope["project"],"account_id":scope["account_id"]}
            consumer["source"]["state"]["scope"]=scope
            for obj in ctx["state_registry"].values():obj["scope"]=scope
            for key in ("evidence_catalog","approvals"):
                for record in ctx[key].values():
                    record["scope"]=scope;record["subject"]["payload_sha256"]=f.digest(payload)
            anchor=next(iter(ctx["selection_anchors"].values()))
            anchor.update(scope=scope,payload_sha256=f.digest(payload))
            anchor["state_identity"]["scope"]=scope;ctx["selection_anchors"]={f.digest(scope):anchor}
            ctx.pop("context_sha256");ctx["context_sha256"]=f.digest(ctx)
        self.b,self.v,self.a,self.graph,self.contracts=b,v,a,g,c
        self.time=f.utc(NOW);self.rows=[]

    def act(self,op,body=None,uid=None,g=None):
        actual=self.p["principals"][f.ROLE[op]]["uid"] if uid is None else uid
        row,out=f.decide(self.p,self.rows,actual,op,self.p["generation"] if g is None else g,
                         {} if body is None else body,self.graph,self.contracts,self.time,self.v,self.a)
        if row is not None:self.rows.append(row)
        return row,out

    def start(self,through="consume"):
        for op in ("register","observe","authorities","propose","issue","confirm","refresh","consume"):
            self.act(op,self.b if op=="propose" else {})
            if op==through:return

    def observe(self):
        return self.act("reconcile",{"expected_consume":self.act("readback")[1]["committed"]})[0]

    def grant(self,receipt):
        return {"generation":1,"receipt_sha256":f.digest(receipt),"not_before":NOW,"expires_at":END,
                "operation_id":"OP-TEST","roots":{q["source"]["state"]["root"]:{
                     "commit":q["source"]["commit"],"tree":q["source"]["tree"],"local_auto_before_sha256":"7"*64}
                     for q in self.v["consumers"].values()}}

    def test_lifecycle_project_intent_and_retained_history(self):
        self.start();rx=self.observe();grant=self.grant(rx)
        _,(m,scopes,g)=self.act("materialize",grant)
        self.assertEqual(set(m["pairs"]),set(f.EDGE));self.assertEqual(len(scopes),14)
        self.assertEqual(g,grant);self.assertEqual(m["pairs_sha256"],f.digest(m["pairs"]))
        self.assertNotIn("pairs",self.act("readback")[1])
        with self.assertRaises(ValueError):self.act("materialize",grant)
        with self.assertRaises(ValueError):self.act("retire")
        intent=self.rows[-1]
        sums={root:"9"*64 for root in grant["roots"]}
        self.rows.append({"n":len(self.rows)+1,"prev":f.digest(intent),"gen":1,"action":"materialized",
                          "who":intent["who"],"at":NOW,"value":{"after_sha256":sums,"intent":f.digest(intent)},
                          "policy_sha256":f.digest(self.p)})
        observed={e:{"w1_consumer_scope":scopes[e],**m["pairs"][e]} for e in f.EDGE}
        caps={}
        for e in f.EDGE:
            name=self.v["consumers"][e]["source"]["state"]["root"];coord=grant["roots"][name]
            caps[e]={"commit":coord["commit"],"tree":coord["tree"],"local_auto_sha256":sums[name],
                     "values_sha256":f.digest(observed[e])}
        self.act("attest",{"captures":caps,"operation_id":grant["operation_id"],"generation":1,"receipt_sha256":m["receipt_sha256"],
                           "after_sha256":sums,"observed":observed,"approval":"APP-READBACK","not_before":NOW,
                           "expires_at":END,"observed_at":NOW})
        self.act("retire");old=self.rows[-1];self.p.update(generation=2,decision="DEC-NEXT")
        self.act("register");self.assertEqual(self.act("history",g=1)[1]["retired"],f.digest(old))

    def test_unread_generation_and_replay(self):
        self.start()
        with self.assertRaises(ValueError):self.act("consume")
        self.p.update(generation=2,decision="DEC-NEXT")
        with self.assertRaises(ValueError):self.act("register")
        self.assertEqual(len([r for r in self.rows if r["action"]=="consume"]),1)

    def test_revoke_and_uncertain_time_terminate_without_handoff(self):
        self.start();self.time=f.utc(END)
        self.assertEqual(self.observe()["value"]["disposition"],"QUARANTINED")
        with self.assertRaises(ValueError):self.act("retire")
        self.act("revoke",{"reason_id":"TIME-UNCERTAIN"})
        self.assertNotEqual(self.act("retire")[0]["value"]["revoke"],None)

    def test_revoke_prior_to_consume_can_retire_but_not_consume(self):
        self.start("register");self.act("revoke",{"reason_id":"ROLE-REVOKED"})
        self.act("reconcile",{"expected_consume":None});self.act("retire")
        with self.assertRaises(ValueError):self.act("consume")

    def test_w1a_scope_not_a_registered_formal_scope(self):
        self.p["scope"]=deepcopy(f.w.FIXTURE_SCOPE)
        with self.assertRaises(ValueError):self.act("register")

    def test_wrong_role_missing_approval_and_revoked_material(self):
        self.start("refresh")
        with self.assertRaises(ValueError):self.act("consume",uid=self.p["principals"]["issuer"]["uid"])
        del self.a["contexts"]["E106"]["approvals"]
        with self.assertRaises(ValueError):self.act("consume")

    def test_stale_grant_and_unrelated_receipt_do_not_consume_operation(self):
        self.start();rx=self.observe();grant=self.grant(rx);grant["receipt_sha256"]="0"*64
        with self.assertRaises(ValueError):self.act("materialize",grant)
        self.assertFalse(any(x["action"]=="materialize" for x in self.rows))
        self.act("revoke",{"reason_id":"REVOKED-LATER"})
        with self.assertRaises(ValueError):self.act("materialize",self.grant(rx))

    def test_fence_prevents_rollback_below_independent_floor(self):
        self.start("register")
        cfg={k:self.p[k] for k in ("generation","retention_id","scope","decision","not_before")}
        cfg.update(epoch="FENCE-A",min_n=1,min_tip=f.head(self.rows),policy_sha256=f.digest(self.p),
                   clock_ok=True,expires_at=END,devices={"reader":21,"witness":22},independent_review="AUD-TEST")
        f.fence(self.p,self.rows,cfg,self.time)
        with self.assertRaises(ValueError):f.fence(self.p,[],cfg,self.time)
        cfg["clock_ok"]=False
        with self.assertRaises(ValueError):f.fence(self.p,self.rows,cfg,self.time)

    def test_journal_restart_and_partial_publication(self):
        self.start("register")
        with tempfile.TemporaryDirectory() as tmp:
            roots=tuple(Path(tmp)/n for n in ("primary","witness"))
            for q in roots:q.mkdir()
            store=f.Journal(roots,os.geteuid());store.append([],self.rows[0])
            self.assertEqual(f.Journal(roots,os.geteuid()).rows(),self.rows)
            self.act("observe");f.Journal(roots[:1],os.geteuid()).append(self.rows[:1],self.rows[1])
            with self.assertRaisesRegex(ValueError,"partial-commit"):store.rows()

    def test_same_next_slot_cannot_be_written_twice(self):
        self.start("register")
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);j=f.Journal((d,),os.geteuid());j.append([],self.rows[0])
            with self.assertRaises(FileExistsError):j.append([],self.rows[0])


    def test_protected_listener_identity_and_local_peer(self):
        # Synthetic comparison only; do not contact the registered endpoint.
        f.listener_identity(291,291)
        for registered,actual in ((291,0),(291,292),(0,0)):
            with self.assertRaisesRegex(ValueError,"listener-identity"):
                f.listener_identity(registered,actual)
        # Local disposable endpoint confirms connect/listen credential symmetry;
        # not evidence of production registration, rights, deployment or receipt.
        with tempfile.TemporaryDirectory() as td:
            p=str(Path(td)/"local.sock")
            with f.socket.socket(f.socket.AF_UNIX,f.socket.SOCK_STREAM) as listener:
                listener.bind(p);listener.listen(1)
                with f.socket.socket(f.socket.AF_UNIX,f.socket.SOCK_STREAM) as client:
                    client.connect(p)
                    server,_=listener.accept()
                    with server:
                        for endpoint in (client,server):
                            _,uid,_=f.struct.unpack("3i",endpoint.getsockopt(
                                f.socket.SOL_SOCKET,f.socket.SO_PEERCRED,12))
                            self.assertEqual(uid,os.geteuid())
