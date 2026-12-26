"""W1 synthetic receipt model only. Formal intake, materialization and activation are closed."""
import hashlib
import json
import re
import sqlite3
import sys

import draft_interface_binding as binder
import w1_c3_candidate_reader as screen

GRAPH_HASH = "ee976c8d8755d408937779f66af859c11643e11c601a44f07f0e22dd23af067e"
CONTRACT_HASH = "66750928ea0986ad732e532355d5b28b554dff540e82b49fa16418cd32dcc045"
# This value is a fixture boundary, never an operational deployment scope.
FIXTURE_SCOPE = {"project":"fixture","environment":"prod","partition":"aws",
                 "region":"ca-central-1","account_id":"123456789012"}
ACTORS = ("registrar", "subject_observer", "authority_observer", "submitter", "issuer", "recipient", "revoker")
ROLE = {"register":"registrar", "observe":"subject_observer", "authorities":"authority_observer",
        "propose":"submitter", "issue":"issuer", "confirm":"subject_observer", "refresh":"authority_observer",
        "consume":"recipient", "revoke":"revoker", "readback":"recipient",
        "reconcile":"authority_observer", "retire":"registrar", "history":"authority_observer"}


class Refused(ValueError):
    pass


def need(ok, label):
    if not ok:
        raise Refused(label)


def keys(obj, names):
    need(type(obj) is dict and set(obj) == set(names), "fields")


def raw(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def digest(obj):
    return hashlib.sha256(raw(obj)).hexdigest()


def hexid(x, n):
    return type(x) is str and re.fullmatch("[a-f0-9]{%d}" % n, x) is not None


def utc(value):
    return screen._time(value)


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def strict_id(x):
    return type(x) is str and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.:_-]{1,126}", x) is not None


def reg_view(graph, contracts):
    need(digest(graph) == GRAPH_HASH and digest(contracts) == CONTRACT_HASH, "catalog-pin")
    compile_schema = binder.fastjsonschema.compile
    return ({r["edge_id"]:r for r in graph["edges"]}, {"selection-ref":1}, graph["roots"],
            compile_schema(contracts["envelope"], use_default=False),
            compile_schema(contracts["context"], use_default=False),
            {"selection-ref":compile_schema(contracts["selection"], use_default=False)})


def snapshot(v, root, scope):
    keys(v, ("source_root","commit","tree","inputs_sha256","state"))
    need(v["source_root"] == "infra/services/prod/ca-central-1/" + root
         and hexid(v["commit"],40) and hexid(v["tree"],40) and hexid(v["inputs_sha256"],64), "source")
    s=v["state"]
    keys(s, ("root","backend_kind","backend_identity","state_key","scope","lineage","serial"))
    need(s["root"] == root and s["scope"] == scope and s["backend_kind"] == "LOCAL"
         and s["state_key"] == "terraform.tfstate" and s["backend_identity"] == "local:" + v["source_root"] + "/terraform.tfstate"
         and type(s["serial"]) is int and 0 <= s["serial"] < 2**53
         and type(s["lineage"]) is str and re.fullmatch("[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}",s["lineage"]),
         "local-nonsecret-identity")


