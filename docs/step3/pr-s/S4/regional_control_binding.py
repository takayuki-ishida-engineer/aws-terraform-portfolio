"""Bind pinned CSPM documentation to the regional control draft."""

from hashlib import sha256

from integration_catalog import strict_json


# Independent documentation readback (CA Central, 2026-12-02).
BASE_MATRIX_SHA256 = "54138596dc45cc733f3dc94eed294e6f7b82fb1938035f8ea4b9caed92706ad3"
REGIONAL_SOURCE_SHA256 = "171cea315a8526dfe70a2014ca257d0ffd35d4f477f81e6803c768d5326e3888"
UNAVAILABLE_CA = frozenset({
    "AppRunner.1",
    "AppRunner.2",
    "BedrockAgentCore.3",
    "CloudFront.1",
    "CloudFront.10",
    "CloudFront.12",
    "CloudFront.13",
    "CloudFront.14",
    "CloudFront.15",
    "CloudFront.16",
    "CloudFront.17",
    "CloudFront.3",
    "CloudFront.4",
    "CloudFront.5",
    "CloudFront.6",
    "CloudFront.7",
    "CloudFront.8",
    "CloudFront.9",
    "CodeArtifact.1",
    "CodeGuruProfiler.1",
    "CodeGuruReviewer.1",
    "DynamoDB.3",
    "DynamoDB.7",
    "EC2.173",
    "EC2.24",
    "ECR.4",
    "FraudDetector.1",
    "FraudDetector.2",
    "FraudDetector.3",
    "FraudDetector.4",
    "GlobalAccelerator.1",
    "IAM.26",
    "IVS.1",
    "IVS.2",
    "IVS.3",
    "Inspector.3",
    "IoTTwinMaker.1",
    "IoTTwinMaker.2",
    "IoTTwinMaker.3",
    "IoTTwinMaker.4",
    "IoTWireless.1",
    "IoTWireless.2",
    "IoTWireless.3",
    "Kinesis.3",
    "RDS.31",
    "Route53.1",
    "Route53.2",
    "S3.24",
    "S3.25",
    "WAF.1",
    "WAF.6",
    "WAF.7",
    "WAF.8",
})

# Decisions below classify the requested policy, separate from Config coverage
# and the account prerequisites that still block activation.
INTENT_CA = {
    "CloudTrail.2": ("MANDATORY_ENABLE", "Periodic"),
    "Cognito.1": ("NOT_IN_SELECTED_STANDARDS", None),
    "RDS.38": ("NOT_IN_SELECTED_STANDARDS", None),
    "RDS.39": ("NOT_IN_SELECTED_STANDARDS", None),
    "ServiceCatalog.1": ("ENABLE_WITH_FSBP", "Change triggered"),
    "WorkSpaces.1": ("ENABLE_WITH_FSBP", None),
    "WorkSpaces.2": ("ENABLE_WITH_FSBP", None),
}


def regional_control(raw, *, expected_sha256, region, control_id):
    """Report documentary intent without enabling controls or inferring live coverage."""
    if not isinstance(raw, bytes) or sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("regional-evidence-integrity")
    matrix = strict_json(raw.decode("utf-8"))["by_region"]
    row = matrix.get(region, {}).get(control_id)
    if expected_sha256 != BASE_MATRIX_SHA256 or region != "ca-central-1":
        if row is None:
            return {"activation": "BLOCKED", "reason": "REGIONAL_ROW_MISSING"}
        if row["control"] == "DOCUMENTED_NOT_SUPPORTED":
            status = "CONTROL_DOCUMENTED_UNAVAILABLE"
        elif "DOCUMENTED_NO" in row["config_recording_types"].values():
            status = "CONFIG_RESOURCE_TYPE_DOCUMENTED_UNAVAILABLE"
        else:
            status = "CONTROL_SUPPORT_NOT_ESTABLISHED"
        return {"activation": "BLOCKED", "reason": status}

    unavailable = control_id in UNAVAILABLE_CA
    if row is None and not unavailable:
        return {"activation": "BLOCKED", "reason": "REGIONAL_ROW_MISSING"}
    configured = row["config_recording_types"] if row is not None else {}
    intent, cadence = INTENT_CA.get(control_id, ("STANDARD_MEMBERSHIP_REVIEW_REQUIRED", None))
    if unavailable:
        intent = "REGIONAL_EXCEPTION"
    result = {
        "activation": "BLOCKED",
        "reason": "CONTROL_DOCUMENTED_UNAVAILABLE" if unavailable else "CONTROL_DOCUMENTED_AVAILABLE",
        "regional_source_sha256": REGIONAL_SOURCE_SHA256,
        "standard_intent": intent,
        "cadence": cadence,
        "config_recording_types": configured,
        "live_status": "NOT_TESTED",
    }
    if control_id == "CloudTrail.2":
        result["activation_prerequisites"] = ["TRAIL_KMS_KEY", "ACCOUNT_AND_RECORDER_REVIEW"]
    if unavailable and control_id.startswith("CloudFront."):
        result["exception_relocation"] = "EXPLICIT_US_EAST_1_DECISION_REQUIRED"
    return result
