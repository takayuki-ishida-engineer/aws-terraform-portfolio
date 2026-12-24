# AWS Terraform and Kubernetes Portfolio

## Project Overview

An AWS cloud and platform engineering portfolio focused on reusable Terraform,
private AWS networking, security-by-design, Kubernetes configuration and
credential-free CI. It demonstrates infrastructure architecture, explicit
ownership boundaries, defensive input validation, and automated regression checks.

The integrated source baseline is [PR #128](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/128),
merged as [`87b4a6c`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/87b4a6c2a986ebcf27c221e5df2390d2b4e0aba1)
on 2026-12-04, with successful FULL-mode PR Safety CI on the same tested tree.
The repository contains **20 DEV Roots, 50 module directories, 27 designed
functional units and 7 GitHub Actions workflows**. These counts describe the
source and design inventory, not the number of deployable services.

### Implementation scope

| Scope | Roots | Evidence boundary |
| --- | --- | --- |
| Core source (7) | `tfstate`, `network`, `platform`, `api`, `serverless-api`, `registry`, `developer-access` | Existing infrastructure source and offline verification; some capabilities remain partial. |
| Closed Draft (13) | `kms`, `access`, `security-baseline`, `network-protection`, `edge`, `database`, `observability`, `ops-automation`, `backup`, `data-streaming`, `data-warehouse`, `platform-addons`, `ec2-service` | Typed contracts, disabled root configurations, scoped synthetic fixtures and refusal checks. Some resource paths require further source changes before activation. |

This is a production-oriented reference architecture, **not a production-ready
or live-tested AWS platform**. No real AWS/EKS deployment has been performed for
this baseline. The limited release scope preserves the wider target design
without claiming complete implementation of all designed functions. Final
limited-release acceptance is a separate Owner decision after documentation
reconciliation and protected merge.

[Historical release scope and inventory](docs/mvp-release-scope.md) ·
[Verification evidence](docs/mvp-release-evidence.md) ·
[Architecture v2](docs/architecture-v2.md)

## Architecture

The three scenarios illustrate separate design and verification boundaries.
Solid arrows show relationships declared in source. Dashed arrows identify
partial implementation or future design. A line does not represent measured
network traffic.

```mermaid
flowchart TB
    subgraph Foundation["AWS Foundation · Terraform source"]
        VPC["VPC and private subnets"] --> EKS["Private EKS and managed nodes"]
        VPC --> NLB["Internal Network Load Balancer"]
        IAM["Scoped IAM"] --> EKS
        State["State bootstrap"]
        Registry["Private ECR registry"]
        Access["DEV developer access"]
    end
    subgraph APIs["API and Serverless · two independent Roots"]
        Cognito["Cognito User Pool"] --> REST["Regional REST core and authorizer"]
        REST -.-> Integration["Partial REST methods and private integration"]
        HTTP["HTTP API with IAM authorization"] --> Lambda["Lambda"]
        HTTP --> Logs["CloudWatch Logs"]
        Lambda --> Logs
    end
    subgraph Operations["Kubernetes and Operations · offline"]
        Helm["Pinned Helm and Istio configuration"] --> Render["Offline render and validation"]
        Policy["RBAC and NetworkPolicy declarations"] --> Render
        Render --> Plan["Offline plan and stage checks"]
        Plan --> Fake["Fake-only operation and receipt tests"]
        Runbook["DEV runbook"]
    end
    Roadmap["Closed Draft: RDS / Aurora design and fixtures"]

    classDef source fill:#e8f5e9,stroke:#2e6b3f,color:#18251b
    classDef partial fill:#fff1cc,stroke:#9a6000,color:#302000
    classDef design fill:#edf1f7,stroke:#52647b,stroke-dasharray:5 3,color:#202b3a
    class VPC,EKS,NLB,IAM,State,Registry,Access,Cognito,HTTP,Lambda,Logs,Helm,Render,Plan,Fake,Runbook source
    class REST,Policy partial
    class Integration,Roadmap design
```

**Green** indicates source implemented for the shown scope. **Amber** indicates
a partial capability. The REST Root has a core and authorizer, and Kubernetes
policies have declarations and offline checks. **Dashed grey** indicates design
or future work. There is no deployed end-to-end path between these scenarios.
[Ownership and verification boundaries](docs/mvp-release-scope.md#scenario-boundaries)

## Technical Stack

| Layer | In this repository |
| --- | --- |
| Infrastructure | Terraform 1.17.0 workflow pin, AWS Provider 6.72.0 DEV locks, VPC, EKS, IAM, API Gateway, Cognito, Lambda, S3, ECR and CloudWatch Logs |
| Kubernetes | Helm and Istio, AWS Load Balancer Controller, TargetGroupBinding, RBAC and NetworkPolicy. Versions and hashes are in the [dependency lock](kubernetes/dependencies.lock.json) |
| Verification | Terraform Native mock plans, Python validators, render and schema checks, negative and mutation cases, and credential-free GitHub Actions |

## Engineering Highlights

- **AI-assisted infrastructure changes.** A Python guard stopped a legitimate
  evidence update. [See how the rule was narrowed](docs/AI_Assisted_Platform_Engineering.md)
  while preserving human approval, regression checks and the original run records.
- **Reusable infrastructure with explicit owners.** DEV Roots own provider,
  account and State configuration. Child Modules own resource behavior and
  validation. Terraform owns static load-balancer resources. The controller
  design owns dynamic target registration.
- **Security contracts in source.** Private endpoints and scoped IAM constrain
  access. Terraform manages Secrets Manager metadata. Secret values stay
  outside Terraform. Runtime source declares default-deny policies, restricted
  admission and separate Gateway and service-mesh TLS controls.
- **Operational checks with traceable evidence.** Offline plan, status, and
  Fake-only apply and destroy tests exercise preconditions, failure paths and
  receipts. The [runbook](docs/dev-runbook.md) distinguishes offline operations
  from future operator procedures that require separate approval.

## Repository Structure

| Path | Contents |
| --- | --- |
| [`infra/modules/`](infra/modules/) | Core and Closed Draft Terraform child modules |
| [`infra/services/dev/ca-central-1/`](infra/services/dev/ca-central-1/) | Seven Core and thirteen Closed Draft DEV Roots |
| [`kubernetes/`](kubernetes/) | Runtime configuration, dependency locks and render tests |
| [`dashboards/`](dashboards/) | Reviewed-source Grafana dashboard candidates |
| [`data/dags/`](data/dags/) | A3 DAG source and offline deployment package checks |
| [`scripts/`](scripts/) and [`tests/`](tests/) | Offline validators, operational tooling, CI policy and expected test counts |
| [`.github/workflows/`](.github/workflows/) | PR Safety CI, Terraform offline CI, integration workflows and three Emulator workflows |
| [`docs/`](docs/) | Architecture, verification records, runbooks and remaining decisions |

## Selected offline checks

- Render the C3 AppProject and manual-sync Application with
  `python3 scripts/platform-bootstrap/render_workloads.py --help`. The renderer
  requires an exact Git Commit, repository, source path, cluster and namespace.
- Run the A3 DAG and package tests with
  `PYTHONPATH=data/dags:scripts/ci python3 -m unittest test_warehouse_dbt`.
  The package builder uses the existing interface binder. Discovery requires
  a separately supplied scope and active generation pin. The MWAA DAG bucket
  is supplied by its external owner. The offline handoff binds the publication
  plan, exact versioned objects, IAM roles and bucket protections. The owner
  merges the policy statements through its existing state. The receipt
  includes the applied policy, approval reference and validity window,
  bucket protections, the full DAG-prefix listing, and the startup and
  requirements objects. Each object includes its version ID and SHA-256.
  Supply the receipt as
  `external_owner_receipt_json` and its separately reviewed digest as
  `approved_external_owner_receipt_sha256`. The handoff currently requires
  versioning, AES256, BucketOwnerEnforced, public access blocks and TLS.
  AWS delivery, MWAA and EKS execution remain unverified. Stage 4 is blocked.

## Verification Results

The integrated source baseline has 162 registered fragments and 283 unique
registered verification IDs (27 catalog contracts and 256 individual test IDs),
bound to 85 pinned test sources (23 Python files and 62 Terraform fixtures).
These inventory counts are not a count of real AWS tests or independently
verified Witness requirements. See the [registered inventory](scripts/ci/main_fu_draft_inventory.json).

| Evidence | Verified scope |
| --- | --- |
| [PR Safety CI 47427685490](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/47427685490) | SUCCESS, attempt 1, FULL mode; tested tree `107729a67799aba5440c30c6dfe13ed71ba8af34` matches the integrated source tree. |
| [AWS Emulator offline contracts 47427685487](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/47427685487) | SUCCESS; offline contracts on the integrated candidate. |
| [Post-merge Emulator rehearsal 47434977967](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/47434977967) | SUCCESS; push on `87b4a6c`, limited Emulator scope only. |
| [Post-merge offline contracts 47434978022](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/47434978022) | SUCCESS; push on `87b4a6c`, offline contracts only. |
| [Terraform offline CI, run 43347607972](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/43347607972), attempt 1, [`be79be6`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/be79be6a64a6ef2e78f76e920afb335c59bbd49d) | Historical success: 781 Terraform Native tests, 153 Python toolkit tests and eight pinned Helm renders across two configurations. Counts apply to that commit. |
| [Step 2 Emulator rehearsal, run 44988721098](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/44988721098), attempt 1, [`a3cf9bc`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/a3cf9bcf4de277656c9664bb1a8bf91b57ee6b24) | Lifecycle and cleanup passed for 16 network resources without interface endpoints and seven API resources in the official AWS Emulator. |
| [Offline Contracts, run 45910291601](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/45910291601), attempt 1, [`1a5e3d4`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/1a5e3d41da208407caaf8ac9a4702c3458367a18) | Static, negative, mutation and evidence-ledger checks passed on the release source baseline. The run did not exercise a resource lifecycle. |

The [historical evidence record](docs/mvp-release-evidence.md) lists earlier exact
commits, tested scope and limits, including Step 1 acceptance and the separately
accepted single-VPC demonstration. The [sanitized Emulator ledger](docs/evidence/emulator-runs/index.md)
retains run/attempt records beyond the lifetime of GitHub logs. Historical counts
apply only to their recorded revisions. Current completion and verification
boundaries are described in [repository guidance](AGENTS.md) and the
[verification policy](docs/portfolio-verification-policy.md).

<a id="current-limitations"></a>

## Limitations and Roadmap

- Real AWS/EKS deployment, effective IAM, controller registration, Kubernetes
  packet enforcement, Cognito sign-in, REST invocation and end-to-end mTLS are
  unverified. `network-full` and `tfstate` have documented Emulator compatibility
  blockers. Kubernetes operations evidence covers the Fake-only engines.
- Closed Draft roots require null configurations. Some modules only accept fixed
  synthetic fixtures; some declared resources have no reachable creation path.
  Approved operator inputs alone do not activate every draft capability.
- Backup/restore, failover, RTO/RPO, load capacity, costs and production operations
  are not qualified. NP-2B and NP-3 runtime activation remains paused. Existing
  security HOLDs and external prerequisites are not cleared by CI success.
- The limited-release scope is Core source plus Closed Draft, not full design
  implementation. The historical `PORTFOLIO_COMPLETE_CI` decision is retained as
  history. Final limited acceptance requires the separate Owner decision after
  protected merge and readback; this README does not itself declare it.
  No further infrastructure expansion is authorized by this README.

<a id="current-controlling-policy--master-policy-v145"></a>
<a id="current-controlling-policy"></a>
<a id="current-operating-and-completion-policy"></a>
<a id="historical-dev-live-restrictions-not-current-live-is-out-of-scope-under-v145-15"></a>

The [repository rules](AGENTS.md#repository-guidance), [Step 1 audit](docs/step1-audit-report.md)
and [Step 2 closure](docs/step2-emulator-rehearsals.md#closure-owner-decision-2026-11-24)
record repository guidance, earlier decisions and residual risks. The
[previous README at the fixed baseline](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/1a5e3d41da208407caaf8ac9a4702c3458367a18/README.md)
preserves the original engineering history and historical verification snapshots.
