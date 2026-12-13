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
  workflow pushes with JFrog OIDC (pass 11: `github-actions/scripts/oidc.sh` exchanges
  the GitHub OIDC token at the JFrog access API; the integration and identity mapping are
  `infra/modules/jfrog_platform_oidc`, wired as `artifactory_oidc` in the DEV
  `artifactory` root), not a static token. In-cluster pulls use the refreshed pull
  secret (`kubernetes/platform-bootstrap/security/registry-pull-credentials.template.yaml`) and
  admission verifies Artifactory images with
  `kubernetes/platform-bootstrap/security/clusterimagepolicy-artifactory.template.yaml`. GitOps: Argo CD (EKS capability) or Flux; either one is the single writer.

Blockers before adoption:
- Pass 11 closed the workflow pins: third-party actions are replaced by
  `github-actions/scripts` (only `actions/checkout` remains, at the repository pin), and
  Cosign, Trivy, Checkov, Skopeo and the SonarQube scanner run from the digest-pinned
  official images in `tool-images.lock.json` (Checkov therefore needs no separate
  `requirements.lock`). Still open: the CodeBuild deploy buildspec downloads the Cosign
  binary (`REQUIRED_VERSION_PIN` / `REQUIRED_CHECKSUM_PIN` in
  `infra/modules/delivery_pipeline/buildspec-deploy.yml`); its release checksum file is
  on github.com/sigstore, outside the GitHub scope of the pass 11 session, so it is not
  filled (no checksum is invented).
- The ECR publish step needs real AWS (GitHub OIDC role, ECR repository), which is
  outside the current scope (MASTER_POLICY §15). The OIDC role is a candidate in
  `delivery_pipeline` (registry root `delivery = null` by default) and is not created.
- SonarQube needs an external server or SonarQube Cloud and a token secret.
- `apps/sample-api/Dockerfile` exists (pass 6) but its base image digests and the RDS CA
  checksum are placeholders; it has never been built.
- The existing S8 design (`docs/step3/pr-s/S8/m2a-contract.json`) stays the binding
  supply-chain contract; these files are inputs to it, not a replacement.

Pass 8 additions (unverified):
- Environment release locks: `kubernetes/apps/sample-api/releases/<env>.json`, written
  only by `promotion/release_lock.py record` in a release-writer pull request
  (deferred CI change, `docs/preimplementation/ci-change-candidates.md` section 8).
  STG must hold a DEV release digest and PROD a STG release digest; tags, foreign
  repositories and skipped stages are refused (`promotion/test_release_lock.py`, not
  run).
- Artifactory promotion: `promote.py` accepts
  `<host>/<project>-<env>-docker-local/<purpose>@sha256:...` and promotes on the same
  host; the deploy buildspec refuses an Artifactory image outside the local repository
  of the target environment.
- GitOps rendering: Flux applies the generated substitutions ConfigMap
  (`${project}-app-release` Kustomization) before the application; Argo CD reads the
  tree pre-rendered by `release_lock.py render`.
- Notifications: Flux `Provider`/`Alert` and Argo CD notifications to the in-cluster
  Alertmanager (`kubernetes/gitops/{flux,argocd}/notifications.template.yaml`), beside
  the CodeBuild build-state rule.

Delivery chain (STG/PROD), pass 8 status:

| # | Step | Implementation | Status |
| --- | --- | --- | --- |
| 1 | App source | `apps/sample-api` (Java 21) | IMPLEMENTED_CANDIDATE |
| 2 | Build | workflow `build-scan-sign` (Maven in the pinned build image) | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (base image digests) |
| 3 | Image | multi-stage Dockerfile, non-root runtime | IMPLEMENTED_CANDIDATE |
| 4 | ECR / Artifactory storage | registry root (ECR, IMMUTABLE) / `artifactory_repositories` | IMPLEMENTED_CANDIDATE / IMPLEMENTED_EXTERNAL_INPUT_REQUIRED |
| 5 | Signing | keyless Cosign sign + CycloneDX attestation | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (Cosign version and action SHA) |
| 6 | Digest pinning | push by digest; every downstream input is `@sha256:` | IMPLEMENTED_CANDIDATE |
| 7 | DEV image lock | `releases/dev.json` (`record --environment dev`) | IMPLEMENTED_CANDIDATE (no digest yet) |
| 8 | DEV -> STG promotion | `promote.py` + workflow `promote` job, `promote-stg` environment | IMPLEMENTED_CANDIDATE |
| 9 | STG image lock | `releases/stg.json` | IMPLEMENTED_CANDIDATE |
| 10 | STG -> PROD promotion | same, `promote-prod` | IMPLEMENTED_CANDIDATE |
| 11 | PROD image lock | `releases/prod.json` | IMPLEMENTED_CANDIDATE |
| 12 | Environment-aware rendering | `kubernetes/tools` `--image-lock` (platform images), `release_lock.py substitutions/render` (application) | IMPLEMENTED_CANDIDATE |
| 13 | Signature verification | promote (before/after copy) and CodeBuild deploy (`cosign verify`) | IMPLEMENTED_CANDIDATE |
| 14 | Private CodeBuild | `delivery_pipeline` (VPC, namespace-scoped access entry) | IMPLEMENTED_CANDIDATE |
| 15 | GitOps reconciliation | Flux Kustomizations / Argo CD Application (manual sync) | IMPLEMENTED_CANDIDATE |
| 16 | Kubernetes deployment | overlays; CodeBuild gitops mode proves the rollout read-only | IMPLEMENTED_CANDIDATE |
| 17 | Notification | CodeBuild build-state rule, Flux/Argo notifications, Alertmanager SNS receiver | IMPLEMENTED_CANDIDATE |
| 18 | Rollback / recovery | revert the lock commit; Helm `--atomic` / history 10; backup-recovery.md R10-R11 | IMPLEMENTED_CANDIDATE |
| 19 | Audit evidence | below | IMPLEMENTED_CANDIDATE |

Audit evidence per release: the lock commit and its pull request review (who approved
which digest), GitHub environment approvals (`image-publish`, `promote-stg`,
`promote-prod`), the workflow run and its promotion plan JSON, Rekor entries of the
signature and attestation, CloudTrail sessions of the publish and promote roles, ECR
image push events, the CodeBuild build and its logs (30/90/365 days), and the GitOps
controller events. None of these is permanent evidence by itself (GitHub retention);
the lock history in Git is the durable index.
