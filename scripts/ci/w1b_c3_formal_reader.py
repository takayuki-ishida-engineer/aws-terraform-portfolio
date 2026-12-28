"""Protected, non-secret C3 receipt service. No cloud/state access, no activation.

Linux only. The registered non-root reader process creates its own Unix listener;
manager-created or inherited external listeners are not used. A root-owned, separately mounted non-rewindable witness
archive and reader archive must already be provisioned. Never initializes either.
"""
from contextlib import contextmanager
import datetime as dt
import fcntl
import hashlib
import os
from pathlib import Path
import re
import socket
import stat
import struct
import sys

import w1_c3_registered_reader as w

BASE = Path("/etc/portfolio-c3")
R = Path("/var/lib/portfolio-c3/events")
W = Path("/var/lib/portfolio-c3-witness/events")
LOCK = Path("/run/portfolio-c3/guard")
SOCK = "/run/portfolio-c3/reader-socket/intake.sock"
REPO = Path(__file__).resolve().parents[2]
EDGE = w.screen.EDGES
ZERO = "0" * 64
MAX = 4_000_000
ROLE = dict(w.ROLE, materialize="recipient", attest="authority_observer")
MUT = set(ROLE) - {"history","readback"}
need, keys, raw, digest, utc = w.need, w.keys, w.raw, w.digest, w.utc


def clock():
    return dt.datetime.now(dt.timezone.utc)


def readraw(path, owner, maximum=MAX, durable=False):
    """Every ancestor must be administratively protected; never follow leaf links."""
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        need(stat.S_ISREG(st.st_mode) and st.st_uid==owner and not st.st_mode & 0o022
             and 0 < st.st_size <= maximum,"unsafe-or-empty-file")
        if durable:os.fsync(f.fileno())
        b=f.read(maximum+1)
        need(len(b)==st.st_size,"changing-file")
        return b


def document(path, owner=0):
    return w.screen._read(readraw(path,owner))


def policy(p):
    keys(p,("generation","decision","not_before","end","scope","principals","excluded",
            "graph","contracts","files","reader_uid","clock_error_ms","retention_id"))
    need(type(p["generation"]) is int and 0<p["generation"]<2**53 and w.strict_id(p["decision"])
         and w.strict_id(p["retention_id"]) and utc(p["not_before"])<utc(p["end"]),"policy")
    keys(p["scope"],("project","environment","partition","region","account_id"))
    s=p["scope"]
    need(s!=w.FIXTURE_SCOPE and re.fullmatch("[a-z]([a-z0-9-]{0,8}[a-z0-9])?",s["project"])
         and not re.search("aws|amazon|cognito",s["project"])
         and (s["environment"],s["partition"],s["region"])==("prod","aws","ca-central-1")
         and re.fullmatch("[0-9]{12}",s["account_id"]) and s["account_id"]!="000000000000","scope")
    keys(p["principals"],w.ACTORS)
    people=set(); uids=set()
    for role,x in p["principals"].items():
        keys(x,("uid","person"))
        need(type(x["uid"]) is int and 0<x["uid"]<2**32-1 and w.strict_id(x["person"])
             and x["uid"] not in uids and x["person"] not in people,"distinct-principals")
        people.add(x["person"]); uids.add(x["uid"])
    need(type(p["excluded"]) is list and p["excluded"] and
         all(w.strict_id(x) for x in p["excluded"]) and not set(p["excluded"]) &
         {x["person"] for k,x in p["principals"].items() if k!="submitter"},"excluded-principals")
    need(type(p["reader_uid"]) is int and 0<p["reader_uid"]<2**32-1 and p["reader_uid"] not in uids
         and type(p["clock_error_ms"]) is int and 0<=p["clock_error_ms"]<2**31,"service-identity-or-clock")
    need((p["graph"],p["contracts"])==(w.GRAPH_HASH,w.CONTRACT_HASH),"catalog")
    files=set(w.MANDATORY_FILES)|{"scripts/ci/w1b_c3_formal_reader.py","scripts/ci/w1b_r8_projection.py",
                                     "scripts/ci/w1_c3_delivery.py"}
    keys(p["files"],files);need(all(w.hexid(v,64) for v in p["files"].values()),"approved-release")


