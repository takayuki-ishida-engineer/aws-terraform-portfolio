"""Synthetic OFFLINE arrangements only; no protected CLI or live enrollment."""
from copy import deepcopy
from pathlib import Path
import json
import sqlite3
import unittest

import w1_c3_registered_reader as r
from test_w1_c3_candidate_reader import synthetic, EDGE_IDS, NOW, END


def fixtures():
    top=Path(__file__).resolve().parents[2]
    graph=json.loads((top/"infra/catalog/dependencies.json").read_bytes())["w1_prod_selection"]
    con=json.loads((top/"infra/catalog/interfaces/contracts.json").read_bytes())["w1_prod_selection"]
    batch=synthetic()
    scope=deepcopy(batch["by_edge"]["E093"]["technology_selection_reference"]["scope"])
    roles={role:{"uid":i+101,"person":"person-"+role} for i,role in enumerate(r.ACTORS)}
    policy={"version":1,"generation":1,"decision":"DEC-FIXTURE","not_before":"2030-01-01T00:00:00Z",
            "end":"2030-01-01T00:14:00Z","graph":r.GRAPH_HASH,"contracts":r.CONTRACT_HASH,
            "scope":scope,"principals":roles,"excluded":["author-fixture"],
            "files":{k:"1"*64 for k in r.MANDATORY_FILES}}
    def snap(name,commit,tree):
        path="infra/services/prod/ca-central-1/"+name
        return {"source_root":path,"commit":commit,"tree":tree,"inputs_sha256":r.digest([name,"fixture-inputs"]),
                "state":{"root":name,"backend_kind":"LOCAL","backend_identity":"local:"+path+"/terraform.tfstate",
                         "state_key":"terraform.tfstate","scope":scope,"lineage":"11111111-1111-4111-8111-111111111111","serial":1}}
    prod=snap("technology-selection","1"*40,"2"*40); phys={"producer":prod,"producer_output":{"selection_reference_candidate":deepcopy(batch["by_edge"]["E093"]["technology_selection_reference"])},"consumers":{},"envelopes":{}}
    auth={"scope":scope,"reservation":"RS-FIXTURE","contexts":{},"deadlines":{},
          "input_commitments":{"technology-selection":prod["inputs_sha256"]}}
    for row in graph["edges"]:
        edge=row["edge_id"];root=row["consumer"].split(":")[0]
        c=snap(root,"3"*40,"4"*40)
        phys["consumers"][edge]={"source":c,"expected_scope":{"project":scope["project"],"account_id":scope["account_id"]}}
        auth["input_commitments"][root]=c["inputs_sha256"]
        candidate=batch["by_edge"][edge]
        payload=candidate["technology_selection_reference"]; caps=candidate["observed_caps"]
        # The existing synthetic caps use a generic evidence ref; bind the concrete registered ref.
        ev="EV-FIXTURE-"+edge; ap="AP-FIXTURE-"+edge
        caps["evidence_ends"]={ev:END}
        src={"root":"technology-selection","phase":row["producer"]}; dst={"root":root,"phase":row["consumer"]}
        subject={"interface_id":"selection-ref","producer":src,"consumer":dst,"source_commit":prod["commit"],
                 "payload_sha256":r.digest(payload)}
        env={"schema_version":2,"interface_version":1,"source_tree":prod["tree"],**subject,"deployment_scope":scope,"resource_scope":scope,
             "state_identity":prod["state"],"issued_at":caps["issued_at"],"expires_at":END,"approval_ref":ap,
             "evidence_refs":[ev],"readiness":{"state":"READY","open_gates":[]},"evidence_class":"OFFLINE","payload":payload}
        anchor={"scope":scope,"producer":src,"source_commit":prod["commit"],"source_tree":prod["tree"],
                "payload_sha256":env["payload_sha256"],"state_identity":prod["state"]}
        ctx={"context_id":"TC-FIXTURE-"+edge,"source":"REVIEWED_BASE_CATALOG","retrieved_at":caps["context_retrieved_at"],
             "now":NOW,"evidence_catalog":{ev:{"status":"VERIFIED","class":"OFFLINE","subject":subject,"scope":scope,
                                               "expires_at":END,"sha256":"6"*64}},
             "approvals":{ap:{"status":"APPROVED","scope":scope,"subject":subject,"expires_at":caps["approval_end"]}},
             "gate_status":{"V-01":"CLOSED"},"state_registry":{"technology-selection":prod["state"],root:c["state"]},
             "reviewed_commits":[prod["commit"],c["commit"]],"reviewed_commit_trees":{prod["commit"]:prod["tree"],c["commit"]:c["tree"]},
             "selection_anchors":{r.digest(scope):anchor}}
        ctx["context_sha256"]=r.digest(ctx);phys["envelopes"][edge]=env;auth["contexts"][edge]=ctx
        auth["deadlines"][edge]={k:caps[k] for k in ("issued_at","issuer_end","reader_end","reservation_end")}
    return policy,batch,phys,auth,graph,con