def validate_subject(observation, batch, graph, contracts, now):
    """No rights or mutation. observation combines two independent protected inputs."""
    keys(observation, ("physical","authority"))
    physical,authority=observation["physical"],observation["authority"]
    keys(physical, ("producer","producer_output","consumers","envelopes"))
    keys(physical["producer_output"], ("selection_reference_candidate",))
    keys(authority, ("scope","contexts","deadlines","reservation","input_commitments"))
    scope=authority["scope"]
    keys(scope, ("project","account_id","environment","partition","region"))
    need(strict_id(authority["reservation"]), "reservation")
    need(scope["environment"]=="prod" and scope["partition"]=="aws" and scope["region"]=="ca-central-1", "scope")
    view=reg_view(graph,contracts)
    screen.screen_full_candidate(raw(batch), clock_utc=stamp(now), selection_schema_bytes=raw(contracts["selection"]))
    for obj in (physical["consumers"],physical["envelopes"],authority["contexts"],authority["deadlines"]):
        keys(obj, screen.EDGES)
    keys(authority["input_commitments"],graph["roots"])
    snapshot(physical["producer"], "technology-selection", scope)
    need(physical["producer"]["inputs_sha256"]==authority["input_commitments"]["technology-selection"],"producer-inputs")
    pairs={}
    for edge in screen.EDGES:
        relation=view[0][edge]; root=relation["consumer"].split(":")[0]
        target=physical["consumers"][edge]
        keys(target, ("expected_scope","source"))
        need(target["expected_scope"] == {"project":scope["project"], "account_id":scope["account_id"]}, "target-scope")
        snapshot(target["source"],root,scope)
        env=physical["envelopes"][edge]; ctx=authority["contexts"][edge]
        limits=authority["deadlines"][edge]; row=batch["by_edge"][edge]
        # Compare authoritative context, not a digest proposed by the Submitter.
        verdict=binder._bind_edge_using(view, edge, env, consumer_phase=relation["consumer"], expected_scope=scope,
                 context_bytes=raw(ctx),context_digest=digest(ctx),now=now)
        need(physical["producer_output"]["selection_reference_candidate"]==env["payload"]
             and type(env["schema_version"]) is int and env["schema_version"]==2
             and type(env["interface_version"]) is int and env["interface_version"]==1
             and env.get("source_tree")==physical["producer"]["tree"] and "selection_payload_sha256" not in env,"producer-snapshot")
        need(verdict["status"]=="READY_OFFLINE" and verdict["edge"]==edge and
             verdict["payload"]==row["technology_selection_reference"] and
             verdict["payload"]["scope"]==scope and env["state_identity"]==physical["producer"]["state"] and
             ctx["state_registry"].get(root)==target["source"]["state"] and
             ctx["state_registry"].get("technology-selection")==physical["producer"]["state"],"witness")
        t=row["selection_receipt_candidate"]
        need(t["producer_commit"]==env["source_commit"]==physical["producer"]["commit"] and
             t["producer_tree"]==physical["producer"]["tree"] and
             t["payload_sha256"]==env["payload_sha256"] and
             target["source"]["commit"] in ctx["reviewed_commits"],"source-or-target-generation")
        prod=physical["producer"]; cons=target["source"]
        trees=ctx.get("reviewed_commit_trees",{})
        need(trees.get(prod["commit"])==prod["tree"] and trees.get(cons["commit"])==cons["tree"] and
             cons["inputs_sha256"]==authority["input_commitments"][root], "independent-generation-or-inputs")
        anchor={"scope":scope,"producer":env["producer"],"source_commit":prod["commit"],"source_tree":prod["tree"],
                "payload_sha256":env["payload_sha256"],"state_identity":prod["state"]}
        need(ctx.get("selection_anchors",{}).get(digest(scope))==anchor,"selection-anchor")
        keys(limits,("issued_at","issuer_end","reader_end","reservation_end"))
        evidence={ref:ctx["evidence_catalog"][ref]["expires_at"] for ref in env["evidence_refs"]}
        expected={**limits,"approval_end":ctx["approvals"][env["approval_ref"]]["expires_at"],
                  "context_retrieved_at":ctx["retrieved_at"],"envelope_end":env["expires_at"],"evidence_ends":evidence}
        need(row["observed_caps"]==expected and limits["issued_at"]==env["issued_at"],"authority-caps")
        pairs[edge]={k:row[k] for k in ("technology_selection_reference","selection_receipt_candidate")}
    return pairs


def policy_check(p):
    keys(p, ("version","generation","decision","not_before","end","graph","contracts","scope","principals","excluded","files"))
    need(type(p["version"]) is int and p["version"]==1 and type(p["generation"]) is int and
         0<p["generation"]<2**53 and strict_id(p["decision"]) and utc(p["not_before"])<utc(p["end"]),"policy")
    need(p["graph"]==GRAPH_HASH and p["contracts"]==CONTRACT_HASH,"registered-catalog")
    keys(p["principals"], ACTORS)
    actors=list(p["principals"].values())
    for a in actors:
        keys(a, ("uid","person"))
        need(type(a["uid"]) is int and 0<a["uid"]<2**32-1 and strict_id(a["person"]),"principal")
    need(len({a["uid"] for a in actors})==len(actors)==len({a["person"] for a in actors}),"role-collision")
    need(type(p["excluded"]) is list and len(p["excluded"])>0 and all(strict_id(x) for x in p["excluded"])
         and not ({a["person"] for a in actors if a!=p["principals"]["submitter"]} & set(p["excluded"])),"author-or-writer")
    keys(p["scope"], ("project","account_id","environment","partition","region"))
    need(p["scope"] == FIXTURE_SCOPE, "fixture-scope-only")
    keys(p["files"], MANDATORY_FILES)
    need(all(hexid(v, 64) for v in p["files"].values()), "fixture-file-ids")