def window(p,t):
    delta=dt.timedelta(milliseconds=p["clock_error_ms"])
    return t-delta,t+delta


def head(rows):
    return digest(rows[-1]) if rows else ZERO


def coherent(rows):
    last=ZERO
    for i,e in enumerate(rows,1):
        keys(e,("n","prev","action","gen","who","at","value","policy_sha256"))
        need(type(e["n"]) is int and e["n"]==i and e["prev"]==last and e["action"] in MUT|{"materialized"}
             and type(e["gen"]) is int and type(e["who"]) is int and w.hexid(e["policy_sha256"],64),"journal-chain")
        utc(e["at"])
        if i>1: need(rows[i-2]["at"]<=e["at"],"time-regressed")
        last=digest(e)


def syncdir(p):
    fd=os.open(p,os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)


class Journal:
    """Two separately retained append-only journals. No truncation, update or repair."""
    def __init__(self,roots,uid):
        self.roots=roots;self.uid=uid
    def rows(self):
        for q in self.roots:syncdir(q)
        sets=[set(os.listdir(q)) for q in self.roots]
        need(sets[0]==sets[1],"unresolved-partial-commit")
        names=sorted(sets[0])
        out=[]
        for i,name in enumerate(names,1):
            need(name==str(i).zfill(16)+".json","missing-or-foreign-entry")
            x,y=(readraw(q/name,self.uid,durable=True) for q in self.roots)
            need(x==y,"witness-disagreement")
            row=w.screen._read(x);need(raw(row)==x,"noncanonical-entry");out.append(row)
        coherent(out)
        return out
    def append(self,rows,row):
        content=raw(row);need(len(content)<=MAX,"event-limit")
        # O_EXCL reserves the next position. A partial write is never silently repaired.
        for root in self.roots:
            f=os.open(root/(str(len(rows)+1).zfill(16)+".json"),
                      os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o400)
            with os.fdopen(f,"wb") as h:
                h.write(content);h.flush();os.fsync(h.fileno())
            syncdir(root)


def live_bounds(cfg,t):
    keys(cfg,("retention_id","scope","generation","decision","policy_sha256","not_before","expires_at",
              "min_n","min_tip","clock_ok","epoch","devices","independent_review"))
    need(type(cfg["min_n"]) is int and cfg["min_n"]>=0 and w.hexid(cfg["min_tip"],64)
         and cfg["clock_ok"] is True and w.strict_id(cfg["epoch"]) and w.strict_id(cfg["independent_review"]),"fence")
    keys(cfg["devices"],("reader","witness"))
    need(all(type(i) is int and i>=0 for i in cfg["devices"].values()) and
         len(set(cfg["devices"].values()))==2,"storage-appointment")
    need(utc(cfg["not_before"])<=t[0]<=t[1]<utc(cfg["expires_at"]),"fence-expired")


def fence(p,rows,cfg,t):
    live_bounds(cfg,window(p,t))
    need(cfg["policy_sha256"]==digest(p) and
         all(cfg[k]==p[k] for k in ("generation","scope","retention_id","decision")),"fence-registration")
    n=cfg["min_n"];need(n==len(rows) and head(rows)==cfg["min_tip"],"retained-floor")


def previous(rows,gen):
    ts=[r for r in rows if r["gen"]==gen]
    need(len(ts)==len({r["action"] for r in ts}),"duplicate-action")
    return {r["action"]:r for r in ts}


def ident(p,uid,action):
    need(type(uid) is int and uid==p["principals"][ROLE[action]]["uid"],"wrong-peer")


