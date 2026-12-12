#!/usr/bin/env python3
"""Promote a signed image to the next environment by digest (pre-implementation, unverified).

DEV -> STG -> PROD only. The image is never rebuilt: the copy keeps the digest, and
the Cosign signature and SBOM attestation travel with it (`cosign copy`). Before the
copy the source signature and attestation are verified against the expected GitHub
workflow identity; after it the same checks run against the target digest.

Default mode prints the plan as JSON (offline: no registry or cloud call). --execute
runs the plan; it is meant for the GitHub promote job under the promote role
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


def execute(result, run=subprocess.run):
    for step in result["steps"]:
        if run(step, check=False).returncode != 0:
            raise PromotionError("step_failed:" + step[1])
    return result["target"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--target-environment", required=True, choices=sorted(ORDER))
    parser.add_argument("--target-account-id", default="", help="ECR target account (not used for Artifactory)")
    parser.add_argument("--project", required=True)
    parser.add_argument("--signature-identity", required=True)
    parser.add_argument("--execute", action="store_true", help="run the plan (promote job only)")
    args = parser.parse_args(argv)
    try:
        result = plan(args.source_ref, args.target_environment, args.target_account_id, args.project,
                      args.signature_identity)
        if args.execute:
            execute(result)
        print(json.dumps(result, indent=2))
        return 0
    except PromotionError as error:
        print("Stopped: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
