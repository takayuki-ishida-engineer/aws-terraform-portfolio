"""Inert header checks and a minimal safe local OCI fixture."""
import gzip,hashlib,io,json,posixpath,tarfile
from pathlib import Path, PurePosixPath

def classify(name,kind=tarfile.REGTYPE,target=None):
    if not name or "\0" in name or "\\" in name:
        return "SYNTAX_REJECTED"
    p=PurePosixPath(name)
    if p.is_absolute():return "ABSOLUTE_ENTRY_REJECTED"
    if ".." in p.parts:return "ENTRY_OUTSIDE_VIRTUAL_ROOT"
    if kind in (tarfile.SYMTYPE,tarfile.LNKTYPE):
        if target is None:return "LINK_TARGET_REJECTED"
        if ".." in PurePosixPath(target).parts:return "LINK_PARENT_REJECTED"
        if kind==tarfile.LNKTYPE and target.startswith("/"):return "ABSOLUTE_HARDLINK_REJECTED"
        rooted=posixpath.normpath(posixpath.join("/",str(p.parent),target))
        if rooted.startswith("/catalog-host-sentinel"):
            return "HOST_SENTINEL_PATH_REJECTED"
    elif kind not in (tarfile.REGTYPE,tarfile.DIRTYPE):
        return "SPECIAL_FILE_REJECTED"
    return "ACCEPT"

controls=[
 ("relative","var/lib/dpkg/status",tarfile.REGTYPE,None,"ACCEPT"),
 ("absolute","/var/run/ko/HEAD",tarfile.REGTYPE,None,"ABSOLUTE_ENTRY_REJECTED"),
 ("traversal","../catalog-host-sentinel",tarfile.REGTYPE,None,"ENTRY_OUTSIDE_VIRTUAL_ROOT"),
 ("symlink_inside","safe/sym",tarfile.SYMTYPE,"/safe/file","ACCEPT"),
 ("symlink_sentinel","safe/sym",tarfile.SYMTYPE,"/catalog-host-sentinel.txt","HOST_SENTINEL_PATH_REJECTED"),
 ("symlink_parent","safe/sym",tarfile.SYMTYPE,"../../sentinel","LINK_PARENT_REJECTED"),
 ("hardlink_inside","safe/hard",tarfile.LNKTYPE,"safe/file","ACCEPT"),
 ("hardlink_parent","safe/hard",tarfile.LNKTYPE,"../../sentinel","LINK_PARENT_REJECTED"),
 ("special","safe/node",tarfile.FIFOTYPE,None,"SPECIAL_FILE_REJECTED")
]
results=[]
for label,name,kind,target,expected in controls:
    actual=classify(name,kind,target)
    if actual!=expected:raise SystemExit(label)
    results.append({"case":label,"expected":expected,"actual":actual,
        "method":"guard fixture fields only","scanner_invocations":0})
root=Path("layout")
blob=root/"blobs/sha256"
blob.mkdir(parents=True,exist_ok=True)
def store(b,media):
    digest=hashlib.sha256(b).hexdigest();(blob/digest).write_bytes(b)
    return {"digest":"sha256:"+digest,"mediaType":media,"size":len(b)}
def j(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
def pkg(name,v):
    return f"Package: {name}\nStatus: install ok installed\nArchitecture: amd64\nVersion: {v}\nDescription: safe synthetic fixture\n\n".encode()
def layer(entries):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode="w",format=tarfile.USTAR_FORMAT) as t:
        for name,data in entries.items():
            if classify(name)!="ACCEPT":raise SystemExit("TAR guard")
            f=tarfile.TarInfo(name);f.size=len(data)
            t.addfile(f,io.BytesIO(data))
    raw=b.getvalue()
    return store(gzip.compress(raw,mtime=0),"application/vnd.oci.image.layer.v1.tar+gzip"),"sha256:"+hashlib.sha256(raw).hexdigest()
l1,d1=layer({"etc/os-release":b'ID=ubuntu\nVERSION_ID="24.04"\nVERSION_CODENAME=noble\n',
 "var/lib/dpkg/status.d/ghost":pkg("qualified-fixture-removed","1.0"),
 "var/lib/dpkg/status":pkg("qualified-fixture-live","1.0")})
l2,d2=layer({"var/lib/dpkg/status.d/.wh.ghost":b"","var/lib/dpkg/status":pkg("qualified-fixture-live","2.0")})
cfg=store(j({"architecture":"amd64","os":"linux","config":{},"rootfs":{"type":"layers","diff_ids":[d1,d2]}}),"application/vnd.oci.image.config.v1+json")
child=store(j({"schemaVersion":2,"mediaType":"application/vnd.oci.image.manifest.v1+json","config":cfg,"layers":[l1,l2]}),"application/vnd.oci.image.manifest.v1+json")
(root/"index.json").write_bytes(j({"schemaVersion":2,"manifests":[{**child,"platform":{"architecture":"amd64","os":"linux"}}]}))
(root/"oci-layout").write_bytes(j({"imageLayoutVersion":"1.0.0"}))
Path("records/oci-guard-results.json").write_text(json.dumps(results,indent=2)+"\n")
paths={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(root.rglob("*")) if f.is_file()}
Path("records/oci-synthetic-pins.json").write_text(json.dumps({"layout_paths":paths,
 "expected_packages":[["qualified-fixture-live","2.0"]],"cataloger":"dpkg-db-cataloger",
 "expected_ghost_absent":True,"target":"synthetic only; current absolute path rejection retained"},indent=2)+"\n")
