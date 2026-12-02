import base64,gzip,hashlib,io,json,os,subprocess,sys,tarfile
from pathlib import Path
sys.path.insert(0,"/mnt/in")
from isolation import check
from closure_harness import validate_catalogers,validate_subject
iso=check()
for path in ("/mnt/in","/mnt/grype","/mnt/cosign","/mnt/site","/mnt/calibration","/"):
    if not os.statvfs(path).f_flag & os.ST_RDONLY:
        sys.exit("mutable input")
plan=json.loads(Path("/mnt/in/catalog-plan.json").read_bytes())
rd=sys.stdin.buffer.read(31486444)
if len(rd)!=31486443 or hashlib.sha256(rd).hexdigest()!="ad92bd3ec1b94a3df01d4d0aec199afa9c42b72e86da436ff5f837914d32706b":
    sys.exit("archive byte identity")
with tarfile.open(fileobj=io.BytesIO(rd),mode="r:gz") as f:
    blob=f.extractfile("syft").read()
tool=Path("/run/catalog-exec/syft")
tool.write_bytes(blob)
validate_subject(tool,plan["scanner_binary_sha256"])
tool.chmod(0o500)
for subject in ("grype","cosign"):
    validate_subject(Path("/mnt")/subject,plan["expected_subjects"][subject])
for name,digest in plan["fixture_bytes"].items():
    validate_subject(Path("/mnt/calibration")/name,digest)
ledger=Path("/mnt/in/verify-wheels.json")
validate_subject(ledger,plan["wheel_ledger_sha256"])
wheel_rows=json.loads(ledger.read_bytes())
def pairs(rows):
    return {(item["name"].lower().replace("_","-").replace(".","-"),item["version"]) for item in rows}
env={"HOME":"/tmp","TMPDIR":"/tmp","SYFT_CHECK_FOR_APP_UPDATE":"false","SYFT_GOLANG_CAPTURE_SYMBOLS":"all",
     "SYFT_GOLANG_SEARCH_REMOTE_LICENSES":"false","SYFT_GOLANG_USE_PACKAGES_LIB":"false"}
result={}
def run(label,path,scheme,profile,repeat=1):
    allow=plan["allowed_catalogers"][profile]
    validate_catalogers(allow,allow)
    cmd=[str(tool),"scan",f"{scheme}:{path}","--override-default-catalogers",",".join(allow),
        "--select-catalogers=-deb-archive-cataloger,-file","-o","syft-json"]
    sums=[]
    for attempt in range(repeat):
        proc=subprocess.run(cmd,cwd="/tmp",env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=90)
        print(json.dumps({"test":label,"mode":attempt,"exit":proc.returncode,
                          "stderr":proc.stderr.decode(errors="replace")[-1800:]}),file=sys.stderr,flush=True)
        if proc.returncode!=0 or len(proc.stdout)>=60_000_000:
            raise ValueError("cataloger invocation failed")
        items=json.loads(proc.stdout)
        if not items["artifacts"] or items["descriptor"]["version"]!="1.57.2":
            raise ValueError("empty or mismatched output")
        found={x["foundBy"] for x in items["artifacts"]}
        if found!=set(allow):
            raise ValueError("effective cataloger identity mismatch")
        pkgset=sorted((x["name"],x["version"],x["type"],x.get("purl","")) for x in items["artifacts"])
        sums.append(hashlib.sha256(json.dumps(pkgset).encode()).hexdigest())
        if label=="python" and pairs(items["artifacts"])!=pairs(wheel_rows):
            raise ValueError("retained wheel inventory mismatch")
        if label=="os" and not any(x["name"]=="openssh-server" and x["version"]=="1:9.6p1-3ubuntu13.2" for x in items["artifacts"]):
            raise ValueError("calibration package identity mismatch")
        if attempt==0:
            result[label]={"case":label,"packages":len(pkgset),"catalogers":sorted(found),"source_name":items["source"]["name"],
                            "sha256":hashlib.sha256(proc.stdout).hexdigest(),
                            "syft_json_gzip_base64":base64.b64encode(gzip.compress(proc.stdout,mtime=0)).decode()}
    result[label]["catalog_set_hashes"]=sums
    if len(set(sums))!=1:
        raise ValueError("catalog reproducibility mismatch")
failed=[]
for label,path,scheme,profile,repeat in (("grype","/mnt/grype","file","go",2),("cosign","/mnt/cosign","file","go",2),
       ("python","/mnt/site","dir","python",2),("os","/mnt/calibration","dir","os-calibration",1)):
    try:
        run(label,path,scheme,profile,repeat)
    except Exception as e:
        failed.append({"case":label,"failure":str(e)})
for item in result.values():
    print(json.dumps(item),flush=True)
print(json.dumps({"isolated":iso,"failed":failed}),file=sys.stderr)
sys.exit(bool(failed))
