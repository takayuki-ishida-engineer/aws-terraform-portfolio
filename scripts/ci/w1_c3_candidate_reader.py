"""W1 C3 offline pre-screen. No registered reader, receipt, file I/O or CLI.

Return None only for structurally equivalent *candidate* projections. Neither
these bytes nor this return value can authorize a handoff or prove provenance.
No call from a protected host is proposed by this unit.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re


# A: handoff.py#L133-L151 and contracts.json::interface_payload_schemas/selection-ref.
EDGES = (
    "E093", "E094", "E095", "E096", "E097", "E098", "E099",
    "E100", "E101", "E102", "E103", "E104", "E105", "E106",
)
# Fingerprint of A:contracts.json/interface_payload_schemas/selection-ref only.
# This offline candidate-format pin does not register A, a reader or a Writer.
SCHEMA_PROJECTION = "8f2fb5776b4d16fa0892198b9384b1581e392ff50ad55379dbd52412a1ce6384"
TICKET = {"edge", "producer_commit", "producer_tree", "selection_sha256", "payload_sha256", "expires_at"}
CAPS = {"issued_at", "envelope_end", "approval_end", "reader_end", "issuer_end",
        "reservation_end", "context_retrieved_at", "evidence_ends"}


class CandidateRejected(ValueError):
    """No operational output. Exception messages contain no input bytes."""


def _check(ok, reason):
    if not ok:
        raise CandidateRejected(reason)


def _keys(obj, required):
    _check(type(obj) is dict and set(obj) == set(required), "fields")


def _pairs(items):
    obj = {}
    for k, v in items:
        _check(k not in obj, "duplicate-key")
        obj[k] = v
    return obj


def _nonfinite(_token):
    raise CandidateRejected("nonfinite")


def _read(raw):
    _check(type(raw) is bytes and 0 < len(raw) <= 4_000_000, "raw-size")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_nonfinite)
    except CandidateRejected:
        raise
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        raise CandidateRejected("raw-json") from None


def _time(value):
    _check(type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value), "utc-second")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise CandidateRejected("utc-second") from None


def _hex(value, n):
    return type(value) is str and len(value) == n and re.fullmatch("[0-9a-f]+", value) is not None


def _sha(obj):
    # All accepted keys/values are ASCII from closed sets, or restricted identifiers.
    raw = json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def _payload(obj, selector_fields):
    _keys(obj, {"cloud_provider", "scope", "selection"})
    scope = obj["scope"]
    _keys(scope, {"project", "environment", "partition", "account_id", "region"})
    _check(obj["cloud_provider"] == scope["partition"] == "aws" and scope["region"] == "ca-central-1"
           and scope["environment"] == "prod", "scope")
    project = scope["project"]
    _check(type(project) is str and re.fullmatch(r"[a-z]([a-z0-9-]{0,8}[a-z0-9])?", project)
           and not re.search("aws|amazon|cognito", project), "scope-project")
    _check(type(scope["account_id"]) is str and re.fullmatch("[0-9]{12}", scope["account_id"])
           and scope["account_id"] != "000000000000", "scope-account")
    s = obj["selection"]
    _keys(s, {"interface_version", "environment", "or", "and", "optional", "sha256"})
    _check(type(s["interface_version"]) is int and s["interface_version"] == 1
           and s["environment"] == "prod", "selection-version")
    domains = selector_fields["or"]["properties"]
    _keys(s["or"], domains)
    for k, rule in domains.items():
        _check(type(s["or"][k]) is str and s["or"][k] in rule["enum"], "selector")
    for name in ("and", "optional"):
        _keys(s[name], selector_fields[name]["required"])
        _check(all(type(v) is bool for v in s[name].values()), "selector-bool")
    _check(_hex(s["sha256"], 64) and s["sha256"] == _sha({k: v for k, v in s.items() if k != "sha256"}), "selection-sha")


def _window(end, caps, now):
    _keys(caps, CAPS)
    issue = _time(caps["issued_at"])
    approval_end = _time(caps["approval_end"])
    retrieved = _time(caps["context_retrieved_at"])
    evidence = caps["evidence_ends"]
    _check(type(evidence) is dict and 0 < len(evidence) <= 128
           and all(type(i) is str and re.fullmatch("[A-Za-z0-9_.:-]{1,128}", i) for i in evidence), "evidence-set")
    _check(timedelta(seconds=1) <= approval_end - issue <= timedelta(seconds=900)
           and issue <= now < end and retrieved <= now and end - retrieved <= timedelta(minutes=30), "window")
    for limit in ("envelope_end", "approval_end", "issuer_end", "reader_end", "reservation_end"):
        _check(end <= _time(caps[limit]), "deadline")
    for limit in evidence.values():
        _check(end <= _time(limit), "evidence-deadline")


def screen_full_candidate(raw, *, clock_utc, selection_schema_bytes):
    """Check all 14 in one call. No subset retry, evidence attestation or delivery.

    caps, tickets, and the clock argument are observations for this *screen*
    only. A real host must obtain, authenticate and consume its own reservation
    and independently re-read the producer/consumer and revocations at commit.
    """
    now = _time(clock_utc)
    schema = _read(selection_schema_bytes)
    try:
        schema_hash = _sha(schema)
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise CandidateRejected("schema-projection") from None
    _check(schema_hash == SCHEMA_PROJECTION, "schema-projection")
    selector_fields = schema["properties"]["selection"]["properties"]
    batch = _read(raw)
    _keys(batch, {"candidate_version", "by_edge"})
    _check(type(batch["candidate_version"]) is int and batch["candidate_version"] == 1, "candidate-version")
    rows = batch["by_edge"]
    _keys(rows, EDGES)
    first = None
    for edge in EDGES:
        row = rows[edge]
        _keys(row, {"technology_selection_reference", "selection_receipt_candidate", "observed_caps"})
        payload, ticket = row["technology_selection_reference"], row["selection_receipt_candidate"]
        _payload(payload, selector_fields)
        _keys(ticket, TICKET)
        _check(ticket["edge"] == edge and _hex(ticket["producer_commit"], 40)
               and _hex(ticket["producer_tree"], 40), "ticket-source")
        _check(ticket["selection_sha256"] == payload["selection"]["sha256"]
               and ticket["payload_sha256"] == _sha(payload), "ticket-digest")
        _window(_time(ticket["expires_at"]), row["observed_caps"], now)
        generation = (ticket["producer_commit"], ticket["producer_tree"], ticket["selection_sha256"],
                      ticket["payload_sha256"], payload)
        if first is None:
            first = generation
        _check(generation == first, "mixed-generation")
    return None
