"""O4 draft offline gate for approval before the first side effect.

A durable conditional write, route authorization and trusted clock remain
caller obligations. This module contains no side-effect executor.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta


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


def first_effect(*, approval, approved_scope, policy_digest, request_digest, target,
                 latest_consumption_receipt, now):
    if type(approval.ttl_seconds) is not int or not 1 <= approval.ttl_seconds <= 900:
        raise Refused("approval-ttl")
    if (approval.scope, approval.policy_digest, approval.request_digest, approval.target) != (
            approved_scope, policy_digest, request_digest, target):
        raise Refused("approval-binding")
    if now.tzinfo is None or approval.issued_at.tzinfo is None:
        raise Refused("unverified-clock")
    if not approval.issued_at <= now < approval.issued_at + timedelta(seconds=approval.ttl_seconds):
        raise Refused("approval-expired-or-not-yet-valid")
    if latest_consumption_receipt != "CONSUMED_ONCE_VERIFIED":
        raise Refused("no-verified-one-time-consumption")
    return {"eligibility": "DRAFT_ONLY", "side_effect": "PROHIBITED"}
