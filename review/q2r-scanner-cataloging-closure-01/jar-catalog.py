import base64,gzip,hashlib,io,json,os,shutil,subprocess,sys,tarfile,zipfile
from pathlib import Path
sys.path.insert(0,"/mnt/in")
from isolation import check
iso=check()
for p in ("/mnt/in","/mnt/glue.jar","/mnt/lenses.zip","/"):
    if not os.statvfs(p).f_flag & os.ST_RDONLY:
        sys.exit("input not read-only")
plan=json.loads(Path("/mnt/in/jar-plan.json").read_bytes())
def validate(path,digest):
    with Path(path).open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=digest:
            sys.exit("fixed JAR digest")
validate("/mnt/glue.jar",plan["digest_glue"])
validate("/mnt/lenses.zip",plan["digest_lenses_zip"])
arc=sys.stdin.buffer.read(31486444)
if len(arc)!=31486443 or hashlib.sha256(arc).hexdigest()!="ad92bd3ec1b94a3df01d4d0aec199afa9c42b72e86da436ff5f837914d32706b":
    sys.exit("syft archive identity")
tool=Path("/run/catalog-exec/syft")
with tarfile.open(fileobj=io.BytesIO(arc),mode="r:gz") as f:
    with tool.open("wb") as dst:
        shutil.copyfileobj(f.extractfile("syft"),dst)
validate(tool,"17cc40c1e40dbfdeb8c84b6d9928909bceb793f22e8a8023ef408625f1d96ec5")
tool.chmod(0o500)
jar=Path("/run/jar-work/lenses.jar")
with zipfile.ZipFile("/mnt/lenses.zip") as z:
    info=z.getinfo(plan["lenses_member"])
    if info.file_size!=plan["member_bytes"]:
        sys.exit("fixed archive member length")
    with z.open(info) as f, jar.open("wb") as dst:
        shutil.copyfileobj(f,dst)
validate(jar,plan["member_sha256"])
env={"HOME":"/tmp","TMPDIR":"/run/jar-work","SYFT_CHECK_FOR_APP_UPDATE":"false"}
failed=[]
for label,path in (("glue","/mnt/glue.jar"),("lenses",str(jar))):
    result=subprocess.run([str(tool),"scan","file:"+path,"--override-default-catalogers",plan["cataloger"],
                           "--select-catalogers="+plan["selector"],"-o","syft-json"],
        cwd="/tmp",env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
    if result.returncode or len(result.stdout)>25_000_000:
        print(json.dumps({"case":label,"exit":result.returncode,"status":"FAIL"}),flush=True)
        failed.append(label)
        continue
    obj=json.loads(result.stdout)
    pkg=obj["artifacts"]
    if not pkg or {x["foundBy"] for x in pkg}!={plan["cataloger"]}:
        print(json.dumps({"case":label,"status":"FAIL","reason":"no exact cataloger package evidence"}),flush=True)
        failed.append(label)
        continue
    entries=[{k:item.get(k) for k in ("name","version","purl")} for item in pkg
             if any(term in item["name"].lower() for term in ("kafka","snappy","lenses","glue"))]
    print(json.dumps({"case":label,"status":"PASS_CATALOG_ONLY","packages":len(pkg),"interesting":entries,
         "syft_json_gzip_base64":base64.b64encode(gzip.compress(result.stdout,mtime=0)).decode(),
         "sha256":hashlib.sha256(result.stdout).hexdigest(),"isolation":iso}),flush=True)
sys.exit(bool(failed))
