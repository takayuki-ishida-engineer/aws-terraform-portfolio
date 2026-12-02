import hashlib, json, os, sys
from pathlib import Path
from importlib import metadata

sys.path.insert(0, "/mnt/in")
from isolation import check
iso = check()
for p in ("/mnt/assets", "/mnt/site", "/mnt/in"):
    if not os.statvfs(p).f_flag & os.ST_RDONLY:
        sys.exit("input not read-only")
sys.path.insert(0, "/mnt/site")
from sigstore.models import Bundle, TrustedRoot
from sigstore.verify import Verifier
from sigstore.verify.policy import Identity
from sigstore.errors import VerificationError

root = Path("/mnt/in/trusted_root.json")
expected = json.loads(root.with_name("grype-expected.json").read_bytes())
if metadata.version("sigstore") != "4.5.1" or hashlib.sha256(root.read_bytes()).hexdigest() != "6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66":
    sys.exit("verifier or trust root mismatch")
assets = Path("/mnt/assets")
archive = "grype_0.122.1_linux_amd64.tar.gz"
pins = {archive:(32723797,"f1ba7e2917ee1395618de20a98da0aa7c0fb1788927797651047c50502a37538"),
"grype_0.122.1_checksums.txt":(1468,"c471fd777270bf4b859bfe4c5b0eed55b07de137f10408a789432d6da706a551"),
"grype_0.122.1_checksums.txt.sigstore.json":(10218,"786f5bd1658f6547ca4dc14fd0ee83c516194a666abfbf1cefb23ca1d23406bf")}
for name,(size,digest) in pins.items():
    with (assets/name).open("rb") as f:
        if (assets/name).stat().st_size != size or hashlib.file_digest(f,"sha256").hexdigest() != digest:
            sys.exit("fixed input mismatch")
checks = (assets/"grype_0.122.1_checksums.txt").read_bytes()
raw = (assets/"grype_0.122.1_checksums.txt.sigstore.json").read_bytes()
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
print(json.dumps({"status":"PASS","cases":result,"isolation":iso,"pins":pins,"publisher":p,"grype_launches":0}))
