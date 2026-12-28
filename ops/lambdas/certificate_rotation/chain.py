"""Successor receipts of a certificate rotation: one append-only chain per TLS section. Pure functions.

The older receipts stay as they are. A FORMAT 1 receipt (k8s_certs, k8s_runtime) is only named with its digest, never
rewritten. Each receipt names the digest of the one before it, so a lost, changed or reordered receipt is found.

  PREPARED     a new certificate exists, no consumer uses it
  DUAL         every consumer accepts the old and the new certificate (approved with the digest of the readback)
  ACTIVE       the reference parameter names the new certificate (approved)
  RETIRED      the old certificate is deleted, nothing uses it (approved)
  ROLLED_BACK  the reference parameter names the old certificate again (approved)
  ABANDONED    the new certificate is deleted, nothing uses it (approved)

The very first certificate has no predecessor. Its rotation ends with ACTIVE, and the next one starts from there.
"""
from datetime import datetime, timedelta
import hashlib
import json
import re

SECTIONS = ("origin-client", "backend-client")
NEXT = {None: {"PREPARED"}, "PREPARED": {"DUAL", "ABANDONED"}, "DUAL": {"ACTIVE", "ABANDONED"}, "ACTIVE": {"RETIRED", "ROLLED_BACK"},
        "RETIRED": {"PREPARED"}, "ROLLED_BACK": {"ABANDONED"}, "ABANDONED": {"PREPARED"}}
FIELDS = {"schema", "section", "rotation_id", "transition_id", "sequence", "previous_sha256", "state", "old", "new", "approval", "fence", "parameter",
          "route_evidence_sha256", "base_receipt", "created_at"}
CERTIFICATE = {"certificate_arn", "certificate_sha256", "spki_sha256", "not_after"}
HEX = re.compile(r"[0-9a-f]{64}")
IDENT = re.compile(r"[a-z0-9-]{8,80}")
ARN = re.compile(r"arn:aws:acm:[a-z0-9-]+:[0-9]{12}:certificate/[0-9a-f-]{36}")
SENTINEL = "UNINITIALIZED"


class ChainError(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise ChainError(reason)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def utc(text):
    value = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    need(value.utcoffset() == timedelta(0), "time_without_utc")
    return value


def certificate(row, reason):
    need(isinstance(row, dict) and set(row) == CERTIFICATE and ARN.fullmatch(row["certificate_arn"] or "") and HEX.fullmatch(row["certificate_sha256"] or "")
         and HEX.fullmatch(row["spki_sha256"] or "") and utc(row["not_after"]), reason)


def form(row):
    """Shape of one receipt, without its neighbours."""
    need(isinstance(row, dict) and set(row) == FIELDS and row["schema"] == "certificate-successor-v3" and row["state"] in NEXT, "receipt_fields")
    need(row["section"] in SECTIONS and all(type(row[name]) is int and row[name] >= 1 for name in ("sequence", "fence")), "receipt_position")
    need(all(IDENT.fullmatch(str(row[name])) for name in ("rotation_id", "transition_id")) and utc(row["created_at"]), "receipt_identity")
    certificate(row["new"], "new_certificate")
    if row["old"] is not None:
        certificate(row["old"], "old_certificate")
        need(all(row["old"][name] != row["new"][name] for name in ("certificate_arn", "certificate_sha256", "spki_sha256")), "same_key_twice")
    base = row["base_receipt"]
    need(base is None or (set(base) == {"format", "registration_uid", "sha256"} and base["format"] == 1 and HEX.fullmatch(base["sha256"])), "base_receipt")
    given = row["approval"]
    need(given is None if row["state"] == "PREPARED" else isinstance(given, dict) and set(given) == {"operation", "requester", "approver", "request_sha256"}
         and given["requester"] != given["approver"] and HEX.fullmatch(given["request_sha256"] or ""), "approval")
    parameter = row["parameter"]
    if row["state"] in ("ACTIVE", "ROLLED_BACK"):
        need(isinstance(parameter, dict) and set(parameter) == {"name", "version"} and type(parameter["version"]) is int and parameter["version"] >= 2, "parameter_version")
    else:
        need(parameter is None, "parameter_not_expected")
    need((HEX.fullmatch(row["route_evidence_sha256"] or "") is not None) == (row["state"] in ("DUAL", "ACTIVE", "RETIRED", "ROLLED_BACK")), "route_evidence")


def ended(row):
    """True when a new rotation may start after this receipt."""
    return row is None or row["state"] in ("RETIRED", "ABANDONED") or (row["state"] == "ACTIVE" and row["old"] is None)


def in_use(row):
    """The certificate that the consumers use after this receipt, None before the first switch."""
    return None if row is None else row["new"] if row["state"] in ("ACTIVE", "RETIRED") else row["old"]


def verify(rows):
    """Check a whole chain of one section, oldest first. Returns the last receipt or None."""
    last = None
    for number, row in enumerate(rows, 1):
        form(row)
        need(row["sequence"] == number and row["previous_sha256"] == (digest(last) if last else None), "chain_broken")
        need(row["state"] in NEXT[last["state"] if last else None] or (row["state"] == "PREPARED" and ended(last)), "transition")
        if last:
            need(row["section"] == last["section"] and utc(row["created_at"]) >= utc(last["created_at"]), "section_or_time")
            need(row["fence"] >= last["fence"], "stale_fence")
        if row["state"] == "PREPARED":
            need(row["old"] == in_use(last) and (last is None or row["rotation_id"] != last["rotation_id"]), "wrong_predecessor")
        else:
            need((row["old"], row["new"], row["rotation_id"]) == (last["old"], last["new"], last["rotation_id"]), "certificate_drift")
        need(row["state"] not in ("RETIRED", "ROLLED_BACK") or row["old"] is not None, "nothing_to_retire_or_restore")
        last = row
    return last


def successor(rows, state, **values):
    """Next receipt for a verified chain."""
    last = verify(rows)
    row = {"schema": "certificate-successor-v3", "sequence": len(rows) + 1, "previous_sha256": digest(last) if last else None, "state": state,
           "fence": last["fence"] if last else 1, **dict.fromkeys(("approval", "parameter", "route_evidence_sha256", "base_receipt"))}
    if last and state != "PREPARED":
        row.update({name: last[name] for name in ("section", "rotation_id", "old", "new", "base_receipt")})
        if state in ("ACTIVE", "RETIRED", "ROLLED_BACK"):
            row["route_evidence_sha256"] = last["route_evidence_sha256"]
    row.update(values)
    verify([*rows, row])
    return row


def reference(rows, parameter_name):
    """What the api or edge root may consume: only a switched certificate with its exact parameter version."""
    need(verify(rows) is not None, "no_certificate")
    for row in reversed(rows):
        if row["state"] in ("ACTIVE", "ROLLED_BACK"):
            used = row["new"] if row["state"] == "ACTIVE" else row["old"]
            need(row["parameter"]["name"] == parameter_name, "parameter_name")
            return {"status": "READY", "section": row["section"], "certificate_arn": used["certificate_arn"], "parameter_name": parameter_name,
                    "parameter_version": row["parameter"]["version"], "receipt_sha256": digest(row), "not_after": used["not_after"]}
    raise ChainError("no_active_certificate")
