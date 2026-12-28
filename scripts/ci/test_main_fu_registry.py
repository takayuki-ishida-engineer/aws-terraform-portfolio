"""Exact main registry draft and readback boundaries."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from integration_catalog import CatalogError
from main_fu_registry import (ANCHOR, DIRECTORIES, FUS, INVENTORY, STEP, active_registry, all_paths, as_selection, candidate_delta,
                              digest, draft_inventory, execute_registry, main_pull, path, prepare_offline_workspace)

ROOT = Path(__file__).resolve().parents[2]
HEAD = "a" * 40
TREE = "b" * 40
NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


class Tree:
    def __init__(self, files, alternatives=None):
        self.fileset = set(files)
        self.alternatives = alternatives or {}

    def read(self, path):
        if path in self.alternatives:
            return self.alternatives[path]
        return (ROOT / path).read_text(encoding="utf-8")


def p1_fixture():
    """Generate complete synthetic proposals while P2 files are absent."""
    heads, rows, rules = {}, {}, []
    test_paths = {"S8": "docs/step3/pr-s/S8/test_draft_qualification.py"}
    for fu in sorted(FUS):
        root = "fixture-" + fu.lower()
        name = test_paths.get(fu, "fixtures/" + fu + ".py")
        tests = "class Fixture:\n    def test_one(self):\n        pass\n"
        revision = "a" * 40
        row = {"writer": "PR-" + fu[0], "roots": [root], "annex_tests": ["FIXTURE"],
               "witnesses": ["FIXTURE"], "gates": ["B-05"], "edge_ids": [],
               "test_ids": [fu + "/catalog-contract", name + "::Fixture.test_one"],
               "test_sources": {name: digest(tests)}, "historic": False, "source_revision": revision}
        rows[fu] = row
        heads[name] = tests
        schedule = [{"zone":"America/Toronto", "start":"cron(0 8 ? * MON-FRI *)",
                     "stop":"cron(0 19 ? * MON-FRI *)", "state":"DISABLED"}] if fu == "O5" else []
        shared = dict(fu=fu, status="DRAFT_UNREGISTERED", authorizes_execution=False)
        documents = {
            "verification": shared | {"schema":"main-fu-verification-v1", "source_revision":revision,
                "roots":[root], "checks":{STEP:row["test_ids"]}, "annex_test_ids":row["annex_tests"],
                "witness_ids":row["witnesses"], "gate_dependencies":row["gates"]},
            "expected-counts": {"schema":"main-fu-counts-v1", "fu":fu, "source_revision":revision,
                "suites":{"fu_"+fu.lower()+"_draft":{"checks":2}}},
            "feature-flags": shared | {"schema":"main-fu-feature-flags-v1",
                "effective_activation":"BLOCKED_PENDING_APPLICABLE_GATES", "operator_contracts":{root:{}},
                "flag_definitions":{}},
            "routes":shared | {"schema":"main-fu-routes-v1", "effective_route":"BLOCKED_PENDING_EFFECTIVE_BINDINGS",
                "edge_contracts":[], "unknown_edges":[]},
            "schedulers":shared | {"schema":"main-fu-schedulers-v1", "activation":"DISABLED",
                "schedule":schedule, "remaining":[]},
            "alerts":shared | {"schema":"main-fu-alerts-v1", "activation":"BLOCKED_PENDING_SIGNAL_AND_TARGET_CONTRACT",
                "signal_edges":[], "notification_targets":[]},
        }
        for kind, document in documents.items():
            name = path(kind, fu)
            heads[name] = json.dumps(document)
            rules.append({"path":name, "owner":row["writer"], "fu":fu, "match":"EXACT",
                          "allow_delete":False, "write_mode":"EXCLUSIVE"})
    heads[INVENTORY] = json.dumps({"schema":"main-fu-draft-inventory-v1", "rows":rows})
    heads["infra/catalog/dependencies.json"] = '{"phase_edges":[]}'
    heads["infra/catalog/ownership.json"] = json.dumps({"writer_catalog":{"rules":rules}})
    return heads


def writer_fixture():
    """Isolated epochs and independent receipt inputs. No registration authority."""
    import main_fu_registry as registry
    from integration_evidence import requalification_scope_sha256

    record = {
        "id": "W0-G3-20-REG-1", "generation": 1, "parent_generation": 0, "protected_base": "a" * 40,
        "issuer": "/root/registrar", "mandate_sha256": registry.WRITER_MANDATE,
        "basis": "W0-G3-20 sections 1, 6, 9, 12 / independent G2 readback",
        "candidate_diff_sha256": "61476bf67268cd791a69f123321da32f6c4efe59fb1739d036cc2b674976e2c6",
        "issued_at": "2026-12-21T01:00:00Z", "expires_at": "2026-12-21T04:00:00Z",
        "control": registry.RECOVERY_CONTRACT, "safety_controls": registry.safety_delta(),
        "edits": {p: {"old": ["100644", "blob", old], "new": ["100644", "blob", new]}
                  for p, (old, new) in registry.WRITER_PAIRS.items()}}
    catalog = registry.WRITER_CATALOG
    old, new = registry.WRITER_PAIRS[catalog]
    a = {registry.WRITER_STATE: {"schema": "prod-writer-transition-v1", "active_epoch": 0,
                                "pending": None, "consumed": []},
         "core": {key: {} for key in ("dispositions", "closure_zip_sha256", "finding_index_sha256", "m1_m2_zip_sha256")}}
    a["core"]["closure"] = {"decision": "OD-A", "delta_blobs": {catalog: old},
                            "inventory": {"repository_paths": [catalog + "=" + old]},
                            "security_record": {"checked_at": "2026-12-21T00:00:00Z", "limits": [],
                                                "valid_until": "2026-12-22T23:19:22Z", "readback": {}}}

    def qualify(doc, stage, parent, hour):
        scope = doc["core"]["closure"]
        scope["decision"] = "OD-GOV-SEC-20261221-G320" + stage
        risk = scope["security_record"]
        risk["checked_at"] = f"2026-12-21T0{hour}:00:00Z"
        risk["limits"].append(scope["decision"] + registry.WRITER_LIMIT)
        risk["requalification"] = {"protected_base": parent, "decision": scope["decision"],
                                   "scope_sha256": requalification_scope_sha256(scope, parent)}

    b = json.loads(json.dumps(a))
    b[registry.WRITER_STATE]["pending"] = record
    qualify(b, "B", "a" * 40, 1)
    c = json.loads(json.dumps(b))
    c[registry.WRITER_STATE].update(active_epoch=1, pending=None, consumed=[
        {"registration": json.loads(json.dumps(record)), "registration_commit": "b" * 40}])
    c["core"]["closure"]["delta_blobs"][catalog] = new
    c["core"]["closure"]["inventory"]["repository_paths"] = [catalog + "=" + new]
    scope = c["core"]["closure"]
    workflow = registry.REHEARSAL
    scope["delta_blobs"][workflow] = registry.SAFETY_PAIRS[workflow][1]
    scope["inventory"]["repository_paths"].insert(0, workflow + "=" + registry.SAFETY_PAIRS[workflow][1])
    qualify(c, "C", "b" * 40, 2)
    control = [(registry.RECOVERY_CONTRACT, ("100644", "blob", "1" * 40), ("100644", "blob", "2" * 40))]
    delta = control + [(name, tuple(row["old"]), tuple(row["new"])) for name, row in record["edits"].items()]
    delta.extend((name, tuple(row["old"]), tuple(row["new"])) for name, row in registry.safety_delta().items())
    return a, b, c, control, delta, datetime.fromisoformat("2026-12-21T03:00:00Z")


class MainRegistry(unittest.TestCase):
    def test_wr2_exact_epoch_and_atomic_scope(self):
        import main_fu_registry as m
        from integration_evidence import requalification_scope_sha256
        old = {"schema":"prod-writer-transition-v1","active_epoch":1,"pending":None,
               "consumed":[{"registration":{"id":"W0-G3-20-REG-1"},"registration_commit":"1"*40}]}
        role = {"schema":"w1-writer-policy-v1","origin":m.WR2_ORIGIN,"registration_id":"W1-WR2-REG-2",
                "generation":2,"parent_generation":1,"author":"test-author","registrar":"test-issuer",
                "acceptor":"test-acceptor","reviewer":"test-reviewer","mandate_sha256":"9"*64,
                "scope_static_sha256":{},"edits":m.wr2_pins()}
        mid, pend = "a"*40,"b"*40
        clock = [f"2030-01-01T0{n}:00:00Z" for n in range(7)]
        states = [json.loads(json.dumps(old)) for _ in range(4)]
        src = {name: ("100644","blob","5"*40) for name in m.WR2_CONTROL}
        target = {name: ("100644","blob","6"*40) for name in m.WR2_CONTROL}
        control = [(name,src[name],target[name]) for name in sorted(src)]
        extras = [(p, ("100644","blob",a), ("100644","blob",b)) for p,(a,b) in m.WR2_COMPANIONS.items()]
        control += extras
        cedit = [x for x in control if x[0] == m.RECOVERY_CONTRACT]
        atom = cedit+[(p,tuple(v["old"]),tuple(v["new"])) for p,v in m.wr2_pins().items()]
        context = {"core":{k:{} for k in ("closure_zip_sha256","finding_index_sha256","m1_m2_zip_sha256","dispositions")}}
        prior_risk = {"limits":[],"checked_at":clock[0],"valid_until":clock[6],"readback":{}}
        docs = []
        for i,s in enumerate(("ORIGIN","CTRL","REG","ACCEPT")):
            d = json.loads(json.dumps(context))
            blobs = ({p:v[2] for p,v in target.items() if p != m.RECOVERY_CONTRACT} if i else {})
            blobs[m.WRITER_CATALOG] = m.WR2_PAIRS[m.WRITER_CATALOG][int(i==3)]
            scope = {"decision":"OD-W1-WR2-"+s,"delta_blobs":blobs,
                     "inventory":{"repository_paths":sorted(p+"="+v for p,v in blobs.items())}}
            if i:
                role["scope_static_sha256"][s] = m.digest(m.canonical(scope))
            risk = json.loads(json.dumps(prior_risk))
            if i:
                risk["checked_at"] = clock[i]
                risk["limits"].append(scope["decision"]+m.WR2_LIMIT)
            scope["security_record"] = risk
            if i:
                parent = (m.WR2_ORIGIN,mid,pend)[i-1]
                risk["requalification"]={"protected_base":parent,"decision":scope["decision"],
                                         "scope_sha256":requalification_scope_sha256(scope,parent)}
            prior_risk = risk
            d["core"]["closure"]=scope
            d[m.WRITER_STATE]=states[i]
            docs.append(d)
        rec = m.wr2_record(role,mid,clock[2],clock[5])
        states[2]["pending"]=rec
        states[3].update(active_epoch=2,consumed=old["consumed"]+[{"registration":rec,"registration_commit":pend}])
        for d in docs[1:]:
            d[m.WR2_POLICY]=json.loads(json.dumps(role))
        now=m.wr2_utc(clock[4])
        for bad in (control[:-1],control[:-2]+control[-1:],control+extras[:1],control+[(extras[0][0]+".other",*extras[0][1:])],
                    control[:-1]+[(extras[-1][0],extras[-1][1],("100644","blob","0"*40))]):
            with self.assertRaises(m.CatalogError):
                m.wr2_edge(docs[0],docs[1],m.WR2_ORIGIN,bad,now,old,None,None)
        self.assertEqual(m.wr2_edge(docs[0],docs[1],m.WR2_ORIGIN,control,now,old,None,None),"CTRL")
        self.assertEqual(m.wr2_edge(docs[1],docs[2],mid,cedit,now,old,None,mid),"REG")
        self.assertEqual(m.wr2_edge(docs[2],docs[3],pend,atom,now,old,pend,mid),"ACCEPT")
        for bad in (atom[:-1],atom+[atom[-1]],atom+[("extra",src[m.RECOVERY_CONTRACT],target[m.RECOVERY_CONTRACT])],
                    atom[:-1]+[(atom[-1][0],atom[-1][1],("100755","blob",atom[-1][2][2]))]):
            with self.assertRaises(CatalogError):
                m.wr2_edge(docs[2],docs[3],pend,bad,now,old,pend,mid)
        with self.assertRaises(CatalogError):
            m.wr2_edge(docs[3],docs[2],pend,cedit,now,old,pend,mid)
        with self.assertRaises(CatalogError):
            m.wr2_edge(docs[2],docs[3],pend,atom,m.wr2_utc(clock[5]),old,pend,mid)
        for change in ("actor","parent","history","scope","unrelated","decision"):
            copy = json.loads(json.dumps(docs[2]))
            if change=="actor": copy[m.WRITER_STATE]["pending"]["issuer"]="test-acceptor"
            if change=="parent": copy[m.WRITER_STATE]["pending"]["protected_base"]=pend
            if change=="history": copy[m.WRITER_STATE]["consumed"]=[]
            if change=="scope": copy[m.WRITER_STATE]["pending"]["edits"].pop(m.WRITER_TEST)
            if change=="unrelated": copy["unrelated"]=True
            if change=="decision": copy["core"]["closure"]["decision"]="OD-OTHER"
            with self.assertRaises(CatalogError):
                m.wr2_edge(docs[1],copy,mid,cedit,now,old,None,mid)
        for change in ("duplicate_actor","wildcard","boolean","extra_policy","new_path","digest"):
            copy = json.loads(json.dumps(role))
            if change=="duplicate_actor": copy["reviewer"]=copy["author"].upper()
            if change=="wildcard": copy["registrar"]="*"
            if change=="boolean": copy["parent_generation"]=True
            if change=="extra_policy": copy["grant_all"]=True
            if change=="new_path": copy["edits"]["sibling"]=copy["edits"][m.WRITER_TEST]
            if change=="digest": copy["scope_static_sha256"]["REG"]="0"*64
            with self.assertRaises(CatalogError):
                m.wr2_policy(copy)

        # Detached synthetic times and IDs; no repository/host operations.
        from copy import deepcopy
        def recovery_doc(before, stage, ticket, stamp):
            out = deepcopy(before)
            d = "OD-W1-WR2-"+stage+"-"+m.digest(m.canonical(ticket)).upper()
            s = out["core"]["closure"]
            s["decision"] = d
            r = s["security_record"]
            r["checked_at"] = stamp
            r["valid_until"] = "2030-01-02T00:00:00Z"
            r["limits"].append(d+m.WR2_LIMIT)
            r["requalification"] = {"protected_base":ticket["parent"],"decision":d,
                                    "scope_sha256":requalification_scope_sha256(s,ticket["parent"])}
            return out
        terminal = "c"*40
        def cancel_doc(source, control_id, reg_id, stamp):
            parent = reg_id or control_id
            ticket = {"schema":"w1-writer-retirement-v1","reason":"EXPIRED_UNCONSUMED" if reg_id else "WITHDRAW_UNISSUED",
                      "parent":parent,"control_commit":control_id,"registration_commit":reg_id,
                      "registration":source[m.WRITER_STATE]["pending"],"policy":source[m.WR2_POLICY],
                      "withdrawal_mandate_sha256":"8"*64}
            out = recovery_doc(source, "CANCEL", ticket, stamp)
            out[m.WR2_ARCHIVE] = source.get(m.WR2_ARCHIVE,[])+[ticket]
            out[m.WRITER_STATE]["pending"] = None
            return out
        # The synthetic normal REG projection differs from CTRL only by Decision.
        # A recovery edge must reject any unreviewed closure delta instead.
        def recover(s,t,p,ts,reg_id,ctrl_id,closed):
            return m.wr2_edge(s,t,p,cedit,m.wr2_utc(ts),old,reg_id,ctrl_id,closed)
        unissued = cancel_doc(docs[1], mid, None, clock[3])
        self.assertEqual(recover(docs[1],unissued,mid,clock[3],None,mid,None),"CANCEL")
        retired = cancel_doc(docs[2], mid, pend, clock[5])
        self.assertEqual(recover(docs[2],retired,pend,clock[5],pend,mid,None),"CANCEL")
        self.assertEqual(retired[m.WRITER_STATE],old)
        self.assertEqual(retired[m.WR2_ARCHIVE][0]["registration"],rec)
        def rearm_doc(before,new_mandate,parent=terminal):
            proposed = dict(role,mandate_sha256=new_mandate)
            ticket = {"schema":"w1-writer-rearm-v1","parent":parent,
                      "retirement_sha256":m.digest(m.canonical(before[m.WR2_ARCHIVE][-1])),"policy":proposed}
            out = recovery_doc(before,"REARM",ticket,clock[6])
            out[m.WR2_POLICY] = proposed
            return out
        rearmed=rearm_doc(retired,"7"*64)
        self.assertEqual(recover(retired,rearmed,terminal,clock[6],None,None,terminal),"REARM")
        for prohibited in ("old_mandate","wrong_parent","early","extra_edit","archive_change","active_epoch",
                           "later_parent","replay"):
            with self.subTest(prohibited=prohibited), self.assertRaises(CatalogError):
                if prohibited=="old_mandate":
                    recover(retired,rearm_doc(retired,role["mandate_sha256"]),terminal,clock[6],None,None,terminal)
                elif prohibited=="wrong_parent":
                    recover(docs[2],retired,terminal,clock[5],pend,mid,None)
                elif prohibited=="early":
                    recover(docs[2],cancel_doc(docs[2],mid,pend,clock[4]),pend,clock[4],pend,mid,None)
                elif prohibited=="extra_edit":
                    m.wr2_edge(docs[2],retired,pend,atom,m.wr2_utc(clock[5]),old,pend,mid)
                elif prohibited=="later_parent":
                    recover(retired,rearm_doc(retired,"7"*64,"f"*40),"f"*40,clock[6],None,None,terminal)
                elif prohibited=="archive_change":
                    changed=deepcopy(retired); changed[m.WR2_ARCHIVE][0]["registration"]=None
                    recover(docs[2],changed,pend,clock[5],pend,mid,None)
                elif prohibited=="active_epoch":
                    changed=deepcopy(retired); changed[m.WRITER_STATE]["active_epoch"]=2
                    recover(docs[2],changed,pend,clock[5],pend,mid,None)
                else:
                    recover(retired,docs[3],pend,clock[5],None,None,terminal)
        # Follow the new control using a new actual parent/mandate in the fixture.
        c2, r2 = "d"*40, "e"*40
        tm = {h:f"2030-01-01T{h:02d}:00:00Z" for h in (7,8,9,10,11,12)}
        rnew=m.wr2_record(rearmed[m.WR2_POLICY],c2,tm[7],tm[10])
        def normal_after(source,klass,parent,at):
            out=deepcopy(source); template=docs[2 if klass=="REG" else 3]["core"]["closure"]
            sc={k:deepcopy(v) for k,v in template.items() if k!="security_record"}
            rs=deepcopy(source["core"]["closure"]["security_record"])
            rs.update(checked_at=at,valid_until=tm[12])
            rs["limits"].append(sc["decision"]+m.WR2_LIMIT)
            sc["security_record"]=rs
            rs["requalification"]={"decision":sc["decision"],"protected_base":parent,
                                   "scope_sha256":requalification_scope_sha256(sc,parent)}
            out["core"]["closure"]=sc
            return out
        rr=normal_after(rearmed,"REG",c2,tm[7]);rr[m.WRITER_STATE]["pending"]=rnew
        self.assertEqual(recover(rearmed,rr,c2,tm[8],None,c2,None),"REG")
        done=normal_after(rr,"ACCEPT",r2,tm[8])
        done[m.WRITER_STATE].update(active_epoch=2,pending=None,consumed=deepcopy(old["consumed"])+[
            {"registration":rnew,"registration_commit":r2}])
        self.assertEqual(m.wr2_edge(rr,done,r2,atom,m.wr2_utc(tm[9]),old,r2,c2),"ACCEPT")
        self.assertEqual(done[m.WR2_ARCHIVE],retired[m.WR2_ARCHIVE])
        with self.assertRaises(CatalogError):
            bad=deepcopy(rr); bad[m.WRITER_STATE]["pending"]=rec
            recover(rearmed,bad,c2,tm[8],None,c2,None)
        with self.assertRaises(CatalogError):
            recover(retired,rearmed,terminal,clock[6],None,None,None)

    def test_writer_registration_boundary_and_authority(self):
        from main_fu_registry import WRITER_STATE, writer_registration
        a, b, c, control, delta, now = writer_fixture()
        record = b[WRITER_STATE]["pending"]
        start = datetime.fromisoformat(record["issued_at"])
        self.assertEqual(writer_registration(record, HEAD, start), start)
        for stamp in ("2026-12-21T00:59:59Z", record["expires_at"], "2026-12-21T04:00:01Z"):
            with self.subTest(stamp=stamp), self.assertRaises(CatalogError):
                writer_registration(record, HEAD, datetime.fromisoformat(stamp))
        for key, value in (("parent_generation", False), ("parent_generation", 1), ("generation", 2),
                           ("generation", True), ("issuer", "/root"), ("mandate_sha256", "0" * 64),
                           ("protected_base", TREE), ("edits", {}), ("issued_at", "2026-12-99T00:00:00Z"),
                           ("expires_at", "2027-01-01T00:00:00Z"), ("extra", True)):
            with self.subTest(key=key, value=value), self.assertRaises(CatalogError):
                writer_registration(dict(record, **{key: value}), HEAD, now)

    def test_writer_atomic_delta(self):
        from main_fu_registry import writer_edge
        a, b, c, control, delta, now = writer_fixture()
        for bad in (delta[:1], delta[1:], delta[:-1], delta[:2] + delta[1:2] + delta[3:],
                    delta[:1] + delta[3:], delta[:3], delta[:3] + delta[4:] + delta[-1:],
                    delta + [("third", *delta[1][1:])]):
            with self.subTest(bad=bad), self.assertRaises(CatalogError):
                writer_edge(b, c, TREE, bad, now)
        for index in range(1, len(delta)):
            for side in (1, 2):
                for bad in (None, ("100755", *delta[index][side][1:]), ("100644", "blob", "0" * 40)):
                    broken = [list(entry) for entry in delta]
                    broken[index][side] = bad
                    with self.subTest(index=index, side=side, bad=bad), self.assertRaises(CatalogError):
                        writer_edge(b, c, TREE, broken, now)

    def test_writer_replay_and_tampering(self):
        from main_fu_registry import WRITER_STATE, writer_edge
        a, b, c, control, delta, now = writer_fixture()
        for before, after, edits in ((a, c, delta), (b, b, control), (c, c, delta), (c, b, control)):
            with self.assertRaises(CatalogError):
                writer_edge(before, after, TREE, edits, now)
        for target in ("double", "changed", "reset", "wrong_parent"):
            damaged = json.loads(json.dumps(c))
            state = damaged[WRITER_STATE]
            if target == "double":
                state["consumed"] *= 2
            if target == "changed":
                state["consumed"][0]["registration"]["issuer"] = "/root"
            if target == "reset":
                state["active_epoch"] = 0
            if target == "wrong_parent":
                state["consumed"][0]["registration_commit"] = HEAD
            with self.subTest(target=target), self.assertRaises(CatalogError):
                writer_edge(b, damaged, TREE, delta, now)

    def test_writer_protected_history(self):
        import os
        import main_fu_registry as registry
        from impact import Tree as GitTree
        from integration_evidence import requalification_scope_sha256
        from draft_large_change import local_tree

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args, data=None, hour=0):
                stamp = f"2026-12-21T0{hour}:00:00Z"
                return subprocess.check_output(
                    ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args],
                    cwd=root, input=data, text=True,
                    env=dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)).strip()

            def tree(doc, files):
                for name, text in {**files, registry.RECOVERY_CONTRACT: json.dumps(doc)}.items():
                    dest = root / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_text(text)
                git("add", ".")
                return git("write-tree")

            def read(base, head=None):
                head = head or base
                registry.writer_history(root, initial, GitTree(base, cwd=root), GitTree(head, cwd=root),
                                        original, local_tree(root, base), local_tree(root, head))

            def bind(doc, parent):
                scope = doc["core"]["closure"]
                scope["security_record"]["requalification"] = {
                    "decision": scope["decision"], "protected_base": parent,
                    "scope_sha256": requalification_scope_sha256(scope, parent)}

            git("init", "-q")
            pairs = {p: tuple(git("hash-object", "-w", "--stdin", data=p + v) for v in ("0", "1"))
                     for p in registry.WRITER_PATHS}
            safety = {p: tuple(git("hash-object", "-w", "--stdin", data=p + v) for v in ("0", "1"))
                      for p in registry.SAFETY_PAIRS}
            with patch.object(registry, "WRITER_PAIRS", pairs), patch.object(registry, "SAFETY_PAIRS", safety):
                a, b, c, _, _, _ = writer_fixture()
                sources = registry.WRITER_CONTROL - {registry.RECOVERY_CONTRACT}
                old = {p: p + "0" for p in pairs | safety}
                initial = git("commit-tree", tree({}, old | dict.fromkeys(sources, "old")), "-m", "legacy")
                original = local_tree(root, initial)
                prior = json.loads(json.dumps(a))
                prior["core"]["closure"]["security_record"]["checked_at"] = "2026-12-20T23:00:00Z"
                origin = git("commit-tree", tree(prior, {}), "-p", initial, "-m", "inactive")
                for doc in (a, b, c):
                    doc["core"]["closure"]["delta_blobs"].update(dict.fromkeys(
                        sources, git("hash-object", "--stdin", data="new")))
                a["core"]["closure"]["decision"] = "OD-GOV-SEC-20261221-G320A"
                bind(a, origin)
                adopted = git("commit-tree", tree(a, dict.fromkeys(sources, "new")), "-p", origin, "-m", "A")
                read(adopted)
                record = b[registry.WRITER_STATE]["pending"]
                record["protected_base"] = adopted
                bind(b, adopted)
                proposal = tree(b, {})
                receipt = "Writer-Registration-SHA256: " + registry.digest(registry.canonical(record))
                with patch.object(registry, "WRITER_ORIGIN", origin):
                    for message in ("missing", receipt + "\nWriter-Registration-SHA256: wrong"):
                        bad = git("commit-tree", proposal, "-p", adopted, "-m", message, hour=1)
                        with self.assertRaisesRegex(CatalogError, "issuer_receipt"):
                            read(bad)
                    reg = git("commit-tree", proposal, "-p", adopted, "-m", receipt, hour=1)
                    read(reg)
                    ordinary = git("commit-tree", tree(b, {"other": "ok"}), "-p", reg, "-m", "ordinary", hour=2)
                    read(reg, ordinary)
                    read(ordinary)
                    new = {p: p + "1" for p in pairs}
                    unauthorized = git("commit-tree", tree(b, new), "-p", ordinary, "-m", "2M", hour=2)
                    with self.assertRaisesRegex(CatalogError, "epoch_identity"):
                        read(ordinary, unauthorized)
                    with self.assertRaisesRegex(CatalogError, "unregistered_history"):
                        read(unauthorized)
                    new.update({p: p + "1" for p in safety})
                    for parent in (ordinary, reg):
                        if parent == reg:
                            (root / "other").unlink()
                        c[registry.WRITER_STATE]["consumed"] = [
                            {"registration": record, "registration_commit": parent}]
                        bind(c, parent)
                        accept = git("commit-tree", tree(c, new), "-p", parent, "-m", "C", hour=3)
                        if parent == ordinary:
                            with self.assertRaisesRegex(CatalogError, "registration_parent"):
                                read(accept)
                        else:
                            read(accept)
                            reset = git("commit-tree", proposal, "-p", accept, "-m", "reset", hour=5)
                            with self.assertRaisesRegex(CatalogError, "history_reset"):
                                read(reset)


    @classmethod
    def setUpClass(cls):
        present = {name for name in all_paths() if (ROOT / name).is_file()}
        # P1 does not own the P2 fragments. A partial inventory is never a
        # substitute for the full proposal or the isolated P1 test fixture.
        if present and present != all_paths():
            raise ValueError("incomplete actual FU proposal")
        cls.actual = bool(present)
        if cls.actual:
            inventory = json.loads((ROOT / INVENTORY).read_bytes())
            cls.files = all_paths() | {INVENTORY, "infra/catalog/dependencies.json", "infra/catalog/ownership.json",
                                      "scripts/ci/integration_contract.json"}
            cls.files.update(p for r in inventory["rows"].values() for p in r["test_sources"])
            cls.head = Tree(cls.files)
        else:
            fixture = p1_fixture()
            cls.files = set(fixture)
            cls.head = Tree(cls.files, fixture)
        cls.draft = draft_inventory(cls.head.read, cls.files)
        cls.anchor = dict(schema="main-fu-registry-v1", delta_sha256="d"*64, decision="OD-TEST", version=1,
                          expires_at="2026-12-03T00:00:00Z", inventory_sha256=digest(cls.head.read(INVENTORY)),
                          authorized_rows={fu: {"status":"CLOSED_FOR_SCOPE", "gates":row["gates"],
                                                "fragment_sha256":{k:digest(cls.head.read(path(k,fu))) for k in DIRECTORIES}}
                                           for fu,row in cls.draft.items()})

    def verify(self, base, head=None, **delta):
        options = dict(base_ref="main", event_head=HEAD, tested_tree=TREE, now=NOW)
        if head is None:
            head = (Tree(self.files | {ANCHOR}, self.head.alternatives | {ANCHOR:base.read(ANCHOR)})
                    if ANCHOR in base.fileset else self.head)
        with patch("main_fu_registry.candidate_delta", return_value="d"*64 if options["tested_tree"] ==
                   (options | delta)["tested_tree"] else "c"*64):
            return active_registry(base, head, **(options | delta))

    def test_full_draft_and_legacy_catalog_projection(self):
        self.assertEqual(len(self.draft),27)
        self.assertEqual(len(all_paths()),162)
        self.assertEqual({k for k,v in self.draft.items() if v["historic"]},
                         {"A6", "C1", "O2", "S2"} if self.actual else set())
        self.assertEqual(sum(len(x["test_ids"]) for x in self.draft.values()), 283 if self.actual else 54)
        self.assertTrue(all(as_selection(self.draft)["path_steps"][p] == [STEP] for p in all_paths()))

    def test_unregistered_or_non_main_never_uses_proposal_anchor(self):
        proposal = Tree(self.files | {ANCHOR}, {ANCHOR:json.dumps(self.anchor)})
        with self.assertRaisesRegex(CatalogError, "main_fu_not_registered"):
            self.verify(Tree([]), proposal)
        with self.assertRaisesRegex(CatalogError, "main_fu_not_registered"):
            self.verify(proposal, base_ref="integration/step3-v4")

    def test_writer_catalog_bootstrap_isolated_and_closure_pinned(self):
        from main_fu_registry import require_two_writer_edits
        old = ("100644", "blob", "a" * 40)
        new = ("100644", "blob", "b" * 40)
        paths = ("infra/catalog/ownership.json", "infra/modules/context/tests/test_int00_contracts.py")
        registered = {p: {"old": old, "new": new} for p in paths}
        edits = [(p, old, new) for p in paths]
        require_two_writer_edits(edits, registered)
        for bad in (edits[:1], edits + edits[:1], edits[:1] * 2,
                    [edits[0], ("other", old, new)]):
            with self.assertRaises(CatalogError):
                require_two_writer_edits(bad, registered)
        for bad in (None, old, ("100755", "blob", new[2]), ("100644", "tree", new[2]),
                    ("100644", "blob", "c" * 40)):
            with self.assertRaises(CatalogError):
                require_two_writer_edits([edits[0], (paths[1], old, bad)], registered)
        with self.assertRaises(CatalogError):
            require_two_writer_edits(edits, {})
        from integration_catalog import CONTRACT_PATH, writer_catalog_bootstrap
        from main_fu_registry import LARGE_FULL_ANCHOR, WRITER_CATALOG

        base = Tree([CONTRACT_PATH], {CONTRACT_PATH: "{}"})
        base.rev = "c" * 40
        declarations = {"core": {"closure": {"delta_blobs": {WRITER_CATALOG: "d" * 40}}}}
        files = {CONTRACT_PATH: json.dumps(declarations),
                 WRITER_CATALOG: json.dumps({"writer_catalog": {"rules": [{}] * 431}})}
        candidate = Tree(files, files)
        with (patch("integration_evidence.require_current_requalification") as review,
              patch("integration_evidence.repository_closure") as closure):
            self.assertTrue(writer_catalog_bootstrap(ROOT, base, candidate, set(files)))
            review.assert_called_once_with({}, declarations, protected_base=base.rev)
            closure.assert_called_once_with(ROOT, declarations, current_base=base.rev)
        for extra in ({ANCHOR}, {LARGE_FULL_ANCHOR}, {"infra/modules/vpc/main.tf"}):
            with self.subTest(extra=extra), self.assertRaisesRegex(CatalogError, "bootstrap_scope"):
                writer_catalog_bootstrap(ROOT, base, Tree(set(files) | extra, files), set(files) | extra)
        with self.assertRaisesRegex(CatalogError, "bootstrap_closure_pin"):
            writer_catalog_bootstrap(ROOT, base, candidate, {WRITER_CATALOG})
        from integration_catalog import BOOTSTRAP_WRITER_PINS
        name = "scripts/local-workflow/test_local_workflow.py"
        _, old, new, mode = BOOTSTRAP_WRITER_PINS[name]
        candidate = Tree(set(files) | {name}, files)
        candidate.rev = "e" * 40
        declarations["core"]["closure"]["delta_blobs"][name] = new
        files[CONTRACT_PATH] = json.dumps(declarations)
        with (patch("integration_evidence.require_current_requalification"),
              patch("integration_evidence.repository_closure"),
              patch("integration_evidence.git_tree",
                    side_effect=[{name: (mode, "blob", old)}, {name: (mode, "blob", "f" * 40)}]),
              self.assertRaisesRegex(CatalogError, "bootstrap_writer_pin")):
            writer_catalog_bootstrap(ROOT, base, candidate, set(files) | {name})

    def test_protected_anchor_binds_all_fu_bytes_expiry_and_tested_tree(self):
        def base(record):
            ownership = "infra/catalog/ownership.json"
            return Tree([ANCHOR, ownership], {ANCHOR: json.dumps(record), ownership: self.head.read(ownership)})
        self.assertEqual(self.verify(base(self.anchor)),self.draft)
        with self.assertRaisesRegex(CatalogError,"main_fu_anchor_mutated"):
            self.verify(base(self.anchor),self.head)
        with self.assertRaisesRegex(CatalogError,"main_fu_delta_pin"):
            self.verify(base(self.anchor),tested_tree="f"*40)
        with self.assertRaisesRegex(CatalogError,"main_fu_anchor_expired"):
            self.verify(base(self.anchor | {"expires_at":NOW.isoformat()}))
        incomplete = dict(self.anchor["authorized_rows"])
        incomplete.pop("A6")
        with self.assertRaisesRegex(CatalogError,"main_fu_anchor_inventory"):
            self.verify(base(self.anchor | {"authorized_rows":incomplete}))
        wrong = dict(self.anchor["authorized_rows"])
        wrong["S1"] = wrong["S1"] | {"gates":[]}
        with self.assertRaisesRegex(CatalogError,"main_fu_qualified_row_identity"):
            self.verify(base(self.anchor | {"authorized_rows":wrong}))

        fragment = path("verification", "S1")
        rows = {fu: row | {"status": "AUTHORIZED_FOR_FULL_CI"}
                for fu, row in self.anchor["authorized_rows"].items()}
        source = self.anchor | {"schema": "main-fu-source-full-v1", "authorized_rows": rows,
                                "exact_writers": {fragment: "PR-S"}}
        with patch("main_fu_registry.candidate_entries",
                   return_value=[[fragment, None, ["100644", "blob", "d" * 40]]]):
            self.assertEqual(self.verify(base(source)), self.draft)
            for changed, error in (
                ({"authorized_rows": self.anchor["authorized_rows"]}, "qualified_row_identity"),
                ({"exact_writers": {}}, "source_writer_inventory"),
                ({"exact_writers": {fragment: "PR-A"}}, "source_writer_mismatch"),
                ({"exact_writers": {fragment: "RT-01"}}, "source_writer_mismatch"),
            ):
                with self.subTest(error=error), self.assertRaisesRegex(CatalogError, error):
                    self.verify(base(source | changed))
            with self.assertRaisesRegex(CatalogError, "catalog_required"):
                self.verify(Tree([ANCHOR], {ANCHOR: json.dumps(source)}))
            with self.assertRaisesRegex(CatalogError, "catalog_changed"):
                authority = base(source)
                authority.alternatives["infra/catalog/ownership.json"] = "{}"
                self.verify(authority)
        from main_fu_registry import exclusive_writer
        directory = {"path": "ops", "match": "DIRECTORY", "write_mode": "EXCLUSIVE", "owner": "PR-O"}
        pattern = {"path": r"^ops/certificate_.+\.py$", "match": "PATTERN", "write_mode": "EXCLUSIVE", "owner": "PR-S"}
        protected = {"path": "ops/certificate_protected.py", "match": "EXACT",
                     "write_mode": "PROTECTED_NO_WRITE", "owner": "PR-O"}
        self.assertEqual(exclusive_writer([directory, pattern], "ops/certificate_worker.py"), "PR-S")
        with self.assertRaisesRegex(CatalogError, "not_exclusive"):
            exclusive_writer([directory, pattern, protected], protected["path"])
        with self.assertRaisesRegex(CatalogError, "not_exclusive"):
            exclusive_writer([directory, pattern, pattern], "ops/certificate_worker.py")
        with self.assertRaisesRegex(CatalogError, "not_exclusive"):
            exclusive_writer([directory | {"write_mode": "PROTECTED_NO_WRITE"}, pattern],
                             "ops/certificate_worker.py")


    def test_missing_forged_misbound_fragments_and_test_sources_refused(self):
        changed_count = json.loads(self.head.read(path("expected-counts", "S1")))
        changed_count["suites"]["fu_s1_draft"]["checks"] = 1
        changed_history = self.head.read(path("verification", "C1")) + " "
        if not self.actual:
            changed_history = json.dumps(json.loads(changed_history) | {"status":"REGISTERED"})
        for files, overrides, reason in (
            (self.files-{path("alerts","S2")}, {}, "fragment_inventory"),
            (self.files, {path("verification","C1"):changed_history},
             "historical_bytes" if self.actual else "test_and_counts_binding"),
            (self.files, {path("schedulers","O5"):self.head.read(path("schedulers","O5")).replace('"DISABLED"','"ACTIVE"')},
             "operational_boundary"),
            (self.files, {path("expected-counts","S1"):json.dumps(changed_count)}, "test_and_counts_binding"),
            (self.files, {"docs/step3/pr-s/S8/test_draft_qualification.py":"# drift\n"}, "test_source"),
        ):
            candidate = Tree(files, self.head.alternatives | overrides)
            with self.subTest(reason=reason), self.assertRaisesRegex(CatalogError,reason):
                draft_inventory(candidate.read,candidate.fileset)

    def test_selectable_regular_main_pr_context_only(self):
        owner = {"full_name":"takayuki-ishida-engineer/aws-terraform-portfolio"}
        pull = {"base":{"ref":"main","repo":owner,"sha":TREE},"head":{"sha":HEAD,"repo":owner}}
        with TemporaryDirectory() as tmp:
            event_file=Path(tmp)/"event.json"
            event_file.write_text(json.dumps({"pull_request":pull}))
            with patch.dict("os.environ",{"GITHUB_EVENT_NAME":"pull_request","GITHUB_EVENT_PATH":str(event_file)}):
                self.assertTrue(main_pull(TREE,HEAD))
                with self.assertRaisesRegex(CatalogError,"main_fu_event_binding"):
                    main_pull(TREE,"f"*40)
                pull["base"]["ref"]="integration/step3-v4"
                event_file.write_text(json.dumps({"pull_request":pull}))
                self.assertFalse(main_pull(TREE,HEAD))

    def test_static_map_dispatches_only_with_main_merge_parent_anchor(self):
        import impact
        from unittest.mock import Mock
        with TemporaryDirectory() as tmp:
            event_file=Path(tmp)/"event.json"
            event_file.write_text(json.dumps({"pull_request":{"base":{"ref":"main"},"head":{"sha":HEAD}}}))
            with (patch.dict("os.environ",{"GITHUB_EVENT_NAME":"pull_request","GITHUB_EVENT_PATH":str(event_file)}),
                  patch("impact.merge_changes",return_value=(HEAD,"c"*40)),
                  patch("main_fu_registry.main_pull",return_value=True),
                  patch("main_fu_registry.permanent_registry",return_value=None),
                  patch("impact.Tree",side_effect=lambda rev=None: Mock(fileset={ANCHOR} if rev == HEAD else set())),
                  patch("impact.git",return_value=TREE+"\n"),
                  patch("impact.Analysis") as analysis):
                impact.repository_analysis()
                self.assertEqual(analysis.call_args.kwargs,{"main_proposal":(HEAD,TREE)})
            with patch.dict("os.environ",{"GITHUB_EVENT_NAME":"pull_request_target"}):
                self.assertFalse(main_pull(TREE,HEAD))

    def test_registered_runner_emits_exact_suite_and_rejects_skip(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            name="fixture.py"
            text="import unittest\nclass Draft(unittest.TestCase):\n    def test_case(self):\n        pass\n"
            row={"S1":{"test_ids":["S1/catalog-contract",name+"::Draft.test_case"],"test_sources":{name:digest(text)}}}
            (root/name).write_text(text)
            self.assertEqual(execute_registry(root,row),{"fu_s1_draft":{"checks":2}})
            skipped=text.replace("pass","self.skipTest('fixture')")
            (root/name).write_text(skipped)
            with self.assertRaisesRegex(CatalogError,"main_fu_checkout_test_bytes"):
                execute_registry(root,row)
            row["S1"]["test_sources"][name]=digest(skipped)
            with self.assertRaisesRegex(CatalogError,"main_fu_python_outcome"):
                execute_registry(root,row)

    def test_inventory_refuses_a_dropped_case_even_with_agreeing_fragment_and_counts(self):
        inventory = json.loads(self.head.read(INVENTORY))
        fu = "O4"
        row = inventory["rows"][fu]
        row["test_ids"].pop()
        verification = json.loads(self.head.read(path("verification", fu)))
        verification["checks"][STEP] = row["test_ids"]
        counts = json.loads(self.head.read(path("expected-counts", fu)))
        counts["suites"]["fu_o4_draft"]["checks"] = len(row["test_ids"])
        mutant = Tree(self.files, self.head.alternatives | {INVENTORY: json.dumps(inventory),
                                   path("verification", fu): json.dumps(verification),
                                   path("expected-counts", fu): json.dumps(counts)})
        with self.assertRaisesRegex(CatalogError, "main_fu_source_test_inventory"):
            draft_inventory(mutant.read, mutant.fileset)

    def test_offline_workspace_refuses_an_unpinned_lock_or_export_filtered_tree(self):
        from main_fu_registry import AWS_LOCK_SOURCE
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            source.mkdir()
            stage = Path(tmp) / "stage"

            def git(*args):
                subprocess.run(["git", "-C", str(source), "-c", "user.name=Fixture",
                                "-c", "user.email=fixture@example.invalid", *args],
                               check=True, capture_output=True)

            git("init", "--quiet")
            lock = source / AWS_LOCK_SOURCE
            lock.parent.mkdir(parents=True)
            lock.write_text("unpinned content")
            extra = source / "infra/fixture.txt"
            extra.write_text("tracked")
            git("add", ".")
            git("commit", "-qm", "unapproved lock")
            with self.assertRaisesRegex(CatalogError, "main_fu_offline_lock_pin"):
                prepare_offline_workspace(source, stage)
            (source / ".gitattributes").write_text("infra/fixture.txt export-ignore\n")
            git("add", ".gitattributes")
            git("commit", "-qm", "archive omits an input")
            with self.assertRaisesRegex(CatalogError, "main_fu_mock_workspace_inventory"):
                prepare_offline_workspace(source, stage)

    def test_delta_has_no_commit_self_reference_and_binds_actual_merge_tree(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.run(["git","-C",tmp,"-c","user.name=Fixture","-c",
                                       "user.email=fixture@example.invalid",*args], check=True,
                                      capture_output=True,text=True).stdout.strip()

            git("init","--quiet")
            (root/"baseline").write_text("baseline\n")
            git("add","baseline")
            git("commit","-qm","base")
            first = git("rev-parse","HEAD")
            (root/"candidate").write_text("candidate\n")
            git("add","candidate")
            git("commit","-qm","code")
            head = git("rev-parse","HEAD")
            tree = git("rev-parse","HEAD^{tree}")
            merge = git("commit-tree",tree,"-p",first,"-p",head,"-m","merge")
            record = candidate_delta(SimpleNamespace(rev=first,cwd=root),SimpleNamespace(rev=merge,cwd=root),head,tree)
            git("checkout","--quiet","--detach",first)
            anchor = root/ANCHOR
            anchor.parent.mkdir(parents=True)
            anchor.write_text(json.dumps({"delta_sha256":record}))
            git("add",ANCHOR)
            git("commit","-qm","authority")
            base = git("rev-parse","HEAD")
            git("cherry-pick",head)
            successor = git("rev-parse","HEAD")
            new_tree = git("rev-parse","HEAD^{tree}")
            new_merge = git("commit-tree",new_tree,"-p",base,"-p",successor,"-m","merge")
            before, after = (SimpleNamespace(rev=sha,cwd=root) for sha in (base,new_merge))
            self.assertNotEqual(tree,new_tree)
            self.assertEqual(candidate_delta(before,after,successor,new_tree), record)
            with self.assertRaisesRegex(CatalogError,"main_fu_tested_tree"):
                candidate_delta(before,after,successor,tree)

    def test_large_full_requires_exact_unchanged_base_record(self):
        from main_fu_registry import LARGE_FULL_ANCHOR, large_full_scope

        def rows(count):
            return [[f"docs/item-{index:03}.md", None, ("100644", "blob", f"{index:040x}")]
                    for index in range(count)]

        def verify(changed, *, override=None, proposal=None, fu_decision=None):
            record = {"schema": "main-large-full-v1", "decision": "OD-SYNTHETIC",
                      "expires_at": "2026-12-03T00:00:00+00:00",
                      "paths": [["A", row[0]] for row in changed],
                      "delta_sha256": digest(json.dumps(changed, separators=(",", ":")))}
            raw = json.dumps(record | (override or {}))
            protected = {LARGE_FULL_ANCHOR: raw}
            if fu_decision is not None:
                protected[ANCHOR] = json.dumps({"schema": "main-fu-source-full-v1", "decision": fu_decision})
            base = Tree(protected, protected)
            with patch("main_fu_registry.candidate_entries", return_value=changed):
                return large_full_scope(base, proposal or base, event_head=HEAD, tested_tree=TREE,
                                        changes=[("A", row[0]) for row in changed], now=NOW)

        self.assertEqual(verify(rows(301)), "OD-SYNTHETIC")
        self.assertEqual(verify(rows(301), fu_decision="OD-SYNTHETIC"), "OD-SYNTHETIC")
        with self.assertRaisesRegex(CatalogError, "full_decision_mismatch"):
            verify(rows(301), fu_decision="OD-UNRELATED")
        for fixture, override, proposal, reason in (
            (rows(300), None, None, "exact_delta"),
            (rows(301), {"paths": [["A", "docs/omitted.md"]]}, None, "exact_delta"),
            (rows(301), {"delta_sha256": "f" * 64}, None, "exact_delta"),
            (rows(301), {"expires_at": NOW.isoformat()}, None, "expired"),
            (rows(301), None, Tree([]), "anchor_missing_or_changed"),
            (rows(301), None, Tree([LARGE_FULL_ANCHOR], {LARGE_FULL_ANCHOR: "{}"}), "anchor_missing_or_changed"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(CatalogError, reason):
                verify(fixture, override=override, proposal=proposal)

    def test_p1_roster_does_not_drop_prior_or_duplicate_cases(self):
        from p1_trust_tests import PATH, collect, roster

        roster_data = json.loads((ROOT / PATH).read_text())
        legacy_group = "test_draft_large_change.LargeChange"
        with self.assertRaisesRegex(CatalogError, "case_floor"):
            roster(roster_data | {legacy_group: roster_data[legacy_group][1:]})
        with patch("p1_trust_tests.protected_roster",
                   return_value=roster_data | {legacy_group: ["test_previous"] + roster_data[legacy_group]}):
            with self.assertRaisesRegex(CatalogError, "base_case_reduction"):
                collect()
        with self.assertRaisesRegex(CatalogError, "case_floor"):
            roster(roster_data | {legacy_group: roster_data[legacy_group] + roster_data[legacy_group][:1]})

    def check_recovery_scope(self):
        from impact import Tree as GitTree
        from integration_evidence import requalification_scope_sha256
        from main_fu_registry import (LARGE_FULL_ANCHOR, RECOVERY_BASE, RECOVERY_CONTRACT,
                                      RECOVERY_OLD_ANCHORS, RECOVERY_OLD_DECISION,
                                      RECOVERY_OLD_DELTA, RECOVERY_OLD_EXPIRY, validate_anchor_recovery)

        now = datetime(2026, 12, 5, 1, tzinfo=timezone.utc)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(root)], check=True)

            def git(*args, data=None):
                return subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                                       *args], cwd=root, input=data, check=True, text=True, capture_output=True).stdout.strip()

            base = GitTree(RECOVERY_BASE, cwd=root)
            old, old_large = (json.loads(base.read(path)) for path in RECOVERY_OLD_ANCHORS)

            def scenario(*, edit=None, approval=True, extra_path=False, wrong_parent=False):
                git("read-tree", RECOVERY_BASE)
                decision = "OD-TEST-RECOVERY-NEW"
                delta = "b" * 64
                records = {ANCHOR: dict(old, decision=decision, delta_sha256=delta, version=2),
                           LARGE_FULL_ANCHOR: dict(old_large, decision=decision, delta_sha256=delta)}
                if edit:
                    edit(records)
                changes = {}
                for path, item in records.items():
                    blob = git("hash-object", "-w", "--stdin", data=json.dumps(item))
                    git("update-index", "--cacheinfo", f"100644,{blob},{path}")
                    changes[path] = {"mode": "100644", "old": RECOVERY_OLD_ANCHORS[path], "new": blob}
                contract = json.loads(base.read(RECOVERY_CONTRACT))
                scope = contract["core"]["closure"]
                record = scope["security_record"]
                if approval:
                    scope["decision"] = "OD-TEST-RECOVERY-SECURITY"
                    record.update(checked_at="2026-12-05T00:00:00+00:00", valid_until=RECOVERY_OLD_EXPIRY)
                    scope["anchor_recovery"] = {
                        "old_base": RECOVERY_BASE, "old_anchors": RECOVERY_OLD_ANCHORS,
                        "old_decision": RECOVERY_OLD_DECISION, "old_version": 1,
                        "old_delta_sha256": RECOVERY_OLD_DELTA, "expires_at": RECOVERY_OLD_EXPIRY,
                        "new_decision": decision, "new_version": 2, "new_delta_sha256": delta,
                        "new_anchors": {p: entry["new"] for p, entry in changes.items()},
                        "writer_sha256": digest(json.dumps(old["exact_writers"], sort_keys=True, separators=(",", ":"))),
                        "changes": changes,
                    }
                    record["requalification"] = {"decision": scope["decision"], "protected_base": RECOVERY_BASE,
                                                 "scope_sha256": requalification_scope_sha256(scope, RECOVERY_BASE)}
                blob = git("hash-object", "-w", "--stdin", data=json.dumps(contract))
                git("update-index", "--cacheinfo", f"100644,{blob},{RECOVERY_CONTRACT}")
                if extra_path:
                    git("update-index", "--add", "--cacheinfo", f"100644,{blob},infra/unreviewed-product.json")
                tree = git("write-tree")
                pr = git("commit-tree", tree, "-p", RECOVERY_BASE, "-m", "fixture candidate")
                parents = [pr, RECOVERY_BASE] if wrong_parent else [RECOVERY_BASE, pr]
                tested = git("commit-tree", tree, "-p", parents[0], "-p", parents[1], "-m", "fixture test")
                return validate_anchor_recovery(base, GitTree(tested, cwd=root),
                                                event_head=pr, tested_tree=tree, now=now)

            self.assertEqual(scenario(), "OD-TEST-RECOVERY-NEW")
            for reason, mutate in (
                ("recovery_version", lambda rows: rows[ANCHOR].update(version=3)),
                ("recovery_expiry", lambda rows: rows[ANCHOR].update(expires_at="2099-01-01T00:00:00+00:00")),
                ("recovery_new_decision", lambda rows: rows[LARGE_FULL_ANCHOR].update(decision=RECOVERY_OLD_DECISION)),
                ("recovery_delta", lambda rows: rows[ANCHOR].update(delta_sha256=RECOVERY_OLD_DELTA)),
                ("recovery_writer_inventory", lambda rows: rows[ANCHOR].update(exact_writers={})),
            ):
                with self.subTest(reason=reason), self.assertRaisesRegex(CatalogError, reason):
                    scenario(edit=mutate)
            for reason, kwargs in (("recovery_exact_paths", {"extra_path": True}),
                                   ("recovery_parents_tree", {"wrong_parent": True})):
                with self.subTest(reason=reason), self.assertRaisesRegex(CatalogError, reason):
                    scenario(**kwargs)
            with self.assertRaisesRegex(CatalogError, "recovery_unissued_record"):
                scenario(approval=False)

    def test_registry_consumes_only_the_exact_protected_squash(self):
        self.check_recovery_scope()
        from impact import Tree as GitTree
        from main_fu_registry import LARGE_FULL_ANCHOR, exact_entries, permanent_registry

        proposal = p1_fixture()
        catalog_path = "infra/catalog/ownership.json"
        catalog = json.loads(proposal.pop(catalog_path))
        owners = {row["path"]: row["owner"] for row in catalog["writer_catalog"]["rules"]}
        proposal.update({f"fixture/{index}.txt": "reviewed" for index in range(110)})
        for name in sorted(proposal):
            if name not in owners:
                owners[name] = "CI-INT"
                catalog["writer_catalog"]["rules"].append({"match": "EXACT", "path": name, "owner": "CI-INT",
                                                           "write_mode": "EXCLUSIVE"})
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args, date="2026-12-02T00:00:00Z"):
                import os
                return subprocess.check_output(
                    ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args],
                    cwd=root, text=True, env=dict(os.environ, GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date)
                ).strip()

            def write(name, payload):
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(payload)

            git("init", "-q")
            write(catalog_path, json.dumps(catalog))
            git("add", catalog_path)
            before = git("write-tree")
            for name, payload in proposal.items():
                write(name, payload)
            git("add", ".")
            entries = exact_entries(root, before, git("write-tree"))
            delta = digest(json.dumps(entries, separators=(",", ":")))
            rows = json.loads(proposal[INVENTORY])["rows"]
            expiry = "2026-12-03T00:00:00Z"
            anchor = {"schema": "main-fu-source-full-v1", "delta_sha256": delta, "decision": "OD-TEST",
                      "version": 1, "expires_at": expiry, "inventory_sha256": digest(proposal[INVENTORY]),
                      "exact_writers": owners, "authorized_rows": {
                          fu: {"status": "AUTHORIZED_FOR_FULL_CI", "gates": row["gates"],
                               "fragment_sha256": {kind: digest(proposal[path(kind, fu)]) for kind in DIRECTORIES}}
                          for fu, row in rows.items()}}
            write(ANCHOR, json.dumps(anchor))
            write(LARGE_FULL_ANCHOR, json.dumps({"schema": "main-large-full-v1", "decision": "OD-TEST",
                  "expires_at": expiry, "paths": [["A", name] for name, _, _ in entries], "delta_sha256": delta}))
            git("read-tree", before)
            git("add", ANCHOR, LARGE_FULL_ANCHOR)
            git("commit", "-qm", "Protected registration")
            registered = git("rev-parse", "HEAD")
            as_tree = lambda rev: GitTree(rev, cwd=root)
            self.assertIsNone(permanent_registry(as_tree(registered), as_tree(registered)))

            git("add", ".")
            squash_tree = git("write-tree")
            git("commit", "-qm", "Reviewed FULL squash", date="2026-12-02T01:00:00Z")
            merged = git("rev-parse", "HEAD")
            self.assertEqual(set(permanent_registry(as_tree(merged), as_tree(merged))), FUS)
            expired = git("commit-tree", squash_tree, "-p", registered, "-m", "Late squash",
                          date="2026-12-04T00:00:00Z")
            with self.assertRaisesRegex(CatalogError, "squash_identity"):
                permanent_registry(as_tree(expired), as_tree(expired))

            write("fixture/1.txt", "ordinary product change")
            git("add", ".")
            drifted = git("commit-tree", git("write-tree"), "-p", registered, "-m", "Wrong squash")
            with self.assertRaisesRegex(CatalogError, "squash_identity"):
                permanent_registry(as_tree(drifted), as_tree(drifted))
            git("commit", "-qm", "Ordinary PR after expiry", date="2026-12-04T00:00:00Z")
            ordinary = git("rev-parse", "HEAD")
            self.assertEqual(set(permanent_registry(as_tree(ordinary), as_tree(ordinary))), FUS)
            git("add", "--chmod=+x", next(iter(rows["A3"]["test_sources"])))
            git("commit", "-qm", "Change protected mode")
            with self.assertRaisesRegex(CatalogError, "permanent_registration_changed"):
                permanent_registry(as_tree(ordinary), as_tree("HEAD"))

    def test_large_full_enumerates_and_selects_every_step(self):
        from impact import Analysis, ImpactError, Tree as GitTree, sharded_report

        # Focus this case on the planner. Registry trust is asserted by the
        # other tests and is not applied to this synthetic changed-path list.
        with patch("integration_catalog.base_fragments", return_value={"registrations": {}, "counts": {}, "path_steps": {}}):
            proposed = Analysis(GitTree(), GitTree())
        paths = [("A", f"docs/fixture-{index:03}.md") for index in range(301)]
        with self.assertRaisesRegex(ImpactError, "too_many_changed_files"):
            proposed.select(paths)
        self.assertEqual(len(proposed.select(paths[:300])["changed"]), 300)
        proposed.main_proposal = (HEAD, TREE)
        with patch("main_fu_registry.large_full_scope", return_value="OD-SYNTHETIC"):
            selected = sharded_report(proposed.mapping, proposed.select(paths))
        self.assertEqual(len(selected["changed"]), 301)
        self.assertEqual(selected["mode"], "FULL")
        self.assertEqual(selected["selected"], proposed.mapping["steps"]["selectable"])
        self.assertEqual(selected["skipped"], [])
        self.assertTrue(selected["full_ci_automatic"])
