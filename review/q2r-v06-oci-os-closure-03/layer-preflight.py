import gzip,hashlib,io,json,os,sys,tarfile,time
from pathlib import Path,PurePosixPath
sys.path.insert(0,"/mnt/in")
from isolation import check
iso=check()
plan=json.loads(Path("/mnt/in/design-and-pins.json").read_text())
root=Path("/run/layout")
total=0
summary=[]
fs={}
def digest(data):return hashlib.sha256(data).hexdigest()
def guard(path):
    obj=PurePosixPath(path)
    if not path or obj.is_absolute() or ".." in obj.parts or "\\" in path or "\0" in path:
        raise ValueError("UNSAFE_ENTRY_NAME")
    return obj
def parents(p):
    return [str(a) for a in PurePosixPath(p).parents if str(a)!="."]
def inspect(i,l,raw):
    global total
    if len(raw)!=l["size"] or "sha256:"+digest(raw)!=l["digest"]:
        raise ValueError("COMPRESSED_PIN")
    maximum=plan["limits"]["per_layer_uncompressed"]
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
        data=f.read(maximum+1)
    if len(data)>maximum or "sha256:"+digest(data)!=l["diff_id"]:
        raise ValueError("EXPANSION_OR_DIFF_ID")
    total+=len(data)
    if total>plan["limits"]["total_uncompressed"]:
        raise ValueError("TOTAL_EXPANSION")
    added={}; opaque=[]; whites=[]
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:") as a:
        for f in a:
            name=guard(f.name)
            n=str(name)
            if len(added)>30000 or len(n)>4096:
                raise ValueError("ENTRY_RESOURCE_LIMIT")
            if n in added:
                raise ValueError("DUPLICATE_ENTRY")
            if n==".":
                if not f.isdir():
                    raise ValueError("ROOT_NOT_DIRECTORY")
                continue
            if any(k.startswith(("SCHILY.xattr.","LIBARCHIVE.xattr.","GNU.sparse")) for k in f.pax_headers):
                raise ValueError("UNREVIEWED_PAX_ATTRIBUTES")
            if name.name.startswith(".wh."):
                if not f.isfile() or f.size:
                    raise ValueError("WHITEOUT_FORMAT")
                if name.name==".wh..wh..opq":
                    opaque.append(str(name.parent))
                else:
                    if name.name==".wh.":
                        raise ValueError("WHITEOUT_EMPTY")
                    whites.append(str(name.parent/name.name[4:]))
                continue
            if f.issym() or f.islnk():
                # Relative traversal contained entirely within virtual root is allowed
                # only for symlinks; names, hardlinks and absolute links fail closed.
                link=PurePosixPath(f.linkname)
                if not f.linkname or link.is_absolute() or "\\" in f.linkname or "\0" in f.linkname:
                    raise ValueError("UNSAFE_LINK")
                if f.islnk():
                    guard(f.linkname)
                else:
                    stack=list(name.parent.parts)
                    for part in link.parts:
                        if part=="..":
                            if not stack:
                                raise ValueError("SYMLINK_OUTSIDE_ROOT")
                            stack.pop()
                        elif part!=".":
                            stack.append(part)
                added[n]={"type":"symlink" if f.issym() else "hardlink","target":str(link)}
            elif f.isdir():
                added[n]={"type":"directory"}
            elif f.isfile():
                stream=a.extractfile(f)
                magic=stream.read(4)
                keep=n in ("etc/os-release","usr/lib/os-release","var/lib/dpkg/status") or n.startswith("var/lib/dpkg/status.d/")
                item={"type":"file","size":f.size,"elf":magic==b"\x7fELF"}
                if keep:
                    if f.size>4_000_000:
                        raise ValueError("METADATA_SIZE")
                    b=magic+stream.read()
                    item["metadata_sha256"]=digest(b)
                    if "os-release" in n:
                        item["os_release"]=b.decode()
                    else:
                        fields=("Package","Version","Architecture","Source","Status")
                        item["packages"]=[{k:v for line in p.splitlines() if ": " in line
                            for k,v in [line.split(": ",1)] if k in fields} for p in b.decode().strip().split("\n\n")]
                added[n]=item
            else:
                raise ValueError("SPECIAL_FILE")
    # Only pass overlays this model can account for. Source resolver remains
    # authoritative, and selected Cataloger output must independently agree.
    for n in added:
        if any(added.get(a,fs.get(a,{})).get("type","directory")!="directory" for a in parents(n)):
            raise ValueError("NON_DIRECTORY_OVERLAY_ANCESTOR")
    for n in list(fs):
        if any(n==d or n.startswith(d+"/") for d in whites) or any(d=="." or n.startswith(d+"/") for d in opaque):
            del fs[n]
        elif any(a in added and added[a]["type"]!="directory" for a in parents(n)):
            del fs[n]
    fs.update(added)
    summary.append({"index":i,"sha256":l["digest"],"compressed_bytes":len(raw),"actual_diff_id":l["diff_id"],
                    "tar_bytes":len(data),"filesystem_entries":len(added),"whiteouts":len(whites),"opaque_whiteouts":len(opaque)})
phase=Path("/mnt/in/phase").read_text().strip()
current=-1
try:
    for i,l in enumerate(plan["layers"]):
        current=i
        big=plan["transfer_order"][-1]
        if i==big and phase=="small":
            continue
        name=l["digest"].split(":")[1]
        raw=sys.stdin.buffer.read(l["size"]+1) if i==big else (Path("/mnt/small")/name).read_bytes()
        inspect(i,l,raw)
        if phase=="full":
            (root/"blobs/sha256").mkdir(parents=True,exist_ok=True)
            (root/"blobs/sha256"/name).write_bytes(raw)
    package_db=[{"path":n,**d} for n,d in fs.items() if "packages" in d]
    osfiles=[{"path":n,**d} for n,d in fs.items() if "os_release" in d]
    other=[n for n,d in fs.items() if d["type"]=="file" and
           (n.endswith((".whl",".jar",".deb",".ipk","/package.json","/METADATA")) or "rpmdb" in n or n=="lib/apk/db/installed")]
    report={"status":"PASS","phase":phase,"isolation":iso,"layers":summary,"decompressed_total":total,
            "package_db":package_db,"os_metadata":osfiles,"other_catalog_surfaces":other,
            "elf_paths":[n for n,d in fs.items() if d.get("elf")]}
    if phase=="full":
        if not package_db or not osfiles or not report["elf_paths"] or other:
            raise ValueError("UNPROVEN_OS_GO_OR_OTHER_PACKAGE_INVENTORY")
        for x in plan["descriptor_receipts"]:
            name=x["sha256"]
            b=(Path("/mnt/in")/name).read_bytes()
            if digest(b)!=name or len(b)!=x["size"]:
                raise ValueError("DESCRIPTOR")
            (root/"blobs/sha256"/name).write_bytes(b)
        (root/"index.json").write_text(json.dumps({"schemaVersion":2,"manifests":[plan["local_layout_entry"]]}))
        (root/"oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')
    print(json.dumps(report),flush=True)
except (ValueError,RuntimeError,tarfile.TarError,OSError) as exc:
    print(json.dumps({"status":"HOLD","phase":phase,"isolation":iso,"layer_index":current,"reason":str(exc),"layers_checked":summary}),flush=True)
    sys.exit(1)
if phase=="full":
    stop=time.monotonic()+600
    while time.monotonic()<stop and not (Path("/mnt/in")/"release").exists():
        time.sleep(1)
