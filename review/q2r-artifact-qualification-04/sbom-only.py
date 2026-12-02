"""Prelaunch boundary for fixed SPDX. Call with raw bytes before invoking Grype."""
import hashlib
import json

def validate(raw, expected_sha256):
    if len(raw) > 2_000_000 or not raw.startswith((b"{", b"\n", b" ")):
        raise ValueError("INPUT_FORMAT_REJECTED")
    try:
        spdx = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("SBOM_DECODE_REJECTED") from exc
    if not isinstance(spdx,dict) or spdx.get("spdxVersion")!="SPDX-2.3" or spdx.get("SPDXID")!="SPDXRef-DOCUMENT" or not spdx.get("packages"):
        raise ValueError("SPDX_PROFILE_REJECTED")
    if hashlib.sha256(raw).hexdigest()!=expected_sha256:
        raise ValueError("INPUT_DIGEST_REJECTED")
    return spdx
