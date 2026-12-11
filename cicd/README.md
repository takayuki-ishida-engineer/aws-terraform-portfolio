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

Blockers before adoption:
- `REQUIRED_SHA_PIN` (third-party actions) and `REQUIRED_VERSION_PIN` (Trivy, Checkov,
  Cosign) must be filled from official releases with checksums;
  `cicd/checkov/requirements.lock` (hash-locked) does not exist yet.
- The ECR publish step needs real AWS (GitHub OIDC role, ECR repository), which is
  outside the current scope (MASTER_POLICY §15). The OIDC role is not created here.
- SonarQube needs an external server or SonarQube Cloud and a token secret.
- No application `Dockerfile` exists in the repository.
- The existing S8 design (`docs/step3/pr-s/S8/m2a-contract.json`) stays the binding
  supply-chain contract; these files are inputs to it, not a replacement.