DDL=(
 "CREATE TABLE register_(gen INTEGER PRIMARY KEY, decision TEXT UNIQUE NOT NULL, policy TEXT NOT NULL)",
 "CREATE TABLE log_(gen INTEGER NOT NULL, action TEXT NOT NULL, uid INTEGER NOT NULL, at TEXT NOT NULL, body BLOB NOT NULL, PRIMARY KEY(gen,action), FOREIGN KEY(gen) REFERENCES register_(gen))",
 "CREATE TABLE spent_(approval TEXT PRIMARY KEY, gen INTEGER NOT NULL, FOREIGN KEY(gen) REFERENCES register_(gen))",
 "CREATE TABLE consumed_(reservation TEXT PRIMARY KEY, gen INTEGER UNIQUE NOT NULL, batch TEXT UNIQUE NOT NULL, witness BLOB NOT NULL, pairs BLOB NOT NULL, FOREIGN KEY(gen) REFERENCES register_(gen))",
)


def require_ledger_schema(db):
    # No enrollment or repair here: inspect the protected store under the write lock.
    expected = {("table", stmt.split(" ", 2)[2].split("(", 1)[0], stmt) for stmt in DDL}
    actual = set(db.execute("SELECT type,name,sql FROM main.sqlite_schema WHERE sql IS NOT NULL"))
    need(actual == expected, "ledger-schema")
    need(db.execute("PRAGMA main.integrity_check(1)").fetchall() == [("ok",)], "ledger-integrity")
    need(db.execute("PRAGMA main.foreign_key_check").fetchone() is None, "ledger-foreign-keys")


def public_result(result):
    # A committed receipt is not permission to put all fourteen payloads on stdout.
    if "pairs" in result:
        keys(result, ("witness", "pairs"))
        return {"witness": result["witness"]}
    return result


def event(db,gen,action):
    row=db.execute("SELECT uid,at,body FROM log_ WHERE gen=? AND action=?",(gen,action)).fetchone()
    if row is None: return None
    uid,at,value=row
    need(type(uid) is int and 0<uid<2**32-1,"invalid-event-actor")
    utc(at)
    return {"uid":uid,"at":at,"body":screen._read(value)}


def record(db,gen,action):
    found=event(db,gen,action)
    need(found is not None,"missing-"+action)
    return found["body"]


def revocation_event(db,gen):
    found=event(db,gen,"revoke")
    if found is not None:
        keys(found["body"],("reason_id",))
        need(strict_id(found["body"]["reason_id"]),"reason")
    return found


def committed_view(db, gen):
    """Reconstruct the diagnostic from already-committed synthetic rows, never from a request."""
    row = db.execute("SELECT reservation,batch,witness,pairs FROM consumed_ WHERE gen=?", (gen,)).fetchone()
    spent = {x for x, in db.execute("SELECT approval FROM spent_ WHERE gen=?", (gen,))}
    logged = {x for x, in db.execute("SELECT action FROM log_ WHERE gen=?", (gen,))}
    need(("consume" in logged) == (row is not None), "incoherent-consume")
    if row is None:
        need(not spent, "incoherent-spent")
        return {"witness_sha256":None,"expires_at":None,"spent_count":0}
    reservation, batch, wb, pb = row
    w, pairs = screen._read(wb), screen._read(pb)
    original = db.execute("SELECT decision,policy FROM register_ WHERE gen=?", (gen,)).fetchone()
    need(original is not None and (w["decision"], w["policy_sha256"]) == original and
         w["generation"] == gen and w["class"] == "SYNTHETIC_ONLY" and w["activation"] is False and
         w["reservation"] == reservation and w["subject"]["batch"] == batch and
         w == record(db,gen,"consume") and w["edges"] == list(screen.EDGES) and
         set(pairs) == set(screen.EDGES) and digest(pairs) == w["pairs_sha256"], "incoherent-witness")
    envelopes = record(db,gen,"confirm")["envelopes"]
    expected = {digest([FIXTURE_SCOPE, envelopes[e]["approval_ref"]]) for e in screen.EDGES}
    need(len(expected) == len(screen.EDGES) and spent == expected, "incoherent-approvals")
    return {"witness_sha256":digest(w),"expires_at":w["expires_at"],"spent_count":len(spent)}


