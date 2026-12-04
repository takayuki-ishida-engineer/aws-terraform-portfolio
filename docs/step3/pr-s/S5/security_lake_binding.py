"""Validate the existing organization Trail reference before any Lake plan."""

from hashlib import sha256
import re

from integration_catalog import strict_json


def organization_trail(raw, *, expected_sha256, scope, expected_arn, expected_owner, trail_home_region):
    if not isinstance(raw, bytes) or sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("trail-readback-integrity")
    record = strict_json(raw.decode("utf-8"))
    if record.get("scope") != scope or record.get("writer_mode") != "existing":
        raise ValueError("trail-scope-or-owner-mode")
    arn = record.get("trail_arn")
    if not isinstance(arn, str) or arn != expected_arn or record.get("organization_trail") is not True:
        raise ValueError("organization-trail-identity")
    pattern = r"arn:([^:]+):cloudtrail:([^:]+):([0-9]{12}):trail/([A-Za-z0-9_.-]{3,128})"
    identity = re.fullmatch(pattern, arn)
    if identity is None or identity.groups()[:3] != (scope["partition"], trail_home_region, expected_owner):
        raise ValueError("trail-arn-scope-or-owner")
    return {"status": "TRAIL_REFERENCE_MATCH", "activation": "BLOCKED", "trail_arn": arn}
