"""Q2D/Q2I interface preflight using the existing read-only INT-00 schemas.

The adapter caller supplies independently obtained bytes and the expected context
digest. This performs no Terraform, network, state or credential operations.
"""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys

from integration_catalog import strict_json

ROOT = Path(__file__).resolve().parents[2]
VENDOR = ROOT / "kubernetes/vendor/fastjsonschema"
PIN = strict_json((ROOT / "kubernetes/dependencies.lock.json").read_text())["fastjsonschema"]["files"]
if not all(hashlib.sha256((VENDOR / path).read_bytes()).hexdigest() == expected for path, expected in PIN.items()):
    raise ValueError("fastjsonschema-integrity")
sys.path.insert(0, str(VENDOR))
import fastjsonschema


class BindingError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise BindingError(reason)


def digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def instant(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


@lru_cache(maxsize=1)
def catalog():
    def load(path):
        return strict_json((ROOT / path).read_text(encoding="utf-8"))

    contracts = load("infra/catalog/interfaces/contracts.json")
    payloads = {**contracts["interface_payload_schemas"],
                "network-v1": contracts["network_v1_schema"], "network-v2": contracts["network_v2_schema"]}
    return (
        {row["edge_id"]: row for row in load("infra/catalog/dependencies.json")["phase_edges"]},
        {item["interface_id"]: item["version"] for item in contracts["interfaces"]},
        {row["root_id"]: row for row in load("scripts/local-workflow/root_catalog.json")["roots"]},
        fastjsonschema.compile(contracts["interface_envelope_v2_schema"], use_default=False),
        fastjsonschema.compile(contracts["interface_trusted_context_schema"], use_default=False),
        {name: fastjsonschema.compile(schema, use_default=False) for name, schema in payloads.items()},
    )


def same_scope_arns(value, scope):
    """Reject a payload ARN pointing to a different account or region."""
    if isinstance(value, dict):
        return all(same_scope_arns(item, scope) for item in value.values())
    if isinstance(value, list):
        return all(same_scope_arns(item, scope) for item in value)
    if isinstance(value, str) and value.startswith("arn:"):
        fields = value.split(":", 5)
        return (len(fields) == 6 and fields[1] == scope["partition"]
                and fields[3] in ("", scope["region"])
                and fields[4] in ("", scope["account_id"]))
    return True


def bind_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes,
              context_digest, predicate_value=None, now):
    """Return a preflight status; READY_OFFLINE does not activate an interface."""
    edges, versions, roots, check_envelope, check_context, payloads = catalog()
    require(edge_id in edges, "unknown-edge")
    edge = edges[edge_id]
    require(edge["consumer"] == consumer_phase, "wrong-consumer-phase")
    if edge["required_when"]:
        if predicate_value is None:
            return {"status": "BLOCKED", "reason": "predicate-unresolved"}
        require(type(predicate_value) is bool, "invalid-predicate")
        if not predicate_value:
            require(envelope is None, "inactive-edge-has-envelope")
            return {"status": "NOT_SELECTED"}
    else:
        require(predicate_value is None, "unexpected-predicate")
    if envelope is None:
        return {"status": "BLOCKED", "reason": "envelope-missing"}
    if context_bytes is None or context_digest is None:
        return {"status": "BLOCKED", "reason": "independent-context-missing"}
    require(isinstance(context_bytes, bytes) and len(context_bytes) <= 4_000_000, "context-size")
    require(hashlib.sha256(context_bytes).hexdigest() == context_digest, "independent-context-digest")
    try:
        context = strict_json(context_bytes.decode("utf-8"))
        check_context(context)
        check_envelope(envelope)
        inner = dict(context)
        expected_inner = inner.pop("context_sha256")
        require(digest(inner) == expected_inner, "context-self-digest")
        start, end = instant(envelope["issued_at"]), instant(envelope["expires_at"])
        retrieval, recorded_now = instant(context["retrieved_at"]), instant(context["now"])
    except (fastjsonschema.JsonSchemaException, UnicodeError, ValueError) as exc:
        if isinstance(exc, BindingError):
            raise
        raise BindingError("schema-or-clock") from exc
    require(now.tzinfo is not None and retrieval <= recorded_now <= now
            and now - retrieval <= timedelta(minutes=30) and start <= now < end, "stale-or-future-input")
    name = edge["interface_id"]
    require(name in payloads and name in versions, "unavailable-interface-schema")
    require((envelope["interface_id"], envelope["interface_version"]) == (name, versions[name]), "wrong-interface")
    for role in ("producer", "consumer"):
        phase = edge[role]
        require(envelope[role] == {"root": phase.split(":", 1)[0], "phase": phase}, "wrong-" + role)
    scope = envelope["deployment_scope"]
    require(scope == expected_scope == envelope["resource_scope"], "scope-mismatch")
    require(envelope["evidence_class"] == "OFFLINE", "offline-evidence-required")
    require(envelope["source_commit"] in context["reviewed_commits"], "unreviewed-producer")
    try:
        payloads[name](envelope["payload"])
    except fastjsonschema.JsonSchemaException as exc:
        raise BindingError("payload-schema") from exc
    require(digest(envelope["payload"]) == envelope["payload_sha256"], "payload-digest")
    require(same_scope_arns(envelope["payload"], scope), "foreign-payload-arn")
    state = envelope["state_identity"]
    root = envelope["producer"]["root"]
    require(state["root"] == root and state["backend_kind"] in roots[root]["backend_modes"], "state-owner")
    if state["backend_kind"] == "S3":
        require(state["state_key"] == roots[root]["s3_key_template"].format(**scope), "state-key")
    else:
        require(re.fullmatch(r"[a-z0-9_-]+(?:/[a-z0-9_-]+)*/terraform\.tfstate|terraform\.tfstate",
                             state["state_key"]) is not None, "state-key")
    known_state = context["state_registry"].get(root)
    if known_state is None:
        return {"status": "BLOCKED", "reason": "state-identity-missing"}
    require(all(known_state.get(key) == value for key, value in state.items()), "state-identity-changed")
    pending = sorted(g for g in edge["evidence_gate_ids"] if context["gate_status"].get(g) != "CLOSED")
    if pending or envelope["readiness"] != {"state": "READY", "open_gates": []}:
        return {"status": "BLOCKED", "reason": "readiness", "gates": pending}
    require(state["lineage"] is not None, "absent-state-not-ready")
    subject = {"interface_id": name, "producer": envelope["producer"], "consumer": envelope["consumer"],
               "source_commit": envelope["source_commit"], "payload_sha256": envelope["payload_sha256"]}
    approval = context["approvals"].get(envelope["approval_ref"])
    if approval is None or not envelope["evidence_refs"]:
        return {"status": "BLOCKED", "reason": "approval-or-evidence-missing"}
    require(approval["status"] == "APPROVED" and approval["scope"] == scope and approval["subject"] == subject
            and instant(approval["expires_at"]) > now, "approval-scope-or-freshness")
    for ref in envelope["evidence_refs"]:
        item = context["evidence_catalog"].get(ref)
        require(item is not None and item["status"] == "VERIFIED" and item["scope"] == scope
                and item["class"] == "OFFLINE" and item["subject"] == subject and instant(item["expires_at"]) > now,
                "evidence-scope-or-freshness")
    return {"status": "READY_OFFLINE", "edge": edge_id, "payload": envelope["payload"]}


def bind_root(root, phases, scope, envelopes, predicates, *, context_bytes, context_digest, now):
    """Resolve only the declared input edges of an ordered Root operation."""
    edges, _, roots, *_ = catalog()
    require(root in roots and isinstance(phases, (list, tuple)) and len(phases) == len(set(phases)) > 0,
            "invalid-root-selection")
    known = {row["consumer"] for row in edges.values()} | {row["producer"] for row in edges.values()}
    require(all(phase in known and phase.split(":", 1)[0] == root for phase in phases), "unknown-root-phase")
    incoming = {edge: row for edge, row in edges.items() if row["consumer"] in phases}
    require(isinstance(envelopes, dict) and set(envelopes) <= incoming.keys(), "unexpected-root-envelope")
    candidates = {row["required_when"] for row in incoming.values() if row["required_when"]}
    require(isinstance(predicates, dict) and set(predicates) <= candidates, "unexpected-root-predicate")
    return {edge: bind_edge(edge, envelopes.get(edge), consumer_phase=row["consumer"],
                            expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                            predicate_value=predicates.get(row["required_when"]), now=now)
            for edge, row in incoming.items()}