def closing_record(db,gen,registrar_uid,closed_at):
    """Verify the complete local fixture chain, not a production attestation."""
    observed=event(db,gen,"reconcile")
    need(observed is not None,"missing-reconcile")
    check=observed["body"]
    keys(check,("view","observed_at","observed_revoke_sha256","diagnostic","activation"))
    view=committed_view(db,gen)
    need(check["view"]==view and check["observed_at"]==observed["at"] and check["activation"] is False and
         observed["uid"]!=registrar_uid and observed["at"]<=closed_at,"readback-drift")
    consumed=event(db,gen,"consume")
    if consumed is not None:
        need(consumed["at"]==consumed["body"]["consumed_at"] and consumed["at"]<=observed["at"] and
             consumed["uid"] not in (observed["uid"],registrar_uid),"consume-event")
    revoke=revocation_event(db,gen)
    observed_revoke=check["observed_revoke_sha256"]
    final_revoke=None if revoke is None else digest(revoke)
    if revoke is None:
        need(observed_revoke is None,"observed-revocation")
        order="NONE"
    else:
        need(revoke["uid"] not in (observed["uid"],registrar_uid) and
             (consumed is None or (revoke["uid"]!=consumed["uid"] and consumed["at"]<=revoke["at"])) and
             revoke["at"]<=closed_at,"revocation-event")
        if observed_revoke is None:
            need(observed["at"]<=revoke["at"],"revocation-order")
            order="AFTER_READBACK"
        else:
            need(observed_revoke==final_revoke and revoke["at"]<=observed["at"],"observed-revocation")
            order="AT_READBACK"
    valid=(observed_revoke is None and view["expires_at"] is not None and
           utc(observed["at"])<utc(view["expires_at"]))
    need(check["diagnostic"]==("IN_WINDOW" if valid else "QUARANTINED"),"readback-diagnostic")
    if not valid: need(revoke is not None,"requires-revocation")
    return {"view":view,"readback_sha256":digest(observed),"revoked":revoke is not None,
            "revoke_sha256":final_revoke,"revoke_order":order,"class":"SYNTHETIC_RETIRED","activation":False}


def checked_retirement(db,gen):
    retired=event(db,gen,"retire")
    need(retired is not None,"previous-not-retired")
    expected=closing_record(db,gen,retired["uid"],retired["at"])
    need(raw(retired["body"])==raw(expected),"retirement-chain")
    return expected


