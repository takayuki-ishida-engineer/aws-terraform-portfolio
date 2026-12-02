"""Read only TAR headers after a guard rejection. Never extract members."""
import gzip,hashlib,io,json,sys,tarfile
from pathlib import Path,PurePosixPath
sys.path.insert(0,"/mnt/in")
from isolation import check
iso=check()
plan=json.loads(Path("/mnt/in/design-and-pins.json").read_bytes())
l=plan["layers"][2]
raw=(Path("/mnt/small")/l["digest"].split(":")[1]).read_bytes()
if "sha256:"+hashlib.sha256(raw).hexdigest()!=l["digest"] or len(raw)!=l["size"]:
    sys.exit("diagnostic pin mismatch")
with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
    data=gz.read(plan["limits"]["per_layer_uncompressed"]+1)
if len(data)>plan["limits"]["per_layer_uncompressed"] or "sha256:"+hashlib.sha256(data).hexdigest()!=l["diff_id"]:
    sys.exit("diagnostic diff ID")
result=[]
with tarfile.open(fileobj=io.BytesIO(data),mode="r:") as a:
    for item in a:
        t=item.linkname
        if (item.issym() or item.islnk()) and (not t or PurePosixPath(t).is_absolute() or "\\" in t or "\0" in t):
            result.append({"entry_name":item.name,"entry_name_absolute":PurePosixPath(item.name).is_absolute(),
                           "link_target":t,"link_type":"symlink" if item.issym() else "hardlink",
                           "link_target_absolute":PurePosixPath(t).is_absolute()})
if not result:
    sys.exit("guard cause not located")
print(json.dumps({"layer_index":2,"sha256":l["digest"],"diff_id":l["diff_id"],"iso":iso,
                  "actual_guard_failures":result,"scanner_launches":0,"extracted_files":0}))
