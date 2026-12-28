"""Synthetic-only tests. Do not acquire credentials, state, SaaS endpoints or actual grants."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import w1_c3_delivery as delivery
import w1b_r8_projection as r
from test_w1_c3_candidate_reader import synthetic, NOW, END

handoff = delivery.handoff


def fixture():
    rows = synthetic()["by_edge"]
    pairs = {edge:{key:v[key] for key in r.PAIR} for edge,v in rows.items()}
    first = pairs["E093"][r.PAIR[0]]
    scopes = {edge: {k:first["scope"][k] for k in ("project","account_id")} for edge in rows}
    m = {"decision":"TEST-ONLY","generation":1,"receipt_sha256":"b"*64,"expires_at":END,
         "scope":deepcopy(first["scope"]),"pairs":pairs,"pairs_sha256":r.checksum(r.encode(pairs))}
    return m,scopes


def refingerprint(m):
    for row in m["pairs"].values():
        ref,t = (row[k] for k in r.PAIR)
        s = ref["selection"]
        s["sha256"] = r.checksum(r.encode({k:v for k,v in s.items() if k!="sha256"}))
        t["selection_sha256"] = s["sha256"]; t["payload_sha256"] = r.checksum(r.encode(ref))
    m["pairs_sha256"] = r.checksum(r.encode(m["pairs"]))


class R8Projection(unittest.TestCase):
    def test_positive_all_edges_only_two_keys_independent_scope(self):
        m,s = fixture()
        result = r.project(m,s,now_utc=NOW)
        self.assertEqual(tuple(result),tuple(r.EDGE_ROOT))
        self.assertEqual(len(set(r.EDGE_ROOT.values())),14)
        observed = {}
        for edge,buf in result.items():
            self.assertEqual(json.loads(buf),m["pairs"][edge])
            observed[edge] = {**json.loads(buf),"w1_consumer_scope":s[edge]}
        self.assertIsNone(r.check_effective(m,s,observed,now_utc=NOW))
        observed["E106"]["w1_consumer_scope"] = {"project":"different","account_id":"999999999999"}
        with self.assertRaises(ValueError):
            r.check_effective(m,s,observed,now_utc=NOW)

    def test_every_enum_and_both_boolean_values(self):
        for family in ("or","and","optional"):
            field = r._FIELDS[family]
            for key in field["required"]:
                values = field["properties"][key]["enum"] if family=="or" else (True,False)
                for choice in values:
                    with self.subTest(family=family,key=key,value=choice):
                        m,s = fixture()
                        for row in m["pairs"].values():
                            d = row[r.PAIR[0]]["selection"]
                            d[family][key] = choice
                            if key=="vault_dynamic_credentials" and choice:
                                d["or"]["secrets_management"]="hashicorp_vault"
                        refingerprint(m)
                        d = json.loads(r.project(m,s,now_utc=NOW)["E105"])[r.PAIR[0]]["selection"]
                        self.assertEqual(d[family][key],choice)

    def test_invalid_closed_types_dependency_or_context(self):
        for family,key,value in [
            ("and","kustomize","true"),("or","siem",None),("or","apm","unknown"),
            ("optional","vault_dynamic_credentials",True),("and","new_context",True)]:
            with self.subTest(key=key):
                m,s=fixture()
                for v in m["pairs"].values(): v[r.PAIR[0]]["selection"][family][key]=value
                refingerprint(m)
                with self.assertRaises(ValueError): r.project(m,s,now_utc=NOW)

    def test_missing_sibling_scope_receipt_expiration(self):
        for kind in ("missing","producer","scope","receipt","old","equal","decimal","protected_key","boolgen"):
            with self.subTest(kind=kind):
                m,s=fixture(); now=NOW
                if kind=="missing": del m["pairs"]["E104"]
                if kind=="producer": m["pairs"]["E104"][r.PAIR[1]]["producer_commit"]="9"*40
                if kind=="scope": s["E098"]["project"]="different"
                if kind=="receipt": m["receipt_sha256"]=""
                if kind=="old": m["expires_at"]="2030-01-01T00:04:59Z"
                if kind=="equal": now=END
                if kind=="decimal": now=NOW[:-1]+".000Z"
                if kind=="protected_key": m["pairs"]["E104"]["access_token"]="not-a-value"
                if kind=="boolgen": m["generation"]=True
                m["pairs_sha256"]=r.checksum(r.encode(m["pairs"]))
                with self.assertRaises(ValueError): r.project(m,s,now_utc=now)

    def test_legacy_preview_is_pure_and_preserves_crlf(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"local.auto.tfvars"
            raw=b'# keep this comment\r\noperator_field = "unchanged"\r\n\r\n'
            before=handoff.write_assignment(p,r.PAIR[0],{"ok":True},preview=raw)
            after=handoff.write_assignment(p,r.PAIR[1],{"edge":"E093"},preview=before)
            self.assertTrue(after.startswith(raw))
            self.assertNotIn(b"\n",after.replace(b"\r\n",b""))
            scope='w1_consumer_scope = { project = "fixture", account_id = "123456789012" }'
            self.assertEqual(delivery._c3_scope_literal(scope,handoff.assignment_span(scope,"w1_consumer_scope")),
                             {"project":"fixture","account_id":"123456789012"})
            self.assertFalse(p.exists())
            self.assertIsNotNone(handoff.assignment_span(after.decode(),r.PAIR[0]))

    def test_commit_last_gate_keeps_preimage_when_expired(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"local.auto.tfvars";p.write_bytes(b"#original\n")
            def expired(): raise ValueError("expired")
            with self.assertRaises(ValueError):
                handoff._replace_assignment_bytes(p,p.read_bytes(),b"#replacement\n",mode=0o600,last_check=expired)
            self.assertEqual(p.read_bytes(),b"#original\n")
            self.assertEqual(list(p.parent.iterdir()),[p])

    def test_file_mode_and_pointer_rejection(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"local.auto.tfvars"; p.write_bytes(b"#old");p.chmod(0o640)
            handoff._replace_assignment_bytes(p,b"#old",b"#new",mode=0o640,last_check=lambda:None)
            self.assertEqual(delivery._c3_read_file(p),(b"#new",0o640))
            p2=Path(d)/"different"; p2.symlink_to(p)
            with self.assertRaises(handoff.preflight.PreflightError): delivery._c3_read_file(p2)

    def test_14_file_protocol_preflight_late_change_and_partial_recovery_boundary(self):
        # No Terraform, git repository, state, real lease or credential is used.
        # The mocked command responses only stand in for independently admitted Git metadata.
        import os
        from contextlib import ExitStack
        m,scopes=fixture()
        checked_graph=Path(__file__).resolve().parents[2]/"infra/catalog/dependencies.json"
        for fault in ("none","pre14","mid"):
            with self.subTest(fault=fault), TemporaryDirectory() as td, ExitStack() as stack:
                repo=Path(td); graph=repo/"infra/catalog/dependencies.json"
                graph.parent.mkdir(parents=True);graph.write_bytes(checked_graph.read_bytes());graph.chmod(0o644)
                fs={}; bases={}; root_grants={}
                for edge,name in r.EDGE_ROOT.items():
                    p=repo/"infra/services/prod/ca-central-1"/name/"local.auto.tfvars"
                    p.parent.mkdir(parents=True);raw=b"# operator\r\nw1_consumer_scope = "+r.encode(scopes[edge])+b"\r\n"
                    p.write_bytes(raw);p.chmod(0o600);fs[name]=p;bases[name]=raw
                    root_grants[name]={"commit":"1"*40,"tree":"2"*40,"local_auto_before_sha256":r.checksum(raw)}
                if fault == "pre14": root_grants["vault-config"]["local_auto_before_sha256"]="9"*64
                grant={"generation":1,"receipt_sha256":m["receipt_sha256"],"expires_at":END,
                       "not_before":"2030-01-01T00:00:00Z","operation_id":"OP-test-01","roots":root_grants}
                stack.enter_context(patch.dict(os.environ,{},clear=True))
                stack.enter_context(patch.object(delivery,"__file__",str(repo/"scripts/ci/w1_c3_delivery.py")))
                stack.enter_context(patch.object(delivery,"_c3_checkout",return_value=None))
                stack.enter_context(patch.object(delivery,"_c3git",return_value=(0,b"")))
                real_replace=handoff._replace_assignment_bytes
                def maybe_fail(p,*args,**kwargs):
                    if fault=="mid" and p==fs["data-warehouse"]:
                        raise OSError("synthetic stop")
                    return real_replace(p,*args,**kwargs)
                stack.enter_context(patch.object(handoff,"_replace_assignment_bytes",side_effect=maybe_fail))
                if fault=="none":
                    hashes=delivery.deliver_c3(m,scopes,grant,now_utc=lambda:NOW)
                    self.assertEqual(hashes,{k:r.checksum(p.read_bytes()) for k,p in fs.items()})
                else:
                    with self.assertRaises((OSError, handoff.preflight.PreflightError)):
                        delivery.deliver_c3(m,scopes,grant,now_utc=lambda:NOW)
                changed=[k for k,p in fs.items() if p.read_bytes()!=bases[k]]
                expected=list(r.EDGE_ROOT.values()) if fault=="none" else ([] if fault=="pre14" else ["artifactory","data-streaming"])
                self.assertEqual(changed,expected)
                for name in expected:
                    self.assertTrue(fs[name].read_bytes().startswith(bases[name]))
                    self.assertEqual([p.name for p in fs[name].parent.iterdir()],["local.auto.tfvars"])
