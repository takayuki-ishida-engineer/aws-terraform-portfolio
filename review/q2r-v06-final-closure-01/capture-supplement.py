import hashlib,io,json,os,subprocess,sys,tarfile
from pathlib import Path
sys.path.insert(0,"/mnt/in")
from isolation import check
scope=check()
p=json.loads(Path("/mnt/in/catalog-pins.json").read_text())
def sha(data):return hashlib.sha256(data).hexdigest()
if not all(os.statvfs(n).f_flag & os.ST_RDONLY for n in ("/","/mnt/in","/mnt/os-old","/mnt/os-fixed","/mnt/pyjwt","/mnt/ready")):
    sys.exit("mount not readonly")
ns=json.loads(Path("/mnt/ready").read_text())
if ns.get("phase")!="DB_NAMESPACE_READY":
    sys.exit("DB inspection must precede OS catalog")
for label,files in p["inputs"].items():
    for path,value in files.items():
        if sha((Path("/mnt")/label/path).read_bytes())!=value:
            sys.exit("OS fixture pin")
if sha((Path("/mnt/pyjwt")/p["pyjwt"]["member"]).read_bytes())!=p["pyjwt"]["metadata_sha256"]:
    sys.exit("real metadata pin")
a=sys.stdin.buffer.read(31486444)
if len(a)!=31486443 or sha(a)!=p["archive_sha256"]:
    sys.exit("wrong Syft archive")
tool=Path("/run/catalog-exec/syft")
with tarfile.open(fileobj=io.BytesIO(a),mode="r:gz") as az:
    blob=az.extractfile("syft").read()
if sha(blob)!=p["syft_binary_sha256"]:
    sys.exit("wrong Syft ELF")
tool.write_bytes(blob); tool.chmod(0o500)
env={"HOME":"/tmp","TMPDIR":"/tmp","SYFT_CHECK_FOR_APP_UPDATE":"false"}
for case,allow in p["profiles"].items():
    command=[str(tool),"scan","dir:/mnt/"+case,"--override-default-catalogers",allow,"--select-catalogers=-deb-archive-cataloger,-file","-o","syft-json"]
    proc=subprocess.run(command,env=env,cwd="/tmp",capture_output=True,timeout=60)
    if proc.returncode or len(proc.stdout)>8_000_000:
        sys.exit("Syft Cataloger failed")
    x=json.loads(proc.stdout)
    if len(x["artifacts"])!=1 or x["artifacts"][0]["foundBy"]!=allow:
        sys.exit("wrong known package scope")
    print(json.dumps({"case":case,"sha256":sha(proc.stdout),"isolation":scope,"sbom":proc.stdout.decode()}),flush=True)
