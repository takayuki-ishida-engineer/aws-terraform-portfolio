"""Recompute current and retained findings and case statuses from pinned evidence."""
import gzip,hashlib,importlib.util,json,sys
from pathlib import Path
p=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("adjudicator",p/"adjudicator.py")
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
roots={"previous":Path(sys.argv[1]),"current":p,"prior":Path(sys.argv[2])}
pins=json.loads((p/"evidence-pins.json").read_text())
def fixed(role,name):
    return a.read_fixed(roots[role]/name,pins[role][name])
def obj(role,name):
    return json.loads(fixed(role,name))
def rows(role,name):
    return [json.loads(s) for s in fixed(role,name).splitlines()]
def sha(x):return hashlib.sha256(x).hexdigest()
plan=obj("current","acceptance-matrix.json")
rules=obj("current","retained-match-rules.json")
m=rows("current","matching-results.jsonl")
if m[0]["phase"]!="DB_NAMESPACE_READY" or m[0]["expanded_sha256"]!=plan["db"]["hydrated_sha256"] or m[0]["isolation"]["network"]!="none":
    raise a.EvidenceError("DB_SCOPE")
measured=a.group(m[1:],plan["scheduled_new_outputs"])
expected=obj("current","matching-input-pins.json")
for n,row in measured.items():
    if row["exit"]!=0 or row["scope"]!="fixed_sbom_only" or row["subject_sha256"]!=expected[n]:
        raise a.EvidenceError("EXECUTION_BINDING")
catalog=obj("current","catalog-receipts.json")
actual_scope=obj("current","current-cataloger-scope.json")
calibrations={}
for label in ("os-old","os-fixed","pyjwt"):
    r=plan["planned_matches"][label]
    record=catalog[label]
    pkg=record["artifacts"][0]
    config=actual_scope[label]
    allow=["dpkg-db-cataloger"] if label.startswith("os-") else ["python-installed-package-cataloger"]
    a.catalog_scope({"artifacts":record["artifacts"],"descriptor":{"configuration":{
        "catalogers":config["catalogers"],"archive":{"max-depth":config["archive_depth"]}}}},allow)
    if record["sha256"]!=config["sha256"]:
        raise a.EvidenceError("CATALOG_SCOPE_SUBJECT")
    identity=r.get("purl")
    if label.startswith("os-"):
        x=pkg["metadata"]; d=record["distro"]
        if (pkg["type"],x["package"],x["source"],x["sourceVersion"],x["architecture"],d["id"],d["versionID"],d["versionCodename"])!=(
            "deb","openssh-server","openssh",r["version"],"amd64","ubuntu","24.04","noble"):
            raise a.EvidenceError("OS_IDENTITY")
        identity="deb:ubuntu:24.04:noble:amd64:openssh-server:openssh"
        for match in measured[label]["matches"]:
            if (match["name"],match["version"])==(x["package"],x["version"]):
                match["identity"]=identity
    if (pkg["name"],pkg["version"])!=(r["name"],r["version"]) or record["sha256"]!=expected[label]:
        raise a.EvidenceError("CATALOG_BINDING")
    calibrations[label]=a.match_case(measured[label],expected[label],[{**r,"identity":identity}])
ret=rows("previous","records/match-result.jsonl")
jars=rows("previous","records/jar-match-result.jsonl")
before=a.group(ret[1:],("grype","cosign","python","os"))
jr=a.group(jars[1:],("glue","lenses"))
controls={}
ret_results={}
for label in ("grype","cosign","python","glue","lenses"):
    directory="jar-match-in" if label in jr else "match-in"
    sbom=json.loads(gzip.decompress(fixed("previous",f"{directory}/{label}.json.gz")))
    receipt=obj("previous","records/jar-catalog-result.json" if label in jr else "records/catalog-result.json")[label]
    if sha(gzip.decompress(fixed("previous",f"{directory}/{label}.json.gz")))!=receipt["sha256"]:
        raise a.EvidenceError("RETAINED_CATALOG_BINDING")
    if label in jr:
        allow=["java-archive-cataloger"]
    elif label=="python":
        allow=["python-installed-package-cataloger"]
    else:
        allow=["go-module-binary-cataloger"]
    controls[label]=a.catalog_scope(sbom,allow)
    if label=="python":
        ret_results[label]=a.zero_control(before[label],len(sbom["artifacts"]))
        continue
    r=jr.get(label,before.get(label))
    parsed=a.join_retained(r,sbom)
    # PASS rows only occur after successful CLI completion inside the fixed old
    # matcher. Check the prior measured status as well as its raw tuple conditions.
    if r["status"]!="PASS":
        raise a.EvidenceError("RETAINED_EXECUTION")
    ret_results[label]=a.match_case({"exit":0,"scope":"fixed_sbom_only","subject_sha256":receipt["sha256"],"matches":parsed},
                 receipt["sha256"],rules[label])
    ret_results[label+"-locations"]={q["name"]:q["locations"] for q in sbom["artifacts"]
                 if q["name"]==rules[label][0]["name"]}
