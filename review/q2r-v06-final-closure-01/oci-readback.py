import hashlib,json,os,sys
from pathlib import Path
sys.path.insert(0,"/mnt/in")
from isolation import check
scope=check()
layout=Path("/run/layout")
if not os.statvfs(layout).f_flag & os.ST_RDONLY:
    sys.exit("OCI Layout was not readonly")
plan=json.loads(Path("/mnt/in/oci-layer-plan.json").read_bytes())
hashes=set(plan["known_retained_pins"].values())|{x["digest"].split(":")[1] for x in plan["layers"]}
stored=list((layout/"blobs/sha256").iterdir())
if {x.name for x in stored}!=hashes:sys.exit("cold OCI tree identity")
for f in stored:
    with f.open("rb") as s:
        if hashlib.file_digest(s,"sha256").hexdigest()!=f.name:sys.exit("cold OCI digest")
idx=json.loads((layout/"index.json").read_bytes())
if idx["manifests"][0]["digest"]!="sha256:"+plan["known_retained_pins"]["controller.amd64.json"]:
    sys.exit("wrong OCI entry")
print(json.dumps({"readonly":True,"isolation":scope,"verified_blobs":len(stored),
                  "layout_index_sha256":hashlib.sha256((layout/"index.json").read_bytes()).hexdigest(),
                  "container_image_launches":0}))
