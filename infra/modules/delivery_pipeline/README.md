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
| `<prefix>-role-codebuild-deploy` (CodeBuild, this project only) | pull/verify listed repositories, VPC ENIs in listed subnets, `eks:DescribeCluster`, namespace-scoped EKS access policy, read the Artifactory token secret when `artifactory` is set | ECR push, IAM, cluster admin |
| `<prefix>-role-github-promote` (STG/PROD only, `promotion` set; exact GitHub environment subjects) | pull the listed lower-environment repositories, push this environment's repositories, start this CodeBuild project | build, delete images, EKS, IAM, State |
| `<prefix>-role-github-mirror` (pass 10, `mirror` set; exact `image-mirror-<env>` environment subjects) | push and read the mirror repositories of the image lock (the copied index plus its signature and attestation tags) | application repositories, delete images, CodeBuild, EKS, IAM, State |
| `<prefix>-role-github-release` (pass 10, `release_verify_subjects` set; exact `release-<env>` environment subjects) | read the application repositories (signature and attestation verification before a release lock change) | push, delete, CodeBuild, EKS, IAM, State; the lock change itself is a pull request |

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
| Promotion (pass 7) | null; STG sources `-dev-ecr-`, PROD sources `-stg-ecr-` only | Root Override | Build once, promote the same digest, signature and attestation; no rebuild in STG/PROD |
| Environment check (pass 7) | `TARGET_ENVIRONMENT`; an ECR `IMAGE_REF` must name `-<env>-ecr-` | Module Fixed | No cross-environment delivery |
| Artifactory (pass 7) | null; host, prefix, user, token secret ARN (CodeBuild `SECRETS_MANAGER` variable) | Root Override | Technology Selection OR with ECR; the token value is resolved by CodeBuild, never by Terraform |
| Helm rollback | `--atomic --wait --timeout 10m --history-max 10` | Module Fixed | Failed upgrade returns to the previous revision |
| Egress contract | output `egress_requirements`: endpoints ecr.api, ecr.dkr, s3 (gateway), logs, sts, eks, secretsmanager; domains rekor/fulcio/tuf-repo-cdn.sigstore.dev, github.com, objects/release-assets.githubusercontent.com, dl.k8s.io, cdn.dl.k8s.io (+ get.helm.sh in helm mode, + Artifactory host) | Module Fixed | Input to the Network Firewall domain allowlist and the network root's endpoint list |

DEV/STG/PROD: one module call per environment account; DEV `gitops` with the sample
namespace and no promotion; STG `gitops` with `promotion` from the DEV repositories and
the GitHub environment `promote-stg`; PROD `gitops` with `promotion` from the STG
repositories and `promote-prod` (both with required reviewers and a `main`-only branch
policy). Images are built and signed only in DEV.

Writers: in `gitops` mode the GitOps controller (Argo CD or Flux) is the only writer
of application objects and CodeBuild holds the namespace-scoped View policy, so the
two never write the same object. `helm` mode is for environments without a GitOps
controller; choose one mode per environment.

## Open

- Cosign version and checksum in `buildspec-deploy.yml` (`REQUIRED_VERSION_PIN`); the
  Kubernetes client (1.35.12, dl.k8s.io checksum) and Helm (3.22.1, the reviewed lock)
  are pinned since pass 7.
- The shared topic policy must allow `events.amazonaws.com` (O7 owner).
- The EKS cluster security group must admit the CodeBuild group on 443 if the cluster
  limits API sources.
- Not verified: OIDC claims at runtime, Sigstore reachability, EKS access behaviour.
- Promotion needs the source environment's repository policy to allow the promote
  role (cross-account pull); the application repositories themselves wait for the A6
  purpose registration (`registry` root `new_purposes`), so promotion is APPROVAL_BLOCKED
  until then.

Mock test (not run): `tests/delivery_pipeline_mock.tftest.hcl`.

## Scoped selection candidate (B09B)

A null application_registry preserves standalone legacy fixtures. Scoped amazon_ecr and jfrog_artifactory require explicit app_release_purposes (synthetic-app or dbt), exact repositories, private networking and GitOps. ECR promotion needs the independent lower account and exact source repositories. Artifactory excludes application ECR authorization, publishing, promotion and release verification roles. Its existing role exposes only github_codebuild_readback_role_arn for bounded build and log reads. Mirror and service artifacts remain independent.

Scoped roles cannot StartBuild. Caller checks cannot prevent buildspec, image or environment overrides. B11 owns override-safe invocation, authentication, effective permissions and outstanding pins. Private verification remains gated. Direct Helm is refused.

B12 fixtures should distinguish legacy pure plans from guarded execution, supply both promotion scopes and check both attestations, incompatible history and registry changes. Both release units need full scope even for dbt. Argo consumes the selected rendered tree. Suspended Flux additionally consumes the substitutions ConfigMap. B10 owns trusted receipt, generation and old-tree transitions. No writer or workflow activation is authorized.

The calling root retains the M2a null gate. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