def decide(p,rows,uid,action,gen,body,graph,contracts,now,physical,authority):
    """Pure state transition. Body sources for observer actions are separately authenticated."""
    policy(p); ident(p,uid,action);coherent(rows)
    early,late=window(p,now)
    need(type(gen) is int and gen>0 and (not rows or utc(rows[-1]["at"])<=now),"time-or-generation")
    current=max((r["gen"] for r in rows),default=0);ev=previous(rows,gen)
    if action in ("history","readback"):
        need(utc(p["not_before"])<=early and late<utc(p["end"]),"read-appointment-expired")
    if action=="history":
        keys(body,());need(gen<=current==p["generation"] and "retire" in ev and
            previous(rows,current)["register"]["policy_sha256"]==digest(p),"no-retired-history")
        return None,{"generation":gen,"retired":digest(ev["retire"]),"revoked":"revoke" in ev}
    need(gen==p["generation"],"policy-generation")
    if action=="register":
        keys(body,());need(gen==current+1 and (not current or "retire" in previous(rows,current))
            and all(r["value"].get("decision")!=p["decision"] for r in rows if r["action"]=="register"),"unretired-or-reused")
        body={"decision":p["decision"],"scope":p["scope"],"retention_id":p["retention_id"]}
        if rows: need(body["scope"]==rows[0]["value"]["scope"] and
                      body["retention_id"]==rows[0]["value"]["retention_id"],"wrong-journal")
    else:
        need(gen==current and "register" in ev and ev["register"]["policy_sha256"]==digest(p),"unregistered")
    if action=="readback":
        keys(body,());return None,{"generation":gen,"committed":digest(ev["consume"]) if "consume" in ev else None,
                                 "reconciled":digest(ev["reconcile"]) if "reconcile" in ev else None,
                                 "revoked":"revoke" in ev,"retired":"retire" in ev}
    need(action not in ev and "retire" not in ev,"duplicate-or-retired")
    if action not in {"reconcile","retire","revoke"}:
        need("revoke" not in ev and utc(p["not_before"])<=early and late<utc(p["end"]),"revoked-or-expired")
    def val(op): need(op in ev,"missing-"+op);return ev[op]["value"]
    def pair():
        a=val("refresh");b=val("propose");v=val("confirm")
        need(a["scope"]==p["scope"] and raw(v)==raw(physical) and raw(a)==raw(authority),"changed-observation")
        need(val("issue")==[digest(v),digest(a),digest(b)],"issue-pin")
        return w.validate_subject({"physical":v,"authority":a},b,graph,contracts,late)
    result=None
    if action in {"observe","confirm"}:
        keys(body,());body=physical
        if action=="confirm":val("issue");need(raw(body)==raw(val("observe")),"subject-changed")
    elif action in {"authorities","refresh"}:
        keys(body,());body=authority;need(body["scope"]==p["scope"],"subject-scope")
        if action=="refresh":val("issue");need(raw(body)==raw(val("authorities")),"authority-changed")
    elif action=="propose":
        need("issue" not in ev,"issued")
        w.screen.screen_full_candidate(raw(body),clock_utc=w.stamp(late),selection_schema_bytes=raw(contracts["selection"]))
    elif action=="issue":
        keys(body,());v=val("observe");a=val("authorities");b=val("propose")
        w.validate_subject({"physical":v,"authority":a},b,graph,contracts,late)
        body=[digest(v),digest(a),digest(b)]
    elif action=="consume":
        keys(body,());values=pair()
        refs=sorted(digest([p["scope"],e["approval_ref"]]) for e in physical["envelopes"].values())
        reservation=authority["reservation"];batch=digest(val("propose"))
        need(len(set(refs))==len(EDGE) and all(not set(refs)&set(r["value"]["spent"]) and
             reservation!=r["value"]["reservation"] and batch!=r["value"]["batch"] for r in rows
             if r["action"]=="consume"),"already-spent")
        end=min([utc(p["end"])]+[utc(x["selection_receipt_candidate"]["expires_at"]) for x in values.values()])
        need(late<end,"consume-expired")
        body={"spent":refs,"reservation":reservation,"batch":batch,"pairs_sha256":digest(values),
              "expires_at":w.stamp(end),"selection_sources":val("issue")}
    elif action=="reconcile":
        keys(body,("expected_consume",))
        consume=ev.get("consume")
        need(consume is not None or "revoke" in ev,"no-terminal-state")
        need(body["expected_consume"]==(digest(consume) if consume else None),"independent-readback-mismatch")
        valid="revoke" not in ev and consume is not None and late<utc(consume["value"]["expires_at"])
        body={"consume":body["expected_consume"],"disposition":"IN_WINDOW" if valid else "QUARANTINED",
              "observed_revoke":digest(ev["revoke"]) if "revoke" in ev else None}
    elif action=="revoke":
        keys(body,("reason_id",));need(w.strict_id(body["reason_id"]),"reason")
    elif action=="retire":
        keys(body,());r=val("reconcile")
        need(r["disposition"]=="IN_WINDOW" or "revoke" in ev,"quarantine-needs-revocation")
        need("materialize" not in ev or "attest" in ev or "revoke" in ev,"unconfirmed-delivery")
        body={"readback":digest(ev["reconcile"]),"revoke":digest(ev["revoke"]) if "revoke" in ev else None,
              "delivery_attempt":digest(ev["materialize"]) if "materialize" in ev else None,
              "effective_readback":digest(ev["attest"]) if "attest" in ev else None}
    elif action=="materialize":
        grant=body
        keys(grant,("generation","receipt_sha256","expires_at","not_before","operation_id","roots"))
        rc=val("reconcile");c=val("consume");pairs=pair()
        need(rc["disposition"]=="IN_WINDOW" and rc["consume"]==digest(ev["consume"])
             and type(grant["generation"]) is int and grant["generation"]==gen and grant["receipt_sha256"]==digest(ev["reconcile"])
             and w.strict_id(grant["operation_id"])
             and all(r["value"]["operation_id"]!=grant["operation_id"] for r in rows if r["action"]=="materialize")
             and dt.timedelta(seconds=1)<=utc(grant["expires_at"])-utc(grant["not_before"])<=dt.timedelta(seconds=900)
             and utc(grant["not_before"])<=early and late<utc(grant["expires_at"])<=utc(c["expires_at"])
             and digest(pairs)==c["pairs_sha256"],"grant")
        scopes={};roots={}
        for e in EDGE:
            d=physical["consumers"][e];state=d["source"];name=state["state"]["root"]
            need(name not in roots,"duplicate-consumer");roots[name]=state
            scopes[e]=d["expected_scope"]
        keys(grant["roots"],roots)
        for name,sub in grant["roots"].items():
            keys(sub,("commit","tree","local_auto_before_sha256"));need(
                 sub["commit"]==roots[name]["commit"] and sub["tree"]==roots[name]["tree"] and
                 w.hexid(sub["local_auto_before_sha256"],64),"consumer-preimage")
        material={"generation":gen,"decision":p["decision"],"scope":p["scope"],"expires_at":c["expires_at"],
                  "pairs":pairs,"pairs_sha256":digest(pairs),"receipt_sha256":digest(ev["reconcile"])}
        result=(material,scopes,grant)
        body={"operation_id":grant["operation_id"],"grant_sha256":digest(grant),"receipt_sha256":grant["receipt_sha256"],
              "roots":grant["roots"]}
    elif action=="attest":
        # Independently sourced effective values and file readback; not candidate stdout.
        keys(body,("operation_id","generation","receipt_sha256","after_sha256","observed",
                   "approval","not_before","expires_at","observed_at","captures"))
        done=val("materialized");intent=val("materialize");consume=val("consume")
        need(body["generation"]==gen and type(body["generation"]) is int and
             body["operation_id"]==intent["operation_id"] and body["receipt_sha256"]==intent["receipt_sha256"]
             and body["after_sha256"]==done["after_sha256"] and w.strict_id(body["approval"])
             and utc(body["not_before"])<=utc(body["observed_at"])<=early and
             utc(ev["materialized"]["at"])<=utc(body["observed_at"]) and
             early<=late<utc(body["expires_at"])<=utc(consume["expires_at"])
             and dt.timedelta(seconds=1)<=utc(body["expires_at"])-utc(body["not_before"])<=dt.timedelta(seconds=900)
             and done["intent"]==digest(ev["materialize"]) and all(r["value"]["approval"]!=body["approval"] for r in rows if r["action"]=="attest"),"effective-approval")
        mat={"generation":gen,"decision":p["decision"],"scope":p["scope"],"expires_at":consume["expires_at"],
             "pairs":{e:{k:val("propose")["by_edge"][e][k] for k in
                      ("technology_selection_reference","selection_receipt_candidate")} for e in EDGE},
             "pairs_sha256":consume["pairs_sha256"],"receipt_sha256":intent["receipt_sha256"]}
        need(digest(mat["pairs"])==mat["pairs_sha256"] and
             val("reconcile")["disposition"]=="IN_WINDOW" and "revoke" not in ev,"receipt-drift")
        keys(body["captures"],EDGE)
        for edge,cap in body["captures"].items():
            keys(cap,("commit","tree","local_auto_sha256","values_sha256"))
            root=val("confirm")["consumers"][edge]["source"]["state"]["root"]
            want=intent["roots"][root]
            need(cap=={"commit":want["commit"],"tree":want["tree"],"local_auto_sha256":done["after_sha256"][root],
                       "values_sha256":digest(body["observed"][edge])},"wrong-observed-target")
        from w1b_r8_projection import check_effective
        checked=check_effective(mat,{e:val("confirm")["consumers"][e]["expected_scope"] for e in EDGE},
                        body["observed"],now_utc=w.stamp(late))
        need(checked is None,"effective-check-refused")
        body={"approval":body["approval"],"observed_sha256":digest(body),"operation_id":body["operation_id"],
              "expires_at":body["expires_at"],"activation":False}
    event={"n":len(rows)+1,"prev":head(rows),"gen":gen,"action":action,"who":uid,"at":w.stamp(now),
           "value":body,"policy_sha256":digest(p)}
    return event,result


