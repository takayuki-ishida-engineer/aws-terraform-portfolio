# delivery_pipeline (pre-implementation asset)

Delivery path of `docs/architecture-v2.md` ("Delivery, operations and shared
notifications") and the foundation design identity row "CI/CD OIDC / delivery owner":
GitHub Actions OIDC publish role, private CodeBuild verify/deploy project with a
namespace-scoped EKS access entry, and build state notifications. Called by the
registry root (input `delivery`, null by default). Matches the workflow candidate
`cicd/github-actions/image-supply-chain.workflow-candidate.yml` (environment
`image-publish`, keyless Cosign).

**Status:** local-branch asset, unverified.

## Split of duties

| Identity | May | May not |
| --- | --- | --- |
| `<prefix>-role-github-publish` (GitHub OIDC, exact subjects) | push to the listed ECR repositories, start this CodeBuild project, read its logs | EKS, IAM, State, other projects |
| `<prefix>-role-codebuild-deploy` (CodeBuild, this project only) | pull/verify listed repositories, VPC ENIs in listed subnets, `eks:DescribeCluster`, namespace-scoped EKS access policy | ECR push, IAM, cluster admin |

## Values and reasons

| Setting | Value | Category | Reason |
| --- | --- | --- | --- |
| OIDC subjects | exact `repo:<owner>/<repo>:environment:image-publish` | Root Override | Wildcards are refused: forks, branches and other environments cannot assume the role (GitHub OIDC hardening guide) |
| OIDC provider | created unless `existing_provider_arn` | Module Default | One provider per account and URL |
| Thumbprint | none | Module Fixed | IAM trusts its root CA store for GitHub (IAM user guide) |
| CodeBuild image | `aws/codebuild/amazonlinux-x86_64-standard:5.0` | Module Default | CodeBuild-managed AL2023 image, patched by AWS |
| Compute | `BUILD_GENERAL1_SMALL`, privileged off | Module Default / Fixed | Verify and deploy only; no Docker daemon in CodeBuild |
| Timeouts | build 20 min, queue 60 min, `concurrent_build_limit` 1 | Module Default / Fixed | Serialized deploys per environment |
| Network | private subnets, HTTPS egress to VPC CIDR and S3 prefix list; internet 443 only by opt-in | Root Override | Endpoints first; Sigstore needs the NAT path or a mirrored trust root |
| EKS access | `AmazonEKSViewPolicy` (gitops) or `AmazonEKSEditPolicy` (helm), namespace scope | Module Fixed by mode | No cluster admin, no aws-auth |
| Signature | keyless Cosign, identity = signing workflow, issuer GitHub | Root Override | Same identity that S8 policy-controller enforces at admission |
| Notifications | EventBridge rule on build state → shared SNS topic | Module Fixed | Correlated deploy success/failure events |
| Log retention | 30 days | Module Default | STG/PROD 90 |

DEV/STG/PROD: one module call per environment account; DEV `gitops` with the sample
namespace, STG/PROD `gitops` with protected GitHub environments `image-publish-stg`
and `image-publish-prod` (required reviewers).

## Open

- Tool versions and checksums in `buildspec-deploy.yml` (`REQUIRED_VERSION_PIN`).
- The shared topic policy must allow `events.amazonaws.com` (O7 owner).
- The EKS cluster security group must admit the CodeBuild group on 443 if the cluster
  limits API sources.
- Not verified: OIDC claims at runtime, Sigstore reachability, EKS access behaviour.

Mock test (not run): `tests/delivery_pipeline_mock.tftest.hcl`.