class RegisteredReader(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:",isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON");self.addCleanup(self.db.close)
        for ddl in r.DDL: self.db.execute(ddl)
        self.p,self.batch,self.phys,self.auth,self.graph,self.con=fixtures()
        self.now=NOW

    def act(self,action,body=None,role=None,gen=None):
        policy=self.p
        return r.dispatch(self.db,policy,policy["principals"][role or r.ROLE[action]]["uid"],
                          {"action":action,"generation":policy["generation"] if gen is None else gen,
                           "body":{} if body is None else body},self.graph,self.con,lambda:r.utc(self.now))

    def prepare(self,through="refresh"):
        for op,body in (("register",{}),("observe",self.phys),("authorities",self.auth),("propose",self.batch),
                        ("issue",{}),("confirm",self.phys),("refresh",self.auth)):
            self.act(op,body)
            if op==through: break

    def check_empty(self):
        self.assertEqual(self.db.execute("SELECT count(*) FROM consumed_").fetchone()[0],0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM spent_").fetchone()[0],0)

    def close_fixture(self, witness):
        return self.act("reconcile",{"expected_witness_sha256":None if witness is None else r.digest(witness)})

    def test_full_receipt_offline_only_and_readback_without_republication(self):
        self.prepare(); got=self.act("consume")
        self.assertEqual(set(got["pairs"]),set(EDGE_IDS))
        self.assertEqual(r.public_result(got), {"witness": got["witness"]})
        self.assertNotIn("pairs", r.public_result(got))
        self.assertTrue(all(set(v)=={"technology_selection_reference","selection_receipt_candidate"} for v in got["pairs"].values()))
        self.assertIs(got["witness"]["activation"],False)
        self.assertEqual(got["witness"]["class"],"SYNTHETIC_ONLY")
        rb=self.act("readback"); self.assertNotIn("pairs",rb);self.assertEqual(rb["witness"],got["witness"])
        with self.assertRaises(r.Refused):self.act("consume")
        with self.assertRaises(r.Refused):self.act("retire")
        expected={"expected_witness_sha256":r.digest(got["witness"])}
        with self.assertRaises(r.Refused):self.act("reconcile",expected,role="recipient")
        with self.assertRaises(r.Refused):self.act("reconcile",{"expected_witness_sha256":"0"*64})
        self.p["generation"]=2;self.p["decision"]="DEC-SECOND"
        with self.assertRaisesRegex(r.Refused,"previous-not-retired"):self.act("register")
        self.p["generation"]=1;self.p["decision"]="DEC-FIXTURE"
        check=self.close_fixture(rb["witness"])["reconciled"]
        self.assertEqual(check["diagnostic"],"IN_WINDOW")
        self.assertEqual(check["view"]["spent_count"],14)
        self.assertFalse(check["activation"])
        with self.assertRaises(r.Refused):self.act("retire",role="recipient")
        # The two operations use the same fixture clock second; the readback
        # snapshot, not timestamp tie-breaking, distinguishes their order.
        self.act("revoke",{"reason_id":"AFTER-READBACK"})
        retired=self.act("retire")["retired"]
        self.assertEqual(retired["revoke_order"],"AFTER_READBACK")
        self.assertTrue(retired["revoked"])
        self.assertIsNone(check["observed_revoke_sha256"])
        self.assertEqual(retired["readback_sha256"],r.digest(r.event(self.db,1,"reconcile")))
        self.assertEqual(retired["revoke_sha256"],r.digest(r.event(self.db,1,"revoke")))
        with self.assertRaises(r.Refused):self.act("retire")
        self.p["generation"]=2;self.p["decision"]="DEC-SECOND"
        self.act("register")
        for _ in range(2):
            self.assertEqual(self.act("history",gen=1),{"generation":1,"retired":retired,"activation":False})
        with self.assertRaises(r.Refused):self.act("consume",gen=1)
        with self.assertRaises(r.Refused):self.act("history",role="recipient",gen=1)
        # Each case represents an isolated incomplete or mismatched fixture
        # snapshot; no protected CLI, deployed ledger or real data is used.
        for action,key,value,error in (
                ("retire","readback_sha256","0"*64,"retirement-chain"),
                ("retire","revoked",False,"retirement-chain"),
                ("reconcile","diagnostic","QUARANTINED","readback-diagnostic"),
                ("revoke","reason_id","OTHER-FIXTURE-REASON","retirement-chain")):
            original=r.event(self.db,1,action)["body"]
            different={**original,key:value}
            self.db.execute("UPDATE log_ SET body=? WHERE gen=1 AND action=?",(r.raw(different),action))
            try:
                with self.subTest(action=action,key=key),self.assertRaisesRegex(r.Refused,error):
                    self.act("history",gen=1)
            finally:
                self.db.execute("UPDATE log_ SET body=? WHERE gen=1 AND action=?",(r.raw(original),action))

    def test_unregistered_and_wrong_role_and_generation(self):
        # A missing table or an unexpected schema object must not be silently repaired.
        probe=sqlite3.connect(":memory:",isolation_level=None)
        try:
            with self.assertRaises(r.Refused):r.require_ledger_schema(probe)
            for ddl in r.DDL:probe.execute(ddl)
            r.require_ledger_schema(probe)
            probe.execute("CREATE TABLE fixture_unexpected(id INTEGER)")
            with self.assertRaises(r.Refused):r.require_ledger_schema(probe)
        finally:
            probe.close()
        # This is a zero-input, zero-authority refusal, not a real host test.
        from contextlib import redirect_stderr
        from io import StringIO
        with redirect_stderr(StringIO()) as err:
            self.assertEqual(r.protected_cli(),2)
        self.assertIn("closed",err.getvalue())
        outside=deepcopy(self.p);outside["scope"]["project"]="different-fixture"
        with self.assertRaisesRegex(r.Refused,"fixture-scope-only"):r.policy_check(outside)
        for role,gen in (("recipient",1),("registrar",2)):
            with self.subTest(role=role,gen=gen),self.assertRaises(r.Refused):self.act("register",role=role,gen=gen)
        with self.assertRaises(r.Refused):self.act("consume")

    def test_issuer_cannot_receive_or_self_appoint(self):
        self.prepare()
        with self.assertRaises(r.Refused):self.act("consume",role="issuer")
        self.p["principals"]["recipient"]["person"]=self.p["principals"]["issuer"]["person"]
        with self.assertRaises(r.Refused):self.act("consume")
        self.check_empty()

    def test_omitted_edge_or_extra_receipt_field(self):
        for kind in ("missing","extra"):
            b=deepcopy(self.batch)
            if kind=="missing": del b["by_edge"]["E106"]
            else: b["by_edge"]["E106"]["selection_receipt_candidate"]["extra"]="x"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                r.validate_subject({"physical":self.phys,"authority":self.auth},b,self.graph,self.con,r.utc(NOW))

    def test_cross_scope_tree_state_and_input_mix(self):
        for label in ("scope","tree","serial","inputs","output","envelope-tree"):
            p=deepcopy(self.phys); a=deepcopy(self.auth); row=p["consumers"]["E106"]
            if label=="output":p["producer_output"]["selection_reference_candidate"]=None
            if label=="envelope-tree":p["envelopes"]["E106"]["source_tree"]="8"*40
            if label=="scope":row["expected_scope"]["project"]="other"
            if label=="tree":row["source"]["tree"]="7"*40
            if label=="serial":row["source"]["state"]["serial"]=True
            if label=="inputs":a["input_commitments"]["vault-config"]="8"*64
            with self.subTest(label=label),self.assertRaises(ValueError):
                r.validate_subject({"physical":p,"authority":a},self.batch,self.graph,self.con,r.utc(NOW))

    def test_envelope_approval_and_evidence_bind_subject(self):
        for key in ("approval","evidence","anchor","deadline","state"):
            a=deepcopy(self.auth); c=a["contexts"]["E106"]
            if key=="approval":c["approvals"]["AP-FIXTURE-E106"]["status"]="REVOKED"
            if key=="evidence":c["evidence_catalog"]["EV-FIXTURE-E106"]["subject"]["source_commit"]="8"*40
            if key=="anchor":c["selection_anchors"]={}
            if key=="deadline":a["deadlines"]["E106"]["issuer_end"]="2030-01-01T00:09:59Z"
            if key=="state":del c["state_registry"]["vault-config"]
            c.pop("context_sha256");c["context_sha256"]=r.digest(c)
            with self.subTest(key=key),self.assertRaises(ValueError):
                r.validate_subject({"physical":self.phys,"authority":a},self.batch,self.graph,self.con,r.utc(NOW))

    def test_revoke_is_terminal_and_observable(self):
        self.prepare();self.act("revoke",{"reason_id":"REV-001"})
        with self.assertRaises(r.Refused):self.act("consume")
        self.assertTrue(self.act("readback")["revoked"]);self.check_empty()
        with self.assertRaises(r.Refused):self.act("retire")
        self.assertEqual(self.close_fixture(None)["reconciled"]["diagnostic"],"QUARANTINED")
        closed=self.act("retire")["retired"]
        self.assertTrue(closed["revoked"]);self.assertIsNone(closed["view"]["witness_sha256"])
        self.assertEqual(closed["revoke_order"],"AT_READBACK")
        self.assertEqual(closed["revoke_sha256"],r.event(self.db,1,"reconcile")["body"]["observed_revoke_sha256"])

    def test_requires_both_fresh_observations(self):
        self.prepare("issue")
        with self.assertRaises(r.Refused):self.act("consume")
        altered=deepcopy(self.phys);altered["consumers"]["E106"]["source"]["inputs_sha256"]="a"*64
        with self.assertRaises(r.Refused):self.act("confirm",altered)
        self.act("confirm",self.phys)
        with self.assertRaises(r.Refused):self.act("consume")
        self.check_empty()

    def test_cutoff_equal_not_valid(self):
        self.prepare();self.now=END
        with self.assertRaises(ValueError):self.act("consume")
        self.check_empty()

    def test_unique_approval_across_generation_rolls_back_no_subset(self):
        self.prepare();w=self.act("consume")["witness"];self.close_fixture(w);self.act("retire")
        self.p["generation"]=2;self.p["decision"]="DEC-FIXTURE-2"
        first_batch=r.digest(self.batch)
        self.auth["reservation"]="RS-SECOND"
        # All but one approval are new, and the batch is also valid and different.
        for edge in EDGE_IDS[:-1]:
            env=self.phys["envelopes"][edge]; ctx=self.auth["contexts"][edge]
            old=env["approval_ref"]; new="AP-SECOND-"+edge
            ctx["approvals"][new]=ctx["approvals"].pop(old); env["approval_ref"]=new
            ctx.pop("context_sha256"); ctx["context_sha256"]=r.digest(ctx)
        end="2030-01-01T00:11:00Z"
        self.auth["deadlines"]["E093"]["reader_end"]=end
        self.batch["by_edge"]["E093"]["observed_caps"]["reader_end"]=end
        self.assertNotEqual(first_batch,r.digest(self.batch))
        scope=self.auth["scope"]
        self.assertLess(r.digest([scope,"AP-SECOND-E093"]),r.digest([scope,"AP-FIXTURE-E106"]))
        self.prepare()
        with self.assertRaisesRegex(sqlite3.IntegrityError,r"spent_[.]approval"):self.act("consume")
        self.assertEqual(self.db.execute("SELECT count(*) FROM spent_ WHERE gen=1").fetchone()[0],14)
        self.assertEqual(self.db.execute("SELECT count(*) FROM consumed_ WHERE gen=1").fetchone()[0],1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM consumed_ WHERE gen=2").fetchone()[0],0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM spent_ WHERE gen=2").fetchone()[0],0)

    def test_legacy_graph_and_catalog_remain_separate(self):
        top=Path(__file__).resolve().parents[2]
        ordinary=json.loads((top/"infra/catalog/dependencies.json").read_bytes())["phase_edges"]
        self.assertFalse(set(EDGE_IDS)&{e["edge_id"] for e in ordinary})
        legacy=json.loads((top/"scripts/local-workflow/root_catalog.json").read_bytes())
        self.assertEqual((legacy["version"],len(legacy["roots"])),(1,20))
        graph=deepcopy(self.graph);graph["producer_root"]="infra/services/dev/ca-central-1/technology-selection"
        with self.assertRaises(r.Refused):r.reg_view(graph,self.con)

    def test_locked_database_exposes_no_partial_receipt(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            file=Path(td)/"synthetic.sqlite3"
            a=sqlite3.connect(file,isolation_level=None)
            b=sqlite3.connect(file,isolation_level=None,timeout=0)
            try:
                a.execute("PRAGMA foreign_keys=ON");b.execute("PRAGMA foreign_keys=ON")
                for ddl in r.DDL: a.execute(ddl)
                original=self.db;self.db=a;self.prepare()
                a.execute("BEGIN IMMEDIATE"); self.db=b
                with self.assertRaises(sqlite3.OperationalError):self.act("consume")
                self.check_empty();a.rollback()
                self.assertEqual(len(self.act("consume")["pairs"]),14)
                # A separate connection simulates lost response, not a power-loss test.
                self.db=a
                with self.assertRaises(r.Refused):self.act("consume")
                committed=self.act("readback")["witness"]
                self.now=END
                check=self.close_fixture(committed)["reconciled"]
                self.assertEqual(check["diagnostic"],"QUARANTINED")
                with self.assertRaisesRegex(r.Refused,"requires-revocation"):self.act("retire")
                self.act("revoke",{"reason_id":"LATE-OBSERVATION"})
                self.assertTrue(self.act("retire")["retired"]["revoked"])
                self.assertEqual(a.execute("SELECT count(*) FROM spent_").fetchone()[0],14)
            finally:
                self.db=original;b.close();a.close()

    def test_reject_clock_rollback_and_missing_guard_caps(self):
        self.prepare();self.now="2030-01-01T00:04:59Z"
        with self.assertRaises(r.Refused):self.act("consume")
        self.check_empty()
        self.now=NOW
        b=deepcopy(self.batch);b["by_edge"]["E106"]["observed_caps"].pop("reservation_end")
        with self.assertRaises(ValueError):
            r.validate_subject({"physical":self.phys,"authority":self.auth},b,self.graph,self.con,r.utc(NOW))

    def test_out_of_gen_prior_reg_and_author_alias_rejected(self):
        self.prepare("register")
        self.p["generation"]=2;self.p["decision"]="DEC-2"
        with self.assertRaises(r.Refused):self.act("register")
        self.p["excluded"].append(self.p["principals"]["subject_observer"]["person"])
        with self.assertRaises(r.Refused):self.act("register")
