"""Verify the fixed Cosign 3.1.4 release with independently qualified Sigstore Python."""
import hashlib
import json

from sigstore.errors import VerificationError
from sigstore.models import Bundle, TrustedRoot
from sigstore.verify import Verifier
from sigstore.verify.policy import Identity

IDENTITY = "keyless@projectsigstore.iam.gserviceaccount.com"
ISSUER = "https://accounts.google.com"
PINS = {
    "artifact": (145688404, "424e2c97d0b45fd7a6b608a87f090f35633f4c23ece5f092d48bba11aaf4bbfa"),
    "bundle": (6747, "355244bb0186e950ced20f03106640ba3a4630e1223d0467ff34bcebe10bb18a"),
}
TRUST_ROOT_SHA256 = "6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main(binary, bundle_file, root_file, cases):
    require([case["id"] for case in cases] == ["V02-POS", "V02-WRONG-DIGEST", "V02-WRONG-IDENTITY",
                                                "V02-WRONG-ISSUER"], "unexpected publisher case set")
    artifact, bundle_bytes = binary.read_bytes(), bundle_file.read_bytes()
    for name, raw in (("artifact", artifact), ("bundle", bundle_bytes)):
        require((len(raw), hashlib.sha256(raw).hexdigest()) == PINS[name], f"{name} pin mismatch")
    require(hashlib.sha256(root_file.read_bytes()).hexdigest() == TRUST_ROOT_SHA256, "trust root pin mismatch")
    headers = json.loads(bundle_bytes)["verificationMaterial"]["tlogEntries"]
    require(len(headers) == 1 and headers[0]["inclusionProof"]["checkpoint"]["envelope"],
            "bundle must carry its inclusion proof and signed checkpoint")
    require(str(headers[0]["logIndex"]) == "3341261933", "unexpected Rekor log index")

    bundle = Bundle.from_json(bundle_bytes)
    verifier = Verifier(trusted_root=TrustedRoot.from_file(str(root_file)))
    results = []
    for case in cases:
        policy = Identity(identity=case.get("identity", IDENTITY), issuer=case.get("issuer", ISSUER))
        tested_bytes = b"synthetic non-matching digest\n" if case.get("wrong_digest", False) else artifact
        try:
            verifier.verify_artifact(tested_bytes, bundle, policy)
        except VerificationError as exc:
            require(case["outcome"] == "REJECT" and type(exc).__name__ == case["error_type"]
                    and case["reason_prefix"] in str(exc), f'{case["id"]} wrong refusal type or reason')
            results.append({"id": case["id"], "outcome": "REJECT", "error_type": type(exc).__name__,
                            "reason": case["reason_prefix"], "status": "PASS"})
        else:
            require(case["outcome"] == "ACCEPT", f'{case["id"]} accepted negative')
            results.append({"id": case["id"], "outcome": "ACCEPT", "status": "PASS",
                            "checks": ["Fulcio chain", "Rekor inclusion and checkpoint",
                                       "certificate identity", "OIDC issuer", "artifact SHA-256",
                                       "publisher signature"]})
    return {"results": results, "artifact_sha256": PINS["artifact"][1],
            "bundle_sha256": PINS["bundle"][1], "binary_size": PINS["artifact"][0],
            "bundle_size": PINS["bundle"][0], "trusted_root_sha256": TRUST_ROOT_SHA256,
            "rekor_log_index": "3341261933", "expected_identity": IDENTITY, "expected_issuer": ISSUER}
