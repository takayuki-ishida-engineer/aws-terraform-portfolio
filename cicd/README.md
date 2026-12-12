# CI/CD candidates (pre-implementation, local branch)

Inactive candidates for the Technology Selection supply-chain items. Nothing here is
under `.github/workflows`, so nothing runs. Adoption is a CI change: high-risk, Full
CI required, independent review and an Owner decision (AGENTS.md CI execution policy).

| File | Selection | Notes |
| --- | --- | --- |
| `github-actions/image-supply-chain.workflow-candidate.yml` | GitHub Actions OIDC (CONTEXT), Cosign (CONTEXT), Trivy (AND), SonarQube (AND), Checkov (CONTEXT) | `workflow_dispatch` only, `contents: read`, `id-token: write` only in the publish job |
| `trivy/trivy.yaml` | Trivy | HIGH/CRITICAL fail, vuln + secret + misconfig scanners |
| `checkov/config.yaml` | Checkov | Terraform, Kubernetes and Helm frameworks, no soft-fail |
| `sonarqube/sonar-project.properties` | SonarQube | quality gate wait on |

Pass 6 additions (unverified):
- The build context is `apps/sample-api` (Java 21 application implementing the
  `kubernetes/apps/sample-api` contract); base image digests and the RDS CA checksum
  come from the repository variables `APP_BUILD_IMAGE`, `APP_RUNTIME_IMAGE` and
  `RDS_CA_BUNDLE_SHA256`.
- The optional `deploy` job (input `deploy`, default `false`, GitHub environment
  `image-deploy`) starts the private CodeBuild project of
  [`delivery_pipeline`](../infra/modules/delivery_pipeline/README.md) with the pushed
  digest. Its OIDC trust must list both exact subjects
  `repo:<owner>/<repo>:environment:image-publish` and
  `repo:<owner>/<repo>:environment:image-deploy`; the registry root output
  `delivery.github_publish_role_arn` is the variable `ECR_PUBLISH_ROLE_ARN`, and
  `delivery.deploy_project_name` is `DEPLOY_PROJECT_NAME`.
- Required GitHub settings (Owner, outside this repository): environments
  `image-publish` and `image-deploy` with required reviewers and a `main`-only
  deployment branch policy.

Pass 7 additions (unverified):
- Promotion: `promotion/promote.py` (tests `promotion/test_promote.py`, not run) and the
  workflow `promote` job. DEV builds and signs once; STG and PROD receive the same digest
  with its signature and SBOM attestation (`cosign copy`), verified before and after the
  copy. Order DEV -> STG -> PROD only; other projects, purposes, tags and skipped stages
  are refused. The promote role is `delivery.github_promote_role_arn` of the target
  environment (`ECR_PROMOTE_ROLE_ARN`); `PROMOTE_SOURCE_REGISTRY` and
  `SIGNATURE_IDENTITY` are repository variables of the `promote-stg` / `promote-prod`
  environments.
- Rollback:
  - `gitops` mode (default): revert the Git commit that changed the image digest; the
    controller reconciles to the previous digest, which is still signed and still in
    the repository (ECR lifecycle keeps the last tagged images).
  - `helm` mode: `--atomic` rolls back automatically when the upgrade fails; a later
    manual rollback runs as a new CodeBuild build with the previous digest, never from
    a workstation.
  - Database schema changes are not part of this pipeline.
- Audit: GitHub environment approvals, the CodeBuild build history and logs (30/90/365
  days), the EventBridge build-state notifications, CloudTrail for the OIDC role
  sessions and Rekor entries for every signature.
- Registry choice: ECR is the default; with Artifactory the deploy project reads the
  signatures with the token from Secrets Manager (`delivery.artifactory`) and the
  workflow pushes with JFrog OIDC (vendor action, `REQUIRED_SHA_PIN`), not a static
  token. GitOps: Argo CD (EKS capability) or Flux; either one is the single writer.

Blockers before adoption:
- `REQUIRED_SHA_PIN` (third-party actions) and `REQUIRED_VERSION_PIN` (Trivy, Checkov,
  Cosign) must be filled from official releases with checksums;
  `cicd/checkov/requirements.lock` (hash-locked) does not exist yet.
- The ECR publish step needs real AWS (GitHub OIDC role, ECR repository), which is
  outside the current scope (MASTER_POLICY §15). The OIDC role is a candidate in
  `delivery_pipeline` (registry root `delivery = null` by default) and is not created.
- SonarQube needs an external server or SonarQube Cloud and a token secret.
- `apps/sample-api/Dockerfile` exists (pass 6) but its base image digests and the RDS CA
  checksum are placeholders; it has never been built.
- The existing S8 design (`docs/step3/pr-s/S8/m2a-contract.json`) stays the binding
  supply-chain contract; these files are inputs to it, not a replacement.
