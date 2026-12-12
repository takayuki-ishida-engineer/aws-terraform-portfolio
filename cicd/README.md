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
