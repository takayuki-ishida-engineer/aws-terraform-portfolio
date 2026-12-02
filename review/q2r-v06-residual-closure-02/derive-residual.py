import gzip,hashlib,importlib.util,json,sys,zipfile
from pathlib import Path
p=Path(__file__).parent
s=importlib.util.spec_from_file_location("checks",p/"receipt-checks.py")
c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
old=Path(sys.argv[1]);previous=Path(sys.argv[2]);jarfile=Path(sys.argv[3])
pins=json.loads((p/"retained-evidence-pins.json").read_text())
def read(scope,rel):
    folder={"old":old,"previous":previous,"current":p}[scope]
    data=(folder/rel).read_bytes()
    c.require(c.digest(data)==pins[scope][rel],"RETAINED_DIGEST")
    return data
def obj(scope,rel):return json.loads(read(scope,rel))
def rows(scope,rel):return [json.loads(s) for s in read(scope,rel).splitlines()]
out={}
prev=obj("old","records/v06-result.json")
catalog=obj("old","records/matching-input-pins.json")
mo={x["case"]:x for x in rows("old","records/matching-results.jsonl") if "case" in x}
out["F06"]={}
for label,ver in (("os-old","1:9.6p1-3ubuntu13.2"),("os-fixed","1:9.6p1-3ubuntu13.3")):
    binding=c.os_subject(read("old",f"match-in/{label}.json"),catalog[label],ver)
    match=mo[label]
    c.require(match["subject_sha256"]==binding["capture_sha256"] and match["scope"]=="fixed_sbom_only" and match["exit"]==0,"OS_SCAN_BOUNDARY")
    hit=any(m["name"]=="openssh-server" and m["version"]==ver and
        "CVE-2024-6387" in [m["id"],*m["aliases"]] for m in match["matches"])
    c.require(hit==(label=="os-old"),"OS_EXPECTED_FINDING")
    out["F06"][label]=binding|{"expected_cve_detected":hit}
scope=obj("previous","records/jar-plan.json")
with jarfile.open("rb") as f: sha=hashlib.file_digest(f,"sha256").hexdigest()
c.require(sha==scope["digest_lenses_zip"],"OUTER_PLUGIN_DIGEST")
with zipfile.ZipFile(jarfile) as z,z.open(scope["lenses_member"]) as f:
    c.require(z.getinfo(scope["lenses_member"]).file_size==scope["member_bytes"],"JAR_MEMBER_SIZE")
    sh=hashlib.file_digest(f,"sha256").hexdigest()
witness={"member_path":scope["lenses_member"],"member_sha256":scope["member_sha256"],"opened_member_sha256":sh}
sbom=gzip.decompress(read("previous","jar-match-in/lenses.json.gz"))
record=obj("previous","records/jar-catalog-result.json")["lenses"]
pack=[x for x in json.loads(sbom)["artifacts"] if x["purl"]=="pkg:maven/org.xerial.snappy/snappy-java@1.1.10.7"]
c.require(len(pack)==1 and len(pack[0]["locations"])>0,"JAR_PACKAGE_WITNESS")
out["F07"]={"opaque_outer_zip_sha256":sha,"witness":witness,"located":[c.nested_location(sbom,record["sha256"],loc,witness)
          for loc in pack[0]["locations"]],"new_scans":0}
syft=gzip.decompress(read("previous","match-in/cosign.json.gz"))
receipts=obj("previous","records/catalog-result.json")
c.require(c.digest(syft)==receipts["cosign"]["sha256"],"COSIGN_CAPTURE")
gaps=[]
for package,ver,vid in prev["spdx_overlap"]["spdx_only"]:
    raw=Path(sys.argv[1],"inputs",vid+".json").read_bytes()
    from_old=next(x for x in obj("old","records/symbol-delta.json") if x["tuple"]==[package,ver,vid])
    c.require(c.digest(raw)==from_old["advisory_sha256"],"OFFICIAL_ADVISORY_DIGEST")
    a=json.loads(raw)
    packages=[x for x in json.loads(syft)["artifacts"] if x["name"]==package and x["version"].removeprefix("v")==ver]
    c.require(len(packages)==1 and a["id"]==vid,"COMPONENT_UNIQUE")
    checks=c.affected_symbol_rules(a,package,packages[0]["metadata"]["symbols"])
    gaps.append({"tuple":[package,ver,vid],"source_sha256":c.digest(raw),"requirements":checks})
c.require(len(gaps)==4 and not any(k["intersects"] for x in gaps for k in x["requirements"]),"SPDX_DELTA")
out["F08"]=gaps
ax=rows("current","axios-match-results.jsonl")
run=next(x for x in ax if x.get("case")=="axios")
expect=obj("current","axios-expected.json")
rawcat=obj("current","new-catalog-receipts.json")
cap=next(x for x in rawcat if x["case"]=="axios")
c.require(c.executed_db(run,expect["db"]),"AXIOS_DB")
c.require(run["subject_sha256"]==cap["capture_sha256"] and cap["exit"]==0 and cap["used_catalogers"]["used"]==["javascript-package-cataloger"],"AXIOS_CAPTURE")
rule=expect["planned_matches"]["axios"]
expected=[x for x in run["matches"] if (x["name"],x["version"],x["purl"])==(rule["name"],rule["version"],rule["purl"]) and
          set([x["id"],*x["aliases"]])&set(rule["advisory"])]
c.require(bool(expected),"AXIOS_FINDING")
out["F09"]={"axios":"PASS in current measured scope","historical":"DB stage age and fixed execution source retained. Per-case timestamps and emitted effective-config receipt absent in earlier runs.","current_receipt":{k:run[k] for k in ("observed_utc","archive_sha256","hydrated_sha256","effective_offline","elapsed_db_age_seconds")}}
out["F10"]={}
for row in rows("previous","records/match-result.jsonl"):
    if row.get("case") in ("grype","cosign","python"):
        out["F10"][row["case"]]=c.repeated_receipt(row,2)
for n in ("os-old","os-fixed","pyjwt"):
    out["F10"][n]=c.repeated_receipt(mo[n],2)
c.require(len(out["F10"])==6,"REPRO_SCOPE")
result=[]
for r in prev["cases"]:
    v=r["status"]
    if r["case"]=="COV-ACTION":v="PASS"
    result.append({"case":r["case"],"previous_status":r["status"],"supplement":v})
status = int(any(r["supplement"]!="PASS" for r in result))
print(json.dumps({"gate":"HOLD" if status else "REVIEWABLE","exit":status,"cases":result,"axios_matching_tuple":expected,"checks":out,
  "remaining":{"COV-OCI":"actual subject known absolute entry fails unchanged guard; synthetic result is not real coverage",
               "COV-OS":"no real Karpenter RPM NEVRA or WAL completion evidence"}},indent=2))
sys.exit(status)
