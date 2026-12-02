"""Check a selected CSPM control against independently pinned documentation."""

from hashlib import sha256

from integration_catalog import strict_json


def regional_control(raw, *, expected_sha256, region, control_id):
    """Report the documentary constraint while leaving account activation blocked."""
    if not isinstance(raw, bytes) or sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("regional-evidence-integrity")
    matrix = strict_json(raw.decode("utf-8"))["by_region"]
    row = matrix.get(region, {}).get(control_id)
    if row is None:
        return {"activation": "BLOCKED", "reason": "REGIONAL_ROW_MISSING"}
    if row["control"] == "DOCUMENTED_NOT_SUPPORTED":
        status = "CONTROL_DOCUMENTED_UNAVAILABLE"
    elif "DOCUMENTED_NO" in row["config_recording_types"].values():
        status = "CONFIG_RESOURCE_TYPE_DOCUMENTED_UNAVAILABLE"
    else:
        status = "CONTROL_SUPPORT_NOT_ESTABLISHED"
    return {"activation": "BLOCKED", "reason": status}
