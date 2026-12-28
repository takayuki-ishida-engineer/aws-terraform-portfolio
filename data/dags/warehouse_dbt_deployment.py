"""Build and inspect the offline E071/E072 package for the warehouse DAG.

The repository binder runs during packaging. Discovery accepts an independent,
scope-bound package pin and returns verified metadata. It never executes source
or registers a DAG. Delivery, pin provisioning and Stage 4 remain blocked.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re


DAG_PATH = "data/dags/warehouse_dbt.py"
PHASE = "data-warehouse:dag"
LIMIT = 512 * 1024
SCOPE_FIELDS = {"project", "environment", "partition", "account_id", "region"}


@dataclass(frozen=True)
class DeploymentTarget:
    image_repository: str
    namespace: str
    service_account: str
    pod_irsa_role_arn: str
    image_digest: str
    irsa_binding_sha256: str
    kubernetes_connection_ref: str
    kubernetes_connection_sha256: str


@dataclass(frozen=True)
class PackagePin:
    generation: int
    scope: dict[str, str]
    package_sha256: str
    dag_commit: str
    dag_sha256: str
    expires_at: datetime


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _hash(raw):
    return hashlib.sha256(raw).hexdigest()


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _instant(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _stamp(value):
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _scope(scope):
    return (
        isinstance(scope, dict) and scope.keys() == SCOPE_FIELDS
        and all(isinstance(v, str) and v for v in scope.values())
        and scope["partition"] == "aws"
        and re.fullmatch(r"[a-z][a-z0-9-]*", scope["project"]) is not None
        and re.fullmatch(r"[a-z][a-z0-9-]*", scope["environment"]) is not None
        and re.fullmatch(r"[0-9]{12}", scope["account_id"]) is not None
        and re.fullmatch(r"[a-z]{2}(?:-[a-z0-9]+)+-[0-9]+", scope["region"]) is not None
    )


def _role(value, scope):
    return re.fullmatch(
        rf"arn:aws:iam::{scope['account_id']}:role/[A-Za-z0-9+=,.@_/-]+", value
    ) is not None


def _validate_targets(scope, mwaa, dbt, target):
    # Only a reviewed deployment target can corroborate the E072 ServiceAccount
    # mapping. E071 identifies the scheduler role and does not authorize its use in a Pod.
    from warehouse_dbt import _dns_subdomain

    _require(dbt == {
        "namespace": target.namespace,
        "service_account": target.service_account,
        "role_arn": target.pod_irsa_role_arn,
        "image_digest": target.image_digest,
    }, "target-e072-mismatch")
    _require("." not in target.namespace and _dns_subdomain(target.namespace)
             and _dns_subdomain(target.service_account), "invalid-kubernetes-target")
    _require(_role(target.pod_irsa_role_arn, scope) and _role(mwaa["execution_role_arn"], scope)
             and target.pod_irsa_role_arn != mwaa["execution_role_arn"], "execution-role-distinction")
    _require(re.fullmatch(
        rf"arn:aws:airflow:{scope['region']}:{scope['account_id']}:environment/[A-Za-z0-9_-]+",
        mwaa["environment_arn"],
    ) and re.fullmatch(r"arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", mwaa["dag_bucket_arn"]),
        "invalid-mwaa-target")
    prefix = f"{scope['account_id']}.dkr.ecr.{scope['region']}.amazonaws.com/"
    _require(target.image_repository.startswith(prefix) and re.fullmatch(
        r"[a-z0-9]+(?:[._/-][a-z0-9]+)*", target.image_repository.removeprefix(prefix)
    ), "invalid-image-repository")
    _require(re.fullmatch(r"[A-Za-z0-9_.-]+", target.kubernetes_connection_ref)
             and _digest(target.irsa_binding_sha256)
             and _digest(target.kubernetes_connection_sha256), "independent-binding-identities-required")


def projected_values(values):
    names = ("warehouse_input_database", "warehouse_input_schema", "warehouse_input_table")
    column_key = "warehouse_projection_columns"
    _require(type(values) is dict and set(values) == {*names, column_key}, "projection-fields")
    cols = values[column_key]
    _require(type(cols) is list and bool(cols), "projection-column-inventory")
    tokens = [values[key] for key in names] + cols
    _require(all(type(n) is str and re.fullmatch(r"[a-z][a-z0-9_]{0,62}", n)
                 for n in tokens), "projection-identifier")
    _require(len(cols) == len(set(cols)), "projection-duplicate-column")
    return {**{key: values[key] for key in names}, column_key: list(cols)}


def projection_binding(scope, generation, projection, expected):
    values = projected_values(projection)
    actual = _hash(_canonical({"scope": scope, "generation": generation, "vars": values}))
    _require(_digest(expected) and actual == expected, "projection-not-reviewed")
    return {"dbt_vars": values, "dbt_vars_sha256": actual}


def reviewed_quality(doc, expected, scope, generation, projection_sha, now):
    # Input is an OFFLINE projection delivered by the registered independent host.
    # Neither an SDK call, an issuer, nor a source of trust; do not expose as a CLI.
    keys = {"scope", "generation", "projection_sha256", "ruleset_sha256",
            "release_ref_sha256", "emr_state", "dq_status", "required_rules",
            "rule_results", "issued_at", "valid_until"}
    _require(type(doc) is dict and set(doc) == keys, "quality-inventory")
    _require(_digest(expected) and _hash(_canonical(doc)) == expected,
             "quality-not-reviewed")
    _require(doc["scope"] == scope and type(doc["generation"]) is int
             and doc["generation"] == generation and _digest(projection_sha)
             and doc["projection_sha256"] == projection_sha
             and _digest(doc["ruleset_sha256"]) and _digest(doc["release_ref_sha256"]),
             "quality-scope-or-generation")
    _require(doc["emr_state"] == "SUCCESS" and doc["dq_status"] == "SUCCEEDED",
             "quality-nonterminal-or-failed")
    required, results = doc["required_rules"], doc["rule_results"]
    _require(type(required) is list and 0 < len(required) <= 2048
             and all(type(n) is str and 1 <= len(n) <= 255 and n == n.strip() for n in required)
             and len(set(required)) == len(required), "quality-rule-inventory")
    _require(type(results) is list and len(results) == len(required)
             and all(type(r) is dict and set(r) == {"name", "result"}
                     and type(r["name"]) is str and r["result"] == "PASS" for r in results)
             and set(r["name"] for r in results) == set(required), "quality-rules-failed")
    for k in ("issued_at", "valid_until"):
        _require(type(doc[k]) is str and re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", doc[k]),
            "quality-time-format")
    start, end = _instant(doc["issued_at"]), _instant(doc["valid_until"])
    _require(isinstance(now, datetime) and now.utcoffset() is not None
             and start <= now < end, "quality-expired-or-future")
    return end


def build_package(*, envelopes, context_bytes, context_sha256, scope, mwaa_dbt, target,
                  generation, source_commit, dag_bytes, reviewed_dag_sha256, expires_at, now,
                  projection=None, reviewed_projection_sha256=None,
                  quality=None, reviewed_quality_sha256=None):
    """Serialize verified inputs as one deterministic object. None means E072 is unselected.

    The caller supplies the trusted target, expected digests and clock from
    outside the package. Add scripts/ci to the offline builder's Python path.
    """
    from draft_interface_binding import bind_edge, strict_json

    _require(isinstance(envelopes, dict) and envelopes.keys() <= {"E071", "E072"}, "edge-inventory")
    raw_e072 = envelopes.get("E072")
    if mwaa_dbt is False:
        _require(raw_e072 is None, "inactive-edge-has-envelope")
        return None
    _require(mwaa_dbt is True and _scope(scope), "predicate-or-scope-unresolved")
    _require(isinstance(now, datetime) and now.utcoffset() is not None
             and isinstance(expires_at, datetime) and expires_at.utcoffset() is not None,
             "trusted-clock-required")
    _require(type(generation) is int and generation > 0 and _digest(context_sha256)
             and isinstance(target, DeploymentTarget), "independent-build-inputs-required")
    _require(isinstance(dag_bytes, bytes) and 0 < len(dag_bytes) <= LIMIT and _digest(reviewed_dag_sha256)
             and _hash(dag_bytes) == reviewed_dag_sha256
             and isinstance(source_commit, str) and re.fullmatch(r"[a-f0-9]{40}", source_commit),
             "reviewed-source-required")

    receipts = {}
    deadlines = [expires_at]
    for edge, predicate in (("E071", None), ("E072", True)):
        raw = envelopes.get(edge)
        _require(isinstance(raw, bytes) and 0 < len(raw) <= LIMIT, f"{edge}-envelope-required")
        envelope = strict_json(raw.decode("utf-8"))
        result = bind_edge(edge, envelope, consumer_phase=PHASE, expected_scope=scope,
                           context_bytes=context_bytes, context_digest=context_sha256,
                           predicate_value=predicate, now=now)
        _require(result["status"] == "READY_OFFLINE", f"{edge}-{result.get('reason', 'not-ready')}")
        receipts[edge] = {
            "envelope_sha256": _hash(raw),
            "payload_sha256": envelope["payload_sha256"],
            "producer_commit": envelope["source_commit"],
            "state_identity_sha256": _hash(_canonical(envelope["state_identity"])),
            "approval_ref": envelope["approval_ref"],
            "evidence_refs": envelope["evidence_refs"],
            "payload": result["payload"],
        }
        deadlines.append(_instant(envelope["expires_at"]))

    context = strict_json(context_bytes.decode("utf-8"))
    deadlines.append(_instant(context["retrieved_at"]) + timedelta(minutes=30))
    for receipt in receipts.values():
        deadlines.append(_instant(context["approvals"][receipt["approval_ref"]]["expires_at"]))
        deadlines.extend(_instant(context["evidence_catalog"][ref]["expires_at"])
                         for ref in receipt["evidence_refs"])
    deadline = _stamp(min(deadlines))
    _require(now < _instant(deadline), "discovery-window-expired")
    _require(source_commit in context["reviewed_commits"], "unreviewed-dag-source")
    _validate_targets(scope, receipts["E071"]["payload"], receipts["E072"]["payload"], target)

    binding = {}
    if scope["environment"] == "prod":
        binding = projection_binding(scope, generation, projection, reviewed_projection_sha256)
        cap = reviewed_quality(quality, reviewed_quality_sha256, scope, generation,
                               binding["dbt_vars_sha256"], now)
        deadline = _stamp(min(_instant(deadline), cap))
        binding["quality_evidence_sha256"] = reviewed_quality_sha256
    else:
        _require(all(x is None for x in (projection, reviewed_projection_sha256, quality,
                                         reviewed_quality_sha256)), "unexpected-projection")
    package = _canonical({
        "schema": "warehouse-dbt-offline-package-v1",
        "activation": "BLOCKED",
        "generation": generation,
        "scope": scope,
        "issued_at": _stamp(now),
        "expires_at": deadline,
        "external_context_sha256": context_sha256,
        "edges": receipts,
        "deployment": {
            **binding,
            "image_repository": target.image_repository,
            "kubernetes_connection_ref": target.kubernetes_connection_ref,
            "kubernetes_connection_sha256": target.kubernetes_connection_sha256,
            "irsa_binding_sha256": target.irsa_binding_sha256,
        },
        "source": {"path": DAG_PATH, "commit": source_commit, "sha256": reviewed_dag_sha256},
        "dag_source_utf8": dag_bytes.decode("utf-8"),
    })
    _require(len(package) <= LIMIT, "package-size")
    return package


def inspect_package(raw, *, pin, now):
    """Refuse missing, replaced, incomplete, wrong-scope or expired packages."""
    _require(isinstance(pin, PackagePin) and _scope(pin.scope)
             and type(pin.generation) is int and pin.generation > 0
             and _digest(pin.package_sha256) and _digest(pin.dag_sha256)
             and isinstance(pin.dag_commit, str) and re.fullmatch(r"[a-f0-9]{40}", pin.dag_commit),
             "independent-package-pin-required")
    _require(isinstance(now, datetime) and now.utcoffset() is not None
             and isinstance(pin.expires_at, datetime) and pin.expires_at.utcoffset() is not None
             and now < pin.expires_at, "pin-expired-or-clock-invalid")
    _require(isinstance(raw, bytes) and 0 < len(raw) <= LIMIT
             and _hash(raw) == pin.package_sha256, "package-incomplete-or-digest-mismatch")
    obj = json.loads(raw)
    _require(isinstance(obj, dict) and _canonical(obj) == raw and obj.keys() == {
        "schema", "activation", "generation", "scope", "issued_at", "expires_at",
        "external_context_sha256", "edges", "deployment", "source", "dag_source_utf8",
    }, "package-inventory")
    _require(obj["schema"] == "warehouse-dbt-offline-package-v1" and obj["activation"] == "BLOCKED"
             and type(obj["generation"]) is int and obj["generation"] == pin.generation
             and obj["scope"] == pin.scope, "package-generation-or-scope")
    _require(_instant(obj["issued_at"]) <= now < _instant(obj["expires_at"]), "package-expired-or-future")
    _require(obj["source"] == {"path": DAG_PATH, "commit": pin.dag_commit, "sha256": pin.dag_sha256}
             and isinstance(obj["dag_source_utf8"], str)
             and _hash(obj["dag_source_utf8"].encode("utf-8")) == pin.dag_sha256, "dag-inventory-mismatch")
    _require(isinstance(obj["edges"], dict) and obj["edges"].keys() == {"E071", "E072"},
             "missing-or-extra-package-edge")
    if pin.scope["environment"] == "prod":
        dep = obj["deployment"]
        _require(type(dep) is dict and set(dep) == {
            "image_repository", "kubernetes_connection_ref", "kubernetes_connection_sha256",
            "irsa_binding_sha256", "dbt_vars", "dbt_vars_sha256", "quality_evidence_sha256",
        }, "projection-inventory")
        _require(_digest(dep["quality_evidence_sha256"]), "quality-package-reference")
        projection_binding(pin.scope, pin.generation, dep["dbt_vars"], dep["dbt_vars_sha256"])
    del obj["dag_source_utf8"]
    return obj
