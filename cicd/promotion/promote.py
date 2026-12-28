#!/usr/bin/env python3
"""Promote a signed image to the next environment by digest (pre-implementation, unverified).

DEV -> STG -> PROD only. The image is never rebuilt: the copy keeps the digest, and
the Cosign signature and SBOM attestation travel with it (`cosign copy`). Before the
copy the source signature and attestation are verified against the expected GitHub
workflow identity; after it the same checks run against the target digest.

Default mode prints the plan as JSON (offline: no registry or cloud call). --execute
requires future trusted handoffs; it is meant for the GitHub promote job under the promote role
(infra/modules/delivery_pipeline promotion.tf) and is outside the current scope
(no real AWS). Refusals: wrong order, other project, other purpose, other region,
same environment, a tag instead of a digest, or a target account that does not
match the target environment's registry.

Pass 8: Artifactory (Technology Selection artifact_registry = artifactory) is the
alternative registry. Its per-environment local Docker repositories are
<project>-<env>-docker-local (infra/modules/artifactory_repositories), so a reference
is <host>/<project>-<env>-docker-local/<purpose>@sha256:<digest>. The same verify,
copy and verify steps run against it (cosign copy works for any OCI registry); the
target stays on the source host and registry type.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import selection_contract as sc

ORDER = {"stg": "dev", "prod": "stg"}
REF = re.compile(
    r"^(?P<account>[0-9]{12})\.dkr\.ecr\.(?P<region>[a-z]{2}(-[a-z]+)+-[0-9])\.amazonaws\.com/"
    r"(?P<project>[a-z]([a-z0-9-]{0,8}[a-z0-9])?)-(?P<environment>dev|stg|prod)-ecr-(?P<purpose>[a-z0-9][a-z0-9._-]*)"
    r"@(?P<digest>sha256:[0-9a-f]{64})$")
ARTIFACTORY_REF = re.compile(
    r"^(?P<host>[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+)/"
    r"(?P<project>[a-z]([a-z0-9-]{0,8}[a-z0-9])?)-(?P<environment>dev|stg|prod)-docker-local/(?P<purpose>[a-z0-9][a-z0-9._-]*)"
    r"@(?P<digest>sha256:[0-9a-f]{64})$")
IDENTITY = re.compile(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml@refs/(heads|tags)/[A-Za-z0-9_./-]+$")


class PromotionError(ValueError):
    pass


def plan(source_ref, target_environment, target_account, project, signature_identity,
         issuer="https://token.actions.githubusercontent.com"):
    if ARTIFACTORY_REF.fullmatch(source_ref or ""):
        return plan_artifactory(source_ref, target_environment, project, signature_identity, issuer)
    m = REF.fullmatch(source_ref or "")
    if not m:
        raise PromotionError("source_not_digest_pinned_environment_reference")
    if target_environment not in ORDER:
        raise PromotionError("target_environment_must_be_stg_or_prod")
    if m["environment"] != ORDER[target_environment]:
        raise PromotionError("promotion_order:" + m["environment"] + "->" + target_environment)
    if m["project"] != project:
        raise PromotionError("project_mismatch")
    if not re.fullmatch(r"[0-9]{12}", target_account or ""):
        raise PromotionError("target_account")
    if not IDENTITY.fullmatch(signature_identity or "") or issuer != "https://token.actions.githubusercontent.com":
        raise PromotionError("signature_identity")
    repository = f"{project}-{target_environment}-ecr-{m['purpose']}"
    registry = f"{target_account}.dkr.ecr.{m['region']}.amazonaws.com"
    target_ref = f"{registry}/{repository}@{m['digest']}"
    verify = ["--certificate-identity", signature_identity, "--certificate-oidc-issuer", issuer]
    steps = [
        ["cosign", "verify", *verify, source_ref],
        ["cosign", "verify-attestation", "--type", "cyclonedx", *verify, source_ref],
        # Copies the image index, its signatures and attestations; refuses to overwrite a
        # different image under the same digest because the digest is content.
        ["cosign", "copy", source_ref, f"{registry}/{repository}"],
        ["cosign", "verify", *verify, target_ref],
        ["cosign", "verify-attestation", "--type", "cyclonedx", *verify, target_ref],
    ]
    return {"source": source_ref, "source_environment": m["environment"], "target": target_ref,
            "target_environment": target_environment, "digest": m["digest"], "purpose": m["purpose"],
            "registry": "ecr", "steps": steps}


def _verify_steps(ref, signature_identity, issuer):
    verify = ["--certificate-identity", signature_identity, "--certificate-oidc-issuer", issuer]
    return [["cosign", "verify", *verify, ref],
            ["cosign", "verify-attestation", "--type", "cyclonedx", *verify, ref]]


def plan_artifactory(source_ref, target_environment, project, signature_identity,
                     issuer="https://token.actions.githubusercontent.com"):
    """Same promotion rules for Artifactory references (same host, next environment)."""
    m = ARTIFACTORY_REF.fullmatch(source_ref or "")
    if not m:
        raise PromotionError("source_not_digest_pinned_environment_reference")
    if target_environment not in ORDER:
        raise PromotionError("target_environment_must_be_stg_or_prod")
    if m["environment"] != ORDER[target_environment]:
        raise PromotionError("promotion_order:" + m["environment"] + "->" + target_environment)
    if m["project"] != project:
        raise PromotionError("project_mismatch")
    if not IDENTITY.fullmatch(signature_identity or "") or issuer != "https://token.actions.githubusercontent.com":
        raise PromotionError("signature_identity")
    repository = "{}/{}-{}-docker-local/{}".format(m["host"], project, target_environment, m["purpose"])
    target_ref = repository + "@" + m["digest"]
    steps = [*_verify_steps(source_ref, signature_identity, issuer),
             ["cosign", "copy", source_ref, repository],
             *_verify_steps(target_ref, signature_identity, issuer)]
    return {"source": source_ref, "source_environment": m["environment"], "target": target_ref,
            "target_environment": target_environment, "digest": m["digest"], "purpose": m["purpose"],
            "registry": "artifactory", "steps": steps}


def plan_scoped(source_ref, *, source_reference, source_scope, target_reference, target_scope,
                purpose, signature_identity, artifactory_host=None):
    source = sc.project_selection(source_reference, expected_scope=source_scope)
    target = sc.project_selection(target_reference, expected_scope=target_scope)
    sc.check(source["registry"] == target["registry"] and source_scope["project"] == target_scope["project"]
             and ORDER.get(target_scope["environment"]) == source_scope["environment"], "PROMOTION_SCOPE")
    sc.assert_application_reference(source_ref, reference=source_reference, expected_scope=source_scope,
                                    purpose=purpose, artifactory_host=artifactory_host)
    result = plan(source_ref, target_scope["environment"], target_scope["account_id"],
                  target_scope["project"], signature_identity)
    repo = sc.application_repository(reference=target_reference, expected_scope=target_scope,
                                     purpose=purpose, artifactory_host=artifactory_host)
    sc.check(result["target"] == repo + "@" + result["digest"], "TARGET_MISMATCH")
    sc.assert_application_reference(result["target"], reference=target_reference, expected_scope=target_scope,
                                    purpose=purpose, artifactory_host=artifactory_host)
    steps = []
    for step in result["steps"]:
        steps.append(step)
        if step[1] == "verify-attestation":
            steps.append([*step[:3], "vuln", *step[4:]])
    return dict(result, status="BLOCKED", activation_permitted=False, steps=steps,
                blockers=sorted(set(source["blockers"] + target["blockers"] + ["B11_REGISTRY_AUTH_PENDING"])))


def _requests(source_ref, context, source_observation, target_observation, now,
              source_documents, target_documents):
    result = plan_scoped(source_ref, **context)
    purpose = result["purpose"]
    app, = [name for name, row in sc.applications().items() if row["image_purpose"] == purpose]
    src, dst = context["source_scope"], context["target_scope"]
    sc.check(all(src[key] == dst[key] for key in ("project", "region", "partition")), "PROMOTION_SCOPE")
    shared = dict(source_scope=src, target_scope=dst, source_ref=result["source"], target_ref=result["target"],
                  artifact_digest=result["digest"], signature_identity=context["signature_identity"],
                  issuer="https://token.actions.githubusercontent.com", plan_sha256=sc.digest(result["steps"]))
    if source_documents is not None and target_documents is not None:
        sc.check(set(source_documents).isdisjoint(target_documents), "PROMOTION_EVIDENCE_REUSE")
    def operation_refs(obs):
        refs = [obs["operation_approval_ref"], *obs["operation_evidence_refs"]]
        for key in ("security_observation", "artifact_observation"):
            if key in obs:
                refs.extend([obs[key]["approval_ref"], *obs[key]["evidence_refs"]])
        return set(refs)

    if source_observation is not None and target_observation is not None:
        sc.check(operation_refs(source_observation).isdisjoint(operation_refs(target_observation)),
                 "PROMOTION_EVIDENCE_REUSE")
    requests = []
    for side, observation in (("source", source_observation), ("target", target_observation)):
        reference, scope = context[side + "_reference"], context[side + "_scope"]
        common = sc.common_inputs(reference, scope, purpose, context.get("artifactory_host"))
        requests.append(dict(reference=reference, expected_scope=scope, operation="promotion-" + side,
                             app=app, purpose=purpose, operation_inputs={**common, **shared},
                             observation=observation, now=now,
                             evidence_documents=source_documents if side == "source" else target_documents))
    return result, requests


def inspect_promotion(source_ref, *, source_observation=None, target_observation=None, now=None,
                      source_documents=None, target_documents=None, **context):
    """Compare each role independently without returning the commands or granting execution."""
    try:
        _, requests = _requests(source_ref, context, source_observation, target_observation, now,
                                source_documents, target_documents)
        if [r["operation"] for r in requests] != ["promotion-source", "promotion-target"]:
            raise ValueError
    except Exception:
        return dict(status="BLOCKED", activation_permitted=False, blockers=[])
    comparisons, blockers = [], set()
    for request in requests:
        try:
            row = sc.inspect_operation(**request)
            obs = request["observation"]
            expected_fields = set(("status activation_permitted comparison_kind dependency_status "
                                   "dependency_bundle_sha256 operation app purpose consumer_commit consumer_tree "
                                   "profile_binding_sha256 profile_sha256 selection_payload_sha256 edges blockers").split())
            if type(row) is not dict or set(row) != expected_fields:
                continue
            subject = json.loads(obs["context_bytes"].decode("utf-8"), object_pairs_hook=sc._unique,
                                 parse_constant=sc._invalid_number, parse_float=sc._invalid_number)["approvals"][obs["operation_approval_ref"]]["subject"]
            if not (subject["kind"] == row["comparison_kind"]
                    and subject["scope"] == request["expected_scope"]
                    and subject["inputs_sha256"] == sc.digest(request["operation_inputs"])
                    and all(row[k] == subject[k] for k in ("profile_sha256", "profile_binding_sha256",
                            "selection_payload_sha256", "dependency_bundle_sha256", "edges"))
                    and row["selection_payload_sha256"] == sc.digest(request["reference"])):
                continue
            if not (row["status"] == "SELECTION_BOUND_OFFLINE" and row["activation_permitted"] is False
                    and row["comparison_kind"] == "selection-operation-offline-v4"
                    and row["dependency_status"] == "BUNDLE_BOUND_OFFLINE"
                    and re.fullmatch("[0-9a-f]{64}", row["dependency_bundle_sha256"])
                    and all(row[k] == request[k] for k in ("operation", "app", "purpose"))
                    and all(row[k] == obs[k] for k in ("consumer_commit", "consumer_tree"))
                    and all(re.fullmatch("[0-9a-f]{64}", row[k]) for k in
                            ("profile_binding_sha256", "profile_sha256", "selection_payload_sha256"))
                    and row["edges"] and type(row["blockers"]) is list and row["blockers"]
                    and all(type(v) is str and re.fullmatch("[A-Z][A-Z0-9_]{0,127}", v)
                            for v in row["blockers"])
                    and row["blockers"] == sorted(set(row["blockers"]))
                    and {"Q3_ACTIVATION_PENDING", "B10_OPERATION_AUTHORIZATION_PENDING",
                         "B11_REGISTRY_AUTH_PENDING"} <= set(row["blockers"])):
                continue
            blockers.update(row["blockers"])
            comparisons.append(row)
        except Exception:
            continue
    if len(comparisons) != 2:
        return dict(status="BLOCKED", activation_permitted=False, blockers=sorted(blockers))
    return dict(status="SELECTION_BOUND_OFFLINE", activation_permitted=False, blockers=sorted(blockers),
                source=comparisons[0], target=comparisons[1])



def execute(source_ref, run=subprocess.run, *, source_observation=None, target_observation=None, now=None,
                      source_documents=None, target_documents=None, **context):
    result, requests = _requests(source_ref, context, source_observation, target_observation, now,
              source_documents, target_documents)
    denied = []
    for request in requests:
        try:
            sc.require_trusted_selection(**request)
        except ValueError as error:
            denied.append(error)
    if denied:
        raise denied[0]
    sc.check(result["activation_permitted"], "PROMOTION_BLOCKED")
    for step in result["steps"]:
        if run(step, check=False).returncode != 0:
            raise PromotionError("step_failed:" + step[1])
    return result


def main(argv=None):
    parser = sc.Parser(allow_abbrev=False)
    for side in ("source", "target"):
        sc.add_inputs(parser, side)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--purpose", required=True)
    parser.add_argument("--artifactory-host")
    parser.add_argument("--signature-identity", required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    try:
        context = dict(purpose=args.purpose, signature_identity=args.signature_identity,
                       artifactory_host=args.artifactory_host)
        for side in ("source", "target"):
            context[side + "_reference"], context[side + "_scope"] = sc.inputs(args, side)
        result = (execute if args.execute else plan_scoped)(args.source_ref, **context)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, OSError):
        print("PROMOTION_REFUSED", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
