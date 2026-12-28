"""What a valid image signature must say, checked offline on the signed payload (simple signing, cosign v2).

The cluster and the workflows verify with cosign and the policy controller. This check states the same conditions in plain
code, so that a test can show them with a key of its own. A signature that is made for a test names an identity under
example.invalid. Such an identity is refused as the signer of a release, whatever the signature says.
"""
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

PAYLOAD = {"critical", "optional"}
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
SYNTHETIC = re.compile(r"(?:^|[/@.])example\.invalid(?:[/:]|$)")


class SignatureError(ValueError):
    """The signature does not prove what the release needs."""


def require(condition, reason):
    if not condition:
        raise SignatureError(reason)


def payload(repository, digest, subject, issuer):
    """The signed document: image, digest and the identity of the signer."""
    return json.dumps({"critical": {"identity": {"docker-reference": repository}, "image": {"docker-manifest-digest": digest},
                                    "type": "cosign container image signature"},
                       "optional": {"Issuer": issuer, "Subject": subject}}, sort_keys=True, separators=(",", ":")).encode()


def signed_by(raw, signature, public_key, openssl="openssl"):
    """True when the key made this signature over exactly these bytes."""
    with TemporaryDirectory() as folder:
        names = {name: Path(folder) / name for name in ("payload", "signature", "public")}
        for name, data in (("payload", raw), ("signature", signature), ("public", public_key)):
            names[name].write_bytes(data)
        result = subprocess.run([openssl, "dgst", "-sha256", "-verify", str(names["public"]), "-signature", str(names["signature"]),
                                 str(names["payload"])], capture_output=True, check=False, timeout=30)
    return result.returncode == 0


def verify(raw, signature, public_key, *, repository, digest, subject, issuer, release=True, openssl="openssl"):
    """Order matters: first the signature over the bytes, then what the bytes say, then who may sign a release."""
    require(DIGEST.fullmatch(digest) is not None, "digest_reference_needed")
    require(signed_by(raw, signature, public_key, openssl), "signature")
    document = json.loads(raw)
    require(isinstance(document, dict) and set(document) == PAYLOAD, "payload")
    require(document["critical"]["image"]["docker-manifest-digest"] == digest, "other_image")
    require(document["critical"]["identity"]["docker-reference"] == repository, "other_repository")
    require((document["optional"].get("Subject"), document["optional"].get("Issuer")) == (subject, issuer), "other_signer")
    require(not (release and SYNTHETIC.search(subject)), "synthetic_signer")
    return digest
