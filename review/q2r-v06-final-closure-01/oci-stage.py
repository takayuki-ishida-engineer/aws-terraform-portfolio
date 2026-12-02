import hashlib,json,sys,tarfile,time
from pathlib import Path, PurePosixPath
sys.path.insert(0,"/mnt/in")
from isolation import check
iso=check()
source=Path("/mnt/in")
layout=Path("/run/layout")
blobs=layout/"blobs/sha256"
blobs.mkdir(parents=True)
plan=json.loads((source/"oci-layer-plan.json").read_text())
def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
for name,sha in plan["known_retained_pins"].items():
    data=(source/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=sha: sys.exit("retained descriptor digest")
    (blobs/sha).write_bytes(data)
index=json.loads((source/"controller.pinned.json").read_bytes())
manifest=json.loads((source/"controller.amd64.json").read_bytes())
config=json.loads((source/"controller.config.json").read_bytes())
child=plan["known_retained_pins"]["controller.amd64.json"]
matched=[x for x in index["manifests"] if x["digest"]=="sha256:"+child and x["platform"]=={"architecture":"amd64","os":"linux"}]
if len(matched)!=1 or matched[0]["size"]!=(blobs/child).stat().st_size or (config["os"],config["architecture"])!=("linux","amd64"):
    sys.exit("platform or child size")
cs=manifest["config"]["digest"].removeprefix("sha256:")
if cs!=plan["known_retained_pins"]["controller.config.json"] or manifest["config"]["size"]!=(blobs/cs).stat().st_size:
    sys.exit("config binding")
if [{k:r[k] for k in ("digest","size","mediaType")} for r in plan["layers"]]!=manifest["layers"]:
    sys.exit("layer descriptors changed")
fs={}
stats=[]
path_errors=[]
for r in plan["layers"]:
    remaining=r["size"]
    sha=r["digest"].removeprefix("sha256:")
    dst=blobs/sha
    with dst.open("xb") as f:
        while remaining:
            x=sys.stdin.buffer.read(min(remaining,1024*1024))
            if not x: sys.exit("truncated OCI layer")
            remaining-=len(x)
            f.write(x)
    if digest(dst)!=sha:sys.exit("OCI layer digest mismatch")
    layer={}
    opaque=set()
    delete=[]
    with tarfile.open(dst,"r:gz") as t:
        for item in t:
            p=PurePosixPath(item.name)
            if len(layer)>20000:
                path_errors.append({"layer":r["digest"],"status":"MEMBER_LIMIT"})
                break
            if p.is_absolute() or ".." in p.parts:
                if len(path_errors)<16:
                    path_errors.append({"layer":r["digest"],"status":"ABSOLUTE_PATH" if p.is_absolute() else "PARENT_TRAVERSAL",
                        "path":item.name,"directory":item.isdir()})
                continue
            n=str(p)
            if p.name==".wh..wh..opq":
                opaque.add(str(p.parent))
            elif p.name.startswith(".wh."):
                delete.append(str(p.parent/p.name.removeprefix(".wh.")))
            elif item.isfile():
                f=t.extractfile(item)
                layer[n]={"size":item.size,"elf":f.read(4)==b"\x7fELF"}
            elif item.issym() or item.islnk() or item.isdir():
                layer[n]={"kind":"symlink" if item.issym() else "hardlink" if item.islnk() else "directory"}
    fs={k:v for k,v in fs.items() if not any(k==d or k.startswith(d+"/") for d in delete) and
                                not any(parent=="." or k.startswith(parent+"/") for parent in opaque)}
    fs.update(layer)
    stats.append({"layer":r["digest"],"size":r["size"],"members":len(layer),"whiteouts":len(delete),"opaque_markers":len(opaque)})
if sys.stdin.buffer.read(1):
    sys.exit("unexpected extra OCI input")
(layout/"oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}\n')
# Keep the publisher's original index under its original digest. The layout
# entry selects the fixed amd64 manifest so Syft cannot use a different platform.
(layout/"index.json").write_text(json.dumps({"schemaVersion":2,"manifests":matched})+"\n")
receipt={"phase":"OCI_LAYOUT_READY","source_index_sha256":plan["known_retained_pins"]["controller.pinned.json"],"selected_manifest":child,
         "config":cs,"layers":stats,"cataloging_allowed":not path_errors,"path_errors":path_errors,"isolation":iso,"possible_package_databases":[k for k in fs if "lib/dpkg/status" in k or "lib/apk/db/installed" in k or "rpmdb" in k],
         "elf_candidates":[k for k,v in fs.items() if v.get("elf")],"other_package_meta":[k for k in fs if k.endswith((".jar",".whl","/package.json","/METADATA",".deb",".ipk"))]}
print(json.dumps(receipt),flush=True)
stop=Path("/mnt/in/release-layout")
deadline=time.monotonic()+600
while time.monotonic()<deadline and not stop.exists():
    time.sleep(1)
