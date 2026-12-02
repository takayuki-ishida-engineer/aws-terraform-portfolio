import hashlib, json, subprocess, tarfile
from pathlib import Path, PurePosixPath

ledger_path=Path("records/chart-oci-ledger.json")
rows=json.loads(ledger_path.read_text())
orig=Path("/workspace/scratch/b02-b03-wp01.1874mu/originals")
retained={"ba0b5e555e79abb2254e89ecea9aad318b7f2061644413003f2af045ae29dbd0":"karpenter.published.tgz",
          "2ff16945fb0a951439b53f394488d783bfe8c8642453f3796b428a2c5372e069":"karpenter-crd.published.tgz"}
git=["git","--git-dir=/workspace/scratch/q2r-codex-handover-02.IxEUTd/candidate.git"]
impl="01b6166410ef28b90b7ee51310d976c3b19f0dac"
files=subprocess.check_output([*git,"ls-tree","-r","--name-only",impl],text=True).splitlines()
selected=[x for x in files if x.endswith("/m2a-selection.json") or x=="scripts/supply-chain/m2a-image-contract.json"]
bindings=[]
for path in selected:
    b=subprocess.check_output([*git,"show",impl+":"+path])
    x=json.loads(b)
    bindings.append({"path":path,"sha256":hashlib.sha256(b).hexdigest(),"fu":x.get("fu"),
         "status":x.get("status"),"install":x.get("install"),"chart_blob_sha256":x.get("chart_blob_sha256"),
         "rendered_manifest_sha256":x.get("rendered_manifest_sha256"),
         "new_image_digest_population":sum(y.get("digest") is not None for y in x.get("new_images",{}).values())})
Path("records/implementation-artifact-bindings.json").write_text(json.dumps(
    {"implementation":impl,"tree":subprocess.check_output([*git,"rev-parse",impl+"^{tree}"],text=True).strip(),
     "bindings":bindings,"note":"Architecture/FU references are conditional. No release authorization or hash pin is inferred from these drafts."},
    indent=2)+"\n")
def check_archive(file):
    seen=set()
    out={"safe_member_listing":True,"license_notice_members":[],"crd_candidate_members":[],"nested_archives":[]}
    with tarfile.open(file,"r:gz") as tar:
        for entry in tar:
            p=PurePosixPath(entry.name)
            if p.is_absolute() or ".." in p.parts or entry.name in seen or not (entry.isfile() or entry.isdir()):
                raise ValueError("unsafe chart member")
            seen.add(entry.name)
            if len(seen)>20000 or entry.size>25_000_000:
                raise ValueError("chart archive exceeds inspection bound")
            if not entry.isfile():
                continue
            cases = []
            if p.name.upper().startswith(("LICENSE","NOTICE","COPYING")):
                cases.append("license_notice_members")
            if "crds" in p.parts or ("crd" in p.name.lower() and p.suffix in (".yaml",".yml")):
                cases.append("crd_candidate_members")
            if p.name.endswith((".tgz",".tar.gz",".zip")):
                cases.append("nested_archives")
            if cases:
                digest=hashlib.file_digest(tar.extractfile(entry),"sha256").hexdigest()
                for group in cases:
                    out[group].append({"name":entry.name,"bytes":entry.size,"sha256":digest})
    out["members"]=len(seen)
    return out
f=json.loads(Path("fixed/chart-oci-acquisition-manifest.json").read_text())
chart_set={row["identity"] for row in f["charts"]}
for row in rows:
    row["kind"]="chart" if row["identity"] in chart_set else "image"
    row["static_archive_inventory"]=[]
    for item in row.get("artifacts",[]):
        if item["status"]!="BYTE_IDENTITY_MATCH" or row["kind"]!="chart":
            continue
        digest=item["actual_sha256"]
        path=orig/retained[digest] if digest in retained else Path("oci")/digest
        if not path.exists():
            continue
        with path.open("rb") as stream:
            if stream.read(2)!=b"\x1f\x8b":
                continue
        try:
            row["static_archive_inventory"].append({"sha256":digest,**check_archive(path)})
        except (ValueError,tarfile.TarError) as error:
            row["static_archive_inventory"].append({"sha256":digest,"hold_reason":type(error).__name__})
    row["publisher_trust"]="UNVERIFIED"
    row["age"]="NOT_VERIFIED_PER_ARTIFACT"
    row["scan_coverage"]="NOT_TESTED"
    row["render"]="NOT_TESTED" if row["kind"]=="chart" else "NOT_APPLICABLE"
ledger_path.write_text(json.dumps(rows,indent=2)+"\n")
