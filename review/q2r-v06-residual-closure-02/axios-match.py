import hashlib,json,os,resource,shutil,sqlite3,stat,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,"/mnt/in")
from isolation import check
iso=check()
i=Path("/mnt/in")
work=Path("/run/dbwork")
plan=json.loads((i/"acceptance-matrix.json").read_bytes())
dbpin=plan["db"]
def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def emit(row):
    print(json.dumps(row),flush=True)
if not all(os.statvfs(p).f_flag & os.ST_RDONLY for p in (i,Path("/"),Path("/mnt/grype"))):
    sys.exit("mutable Grype input")
age=(datetime.now(timezone.utc)-datetime.fromisoformat(dbpin["built"])).total_seconds()
if not 0<=age<86400:
    sys.exit("fixed DB unavailable by age")
retained=Path("/mnt/grype")
tool=Path("/run/scan-exec/grype")
if os.statvfs(retained).f_flag & os.ST_NOEXEC or stat.S_IMODE(retained.stat().st_mode)!=0o600:
    sys.exit("retained Scanner mode")
shutil.copyfile(retained,tool)
if sha(tool)!="322a7839c1c9f6c1b6ac0aa6b61a7d94139b7f24780b82a05b63caab56d4286b":
    sys.exit("tool pin mismatch")
tool.chmod(0o500)
env={"HOME":"/tmp","TMPDIR":str(work),"GRYPE_DB_CACHE_DIR":str(work/"db"),"GRYPE_DB_AUTO_UPDATE":"false",
     "GRYPE_CHECK_FOR_APP_UPDATE":"false","GRYPE_DB_VALIDATE_AGE":"true","GRYPE_DB_MAX_ALLOWED_BUILT_AGE":"24h"}
def limit():
    resource.setrlimit(resource.RLIMIT_FSIZE,(16777216,16777216))
def call(name,args,limited=True):
    out=work/(name+".out")
    err=work/(name+".err")
    with out.open("wb") as a, err.open("wb") as b:
        run=subprocess.run([str(tool),*args],cwd="/tmp",env=env,stdin=subprocess.DEVNULL,
                           stdout=a,stderr=b,timeout=130,preexec_fn=limit if limited else None)
    return run.returncode,out.read_bytes(),err.read_text(errors="replace")[-1500:]
arc=work/"db.tar.zst"
size=0
with arc.open("wb") as f:
    while block:=sys.stdin.buffer.read(1024*1024):
        size+=len(block)
        if size>dbpin["bytes"]:
            sys.exit("oversized DB")
        f.write(block)
if size!=dbpin["bytes"] or sha(arc)!=dbpin["sha256"]:
    sys.exit("DB pin mismatch")
code,_,err=call("import",["db","import",str(arc)],False)
if code:
    sys.exit("DB import failed "+err)
arc.unlink()
db=work/"db/6/vulnerability.db"
if sha(db)!=dbpin["hydrated_sha256"]:
    sys.exit("hydrated DB pin")
code,d,_=call("config",["config","--load"])
if code or not {"auto-update: false","check-for-app-update: false","validate-age: true","max-allowed-built-age: 24h0m0s"}<={x.strip() for x in d.decode().splitlines()}:
    sys.exit("effective update or age controls failed")
sql="""SELECT DISTINCT v.name,v.provider_id,p.name,p.ecosystem,o.name,o.major_version,o.minor_version,o.codename
FROM vulnerability_handles v
JOIN affected_package_handles a ON a.vulnerability_id=v.id
JOIN packages p ON p.id=a.package_id
LEFT JOIN operating_systems o ON o.id=a.operating_system_id
WHERE v.name IN (?,?) AND p.name IN ('axios')
ORDER BY v.name,v.provider_id,p.name,o.major_version,o.minor_version"""
with sqlite3.connect("file:"+str(db)+"?mode=ro&immutable=1",uri=True) as cx:
    rows=cx.execute(sql,("CVE-2026-67320","GHSA-gcfj-64vw-6mp9")).fetchall()
    aliases=cx.execute("SELECT name,alias FROM vulnerability_aliases WHERE name IN (?,?) OR alias IN (?,?)",
      ("CVE-2026-67320","GHSA-gcfj-64vw-6mp9","CVE-2026-67320","GHSA-gcfj-64vw-6mp9")).fetchall()