def tuples(items):
    return {(x["name"],a.norm(x["version"]),x["id"]) for x in items}
left=tuples(measured["spdx"]["matches"])
right={(n,a.norm(v),i) for n,v,i in before["cosign"]["triples"]}
prior_go=obj("previous","records/go-sbom-comparison.json")
prior_spdx=next(r for r in rows("prior","records/scan-results.jsonl") if "sbom_match_count" in r)
existing_sort=sorted({(x["name"],x["version"].removeprefix("v"),x["id"]) for x in measured["spdx"]["matches"]})
if sha(json.dumps(existing_sort).encode())!=prior_spdx["match_set_sha256"] or prior_go["common_purl_count"]!=255:
    raise a.EvidenceError("PRIOR_SPDX_BINDING")
prior_neg=next(r["neg_db_missing"] for r in rows("prior","records/scan-pre-hydration-results.jsonl") if "neg_db_missing" in r)
expired=next(r["neg_db_expired"] for r in rows("prior","records/scan-results.jsonl") if "neg_db_expired" in r)
oci=obj("current","oci-layout-result.json")
oci_ro=obj("current","oci-readback.json")
if not oci_ro["readonly"] or oci_ro["verified_blobs"]!=6 or oci_ro["container_image_launches"]!=0:
    raise a.EvidenceError("OCI_READBACK")
syms=obj("current","symbol-delta.json")
syms_ok={tuple(x["tuple"]) for x in syms}==left-right and all(not x["required_import_and_symbol_seen"] for x in syms)
status={
"COV-GO":"PASS" if ret_results["grype"] and ret_results["cosign"] else "FAIL",
"COV-OS":"PARTIAL" if calibrations["os-old"] and calibrations["os-fixed"] else "FAIL",
"COV-PY":"PASS" if ret_results["python"] and calibrations["pyjwt"] else "FAIL",
"COV-ACTION":"HOLD",
"COV-JAR":"PASS" if ret_results["glue"] and ret_results["lenses"] else "FAIL",
"COV-OCI":"HOLD" if oci.get("path_errors") and oci["cataloging_allowed"] is False else "NOT_TESTED",
"COV-SBOM":"PASS" if left and right and len(left)==9 and syms_ok else "FAIL",
"NEG-INPUT":"PASS" if all(obj("previous","records/v06-final-result.json")["cases"][7]["prelaunch_controls"].values()) else "FAIL",
"NEG-DB-MISSING":"PASS" if prior_neg["exit"]!=0 and prior_neg["expected_reason_match"] else "FAIL",
"NEG-DB-EXPIRED":"PASS" if expired["exit"]!=0 and expired["expected_reason_match"] else "FAIL",
"REPRO":"PASS" if all(before[n]["repeat_equal"] and before[n]["repetitions"]==2 for n in ("grype","cosign","python"))
             and all(measured[n]["repeat_equal"] and measured[n]["repetitions"]==2 for n in calibrations) else "FAIL"}
cases=[{"case":k,"status":status[k],"contract":plan["cases"][k]["contract"]} for k in plan["cases"]]
outcome=a.outcome(cases,list(plan["cases"]))
print(json.dumps({"gate":"HOLD" if outcome else "REVIEWABLE","exit":outcome,"cases":cases,"positive_calibrations":calibrations,
  "retained_checks":ret_results,"effective_catalogers":controls,"spdx_overlap":{"common_purls":255,"common":sorted(left&right),
  "spdx_only":sorted(left-right),"syft_only":sorted(right-left)}},indent=2))
sys.exit(outcome)
