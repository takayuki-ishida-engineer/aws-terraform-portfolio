# Terraform infrastructure — implementation scope

The current limited release is described in the [portfolio README](../README.md)
and [repository guidance](../AGENTS.md). The integrated source baseline is
`87b4a6c2a986ebcf27c221e5df2390d2b4e0aba1` (PR #128). There are 20 DEV Roots and
50 module directories: seven Core Roots and thirteen Closed Draft Roots. This
inventory is not a claim that every resource or module is deployable.
Core source is offline-verified within its recorded scope. Closed Draft roots
require null configurations; some modules accept only synthetic fixtures and
some resource creation paths require further source changes. See the
[implementation scope](../README.md#implementation-scope) for the root list.
No real AWS/EKS deployment, state migration, or production readiness is established.

# Current R2 HTTP API logging ownership

**Historical R2 snapshot, not the current main or the full portfolio inventory.**

R2 internalizes the existing API access group in [api_gateway_http](modules/api_gateway_http/README.md).
The DEV root has four calls and 17 resources (artifact 6, metadata 1, Lambda workload
4, HTTP API/logging 6), with eight unchanged outputs. One new API-log move plus
four retained R1 moves are declared. Lambda logs stay separate. All eight reusable
modules remain, including generic CloudWatch Logs with its unchanged 51 tests and
no DEV root consumer. Retirement requires another reviewed decision.

[Migration evidence and interface details](../docs/repository-structure-strategy.md)
distinguish local development evidence from historical results and unverified
live state migration. The R2 main df5ef4b2e03bd55109b0490b1e63d1d4199b663b passed
[post-R2 CI 42618561148](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/42618561148):
491 native Terraform / 153 Python tests. This is R3 entry evidence, not R4 acceptance.
Provider/backend/root lock/features, IAM/secret/artifact
behavior and nine-configuration single-provider cache remain unchanged. Full
unaffected regression stays in GitHub Actions. No AWS/state operation, new feature,
R3/R4 implementation or Live authorization occurs here.

# Historical R1 integration and preserved technical history

This subsection is the **R1 snapshot before R2**, at main
`87f415f5290e2cab63696e1850a6c362eef97292` ([successful R1 CI](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/42610520450), 438/153).
Its local/then-pending-CI wording below records R1 development, not current HEAD.

R1 consolidates the existing Lambda function, execution role/inline policy and
application Log Group in [lambda_workload](modules/lambda_workload/README.md).
That R1 snapshot had **eight child modules**, **five DEV root instances** and the
same **17 managed resource definitions**. The generic CloudWatch module remains
for independent 51-case verification and API access logging; R2 had not yet been performed in that snapshot.
No HTTP API, provider/backend/root-lock, secret or artifact behavior is changed.

Local R1 evidence: 188 native workload cases and five root cases pass; all four
root resource moves are explicit, other thirteen addresses/eight outputs preserved.
The actual-plan checker retains 14 IAM mutations, 44 capture faults and five public
reference faults, with 2,025 authorization witnesses across 45 positive workloads;
it adds 15 workload mutations, seven capture faults and three source-ordering
mutations. Root retains 35/22 mutation/capture checks and 12 rejected inputs.
The old/new four positive root-plan pairs match effective settings and outputs
under the exact address map, excluding only unconfigured computed mock metadata.
No state operation, authenticated plan, deployment or actual migration is claimed.

The unchanged 245 other module cases, 153 Python tests and IAM/toolkit/guardrail
regression remain GitHub Actions' responsibility. Expected full native total is
438 if every suite succeeds, not a claim of completed PR CI. CI now initializes
nine workspace configurations (root + eight children) sharing one locked binary;
all identity/samefile/storage/completeness checks remain. See the
[root contract](services/dev/ca-central-1/serverless-api/README.md) and
[migration record](../docs/repository-structure-strategy.md).

## Historical snapshots (before R1)

The material below preserves the previous implementation history/counts. Links to
retired Lambda/role source resolve to the pre-R1 commit rather than missing live
directories. Historical acceptance documents remain evidence at their recorded
revisions; consult their original commit view for retired source links. The old
384/153 result is not rewritten as new R1 or Architecture v2 success.

> Technical history of the implemented offline MVP, preserved from repository
> main `734ee0d0a56bbecd025b132b2b415f386bb38776`. Directory trees, command working
> directories and inline code paths below are relative to the repository root,
> not this file. Markdown links have been relocated. The historical “planned
> architecture” describes the earlier MVP; the new target is authoritative in
> [Architecture v2](../docs/architecture-v2.md), with its
> [verification policy](../docs/portfolio-verification-policy.md).
> No target v2 infrastructure is implemented or deployed by this documentation.

# aws-terraform-portfolio
See the [development bootstrap decision plan](../docs/dev-bootstrap-decision-plan.md) for proposed account, state and artifact decisions.

See the [offline MVP acceptance audit](../docs/offline-mvp-acceptance.md) and
[future live-validation readiness gates](../docs/dev-live-validation-readiness.md).
Offline acceptance does not authorize AWS deployment.

An AWS infrastructure portfolio built with Terraform, focused on maintainable
architecture and clear day-to-day operations.

## Current status

Phases 0, 1, 2, and 3-1 are complete. The representative development root at
`infra/services/dev/ca-central-1/serverless-api/`, with fixed identity, version
constraints, AWS provider account restrictions, and an explicit local backend,
now composes the reviewed workload modules in Phase 3-9. The reusable
[`VPC`](modules/vpc/README.md),
[`IAM access`](modules/iam_access/README.md),
[`account IAM policies`](modules/iam_account_policies/README.md),
[`Secrets Manager`](modules/secrets_manager/README.md),
[`Lambda`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/43adc3a827a265520ff822595355a91001e7e1af/infra/modules/lambda/README.md),
[`CloudWatch Logs`](modules/cloudwatch_logs/README.md),
[`Lambda execution role`](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/43adc3a827a265520ff822595355a91001e7e1af/infra/modules/lambda_execution_role/README.md),
[`S3 artifact bucket`](modules/s3_artifact_bucket/README.md) and
[`API Gateway HTTP API`](modules/api_gateway_http/README.md) modules have native
mock tests.
Phase 3-2 defines three human-access Permission Sets and reviewed inline policies,
without account assignments. Its hardening completes the offline VPC authorization
design; live AWS authorization remains unverified.
Phase 3-3 adds one metadata-only secret container with no values or resource
policy. Human IAM extensions explicitly document the CreateSecret value-write
residual and withheld UpdateSecret/policy administration.
Phase 3-3.5 keeps Developer EC2 inline and moves its six Secrets Manager actions
into a workload-account-owned managed policy with a fixed Identity Center
reference. An executable toolkit prepares optional user-run AWS validation;
at that historical phase, Codex Cloud and CI performed only offline checks.
Current v13 also permits isolated official Emulator lifecycle verification in
Codex under [AGENTS controls](../AGENTS.md#mandatory-official-aws-emulator-safety-controls);
CI retains its credential-free checks without a new emulator requirement.
Phase 3-4 adds one reusable Lambda function module using an explicit versioned
S3 ZIP, runtime/handler and existing execution-role/log-group references. It owns
no IAM, logging, artifact or network dependencies. Defaults are x86_64, 128 MB,
10 seconds, 512 MB temporary storage, no VPC/layers/environment/tags and no
reserved concurrency override. Publishing is disabled; logging uses Text format
and tracing is PassThrough. The module supports reviewed Node.js 22, Python 3.13
and Java 21 runtimes without assuming a language by default.
Phase 3-5 adds one independent STANDARD log group with 30-day finite retention,
service deletion protection enabled, optional existing KMS key reference and
caller-owned tags. It adds no IAM, streams, monitoring or Lambda integration.
Phase 3-6 adds an independent workload execution role and one scoped inline
policy. It trusts only Lambda, writes streams under one exact existing log group,
and optionally reads one exact secret with separately constrained CMK decrypt.
It expands no human permissions and provides no VPC ENI or deployment grants.
Phase 3-7 adds an independent private general-purpose S3 artifact bucket with
fixed versioning, public access blocking, ACL-disabled ownership, SSE-S3 default
encryption and an HTTPS-only Deny with the AWS service-principal exception. It
creates no objects or upload pipeline and grants no artifact-read permissions.
Phase 3-8 adds an independent HTTP API entry point for one existing Lambda:
AWS_PROXY payload 2.0, a $default AWS_IAM route and auto-deploy stage, access logs,
fixed throttling and an exact API/stage/route-scoped Lambda invoke permission.
It creates no Lambda, execution role, log group or client IAM identity.
Phase 3-9 integrates seven module instances into the
[development serverless API root](services/dev/ca-central-1/serverless-api/README.md):
artifact bucket (six resources), secret metadata (one), two distinct log groups
(two), Lambda execution role/inline policy (two), Lambda (one), and HTTP API with
its exact invoke permission (five), for **17 managed resources**. VPC, Identity
Center and human/account IAM modules remain outside this workload. Secret reading
is disabled by default; enabling it grants only exact-secret reads and supplies
an ARN reference, never a value or CMK decrypt permission. Required artifact
bucket/key/version and runtime/handler inputs have no invented deployment defaults.
An empty bucket cannot supply a preexisting ZIP: separately approved artifact
bootstrap/publication, workload-account/deployment permissions, secret
initialization, SigV4 clients and log delivery remain external prerequisites.
Configuration and mock dependencies do not prove operational readiness.
No AWS credentials were used in Codex Cloud or CI, and no
AWS infrastructure was deployed or tested against a live account.
The offline CI workflow below independently repeats validation on GitHub-hosted
runners; it never deploys infrastructure.

## Planned architecture

- Separate `dev`, `stg`, and `prod` environments.
- Place each root module at `infra/services/<env>/<region>/<service>/`.
- Use reusable modules with safe defaults; root modules supply
  environment-specific overrides and define provider configurations.
- Use local Terraform state for `dev` and remote state for `stg` and `prod`.
  Remote backend details will be decided in a later phase.
- Manage AWS Secrets Manager metadata with Terraform. Manage actual secret values
  outside Terraform so they do not enter configuration, plans, or state.
- Prioritize maintainability and operational clarity over unnecessary complexity.

The development workload root and reusable modules follow this layout. The staging
and production directories remain placeholders.

## Repository foundation

```text
.
├── .editorconfig
├── .github/
│   └── workflows/
│       └── terraform-offline-ci.yml
├── .gitignore
├── AGENTS.md
├── README.md
├── docs/
│   ├── .gitkeep
│   └── iam-access-operations.md
├── infra/
│   ├── modules/
│   │   ├── api_gateway_http/
│   │   │   ├── README.md
│   │   │   ├── main.tf
│   │   │   ├── outputs.tf
│   │   │   ├── tests/
│   │   │   │   ├── api_gateway_http.tftest.hcl
│   │   │   │   └── check_api_gateway_configuration.py
│   │   │   ├── variables.tf
│   │   │   └── versions.tf
│   │   ├── cloudwatch_logs/
│   │   │   ├── README.md
│   │   │   ├── main.tf
│   │   │   ├── outputs.tf
│   │   │   ├── tests/
│   │   │   │   └── cloudwatch_logs.tftest.hcl
│   │   │   ├── variables.tf
│   │   │   └── versions.tf
│   │   ├── iam_account_policies/
│   │   │   ├── README.md
│   │   │   ├── main.tf
│   │   │   ├── outputs.tf
│   │   │   ├── policies.tf
│   │   │   ├── tests/
│   │   │   │   └── iam_account_policies.tftest.hcl
│   │   │   ├── variables.tf
│   │   │   └── versions.tf
│   │   ├── iam_access/
│   │   │   ├── README.md
│   │   │   ├── attachments.tf
│   │   │   ├── main.tf
│   │   │   ├── outputs.tf
│   │   │   ├── policies.tf
│   │   │   ├── tests/
│   │   │   │   ├── check_authorization_equivalence.py
│   │   │   │   ├── check_authorization_reference.py
│   │   │   │   ├── fixtures/
│   │   │   │   │   └── phase_3_3_policies.json
│   │   │   │   └── iam_access.tftest.hcl
│   │   │   ├── variables.tf
│   │   │   └── versions.tf
│   │   ├── lambda/
│   │   │   ├── README.md
│   │   │   ├── main.tf
│   │   │   ├── outputs.tf
│   │   │   ├── tests/
│   │   │   │   └── lambda.tftest.hcl
│   │   │   ├── variables.tf
│   │   │   └── versions.tf
│   │   ├── lambda_execution_role/
│   │   │   ├── README.md
│   │   │   ├── main.tf
│   │   │   ├── outputs.tf
│   │   │   ├── policies.tf
│   │   │   ├── tests/
│   │   │   │   ├── check_execution_policy.py
│   │   │   │   └── lambda_execution_role.tftest.hcl
│   │   │   ├── variables.tf
│   │   │   └── versions.tf
│   │   ├── s3_artifact_bucket/
│   │   │   ├── README.md
│   │   │   ├── main.tf
│   │   │   ├── outputs.tf
│   │   │   ├── tests/
│   │   │   │   ├── check_bucket_configuration.py
│   │   │   │   └── s3_artifact_bucket.tftest.hcl
│   │   │   ├── variables.tf
│   │   │   └── versions.tf
│   │   ├── secrets_manager/
│   │   │   ├── README.md
│   │   │   ├── main.tf
│   │   │   ├── outputs.tf
│   │   │   ├── tests/
│   │   │   │   └── secrets_manager.tftest.hcl
│   │   │   ├── variables.tf
│   │   │   └── versions.tf
│   │   └── vpc/
│   │       ├── README.md
│   │       ├── main.tf
│   │       ├── outputs.tf
│   │       ├── tests/
│   │       │   └── vpc.tftest.hcl
│   │       ├── variables.tf
│   │       └── versions.tf
│   └── services/
│       ├── dev/
│       │   └── ca-central-1/
│       │       └── serverless-api/
│       │           ├── .terraform.lock.hcl
│       │           ├── README.md
│       │           ├── backend.tf
│       │           ├── features.auto.tfvars
│       │           ├── main.tf
│       │           ├── outputs.tf
│       │           ├── providers.tf
│       │           ├── tests/
│       │           │   ├── root_integration.tftest.hcl
│       │           │   ├── check_root_integration.py
│       │           │   └── check_required_inputs.py
│       │           ├── variables.tf
│       │           └── versions.tf
│       ├── stg/
│       │   └── .gitkeep
│       └── prod/
│           └── .gitkeep
├── scripts/
│   └── aws-policy-validation/
│       ├── README.md
│       ├── policy_cases.py
│       ├── policy_validation.py
│       └── tests/
│           ├── test_decisions.py
│           └── test_toolkit.py
└── tests/
    └── .gitkeep
```

`AGENTS.md` records architecture and contributor guidance. Future architecture and
operational documentation belongs in `docs/`, Terraform code in `infra/`, and tests
in `tests/`. `.github/workflows/` contains the offline validation workflow.

`infra/modules/` contains independently tested reusable infrastructure modules.
The development workload root composes six of those sources into seven instances;
VPC and human/account IAM modules remain independently managed designs.
`infra/services/` holds independently managed Terraform root modules at
`<environment>/<region>/<service>/`. The `dev/ca-central-1/serverless-api/` root is
the only implemented workload root; `stg/` and `prod/` are still placeholders.

## Phase 2 validation

From the development root, Terraform CLI 1.17.0 passed `terraform fmt -check
-recursive`, `terraform init -backend=false -input=false -no-color`, and
`terraform validate -no-color`. Initialization installed HashiCorp-signed AWS
Provider 6.72.0 and generated the committed dependency lock file. These checks
used no AWS credentials and made no AWS API calls; no plan, deployment, or live
account verification was performed. See the [root README](services/dev/ca-central-1/serverless-api/README.md)
for file responsibilities, effective configuration, and validation boundaries.

## Phase 3-1 module validation

From `infra/modules/vpc/`, Terraform CLI 1.17.0 with AWS Provider 6.72.0 passed
formatting, backend-disabled initialization, validation, and native mock tests:
**16 passed, zero failed**. All test runs use mocked `command = plan`; no actual
AWS plan, API calls, credentials, deployments, or live integration tests were
used. The existing development root and its dependency lock remain unchanged.
See the [module README](modules/vpc/README.md) for coverage, configuration
sources, networking defaults, and limitations.

## Phase 3-2 baseline human-access validation

Terraform 1.17.0 / AWS Provider 6.72.0 passed formatting, backend-disabled
initialization using retained verified provider files, validation, and **25
mock-plan tests with zero failures**. The eight WIP tests remain in the suite.
Actual generated IAM JSON and the six-resource plan inventory passed the
stdlib-only static checker against official EC2/SSO authorization JSON, with
HTML-reviewed required-resource markers and nine negative checker self-tests.
Existing VPC and dev root files,
including the root dependency lock, remain unchanged.

Access Admin requires an existing organization instance and an externally verified
management or registered delegated-administrator account. Developer has 27 explicit
EC2 actions representing the current VPC lifecycle, with Project/account/region
scope. Operator retains exactly five metadata actions. Offline Design Readiness
is complete; **Live Authorization Readiness is not complete**. Mock/static checks
do not prove runtime authorization, DNS/public-IP value restrictions or exclusion
of main-route-table replacement. Direct Access Admin rights cannot prevent
self-assignment; independent approval remains procedural unless a separately
reviewed executor design removes direct human assignment writes.
See the [IAM access README](modules/iam_access/README.md) for the complete
action/resource/condition matrix and residual risks, and the
[operations runbook](../docs/iam-access-operations.md) for external approval,
CloudTrail, reconciliation and replaceable identifier guidance. No real AWS access,
identities, account assignments, deployments or workload execution roles were
created.

## Phase 3-3 baseline secret metadata

The [Secrets Manager module](modules/secrets_manager/README.md) defines
exactly `aws_secretsmanager_secret.this`: stable metadata/name/tags, a 30-day
recovery default (integer 7–30 only), an optional existing CMK reference and actual
resource-reference outputs. No secret values, versions, rotation, KMS resources,
resource policies, reader roles or root integration are implemented. Values are
initialized/updated separately outside Terraform; metadata creation does not
establish an AWSCURRENT version. Private workloads also need an approved endpoint
or NAT/egress path, which the current isolated VPC does not provide.

Developer adds only CreateSecret, DescribeSecret, GetResourcePolicy, TagResource,
UntagResource and DeleteSecret under `secretsmanager:`, with approved account/
region, Project/tag-integrity and safe-deletion conditions. Operator adds only
scoped DescribeSecret. Access Admin and effective EC2 permissions stay unchanged.
`CreateSecret` can initialize a value through its API; IAM has no documented
payload-absence guard. `UpdateSecret` and resource-policy writes are withheld,
so human Developer alone cannot complete all description/CMK updates or policy
administration. See the [IAM matrix](modules/iam_access/README.md) and
[operations runbook](../docs/iam-access-operations.md) for the residual risks and
external execution responsibilities.

Local verification uses Terraform 1.17.0 / AWS Provider 6.72.0. Coverage is 16 VPC,
31 Secrets Manager and 34 IAM mock-plan tests, plus 17 checker negative self-tests
(the original nine retained). CI independently checks actual Secrets Manager
managed-resource inventory and actual test counts; expected counts are not a
substitute for an observed successful GitHub run. No AWS credentials, deployment
or live authorization verification is involved.

## Phase 3-3.5 policy scalability and validation readiness

Exactly three Permission Sets remain. Developer uses its reviewed EC2 inline
policy plus a reference to **Portfolio-Developer-SecretsManager**, path **/**.
The new [account-policy module](modules/iam_account_policies/README.md)
creates that IAM policy in one approved workload account through its future
owning root. The administrative reference creates no workload-account policy;
every assigned account must already contain the matching name/path before
provisioning. No roots, users, roles, keys or assignments are added here.

The two-target synthetic Developer inline shrinks from **9,877 to 7,184 bytes**,
leaving **3,056** below 10,240. The independent Secrets Manager policy is **2,346
characters**, leaving **3,798** below 6,144. Both have generated-size guards.
A full portfolio Project/two-target inline is 7,301 bytes. Each future service
needs its own reviewed bounded document/reference rather than indefinite inline
growth. The configured reference count is one, checked against a conservative
portfolio budget of 10 and the current Identity Center service limit of 25;
actual target-role quotas and externally managed attachments remain prerequisites.
See the IAM README for the current official quota-table/footnote discrepancy.

A generated approved-baseline regression compares actual action/compatible-ARN/
condition projections: EC2, Operator and Access Admin are unchanged. Secrets
Manager intentionally narrows resources and PrincipalAccount to its owning account;
all six reviewed actions and tag/creation/recovery safeguards remain. CreateSecret
still accepts initial values; UpdateSecret, retrieval, policy editing and KMS
privileges remain withheld. The [migration/runbook](../docs/iam-access-operations.md)
covers precreation, attachment/re-provisioning, inline removal, rollback and drift.

The [AWS policy-validation toolkit](../scripts/aws-policy-validation/README.md)
exports four actual policies from successful native mock plans, hashes them in a
manifest, generates 54 clearly synthetic cases and defaults to zero AWS CLI/API
calls. Its 153 deterministic offline tests cover findings, decisions, pagination,
missing/unsupported/incomplete responses, private output and the no-call default.
Only an explicit user-run `run --execute-aws` in an authorized existing CloudShell/
local session enables three read-only official validation APIs; execution is
refused in Codex Cloud and GitHub Actions. No new identity, access key, analyzer,
STS discovery or AWS resource is needed or created by the toolkit.

Design/code readiness and offline evidence are separate from **owner-reported AWS
simulation and unperformed live verification**. Policy simulation cannot establish
a real session, recipient governance, main-route-table exclusion, attribute-value
controls, assignment propagation or effective KMS/SCP/resource-policy access.
Security warnings require human review and incomplete results stay inconclusive.

## Independent offline Terraform CI

[Terraform offline CI](../.github/workflows/terraform-offline-ci.yml) runs on every
pull request targeting `main` and every push to `main`, without path filters.
GitHub-hosted Ubuntu 24.04 executes it independently of Codex Cloud. Obsolete
runs for the same PR/ref are cancelled; the job has a 20-minute timeout.

It installs **Terraform 1.17.0** with the CLI wrapper disabled. The unchanged dev
root lock selects **AWS Provider 6.72.0**; transient copies seed all nine child-module
locks so their broader constraints do not select a newer provider. Those child
locks, provider files and captured test output are never committed or uploaded.

| Check | Initial required result |
| --- | --- |
| Repository `terraform fmt -check -recursive` | All Terraform configurations and native test files formatted |
| Dev root `init` / `validate` | Backend disabled, no account-ID input, committed lock read-only and unchanged |
| Dev root integration | Actual seven-instance/17-resource offline plans, secret disabled/enabled, runtime/handler boundaries, actual outputs and cross-module bindings; separate required/malformed-input checks and focused checker mutations/capture faults |
| VPC module `init` / `validate` / native tests | 16 mock-plan tests pass, zero failures or skips |
| Secrets Manager module `init` / `validate` / native tests | 31 mock-plan tests pass, no failures/errors/skips; actual plan contains exactly one secret container |
| Account IAM policy module | 24 mock-plan tests pass; actual plan contains exactly one IAM policy |
| IAM module `init` / `validate` / native tests | 39 mock-plan tests pass; exactly three Permission Sets, three inline policies and one Developer reference |
| Lambda module `init` / `validate` / native tests | 70 mock-plan tests pass; 13 positive plans contain one Lambda only and 57 rejected-input plans contain no resources; default artifact/role/logging/compute settings are inspected |
| CloudWatch Logs module `init` / `validate` / native tests | 51 mock-plan tests pass; 18 positive plans contain one log group and 33 rejected-input plans contain no resources; lifecycle, finite retention and defaults are inspected |
| Lambda execution role `init` / `validate` / native tests | 64 mock-plan tests pass; 15 complete role/inline-policy plans, 13 empty input rejections and 36 safe role-only partial plans; actual trust/policy/SAR, 675 static matrix cases, 14 semantic mutations, 44 capture and five reference faults checked |
| S3 artifact bucket `init` / `validate` / native tests | 37 mock-plan tests pass: seven complete six-resource plans, 27 empty input rejections and three bucket-only effective-tag rejections; actual fixed configuration/policy, 17 security mutations and 18 capture faults checked; missing required input separately rejected before planning |
| API Gateway HTTP API `init` / `validate` / native tests | 47 mock-plan tests pass: eight complete five-resource configurations and 39 classified input/postcondition rejections; actual IAM route, Lambda permission fields, log JSON, throttling and outputs checked; 17 unsafe mutations and 19 capture faults rejected; four missing required inputs separately fail before planning |
| Official authorization-reference check | Existing stdlib checker validates actual policies from the successful IAM JSONL stream against current public EC2/SSO/Secrets Manager JSON |
| Checker negative self-tests | 24 cases pass, including all prior 17 |
| Authorization equivalence | Approved actual-policy baseline compared with the new union; 12 unsafe mutations rejected |
| Validation toolkit | 153 offline self-tests pass without skips; actual export/manifest/cases, independent guardrail proofs and default no-AWS run succeed |

Every command failure fails the job. Bash pipefail preserves the VPC test exit
status; IAM, Secrets Manager, account-policy, Lambda and CloudWatch Logs original Terraform exit statuses and
structured summaries are checked, alongside exact managed-resource inventories. Exact initial test counts guard against omitted/skipped coverage; an
intentional future coverage change requires reviewing these expectations too.
The S3 module adds 37 native tests to the existing 295, for **332 total**.
The HTTP API module adds 47 to that baseline, for **379 existing module tests**;
Phase 3-9 adds root integration coverage. Current exact root/overall counts and
checker mutation/input results are reported from successful CI logs in the PR;
all existing 153 Python tests and IAM reference/guardrail verification remain required.
Rejected-input runs prove validation boundaries; they are not successful resource
configurations. The missing-required-input check intentionally fails Terraform
outside that passing-test count and must emit no resource plan. The HTTP API
likewise independently checks each of its four mandatory inputs outside its 47
passing runs. Lambda permission fields in a mock plan are not a validated copy
of the full deployed Lambda resource-policy JSON.
Malformed or unavailable official JSON fails validation without a stale fallback.
Temporary verbose mock plans/reference files stay under `RUNNER_TEMP`; only test
statuses and failure diagnostics are printed, with no artifact uploads.

The GitHub token has only `contents: read`; checkout does not persist it. Actions
are pinned to verified official release commits: checkout v7.0.1 and
setup-terraform v4.0.1. Terraform runs with metadata lookup disabled, shared AWS
configuration/credentials set to `/dev/null`, and no AWS keys, profiles, secrets,
credential-bearing inputs or OIDC. No real-account plan, AWS account API, apply,
destroy or deployment is authorized or executed by the workflow.

Inspect the repository's **Actions → Terraform offline CI** run, its individual
step logs and job summary, or the PR's **Checks** tab. A first successful run
must actually be observed on GitHub before this CI phase is considered complete;
local execution or YAML inspection alone does not establish GitHub CI success.
The PR records the observed run URL/status rather than asserting success early.

Phase 3-3.6 scopes simulator requests to independently checked exact-action
statements while preserving every matching Allow/Deny, resource and condition.
The current 54 cases separate 35 projected AWS requests, 15 static absent-action
checks and four unsupported protections. New captures bind request/source hashes;
legacy captures keep strict missing-context classification. The owner subsequently
reported 33 passing AWS simulations and two missing-context inconclusive cases,
15 passing static inventory checks and four unsupported protections; no actionable
findings were reported and overall status remains `review_required`.
See the [toolkit explanation](../scripts/aws-policy-validation/README.md#missing-context-classification-correction-phase-3-36).

Phase 3-3.7 adds independent static guardrail proofs for existing VPC Project-tag
changes and Secrets Manager replica/overwrite restrictions, derived from both
actual Terraform-generated Developer policy documents. Separate source hashes,
statement/condition evidence, positive scenarios and semantic mutation witnesses
are included in offline reports and CI. These proofs neither upgrade the two
AWS cases nor change the 54-case inventory. They do not establish deployed-role
authorization or production readiness. See the
[guardrail limitations](../scripts/aws-policy-validation/README.md#independent-guardrail-verification-phase-3-37).

The [Lambda module](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/43adc3a827a265520ff822595355a91001e7e1af/infra/modules/lambda/README.md) documents Root Override,
Module Default and Module Fixed settings, plus externally managed role trust,
logging/retention, artifacts, runtime/layer compatibility and VPC connectivity.
Only non-secret configuration and Secrets Manager names/ARNs belong in its
environment map. Setting a log-group reference does not prove its existence;
external provisioning and restricted role permissions must prevent accidental
service-created groups. No Lambda integration or service-root change is included.

The [CloudWatch Logs module](modules/cloudwatch_logs/README.md) owns storage
and lifecycle only. Its service deletion protection must be explicitly disabled
and applied through an authorized external workflow before later teardown;
`skip_destroy` remains false. Output ARNs come directly from the provider and are
separate from future log-stream IAM resource scopes. External KMS suitability,
key policies and access to historical encrypted logs require review. No existing
Lambda implementation, IAM policy or service root is changed by this phase.

The [Lambda execution-role module](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/43adc3a827a265520ff822595355a91001e7e1af/infra/modules/lambda_execution_role/README.md)
owns one workload role and one narrow inline policy, with independent checks of
actual rendered JSON against official Logs/Secrets Manager/KMS references and a
static authorization matrix. Account/region/partition consistency does not select
the authenticated provider account; future roots must restrict providers and
order inline-policy readiness before Lambda deployment/invocation. This role is
initially non-VPC. It creates no workload resources or root integration and does
not change human Identity Center policies or claim deployed authorization.

The [S3 artifact-bucket module](modules/s3_artifact_bucket/README.md) owns
exactly six bucket/security resources in the standard shared namespace. Its
outputs wait for the required Terraform configuration dependencies, while S3
versioning propagation still needs external verification. The future artifact
owner builds/uploads the ZIP and supplies an actual immutable S3 object version
to the Lambda module in the same Region; that is not a Lambda function version.
Default AES256 encryption does not forbid every upload encryption override.
Noncurrent versions accumulate storage charges and require a separately reviewed
retention policy. Nonempty-bucket deletion must not silently delete versions;
force_destroy=false does not prevent prior removal of other module settings.
No existing module/service root or deployment identity is changed.

The [API Gateway HTTP module](modules/api_gateway_http/README.md) owns only
the HTTP entry point and its narrow permission to invoke one existing Lambda.
Clients need SigV4 and separately scoped execute-api:Invoke; AWS_IAM does not
make the endpoint private. Lambda's application must understand payload 2.0.
The root supplies a dedicated existing API access-log group, distinct from the
Lambda application logs, and separately reviewed logging/deployment permissions.
Fixed 10/20 rate/burst settings are best-effort targets, not absolute cost caps.
Stage/output dependencies order configuration without proving real propagation,
log delivery, application responses or deployed Lambda policy authorization.

Dependencies include GitHub/action downloads, HashiCorp's Terraform release and
provider registry/release endpoints, and the current public documents at
`https://servicereference.us-east-1.amazonaws.com/v1/ec2/ec2.json` and
`https://servicereference.us-east-1.amazonaws.com/v1/sso/sso.json`, and
`https://servicereference.us-east-1.amazonaws.com/v1/secretsmanager/secretsmanager.json`.
The Secrets Manager endpoint was discovered from its official SAR page. Python 3 and
its standard library come from the runner; no Python packages or containers are
added. A shared job-local `TF_PLUGIN_CACHE_DIR` reuses the locked AWS provider
binary across the root and nine child-module validations. Existing strict cleanup
and disk/provider-storage measurements remain in place; there is no persistent
cache or artifact upload. Codex Cloud's domain allowlist and GitHub-hosted runner
networking are separate; changing one does not configure the other.

A successful run confirms HCL validation, mocked behavior and static reference
compatibility for the tested revision. It does not prove actual AWS authorization,
effective permissions, runtime topology or Identity Center prerequisites.
**Live Authorization Readiness remains incomplete.** Access Admin can still
self-assign approved profiles within its scope; approval/audit controls and the
controlled-executor trade-off remain as documented in the
[IAM module](modules/iam_access/README.md) and
[operations runbook](../docs/iam-access-operations.md). Real AWS credentials and deployment
remain prohibited in this CI and in Codex Cloud. Emulator-generated credentials
are confined to the isolated v13 verification workflow above.

## Configuration and secrets

Terraform state, saved plans, local secrets, private keys, credentials, and local
environment files must stay out of version control. `.terraform.lock.hcl` remains
trackable. Future `features.auto.tfvars` files may be tracked only when they contain
non-secret feature settings; Terraform loads these files automatically.

Offline validation requires no AWS account access. Do not add cloud credentials
or run deployments as part of this work.
