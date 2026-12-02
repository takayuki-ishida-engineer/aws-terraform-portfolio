import base64,hashlib,json,re,sys,tarfile
from pathlib import Path
from datetime import datetime,timezone
p=Path(sys.argv[1]); tar=Path(sys.argv[2]); output=Path(sys.argv[3])
def sha(b):return hashlib.sha256(b).hexdigest()
d=(p/"dist/index.js").read_bytes()
if hashlib.sha1(f"blob {len(d)}\0".encode()+d).hexdigest()!="22e9073ce92922b73befce7551cd3e4e594026c4":
    sys.exit("bundle blob")
a=(p/"action.yml").read_bytes()
if not re.search(rb"(?m)^runs:\s*\n(?:  [^\n]+\n)*?  main:\s*['\"]?dist/index\.js['\"]?\s*$",a):
    sys.exit("fixed main entry")
lock_raw=(p/"package-lock.json").read_bytes()
lock=json.loads(lock_raw)["packages"]["node_modules/axios"]
integrity="sha512-"+base64.b64encode(hashlib.sha512(tar.read_bytes()).digest()).decode()
if lock["integrity"]!=integrity or lock["version"]!="1.16.0" or lock["resolved"]!="https://registry.npmjs.org/axios/-/axios-1.16.0.tgz":
    sys.exit("lock integrity")
m=re.findall(rb"(?ms)^/\*\*\*/ 7269:\n(.*?)(?=^/\*\*\*/ [0-9]+:)",d)
if len(m)!=1 or m[0].count(b'const VERSION = "1.16.0";')!=1 or b"Axios v1.16.0 Copyright" not in m[0]:
    sys.exit("bundle module identity")
with tarfile.open(tar,"r:gz") as f:
    for n in ("package/package.json","package/dist/node/axios.cjs"):
        if sum(x.name==n and x.isfile() and x.size<=1_000_000 for x in f.getmembers())!=1:
            sys.exit("archive member identity")
    meta=f.extractfile("package/package.json").read()
    code=f.extractfile("package/dist/node/axios.cjs").read()
obj=json.loads(meta)
if (obj["name"],obj["version"])!=("axios","1.16.0"):
    sys.exit("official package identity")
# The common implementation is byte-identical. Only compare source bodies,
# with the import-wrapper dispatch handled separately.
parts=code.splitlines(keepends=True)
if len(parts)!=5348:
    sys.exit("fixed distribution line count")
body=b"".join(parts[15:]).rstrip(b"\r\n")
if body.count(b'class Axios')<1 or b'async function dispatchHttpRequest' not in body or m[0].count(body)!=1:
    sys.exit("no exact implementation body")
(output/"package.json").write_bytes(meta)
print(json.dumps({"fixture_capture_utc":datetime.now(timezone.utc).isoformat(),
    "action":"hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e","entrypoint":"dist/index.js",
    "action_manifest_sha256":sha(a),"bundle_sha256":sha(d),"blob":"22e9073ce92922b73befce7551cd3e4e594026c4",
    "module":7269,"module_sha256":sha(m[0]),"lock_sha256":sha(lock_raw),"npm_integrity":integrity,
    "npm_url":lock["resolved"],"archive_sha256":sha(tar.read_bytes()),"archive_size":tar.stat().st_size,
    "package_json_sha256":sha(meta),"common_body_sha256":sha(body),"common_bytes":len(body),"common_lines":len(parts)-15,
    "scope":"Webpack runtime wrappers were not assumed equivalent. Exact distribution implementation body matched at one location."}))