def trusted_parents(path, leaf_owner=0):
    for q in [*reversed(path.parents)]:
        st=q.lstat()
        need(stat.S_ISDIR(st.st_mode) and st.st_uid in (0,leaf_owner) and
             not st.st_mode & 0o022,"unsafe-parent")


def auth_doc(name,uid):
    q=BASE/(name+".json")
    trusted_parents(q)
    return document(q,uid)


def pinned(p):
    need(len({os.stat(d,follow_symlinks=False).st_dev for d in (R,W)})==2,"separate-storage")
    for d in (R,W):
        trusted_parents(d/"event",p["reader_uid"]);need(d.is_mount() or d.parent.is_mount(),"retention-mount")
    for rel,expected in p["files"].items():
        path=REPO/rel;trusted_parents(path)
        need(hashlib.sha256(readraw(path,0,20_000_000)).hexdigest()==expected,"installed-source-pin")


def catalogs():
    return (document(REPO/"infra/catalog/dependencies.json")["w1_prod_selection"],
            document(REPO/"infra/catalog/interfaces/contracts.json")["w1_prod_selection"])


@contextmanager
def exclusive():
    trusted_parents(LOCK)
    fd=os.open(LOCK,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and
                              not st.st_mode & 0o002,"lock")
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally: os.close(fd)


