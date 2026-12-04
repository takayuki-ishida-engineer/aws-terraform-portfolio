"""Verify independent Identity Center and managed-policy readbacks before an access plan."""
from hashlib import sha256
import re

from integration_catalog import strict_json


INSTANCE_FIELDS = ("instance_type", "instance_arn", "instance_region", "instance_owner_account_id", "identity_store_id")
ACCOUNT = r"[0-9]{12}"
POLICY = ("Portfolio-Developer-SecretsManager", "/")


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def verify_access_prerequisite(candidate, raw_readback, *, approved_scope, approved_targets, readback_sha256):
    """Bind exact scope and already existing policy references. Performs no IAM operations."""
    check(isinstance(raw_readback, bytes) and len(raw_readback) <= 262144
          and sha256(raw_readback).hexdigest() == readback_sha256, "identity-center-readback-digest")
    evidence = strict_json(raw_readback.decode())
    expected_fields = {"scope", "instance_mode", "argo_enabled", "permission_set_required",
                       "multi_account_permissions_enabled", "identity_mapping_refs", "support_evidence_ref",
                       "permission_set_policy_refs", *INSTANCE_FIELDS}
    check(isinstance(candidate, dict) and set(candidate) == expected_fields and isinstance(evidence, dict)
          and set(evidence) == {"scope", "instance", "capabilities", "policy_refs", "support_evidence_ref", "support_status"},
          "identity-center-prerequisite-shape")
    check(candidate["instance_mode"] == "existing" and isinstance(approved_scope, dict)
          and set(approved_scope) == {"project", "environment", "partition", "account_id", "region"}
          and approved_scope["partition"] == "aws" and matches(ACCOUNT, approved_scope["account_id"])
          and candidate["scope"] == evidence["scope"] == approved_scope,
          "identity-center-existing-scope")
    instance = evidence["instance"]
    check(isinstance(instance, dict) and instance == {key: candidate[key] for key in INSTANCE_FIELDS}
          and matches(r"arn:aws:sso:::instance/(?:sso)?ins-[A-Za-z0-9]+", instance["instance_arn"])
          and matches(r"[a-z]{2}(?:-[a-z]+)+-[0-9]+", instance["instance_region"])
          and matches(ACCOUNT, instance["instance_owner_account_id"])
          and isinstance(instance["identity_store_id"], str) and bool(instance["identity_store_id"].strip()),
          "identity-center-instance-identity")
    instance_type = instance["instance_type"]
    check(instance_type != "ACCOUNT" or instance["instance_owner_account_id"] == approved_scope["account_id"],
          "identity-center-account-instance-owner")
    caps = evidence["capabilities"]
    fields = {"permission_set_required", "multi_account_permissions_enabled", "argo_enabled"}
    check(instance_type in ("ORGANIZATION", "ACCOUNT") and isinstance(caps, dict)
          and set(caps) == {"permission_sets", "multi_account", "argo"}
          and all(type(candidate[key]) is bool for key in fields)
          and all(type(enabled) is bool for enabled in caps.values()), "identity-center-unsupported-instance")
    needs_permissions = candidate["permission_set_required"] or candidate["multi_account_permissions_enabled"]
    check(not candidate["multi_account_permissions_enabled"] or candidate["permission_set_required"],
          "identity-center-unsupported-instance")
    check(not needs_permissions or (instance_type == "ORGANIZATION" and caps["permission_sets"]
          and (not candidate["multi_account_permissions_enabled"] or caps["multi_account"])),
          "identity-center-unsupported-instance")
    # This portfolio's permission-set route does not authorize Argo on an account instance.
    mappings = candidate["identity_mapping_refs"]
    check(isinstance(mappings, list) and all(isinstance(ref, str) and ref.strip() for ref in mappings)
          and len(set(mappings)) == len(mappings), "identity-center-mapping-inventory")
    check(not candidate["argo_enabled"] or (instance_type == "ORGANIZATION" and caps["argo"]
          and bool(mappings)), "identity-center-unsupported-instance")
    check(isinstance(candidate["support_evidence_ref"], str) and candidate["support_evidence_ref"].strip()
          and candidate["support_evidence_ref"] == evidence["support_evidence_ref"]
          and evidence["support_status"] == "VERIFIED", "identity-center-support-evidence")

    def policies(rows, *, observed):
        check(isinstance(rows, list), "identity-center-policy-inventory")
        found = {}
        required = {"account_id", "name", "path", "policy_sha256"}
        for item in rows:
            check(isinstance(item, dict) and set(item) == (required | {"present"} if observed else required)
                  and matches(ACCOUNT, item["account_id"]) and item["account_id"] not in found
                  and (item["name"], item["path"]) == POLICY
                  and matches(r"[a-f0-9]{64}", item["policy_sha256"])
                  and (not observed or item["present"] is True), "identity-center-policy-reference")
            found[item["account_id"]] = item["policy_sha256"]
        return found

    check(isinstance(approved_targets, frozenset) and all(matches(ACCOUNT, item) for item in approved_targets),
          "identity-center-target-inventory")
    planned = policies(candidate["permission_set_policy_refs"], observed=False)
    observed = policies(evidence["policy_refs"], observed=True)
    check(planned == observed and ((needs_permissions and bool(approved_targets) and set(planned) == approved_targets)
          or (not needs_permissions and not planned)), "identity-center-policy-readback")
    return {"status": "VERIFIED_OFFLINE", "instance_type": instance_type, "policy_accounts": len(observed),
            "execution_authorized": False}
