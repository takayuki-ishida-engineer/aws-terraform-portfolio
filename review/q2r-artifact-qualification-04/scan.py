import hashlib, json, os, resource, shutil, stat, subprocess, sys
from pathlib import Path

sys.path.insert(0,"/mnt/in")
from isolation import check
from sbom_only import validate

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def emit(value):
    print(json.dumps(value),flush=True)
def cut_limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(16_777_216,16_777_216))
    resource.setrlimit(resource.RLIMIT_CPU,(60,60))
iso=check()
cwd=Path("/tmp")
dbwork=Path("/run/dbwork")
spdx=Path("/mnt/fixed-spdx.json")
fixed=json.loads(Path("/mnt/in/scan-expected.json").read_bytes())
mounted_scanner=Path("/mnt/grype")
scanner=Path("/run/scan-exec/grype")
for path in (spdx,mounted_scanner,Path("/mnt/in"),Path("/")):
    if not os.statvfs(path).f_flag & os.ST_RDONLY:
        sys.exit("mount not read-only")
original=spdx.read_bytes()
p=validate(original,fixed["spdx_sha256"])
if not any(x.get("name")==fixed["go_module"] and x.get("versionInfo","").removeprefix("v")==fixed["module_version"] for x in p["packages"]):
    sys.exit("fixed package missing")
negative={"DEB":b"!<arch>\n", "NESTED":b"PK\x03\x04", "RAW_FALLBACK":b'{"spdxVersion":"SPDX-2.3"', "UNKNOWN_PROFILE":b'{"format":"unknown"}',
"WRONG_DIGEST":original+b"\n"}
guards={}
for key,data in negative.items():
    try:
        validate(data,fixed["spdx_sha256"])
    except ValueError as err:
        guards[key]=str(err)
    else:
        sys.exit("forbidden input accepted")
if sha(mounted_scanner)!=fixed["scanner_sha256"] or (cwd/"sbom:").exists():
    sys.exit("scanner identity or fallback path")
emit({"isolation":iso,"guard_rejections":guards,"scanner_launches_for_guard_cases":0})
if os.statvfs(mounted_scanner).f_flag & os.ST_NOEXEC:
    sys.exit("noexec prohibits Scanner execution")
if stat.S_IMODE(mounted_scanner.stat().st_mode) != 0o600:
    sys.exit("unexpected retained file mode")
shutil.copyfile(mounted_scanner,scanner)
if sha(scanner)!=fixed["scanner_sha256"]:
    sys.exit("isolated copy mismatch")
scanner.chmod(0o500)
env={"HOME":"/tmp","TMPDIR":str(dbwork),"GRYPE_DB_CACHE_DIR":str(dbwork/"db"),
"GRYPE_DB_AUTO_UPDATE":"false","GRYPE_CHECK_FOR_APP_UPDATE":"false","GRYPE_DB_VALIDATE_AGE":"true",
"GRYPE_DB_MAX_ALLOWED_BUILT_AGE":"24h"}
args=[str(scanner),"sbom:/mnt/fixed-spdx.json","--from","file","-o","json"]
def run(args, name, override=None, limited=True):
    with (dbwork/(name+".json")).open("wb") as out, (dbwork/(name+".err")).open("wb") as err:
        proc=subprocess.run(args,cwd=cwd,env=env| (override or {}),stdin=subprocess.DEVNULL,
             stdout=out,stderr=err,timeout=100,preexec_fn=cut_limits if limited else None)
    return proc.returncode

cfg=run([str(scanner),"config","--load"],"config")
if cfg:
    sys.exit("config readback failed")
conf=(dbwork/"config.json").read_text()
controls={"auto-update: false","check-for-app-update: false","validate-age: true","max-allowed-built-age: 24h0m0s"}
if not controls <= {line.strip() for line in conf.splitlines()}:
    emit({"config_readback_mismatch":sorted(controls-{line.strip() for line in conf.splitlines()})})
    sys.exit("effective update/age controls mismatch")
# Evaluate only the exact fixed SBOM on the missing-DB case.
def refusal(name,status,parts):
    msg=(dbwork/(name+".err")).read_text(errors="replace").lower()
    return {"exit":status,"expected_reason_match":any(part in msg for part in parts),"reason":"database control" if any(part in msg for part in parts) else "unconfirmed"}

db_arc=dbwork/"db.tar.zst"
with db_arc.open("wb") as dst:
    total=0
    while block:=sys.stdin.buffer.read(1024*1024):
        total+=len(block)
        if total>212364345:
            sys.exit("db transfer exceeded pin")
        dst.write(block)
if total!=212364345 or sha(db_arc)!=fixed["db_archive_sha256"]:
    sys.exit("fixed DB stage digest mismatch")
imported=run([str(scanner),"db","import",str(db_arc)],"import",limited=False)
if imported:
    emit({"db_import_error":(dbwork/"import.err").read_text(errors="replace")[-1600:]})
    sys.exit("DB import failed")
matches=list((dbwork/"db").rglob("vulnerability.db"))
if len(matches)!=1:
    sys.exit("unexpected hydrated DB layout")
db=matches[0]
import_receipt=json.loads(db.with_name("import.json").read_text())
status=run([str(scanner),"db","status","-o","json"],"dbstatus")
raw_status=(dbwork/"dbstatus.json").read_text()
if status or "2026-12-02T06:27:14Z" not in raw_status or "6.1.10" not in raw_status or not import_receipt.get("digest","").startswith("xxh64:"):
    emit({"db_status_exit":status,"db_status_stdout":raw_status[:1000],"db_status_error":(dbwork/"dbstatus.err").read_text(errors="replace")[-1000:]})
    sys.exit("hydrated DB status failed")
hydrated_sha=sha(db)
emit({"upstream_expanded_sha256":fixed["db_sha256"],"hydrated_sha256":hydrated_sha,
      "db_status":"PASS","native_import_digest":import_receipt["digest"],"native_status":json.loads(raw_status)})
db_arc.unlink()
expired=run(args,"expired",{"GRYPE_DB_MAX_ALLOWED_BUILT_AGE":"1s"})
emit({"neg_db_expired":refusal("expired",expired,fixed["expired_db_reason_fragments"])})
def scan(name):
    status=run(args,name)
    if status:
        emit({"scan":name,"exit":status,"error":(dbwork/(name+".err")).read_text(errors="replace")[-1600:]})
        sys.exit("scan failed")
    result=json.loads((dbwork/(name+".json")).read_bytes())
    artifacts=result.get("source",{})
    triples=sorted({(row["artifact"]["name"],row["artifact"]["version"].removeprefix("v"),row["vulnerability"]["id"]) for row in result["matches"]})
    related={v["id"] for row in result["matches"] for v in [row["vulnerability"],*row.get("relatedVulnerabilities",[])]
             if row["artifact"]["name"]==fixed["go_module"] and row["artifact"]["version"].removeprefix("v")==fixed["module_version"]}
    return triples,sorted(related),artifacts.get("type")
first,related,provider=scan("positive")
second,related2,_=scan("repro")
emit({"sbom_match_count":len(first),"target_module_related_ids":related,"expected_advisory_observed":fixed["known_advisory"] in related,
      "match_set_sha256":hashlib.sha256(json.dumps(first).encode()).hexdigest(),"repro_repeat_equal":first==second and related==related2,
      "hydrated_db_digest":hydrated_sha,"hydrated_db_after_scan_sha256":sha(db),"source_type":provider,"scope":"SPDX module matching only"})
