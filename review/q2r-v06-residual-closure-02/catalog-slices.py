import hashlib,io,json,os,subprocess,sys,tarfile
from pathlib import Path
sys.path.insert(0,"/mnt/in")
from isolation import check
iso=check()
m=Path("/mnt")
def sha(b):return hashlib.sha256(b).hexdigest()
if not all(os.statvfs(n).f_flag & os.ST_RDONLY for n in ("/",m/"in",m/"axios",m/"layout")):
    sys.exit("mutable catalog input")
meta=json.loads((m/"in/axios-bundle-binding.json").read_text())
plan=json.loads((m/"in/oci-synthetic-pins.json").read_text())
if sha((m/"axios/package.json").read_bytes())!=meta["package_json_sha256"]:
    sys.exit("pinned metadata mismatch")
for name,digest in plan["layout_paths"].items():
    if sha((m/"layout"/name).read_bytes())!=digest:
        sys.exit("synthetic layout mismatch")
data=sys.stdin.buffer.read(31486444)
if len(data)!=31486443 or sha(data)!="ad92bd3ec1b94a3df01d4d0aec199afa9c42b72e86da436ff5f837914d32706b":
    sys.exit("Syft archive identity")
with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as f:
    binary=f.extractfile("syft").read()
if sha(binary)!="17cc40c1e40dbfdeb8c84b6d9928909bceb793f22e8a8023ef408625f1d96ec5":
    sys.exit("Syft ELF identity")
tool=Path("/run/catalog-exec/syft");tool.write_bytes(binary);tool.chmod(0o500)
env={"HOME":"/tmp","TMPDIR":"/tmp","SYFT_CHECK_FOR_APP_UPDATE":"false"}
sentinel=Path("/tmp/catalog-host-sentinel.txt")
sentinel.write_text("isolated synthetic sentinel")
failed=[]
for label,src,allowed,expected in (("axios","dir:/mnt/axios","javascript-package-cataloger",[["axios","1.16.0"]]),
                                  ("oci-positive","oci-dir:/mnt/layout","dpkg-db-cataloger",plan["expected_packages"])):
    cmd=[str(tool),"scan",src,"--override-default-catalogers",allowed,
            "--select-catalogers=-deb-archive-cataloger,-file","-o","syft-json"]
    if label=="oci-positive":cmd.extend(["--scope","squashed","--platform","linux/amd64"])
    proc=subprocess.run(cmd,env=env,cwd="/tmp",capture_output=True,timeout=60)
    if proc.returncode:
        print(json.dumps({"case":label,"exit":proc.returncode,"error":proc.stderr.decode(errors="replace")[-1000:]}),flush=True)
        failed.append(label)
        continue
    o=json.loads(proc.stdout)
    cfg=o["descriptor"]["configuration"]
    actual=sorted([[x["name"].lower(),x["version"]] for x in o["artifacts"]])
    catalogers=cfg["catalogers"]
    if actual!=expected or catalogers["used"]!=[allowed] or cfg["archive"]["max-depth"]!=0:
        print(json.dumps({"case":label,"exit":1,"error":"coverage mismatch","actual":actual,"source":o["source"]["type"],"catalogers":catalogers}),flush=True)
        failed.append(label)
        continue
    print(json.dumps({"case":label,"exit":0,"source_type":o["source"]["type"],"source":src,"expected":expected,"actual":actual,
        "isolation":iso,"capture_sha256":sha(proc.stdout),"used_catalogers":catalogers,"archive_depth":0,
        "sentinel_intact":sentinel.read_text()=="isolated synthetic sentinel",
        "sbom":proc.stdout.decode()}),flush=True)
sys.exit(bool(failed))
