import gzip,hashlib,json,os,resource,shutil,stat,subprocess,sys
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,"/mnt/in")
from isolation import check
from closure_harness import validate_subject,validate_syft_json
iso=check()
w=Path("/run/dbwork")
i=Path("/mnt/in")
cfg=json.loads((i/"match-expected.json").read_bytes())
catalog=json.loads((i/"catalog-result.json").read_bytes())
if set(catalog)!=set(cfg["repeat"]):
    sys.exit("exact candidate set mismatch")
for mount in (i,Path("/mnt/grype"),Path("/")):
    if not os.statvfs(mount).f_flag & os.ST_RDONLY:
        sys.exit("mutable input")
if (Path("/tmp")/"sbom:").exists() or os.statvfs("/mnt/grype").f_flag & os.ST_NOEXEC:
    sys.exit("isolation boundary")
for n,m in catalog.items():
    file=i/(n+".json.gz")
    validate_subject(file,m["gzip_sha256"])
    with gzip.open(file,"rb") as stream:
        raw=stream.read(60_000_001)
    val=validate_syft_json(raw,m["sha256"],m["source_name"])
    if len(val["artifacts"])!=m["packages"] or {x["foundBy"] for x in val["artifacts"]}!=set(m["catalogers"]):
        sys.exit("fixed SBOM package coverage")
    (w/(n+".json")).write_bytes(raw)
db=cfg["db"]
age=(datetime.now(timezone.utc)-datetime.fromisoformat(db["built"])).total_seconds()
if not 0<=age<86400:
    sys.exit("expired DB")
scanner=Path("/run/scan-exec/grype")
expected_scanner="322a7839c1c9f6c1b6ac0aa6b61a7d94139b7f24780b82a05b63caab56d4286b"
shutil.copyfile("/mnt/grype",scanner)
validate_subject(scanner,expected_scanner)
if stat.S_IMODE(Path("/mnt/grype").stat().st_mode)!=0o600:
    sys.exit("retained mode mismatch")
scanner.chmod(0o500)
env={"HOME":"/tmp","TMPDIR":str(w),"GRYPE_DB_CACHE_DIR":str(w/"db"),"GRYPE_DB_AUTO_UPDATE":"false",
     "GRYPE_CHECK_FOR_APP_UPDATE":"false","GRYPE_DB_VALIDATE_AGE":"true","GRYPE_DB_MAX_ALLOWED_BUILT_AGE":"24h"}
def output_limit():
    resource.setrlimit(resource.RLIMIT_FSIZE,(16777216,16777216))
def call(name,args,timeout=110,limit=True):
    out=w/(name+".out")
    err=w/(name+".err")
    with out.open("wb") as a,err.open("wb") as b:
        sub=subprocess.run([str(scanner),*args],env=env,cwd="/tmp",stdin=subprocess.DEVNULL,
            stdout=a,stderr=b,timeout=timeout,preexec_fn=output_limit if limit else None)
    if sub.returncode!=0:
        raise ValueError(name+" command failed: "+err.read_text(errors="replace")[-500:])
    return out.read_bytes()
controls=call("config",["config","--load"]).decode()
if not {"auto-update: false","check-for-app-update: false","validate-age: true","max-allowed-built-age: 24h0m0s"} <= {x.strip() for x in controls.splitlines()}:
    sys.exit("effective configuration")
arc=w/"source.tar.zst"
size=0
with arc.open("wb") as f:
    while b:=sys.stdin.buffer.read(1024*1024):
        size+=len(b)
        if size>db["bytes"]:
            sys.exit("unexpected DB size")
        f.write(b)
validate_subject(arc,db["archive_sha256"])
if size!=db["bytes"]:
    sys.exit("DB input size")
call("import",["db","import",str(arc)],timeout=130,limit=False)
native=json.loads(call("status",["db","status","-o","json"]))
dbfile=w/"db/6/vulnerability.db"
if not native["valid"] or native["built"]!=db["built"] or native["schemaVersion"]!=db["schema"]:
    sys.exit("DB activation status")
validate_subject(dbfile,db["file_after_hydration_sha256"])
arc.unlink()
print(json.dumps({"db":native,"age_seconds":int(age),"isolation":iso,"raw_artifact_mounts":0}),flush=True)
failed=[]
for n,k in cfg["repeat"].items():
    try:
        uri="sbom:"+str(w/(n+".json"))
        if uri not in cfg["fixed_schemes"]:
            raise ValueError("not a pinned invocation")
        totals=[]
        for j in range(k):
            subject=w/(n+".json")
            validate_subject(subject,catalog[n]["sha256"])
            rows=json.loads(call(n+str(j),[uri,"--from","file","-o","json"]))["matches"]
            triples=sorted({(m["artifact"]["name"],m["artifact"]["version"].removeprefix("v"),
                            m["vulnerability"]["id"]) for m in rows})
            aliases={v["id"] for m in rows for v in [m["vulnerability"],*m.get("relatedVulnerabilities",[])]}
            totals.append(triples)
        matched=set(cfg["expected_ids"].get(n,[]))<=aliases
        equal=all(x==totals[0] for x in totals)
        print(json.dumps({"case":n,"triples":totals[0],"expected_ids_present":matched,
                          "repeat_equal":equal,"repetitions":k,"status":"PASS" if matched and equal else "FAIL"}),flush=True)
        if not matched or not equal:
            failed.append(n)
    except Exception as e:
        failed.append(n)
        print(json.dumps({"case":n,"status":"FAIL","error":str(e)}),flush=True)
validate_subject(dbfile,db["file_after_hydration_sha256"])
sys.exit(bool(failed))