def dispatch(db,policy,uid,request,graph,contracts,clock):
    """Fixture API only; no production caller or durable-receipt authority is supplied by W1."""
    policy_check(policy); keys(request,("action","generation","body"))
    act=request["action"]; gen=request["generation"]; body=request["body"]
    need(type(act) is str and act in ROLE and type(gen) is int and 0 < gen < 2**53 and
         (gen==policy["generation"] or (act=="history" and gen<policy["generation"])) and
         type(uid) is int and uid==policy["principals"][ROLE[act]]["uid"],"appointment")
    reg_view(graph,contracts)
    db.execute("BEGIN IMMEDIATE")
    try:
        require_ledger_schema(db)
        now=clock(); at=stamp(now)
        seen=db.execute("SELECT MAX(at) FROM log_").fetchone()[0]
        need((seen is None or seen<=at) and utc(policy["not_before"])<=now,"clock")
        g=db.execute("SELECT COALESCE(MAX(gen),0) FROM register_").fetchone()[0]
        if act=="register":
            keys(body,()); need(gen==g+1 and now<utc(policy["end"]),"epoch-or-expiry")
            if g: checked_retirement(db,g)
            db.execute("INSERT INTO register_ VALUES (?,?,?)",(gen,policy["decision"],digest(policy)))
        elif act=="history":
            keys(body,())
            active=db.execute("SELECT policy FROM register_ WHERE gen=?",(g,)).fetchone()
            need(g==policy["generation"] and active and active[0]==digest(policy) and gen<=g,"history-appointment")
            retired=checked_retirement(db,gen)
            db.rollback()
            return {"generation":gen,"retired":retired,"activation":False}
        else:
            ident=db.execute("SELECT policy FROM register_ WHERE gen=?",(gen,)).fetchone()
            need(gen==g and ident and ident[0]==digest(policy),"registration")
        logged={a for a, in db.execute("SELECT action FROM log_ WHERE gen=?",(gen,))}
        if act=="readback":
            keys(body,())
            got=db.execute("SELECT witness FROM consumed_ WHERE gen=?",(gen,)).fetchone()
            db.rollback()
            return {"generation":gen,"revoked":"revoke" in logged,"witness":None if got is None else screen._read(got[0])}
        if act in ("reconcile","retire"):
            need(act not in logged and "retire" not in logged and ("revoke" in logged or "consume" in logged),
                 "not-pending-close")
        else:
            need(act not in logged and "retire" not in logged and "revoke" not in logged and
                 ("consume" not in logged or act=="revoke"), "replayed-or-revoked")
        if act not in ("revoke","reconcile","retire"): need(now<utc(policy["end"]), "expired-policy")
        result={"action":act,"generation":gen}
        if act in ("observe","authorities","propose"):
            need("register" in logged and "issue" not in logged and type(body) is dict, "order")
            if act=="authorities": need(body.get("scope")==policy["scope"], "registered-scope")
        elif act=="issue":
            keys(body,())
            physical=record(db,gen,"observe"); authority=record(db,gen,"authorities"); batch=record(db,gen,"propose")
            validate_subject({"physical":physical,"authority":authority},batch,graph,contracts,now)
            body={"subject":digest(physical),"authority":digest(authority),"batch":digest(batch)}
            need(all(utc(r["selection_receipt_candidate"]["expires_at"])<=utc(policy["end"]) for r in batch["by_edge"].values()), "ticket-outlives-policy")
        elif act in ("confirm","refresh"):
            need("issue" in logged,"before-issue")
            earlier="observe" if act=="confirm" else "authorities"
            need(raw(body)==raw(record(db,gen,earlier)),"changed-since-issue")
        elif act=="consume":
            keys(body,())
            issued=record(db,gen,"issue"); physical=record(db,gen,"confirm"); authority=record(db,gen,"refresh")
            batch=record(db,gen,"propose"); need(authority["scope"]==policy["scope"],"registered-scope")
            need(issued=={"subject":digest(physical),"authority":digest(authority),"batch":digest(batch)},"changed-pin")
            pairs=validate_subject({"physical":physical,"authority":authority},batch,graph,contracts,now)
            cutoff=min([utc(policy["end"])]+[utc(x["selection_receipt_candidate"]["expires_at"]) for x in pairs.values()])
            last=clock(); need(now<=last<cutoff,"expired-at-consume")
            at=stamp(last)
            witness={"schema":2,"class":"SYNTHETIC_ONLY","generation":gen,"decision":policy["decision"],
                     "policy_sha256":digest(policy),"catalogs":[GRAPH_HASH,CONTRACT_HASH],"reservation":authority["reservation"],
                     "subject":issued,"pairs_sha256":digest(pairs),"edges":list(screen.EDGES),"consumed_at":at,
                     "expires_at":stamp(cutoff),"recipient":policy["principals"]["recipient"]["person"],"activation":False}
            approvals={digest([authority["scope"],env["approval_ref"]]) for env in physical["envelopes"].values()}
            need(len(approvals)==len(screen.EDGES), "one-approval-per-edge")
            for item in sorted(approvals):
                db.execute("INSERT INTO spent_ VALUES (?,?)",(item,gen))
            db.execute("INSERT INTO consumed_ VALUES (?,?,?,?,?)",(authority["reservation"],gen,issued["batch"],raw(witness),raw(pairs)))
            body=witness; result={"witness":witness,"pairs":pairs}
        elif act=="revoke":
            keys(body,("reason_id",));need(strict_id(body["reason_id"]),"reason")
        elif act=="reconcile":
            # Separate dispatch/transaction, never inferred from a successful consume return.
            keys(body,("expected_witness_sha256",))
            view=committed_view(db,gen)
            need(body["expected_witness_sha256"]==view["witness_sha256"],"independent-observation")
            checked=clock();need(now<=checked,"clock")
            seen_revoke=revocation_event(db,gen)
            valid=(seen_revoke is None and view["expires_at"] is not None and checked<utc(view["expires_at"]))
            at=stamp(checked)
            body={"view":view,"observed_at":at,"observed_revoke_sha256":None if seen_revoke is None else digest(seen_revoke),
                  "diagnostic":"IN_WINDOW" if valid else "QUARANTINED","activation":False}
            result={"generation":gen,"reconciled":body}
        elif act=="retire":
            keys(body,())
            body=closing_record(db,gen,uid,at)
            result={"generation":gen,"retired":body}
        db.execute("INSERT INTO log_ VALUES (?,?,?,?,?)",(gen,act,uid,at,raw(body)))
        db.commit()
        return result
    except BaseException:
        if db.in_transaction: db.rollback()
        raise


MANDATORY_FILES = (
 "scripts/local-workflow/handoff.py", "scripts/local-workflow/preflight.py", "scripts/ci/w1_c3_registered_reader.py",
 "scripts/ci/w1_c3_candidate_reader.py", "scripts/ci/draft_interface_binding.py","scripts/ci/integration_catalog.py",
 "infra/catalog/dependencies.json","infra/catalog/interfaces/contracts.json","kubernetes/dependencies.lock.json",
)


def protected_cli():
    # W1 has no operational path. No environment switch, input, policy, DB, or clock access.
    print("Formal C3 receipt and materialization are closed in W1.",file=sys.stderr)
    return 2
