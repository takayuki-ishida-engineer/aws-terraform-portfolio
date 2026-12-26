"""Trusted caller only. Project R8 non-secret pairs, not authority or an on-disk tfvars file."""
import hashlib
import json
import re
from pathlib import Path
import w1_c3_candidate_reader as screen

EDGE_ROOT = dict(zip(screen.EDGES, (
    "artifactory", "data-streaming", "data-warehouse", "database", "external-services",
    "network-protection", "network", "observability", "ops-automation", "platform-addons",
    "platform", "registry", "security-baseline", "vault-config"), strict=True))
PAIR = ("technology_selection_reference", "selection_receipt_candidate")
_SCOPE = {"project", "account_id"}


def encode(item):
    return json.dumps(item, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def checksum(buf):
    return hashlib.sha256(buf).hexdigest()


def require(value, why):
    if not value:
        raise ValueError(why)


def _source_fields():
    path = Path(__file__).with_name("fixtures") / "w1-c3" / "selection-ref.schema.json"
    require(not path.is_symlink(), "schema-source")
    schema = screen._read(path.read_bytes())
    require(screen._sha(schema) == screen.SCHEMA_PROJECTION, "schema-pin")
    return schema["properties"]["selection"]["properties"]


_FIELDS = _source_fields()


def project(material, recipient_scopes, *, now_utc):
    """Return canonical JSON of each pair (not a file). No IO, role/receipt issuance or side effects."""
    screen._keys(material, {"generation","decision","scope","expires_at","pairs","pairs_sha256","receipt_sha256"})
    pairs, scope = material["pairs"], material["scope"]
    require(type(material["generation"]) is int and 0 < material["generation"] < 2**53
            and type(material["decision"]) is str
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.:_-]{1,126}", material["decision"]), "generation")
    screen._keys(pairs, EDGE_ROOT)
    screen._keys(recipient_scopes, EDGE_ROOT)
    screen._keys(scope, ("project","account_id","environment","partition","region"))
    require(screen._hex(material["receipt_sha256"],64)
            and checksum(encode(pairs)) == material["pairs_sha256"], "receipt-binding")
    now, end = screen._time(now_utc), screen._time(material["expires_at"])
    require(now < end, "stale-material")
    out, lineage = {}, None
    for edge in EDGE_ROOT:
        recipient = recipient_scopes[edge]
        screen._keys(recipient, _SCOPE)
        row = pairs[edge]
        screen._keys(row, PAIR)
        ref, ticket = row[PAIR[0]], row[PAIR[1]]
        screen._payload(ref, _FIELDS)
        screen._keys(ticket, screen.TICKET)
        require(ref["scope"] == scope and all(scope[k] == v for k,v in recipient.items()), "recipient")
        sel = ref["selection"]
        modes, features, optional = sel["or"], sel["and"], sel["optional"]
        require(not optional["vault_dynamic_credentials"] or modes["secrets_management"] == "hashicorp_vault", "vault")
        require((features["prometheus_collector"] or
                 (modes["metrics_storage"] == "amazon_managed_prometheus" and features["opentelemetry_adot"])), "collector")
        require(modes["apm"] != "splunk_appdynamics" or features["opentelemetry_adot"], "otel")
        require(ticket["edge"] == edge and screen._hex(ticket["producer_commit"],40)
                and screen._hex(ticket["producer_tree"],40)
                and ticket["selection_sha256"] == sel["sha256"]
                and ticket["payload_sha256"] == checksum(encode(ref))
                and end <= screen._time(ticket["expires_at"]), "pair-generation")
        observed = (ticket["producer_commit"],ticket["producer_tree"],ticket["payload_sha256"])
        require(lineage is None or lineage == observed, "sibling-generation")
        lineage = observed
        out[edge] = encode(row)
    return out


def check_effective(material, recipient_scopes, observed, *, now_utc):
    """Compare 14 independently evaluated non-secret three-key views. Not a receipt.
    Independent capture, root tree/plan identity, lock and time remain external inputs.
    Do not accept inferred pre-write or reconstructed tfvars as 'observed'.
    """
    projected = project(material, recipient_scopes, now_utc=now_utc)
    screen._keys(observed, EDGE_ROOT)
    for edge, expected in projected.items():
        raw = observed[edge]
        screen._keys(raw, (*PAIR, "w1_consumer_scope"))
        require(encode({k: raw[k] for k in PAIR}) == expected
                and encode(raw["w1_consumer_scope"]) == encode(recipient_scopes[edge]), "effective-mismatch")
