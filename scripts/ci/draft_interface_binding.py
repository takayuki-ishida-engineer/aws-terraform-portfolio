"""Q2D/Q2I interface preflight using the existing read-only INT-00 schemas.

The adapter caller supplies independently obtained bytes and the expected context
digest. This performs no Terraform, network, state or credential operations.
"""
from datetime import datetime, timedelta, timezone
from functools import lru_cache, wraps
import importlib.util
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
STATE_EXTENSIONS = {"scope", "serial", "backend_identity"}
PRODUCER = {"root": "technology-selection", "phase": "technology-selection:resolved"}
OUTPUT = "selection_reference_candidate"


def _generation(edge_id):
    require(type(edge_id) is str and re.fullmatch(r"E[0-9]{3}", edge_id)
            and edge_id <= "E106", "unknown-edge")
    return edge_id in SELECTION_EDGES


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
    require(len(edges) == len(documents[1]["phase_edges"]) == 106 and len(roots) == 26
            and len(versions) == 34 and versions["selection-ref"] == 1, "catalog-inventory")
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
              context_digest, predicate_value=None, now, producer_snapshot_bytes=None):
    if _generation(edge_id):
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
    require(upgraded == (edge_id in SELECTION_EDGES), "generation-binding-not-registered")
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
              producer_snapshots=None):
    """Resolve the entire requested phase set against a single inventory."""
    require(type(root) is str and isinstance(phases, (list, tuple)) and all(type(p) is str for p in phases)
            and len(phases) == len(set(phases)) > 0, "invalid-root-selection")
    selected = any(p.endswith(":selection-bound") or p == PRODUCER["phase"] for p in phases)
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
    require(isinstance(snapshots, dict) and set(snapshots) <= (incoming.keys() & SELECTION_EDGES),
            "unexpected-root-snapshot")
    results = {}
    for edge, row in incoming.items():
        params = dict(consumer_phase=row["consumer"], expected_scope=scope, context_bytes=context_bytes,
                      context_digest=context_digest, predicate_value=predicates.get(row["required_when"]), now=now)
        if _generation(edge):
            require(authenticated is not None, "selection-catalog-required")
            results[edge] = _selection_edge(edge, envelopes.get(edge), **params, authenticated=authenticated,
                                            producer_snapshot_bytes=snapshots.get(edge))
        else:
            results[edge] = _bind(edge, envelopes.get(edge), **params, compiled=compiled)
    return results


def bind_producer_output(edge_id, outputs, envelope, **binding_context):
    """Bind a schema-scoped Terraform output snapshot, with no state access.

    Output data is untrusted and can only corroborate an independently verified
    envelope. Other outputs are ignored and are never returned.
    """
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