def handle(uid,req):
    keys(req,("action","generation","body"))
    action=req["action"];gen=req["generation"];body=req["body"]
    need(type(action) is str and action in ROLE,"unknown-action")
    with exclusive():
        p=auth_doc("registration",0);policy(p);ident(p,uid,action)
        need(os.geteuid()==p["reader_uid"],"service-uid")
        pinned(p);graph,contracts=catalogs();w.reg_view(graph,contracts)
        journal=Journal((R,W),p["reader_uid"]);rows=journal.rows()
        live=lambda:auth_doc("fence",0)
        epoch=live();fence(p,rows,epoch,clock())
        need(epoch["devices"]=={"reader":os.stat(R).st_dev,"witness":os.stat(W).st_dev},"mount-appointment")
        source=lambda name,role:auth_doc(name,p["principals"][role]["uid"])
        v=a=None
        if action in {"observe","confirm","consume","materialize"}:v=source("physical","subject_observer")
        if action in {"authorities","refresh","consume","materialize"}:a=source("authority","authority_observer")
        if action in ("materialize","attest"):
            keys(body,());body=source("grant" if action=="materialize" else "effective","authority_observer")
        def guarded():
            need(auth_doc("registration",0)==p and live()==epoch,"authority-changed")
            if action in {"consume","materialize"}:
                need(raw(source("physical","subject_observer"))==raw(v) and
                     raw(source("authority","authority_observer"))==raw(a),"sources-changed")
            if action in ("materialize","attest"):
                need(source("grant" if action=="materialize" else "effective","authority_observer")==body,"grant-changed")
            t=clock();fence(p,rows,epoch,t);return t
        event,result=decide(p,rows,uid,action,gen,body,graph,contracts,guarded(),v,a)
        if event is None:
            guarded();return result
        final=guarded()
        need(utc(event["at"])<=final,"clock-regressed")
        upper=window(p,final)[1]
        if action not in ("revoke","retire","reconcile"):need(upper<utc(p["end"]),"expired-at-write")
        if action=="consume":need(upper<utc(event["value"]["expires_at"]),"expired-at-consume")
        if action=="reconcile" and event["value"]["disposition"]=="IN_WINDOW":
            need(upper<utc(previous(rows,gen)["consume"]["value"]["expires_at"]),"expired-at-observation")
        if action in ("materialize","attest"):need(upper<utc(body["expires_at"]),"expired-at-spend")
        event["at"]=w.stamp(final)
        journal.append(rows,event)
        # No authority from an append return alone. Subsequent actor opens and
        # compares both retained copies. Never return raw pairs/observations.
        if action!="materialize":return {"action":action,"generation":gen,"event_sha256":digest(event)}
        need(journal.rows()==rows+[event],"post-spend-mismatch")
        def moment():
            current=guarded();lo,hi=window(p,current)
            need(utc(body["not_before"])<=lo and hi<utc(body["expires_at"]) and
                 hi<utc(result[0]["expires_at"]),"expired-during-projection")
            return w.stamp(hi)
        moment()
        import w1_c3_delivery as writer
        need(Path(writer.__file__).resolve()==REPO/"scripts/ci/w1_c3_delivery.py" and
             Path(writer.handoff.__file__).resolve()==REPO/"scripts/local-workflow/handoff.py","writer-origin")
        sums=writer.deliver_c3(*result,now_utc=moment)
        keys(sums,body["roots"]);need(all(w.hexid(x,64) for x in sums.values()),"writer-result")
        moment()
        after={"n":event["n"]+1,"prev":digest(event),"gen":gen,"action":"materialized","who":uid,
               "at":moment(),"value":{"after_sha256":sums,"intent":digest(event)},"policy_sha256":digest(p)}
        journal.append(rows+[event],after)
        return {"action":action,"generation":gen,"after_sha256":sums,"activation":False,
                "status":"PENDING_INDEPENDENT_EFFECTIVE_READBACK"}