emit({"phase":"DB_NAMESPACE_READY","isolation":iso,"db_age_seconds":int(age),"provider_rows":rows,"aliases":aliases,
      "expanded_sha256":dbpin["hydrated_sha256"]})
marker=i/"input-pins.json"
stop=time.monotonic()+460
while not marker.exists() and time.monotonic()<stop:
    time.sleep(1)
if not marker.exists():
    sys.exit("candidate SBOMs not staged")
pins=json.loads(marker.read_bytes())
if set(pins)!=set(plan["scheduled_new_outputs"]):
    sys.exit("candidate label set mismatch")
failed=[]
for label in plan["scheduled_new_outputs"]:
    path=i/(label+".json")
    expected=plan["planned_matches"][label]
    if not path.is_file() or len(path.read_bytes())>9_000_000 or sha(path)!=pins[label]:
        sys.exit("fixed SBOM mismatch")
    obj=json.loads(path.read_bytes())
    if label=="spdx":
        if obj.get("spdxVersion")!="SPDX-2.3" or pins[label]!=expected["exact_expected_sha256"]:
            sys.exit("fixed SPDX mismatch")
    elif (obj.get("descriptor",{}).get("name"),obj.get("schema",{}).get("version"))!=("syft","16.1.13") or not obj.get("artifacts"):
        sys.exit("unsupported Syft profile")
    else:
        expected_names=[x for x in obj["artifacts"] if x["name"].lower()==expected["name"] and x["version"]==expected["version"]]
        if not expected_names:
            sys.exit("expected package identity absent")
        if label.startswith("os-") and (obj.get("distro",{}).get("id"),obj.get("distro",{}).get("versionID"),obj.get("distro",{}).get("versionCodename"))!=("ubuntu","24.04","noble"):
            sys.exit("OS distribution identity")
    if (Path("/tmp")/"sbom:").exists() or (datetime.now(timezone.utc)-datetime.fromisoformat(dbpin["built"])).total_seconds()>=86400:
        sys.exit("fallback path or expired DB")
    count=1
    histories=[]
    for j in range(count):
        code,raw,err=call(label+str(j),["sbom:"+str(path),"--from","file","-o","json"])
        if code:
            failed.append(label)
            emit({"case":label,"exit":code,"status":"FAIL","error":err})
            break
        obj=json.loads(raw)
        items=[]
        for m in obj["matches"]:
            a=m["artifact"]
            v=m["vulnerability"]
            items.append({"name":a["name"],"version":a["version"],"purl":a.get("purl"),"id":v["id"],
                          "aliases":sorted(x["id"] for x in m.get("relatedVulnerabilities",[]))})
        histories.append(sorted(items,key=lambda x:json.dumps(x,sort_keys=True)))
    if len(histories)!=count:
        continue
    items=histories[0]
    repeat=all(items==h for h in histories)
    if label=="spdx":
        matched=len({(x["name"],x["version"].removeprefix("v"),x["id"]) for x in items})==expected["expected_prior_tuple_count"]
    else:
        found=any(x["name"].lower()==expected["name"] and x["version"]==expected["version"] and
                  (not expected.get("purl") or x["purl"]==expected["purl"]) and
                  bool(set([x["id"],*x["aliases"]]) & set(expected["advisory"])) for x in items)
        matched=found==expected["expect"]
    emit({"case":label,"exit":0,"elapsed_db_age_seconds":int((datetime.now(timezone.utc)-datetime.fromisoformat(dbpin["built"])).total_seconds()),"observed_utc":datetime.now(timezone.utc).isoformat(),"archive_sha256":dbpin["sha256"],"hydrated_sha256":sha(db),"effective_offline":{"network":iso["network"],"app_auto_update":False,"db_auto_update":False,"validate_age":True,"max_age_hours":24},"scope":"fixed_sbom_only","subject_sha256":pins[label],"status":"PASS" if matched and repeat else "FAIL",
          "matches":items,"repeat_equal":repeat,"repetitions":count,"catalog_coverage":True})
    if not matched or not repeat: failed.append(label)
if sha(db)!=dbpin["hydrated_sha256"]:
    sys.exit("DB changed")
sys.exit(bool(failed))
