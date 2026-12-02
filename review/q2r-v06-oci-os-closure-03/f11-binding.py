"""F11: join already measured axios evidence without re-running a scanner."""
import base64,hashlib,json,re,sys,tarfile
from datetime import datetime
from pathlib import Path

def sha(x):return hashlib.sha256(x).hexdigest()
def require(flag,code):
    if not flag:
        raise ValueError(code)
def sole(items,code):
    require(len(items)==1,code)
    return items[0]
def join_metadata(binding, official_meta, package_capture, capture_receipt, match, expected):
    require(sha(official_meta)==binding["package_json_sha256"],"PACKAGE_METADATA_DIGEST")
    require((json.loads(official_meta)["name"],json.loads(official_meta)["version"])==("axios","1.16.0"),"PACKAGE_METADATA_IDENTITY")
    digest=sha(package_capture)
    require(digest==capture_receipt["capture_sha256"]==match["subject_sha256"],"SBOM_BINDING")
    require(capture_receipt["case"]==match["case"]=="axios" and capture_receipt["exit"]==match["exit"]==0 and
            match["scope"]=="fixed_sbom_only" and match["repetitions"]==1,"EXECUTION_BINDING")
    o=json.loads(package_capture)
    cfg=o["descriptor"]["configuration"]
    cat=cfg["catalogers"]
    allow=["javascript-package-cataloger"]
    require(o["descriptor"]["version"]=="1.57.2" and o["source"]["type"]=="directory" and
            capture_receipt["source"]=="dir:/mnt/axios" and cfg["archive"]["max-depth"]==0 and
            cat==capture_receipt["used_catalogers"] and cat["used"]==allow and cat["requested"]["default"]==allow and
            {"deb-archive-cataloger","file"}<=set(cat["requested"]["removal"]),"EFFECTIVE_CATALOGER")
    a=sole(o["artifacts"],"PACKAGE_UNIQUE")
    ep=expected["planned_matches"]["axios"]
    ident=(ep["name"],ep["version"],ep["purl"])
    require((a["name"],a["version"],a["purl"])==ident and a["foundBy"]==allow[0] and
            any(loc["accessPath"]=="/package.json" for loc in a["locations"]),"PACKAGE_LOCATION")
    f=[x for x in match["matches"] if (x["name"],x["version"],x["purl"])==ident and
       set([x["id"],*x.get("aliases",[])])&set(ep["advisory"])]
    require(bool(f),"ADVISORY_MATCH")
    db=expected["db"]
    elapsed=(datetime.fromisoformat(match["observed_utc"])-datetime.fromisoformat(db["built"])).total_seconds()
    require(0<=elapsed<86400 and int(elapsed)==match["elapsed_db_age_seconds"] and
       (match["archive_sha256"],match["hydrated_sha256"])==(db["sha256"],db["hydrated_sha256"]),"EXECUTION_DB")
    require(match["effective_offline"]=={"network":"none","app_auto_update":False,"db_auto_update":False,
          "validate_age":True,"max_age_hours":24},"OFFLINE_GATE")
    return {"capture_sha256":digest,"matches":f,"effective_cataloger":cat,"executed_utc":match["observed_utc"]}

def main(previous,action):
    rec=previous/"records"; binding=json.loads((rec/"axios-bundle-binding.json").read_bytes())
    require(binding["action"]=="hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e"
            and binding["entrypoint"]=="dist/index.js" and binding["module"]==7269,"BUNDLE_ACTION")
    identity=json.loads((rec/"action-git-tree-binding.json").read_bytes())
    require({x["path"] for x in identity}=={"action.yml","dist/index.js","package-lock.json"},"BUNDLE_PATHS")
    for row in identity:
        b=(action/row["path"]).read_bytes()
        git=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
        require(sha(b)==row["sha256"] and git==row["git_blob"] and len(b)==row["size"],"BUNDLE_GIT_BLOB")
    d=(action/"dist/index.js").read_bytes()
    require(sha(d)==binding["bundle_sha256"] and binding["blob"]=="22e9073ce92922b73befce7551cd3e4e594026c4","FIXED_BUNDLE")
    m=sole(re.findall(rb"(?ms)^/\*\*\*/ 7269:\n(.*?)(?=^/\*\*\*/ [0-9]+:)",d),"MODULE_UNIQUE")
    require(sha(m)==binding["module_sha256"],"MODULE_DIGEST")
    lock=json.loads((action/"package-lock.json").read_bytes())["packages"]["node_modules/axios"]
    a=(previous/"inputs/axios-1.16.0.tgz")
    b=a.read_bytes()
    require(sha(b)==binding["archive_sha256"] and len(b)==binding["archive_size"] and
        lock["integrity"]==binding["npm_integrity"]=="sha512-"+base64.b64encode(hashlib.sha512(b).digest()).decode()
        and lock["resolved"]==binding["npm_url"] and lock["version"]=="1.16.0","OFFICIAL_PACKAGE")
    with tarfile.open(a,"r:gz") as arc:
        meta=arc.extractfile("package/package.json").read()
        implementation=arc.extractfile("package/dist/node/axios.cjs").read()
    code=b"".join(implementation.splitlines(keepends=True)[15:]).rstrip(b"\r\n")
    require(sha(code)==binding["common_body_sha256"] and len(code)==binding["common_bytes"] and m.count(code)==1,
            "EXECUTABLE_BUNDLE_BODY")
    capture=sole([x for x in json.loads((rec/"new-catalog-receipts.json").read_bytes()) if x["case"]=="axios"],"CAPTURE_UNIQUE")
    match=sole([v for s in (rec/"axios-match-results.jsonl").read_bytes().splitlines()
               for v in [json.loads(s)] if v.get("case")=="axios"],"MATCH_UNIQUE")
    plan=json.loads((rec/"axios-expected.json").read_bytes())
    result=join_metadata(binding,meta,(previous/"match-in/axios.json").read_bytes(),capture,match,plan)
    print(json.dumps({"F11":"PASS","scope":"Retained Bundle-bound official metadata only",**result,"new_scanner_runs":0,
         "direct_bundle_cataloging":False,"git_tree_receipt":identity,"package_json_sha256":sha(meta),
         "binding_receipt_sha256":sha((rec/"axios-bundle-binding.json").read_bytes()),
         "capture_receipt_sha256":sha((rec/"new-catalog-receipts.json").read_bytes()),
         "matching_receipt_sha256":sha((rec/"axios-match-results.jsonl").read_bytes())},indent=2))

if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
