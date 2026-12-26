"""O4 draft offline gate for approval before the first side effect.

A durable conditional write, route authorization and trusted clock remain
caller obligations. This module contains no side-effect executor.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import re


class Refused(ValueError):
    pass


@dataclass(frozen=True)
class Scope:
    project: str
    environment: str
    partition: str
    account_id: str
    region: str


@dataclass(frozen=True)
class Approval:
    scope: Scope
    policy_digest: str
    request_digest: str
    target: str
    issued_at: datetime
    ttl_seconds: int
    approval_id: str
    operation_id: str


@dataclass(frozen=True)
class Consumption:
    consumption_id: str
    approval_id: str
    operation_id: str
    consumed_at: datetime
    fence: int
    claim_version: int
    transaction_id: str
    policy_sha256: str
    lease_owner: str
    state_version: int


@dataclass(frozen=True)
class ConsumptionExpectation:
    """Exact values from the trusted transaction and lease readback."""

    consumption_id: str
    transaction_id: str
    lease_owner: str
    fence: int
    claim_version: int
    state_version: int


def first_effect(*, approval, approved_scope, policy_digest, request_digest, target,
                 latest_consumption_receipt, expected_consumption, now):
    """Validate a readback for an offline draft. This cannot consume or execute."""
    if type(approval.ttl_seconds) is not int or not 1 <= approval.ttl_seconds <= 900:
        raise Refused("approval-ttl")
    if not all(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)
               for digest in (policy_digest, request_digest)):
        raise Refused("approval-digest")
    if (approval.scope, approval.policy_digest, approval.request_digest, approval.target) != (
            approved_scope, policy_digest, request_digest, target):
        raise Refused("approval-binding")
    if not isinstance(latest_consumption_receipt, Consumption) or not isinstance(
            expected_consumption, ConsumptionExpectation):
        raise Refused("no-verified-one-time-consumption")
    receipt = latest_consumption_receipt
    if not all(isinstance(at, datetime) and at.utcoffset() == timedelta(0)
               for at in (approval.issued_at, now, receipt.consumed_at)):
        raise Refused("unverified-clock")
    expires_at = approval.issued_at.astimezone(timezone.utc) + timedelta(seconds=approval.ttl_seconds)
    if not approval.issued_at <= receipt.consumed_at <= now < expires_at:
        raise Refused("approval-expired-or-not-yet-valid")
    if not all(isinstance(value, str) and value.strip() and len(value) <= 160
               for value in (approval.approval_id, approval.operation_id, receipt.consumption_id,
                             receipt.transaction_id, receipt.lease_owner)):
        raise Refused("consumption-identity")
    if (receipt.approval_id, receipt.operation_id, receipt.policy_sha256) != (
            approval.approval_id, approval.operation_id, policy_digest):
        raise Refused("consumption-binding")
    if not all(type(value) is int and value > 0
               for binding in (receipt, expected_consumption)
               for value in (binding.fence, binding.claim_version, binding.state_version)):
        raise Refused("consumption-versions")
    if ConsumptionExpectation(receipt.consumption_id, receipt.transaction_id, receipt.lease_owner,
                              receipt.fence, receipt.claim_version, receipt.state_version) != expected_consumption:
        raise Refused("consumption-readback-mismatch")
    return {"eligibility": "DRAFT_ONLY", "side_effect": "PROHIBITED"}


def consume_intent(approval, *, binding, now, receipt_id, expected):
    """Return an offline transaction description. No SDK, call, grant or execution."""
    token = re.compile(r"[A-Za-z0-9_.:-]{1,160}")
    sha = re.compile(r"[0-9a-f]{64}")
    if not isinstance(approval, Approval) or not isinstance(expected, ConsumptionExpectation):
        raise Refused("wrong-contract")
    ids = (approval.operation_id, approval.approval_id, receipt_id, expected.transaction_id, expected.lease_owner)
    if not all(isinstance(v, str) and token.fullmatch(v) for v in ids):
        raise Refused("bad-identity")
    if not all(isinstance(v, str) and sha.fullmatch(v) for v in (binding, approval.policy_digest, approval.request_digest)):
        raise Refused("bad-binding")
    if receipt_id != expected.consumption_id or not all(type(v) is int and v > 0 for v in
            (expected.fence, expected.claim_version, expected.state_version)):
        raise Refused("stale-lease")
    if type(approval.ttl_seconds) is not int or not 1 <= approval.ttl_seconds <= 900:
        raise Refused("bad-ttl")
    if not all(isinstance(t, datetime) and t.utcoffset() == timedelta(0)
               for t in (approval.issued_at, now)):
        raise Refused("untrusted-clock")
    if not approval.issued_at <= now < approval.issued_at + timedelta(seconds=approval.ttl_seconds):
        raise Refused("outside-approval")
    pk = {"S": "OP#" + approval.operation_id}
    names = {"#b":"binding","#s":"state","#e":"expires_at","#r":"receipt",
             "#f":"fence","#c":"claim_version","#v":"state_version","#l":"lease_owner","#t":"transaction_id"}
    vals = {":b":{"S":binding}, ":a":{"S":"APPROVED"}, ":d":{"S":"CONSUMED"},
            ":n":{"N":str(int(now.timestamp()))}, ":r":{"S":receipt_id},
            ":f":{"N":str(expected.fence)}, ":c":{"N":str(expected.claim_version)},
            ":v":{"N":str(expected.state_version)}, ":l":{"S":expected.lease_owner},
            ":t":{"S":expected.transaction_id}}
    return {"TransactItems":[
        {"Update":{"TableName":"ops-operations","Key":{"PK":pk,"SK":{"S":"APPROVAL#"+approval.approval_id}},
                   "ConditionExpression":"#b = :b AND #s = :a AND #e > :n AND #f = :f AND #c = :c AND #v = :v AND #l = :l AND #t = :t",
                   "UpdateExpression":"SET #s = :d, #r = :r","ExpressionAttributeNames":names,"ExpressionAttributeValues":vals}},
        {"Put":{"TableName":"ops-idempotency","Item":{"PK":pk,"receipt":{"S":receipt_id},"binding":{"S":binding}},
                "ConditionExpression":"attribute_not_exists(PK)"}}]}
