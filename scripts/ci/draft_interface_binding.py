"""Q2D/Q2I interface preflight using the existing read-only INT-00 schemas.

The adapter caller supplies independently obtained bytes and the expected context
digest. This performs no Terraform, network, state or credential operations.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from functools import lru_cache, wraps
import importlib.util
import hashlib
import ipaddress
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
    return _compile(*(strict_json((ROOT / path).read_text(encoding="utf-8")) for path in CATALOG_PATHS))


def _compile(contracts, dependencies, inventory):
    payloads = {**contracts["interface_payload_schemas"],
                "network-v1": contracts["network_v1_schema"], "network-v2": contracts["network_v2_schema"]}
    return (
        {row["edge_id"]: row for row in dependencies["phase_edges"]},
        {item["interface_id"]: item["version"] for item in contracts["interfaces"]},
        {row["root_id"]: row for row in inventory["roots"]},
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


CATALOG_PATHS = ("infra/catalog/interfaces/contracts.json", "infra/catalog/dependencies.json",
                 "scripts/local-workflow/root_catalog.json")
SELECTION_EDGES = frozenset(f"E{i:03}" for i in range(93, 107))
# Interface, producer phase, consumer phase, named output, exact consumer input.
STORAGE_EDGES = {
    "E107": ("storage-ref", "storage:base", "security-baseline:storage-bound",
             "storage_reference_candidate", "security_storage_reference"),
    "E108": ("audit-delivery-ref", "storage:base", "security-baseline:storage-bound",
             "audit_delivery_reference_candidate", "audit_storage_reference"),
    "E109": ("storage-ref", "storage:base", "backup:storage-bound",
             "storage_reference_candidate", "backup_storage_reference"),
    "E110": ("storage-ref", "storage:base", "data-streaming:storage-bound",
             "storage_reference_candidate", "streaming_storage_reference"),
    "E111": ("storage-ref", "storage:base", "data-warehouse:storage-bound",
             "storage_reference_candidate", "warehouse_storage_reference"),
}
SECURITY_EDGES = {
    "E112": ("audit-ref", "security-baseline:audit-ready", "external-services:audit-bound",
             "audit_service_reference_candidate", "sumologic.cloudtrail"),
    "E113": ("security-lake-ref", "security-baseline:lake-ready", "external-services:lake-bound",
             "security_lake_reference_candidate", "elastic.security_lake"),
}
_VENDOR_OUTPUT = "vendor_destination_reference_candidate"
DELIVERY_EDGES = {
    "E114": ("vendor-destination-ref", "external-services:configured", "observability:splunk-destination-bound",
             _VENDOR_OUTPUT, "log_stream_forwarder.logs"),
    "E115": ("storage-ref", "storage:base", "observability:log-failure-bound",
             "storage_reference_candidate", "log_stream_forwarder.logs"),
    "E116": ("storage-ref", "storage:base", "external-services:metrics-failure-bound",
             "storage_reference_candidate", "newrelic.metric_stream"),
    "E117": ("vendor-destination-ref", "external-services:configured", "observability:pagerduty-destination-bound",
             _VENDOR_OUTPUT, "event_integration_adapter.pagerduty.destination"),
}
_DELIVERY_KEYS = {"E114": "splunk_logs", "E115": "logs", "E116": "nr-metrics", "E117": "pagerduty_events"}
EGRESS_VAULT_EDGES = {
    "E118": ("egress-allowlist-ref", "network-protection:firewall", "observability:egress-bound",
             "egress_allowlist_reference_candidate", "event_integration_adapter.pagerduty"),
    "E119": ("hashicorp-vault-ref", "vault-config:configured", "platform-addons:vault-bound",
             "hashicorp_vault_reference_candidate", "vault-app-vso-template-contract"),
}
_EGRESS_CHAIN = ("network:base", "network-protection:firewall", "network-protection:ready",
                 "network:protected-routes", "network:ready", "observability:egress-bound")
_VAULT_CHAIN = ("platform:base", "platform-addons:prerequisites", "vault-config:configured",
                "platform-addons:vault-bound")
GENERATION_EDGES = (SELECTION_EDGES | frozenset(STORAGE_EDGES) | frozenset(SECURITY_EDGES)
                    | frozenset(DELIVERY_EDGES) | frozenset(EGRESS_VAULT_EDGES))
_STORAGE_PHASES = frozenset(row[2] for row in STORAGE_EDGES.values())
_STORAGE_PAIR = frozenset(("E107", "E108"))
_STORAGE_SELECTION = {"E107": "E105", "E108": "E105", "E110": "E094", "E111": "E095"}
STATE_EXTENSIONS = {"scope", "serial", "backend_identity"}
PRODUCER = {"root": "technology-selection", "phase": "technology-selection:resolved"}
OUTPUT = "selection_reference_candidate"


def _generation(edge_id):
    require(type(edge_id) is str and re.fullmatch(r"E[0-9]{3}", edge_id)
            and "E001" <= edge_id <= "E119", "unknown-edge")
    return edge_id in GENERATION_EDGES


def _boundary(function):
    @wraps(function)
    def guarded(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except BindingError:
            raise
        except Exception:
            raise BindingError("generation-input-invalid") from None
    return guarded


def _strict(raw, limit):
    require(type(raw) is bytes and len(raw) <= limit, "invalid-raw-input")
    try:
        value = strict_json(raw.decode("utf-8"))
        # Reject float tokens including integral-looking floats and overflow.
        pending = [value]
        while pending:
            item = pending.pop()
            if type(item) is float:
                raise ValueError
            if isinstance(item, dict):
                pending.extend(item.values())
            elif isinstance(item, list):
                pending.extend(item)
        return value
    except Exception:
        raise BindingError("invalid-generation-json") from None


def _file(relative):
    path = ROOT
    for part in relative.split("/"):
        path = path / part
        require(not path.is_symlink(), "unsafe-source-path")
    require(path.is_file(), "missing-source-file")
    return path


@_boundary
def _anchored(context_bytes, context_digest):
    require(type(context_bytes) is bytes and len(context_bytes) <= 4_000_000, "context-size")
    require(type(context_digest) is str and re.fullmatch("[0-9a-f]{64}", context_digest)
            and hashlib.sha256(context_bytes).hexdigest() == context_digest, "independent-context-digest")
    context = _strict(context_bytes, 4_000_000)
    anchors = context.get("catalog_anchors")
    require(type(anchors) is dict and set(anchors) == set(CATALOG_PATHS), "catalog-anchors")
    documents = []
    for name in CATALOG_PATHS:
        anchor = anchors[name]
        with _file(name).open("rb") as stream:
            raw = stream.read(4_000_001)
        require(len(raw) <= 4_000_000 and hashlib.sha256(raw).hexdigest() == anchor["raw_sha256"],
                "catalog-raw-identity")
        doc = strict_json(raw.decode("utf-8"))
        require(digest(doc) == anchor["canonical_sha256"], "catalog-canonical-identity")
        documents.append(doc)
    require(anchors[CATALOG_PATHS[2]] == {
        "raw_sha256": "b894720214ed7a995c13d90098b1685797d22f0f698ff009a36a20caa8551b9d",
        "canonical_sha256": "cff183fe5b8258ae611d1ce5460711f95b716d8bed5346bd230c3d888d40b573",
    }, "root-catalog-identity")
    compiled = _compile(*documents)
    compiled[4](context)
    require(digest({k: v for k, v in context.items() if k != "context_sha256"}) == context["context_sha256"],
            "context-self-digest")
    edges, versions, roots = compiled[:3]
    require(len(documents[1]["phase_edges"]) == 119 and set(edges) == {f"E{i:03}" for i in range(1, 120)}
            and len(documents[1]["predicates"]) == 66 and len(roots) == len(documents[2]["roots"]) == 26
            and len(versions) == len(documents[0]["interfaces"]) == 41 and versions["selection-ref"] == 1,
            "catalog-inventory")
    for key, (name, producer, consumer, output, _) in SECURITY_EDGES.items():
        descriptor = next(row for row in documents[0]["interfaces"] if row["interface_id"] == name)
        require(type(versions[name]) is int and versions[name] == 1 and descriptor["producer_output"] == output
                and {eid for eid, row in edges.items() if row["interface_id"] == name} == {key},
                "security-interface-inventory")
        require(edges[key] == dict(edge_id=key, interface_id=name, producer=producer, consumer=consumer,
                graph="deploy", required_when=None, evidence_gate_ids=["V-01", "B-05", "B-04"],
                evidence_gate_ids_rc01=["V01", "B05", "B04"], on_missing="BLOCK",
                readiness="VERIFIED_FOR_EXECUTION_CLASS", scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
                teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"),
                "security-edge-contract")
    for key, (name, producer, consumer, output, _) in EGRESS_VAULT_EDGES.items():
        descriptor = next(row for row in documents[0]["interfaces"] if row["interface_id"] == name)
        require(type(versions[name]) is int and descriptor == dict(
            interface_id=name, version=1, schema="interface-envelope-v2 + interface-payloads." + name,
            status="SPECIFIED_SOURCE_CANDIDATE", producer_output=output)
            and {eid for eid, row in edges.items() if row["interface_id"] == name} == {key},
            "egress-vault-interface")
        gates = ["V-01", "B-05", "B-04", "B-09"] if key == "E118" else ["V-01", "B-05", "V-02"]
        require(edges[key] == dict(edge_id=key, interface_id=name, producer=producer, consumer=consumer,
                graph="deploy", required_when=None, evidence_gate_ids=gates,
                evidence_gate_ids_rc01=[gate.replace("-", "") for gate in gates], on_missing="BLOCK",
                readiness="VERIFIED_FOR_EXECUTION_CLASS", scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
                teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"),
                "egress-vault-edge")
    vendor = "vendor-destination-ref"
    descriptor = next(row for row in documents[0]["interfaces"] if row["interface_id"] == vendor)
    require(type(versions[vendor]) is int and descriptor == dict(
        interface_id=vendor, version=1, schema="interface-envelope-v2 + interface-payloads.vendor-destination-ref",
        status="SPECIFIED_SOURCE_CANDIDATE", producer_output=_VENDOR_OUTPUT)
        and {eid for eid, row in edges.items() if row["interface_id"] == vendor} == {"E114", "E117"},
        "delivery-interface-inventory")
    for key, (name, producer, consumer, _, _) in DELIVERY_EDGES.items():
        gates = ["V-01", "B-05"] + (["B-09"] if name == vendor else [])
        require(edges[key] == dict(edge_id=key, interface_id=name, producer=producer, consumer=consumer,
                graph="deploy", required_when=None, evidence_gate_ids=gates,
                evidence_gate_ids_rc01=[gate.replace("-", "") for gate in gates], on_missing="BLOCK",
                readiness="VERIFIED_FOR_EXECUTION_CLASS", scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
                teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"),
                "delivery-edge-contract")
    storage_sources = {**STORAGE_EDGES, **DELIVERY_EDGES}
    for name in ("storage-ref", "audit-delivery-ref"):
        expected = {key for key, row in storage_sources.items() if row[0] == name}
        require(type(versions[name]) is int and versions[name] == 1
                and {key for key, edge in edges.items() if edge["interface_id"] == name} == expected,
                "storage-interface-inventory")
        descriptor = next(row for row in documents[0]["interfaces"] if row["interface_id"] == name)
        require(all(descriptor["producer_output"] == storage_sources[key][3] for key in expected),
                "storage-output-contract")
    for key, (name, producer, consumer, _, _) in STORAGE_EDGES.items():
        require(edges[key] == dict(edge_id=key, interface_id=name, producer=producer, consumer=consumer,
                graph="deploy", required_when=None, evidence_gate_ids=["V-01", "B-05"],
                evidence_gate_ids_rc01=["V01", "B05"], on_missing="BLOCK", readiness="VERIFIED_FOR_EXECUTION_CLASS",
                scope_binding="SAME_PROJECT_ENV_PARTITION_ACCOUNT_REGION",
                teardown_rule="CONSUMER_INACTIVE_AND_RETENTION_SATISFIED_BEFORE_PRODUCER_RETIRE"),
                "storage-edge-contract")
    require({key for key, edge in edges.items() if edge["interface_id"] == "selection-ref"} == SELECTION_EDGES
            and len({edges[key]["consumer"] for key in SELECTION_EDGES}) == 14, "selection-inventory")
    for key in SELECTION_EDGES:
        edge = edges[key]
        require(edge["producer"] == PRODUCER["phase"] and edge["required_when"] is None
                and edge["consumer"].endswith(":selection-bound") and edge["evidence_gate_ids"] == ["V-01"],
                "selection-edge")
    return compiled, context


def _selection_validator():
    path = _file("cicd/promotion/selection_contract.py")
    spec = importlib.util.spec_from_file_location("_draft_binding_selection_contract", path)
    module = importlib.util.module_from_spec(spec)
    # Execute the fixed source without generating bytecode files.
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module.validate_selection_reference


def _generation_identity(envelope, context, scope, snapshot):
    require(type(envelope["schema_version"]) is int and envelope["schema_version"] == 2
            and type(envelope["interface_version"]) is int and envelope["interface_version"] == 1
            and envelope["producer"] == PRODUCER and "selection_payload_sha256" not in envelope,
            "generation-envelope")
    commit, tree = envelope["source_commit"], envelope.get("source_tree")
    require(type(tree) is str and re.fullmatch("[0-9a-f]{40}", tree)
            and context.get("reviewed_commit_trees", {}).get(commit) == tree, "unreviewed-source-tree")
    payload = envelope["payload"]
    validate = _selection_validator()
    validate(payload, expected_scope=scope)
    require(type(snapshot) is dict and set(snapshot) == {OUTPUT}, "snapshot-shape")
    validate(snapshot[OUTPUT], expected_scope=scope)
    require(snapshot[OUTPUT] == payload and digest(snapshot[OUTPUT]) == envelope["payload_sha256"],
            "producer-output-identity")
    require(scope["environment"] == "dev", "producer-environment-unregistered")
    state = envelope["state_identity"]
    require(state["backend_kind"] == "LOCAL" and state["state_key"] == "terraform.tfstate"
            and state.get("scope") == scope and type(state.get("serial")) is int and state["serial"] >= 0
            and re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", state["lineage"] or ""),
            "generation-state")
    backend = state.get("backend_identity", "")
    require(len(backend) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/technology-selection/terraform\.tfstate",
        backend) and not {".", ".."}.intersection(backend.split("/")), "local-state-slot")
    require(context["state_registry"][PRODUCER["root"]] == state, "generation-state-mismatch")
    anchor = context.get("selection_anchors", {}).get(digest(scope))
    require(anchor == dict(scope=scope, producer=PRODUCER, source_commit=commit, source_tree=tree,
                           payload_sha256=envelope["payload_sha256"], state_identity=state), "selection-anchor")
    refs = envelope["evidence_refs"]
    require(len(refs) == len(set(refs)), "duplicate-evidence")


@_boundary
def _selection_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                    predicate_value, now, producer_snapshot_bytes, authenticated=None):
    require(predicate_value is None, "unexpected-predicate")
    if envelope is None:
        return {"status": "BLOCKED", "reason": "envelope-missing"}
    if context_bytes is None or context_digest is None:
        return {"status": "BLOCKED", "reason": "independent-context-missing"}
    if producer_snapshot_bytes is None:
        return {"status": "BLOCKED", "reason": "producer-output-missing"}
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    data = _strict(envelope, 4_000_000)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    if type(data) is dict and "readiness" not in data:
        return {"status": "BLOCKED", "reason": "readiness"}
    require(isinstance(now, datetime) and now.utcoffset() is not None, "trusted-clock")
    return _bind(edge_id, data, consumer_phase=consumer_phase, expected_scope=expected_scope,
                 context_bytes=context_bytes, context_digest=context_digest, predicate_value=None, now=now,
                 compiled=compiled, generation_context=context, snapshot=snapshot)


def bind_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes,
              context_digest, predicate_value=None, now, producer_snapshot_bytes=None, profile_observation=None,
              security_observation=None, delivery_observation=None, egress_vault_observation=None):
    generation = _generation(edge_id)
    if edge_id in EGRESS_VAULT_EDGES:
        require(security_observation is None and delivery_observation is None, "unexpected-observation")
        result = _egress_vault_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                                    context_bytes=context_bytes, context_digest=context_digest, now=now,
                                    producer_snapshot_bytes=producer_snapshot_bytes, predicate_value=predicate_value,
                                    profile_observation=profile_observation, egress_vault_observation=egress_vault_observation)
        if edge_id == "E118" and result["status"] == "READY_OFFLINE":
            return _profile_blocked("egress-vendor-group-required")
        return result
    require(egress_vault_observation is None, "unexpected-egress-vault-observation")
    if edge_id in DELIVERY_EDGES:
        require(security_observation is None, "unexpected-security-observation")
        result = _delivery_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                                context_bytes=context_bytes, context_digest=context_digest, now=now,
                                producer_snapshot_bytes=producer_snapshot_bytes, predicate_value=predicate_value,
                                profile_observation=profile_observation, delivery_observation=delivery_observation)
        if result.pop("_destination", None) == "splunk":
            return _profile_blocked("delivery-group-required")
        return result
    require(delivery_observation is None, "unexpected-delivery-observation")
    if edge_id in SECURITY_EDGES:
        return _security_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                              context_bytes=context_bytes, context_digest=context_digest, now=now,
                              producer_snapshot_bytes=producer_snapshot_bytes, predicate_value=predicate_value,
                              profile_observation=profile_observation, security_observation=security_observation)
    require(security_observation is None, "unexpected-security-observation")
    if edge_id in STORAGE_EDGES:
        result = _storage_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                               context_bytes=context_bytes, context_digest=context_digest, now=now,
                               producer_snapshot_bytes=producer_snapshot_bytes, predicate_value=predicate_value,
                               profile_observation=profile_observation)
        if edge_id in _STORAGE_PAIR and result["status"] == "READY_OFFLINE":
            return _profile_blocked("storage-group-required")
        return result
    require(profile_observation is None, "unexpected-profile-observation")
    if generation:
        return _selection_edge(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                               context_bytes=context_bytes, context_digest=context_digest, now=now,
                               predicate_value=predicate_value, producer_snapshot_bytes=producer_snapshot_bytes)
    require(producer_snapshot_bytes is None, "unexpected-snapshot")
    return _bind(edge_id, envelope, consumer_phase=consumer_phase, expected_scope=expected_scope,
                 context_bytes=context_bytes, context_digest=context_digest, predicate_value=predicate_value,
                 now=now, compiled=catalog())


def _bind(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
          predicate_value, now, compiled, generation_context=None, snapshot=None):
    edges, versions, roots, check_envelope, check_context, payloads = compiled
    upgraded = generation_context is not None
    require(edge_id not in EGRESS_VAULT_EDGES and edge_id not in DELIVERY_EDGES and edge_id not in SECURITY_EDGES and edge_id not in STORAGE_EDGES and upgraded == (edge_id in SELECTION_EDGES), "generation-binding-not-registered")
    if not upgraded and isinstance(envelope, dict):
        state = envelope.get("state_identity")
        require(not {"source_tree", "selection_payload_sha256"}.intersection(envelope)
                and not (isinstance(state, dict) and STATE_EXTENSIONS.intersection(state)),
                "generation-binding-not-registered")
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
        context = generation_context
        if not upgraded:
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
        raise BindingError("schema-or-clock") from None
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
        raise BindingError("payload-schema") from None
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
    if upgraded:
        _generation_identity(envelope, context, scope, snapshot)
    pending = sorted(g for g in edge["evidence_gate_ids"] if context["gate_status"].get(g) != "CLOSED")
    if pending or envelope["readiness"] != {"state": "READY", "open_gates": []}:
        return {"status": "BLOCKED", "reason": "readiness", "gates": pending}
    require(state["lineage"] is not None, "absent-state-not-ready")
    subject = {"interface_id": name, "producer": envelope["producer"], "consumer": envelope["consumer"],
               "source_commit": envelope["source_commit"], "payload_sha256": envelope["payload_sha256"]}
    if upgraded:
        subject.update(edge_id=edge_id, interface_version=envelope["interface_version"], scope=scope,
                       state_identity=state, source_tree=envelope["source_tree"])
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
    result = {"status": "READY_OFFLINE", "edge": edge_id, "payload": envelope["payload"]}
    if upgraded:
        result.update(activation_permitted=False, source_commit=envelope["source_commit"],
                      source_tree=envelope["source_tree"], payload_sha256=envelope["payload_sha256"],
                      state_identity=state)
    return result


def bind_root(root, phases, scope, envelopes, predicates, *, context_bytes, context_digest, now,
              producer_snapshots=None, profile_observation=None, security_observations=None, delivery_observations=None,
              egress_vault_observations=None):
    """Resolve the entire requested phase set against a single inventory."""
    require(type(root) is str and isinstance(phases, (list, tuple)) and all(type(p) is str for p in phases)
            and len(phases) == len(set(phases)) > 0, "invalid-root-selection")
    storage = _STORAGE_PHASES.intersection(phases)
    requested = {eid for eid, row in SECURITY_EDGES.items() if row[2] in phases}
    security = {} if security_observations is None else security_observations
    require(type(security) is dict and set(security) <= requested and (requested or security_observations is None),
            "unexpected-security-observation")
    delivery = {eid for eid, row in DELIVERY_EDGES.items() if row[2] in phases}
    observations = {} if delivery_observations is None else delivery_observations
    require(type(observations) is dict and set(observations) <= delivery
            and (delivery or delivery_observations is None), "unexpected-delivery-observation")
    inbound = {eid for eid, row in EGRESS_VAULT_EDGES.items() if row[2] in phases}
    reviews = {} if egress_vault_observations is None else egress_vault_observations
    require(type(reviews) is dict and set(reviews) <= inbound and (inbound or egress_vault_observations is None),
            "unexpected-egress-vault-observation")
    require(profile_observation is None or storage or requested or delivery or inbound, "unexpected-profile-observation")
    anchored_phase = inbound or any(row[1] in phases for row in EGRESS_VAULT_EDGES.values())
    selected = anchored_phase or delivery or "external-services:configured" in phases or requested or any(row[1] in phases for row in SECURITY_EDGES.values()) or storage or "storage:base" in phases or any(
        p.endswith(":selection-bound") or p == PRODUCER["phase"] for p in phases)
    authenticated = None
    if selected:
        require(context_bytes is not None and context_digest is not None, "independent-context-missing")
        authenticated = _anchored(context_bytes, context_digest)
        compiled = authenticated[0]
    else:
        compiled = catalog()
    edges, _, roots, *_ = compiled
    require(root in roots, "invalid-root-selection")
    known = {row["consumer"] for row in edges.values()} | {row["producer"] for row in edges.values()}
    require(all(phase in known and phase.split(":", 1)[0] == root for phase in phases), "unknown-root-phase")
    incoming = {edge: row for edge, row in edges.items() if row["consumer"] in phases}
    require(isinstance(envelopes, dict) and set(envelopes) <= incoming.keys(), "unexpected-root-envelope")
    candidates = {row["required_when"] for row in incoming.values() if row["required_when"]}
    require(isinstance(predicates, dict) and set(predicates) <= candidates, "unexpected-root-predicate")
    snapshots = {} if producer_snapshots is None else producer_snapshots
    require(isinstance(snapshots, dict) and set(snapshots) <= (incoming.keys() & GENERATION_EDGES),
            "unexpected-root-snapshot")
    results = {}
    for edge, row in incoming.items():
        params = dict(consumer_phase=row["consumer"], expected_scope=scope, context_bytes=context_bytes,
                      context_digest=context_digest, predicate_value=predicates.get(row["required_when"]), now=now)
        if edge in EGRESS_VAULT_EDGES:
            require(authenticated is not None, "egress-vault-catalog-required")
            results[edge] = _egress_vault_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                               producer_snapshot_bytes=snapshots.get(edge),
                                               profile_observation=profile_observation,
                                               egress_vault_observation=reviews.get(edge))
        elif edge in DELIVERY_EDGES:
            require(authenticated is not None, "delivery-catalog-required")
            results[edge] = _delivery_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                           producer_snapshot_bytes=snapshots.get(edge),
                                           profile_observation=profile_observation,
                                           delivery_observation=observations.get(edge))
        elif edge in SECURITY_EDGES:
            require(authenticated is not None, "security-catalog-required")
            results[edge] = _security_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                           producer_snapshot_bytes=snapshots.get(edge),
                                           profile_observation=profile_observation,
                                           security_observation=security.get(edge))
        elif edge in STORAGE_EDGES:
            require(authenticated is not None, "storage-catalog-required")
            results[edge] = _storage_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                          profile_observation=profile_observation,
                                          producer_snapshot_bytes=snapshots.get(edge))
        elif _generation(edge):
            require(authenticated is not None, "selection-catalog-required")
            results[edge] = _selection_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                            producer_snapshot_bytes=snapshots.get(edge))
        else:
            results[edge] = _bind(edge, envelopes.get(edge), **params, compiled=compiled)
    if inbound:
        _egress_vault_group(results, inbound, envelopes, observations, reviews)
    if delivery:
        _delivery_group(results, delivery, envelopes)
    if storage:
        _storage_group(results, envelopes)
    if requested and any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for edge in requested:
            if results[edge]["status"] == "READY_OFFLINE":
                results[edge] = _profile_blocked("security-group-incomplete")
    if inbound and any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for edge in inbound:
            if results[edge]["status"] == "READY_OFFLINE":
                results[edge] = _profile_blocked("egress-vault-group-incomplete")
    return results


def bind_producer_output(edge_id, outputs, envelope, **binding_context):
    """Bind a schema-scoped Terraform output snapshot, with no state access.

    Output data is untrusted and can only corroborate an independently verified
    envelope. Other outputs are ignored and are never returned.
    """
    if edge_id in EGRESS_VAULT_EDGES:
        require(set(binding_context) <= {"consumer_phase", "expected_scope", "context_bytes", "context_digest",
                                         "predicate_value", "now", "profile_observation", "egress_vault_observation"},
                "unexpected-egress-vault-argument")
        return bind_edge(edge_id, envelope, producer_snapshot_bytes=outputs, **binding_context)
    require(binding_context.get("egress_vault_observation") is None, "unexpected-egress-vault-observation")
    if edge_id in DELIVERY_EDGES:
        require(set(binding_context) <= {"consumer_phase", "expected_scope", "context_bytes", "context_digest",
                                         "predicate_value", "now", "profile_observation", "delivery_observation"},
                "unexpected-delivery-argument")
    else:
        require(binding_context.get("delivery_observation") is None, "unexpected-delivery-observation")
    if edge_id not in SECURITY_EDGES:
        require(binding_context.get("security_observation") is None, "unexpected-security-observation")
    if edge_id not in STORAGE_EDGES and edge_id not in SECURITY_EDGES and edge_id not in DELIVERY_EDGES:
        require(binding_context.get("profile_observation") is None, "unexpected-profile-observation")
    if _generation(edge_id):
        require("producer_snapshot_bytes" not in binding_context, "unexpected-snapshot")
        return bind_edge(edge_id, envelope, producer_snapshot_bytes=outputs, **binding_context)
    edges, *_ = catalog()
    require(edge_id in edges, "unknown-edge")
    require(isinstance(outputs, dict), "output-snapshot")
    name = edges[edge_id]["interface_id"]
    if name not in outputs or outputs[name] is None:
        return {"status": "BLOCKED", "reason": "producer-output-missing"}
    receipt = bind_edge(edge_id, envelope, **binding_context)
    if receipt["status"] != "READY_OFFLINE":
        return receipt
    require(digest(outputs[name]) == envelope["payload_sha256"], "producer-output-identity")
    return receipt


def bind_regional_rest_origin(snapshots, envelopes, *, expected_scope, context_bytes, context_digest, now):
    """Resolve the three reviewed edges for the REST origin with mTLS selected.

    The result contains reference metadata only. It cannot select policies,
    configure DNS, fetch a certificate value, or activate a distribution.
    """
    required = {"E052": None, "E053": True, "E054": True}
    require(isinstance(snapshots, dict) and isinstance(envelopes, dict)
            and set(snapshots) <= required.keys() and set(envelopes) <= required.keys(), "origin-edge-inventory")
    edges, *_ = catalog()
    blocked, verified = {}, {}
    for edge_id, selected in required.items():
        outcome = bind_producer_output(
            edge_id, snapshots.get(edge_id, {}), envelopes.get(edge_id),
            consumer_phase="edge:origin-ready", expected_scope=expected_scope,
            context_bytes=context_bytes, context_digest=context_digest, predicate_value=selected, now=now,
        )
        if outcome["status"] == "READY_OFFLINE":
            verified[edges[edge_id]["interface_id"]] = outcome["payload"]
        else:
            blocked[edge_id] = outcome["reason"]
    if blocked:
        return {"status": "BLOCKED", "edges": blocked}
    distribution = verified["edge-ref"]
    rest = verified["api-ref"]
    certificate = verified["certificate-ref"]
    account, region = expected_scope["account_id"], expected_scope["region"]
    require(distribution["distribution_arn"]
            == f"arn:aws:cloudfront::{account}:distribution/{distribution['distribution_id']}", "origin-distribution-identity")
    require(bool(rest.get("authorizer_id")), "origin-rest-authorizer-required")
    parameter = "/{project}/{environment}/{region}/pki/backend-client-certificate-arn".format(**expected_scope)
    require(certificate["certificate_parameter_name"] == parameter, "origin-certificate-parameter-scope")
    if certificate["state"] != "READY" or not certificate.get("certificate_arn"):
        return {"status": "BLOCKED", "edges": {"E054": "certificate-not-initialized"}}
    require(re.fullmatch(rf"arn:aws:acm:{region}:{account}:certificate/[0-9a-f]{{8}}-(?:[0-9a-f]{{4}}-){{3}}[0-9a-f]{{12}}",
                         certificate["certificate_arn"]) is not None, "origin-certificate-service")
    certificate_id = certificate["certificate_arn"].rsplit("/", 1)[1]
    if certificate_id == "00000000-0000-0000-0000-000000000000":
        return {"status": "BLOCKED", "edges": {"E054": "certificate-not-initialized"}}
    return {"status": "READY_OFFLINE", "activation": "DRAFT_ONLY", "distribution_id": distribution["distribution_id"],
            "rest_api_id": rest["rest_api_id"], "stage_name": rest["stage_name"], "authorizer_id": rest["authorizer_id"],
            "certificate_parameter_name": parameter, "certificate_parameter_version": certificate["parameter_version"]}


def compose_network_v1_binding(v1, v2, raw_receipt, *, expected_receipt_digest, expected_scope, now):
    """Compose the nonsecret v1/v2 projection from an independently pinned receipt."""
    require(isinstance(raw_receipt, bytes) and len(raw_receipt) <= 128_000, "network-receipt-size")
    require(hashlib.sha256(raw_receipt).hexdigest() == expected_receipt_digest, "network-receipt-digest")
    _, _, _, _, _, payloads = catalog()
    contracts = strict_json((ROOT / "infra/catalog/interfaces/contracts.json").read_text(encoding="utf-8"))
    try:
        payloads["network-v1"](v1)
        payloads["network-v2"](v2)
        receipt = strict_json(raw_receipt.decode("utf-8"))
        require(isinstance(receipt, dict) and set(receipt) == {
            "deployment_scope", "state_identity", "source_commit", "issued_at", "expires_at",
            "v1_payload_sha256", "v2_payload_sha256", "evidence_refs", "readiness",
        }, "network-receipt-shape")
        require(v2["scope"] == expected_scope == receipt["deployment_scope"] and
                v1["scope"] == {k: v for k, v in expected_scope.items() if k != "project"}, "network-scope")
        require(receipt["v1_payload_sha256"] == digest(v1) and receipt["v2_payload_sha256"] == digest(v2),
                "network-payload-digests")
        require(all(v1[k] == v2[k] for k in v1 if k not in ("interface_version", "scope")),
                "network-legacy-projection")
        require(now.tzinfo is not None and instant(receipt["issued_at"]) <= now < instant(receipt["expires_at"]),
                "network-receipt-clock")
        state = receipt["state_identity"]
        if state["backend_kind"] == "S3":
            require(state["state_key"] == "{project}/{environment}/{region}/network/terraform.tfstate".format(**expected_scope), "network-state-key")
        require(state["root"] == "network" and state["lineage"] is not None
                and receipt["readiness"] == "READY" and bool(receipt["evidence_refs"]), "network-evidence")
        bindings = {}
        seen_subnets = set()
        for side in ("private", "public"):
            ids, names, zones = v2[f"{side}_subnet_ids"], v2["subnet_azs"][side], v2["subnet_az_ids"][side]
            require(set(ids) == set(names) == set(zones), "network-subnet-inventory")
            if side == "private":
                require(set(ids) == set(v1["private_route_table_ids_by_subnet"]), "network-private-table-inventory")
            for key, subnet in ids.items():
                require(key not in bindings and subnet not in seen_subnets, "network-duplicate-subnet")
                seen_subnets.add(subnet)
                require(names[key].startswith(expected_scope["region"]), "network-az-scope")
                if side == "private":
                    table = v1["private_route_table_ids_by_subnet"][key]
                    require(table == v1["private_route_table_ids_by_az"].get(names[key]), "network-private-table-scope")
                else:
                    table = v1["public_route_table_id"]
                bindings[key] = {"tier": side, "subnet_id": subnet, "az_name": names[key], "az_id": zones[key],
                                 "route_table_id": table}
        value = {"schema_version": 1, **receipt, "vpc_id": v1["vpc_id"], "subnet_bindings": bindings}
        fastjsonschema.compile(contracts["network_v1_binding_schema"], use_default=False)(value)
    except (fastjsonschema.JsonSchemaException, KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, BindingError):
            raise
        raise BindingError("network-binding-schema") from exc
    return value


# Fixed design, separated from site/identity/retention values supplied by an operator.
KMS_KEY = r"key/[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"
B05_PROFILES = {
    "S1": ({"key_spec": "SYMMETRIC_DEFAULT", "key_origin": "AWS_KMS", "rotate": True, "deletion_days": 30},
           {"key_ref": ("kms", KMS_KEY), "administrator": ("iam", r"role/[A-Za-z0-9+=,.@_/-]+")}),
    "C4": ({"integration": "HTTP_PROXY", "connection_type": "VPC_LINK", "insecure_skip_verification": False,
            "disable_execute_api_endpoint": True},
           {"target": ("elasticloadbalancing", r"loadbalancer/net/[a-zA-Z0-9-]+/[a-f0-9]{16}"),
            "origin_host": (None, r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}")}),
    "O3": ({"condition": "attribute_not_exists(PK)", "approval_ttl": False, "audit_ttl": False},
           {"table": ("dynamodb", r"table/[A-Za-z0-9_.-]{3,255}"), "key_ref": ("kms", KMS_KEY)}),
    "O5": ({"timezone": "America/Toronto", "state": "DISABLED", "target_kind": "standalone-ec2",
            "start": "cron(0 8 ? * MON-FRI *)", "stop": "cron(0 19 ? * MON-FRI *)"},
           {"instance": ("ec2", r"instance/i-[a-f0-9]{17}"), "role": ("iam", r"role/[A-Za-z0-9+=,.@_/-]+")}),
    "O6": ({"existing_resources": "READ_ONLY", "allow_dual_continuous_writer": False},
           {"recovery_key": ("kms", KMS_KEY),
            "source": ("rds", r"db:[a-zA-Z][a-zA-Z0-9-]*"), "retention_days": (None, None)}),
    "A4": ({"access_mode": "IAM_FGAC", "internal_user_database": False, "require_https": True,
            "private": True, "encrypted": True},
           {"master": ("iam", r"role/[A-Za-z0-9+=,.@_/-]+"), "application": ("iam", r"role/[A-Za-z0-9+=,.@_/-]+"),
            "vpc_endpoint": ("ec2", r"vpc-endpoint/vpce-[a-f0-9]{17}"),
            "key_ref": ("kms", KMS_KEY)}),
}


def bind_b05_profile(fu, scope, inputs, *, review_bytes, review_sha256, now):
    """Compile the bounded OFFLINE slice from separately pinned operator readback."""
    require(fu in B05_PROFILES, "b05-unknown-slice")
    design, required_inputs = B05_PROFILES[fu]
    require(isinstance(scope, dict) and set(scope) == {"partition", "account_id", "region", "environment", "project"}
            and scope["partition"] == "aws" and scope["environment"] == "dev" and scope["region"] == "ca-central-1"
            and isinstance(scope["account_id"], str) and re.fullmatch(r"[0-9]{12}", scope["account_id"])
            and isinstance(scope["project"], str) and re.fullmatch(r"[a-z][a-z0-9-]{1,31}", scope["project"]),
            "b05-scope")
    if inputs is None or review_bytes is None or review_sha256 is None:
        return {"status": "BLOCKED", "reason": "b05-operator-or-review-missing"}
    require(isinstance(inputs, dict) and set(inputs) == set(required_inputs), "b05-operator-inputs")
    for field, (service, pattern) in required_inputs.items():
        value = inputs[field]
        if field == "retention_days":
            require(type(value) is int and value > 0, "b05-retention")
            continue
        prefix = ""
        if service:
            region = "" if service == "iam" else scope["region"]
            prefix = f"arn:{scope['partition']}:{service}:{region}:{scope['account_id']}:"
        require(isinstance(value, str) and value.startswith(prefix) and re.fullmatch(pattern, value[len(prefix):]),
                "b05-input-identity:" + field)
    if fu == "A4":
        require(inputs["master"] != inputs["application"], "b05-role-distinction")
    require(isinstance(review_bytes, bytes) and len(review_bytes) < 32768
            and hashlib.sha256(review_bytes).hexdigest() == review_sha256, "b05-protected-digest")
    try:
        review = strict_json(review_bytes.decode())
        require(isinstance(review, dict) and set(review) == {"schema", "decision", "fu", "scope",
                "status", "issued_at", "expires_at", "design_sha256", "operator_inputs_sha256", "unresolved"},
                "b05-protected-record")
        require(review["schema"] == "b05-operator-readback-v1" and review["fu"] == fu
                and review["scope"] == scope and review["design_sha256"] == digest(design)
                and review["operator_inputs_sha256"] == digest(inputs), "b05-review-subject")
        require(now.tzinfo is not None and instant(review["issued_at"]) <= now < instant(review["expires_at"]),
                "b05-review-expiry")
    except (TypeError, UnicodeError, ValueError) as exc:
        if isinstance(exc, BindingError):
            raise
        raise BindingError("b05-review-format") from exc
    if review["status"] != "VERIFIED_OFFLINE" or review["unresolved"] != []:
        return {"status": "BLOCKED", "reason": "b05-review-open"}
    require(isinstance(review["decision"], str) and re.fullmatch(r"OD-[A-Z0-9-]+", review["decision"]),
            "b05-review-decision")
    return {"status": "BOUND_OFFLINE", "activation": "BLOCKED", "design": dict(design),
            "operator_inputs": dict(inputs)}


def bind_effective_b05(fu, scope, inputs, *, review_bytes, review_sha256, now,
                       observation_bytes, observation_sha256):
    """Require a distinct service observation before calling a slice effectively bound."""
    profile = bind_b05_profile(fu, scope, inputs, review_bytes=review_bytes, review_sha256=review_sha256, now=now)
    if profile["status"] != "BOUND_OFFLINE":
        return profile
    require(isinstance(observation_bytes, bytes) and len(observation_bytes) <= 32768
            and hashlib.sha256(observation_bytes).hexdigest() == observation_sha256,
            "b05-observation-digest")
    observed = strict_json(observation_bytes.decode("utf-8"))
    expected = {key: profile["operator_inputs"][key] for key, (service, _) in B05_PROFILES[fu][1].items() if service}
    require(isinstance(observed, dict) and set(observed) == {"fu","scope","issued_at","expires_at","review_sha256",
            "effective_design","effective_inputs","resource_identities","existing_mutation","unresolved"},
            "b05-observation-shape")
    require(observed["fu"] == fu and observed["scope"] == scope and observed["review_sha256"] == review_sha256
            and observed["effective_design"] == profile["design"]
            and digest(observed["effective_design"]) == digest(profile["design"])
            and digest(observed["effective_inputs"]) == digest(inputs)
            and observed["resource_identities"] == expected and observed["existing_mutation"] is False,
            "b05-effective-binding")
    require(instant(observed["issued_at"]) <= now < instant(observed["expires_at"])
            and observed["unresolved"] == [], "b05-observation-open")
    return profile | {"status":"EFFECTIVE_OFFLINE", "observation_sha256":observation_sha256}


# Selected profiles are independent observations. Legacy predicate dispatch and
# the original three catalog anchors deliberately remain separate.
_PROFILE_PATHS = ("infra/catalog/capabilities.json", "infra/catalog/profiles/contracts.json")
_INVENTORY_ONLY = frozenset(("artifactory", "cost-guardrails", "external-services", "storage",
                             "technology-selection", "vault-config"))
_PROFILE_SUBJECT = frozenset(("kind", "scope", "profile_id", "profile_raw_sha256", "profile_sha256",
                              "selection_payload_sha256", "producer_commit", "producer_tree", "state_identity",
                              "consumer_commit", "consumer_tree", "catalog_anchors"))
_BRIDGE = {
    "schema_version": 1,
    "interface_id": "selection-ref",
    "interface_version": 1,
    "authority": "reviewed-scoped-selection-and-independent-profile",
    "derived_assertions": {
        "observability.profile": {
            "selector": "apm",
            "values": {
                "cloudwatch_application_signals": "aws_native",
                "datadog": "datadog",
                "dynatrace": None,
                "new_relic": None,
                "splunk_observability_cloud": None,
                "splunk_appdynamics": None
            },
            "unsupported": "BLOCK_LEGACY_PROFILE"
        },
        "observability.amp": {
            "selector": "metrics_storage",
            "values": {
                "amazon_managed_prometheus": True,
                "self_managed_prometheus": False
            }
        },
        "database.engine": {
            "selector": "relational_database",
            "values": {
                "rds_postgresql": "rds",
                "aurora_postgresql": "aurora"
            }
        }
    },
    "independent_flags": [
        "data.opensearch",
        "security.network_firewall"
    ],
    "selected_predicate_overrides": {
        "managed_argo": {
            "edge_id": "E060",
            "selector": "gitops",
            "equals": "eks_argocd_capability"
        }
    },
    "activation_permitted": False,
    "status": "SOURCE_CONTRACT_ONLY_NO_EXECUTION_AUTHORITY"
}


def _profile_blocked(reason):
    return {"status": "BLOCKED", "activation_permitted": False, "reason": reason}


def _profile_catalog(path, anchor):
    require(type(anchor) is dict and set(anchor) == {"raw_sha256", "canonical_sha256"}
            and all(type(v) is str and re.fullmatch("[0-9a-f]{64}", v) for v in anchor.values()),
            "profile-catalog-anchor")
    with _file(path).open("rb") as stream:
        raw = stream.read(4_000_001)
    require(len(raw) <= 4_000_000 and hashlib.sha256(raw).hexdigest() == anchor["raw_sha256"],
            "profile-catalog-raw")
    document = _strict(raw, 4_000_000)
    require(digest(document) == anchor["canonical_sha256"], "profile-catalog-canonical")
    return document


def _enum_member(value, options):
    return any(type(value) is type(option) and value == option for option in options)


def _profile_shape(profile, catalog, capabilities, scope, payload_digest):
    schema = catalog["selection_profile_v1_schema"]
    fastjsonschema.compile(schema, use_default=False)(profile)
    require(type(profile["schema_version"]) is int and profile["schema_version"] == 1
            and profile["scope"] == scope and profile["selection_payload_sha256"] == payload_digest
            and profile["profile_id"] not in {item["profile_id"] for item in catalog["profiles"]},
            "selection-profile-identity")
    flags = profile["flags"]
    definitions = schema["properties"]["flags"]["properties"]
    require(len(flags) == 28 and flags.keys() == definitions.keys() == capabilities["flags"].keys()
            and all(_enum_member(value, definitions[key]["enum"]) and
                    (value is not None or key == "observability.profile") for key, value in flags.items()),
            "selection-profile-flags")
    groups = profile["capabilities"]
    require(len(groups) == 8 and set(groups) == set(capabilities["capability_groups"]) - {"rule"}
            and all(type(v) is bool for v in groups.values()), "selection-profile-capabilities")
    require(set(catalog["route_catalog_selection"]) == {"stream_to_dag", "stream_to_warehouse"}
            and set(profile["routes"]) <= catalog["route_catalog_selection"].keys(), "selection-profile-routes")


def _profile_inventory(profile, edges, roots, edge_id):
    enabled = set(profile["roots_selected"])
    phases = profile["selected_phases"]
    known = {edge[role] for edge in edges.values() for role in ("producer", "consumer")}
    require(len(enabled) == len(profile["roots_selected"]) and enabled <= roots.keys()
            and PRODUCER["root"] in enabled and PRODUCER["phase"] in phases
            and len(set(phases)) == len(phases) and set(phases) <= known
            and {phase.split(":")[0] for phase in phases} == enabled
            and edges[edge_id]["consumer"] in phases, "selection-profile-inventory")
    for field in ("identity_sources", "root_modes", "backend_modes"):
        require(set(profile[field]) == enabled, "selection-profile-root-map")
    for root in enabled:
        mode = profile["backend_modes"][root]
        require(profile["root_modes"][root] in ("create", "existing") and mode in roots[root]["backend_modes"],
                "selection-profile-mode")
        if root in _INVENTORY_ONLY:
            require(mode == "LOCAL" and profile["identity_sources"][root] == "existing_input",
                    "selection-inventory-root")
    for edge in SELECTION_EDGES:
        phase = edges[edge]["consumer"]
        root = phase.split(":")[0]
        if root in enabled:
            require(phase in phases and phases.index(PRODUCER["phase"]) < phases.index(phase)
                    and not any(p.startswith(root + ":") for p in phases[:phases.index(phase)]),
                    "selection-phase-order")
    for phase in _STORAGE_PHASES.intersection(phases):
        root = phase.split(":")[0]
        earlier = phases[:phases.index(phase)]
        require(("storage:base" not in phases or "storage:base" in earlier)
                and all(p == root + ":selection-bound" for p in earlier if p.startswith(root + ":")),
                "storage-phase-order")
    for eid, (_, producer, consumer, _, _) in SECURITY_EDGES.items():
        if producer in phases:
            before = phases[:phases.index(producer)]
            require("security-baseline:base" in before
                    and (eid != "E112" or "security-baseline:storage-bound" in before), "security-producer-order")
        if consumer in phases:
            before = phases[:phases.index(consumer)]
            require("external-services:selection-bound" in before and (producer not in phases or producer in before),
                    "security-consumer-order")
    configured = "external-services:configured"
    if configured in phases:
        before = phases[:phases.index(configured)]
        require("external-services:selection-bound" in before and all(
            p not in phases or p in before for p in ("external-services:audit-bound",
            "external-services:lake-bound", "external-services:metrics-failure-bound")), "delivery-producer-order")
    for eid, (_, producer, consumer, _, _) in DELIVERY_EDGES.items():
        if consumer not in phases:
            continue
        before = phases[:phases.index(consumer)]
        root = consumer.split(":")[0]
        require(root + ":selection-bound" in before and (producer not in phases or producer in before)
                and (root != "observability" or not {"observability:base", "observability:signals"}.intersection(before))
                and (eid != "E114" or DELIVERY_EDGES["E115"][2] in before), "delivery-consumer-order")

    def ordered(chain):
        indices = [phases.index(p) for p in chain if p in phases]
        require(indices == sorted(indices), "egress-vault-phase-order")

    if "observability:egress-bound" in phases:
        ordered(_EGRESS_CHAIN)
        ordered(("network-protection:selection-bound", "network-protection:firewall"))
        ordered(("external-services:configured", "observability:pagerduty-destination-bound",
                 "observability:egress-bound"))
        for later in ("observability:base", "observability:signals"):
            ordered(("observability:selection-bound", "observability:egress-bound", later))
    if "vault-config:configured" in phases or "platform-addons:vault-bound" in phases:
        ordered(_VAULT_CHAIN + ("platform-addons:workloads",))
        ordered(("vault-config:selection-bound", "vault-config:configured"))
        ordered(("platform-addons:selection-bound", "platform-addons:vault-bound"))


def _legacy_projection(profile, selection, bridge):
    derived = {}
    for key, rule in bridge["derived_assertions"].items():
        value = rule["values"][selection["or"][rule["selector"]]]
        actual = profile["flags"][key]
        require(type(actual) is type(value) and actual == value, "selection-profile-flag-mismatch")
        derived[key] = value
    return dict(observability_profile=derived["observability.profile"],
                observability_profile_supported=derived["observability.profile"] is not None,
                observability_amp=derived["observability.amp"], database_engine=derived["database.engine"])


def _profile_constraints(profile, selection, legacy, gates):
    flags, caps = profile["flags"], profile["capabilities"]
    roots = set(profile["roots_selected"])
    strict = profile["security_profile"] == "strict"
    firewall = flags["security.network_firewall"]
    blockers = {"Q3_ACTIVATION_PENDING", "B10_PROFILE_ACTIVATION_PENDING", "M2A_PENDING"}
    if strict:
        require(firewall and flags["security.macie"] and flags["security.cluster_signature_verification"]
                and flags["kms_mode"] == "customer_managed", "PV-01")
    if flags["security.exposure_findings_automation"]:
        require(flags["security.securityhub_unified"], "PV-02")
        blockers.add("D10_APPROVAL_PENDING")
    if flags["edge.origin_mtls"]:
        require(flags["edge.cloudfront"] and caps["pki"], "PV-03")
    require(not flags["certificate.origin_mtls_automation"] or flags["edge.origin_mtls"], "PV-04")
    require(not flags["certificate.p0_03_rotation"] or caps["pki"], "PV-05")
    if "observability" in roots:
        if not legacy["observability_profile_supported"]:
            blockers.add("LEGACY_OBSERVABILITY_PROFILE_UNSUPPORTED")
        if legacy["observability_profile"] == "datadog":
            if not firewall:
                blockers.add("LEGACY_DATADOG_FIREWALL_REQUIRED")
            if gates.get("B-09") != "CLOSED":
                blockers.add("B09_PENDING")
    require(flags["k8s.network_policy_mode"] == "np1" and not flags["k8s.vpc_cni_network_policy"], "PV-07")
    baseline = "rds" if profile["scope"]["environment"] == "dev" else "aurora"
    if "database" in roots and legacy["database_engine"] != baseline:
        blockers.add("DATABASE_ENGINE_TRANSITION_REVIEW_REQUIRED")
    if flags["api.v7_backend"] == "private_nlb":
        require(caps["pki"] and "platform" in roots, "PV-09")
    if flags["api.v7_backend"] == "lambda":
        require("serverless-api" in roots, "PV-10")
        blockers.add("EXPLICIT_SERVERLESS_REF_APPROVAL_PENDING")
    if flags["backup.vault_lock_mode"] == "compliance":
        require(strict, "PV-11")
        blockers.add("D13_APPROVAL_PENDING")
    require(not flags["backup.air_gapped_vault"] or strict, "PV-12")
    investigations = flags["observability.investigations"]
    if investigations == "OWNER_DECISION_PENDING":
        blockers.add("INVESTIGATIONS_OWNER_DECISION_PENDING")
    elif investigations is True:
        blockers.add("INVESTIGATIONS_REGION_CAPABILITY_PENDING")
    require((not flags["data.glue_data_quality"] or caps["data_platform"])
            and flags["data.opensearch"] is caps["search_analytics"]
            and flags["compute.ec2_service"] is ("ec2-service" in roots), "PV-14")
    if flags["edge.cloudfront"]:
        require(caps["edge"], "PV-15")
        blockers.add("EDGE_TYPED_REGION_EXCEPTION_PENDING")
    if flags["ebs_csi_persistence"]:
        blockers.add("EBS_SCOPE_APPROVAL_PENDING")

    # Potential VPC routes still need independent transport and firewall evidence.
    choices, optional = selection["or"], selection["optional"]
    route_roots = {"external-services", "network", "network-protection", "observability", "registry",
                   "artifactory", "ops-automation", "platform-addons"}
    if roots & route_roots and (choices["apm"] != "cloudwatch_application_signals"
            or choices["log_analytics"] in ("splunk", "elastic_stack") or choices["ai_search"] == "elasticsearch"
            or choices["siem"] != "unselected" or choices["artifact_registry"] == "jfrog_artifactory"
            or selection["and"]["pagerduty"] or optional["bmc_helix"] or optional["solarwinds_observability"]):
        blockers.add("O23_ROUTE_CONTEXT_REQUIRED")
        if not firewall:
            blockers.add("VPC_FIREWALL_DISABLED_ROUTE_BLOCKED")
    return blockers


def _predicate_status(expression, profile, roots, properties, capabilities, routes):
    """Evaluate every child, even when a false sibling determines the result."""
    reasons = set()
    remaining = 1024

    def pending(reason):
        reasons.add(reason)
        return "BLOCKED"

    def truth(value):
        require(type(value) is bool, "predicate-boolean")
        return "TRUE" if value else "FALSE"

    def evaluate(node, depth):
        nonlocal remaining
        remaining -= 1
        require(depth <= 32 and remaining >= 0 and type(node) is dict and len(node) == 1, "predicate-grammar")
        op, arg = next(iter(node.items()))
        if op == "all":
            require(type(arg) is list and arg, "predicate-all")
            statuses = [evaluate(item, depth + 1) for item in arg]
            if "FALSE" in statuses:
                return "FALSE"
            return "BLOCKED" if "BLOCKED" in statuses else "TRUE"
        if op == "eq":
            require(type(arg) is list and len(arg) == 2 and type(arg[0]) is str, "predicate-eq")
            name, expected = arg
            kind, separator, key = name.partition(":")
            require(separator and expected is not None, "predicate-key")
            if kind == "flag":
                require(key in profile["flags"], "predicate-flag")
                options = properties["flags"]["properties"][key]["enum"]
                actual = profile["flags"][key]
            else:
                require(kind in ("identity_source", "backend_mode") and key in roots, "predicate-root-field")
                field = kind + "s"
                options = properties[field]["additionalProperties"]["enum"]
                actual = profile[field].get(key)
            require(_enum_member(expected, options), "predicate-value")
            if actual is None:
                return pending("LEGACY_OBSERVABILITY_PROFILE_UNSUPPORTED" if kind == "flag"
                               else "ROOT_ASSERTION_MISSING")
            if actual in ("OWNER_DECISION_PENDING", "PENDING", "OPEN", "BLOCKED"):
                return pending("PROFILE_ASSERTION_PENDING")
            return truth(type(actual) is type(expected) and actual == expected)
        require(type(arg) is str, "predicate-atom")
        if op == "sel":
            require(arg in roots, "predicate-root")
            return truth(arg in profile["roots_selected"])
        if op == "cap":
            require(arg != "rule" and arg in profile["capabilities"], "predicate-capability")
            return truth(profile["capabilities"][arg])
        if op == "route":
            require(arg in routes, "predicate-route")
            return pending("TYPED_ROUTE_EVIDENCE_PENDING") if arg in profile["routes"] else "FALSE"
        if op == "approved":
            require(arg == "IFC:explicit-serverless-ref", "predicate-approval")
            return pending("INTERFACE_APPROVAL_PENDING")
        if op == "key_consumer":
            matrix = capabilities["key_consumers"]
            require(arg in roots and arg in matrix and arg != "$comment", "predicate-key-consumer")
            if arg == "registry":
                require(matrix[arg].startswith("NEW_PURPOSES_ONLY "), "predicate-registry")
                reasons.add("REGISTRY_NEW_PURPOSES_ONLY")
            else:
                require(matrix[arg] == "OPEN", "predicate-key-contract")
            return pending("TYPED_KEY_CONSUMER_PENDING")
        raise BindingError("predicate-operator")

    status = evaluate(expression, 1)
    return status, sorted(reasons)


def _profile_gates(gates):
    require(type(gates) is list and len(set(gates)) == len(gates)
            and all(type(g) is str and re.fullmatch(r"B-0[1-9]|V-0[12]|VL-01", g) for g in gates),
            "predicate-gates")
    return list(gates)


def _delivery_selected(eid, selection):
    logs = selection["or"]["log_analytics"]
    if eid == "E114":
        return logs == "splunk"
    if eid == "E115":
        return logs in ("splunk", "amazon_opensearch")
    if eid == "E116":
        return selection["or"]["apm"] == "new_relic"
    return eid == "E117" and selection["and"]["pagerduty"] is True


def _dispositions(profile, selection, compiled, context, capabilities, catalog, blockers):
    edges, _, roots = compiled[:3]
    path = CATALOG_PATHS[1]
    dependencies = _profile_catalog(path, context["catalog_anchors"][path])
    rows, predicates = dependencies["phase_edges"], dependencies["predicates"]
    require(len(rows) == 119 and set(edges) == {f"E{i:03}" for i in range(1, 120)}
            and digest({row["edge_id"]: row for row in rows}) == digest(edges)
            and type(predicates) is dict and len(predicates) == 66, "profile-dependencies")
    override = capabilities["selection_bridge"]["selected_predicate_overrides"]["managed_argo"]
    argo = edges[override["edge_id"]]
    require(argo["required_when"] == "managed_argo" and argo["interface_id"] == "argo-readiness"
            and argo["producer"] == "platform-addons:argo-ready"
            and argo["consumer"] == "platform-addons:workloads"
            and argo["evidence_gate_ids"] == ["V-01", "V-02"]
            and predicates["managed_argo"]["expr"] == {"sel": "platform-addons"}, "managed-argo-contract")
    results = {}
    for name, row in sorted(predicates.items()):
        status, reasons = _predicate_status(row["expr"], profile, roots,
                                           catalog["selection_profile_v1_schema"]["properties"],
                                           capabilities, catalog["route_catalog_selection"])
        if name == "managed_argo" and selection["or"][override["selector"]] != override["equals"]:
            status = "FALSE"
        results[name] = dict(status=status, reasons=reasons, gates=_profile_gates(row["gates"]))

    phases = set(profile["selected_phases"])
    pagerduty = selection["and"]["pagerduty"] is True
    vault = selection["or"]["secrets_management"] == "hashicorp_vault"
    if (pagerduty and phases.intersection({"observability:base", "observability:signals"})
            and "observability:egress-bound" not in phases):
        blockers.add("O23_EGRESS_BINDING_PENDING")
    if vault and "platform-addons:workloads" in phases and "platform-addons:vault-bound" not in phases:
        blockers.add("VAULT_APP_BINDING_PENDING")
    missing_pair = (selection["or"]["log_analytics"] == "splunk"
                    and DELIVERY_EDGES["E115"][2] in phases and DELIVERY_EDGES["E114"][2] not in phases)
    disposition = {}
    for eid, edge in sorted(edges.items()):
        name = edge["required_when"]
        require(name is None or name in results, "unknown-profile-predicate")
        condition = "TRUE" if name is None else results[name]["status"]
        gates = _profile_gates(edge["evidence_gate_ids"])
        if missing_pair and eid in ("E114", "E115"):
            condition = "BLOCKED"
            status = "BLOCKED_PREDICATE"
            blockers.add("DELIVERY_SELECTION_MISMATCH")
        elif edge["consumer"] not in phases:
            status = "INACTIVE_CONSUMER"
        elif eid in EGRESS_VAULT_EDGES and (
                (eid == "E118" and (not pagerduty or profile["flags"]["security.network_firewall"] is not True))
                or (eid == "E119" and not vault)):
            condition = "BLOCKED"
            status = "BLOCKED_PREDICATE"
            if (eid == "E118" and not pagerduty) or (eid == "E119" and not vault):
                blockers.add("EGRESS_VAULT_SELECTION_MISMATCH")
            if eid == "E118" and profile["flags"]["security.network_firewall"] is not True:
                blockers.add("O23_FIREWALL_REQUIRED")
        elif eid in DELIVERY_EDGES and not _delivery_selected(eid, selection):
            condition = "BLOCKED"
            status = "BLOCKED_PREDICATE"
            blockers.add("DELIVERY_SELECTION_MISMATCH")
        elif condition == "FALSE":
            status = "NOT_SELECTED"
        elif condition == "BLOCKED":
            status = "BLOCKED_PREDICATE"
            blockers.add("DEPENDENCY_PREDICATE_PENDING")
        else:
            if edge["producer"] not in phases:
                status = "BLOCKED_MISSING_PRODUCER"
                blockers.add("DEPENDENCY_PRODUCER_MISSING")
            else:
                status = "REQUIRED_SELECTED"
            if eid not in SELECTION_EDGES:
                blockers.add("DEPENDENT_INTERFACE_BINDING_PENDING")
            if any(context["gate_status"].get(gate) != "CLOSED" for gate in gates):
                blockers.add("DEPENDENCY_EVIDENCE_GATE_PENDING")
        disposition[eid] = dict(status=status, predicate_status=condition, gates=gates)
    return results, disposition


@_boundary
def bind_selection_profile(*, expected_scope, edge_id, envelope_bytes, producer_snapshot_bytes,
                           context_bytes, context_digest, profile_bytes, profile_approval_ref,
                           profile_evidence_refs, consumer_commit, consumer_tree, now):
    """Compare an independently acquired profile and selection. No execution or receipt."""
    require(type(edge_id) is str and edge_id in SELECTION_EDGES, "profile-edge")
    if any(value is None for value in (envelope_bytes, producer_snapshot_bytes, context_bytes, context_digest,
                                       profile_bytes, profile_approval_ref, profile_evidence_refs,
                                       consumer_commit, consumer_tree, now)):
        return _profile_blocked("profile-observation-missing")
    require(type(expected_scope) is dict and isinstance(now, datetime) and now.utcoffset() is not None,
            "profile-scope-clock")
    if expected_scope.get("environment") in ("stg", "prod"):
        return _profile_blocked("selection-environment-unregistered")
    compiled, context = _anchored(context_bytes, context_digest)
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30),
            "profile-clock")
    phase = compiled[0][edge_id]["consumer"]
    binding = bind_edge(edge_id, envelope_bytes, consumer_phase=phase, expected_scope=expected_scope,
                        context_bytes=context_bytes, context_digest=context_digest, predicate_value=None,
                        now=now, producer_snapshot_bytes=producer_snapshot_bytes)
    if binding["status"] == "BLOCKED":
        return _profile_blocked("selection-binding-blocked")
    payload = binding["payload"]
    require(binding["status"] == "READY_OFFLINE" and binding["activation_permitted"] is False
            and binding["edge"] == edge_id and binding["payload_sha256"] == digest(payload)
            and payload["scope"] == expected_scope and expected_scope["environment"] == "dev",
            "profile-selection-binding")
    require(all(type(value) is str and re.fullmatch("[0-9a-f]{40}", value)
                for value in (consumer_commit, consumer_tree)), "profile-consumer-source")
    if consumer_commit not in context["reviewed_commits"] or consumer_commit not in context["reviewed_commit_trees"]:
        return _profile_blocked("profile-consumer-unreviewed")
    require(context["reviewed_commit_trees"][consumer_commit] == consumer_tree, "profile-consumer-tree")

    envelope = _strict(envelope_bytes, 4_000_000)
    require(type(profile_evidence_refs) is list and 1 <= len(profile_evidence_refs) <= 128, "profile-evidence")
    refs = [profile_approval_ref, *profile_evidence_refs]
    require(all(type(r) is str and 0 < len(r) <= 128 and r.isprintable() for r in refs)
            and len(refs) == len(set(refs))
            and set(refs).isdisjoint([envelope["approval_ref"], *envelope["evidence_refs"]]), "profile-refs")
    approval = context["approvals"].get(profile_approval_ref)
    evidence = [context["evidence_catalog"].get(ref) for ref in profile_evidence_refs]
    if approval is None or any(record is None for record in evidence):
        return _profile_blocked("profile-record-missing")
    require(approval["status"] == "APPROVED" and all(record["class"] == "OFFLINE"
            and record["status"] == "VERIFIED" and re.fullmatch("[0-9a-f]{64}", record["sha256"])
            for record in evidence), "profile-record-status")
    subject = approval["subject"]
    require(type(subject) is dict and set(subject) == _PROFILE_SUBJECT
            and subject["kind"] == "selection-profile-offline-v1", "profile-subject")
    for record in (approval, *evidence):
        require(record["scope"] == expected_scope and instant(record["expires_at"]) > now
                and digest(record["subject"]) == digest(subject), "profile-record-binding")
    anchors = subject["catalog_anchors"]
    require(type(anchors) is dict and set(anchors) == set(_PROFILE_PATHS), "profile-anchors")
    capabilities, catalog = (_profile_catalog(path, anchors[path]) for path in _PROFILE_PATHS)
    bridge = capabilities["selection_bridge"]
    require(digest(bridge) == digest(_BRIDGE), "profile-bridge")
    profile = _strict(profile_bytes, 131072)
    _profile_shape(profile, catalog, capabilities, expected_scope, binding["payload_sha256"])
    expected = dict(kind="selection-profile-offline-v1", scope=expected_scope, profile_id=profile["profile_id"],
                    profile_raw_sha256=hashlib.sha256(profile_bytes).hexdigest(), profile_sha256=digest(profile),
                    selection_payload_sha256=binding["payload_sha256"], producer_commit=binding["source_commit"],
                    producer_tree=binding["source_tree"], state_identity=binding["state_identity"],
                    consumer_commit=consumer_commit, consumer_tree=consumer_tree, catalog_anchors=anchors)
    require(digest(expected) == digest(subject), "profile-subject-mismatch")
    selection = payload["selection"]
    legacy = _legacy_projection(profile, selection, bridge)
    _profile_inventory(profile, compiled[0], compiled[2], edge_id)
    blockers = _profile_constraints(profile, selection, legacy, context["gate_status"])
    if "external-services" in profile["roots_selected"]:
        siem = selection["or"]["siem"]
        if siem == "elastic_security" and "external-services:lake-bound" not in profile["selected_phases"]:
            blockers.add("SECURITY_LAKE_BINDING_PHASE_REQUIRED")
        if siem in ("splunk_enterprise_security", "sumo_logic_cloud_siem", "datadog_cloud_siem"):
            blockers.add("SECURITY_LAKE_VENDOR_ROUTE_PENDING")
        if "external-services:audit-bound" in profile["selected_phases"]:
            blockers.add("SUMO_COMPLEMENTARY_SOURCE_DISJOINT_EVIDENCE_PENDING")
    predicates, edges = _dispositions(profile, selection, compiled, context, capabilities, catalog, blockers)
    return dict(status="PROFILE_BOUND_OFFLINE", activation_permitted=False,
                profile_binding_sha256=digest(expected), profile_sha256=expected["profile_sha256"],
                selection_payload_sha256=binding["payload_sha256"], consumer_commit=consumer_commit,
                consumer_tree=consumer_tree, legacy_projection=legacy, roots_selected=list(profile["roots_selected"]),
                selected_phases=list(profile["selected_phases"]), capabilities=dict(profile["capabilities"]),
                predicates=predicates, edges=edges, blockers=sorted(blockers))


# Storage outputs describe configuration only. The independent observer must
# establish actual ownership, policy, source and state generation provenance.
_STORAGE_DOMAINS = {"audit": "logs", "app-data": "data", "data-raw": "data", "data-processed": "data",
                    "data-artifacts": "data", "mtls-truststore": "security"}
_UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
_PROFILE_INPUTS = frozenset(("edge_id", "envelope_bytes", "producer_snapshot_bytes", "profile_bytes",
                             "profile_approval_ref", "profile_evidence_refs", "consumer_commit", "consumer_tree"))


def _storage_bucket(bucket, prefix, purpose):
    name = bucket["bucket_name"]
    require(name == prefix + "-s3-" + purpose and bucket["bucket_arn"] == "arn:aws:s3:::" + name,
            "storage-bucket-identity")


def _storage_key(arn, account):
    require(re.fullmatch("arn:aws:kms:ca-central-1:" + account + ":key/" + _UUID, arn), "storage-logs-key")


def _inventory_payload(payload, prefix, account):
    buckets = payload["buckets"]
    failures = payload["failure_delivery_bindings"]
    domains = dict(_STORAGE_DOMAINS)
    if failures:
        domains["delivery-failures"] = "logs"
    require(payload["kms_domain_by_purpose"] == domains and set(buckets) == set(domains) | {"access-logs"},
            "storage-purpose-inventory")
    for purpose, bucket in buckets.items():
        _storage_bucket(bucket, prefix, purpose)
    require(all(len({item[key] for item in buckets.values()}) == len(buckets)
                for key in ("bucket_name", "bucket_arn")), "storage-duplicate-bucket")
    require(set(failures) <= {"logs", "siem", "nr-metrics"}
            and len({item["kms_key_arn"] for item in failures.values()}) <= 1
            and len({item["role_arn"] for item in failures.values()}) == len(failures), "storage-failure-routes")
    for route, item in failures.items():
        _storage_key(item["kms_key_arn"], account)
        require(item["bucket_arn"] == buckets["delivery-failures"]["bucket_arn"]
                and item["role_arn"] == f"arn:aws:iam::{account}:role/{prefix}-role-firehose-{route}"
                and item["prefix"] == (prefix + "/nr-metrics" if route == "nr-metrics" else route),
                "storage-failure-destination")


def _audit_payload(payload, prefix, account):
    audit = payload["audit"]
    _storage_bucket(audit, prefix, "audit")
    _storage_key(audit["kms_key_arn"], account)
    lock = audit["object_lock"]
    if lock is not None:
        require(type(lock["days"]) is int and lock["days"] >= 1 and payload["scope"]["environment"] != "dev",
                "audit-retention")
    require(payload["activation_permitted"] is False and audit["config_destination_compatible"] is (lock is None)
            and audit["encryption"] == "kms" and audit["s3_key_prefix"] == "", "audit-configuration")
    require(audit["config_source_arns"] in ([], [f"arn:aws:config:ca-central-1:{account}:*"]),
            "audit-config-source")
    trails = audit["trail_arns"]
    require(trails == sorted(set(trails)) and len(trails) <= 128, "audit-trail-inventory")
    for arn in trails:
        match = re.fullmatch(f"arn:aws:cloudtrail:ca-central-1:{account}:trail/"
                             r"([A-Za-z0-9][A-Za-z0-9._-]{1,126}[A-Za-z0-9])", arn)
        require(match and not re.search(r"[._-]{2}", match[1])
                and not re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", match[1]), "audit-trail-name")


def _storage_projection(name, payload, scope, validators):
    validators[name](payload)
    require(type(payload["schema_version"]) is int and payload["schema_version"] == 1
            and payload["status"] == "BLOCKED" and payload["scope"] == scope
            and same_scope_arns(payload, scope), "storage-payload")
    prefix = scope["project"] + "-" + scope["environment"]
    if name == "audit-delivery-ref":
        _audit_payload(payload, prefix, scope["account_id"])
        return deepcopy(payload)
    _inventory_payload(payload, prefix, scope["account_id"])
    return {key: deepcopy(payload[key]) for key in
            ("schema_version", "status", "scope", "buckets", "kms_domain_by_purpose")}


def _storage_origin(data, scope, context):
    commit, tree = data["source_commit"], data["source_tree"]
    require(all(type(v) is str and re.fullmatch("[0-9a-f]{40}", v) for v in (commit, tree))
            and commit in context["reviewed_commits"] and context["reviewed_commit_trees"].get(commit) == tree,
            "storage-source")
    state = data["state_identity"]
    require(set(state) == {"root", "backend_kind", "state_key", "lineage", "serial", "scope", "backend_identity"}
            and state["root"] == "storage" and state["backend_kind"] == "LOCAL"
            and state["state_key"] == "terraform.tfstate" and state["scope"] == scope
            and re.fullmatch(_UUID, state["lineage"] or "")
            and type(state["serial"]) is int and state["serial"] >= 0, "storage-state")
    slot = state["backend_identity"]
    require(len(slot) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/storage/terraform\.tfstate", slot)
        and not {".", ".."}.intersection(slot.split("/")), "storage-backend")
    require(digest(context["state_registry"].get("storage")) == digest(state), "storage-state-registry")


def _storage_refs(data):
    refs = [data["approval_ref"], *data["evidence_refs"]]
    require(2 <= len(refs) <= 129 and all(type(v) is str and 0 < len(v) <= 128 and v.isprintable() for v in refs)
            and len(set(refs)) == len(refs), "storage-refs")
    return set(refs)


def _storage_records(data, observation, context, subject, now):
    selected = _strict(observation["envelope_bytes"], 4_000_000)
    reserved = {observation["profile_approval_ref"], *observation["profile_evidence_refs"],
                selected["approval_ref"], *selected["evidence_refs"]}
    require(_storage_refs(data).isdisjoint(reserved), "storage-reference-reuse")
    approval = context["approvals"].get(data["approval_ref"])
    evidence = [context["evidence_catalog"].get(ref) for ref in data["evidence_refs"]]
    for record in (approval, *evidence):
        if record is None:
            continue
        require(record["scope"] == subject["scope"] and digest(record["subject"]) == digest(subject)
                and instant(record["expires_at"]) > now, "storage-record-binding")
        if record is approval:
            require(record["status"] == "APPROVED", "storage-approval")
        else:
            require(record["class"] == "OFFLINE" and record["status"] == "VERIFIED"
                    and re.fullmatch("[0-9a-f]{64}", record["sha256"]), "storage-evidence")
    return approval is not None and all(record is not None for record in evidence)


def _storage_profile(edge_id, phase, observation, scope, context_bytes, context_digest, now):
    require(type(observation) is dict and set(observation) == _PROFILE_INPUTS
            and observation["edge_id"] in SELECTION_EDGES
            and (edge_id == "E109" or observation["edge_id"] == _STORAGE_SELECTION[edge_id])
            and all(type(observation[k]) is bytes for k in ("envelope_bytes", "producer_snapshot_bytes", "profile_bytes"))
            and type(observation["profile_evidence_refs"]) is list
            and all(type(observation[k]) is str for k in ("profile_approval_ref", "consumer_commit", "consumer_tree")),
            "storage-profile-observation")
    profile = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                     now=now, **observation)
    if profile["status"] == "BLOCKED":
        return None
    row = profile["edges"][edge_id]
    require(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False
            and {"storage", phase.split(":")[0]} <= set(profile["roots_selected"])
            and {"storage:base", phase} <= set(profile["selected_phases"])
            and row["status"] == "REQUIRED_SELECTED" and row["predicate_status"] == "TRUE",
            "storage-profile-phase")
    return profile


@_boundary
def _storage_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                  predicate_value, now, producer_snapshot_bytes, profile_observation, authenticated=None):
    """Compare a named output and its projected input, never authorize a write."""
    name, producer, phase, output, variable = STORAGE_EDGES[edge_id]
    require(predicate_value is None and phase == consumer_phase, "storage-request")
    if envelope is None or context_bytes is None or context_digest is None or producer_snapshot_bytes is None:
        return _profile_blocked("storage-observation-missing")
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    data = _strict(envelope, 4_000_000)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    require(type(snapshot) is dict and set(snapshot) <= {output}, "storage-snapshot")
    candidate = snapshot.get(output)
    if candidate is None or candidate == {}:
        return _profile_blocked("storage-output-missing")
    require(type(candidate) is dict, "storage-output-shape")
    if (name == "storage-ref" and candidate.get("buckets") == {}) or (
            name == "audit-delivery-ref" and "audit" in candidate and candidate["audit"] is None):
        return _profile_blocked("storage-output-empty")
    require(type(data) is dict, "storage-envelope")
    if any(key not in data for key in ("approval_ref", "evidence_refs", "readiness")):
        return _profile_blocked("storage-readiness-missing")
    compiled[3](data)
    scope = expected_scope
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == 1
            and data["interface_id"] == name and data["producer"] == {"root": "storage", "phase": producer}
            and data["consumer"] == {"root": phase.split(":")[0], "phase": phase}
            and data["deployment_scope"] == data["resource_scope"] == scope
            and scope["region"] == "ca-central-1" and scope["partition"] == "aws"
            and data["evidence_class"] == "OFFLINE", "storage-envelope-binding")
    require(isinstance(now, datetime) and now.utcoffset() is not None, "storage-clock")
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30)
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "storage-freshness")
    payload = data["payload"]
    require(candidate == payload and digest(candidate) == digest(payload) == data["payload_sha256"],
            "storage-snapshot-identity")
    # Canonical identity includes types. Validate the same observed value for both sources.
    value = _storage_projection(name, payload, scope, compiled[5])
    if scope["environment"] != "dev":
        return _profile_blocked("storage-environment-unregistered")
    _storage_origin(data, scope, context)
    selection = data["selection_payload_sha256"]
    require(re.fullmatch("[0-9a-f]{64}", selection)
            and selection == context["selection_anchors"][digest(scope)]["payload_sha256"], "storage-selection")
    if profile_observation is None:
        return _profile_blocked("storage-profile-missing")
    profile = _storage_profile(edge_id, phase, profile_observation, scope, context_bytes, context_digest, now)
    if profile is None:
        return _profile_blocked("storage-profile-blocked")
    require(selection == profile["selection_payload_sha256"], "storage-selection-generation")
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(g) != "CLOSED" for g in compiled[0][edge_id]["evidence_gate_ids"])):
        return _profile_blocked("storage-readiness")
    if not data["evidence_refs"]:
        return _profile_blocked("storage-evidence-missing")
    identity = {k: data[k] for k in ("source_commit", "source_tree", "payload_sha256",
                                     "state_identity", "selection_payload_sha256")}
    identity.update({k: profile[k] for k in ("profile_binding_sha256", "consumer_commit", "consumer_tree")})
    identity.update(input_name=variable, input_sha256=digest(value))
    subject = dict(kind="storage-input-offline-v1", edge_id=edge_id, interface_id=name, interface_version=1,
                   producer=data["producer"], consumer=data["consumer"], scope=scope,
                   snapshot_raw_sha256=hashlib.sha256(producer_snapshot_bytes).hexdigest(), **identity)
    if not _storage_records(data, profile_observation, context, subject, now):
        return _profile_blocked("storage-record-missing")
    return dict(status="READY_OFFLINE", activation_permitted=False, edge=edge_id, payload=payload,
                input_value=value, **identity)


@_boundary
def _storage_group(results, envelopes):
    """Do not release either security input in isolation or across generations."""
    if _STORAGE_PAIR.intersection(results):
        if any(results[edge]["status"] != "READY_OFFLINE" for edge in _STORAGE_PAIR):
            for edge in _STORAGE_PAIR:
                results[edge] = _profile_blocked("storage-group-incomplete")
            return
        inventory, delivery = results["E107"], results["E108"]
        require(all(digest(inventory[key]) == digest(delivery[key]) for key in (
            "source_commit", "source_tree", "state_identity", "selection_payload_sha256",
            "profile_binding_sha256", "consumer_commit", "consumer_tree")), "storage-group-generation")
        storage, audit = inventory["payload"], delivery["payload"]["audit"]
        require(storage["scope"] == delivery["payload"]["scope"]
                and all(storage["buckets"]["audit"][k] == audit[k] for k in ("bucket_name", "bucket_arn"))
                and all(item["kms_key_arn"] == audit["kms_key_arn"]
                        for item in storage["failure_delivery_bindings"].values()), "storage-group-audit")
        first, second = (_storage_refs(_strict(envelopes[e], 4_000_000)) for e in ("E107", "E108"))
        require(first.isdisjoint(second), "storage-group-reference-reuse")

    # A mixed request must not expose projections while a required sibling is blocked.
    if any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for edge in results.keys() & STORAGE_EDGES.keys():
            if results[edge]["status"] == "READY_OFFLINE":
                results[edge] = _profile_blocked("storage-group-incomplete")


# These comparisons consume independent observations only. They never acquire
# state, enable logging, register a subscriber or authorize vendor ingestion.
def _security_origin(data, scope, context):
    commit, tree = data["source_commit"], data["source_tree"]
    require(all(type(v) is str and re.fullmatch("[0-9a-f]{40}", v) for v in (commit, tree))
            and commit in context["reviewed_commits"] and context["reviewed_commit_trees"].get(commit) == tree,
            "security-source")
    state = data["state_identity"]
    require(set(state) == {"root", "backend_kind", "state_key", "lineage", "serial", "scope", "backend_identity"}
            and state["root"] == "security-baseline" and state["backend_kind"] == "LOCAL"
            and state["state_key"] == "terraform.tfstate" and state["scope"] == scope
            and re.fullmatch(_UUID, state["lineage"] or "")
            and type(state["serial"]) is int and state["serial"] >= 0, "security-state")
    slot = state["backend_identity"]
    require(len(slot) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/security-baseline/terraform\.tfstate", slot)
        and not {".", ".."}.intersection(slot.split("/")), "security-state-slot")
    require(digest(context["state_registry"]["security-baseline"]) == digest(state), "security-state-registry")


def _security_profile_input(observation, eid):
    require(type(observation) is dict and set(observation) == _PROFILE_INPUTS and observation["edge_id"] == eid
            and all(type(observation[k]) is bytes for k in ("envelope_bytes", "producer_snapshot_bytes", "profile_bytes"))
            and type(observation["profile_evidence_refs"]) is list
            and all(type(observation[k]) is str for k in ("profile_approval_ref", "consumer_commit", "consumer_tree")),
            "security-profile-input")


def _security_profile(edge_id, observation, scope, context_bytes, context_digest, now):
    _security_profile_input(observation, "E097")
    profile = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                     now=now, **observation)
    if profile["status"] == "BLOCKED":
        return None, None
    require(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False,
            "security-profile")
    _, producer, consumer, _, _ = SECURITY_EDGES[edge_id]
    row = profile["edges"][edge_id]
    if not ({"external-services", "security-baseline"} <= set(profile["roots_selected"])
            and {producer, consumer} <= set(profile["selected_phases"])
            and row["status"] == "REQUIRED_SELECTED" and row["predicate_status"] == "TRUE"):
        return None, None
    reference = _strict(observation["producer_snapshot_bytes"], 131072)[OUTPUT]
    _selection_validator()(reference, expected_scope=scope)
    require(digest(reference) == profile["selection_payload_sha256"], "security-selection")
    return profile, reference["selection"]["or"]["siem"]


def _account_trail(scope):
    name = f'{scope["project"]}-{scope["environment"]}-audit-trail'
    return name, f'arn:aws:cloudtrail:ca-central-1:{scope["account_id"]}:trail/{name}'


def _audit_service(trail, scope, profile, observation, security, context_bytes, context_digest, now):
    account = scope["account_id"]
    name, arn = _account_trail(scope)
    require(trail["trail_name"] == name and trail["trail_arn"] == arn
            and trail["region"] == scope["region"] and type(trail["logging_enabled"]) is bool
            and trail["is_organization_trail"] is False
            and trail["trail_bucket_arn"] == f'arn:aws:s3:::{scope["project"]}-{scope["environment"]}-s3-audit'
            and trail["trail_prefix"] == f"AWSLogs/{account}/CloudTrail/", "account-trail-identity")
    _storage_key(trail["trail_kms_key_arn"], account)
    require(type(security) is dict and set(security) == {
        "storage_envelopes", "storage_snapshots", "storage_profile_observation"}, "audit-storage-observation")
    envelopes, snapshots = security["storage_envelopes"], security["storage_snapshots"]
    upstream = security["storage_profile_observation"]
    _security_profile_input(upstream, "E105")
    for records, limit in ((envelopes, 4_000_000), (snapshots, 131072)):
        require(type(records) is dict and set(records) == _STORAGE_PAIR
                and all(type(raw) is bytes and len(raw) <= limit for raw in records.values()), "audit-storage-pair")
    bound = bind_root("security-baseline", ["security-baseline:storage-bound"], scope, envelopes, {},
                      context_bytes=context_bytes, context_digest=context_digest, now=now,
                      producer_snapshots=snapshots, profile_observation=upstream)
    if any(bound[key]["status"] != "READY_OFFLINE" for key in _STORAGE_PAIR):
        return _profile_blocked("audit-storage-incomplete")
    for result in bound.values():
        require(result["activation_permitted"] is False and all(result[k] == profile[k] for k in (
            "profile_binding_sha256", "selection_payload_sha256", "consumer_commit", "consumer_tree")),
            "audit-storage-profile")
    used = {observation["profile_approval_ref"], *observation["profile_evidence_refs"],
            upstream["profile_approval_ref"], *upstream["profile_evidence_refs"]}
    for raw in (observation["envelope_bytes"], upstream["envelope_bytes"], *envelopes.values()):
        refs = _storage_refs(_strict(raw, 4_000_000))
        require(used.isdisjoint(refs), "audit-reference-reuse")
        used.update(refs)
    bucket = bound["E107"]["payload"]["buckets"]["audit"]
    audit = bound["E108"]["payload"]["audit"]
    require(bucket["bucket_arn"] == audit["bucket_arn"] == trail["trail_bucket_arn"]
            and bucket["bucket_name"] == audit["bucket_name"] and audit["s3_key_prefix"] == ""
            and audit["kms_key_arn"] == trail["trail_kms_key_arn"] and arn in audit["trail_arns"],
            "audit-delivery-mismatch")
    # sumologic.cloudtrail would map bucket_arn, prefix and kms_key_arn from
    # this trail. The broad account prefix cannot establish disjoint coverage.
    return _profile_blocked("audit-complementary-route-pending" if trail["logging_enabled"]
                            else "audit-logging-disabled")


def _lake_identity(lake, scope):
    account = scope["account_id"]
    subscriber = lake["subscriber"]
    prefix = f"arn:aws:securitylake:ca-central-1:{account}:"
    lake_arn = lake["data_lake_arn"]
    base = prefix + "data-lake/"
    require(lake_arn == subscriber["data_lake_arn"] and lake_arn.startswith(base)
            and all(part not in ("", ".", "..") for part in lake_arn[len(base):].split("/")), "security-lake-arn")
    org = lake["organization_trail_arn"]
    require(org.startswith(f"arn:aws:cloudtrail:ca-central-1:{account}:trail/")
            and org != _account_trail(scope)[1], "organization-trail")
    sources = lake["native_sources"]
    for key, source in sources.items():
        require(source["source_name"] == key and source["accounts"] == [account]
                and source["regions"] == [scope["region"]], "security-native-source")
    names = subscriber["source_names"]
    require(names == sorted(set(names)) and set(names) <= sources.keys()
            and subscriber["subscriber_arn"] == prefix + "subscriber/" + subscriber["subscriber_id"]
            and subscriber["reader_account_id"] == account
            and subscriber["role_arn"].startswith(f"arn:aws:iam::{account}:role/"), "security-subscriber")
    bucket = subscriber["s3_bucket_arn"].split(":::")[1]
    purposes = set(_STORAGE_DOMAINS) | {"access-logs", "delivery-failures"}
    require(".." not in bucket and not re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", bucket)
            and bucket not in {f'{scope["project"]}-{scope["environment"]}-s3-{p}' for p in purposes},
            "security-lake-bucket")
    endpoint = subscriber["notification_endpoint"]
    queue = endpoint["sqs_arn"].rsplit(":", 1)[1]
    require(endpoint["sqs_arn"] == f"arn:aws:sqs:ca-central-1:{account}:{queue}"
            and endpoint["sqs_url"] == f"https://sqs.ca-central-1.amazonaws.com/{account}/{queue}",
            "security-queue-identity")


def _lake_document(observation, field):
    raw = observation[field + "_bytes"]
    expected = observation[field + "_raw_sha256"]
    require(type(raw) is bytes and len(raw) <= 131072 and type(expected) is str
            and re.fullmatch("[0-9a-f]{64}", expected) and hashlib.sha256(raw).hexdigest() == expected,
            "security-observation-digest")
    return _strict(raw, 131072)


def _elastic_input(subscriber, wrapper):
    require(type(wrapper) is dict and set(wrapper) == {"elastic.security_lake"}, "security-consumer-wrapper")
    value = wrapper["elastic.security_lake"]
    projection = {key: deepcopy(subscriber[key]) for key in ("subscriber_id", "subscriber_arn", "role_arn", "source_names")}
    projection.update(subscriber["notification_endpoint"])
    require(type(value) is dict and set(value) == set(projection) | {"external_id", "fleet_server_host_id", "data_output_id"}
            and all(value[k] == v for k, v in projection.items()), "security-consumer-identity")
    external = value["external_id"]
    require(type(external) is str and re.fullmatch(r"[A-Za-z0-9_+=,.@:/-]{2,1224}", external)
            and hashlib.sha256(external.encode("utf-8")).hexdigest() == subscriber["external_id_sha256"],
            "security-reader-identity")
    for key in ("fleet_server_host_id", "data_output_id"):
        identifier = value[key]
        require(type(identifier) is str and re.fullmatch(r"[A-Za-z0-9._-]{1,255}", identifier)
                and ".." not in identifier and identifier.lower() not in {
                    ".", "_all", "_any", "_default", "default", "fleet-default-output",
                    "fleet-default-fleet-server-host"}, "security-dedicated-fleet")
    return projection, digest(value)


def _lake_comparison(data, snapshot, profile, observation, security, context, now):
    lake = data["payload"]["lake"]
    subscriber = lake["subscriber"]
    scope = data["deployment_scope"]
    if subscriber["vendor"] != "elastic_security":
        return _profile_blocked("security-vendor-lane-unsupported")
    if subscriber["subscriber_status"] != "ACTIVE":
        return _profile_blocked("security-lake-subscriber-not-active")
    require("CLOUD_TRAIL_MGMT" in subscriber["source_names"], "security-management-source")
    require(type(security) is dict and set(security) == {
        "consumer_input_bytes", "consumer_input_raw_sha256", "lake_readback_bytes", "lake_readback_raw_sha256"},
        "security-observations")
    raw_input, raw_lake = security["consumer_input_raw_sha256"], security["lake_readback_raw_sha256"]
    require(raw_input != raw_lake, "security-observation-reuse")
    readback = _lake_document(security, "lake_readback")
    observed = {k: data[k] for k in ("source_commit", "source_tree", "state_identity", "payload_sha256")}
    observed.update(scope=scope, data_lake_arn=lake["data_lake_arn"], bucket_owner_account_id=scope["account_id"],
                    native_sources=lake["native_sources"], subscriber=subscriber,
                    organization_trail=dict(trail_arn=lake["organization_trail_arn"],
                                            is_organization_trail=True, logging_enabled=True))
    require(digest(readback) == digest(observed), "security-lake-readback")
    projection, input_hash = _elastic_input(subscriber, _lake_document(security, "consumer_input"))
    identity = {k: data[k] for k in ("source_commit", "source_tree", "payload_sha256",
                                     "state_identity", "selection_payload_sha256")}
    identity.update({k: profile[k] for k in ("profile_binding_sha256", "consumer_commit", "consumer_tree")})
    identity.update(snapshot_raw_sha256=hashlib.sha256(snapshot).hexdigest(),
                    input_name="elastic.security_lake", input_sha256=input_hash,
                    consumer_input_raw_sha256=raw_input, lake_readback_raw_sha256=raw_lake)
    subject = dict(kind="security-lake-input-offline-v1", edge_id="E113", interface_id="security-lake-ref",
                   interface_version=1, producer=data["producer"], consumer=data["consumer"], scope=scope, **identity)
    # Same independently anchored record checks as storage, with two distinct
    # additional evidence identities for the effective input and lake readback.
    if not data["evidence_refs"] or not _storage_records(data, observation, context, subject, now):
        return _profile_blocked("security-record-missing")
    hashes = {context["evidence_catalog"][ref]["sha256"] for ref in data["evidence_refs"]}
    if not {raw_input, raw_lake} <= hashes:
        return _profile_blocked("security-evidence-incomplete")
    return dict(status="READY_OFFLINE", activation_permitted=False, edge="E113", payload=deepcopy(data["payload"]),
                input_projection=projection, **deepcopy(identity))


@_boundary
def _security_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                   predicate_value, now, producer_snapshot_bytes, profile_observation, security_observation,
                   authenticated=None):
    name, producer, phase, output, _ = SECURITY_EDGES[edge_id]
    require(consumer_phase == phase and predicate_value is None, "security-request")
    if any(item is None for item in (context_bytes, context_digest, envelope, producer_snapshot_bytes,
                                     profile_observation, now)):
        return _profile_blocked("security-observation-missing")
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    require(type(snapshot) is dict and set(snapshot) <= {output}, "security-snapshot")
    candidate = snapshot.get(output)
    if candidate is None or candidate == {}:
        return _profile_blocked("security-output-missing")
    key = "trail" if edge_id == "E112" else "lake"
    require(type(candidate) is dict and set(candidate) == {
        "schema_version", "status", "activation_permitted", "scope", key}, "security-candidate")
    scope = expected_scope
    require(type(candidate["schema_version"]) is int and candidate["schema_version"] == 1
            and candidate["scope"] == scope and candidate["status"] == "BLOCKED"
            and candidate["activation_permitted"] is False and scope["partition"] == "aws"
            and scope["account_id"] != "000000000000", "security-candidate-scope")
    if scope["environment"] != "dev" or scope["region"] != "ca-central-1":
        return _profile_blocked("security-scope-unregistered")
    resource = candidate[key]
    if resource is None or resource == {}:
        return _profile_blocked("security-resource-missing")
    if edge_id == "E113":
        require(type(resource) is dict and set(resource) == {
            "data_lake_arn", "organization_trail_arn", "native_sources", "subscriber"}, "security-lake-shape")
        if resource["subscriber"] is None or resource["subscriber"] == {}:
            return _profile_blocked("security-subscriber-missing")
    data = _strict(envelope, 4_000_000)
    require(type(data) is dict, "security-envelope")
    if any(k not in data for k in ("readiness", "approval_ref", "evidence_refs")):
        return _profile_blocked("security-readiness-missing")
    compiled[3](data)
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == 1
            and data["interface_id"] == name and data["evidence_class"] == "OFFLINE"
            and data["producer"] == {"root": "security-baseline", "phase": producer}
            and data["consumer"] == {"root": "external-services", "phase": phase}
            and data["deployment_scope"] == data["resource_scope"] == scope, "security-envelope-identity")
    payload = data["payload"]
    require(candidate == payload and digest(candidate) == digest(payload) == data["payload_sha256"]
            and same_scope_arns(payload, scope), "security-output-identity")
    compiled[5][name](payload)
    if edge_id == "E113":
        _lake_identity(resource, scope)
    require(isinstance(now, datetime) and now.utcoffset() is not None, "security-clock")
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30)
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "security-freshness")
    if "security-baseline" not in context["state_registry"]:
        return _profile_blocked("security-state-missing")
    _security_origin(data, scope, context)
    profile, siem = _security_profile(edge_id, profile_observation, scope, context_bytes, context_digest, now)
    if profile is None:
        return _profile_blocked("security-profile-incomplete")
    require(re.fullmatch("[0-9a-f]{64}", data["selection_payload_sha256"])
            and data["selection_payload_sha256"] == profile["selection_payload_sha256"]
            == context["selection_anchors"][digest(scope)]["payload_sha256"], "security-selection-generation")
    if siem != ("sumo_logic_cloud_siem" if edge_id == "E112" else "elastic_security"):
        return _profile_blocked("security-vendor-lane-unsupported")
    if security_observation is None:
        return _profile_blocked("security-observation-missing")
    if edge_id == "E112":
        return _audit_service(resource, scope, profile, profile_observation, security_observation,
                              context_bytes, context_digest, now)
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(gate) != "CLOSED" for gate in compiled[0][edge_id]["evidence_gate_ids"])):
        return _profile_blocked("security-readiness")
    return _lake_comparison(data, producer_snapshot_bytes, profile, profile_observation, security_observation,
                            context, now)


def _vendor_origin(data, scope, context):
    commit, tree = data["source_commit"], data["source_tree"]
    require(all(type(v) is str and re.fullmatch("[0-9a-f]{40}", v) for v in (commit, tree))
            and commit in context["reviewed_commits"] and context["reviewed_commit_trees"].get(commit) == tree,
            "vendor-source")
    state = data["state_identity"]
    require(set(state) == {"root", "backend_kind", "state_key", "lineage", "serial", "scope", "backend_identity"}
            and state["root"] == "external-services" and state["backend_kind"] == "LOCAL"
            and state["state_key"] == "terraform.tfstate" and state["scope"] == scope
            and re.fullmatch(_UUID, state["lineage"] or "")
            and type(state["serial"]) is int and state["serial"] >= 0, "vendor-state")
    slot = state["backend_identity"]
    require(len(slot) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/external-services/terraform\.tfstate", slot)
        and not {".", ".."}.intersection(slot.split("/")), "vendor-backend")
    require(digest(context["state_registry"].get("external-services")) == digest(state), "vendor-state-registry")


def _delivery_profile(eid, observation, scope, context_bytes, context_digest, now, selection_hash):
    _security_profile_input(observation, "E097" if eid == "E116" else "E100")
    profile = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                     now=now, **observation)
    if profile["status"] == "BLOCKED":
        return None, None
    require(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False
            and profile["selection_payload_sha256"] == selection_hash, "delivery-profile")
    _, producer, consumer, _, _ = DELIVERY_EDGES[eid]
    row = profile["edges"][eid]
    if not ({producer.split(":")[0], consumer.split(":")[0]} <= set(profile["roots_selected"])
            and {producer, consumer} <= set(profile["selected_phases"])
            and row["status"] == "REQUIRED_SELECTED" and row["predicate_status"] == "TRUE"):
        return None, None
    reference = _strict(observation["producer_snapshot_bytes"], 131072)[OUTPUT]
    _selection_validator()(reference, expected_scope=scope)
    require(digest(reference) == selection_hash, "delivery-selection-generation")
    selection = reference["selection"]
    if not _delivery_selected(eid, selection):
        return None, None
    return profile, selection


def _credential_reference(arn, account):
    prefix = "arn:aws:secretsmanager:ca-central-1:" + account + ":secret:"
    require(type(arn) is str and arn.startswith(prefix)
            and re.fullmatch(r"[A-Za-z0-9/_+=.@-]{1,256}", arn[len(prefix):])
            and not {".", ".."}.intersection(arn[len(prefix):].split("/")), "delivery-credential-reference")


def _hec_origin(value):
    match = re.fullmatch(r"https://([a-z0-9.-]{3,253})(?::([0-9]{1,5}))?/?", value)
    require(match is not None, "delivery-origin")
    host, port = match.groups()
    labels = host.split(".")
    require(len(labels) >= 2 and labels[-1] != "localhost"
            and not re.fullmatch(r"(?:[0-9]+|0x[0-9a-f]+)", labels[-1])
            and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)
            and (port is None or 1 <= int(port) <= 65535), "delivery-origin")


def _delivery_hash(value):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "delivery-hash")
    return value


def _vendor_input(eid, payload, fields, details, identity):
    scope = payload["scope"]
    account = scope["account_id"]
    tenant = _delivery_hash(details["tenant_identity_sha256"])
    identity["tenant_identity_sha256"] = tenant
    expected = {key: payload[key] for key in ("vendor", "function", "destination_kind")}
    expected["tenant_identity_sha256"] = tenant
    if eid == "E114":
        require(set(fields) == {"destination", "splunk.hec_endpoint", "splunk.hec_endpoint_type",
                "splunk.hec_acknowledgment_timeout", "destination_secret_arn", "backup_bucket_arn", "kms_key_arn"},
                "delivery-log-fields")
        timeout = fields["splunk.hec_acknowledgment_timeout"]
        require(fields["destination"] == "splunk" and type(timeout) is int and 180 <= timeout <= 600
                and fields["splunk.hec_endpoint_type"] in ("Raw", "Event")
                and fields["backup_bucket_arn"] == "arn:aws:s3:::" + scope["project"] + "-dev-s3-delivery-failures",
                "delivery-log-input")
        _storage_key(fields["kms_key_arn"], account)
        _hec_origin(fields["splunk.hec_endpoint"])
        _credential_reference(fields["destination_secret_arn"], account)
        index = payload["destination_id"]
        expected.update(index_name=index, allowed_indexes=[index], default_index=index,
                        hec_endpoint=fields["splunk.hec_endpoint"], hec_endpoint_type=fields["splunk.hec_endpoint_type"],
                        index_acknowledgment_enabled=True, credential_secret_arn=fields["destination_secret_arn"])
        projection = dict(destination="splunk", index_name=index)
    else:
        endpoint = "https://events.pagerduty.com/v2/enqueue"
        require(set(fields) == {"delivery_mode", "endpoint_url", "allowed_hosts", "auth_header_name",
                                "secret_arn", "mapping_json"}
                and fields["delivery_mode"] == "pagerduty_v2" and fields["endpoint_url"] == endpoint
                and fields["allowed_hosts"] == ["events.pagerduty.com"] and fields["auth_header_name"] == "Authorization"
                and type(fields["mapping_json"]) is str and _strict(fields["mapping_json"].encode("utf-8"), 64) == {},
                "delivery-event-input")
        _credential_reference(fields["secret_arn"], account)
        projection = dict(delivery_mode="pagerduty_v2", service_id=payload["destination_id"],
                          escalation_policy_id=payload["escalation_policy_id"])
        expected.update(service_id=projection["service_id"], escalation_policy_id=projection["escalation_policy_id"],
                        integration_kind="events_v2", endpoint_url=endpoint, credential_secret_arn=fields["secret_arn"])
    require(digest(details) == digest(expected), "delivery-vendor-readback")
    return dict(input_projection=projection)


def _failure_input(eid, payload, selection, fields, details, identity, hashes):
    purpose = _DELIVERY_KEYS[eid]
    route = payload["failure_delivery_bindings"][purpose]
    account = payload["scope"]["account_id"]
    projection = dict(backup_bucket_arn=route["bucket_arn"], kms_key_arn=route["kms_key_arn"])
    if eid == "E115":
        destination = "splunk" if selection["or"]["log_analytics"] == "splunk" else "opensearchserverless"
        expected = dict(projection, destination=destination)
    else:
        region = fields["endpoints.newrelic_region"]
        require(region in ("US", "EU"), "delivery-metrics-region")
        expected = {**projection, "endpoints.newrelic_region": region}
    require(digest(fields) == digest(expected), "delivery-failure-input")
    bucket_hash = _delivery_hash(details["bucket_policy_sha256"])
    kms_hash = _delivery_hash(details["kms_policy_sha256"])
    hashes.extend((bucket_hash, kms_hash))
    base = route["bucket_arn"] + "/" + route["prefix"]
    grant = dict(purpose=purpose, bucket_owner_account_id=account, bucket_arn=route["bucket_arn"],
                 encryption="kms", kms_key_arn=route["kms_key_arn"], versioning_enabled=True,
                 prefix=route["prefix"], authorized_role_arn=route["role_arn"],
                 principal_account_arn=f"arn:aws:iam::{account}:root", principal_condition="ArnEquals:aws:PrincipalArn",
                 bucket_actions=["s3:GetBucketLocation", "s3:ListBucket", "s3:ListBucketMultipartUploads"],
                 object_actions=["s3:AbortMultipartUpload", "s3:GetObject", "s3:PutObject"],
                 object_resources=[base + "/error/*", base + "/failed/*"],
                 bucket_policy_sha256=bucket_hash, kms_policy_sha256=kms_hash)
    require(digest(details) == digest(grant), "delivery-failure-readback")
    identity["failure_purpose"] = purpose
    return dict(input_projection=projection,
                failure_route=dict(purpose=purpose, prefix=route["prefix"], role_arn=route["role_arn"]))


def _delivery_comparison(eid, data, snapshot, profile, selection, observation, documents, context, now):
    name, _, _, _, input_name = DELIVERY_EDGES[eid]
    scope = data["payload"]["scope"]
    incoming = _lake_document(documents, "consumer_input")
    observed = _lake_document(documents, "destination_readback")
    require(type(incoming) is dict and type(incoming["fields"]) is dict
            and type(observed) is dict and type(observed["details"]) is dict, "delivery-documents")
    fields, details = incoming["fields"], observed["details"]
    origin = {k: data[k] for k in ("source_commit", "source_tree", "state_identity", "payload_sha256")}
    require(digest(incoming) == digest(dict(scope=scope, input_name=input_name, fields=fields,
            consumer_commit=profile["consumer_commit"], consumer_tree=profile["consumer_tree"]))
            and digest(observed) == digest(dict(scope=scope, details=details, **origin)), "delivery-generation")
    hashes = [documents["consumer_input_raw_sha256"], documents["destination_readback_raw_sha256"]]
    # The input digest covers only the named observed subset, never whole tfvars.
    identity = dict(origin, selection_payload_sha256=data["selection_payload_sha256"],
                    snapshot_raw_sha256=hashlib.sha256(snapshot).hexdigest(), input_name=input_name,
                    input_sha256=digest(incoming), consumer_input_raw_sha256=hashes[0],
                    destination_readback_raw_sha256=hashes[1])
    identity.update({k: profile[k] for k in ("profile_binding_sha256", "consumer_commit", "consumer_tree")})
    if name == "storage-ref":
        result = _failure_input(eid, data["payload"], selection, fields, details, identity, hashes)
    else:
        result = _vendor_input(eid, data["payload"], fields, details, identity)
    if eid in ("E114", "E115"):
        identity["failure_input_sha256"] = digest({key: fields[key] for key in (
            "destination", "backup_bucket_arn", "kms_key_arn")})
        result["_destination"] = fields["destination"]
    require(len(set(hashes)) == len(hashes), "delivery-observation-reuse")
    subject = dict(kind="vendor-delivery-input-offline-v1", edge_id=eid, interface_id=name, interface_version=1,
                   producer=data["producer"], consumer=data["consumer"], scope=scope, **identity)
    if not _storage_records(data, observation, context, subject, now):
        return _profile_blocked("delivery-record-missing")
    evidence = [context["evidence_catalog"][ref]["sha256"] for ref in data["evidence_refs"]]
    require(len(set(evidence)) == len(evidence), "delivery-evidence-reuse")
    if not set(hashes) <= set(evidence):
        return _profile_blocked("delivery-evidence-incomplete")
    return deepcopy(dict(status="READY_OFFLINE", activation_permitted=False, edge=eid,
                         payload=data["payload"], **result, **identity))


@_boundary
def _delivery_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                   predicate_value, now, producer_snapshot_bytes, profile_observation, delivery_observation,
                   authenticated=None):
    name, producer, phase, output, _ = DELIVERY_EDGES[edge_id]
    require(consumer_phase == phase and predicate_value is None, "delivery-request")
    missing = _profile_blocked("delivery-observation-missing")
    if any(item is None for item in (context_bytes, context_digest, envelope, producer_snapshot_bytes,
                                     profile_observation, delivery_observation, now)):
        return missing
    require(isinstance(now, datetime), "delivery-clock")
    if now.utcoffset() is None:
        return missing
    keys = {"consumer_input_bytes", "consumer_input_raw_sha256",
            "destination_readback_bytes", "destination_readback_raw_sha256"}
    require(type(delivery_observation) is dict and set(delivery_observation) <= keys
            and type(profile_observation) is dict and set(profile_observation) <= _PROFILE_INPUTS,
            "delivery-observation-shape")
    if (any(delivery_observation.get(k) is None for k in keys)
            or any(profile_observation.get(k) is None for k in _PROFILE_INPUTS)):
        return missing
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    require(type(snapshot) is dict and set(snapshot) <= {output}, "delivery-snapshot")
    candidate = snapshot.get(output)
    if candidate is None or candidate == {}:
        return missing
    key = _DELIVERY_KEYS[edge_id]
    require(type(candidate) is dict, "delivery-output")
    if name == "storage-ref":
        if candidate.get("buckets") == {}:
            return missing
    else:
        require(set(candidate) == {key}, "delivery-output-lane")
        candidate = candidate[key]
        if candidate is None or candidate == {}:
            return missing
    data = _strict(envelope, 4_000_000)
    require(type(data) is dict, "delivery-envelope")
    if any(data.get(k) is None for k in ("readiness", "approval_ref", "evidence_refs", "state_identity")):
        return missing
    if data["evidence_refs"] == []:
        return missing
    compiled[3](data)
    scope = expected_scope
    root = producer.split(":")[0]
    payload = data["payload"]
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == 1
            and data["interface_id"] == name and data["evidence_class"] == "OFFLINE"
            and data["producer"] == {"root": root, "phase": producer}
            and data["consumer"] == {"root": phase.split(":")[0], "phase": phase}
            and type(scope) is dict and set(scope) == {"project", "environment", "partition", "account_id", "region"}
            and scope == data["deployment_scope"] == data["resource_scope"] == payload["scope"]
            and scope["partition"] == "aws" and scope["region"] == "ca-central-1"
            and scope["account_id"] != "000000000000", "delivery-envelope-identity")
    require(digest(candidate) == digest(payload) == data["payload_sha256"]
            and same_scope_arns(payload, scope), "delivery-payload-identity")
    if name == "storage-ref":
        _storage_projection(name, payload, scope, compiled[5])
        if key not in payload["failure_delivery_bindings"]:
            return _profile_blocked("delivery-route-missing")
    else:
        compiled[5][name](payload)
        require(type(payload["schema_version"]) is int and payload["activation_permitted"] is False
                and payload["status"] == "BLOCKED", "delivery-candidate")
        if edge_id == "E114":
            index = (scope["project"] + "_" + scope["environment"]).replace("-", "_") + "_logs"
            require(payload["vendor"] == "splunk" and payload["destination_id"] == index
                    and re.fullmatch("[a-z][a-z0-9_]{0,63}", index), "delivery-index")
        else:
            require(payload["vendor"] == "pagerduty" and all(re.fullmatch("[A-Za-z0-9_-]{1,64}", payload[k])
                    for k in ("destination_id", "escalation_policy_id")), "delivery-service")
    if scope["environment"] != "dev":
        return _profile_blocked("delivery-scope-unregistered")
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30)
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "delivery-freshness")
    if root not in context["state_registry"] or digest(scope) not in context.get("selection_anchors", {}):
        return missing
    if name == "storage-ref":
        _storage_origin(data, scope, context)
    else:
        _vendor_origin(data, scope, context)
    selected = _delivery_hash(data["selection_payload_sha256"])
    require(selected == context["selection_anchors"][digest(scope)]["payload_sha256"], "delivery-selection-anchor")
    profile, selection = _delivery_profile(edge_id, profile_observation, scope, context_bytes, context_digest,
                                           now, selected)
    if profile is None:
        return _profile_blocked("delivery-selection-mismatch")
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(g) != "CLOSED" for g in compiled[0][edge_id]["evidence_gate_ids"])):
        return _profile_blocked("delivery-readiness")
    return _delivery_comparison(edge_id, data, producer_snapshot_bytes, profile, selection,
                                profile_observation, delivery_observation, context, now)


@_boundary
def _delivery_group(results, requested, envelopes):
    destinations = {eid: results[eid].pop("_destination", None) for eid in requested}
    pair = {"E114", "E115"}
    if "E114" in requested or destinations.get("E115") == "splunk":
        require(destinations.get("E115") != "opensearchserverless", "delivery-group-destination")
        if not pair <= requested or any(results[e]["status"] != "READY_OFFLINE" for e in pair):
            for eid in pair & requested:
                if results[eid]["status"] == "READY_OFFLINE":
                    results[eid] = _profile_blocked("delivery-group-required")
        else:
            logs, failure = results["E114"], results["E115"]
            require(logs["payload"]["scope"] == failure["payload"]["scope"]
                    and all(logs[k] == failure[k] for k in ("profile_binding_sha256", "selection_payload_sha256",
                            "consumer_commit", "consumer_tree", "failure_input_sha256")), "delivery-group-generation")
            first, second = (_storage_refs(_strict(envelopes[e], 4_000_000)) for e in ("E114", "E115"))
            require(first.isdisjoint(second), "delivery-group-reference-reuse")
    if any(row["status"] not in ("READY_OFFLINE", "NOT_SELECTED") for row in results.values()):
        for eid in requested:
            if results[eid]["status"] == "READY_OFFLINE":
                results[eid] = _profile_blocked("delivery-group-incomplete")


def _egress_vault_profile(eid, observation, scope, context_bytes, context_digest, now, selected):
    _security_profile_input(observation, "E100" if eid == "E118" else "E102")
    profile = bind_selection_profile(expected_scope=scope, context_bytes=context_bytes, context_digest=context_digest,
                                     now=now, **observation)
    if profile["status"] == "BLOCKED":
        return None, None
    require(profile["status"] == "PROFILE_BOUND_OFFLINE" and profile["activation_permitted"] is False
            and profile["selection_payload_sha256"] == selected, "egress-vault-profile")
    raw = _strict(observation["profile_bytes"], 131072)
    reference = _strict(observation["producer_snapshot_bytes"], 131072)[OUTPUT]
    _selection_validator()(reference, expected_scope=scope)
    require(digest(reference) == selected and digest(raw) == profile["profile_sha256"], "egress-vault-generation")
    selection = reference["selection"]
    if eid == "E118":
        phases = set(_EGRESS_CHAIN) | {"network-protection:selection-bound", "observability:selection-bound",
                                      "external-services:configured", "observability:pagerduty-destination-bound"}
        enabled = selection["and"]["pagerduty"] is True and raw["flags"]["security.network_firewall"] is True
        sibling = "E117"
    else:
        phases = set(_VAULT_CHAIN) | {"vault-config:selection-bound", "platform-addons:selection-bound"}
        enabled = selection["or"]["secrets_management"] == "hashicorp_vault"
        sibling = "E055"
    root = EGRESS_VAULT_EDGES[eid][1].split(":")[0]
    if not (enabled and phases <= set(profile["selected_phases"])
            and {p.split(":")[0] for p in phases} <= set(profile["roots_selected"])
            and raw["backend_modes"][root] == "LOCAL"
            and all(profile["edges"][key]["status"] == "REQUIRED_SELECTED"
                    and profile["edges"][key]["predicate_status"] == "TRUE" for key in (eid, sibling))):
        return None, None
    return profile, selection


def _egress_vault_origin(data, scope, context, root):
    commit, tree = data["source_commit"], data["source_tree"]
    require(all(re.fullmatch("[0-9a-f]{40}", v) for v in (commit, tree))
            and commit in context["reviewed_commits"] and context["reviewed_commit_trees"].get(commit) == tree,
            "egress-vault-source")
    state = data["state_identity"]
    require(set(state) == {"root", "backend_kind", "state_key", "lineage", "serial", "scope", "backend_identity"}
            and state["root"] == root and state["backend_kind"] == "LOCAL"
            and state["state_key"] == "terraform.tfstate" and state["scope"] == scope
            and re.fullmatch(_UUID, state["lineage"]) and type(state["serial"]) is int and state["serial"] >= 0,
            "egress-vault-state")
    slot = state["backend_identity"]
    require(len(slot) <= 512 and re.fullmatch(
        r"local:(?:/[a-zA-Z0-9._-]+)*/infra/services/dev/ca-central-1/" + root + r"/terraform\.tfstate", slot)
        and not {".", ".."}.intersection(slot.split("/"))
        and digest(context["state_registry"][root]) == digest(state), "egress-vault-backend")


def _o23_domains(data, selection, context, observation, now):
    payload = data["payload"]
    selected = {"or." + key + "=" + value for key, value in selection["or"].items() if type(value) is str}
    selected.update(group + "." + key + "=true" for group in ("and", "optional")
                    for key, value in selection[group].items() if value is True)
    envelope = _strict(observation["envelope_bytes"], 4_000_000)
    refs = _storage_refs(data) | {observation["profile_approval_ref"], *observation["profile_evidence_refs"],
                                  envelope["approval_ref"], *envelope["evidence_refs"]}
    domains, suffixes, routes = set(), set(), []
    complete = True
    for route_id, route in payload["routes"].items():
        selector = route["selection_id"]
        require(selector in selected, "egress-route-selection")
        if selector == "and.pagerduty=true":
            routes.append(route_id)
            require(set(route["domains"]) == {"events.pagerduty.com"}, "egress-pagerduty-domain")
        for domain, review in route["domains"].items():
            ref = review["evidence_ref"]
            suffix = domain.startswith(".")
            require(domain not in domains and ref not in refs and review["suffix_approved"] is suffix
                    and re.fullmatch(r"[.]?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}", domain),
                    "egress-domain")
            domains.add(domain)
            refs.add(ref)
            if suffix:
                suffixes.add(domain)
            record = context["evidence_catalog"].get(ref)
            if record is None:
                complete = False
                continue
            subject = dict(kind="o23-domain-review-v1", scope=payload["scope"],
                           selection_payload_sha256=data["selection_payload_sha256"], route_id=route_id,
                           selection_id=selector, domain=domain, suffix_approved=suffix)
            require(record["class"] == "OFFLINE" and record["status"] == "VERIFIED"
                    and record["scope"] == payload["scope"] and instant(record["expires_at"]) > now
                    and digest(record["subject"]) == digest(subject), "egress-domain-review")
            _delivery_hash(record["sha256"])
    require(sorted(domains) == payload["allowed_domains"] and sorted(suffixes) == payload["reviewed_suffixes"],
            "egress-domain-inventory")
    return routes[0] if complete and len(routes) == 1 else None


def _o23_network(payload):
    scope = payload["scope"]
    arn = "arn:aws:network-firewall:ca-central-1:" + scope["account_id"] + ":"
    prefix = scope["project"] + "-dev-nfw-"
    require(payload["rule_group_arn"] == arn + "stateful-rulegroup/" + prefix + "egress-allowlist"
            and payload["firewall_policy_arn"] == payload["attached_policy_arn"] == arn + "firewall-policy/" + prefix + "policy-egress"
            and re.fullmatch(arn + "firewall/[A-Za-z0-9_-]{1,128}", payload["firewall_arn"]), "egress-attachment")
    azs = set(payload["protected_private_azs"])
    direct = set(payload["direct_nat_azs"])
    firewalls, endpoints = payload["firewall_subnet_ids_by_az"], payload["endpoint_ids_by_az"]
    require(sorted(azs) == payload["protected_private_azs"] and sorted(direct) == payload["direct_nat_azs"]
            and azs.isdisjoint(direct) and azs <= firewalls.keys()
            and len(set(firewalls.values())) == len(firewalls)
            and len(set(endpoints.values())) == len(endpoints), "egress-zones")
    private, networks = {}, []
    for item in payload["protected_private_subnets"].values():
        subnet = item["subnet_id"]
        network = ipaddress.IPv4Network(item["cidr_block"], strict=True)
        require(str(network) == item["cidr_block"] and 16 <= network.prefixlen <= 28
                and not any(network.overlaps(other) for other in networks)
                and subnet not in private and subnet not in firewalls.values(), "egress-private-network")
        private[subnet] = item
        networks.append(network)
    require({v["availability_zone"] for v in private.values()} == azs, "egress-private-zones")
    return private if set(endpoints) == azs else None


def _o23_paths(paths, private, payload):
    require(type(paths) is dict and paths.keys() <= private.keys(), "egress-route-inventory")
    by_zone = {}
    for subnet, path in paths.items():
        az = private[subnet]["availability_zone"]
        endpoint = payload["endpoint_ids_by_az"][az]
        observed = {}
        for field, prefix in (("private_route_table_id", "rtb"), ("firewall_route_table_id", "rtb"),
                              ("nat_route_table_id", "rtb"), ("nat_subnet_id", "subnet"),
                              ("nat_gateway_id", "nat"), ("nat_ipv4_default_target", "igw")):
            observed[field] = path[field]
            require(re.fullmatch(prefix + "-([0-9a-f]{8}|[0-9a-f]{17})", path[field]), "egress-route-id")
        require(len({v for k, v in observed.items() if k.endswith("route_table_id")}) == 3
                and observed["nat_subnet_id"] not in private
                and observed["nat_subnet_id"] not in payload["firewall_subnet_ids_by_az"].values(), "egress-route-tables")
        placement = tuple(observed[k] for k in ("nat_gateway_id", "nat_subnet_id", "firewall_route_table_id",
                                                "nat_route_table_id"))
        require(by_zone.setdefault(az, placement) == placement
                and all(all(a != b for a, b in zip(placement, other)) for zone, other in by_zone.items() if zone != az),
                "egress-nat-placement")
        expected = dict(observed, availability_zone=az, private_ipv4_default_target=endpoint,
                        firewall_ipv4_default_target=observed["nat_gateway_id"],
                        nat_return_cidr=private[subnet]["cidr_block"], nat_return_target=endpoint,
                        ipv6_default_route=None, alternate_egress_targets=[])
        require(digest(path) == digest(expected), "egress-route-path")
    return paths.keys() == private.keys()


def _o23_input(data, selection, context, observation, now, fields, details, identity, hashes):
    payload = data["payload"]
    private = _o23_network(payload)
    route = _o23_domains(data, selection, context, observation, now)
    if not private or route is None:
        return None
    subnets = fields["subnet_ids"]
    require(type(subnets) is list and 1 <= len(subnets) <= 64 and sorted(set(subnets)) == subnets
            and set(subnets) <= private.keys(), "egress-adapter-placement")
    projection = dict(vpc_id=payload["vpc_id"], subnet_ids=subnets, allowed_hosts=["events.pagerduty.com"],
                      delivery_mode="pagerduty_v2")
    require(digest(fields) == digest(dict(projection, endpoint_url="https://events.pagerduty.com/v2/enqueue")),
            "egress-adapter")
    paths = details.get("route_paths_by_private_subnet")
    if paths is None or not _o23_paths(paths, private, payload):
        return None
    inventory = digest({k: payload[k] for k in ("routes", "allowed_domains", "reviewed_suffixes")})
    expected = {k: payload[k] for k in (
        "vpc_id", "firewall_arn", "attached_policy_arn", "rule_group_arn", "rule_order", "target_types",
        "allowed_domains", "reviewed_suffixes", "stateful_default_actions", "stream_exception_policy",
        "endpoint_ids_by_az", "firewall_subnet_ids_by_az", "protected_private_subnets")}
    expected.update(home_net_cidrs=sorted(v["cidr_block"] for v in private.values()),
                    stateless_default_actions=["aws:forward_to_sfe"], stateless_fragment_default_actions=["aws:forward_to_sfe"],
                    rule_group_references=[dict(arn=payload["rule_group_arn"], priority=10)], firewall_status="READY",
                    endpoint_status_by_az={az: "READY" for az in payload["endpoint_ids_by_az"]},
                    route_paths_by_private_subnet=paths, domain_inventory_sha256=inventory)
    require(digest(details) == digest(expected), "egress-readback")
    identity.update(pagerduty_route_id=route, allowed_domains_sha256=digest(payload["allowed_domains"]),
                    domain_inventory_sha256=inventory, route_paths_sha256=digest(paths))
    hashes.extend((inventory, identity["route_paths_sha256"]))
    return projection


def _vault_application(payload, selection, fields, details, identity, hashes):
    project = payload["scope"]["project"]
    namespace, account = project + "-app", project + "-application"
    roles, databases = payload["application_roles"], payload["database_roles"]
    reserved = {"default", "kube-system", "kube-public", "kube-node-lease", "vault",
                "vault-secrets-operator-system", "flux-system"}
    require(reserved.isdisjoint(roles) and all(
        re.fullmatch("[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?", ns) and role == ns + "-app"
        for ns, role in roles.items()), "vault-application-roles")
    for key, item in databases.items():
        require(re.fullmatch("[a-z][a-z0-9-]{1,62}", key) and not key.endswith("-")
                and item["path"] == "creds/" + key and item["mount"] == "database"
                and item["application"] in roles, "vault-database-role")
    if namespace not in roles:
        return None
    dynamic = selection["optional"]["vault_dynamic_credentials"]
    mount = payload["database_mount_path"]
    if not dynamic:
        require(mount is None and not databases, "vault-static-only")
    elif mount != "database" or not any(item["application"] == namespace for item in databases.values()):
        return None

    role = roles[namespace]
    address = payload["vault_address"]
    kv_path = "apps/" + namespace + "/config"
    path = connection_hash = dynamic_input = database = None
    if dynamic:
        if fields.get("dynamic_secret") is None or details.get("database") is None:
            return None
        path = fields["dynamic_secret"]["path"]
        require(re.fullmatch("creds/[a-z][a-z0-9-]{1,62}", path), "vault-role-path")
        key = path.split("/")[1]
        require(databases.get(key) == dict(mount=mount, path=path, application=namespace), "vault-role-binding")
        dynamic_input = dict(name="app-db-credentials", namespace=namespace, vault_auth_ref="app",
                             mount=mount, path=path, renewal_percent=67, revoke=False,
                             destination_name="app-db-credentials", create=True, overwrite=False,
                             type="Opaque", exclude_raw=True, includes=["^username$", "^password$"])
        db = details["database"]
        if any(db.get(k) is None for k in ("connection_binding_sha256", "connection_name",
                                            "connection_registered", "bootstrap_rotated", "role_bound")):
            return None
        connection_hash = _delivery_hash(db["connection_binding_sha256"])
        require(re.fullmatch("[a-z][a-z0-9-]{1,62}", db["connection_name"]), "vault-connection")
        database = dict(mount=mount, role=key, path=path, application=namespace, connection_name=db["connection_name"],
                        connection_registered=True, bootstrap_rotated=True, role_bound=True,
                        read_policy_path="database/" + path, read_capabilities=["read"],
                        connection_binding_sha256=connection_hash)
        hashes.append(connection_hash)
    connection = dict(address=address, ca_cert_secret="vault-ca", skip_tls_verify=False)
    auth = dict(name="app", namespace=namespace, method="kubernetes", mount=payload["kubernetes_auth_path"],
                role=role, service_account=account, audiences=["vault"])
    static = dict(name="app-config", namespace=namespace, vault_auth_ref="app", mount=payload["kv_mount_path"],
                  type="kv-v2", path=kv_path, refresh_after="60s", destination_name="app-config", create=True)
    require(digest(fields) == digest(dict(connection=connection, auth=auth, static_secret=static,
                                          dynamic_secret=dynamic_input)), "vault-template-contract")
    if any(details.get(k) is None for k in ("ca_bundle_sha256", "ca_secret_ref", "cluster_binding_sha256",
                                            "server_initialized", "server_unsealed", "server_tls_verified",
                                            "application_role")):
        return None
    ca = _delivery_hash(details["ca_bundle_sha256"])
    cluster = _delivery_hash(details["cluster_binding_sha256"])
    reference = dict(namespace="vault-secrets-operator-system", name="vault-ca", key="ca.crt", ca_bundle_sha256=ca)
    application = dict(namespace=namespace, service_account=account, role=role, audience="vault",
                       policy_name=namespace + "-app-read", read_path="kv/data/apps/" + namespace + "/*",
                       metadata_path="kv/metadata/apps/" + namespace + "/*", read_capabilities=["read"],
                       metadata_capabilities=["read", "list"])
    expected = dict(address=address, ca_bundle_sha256=ca, ca_secret_ref=reference, server_initialized=True,
                    server_unsealed=True, server_tls_verified=True, cluster_binding_sha256=cluster,
                    auth_mount="kubernetes", kv_mount="kv", kv_version=2, application_role=application, database=database)
    require(digest(details) == digest(expected), "vault-runtime-readback")
    identity.update(ca_bundle_sha256=ca, ca_secret_ref_sha256=digest(reference), cluster_binding_sha256=cluster,
                    database_connection_binding_sha256=connection_hash)
    hashes.extend((ca, cluster))
    return dict(vault_address=address, ca_secret_ref=reference, kubernetes_auth_path=payload["kubernetes_auth_path"],
                kv_mount_path=payload["kv_mount_path"], application_role=role, application_namespace=namespace,
                service_account=account, kv_path=kv_path, database_mount_path=mount, database_role_path=path)


def _egress_vault_comparison(eid, data, snapshot, profile, selection, observation, documents, context, now):
    name, _, _, _, input_name = EGRESS_VAULT_EDGES[eid]
    scope = data["payload"]["scope"]
    incoming = _lake_document(documents, "consumer_input")
    observed = _lake_document(documents, "destination_readback")
    require(type(incoming) is dict and type(incoming["fields"]) is dict
            and type(observed) is dict and type(observed["details"]) is dict, "egress-vault-documents")
    fields, details = incoming["fields"], observed["details"]
    origin = {k: data[k] for k in ("source_commit", "source_tree", "state_identity", "payload_sha256")}
    require(digest(incoming) == digest(dict(scope=scope, input_name=input_name, fields=fields,
            consumer_commit=profile["consumer_commit"], consumer_tree=profile["consumer_tree"]))
            and digest(observed) == digest(dict(scope=scope, details=details, **origin)), "egress-vault-generation")
    hashes = [documents["consumer_input_raw_sha256"], documents["destination_readback_raw_sha256"]]
    # The input digest covers only the named observed subset, never whole tfvars.
    identity = dict(origin, selection_payload_sha256=data["selection_payload_sha256"],
                    snapshot_raw_sha256=hashlib.sha256(snapshot).hexdigest(), input_name=input_name,
                    input_sha256=digest(incoming), consumer_input_raw_sha256=hashes[0],
                    destination_readback_raw_sha256=hashes[1])
    identity.update({k: profile[k] for k in ("profile_binding_sha256", "consumer_commit", "consumer_tree")})
    if eid == "E118":
        projection = _o23_input(data, selection, context, observation, now, fields, details, identity, hashes)
    else:
        projection = _vault_application(data["payload"], selection, fields, details, identity, hashes)
    if projection is None:
        return _profile_blocked("egress-vault-readback-missing")
    require(len(set(hashes)) == len(hashes), "egress-vault-observation-reuse")
    subject = dict(kind="egress-vault-input-offline-v1", edge_id=eid, interface_id=name, interface_version=1,
                   producer=data["producer"], consumer=data["consumer"], scope=scope, **identity)
    if not _storage_records(data, observation, context, subject, now):
        return _profile_blocked("egress-vault-record-missing")
    evidence = [context["evidence_catalog"][ref]["sha256"] for ref in data["evidence_refs"]]
    require(len(set(evidence)) == len(evidence), "egress-vault-evidence-reuse")
    if not set(hashes) <= set(evidence):
        return _profile_blocked("egress-vault-evidence-incomplete")
    return deepcopy(dict(status="READY_OFFLINE", activation_permitted=False, edge=eid,
                         payload=data["payload"], input_projection=projection, **identity))


def _candidate_strings(value):
    # Reject non-ASCII and control characters, including final newlines in anchored patterns.
    if type(value) is dict:
        for key, item in value.items():
            _candidate_strings(key)
            _candidate_strings(item)
    elif type(value) is list:
        for item in value:
            _candidate_strings(item)
    elif type(value) is str:
        require(re.fullmatch("[ -~]+", value), "egress-vault-string")


@_boundary
def _egress_vault_edge(edge_id, envelope, *, consumer_phase, expected_scope, context_bytes, context_digest,
                       predicate_value, now, producer_snapshot_bytes, profile_observation, egress_vault_observation,
                       authenticated=None):
    name, producer, phase, output, _ = EGRESS_VAULT_EDGES[edge_id]
    require(consumer_phase == phase and predicate_value is None, "egress-vault-request")
    missing = _profile_blocked("egress-vault-observation-missing")
    documents = egress_vault_observation
    if any(item is None for item in (context_bytes, context_digest, envelope, producer_snapshot_bytes,
                                     profile_observation, documents, now)):
        return missing
    keys = {"consumer_input_bytes", "consumer_input_raw_sha256",
            "destination_readback_bytes", "destination_readback_raw_sha256"}
    require(type(documents) is dict and set(documents) <= keys
            and type(profile_observation) is dict and set(profile_observation) <= _PROFILE_INPUTS,
            "egress-vault-observation")
    if (any(documents.get(k) is None for k in keys)
            or any(profile_observation.get(k) is None for k in _PROFILE_INPUTS)):
        return missing
    compiled, context = authenticated or _anchored(context_bytes, context_digest)
    snapshot = _strict(producer_snapshot_bytes, 131072)
    require(type(snapshot) is dict and set(snapshot) <= {output}, "egress-vault-snapshot")
    candidate = snapshot.get(output)
    if candidate is None or candidate == {}:
        return missing
    require(type(candidate) is dict, "egress-vault-output")
    if edge_id == "E118":
        if any(k in candidate and candidate[k] is None for k in (
                "firewall_arn", "attached_policy_arn", "firewall_policy_arn", "rule_group_arn", "endpoint_ids_by_az")):
            return missing
        endpoints = candidate["endpoint_ids_by_az"]
        require(type(endpoints) is dict, "egress-endpoints")
        if not endpoints or None in endpoints.values():
            return missing
    else:
        require(type(candidate["vault_address"]) is str, "vault-address")
        if candidate["vault_address"] != "https://vault.vault.svc.cluster.local:8200":
            return _profile_blocked("egress-vault-scope-unregistered")
        for key in ("application_roles", "database_roles"):
            roles = candidate[key]
            if roles is None:
                return missing
            require(type(roles) is dict, "vault-role-map")
            if None in roles.values() or (key == "application_roles" and not roles):
                return missing
    data = _strict(envelope, 4_000_000)
    require(type(data) is dict, "egress-vault-envelope")
    if data.get("state_identity") is None:
        return _profile_blocked("egress-vault-state-missing")
    if any(data.get(k) is None for k in ("readiness", "approval_ref", "evidence_refs")) or data["evidence_refs"] == []:
        return missing
    compiled[3](data)
    root = producer.split(":")[0]
    scope, payload = expected_scope, data["payload"]
    require(type(data["schema_version"]) is int and data["schema_version"] == 2
            and type(data["interface_version"]) is int and data["interface_version"] == 1
            and data["interface_id"] == name and data["evidence_class"] == "OFFLINE"
            and data["producer"] == {"root": root, "phase": producer}
            and data["consumer"] == {"root": phase.split(":")[0], "phase": phase}
            and type(scope) is dict and scope == data["deployment_scope"] == data["resource_scope"] == payload["scope"]
            and scope["partition"] == "aws" and scope["region"] == "ca-central-1"
            and scope["account_id"] != "000000000000", "egress-vault-envelope-identity")
    require(candidate == payload and digest(candidate) == digest(payload) == data["payload_sha256"]
            and type(payload["schema_version"]) is int and payload["schema_version"] == 1
            and payload["status"] == "BLOCKED" and payload["activation_permitted"] is False
            and same_scope_arns(payload, scope), "egress-vault-candidate")
    _candidate_strings(payload)
    compiled[5][name](payload)
    if scope["environment"] != "dev":
        return _profile_blocked("egress-vault-scope-unregistered")
    require(isinstance(now, datetime) and now.utcoffset() is not None, "egress-vault-clock")
    retrieved = instant(context["retrieved_at"])
    require(retrieved <= instant(context["now"]) <= now and now - retrieved <= timedelta(minutes=30)
            and instant(data["issued_at"]) <= now < instant(data["expires_at"]), "egress-vault-freshness")
    if root not in context["state_registry"]:
        return _profile_blocked("egress-vault-state-missing")
    _egress_vault_origin(data, scope, context, root)
    selected = _delivery_hash(data["selection_payload_sha256"])
    anchor = context.get("selection_anchors", {}).get(digest(scope))
    if anchor is None:
        return missing
    require(selected == anchor["payload_sha256"], "egress-vault-selection-anchor")
    profile, selection = _egress_vault_profile(edge_id, profile_observation, scope, context_bytes, context_digest,
                                              now, selected)
    if profile is None:
        return _profile_blocked("egress-vault-profile-incomplete")
    require(payload["selection_sha256"] == selection["sha256"], "egress-vault-selection-v1")
    if (data["readiness"] != {"state": "READY", "open_gates": []}
            or any(context["gate_status"].get(g) != "CLOSED" for g in compiled[0][edge_id]["evidence_gate_ids"])):
        return _profile_blocked("egress-vault-readiness")
    return _egress_vault_comparison(edge_id, data, producer_snapshot_bytes, profile, selection,
                                    profile_observation, documents, context, now)


@_boundary
def _egress_vault_group(results, inbound, envelopes, observations, reviews):
    if "E118" not in inbound:
        return
    pair = ("E117", "E118")
    if any(results.get(eid, {}).get("status") != "READY_OFFLINE" for eid in pair):
        for eid in pair:
            if eid in results and results[eid]["status"] == "READY_OFFLINE":
                results[eid] = _profile_blocked("egress-vendor-group-required")
        return
    vendor, egress = (results[eid] for eid in pair)
    require(vendor["payload"]["scope"] == egress["payload"]["scope"]
            and all(vendor[key] == egress[key] for key in ("profile_binding_sha256", "selection_payload_sha256",
                                                           "consumer_commit", "consumer_tree")),
            "egress-vendor-generation")
    destination, adapter = (_lake_document(doc, "consumer_input")["fields"]
                            for doc in (observations["E117"], reviews["E118"]))
    require(all(destination[key] == adapter[key] for key in ("delivery_mode", "endpoint_url", "allowed_hosts")),
            "egress-vendor-destination")
    left, right = (_storage_refs(_strict(envelopes[eid], 4_000_000)) for eid in pair)
    require(left.isdisjoint(right), "egress-vendor-reference-reuse")