def packet(s):
    data=bytearray()
    while True:
        b=s.recv(min(65536,MAX+1-len(data)))
        if not b:break
        data.extend(b);need(len(data)<=MAX,"message-size")
    return w.screen._read(bytes(data))


def listener_identity(registered, actual):
    need(type(registered) is int and 0<registered<2**32-1 and actual==registered,
         "listener-identity")


def protected_listener_path(p):
    uid=os.geteuid();gid=os.getegid()
    listener_identity(p["reader_uid"],uid)
    directory=Path(SOCK).parent
    for ancestor in directory.parents:
        a=ancestor.lstat()
        need(stat.S_ISDIR(a.st_mode) and a.st_uid==0 and not (a.st_mode & 0o022),
             "unprotected-listener-ancestor")
    a=directory.lstat()
    need(stat.S_ISDIR(a.st_mode) and a.st_uid==uid and a.st_gid==gid and gid!=0 and
         stat.S_IMODE(a.st_mode)==0o2750,"unprotected-listener-directory")


def service():
    """Only this registered, non-root process binds and listens. No fd activation."""
    need(sys.platform=="linux" and sys.argv[1:]==["serve"],"service-platform")
    p=auth_doc("registration",0);policy(p);protected_listener_path(p)
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
        # Do not replace or unlink any existing pathname, including after restart.
        previous=os.umask(0o117)
        try:listener.bind(SOCK)
        finally:os.umask(previous)
        node=os.lstat(SOCK)
        need(stat.S_ISSOCK(node.st_mode) and node.st_uid==p["reader_uid"] and
             node.st_gid==os.getegid() and stat.S_IMODE(node.st_mode)==0o660,
             "listener-node")
        listener.listen(16)
        while True:
            con,_=listener.accept()
            with con:
                try:
                    con.settimeout(4)
                    _pid,uid,_gid=struct.unpack("3i",con.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
                    reply={"ok":True,"result":handle(uid,packet(con))}
                except Exception:
                    reply={"ok":False,"status":"STOP_AND_RECONCILE"}
                try:con.sendall(raw(reply))
                except OSError:pass


def client():
    """Unprivileged transport; cannot return input values, impersonate peers or open the journal."""
    try:
        req=w.screen._read(sys.stdin.buffer.read(MAX+1))
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
            s.settimeout(30);s.connect(SOCK)
            policy_doc=auth_doc("registration",0);policy(policy_doc)
            _,server_uid,_=struct.unpack("3i",s.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            listener_identity(policy_doc["reader_uid"],server_uid)
            s.sendall(raw(req));s.shutdown(socket.SHUT_WR);reply=packet(s)
        need(type(reply) is dict and reply.get("ok") is True,"refused")
        print(raw(reply["result"]).decode());return 0
    except Exception:
        print("C3 stopped; independently reconcile before any retry.",file=sys.stderr);return 2


def recover_tail():
    """Operator-only, exact byte completion of one externally certified append.
    No edits/deletes/rollback/new event. Other recovery is offline restoration to
    separately requalified storage. No ordinary receipt or writer runs here.
    """
    p=auth_doc("registration",0);policy(p)
    need(os.geteuid()==p["reader_uid"],"service-uid")
    with exclusive():
        pinned(p)
        d=auth_doc("recovery",0)
        keys(d,("id","not_before","end","policy_sha256","previous_tip","record_sha256","number","from",
                "retention_id","target_device","source_device","independent_decision"))
        need(w.strict_id(d["id"]) and w.strict_id(d["independent_decision"])
             and d["retention_id"]==p["retention_id"] and d["policy_sha256"]==digest(p)
             and type(d["number"]) is int and d["number"]>0 and d["from"] in ("R","W"),"recovery-grant")
        source,target=(R,W) if d["from"]=="R" else (W,R)
        need(d["source_device"]==os.stat(source).st_dev and d["target_device"]==os.stat(target).st_dev,
             "recovery-devices")
        n=d["number"];name=str(n).zfill(16)+".json"
        def reopen():
            early,late=window(p,clock())
            need(auth_doc("recovery",0)==d and utc(d["not_before"])<=early<=late<utc(d["end"]),"recovery-window")
            names=set(os.listdir(target))
            need(names|{name}==set(os.listdir(source)) and len(names)==n-1 and name not in names,"not-single-tail")
            rows=[]
            for i in range(1,n):
                nm=str(i).zfill(16)+".json"
                a=readraw(source/nm,p["reader_uid"]);b=readraw(target/nm,p["reader_uid"])
                need(a==b,"recovery-prefix");r=w.screen._read(a);need(raw(r)==a,"recovery-bytes");rows.append(r)
            coherent(rows);need(head(rows)==d["previous_tip"],"recovery-floor")
            b=readraw(source/name,p["reader_uid"]);v=w.screen._read(b)
            need(raw(v)==b and digest(v)==d["record_sha256"],"recovery-witness")
            coherent(rows+[v]);return rows,v
        rows,v=reopen()
        lo,hi=window(p,clock())
        need(auth_doc("recovery",0)==d and utc(d["not_before"])<=lo<=hi<utc(d["end"]),"recovery-expired")
        Journal((target,),p["reader_uid"]).append(rows,v)
        need(Journal((R,W),p["reader_uid"]).rows()==rows+[v],"post-recovery-readback")
        # The original event stays spent/uncertain. No implicit side effect or redelivery.
        return {"record_sha256":digest(v),"activation":False}


if __name__=="__main__":
    if sys.argv[1:]==["recover-tail"]:print(raw(recover_tail()).decode())
    else:service()
