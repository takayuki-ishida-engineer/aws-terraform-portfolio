import hashlib, json, os, sys
from pathlib import Path
from importlib import metadata

sys.path.insert(0, "/mnt/in")
from isolation import check
iso = check()
for p in ("/mnt/in", "/mnt/site", "/mnt/in"):
    if not os.statvfs(p).f_flag & os.ST_RDONLY:
        sys.exit("input not read-only")
sys.path.insert(0, "/mnt/site")
from sigstore.models import Bundle, TrustedRoot
from sigstore.verify import Verifier
from sigstore.verify.policy import Identity
from sigstore.errors import VerificationError

root = Path("/mnt/in/trusted_root.json")
expected = json.loads(root.with_name("syft-expected.json").read_bytes())
if metadata.version("sigstore") != "4.5.1" or hashlib.sha256(root.read_bytes()).hexdigest() != "6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66":
    sys.exit("verifier or trust root mismatch")
assets = Path("/mnt/in")
archive = "syft_1.57.2_linux_amd64.tar.gz"
pins = {archive:(31486443,"ad92bd3ec1b94a3df01d4d0aec199afa9c42b72e86da436ff5f837914d32706b"),
"syft_1.57.2_checksums.txt":(2690,"73e421a829285be9a2af92d56ff93d8287c34f0515eaac7c2081f06031cab4bd"),
"syft_1.57.2_checksums.txt.sigstore.json":(10178,"2f1b4a5819f2d759f1cce46f8e2ffff31174ec9b0b643595d90d0063eab88c26")}
archive_bytes = sys.stdin.buffer.read(pins[archive][0] + 1)
for name,(size,digest) in pins.items():
    raw_input = archive_bytes if name == archive else (assets/name).read_bytes()
    if len(raw_input) != size or hashlib.sha256(raw_input).hexdigest() != digest:
        sys.exit("fixed input mismatch")
checks = (assets/"syft_1.57.2_checksums.txt").read_bytes()
raw = (assets/"syft_1.57.2_checksums.txt.sigstore.json").read_bytes()
bundle = Bundle.from_json(raw)
log = json.loads(raw)["verificationMaterial"]["tlogEntries"]
p = expected["positive"]
if len(log) != 1 or int(log[0]["logIndex"]) != p["rekor_index"] or not log[0]["inclusionProof"]["checkpoint"]["envelope"]:
    sys.exit("fixed transparency evidence mismatch")
from cryptography.x509.oid import ObjectIdentifier
from sigstore.verify.policy import _SingleX509ExtPolicyV2

class SourceRepositoryDigest(_SingleX509ExtPolicyV2):
    oid = ObjectIdentifier("1.3.6.1.4.1.57264.1.13")

v = Verifier(trusted_root=TrustedRoot.from_file(str(root)))
v.verify_artifact(checks,bundle,Identity(identity=p["identity"],issuer=p["issuer"]))
SourceRepositoryDigest(p["source_commit"]).verify(bundle.signing_certificate)
lines = [line.split() for line in checks.decode().splitlines()]
if [line[0] for line in lines if len(line)==2 and line[1].lstrip("*")==archive] != [pins[archive][1]]:
    sys.exit("signed checksum does not bind archive")
result = {"positive":"PASS"}
for name, payload, identity, issuer in (
    ("digest", checks+b"\n",p["identity"],p["issuer"]),("identity",checks,p["identity"]+"-wrong",p["issuer"]),
    ("issuer",checks,p["identity"],"https://issuer.invalid")):
    try:
        v.verify_artifact(payload,bundle,Identity(identity=identity,issuer=issuer))
    except VerificationError as error:
        if type(error).__name__ != expected["error_type"] or not str(error).startswith(expected["negative"][name]):
            raise
        result[name] = {"result":"PASS","reason":expected["negative"][name]}
    else:
        sys.exit("negative accepted")
print(json.dumps({"status":"PASS","cases":result,"isolation":iso,"pins":pins,"publisher":p,"syft_launches":0}))

# Go build metadata is inspected as bytes. No candidate executable is launched.
import io, tarfile, struct, re
with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as f:
    members = f.getmembers()
    allowed = {"syft", "LICENSE", "README.md", "CHANGELOG.md", "NOTICE"}
    if not all(m.name in allowed and m.isfile() and m.size <= 160_000_000 for m in members):
        sys.exit("unexpected archive structure")
    if len({m.name for m in members}) != len(members) or not {"syft","LICENSE"} <= {m.name for m in members}:
        sys.exit("archive member coverage")
    exe = f.extractfile("syft").read()
    license_bytes = f.extractfile("LICENSE").read()
    if b"Apache License" not in license_bytes:
        sys.exit("license identity")
if exe[:6]!=b"\x7fELF\x02\x01" or struct.unpack_from("<H",exe,18)[0]!=62:
    sys.exit("not ELF amd64")
marker=exe.index(b"\xff Go buildinf:")
if exe[marker+14] != 8 or exe[marker+15] != 2:
    sys.exit("unsupported Go build encoding")
offset=marker+32
def goslice():
    global offset
    size=0
    shift=0
    while True:
        b=exe[offset]; offset+=1
        size |= (b&0x7f)<<shift
        if not b&0x80:
            break
        shift+=7
        if shift>63:
            sys.exit("invalid metadata")
    if size>1_000_000 or offset+size>len(exe):
        sys.exit("impossible metadata length")
    data=exe[offset:offset+size]; offset+=size
    return data
go=goslice().decode()
metadata_blob=goslice()
rows=metadata_blob[16:-16].decode().splitlines()
if not {"build\tvcs.revision="+p["source_commit"],"build\tvcs.modified=false","build\tGOARCH=amd64","build\tGOOS=linux"} <= set(rows):
    sys.exit("binary source or platform mismatch")
deps=[]
i=0
while i<len(rows):
    if rows[i].startswith("dep\t"):
        parts=rows[i].split("\t")
        name,version=parts[1:3]
        deps.append({"name":name,"version":version,"checksum":parts[3] if len(parts)>3 else None})
        if i+1<len(rows) and rows[i+1].startswith("=>\t"):
            deps[-1]["replacement"]=rows[i+1].split("\t")[1:]
    i+=1
if not deps:
    sys.exit("missing dependency closure")
print(json.dumps({"elf_sha256":hashlib.sha256(exe).hexdigest(),"go":go,"dependencies":deps,
    "archive_members":sorted(m.name for m in members),"license":{"classification":"Apache-2.0",
    "sha256":hashlib.sha256(license_bytes).hexdigest()},"bootstrap_source":p["source_commit"]}))
